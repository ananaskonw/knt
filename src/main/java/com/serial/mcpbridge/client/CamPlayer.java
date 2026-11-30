package com.serial.mcpbridge.client;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import mchorse.blockbuster.common.entity.EntityActor;
import net.minecraft.client.Minecraft;
import net.minecraft.client.entity.EntityPlayerSP;
import net.minecraft.entity.Entity;
import net.minecraftforge.client.event.EntityViewRenderEvent;
import net.minecraftforge.fml.common.eventhandler.EventPriority;
import net.minecraftforge.fml.common.eventhandler.SubscribeEvent;
import net.minecraftforge.fml.common.gameevent.TickEvent;
import net.minecraftforge.fml.relauncher.Side;
import net.minecraftforge.fml.relauncher.SideOnly;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;

/** Plays a pre-computed camera path (one sample per tick) by moving the spectator player, synced to a Blockbuster actor's playback tick. */
@SideOnly(Side.CLIENT)
public final class CamPlayer {
    private CamPlayer() {}

    public static volatile boolean active;
    private static float[][] s = new float[0][];
    private static boolean[] cut = new boolean[0];
    private static String syncRecord;
    private static float syncOffset;
    private static int ownTicks;
    private static EntityActor actor;
    private static boolean seenActor;
    private static int fallbackBase = -1;
    public static volatile String mode = "none";
    public static volatile double lastT = -1;
    private static final List<Float> log = new ArrayList<>();
    private static String logFile;
    private static int endPad, endCount;
    private static boolean ended;
    private static Runnable onEnd;
    private static boolean savedBob;
    private static float curFov = 70, curRoll = 0;
    public static volatile String lastError;
    public static volatile long forcedTime = -1;
    public static volatile float fogDensity = -1, fogR = -1, fogG = 0, fogB = 0;
    static void forceTime() {
        Minecraft mc = Minecraft.getMinecraft();
        if (forcedTime >= 0 && mc.world != null) mc.world.getWorldInfo().setWorldTime(forcedTime);
    }

    public static int load(String file) throws Exception {
        String txt = new String(Files.readAllBytes(new File(file).toPath()), StandardCharsets.UTF_8);
        JsonObject o = new JsonParser().parse(txt).getAsJsonObject();
        JsonArray arr = o.getAsJsonArray("samples");
        float[][] ns = new float[arr.size()][];
        boolean[] nc = new boolean[arr.size()];
        for (int i = 0; i < arr.size(); i++) {
            JsonArray r = arr.get(i).getAsJsonArray();
            float[] v = new float[7];
            for (int k = 0; k < 7; k++) v[k] = k < r.size() ? r.get(k).getAsFloat() : (k == 5 ? 70 : 0);
            ns[i] = v;
            nc[i] = r.size() > 7 && r.get(7).getAsInt() != 0;
        }
        if (ns.length == 0) throw new IllegalArgumentException("camera file has no samples");
        s = ns;
        cut = nc;
        return ns.length;
    }

    public static void start(String sync, float offset, String logF, int pad, Runnable end) {
        syncRecord = sync == null || sync.isEmpty() ? null : sync;
        syncOffset = offset;
        logFile = logF;
        endPad = Math.max(0, pad);
        endCount = 0;
        ended = false;
        onEnd = end;
        ownTicks = 0;
        actor = null;
        seenActor = false;
        fallbackBase = -1;
        log.clear();
        lastT = -1;
        mode = syncRecord == null ? "own" : "waiting";
        Minecraft mc = Minecraft.getMinecraft();
        savedBob = mc.gameSettings.viewBobbing;
        mc.gameSettings.viewBobbing = false;
        mc.gameSettings.thirdPersonView = 0;
        active = true;
        apply(0);
    }

    public static void stop() {
        if (!active) return;
        active = false;
        Minecraft.getMinecraft().gameSettings.viewBobbing = savedBob;
        writeLog();
    }

    private static void writeLog() {
        if (logFile == null) return;
        try {
            StringBuilder sb = new StringBuilder("{\"mode\":\"").append(mode).append("\",\"t\":[");
            for (int i = 0; i < log.size(); i++) {
                if (i > 0) sb.append(',');
                sb.append(Math.round(log.get(i) * 1000) / 1000.0);
            }
            sb.append("]}");
            File f = new File(logFile);
            if (f.getParentFile() != null) f.getParentFile().mkdirs();
            Files.write(f.toPath(), sb.toString().getBytes(StandardCharsets.UTF_8));
        } catch (Exception ex) {
            lastError = ex.toString();
        }
    }

    public static JsonObject status() {
        JsonObject o = new JsonObject();
        o.addProperty("active", active);
        o.addProperty("mode", mode);
        o.addProperty("t", lastT);
        o.addProperty("samples", s.length);
        o.addProperty("logged_frames", log.size());
        o.addProperty("ended", ended);
        if (lastError != null) o.addProperty("error", lastError);
        return o;
    }

    private static EntityActor findActor() {
        Minecraft mc = Minecraft.getMinecraft();
        if (actor != null && !actor.isDead && actor.world == mc.world) return actor;
        actor = null;
        if (mc.world == null) return null;
        for (Entity e : mc.world.loadedEntityList) {
            if (e instanceof EntityActor) {
                EntityActor a = (EntityActor) e;
                if (a.isDead || a.playback == null || a.playback.record == null) continue;
                if (syncRecord.equals(a.playback.record.filename)) { actor = a; return a; }
            }
        }
        return null;
    }

    private static double time(float partial) {
        if (syncRecord == null) return ownTicks + partial + syncOffset;
        EntityActor a = findActor();
        if (a == null) {
            if (seenActor) return Double.MAX_VALUE; // actor finished -> end
            return -1;
        }
        if (!seenActor) { seenActor = true; fallbackBase = ownTicks; }
        if (a.playback != null) { mode = "actor"; return a.playback.tick - 1 + partial + syncOffset; }
        mode = "fallback";
        return ownTicks - fallbackBase + partial + syncOffset;
    }

    private static void apply(float partial) {
        Minecraft mc = Minecraft.getMinecraft();
        EntityPlayerSP p = mc.player;
        if (p == null || s.length == 0) return;
        double t = time(partial);
        lastT = t == Double.MAX_VALUE ? s.length : t;
        int n = s.length;
        if (t >= n - 1) { t = n - 1; ended = true; }
        if (t < 0) t = 0;
        int i = (int) Math.floor(t);
        float f = (float) (t - i);
        float[] a = s[i];
        float[] b = (i + 1 < n && !cut[i + 1]) ? s[i + 1] : a;
        double x = a[0] + (b[0] - a[0]) * f, y = a[1] + (b[1] - a[1]) * f, z = a[2] + (b[2] - a[2]) * f;
        float yaw = a[3] + (b[3] - a[3]) * f, pitch = a[4] + (b[4] - a[4]) * f;
        curFov = a[5] + (b[5] - a[5]) * f;
        curRoll = a[6] + (b[6] - a[6]) * f;
        double py = y - p.getEyeHeight();
        p.setPosition(x, py, z);
        p.prevPosX = p.lastTickPosX = p.posX = x;
        p.prevPosY = p.lastTickPosY = p.posY = py;
        p.prevPosZ = p.lastTickPosZ = p.posZ = z;
        p.motionX = p.motionY = p.motionZ = 0;
        p.rotationYaw = p.prevRotationYaw = yaw;
        p.rotationPitch = p.prevRotationPitch = pitch;
        p.rotationYawHead = p.prevRotationYawHead = yaw;
        p.renderYawOffset = p.prevRenderYawOffset = yaw;
        p.cameraYaw = p.prevCameraYaw = 0;
        p.cameraPitch = p.prevCameraPitch = 0;
        p.renderArmYaw = p.prevRenderArmYaw = yaw;
        p.renderArmPitch = p.prevRenderArmPitch = pitch;
    }

    public static final class Events {
        @SubscribeEvent(priority = EventPriority.HIGHEST)
        public void onRender(TickEvent.RenderTickEvent e) {
            forceTime();
            if (!active || e.phase != TickEvent.Phase.START) return;
            try {
                apply(e.renderTickTime);
                log.add((float) lastT);
                if (ended) {
                    if (endCount++ >= endPad) {
                        stop();
                        if (onEnd != null) onEnd.run();
                    }
                }
            } catch (Throwable t) {
                lastError = t.toString();
            }
        }

        @SubscribeEvent
        public void onTick(TickEvent.ClientTickEvent e) {
            forceTime();
            if (!active) return;
            if (e.phase == TickEvent.Phase.START) ownTicks++;
            else try { apply(0); } catch (Throwable t) { lastError = t.toString(); }
        }

        @SubscribeEvent
        public void onFogDensity(EntityViewRenderEvent.FogDensity e) {
            if (fogDensity > 0) {
                net.minecraft.client.renderer.GlStateManager.setFog(net.minecraft.client.renderer.GlStateManager.FogMode.EXP2);
                e.setDensity(fogDensity);
                e.setCanceled(true);
            }
        }

        @SubscribeEvent
        public void onFogColor(EntityViewRenderEvent.FogColors e) {
            if (fogDensity > 0 && fogR >= 0) { e.setRed(fogR); e.setGreen(fogG); e.setBlue(fogB); }
        }

        @SubscribeEvent
        public void onFov(EntityViewRenderEvent.FOVModifier e) {
            if (active) e.setFOV(curFov);
        }

        @SubscribeEvent
        public void onCam(EntityViewRenderEvent.CameraSetup e) {
            if (active && curRoll != 0) e.setRoll(curRoll);
        }
    }
}
