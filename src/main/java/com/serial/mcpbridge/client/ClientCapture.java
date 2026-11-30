package com.serial.mcpbridge.client;

import net.minecraft.client.Minecraft;
import net.minecraft.entity.Entity;
import net.minecraft.util.ScreenShotHelper;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.common.eventhandler.SubscribeEvent;
import net.minecraftforge.fml.common.gameevent.TickEvent;
import net.minecraftforge.fml.relauncher.Side;
import net.minecraftforge.fml.relauncher.SideOnly;

import java.awt.image.BufferedImage;
import java.util.concurrent.CompletableFuture;

/** Renders frames from an arbitrary camera position and grabs the framebuffer. */
@SideOnly(Side.CLIENT)
public final class ClientCapture {
    private static final ClientCapture INSTANCE = new ClientCapture();
    private static volatile Req pending;

    private ClientCapture() {}

    public static void init() {
        MinecraftForge.EVENT_BUS.register(INSTANCE);
        // the AI works while the window is in background: never auto-pause the game on focus loss
        Minecraft.getMinecraft().gameSettings.pauseOnLostFocus = false;
    }

    public static final class Req {
        boolean useCam;
        double x, y, z;
        float yaw, pitch, fov;
        boolean hideGui = true, showPlayer;
        long minMs, maxMs;
        final CompletableFuture<BufferedImage> fut = new CompletableFuture<>();
        long start;
        int frames;
        boolean started;
        Entity prevView;
        boolean prevHide, prevInvis;
        float prevFov;
        int prevTp;
        CameraEntity cam;
    }

    public static CompletableFuture<BufferedImage> request(boolean useCam, double x, double y, double z, float yaw, float pitch,
                                                          float fov, boolean hideGui, boolean showPlayer, long minMs, long maxMs) {
        Req r = new Req();
        r.useCam = useCam;
        r.x = x;
        r.y = y;
        r.z = z;
        r.yaw = yaw;
        r.pitch = pitch;
        r.fov = fov;
        r.hideGui = hideGui;
        r.showPlayer = showPlayer;
        r.minMs = minMs;
        r.maxMs = maxMs;
        synchronized (ClientCapture.class) {
            if (pending != null) throw new IllegalStateException("Another screenshot is in progress");
            pending = r;
        }
        return r.fut;
    }

    public static String info() {
        Minecraft mc = Minecraft.getMinecraft();
        return "window " + mc.displayWidth + "x" + mc.displayHeight + ", fov " + mc.gameSettings.fovSetting
                + ", render distance " + mc.gameSettings.renderDistanceChunks + " chunks, fps " + Minecraft.getDebugFPS()
                + ", screen " + (mc.currentScreen == null ? "none" : mc.currentScreen.getClass().getSimpleName());
    }

    public static int renderDistanceChunks() {
        return Minecraft.getMinecraft().gameSettings.renderDistanceChunks;
    }

    @SubscribeEvent
    public void onRender(TickEvent.RenderTickEvent e) {
        Req r = pending;
        if (r == null) return;
        Minecraft mc = Minecraft.getMinecraft();
        try {
            if (e.phase == TickEvent.Phase.START) {
                if (!r.started) begin(mc, r);
                if (r.cam != null) r.cam.place(r.x, r.y, r.z, r.yaw, r.pitch);
                if (mc.currentScreen != null && mc.currentScreen.doesGuiPauseGame()) mc.displayGuiScreen(null);
            } else if (r.started) {
                r.frames++;
                long el = System.currentTimeMillis() - r.start;
                boolean ready = r.frames >= 5 && el >= r.minMs && mc.renderGlobal.hasNoChunkUpdates();
                if (ready || el >= r.maxMs) {
                    BufferedImage img = ScreenShotHelper.createScreenshot(mc.displayWidth, mc.displayHeight, mc.getFramebuffer());
                    end(mc, r);
                    pending = null;
                    r.fut.complete(img);
                }
            }
        } catch (Throwable t) {
            try {
                end(mc, r);
            } catch (Throwable ignored) {
            }
            pending = null;
            r.fut.completeExceptionally(t);
        }
    }

    private static void begin(Minecraft mc, Req r) {
        if (mc.world == null || mc.player == null) throw new IllegalStateException("No world loaded on the client");
        if (mc.currentScreen != null) mc.displayGuiScreen(null);
        r.prevHide = mc.gameSettings.hideGUI;
        r.prevFov = mc.gameSettings.fovSetting;
        r.prevTp = mc.gameSettings.thirdPersonView;
        r.prevView = mc.getRenderViewEntity();
        r.prevInvis = mc.player.isInvisible();
        mc.gameSettings.hideGUI = r.hideGui;
        if (r.fov > 0) mc.gameSettings.fovSetting = r.fov;
        if (r.useCam) {
            mc.gameSettings.thirdPersonView = 0;
            r.cam = new CameraEntity(mc.world);
            r.cam.place(r.x, r.y, r.z, r.yaw, r.pitch);
            mc.setRenderViewEntity(r.cam);
            if (!r.showPlayer) mc.player.setInvisible(true);
        }
        r.start = System.currentTimeMillis();
        r.started = true;
    }

    private static void end(Minecraft mc, Req r) {
        if (!r.started) return;
        mc.gameSettings.hideGUI = r.prevHide;
        mc.gameSettings.fovSetting = r.prevFov;
        mc.gameSettings.thirdPersonView = r.prevTp;
        if (r.cam != null) {
            mc.setRenderViewEntity(r.prevView != null && r.prevView != r.cam ? r.prevView : mc.player);
            if (mc.player != null) mc.player.setInvisible(r.prevInvis);
        }
        r.started = false;
    }
}
