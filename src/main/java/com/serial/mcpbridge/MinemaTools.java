package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import net.minecraft.client.Minecraft;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.common.eventhandler.SubscribeEvent;
import net.minecraftforge.fml.common.gameevent.TickEvent;

import java.io.File;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.LinkedHashMap;
import java.util.concurrent.TimeUnit;

/** Video recording through Minema (client side, accessed via reflection so Minema stays optional). */
public final class MinemaTools {
    private MinemaTools() {}

    private static final String P = "info.ata4.minecraft.minema.";
    private static Class<?> api, session, videoHandler, minema;
    private static boolean listenerRegistered;
    // restored automatically when the recording ends (also on auto stop by frame limit)
    private static volatile Integer restoreFrameLimit;
    private static volatile Boolean restoreHideGui;
    private static volatile boolean wasRecording;
    private static volatile String lastName;

    /** config key (tool) -> MinemaConfig field */
    private static final Map<String, String> CFG = new LinkedHashMap<>();
    static {
        CFG.put("frame_rate", "frameRate");
        CFG.put("width", "frameWidth");
        CFG.put("height", "frameHeight");
        CFG.put("frame_limit", "frameLimit");
        CFG.put("engine_speed", "engineSpeed");
        CFG.put("sync_engine", "syncEngine");
        CFG.put("record_gui", "recordGui");
        CFG.put("motion_blur", "motionBlurLevel");
        CFG.put("held_frames", "heldFrames");
        CFG.put("preload_chunks", "preloadChunks");
        CFG.put("force_preload_chunks", "forcePreloadChunks");
        CFG.put("disable_culling", "disableCulling");
        CFG.put("render_distance", "renderDistance");
        CFG.put("shaderpack", "shaderpack");
        CFG.put("capture_path", "capturePath");
        CFG.put("encoder_path", "videoEncoderPath");
        CFG.put("encoder_params", "videoEncoderParams");
        CFG.put("use_video_encoder", "useVideoEncoder");
        CFG.put("show_overlay", "showOverlay");
        CFG.put("aa_fast_render_fix", "aaFastRenderFix");
        CFG.put("encoder_logging", "enableEncoderLogging");
    }

    public static void register(ToolRegistry r) throws Exception {
        api = Class.forName(P + "MinemaAPI");
        session = Class.forName(P + "CaptureSession");
        minema = Class.forName(P + "Minema");
        videoHandler = Class.forName(P + "client.modules.video.AbstractVideoHandler");
        if (!listenerRegistered) {
            MinecraftForge.EVENT_BUS.register(new MinemaTools.Listener());
            MinecraftForge.EVENT_BUS.register(new com.serial.mcpbridge.client.CamPlayer.Events());
            listenerRegistered = true;
        }
        StringBuilder keys = new StringBuilder();
        StringBuilder props = new StringBuilder();
        for (String k : CFG.keySet()) {
            keys.append(k).append(' ');
            String t;
            switch (k) {
                case "frame_rate": case "engine_speed": t = "'number'"; break;
                case "width": case "height": case "frame_limit": case "held_frames": case "render_distance": t = "'integer'"; break;
                case "motion_blur": case "shaderpack": case "capture_path": case "encoder_path": case "encoder_params": t = "'string'"; break;
                default: t = "'boolean'";
            }
            props.append(",'").append(k).append("':{'type':").append(t).append('}');
        }

        r.add("minema_status",
                "Minema video recorder: version, whether it is recording now, progress (frames, video time, real time, render fps), main settings and the latest files in the capture folder (with ffmpeg log tail of the newest video).",
                "{'type':'object','properties':{'files':{'type':'integer','description':'how many recent files to list, default 6'}}}",
                false, MinemaTools::status);

        r.add("minema_config",
                "Change Minema settings (saved to minema.cfg). Keys: " + keys.toString().trim()
                        + ". width/height 0 = window size. frame_rate e.g. 30/60 (multiples of 20 are smoothest). sync_engine = offline rendering, no lag in the video. motion_blur: disable|low|medium|high|ultra. frame_limit -1 = no limit. Returns all current settings.",
                "{'type':'object','properties':{" + props.substring(1) + "}}",
                false, MinemaTools::config);

        r.add("minema_start",
                "Start recording a video with Minema (same as pressing F4). name = video file name without extension (default timestamp). "
                        + "seconds or frames = stop automatically after that much VIDEO time. hide_gui (default true) hides hotbar/hand during the take. "
                        + "commands = server commands run right after recording started (e.g. 'scene play ep1', 'camera play' with as_player), so action and camera start on the first frames. "
                        + "With sync_engine the game runs slower than real time while recording - use minema_wait or minema_status to follow it.",
                "{'type':'object','properties':{'name':{'type':'string'},'seconds':{'type':'number'},'frames':{'type':'integer'},'hide_gui':{'type':'boolean'},"
                        + "'commands':{'type':'array','items':{'type':'string'}},'as_player':{'type':'string'},"
                        + "'camera_file':{'type':'string','description':'JSON {samples:[[x,y,z,yaw,pitch,fov,roll,cut],...]} one per tick; camera plays from the first frame and stops the recording at its end'},"
                        + "'sync_record':{'type':'string','description':'Blockbuster record id whose actor playback tick drives the camera time'},'sync_offset':{'type':'number'},'frame_log':{'type':'string'},'end_padding':{'type':'integer'}}}",
                false, MinemaTools::start);

        r.add("minema_stop", "Stop the current Minema recording and finish the video file. Returns status with the newest files.",
                "{'type':'object','properties':{}}", false, MinemaTools::stop);

        r.add("minema_wait", "Wait until the current Minema recording ends (frame limit reached or stopped), max timeout_seconds (default 120, max 300). Returns status; call again if still recording.",
                "{'type':'object','properties':{'timeout_seconds':{'type':'number'}}}", false, MinemaTools::waitRec);
    }

    // ---------------------------------------------------------------- helpers

    static <T> T clientCall(java.util.concurrent.Callable<T> c) throws Exception { return client(c); }

    /** Called on the client thread by the camera player when its path ends. */
    public static void stopFromClient() {
        try {
            if (recording()) api.getMethod("toggleRecording", boolean.class).invoke(null, false);
        } catch (Exception ex) {
            McpBridge.LOG.warn("MCP Bridge: could not stop Minema", ex);
        }
        restoreNow();
    }

    private static <T> T client(java.util.concurrent.Callable<T> c) throws Exception {
        Minecraft mc = Minecraft.getMinecraft();
        if (mc.isCallingFromMinecraftThread()) return c.call();
        return mc.addScheduledTask(c).get(30, TimeUnit.SECONDS);
    }

    private static Object cfgObj() throws Exception {
        Object inst = minema.getField("instance").get(null);
        return inst.getClass().getMethod("getConfig").invoke(inst);
    }

    private static Object cfgValue(Object cfg, String field) throws Exception {
        Field f = cfg.getClass().getField(field);
        return f.get(Modifier_isStatic(f) ? null : cfg);
    }

    private static boolean Modifier_isStatic(Field f) {
        return java.lang.reflect.Modifier.isStatic(f.getModifiers());
    }

    private static Object get(Object cv) throws Exception {
        return findMethod(cv.getClass(), "get", 0).invoke(cv);
    }

    private static void set(Object cv, Object v) throws Exception {
        Object cur = get(cv);
        Object val = v;
        if (cur instanceof Enum) {
            String s = String.valueOf(v).toUpperCase();
            Object found = null;
            for (Object e : cur.getClass().getEnumConstants()) if (((Enum<?>) e).name().equalsIgnoreCase(s)) found = e;
            if (found == null) {
                StringBuilder ok = new StringBuilder();
                for (Object e : cur.getClass().getEnumConstants()) ok.append(((Enum<?>) e).name().toLowerCase()).append(' ');
                throw new IllegalArgumentException("Bad value " + v + ", allowed: " + ok.toString().trim());
            }
            val = found;
        }
        for (Method m : cv.getClass().getMethods()) {
            if (m.getName().equals("set") && m.getParameterCount() == 1 && m.getParameterTypes()[0] == Object.class) {
                m.invoke(cv, val);
                return;
            }
        }
        throw new IllegalStateException("no set() on " + cv.getClass());
    }

    private static Method findMethod(Class<?> c, String name, int params) {
        for (Method m : c.getMethods()) if (m.getName().equals(name) && m.getParameterCount() == params && m.getReturnType() == Object.class) return m;
        for (Method m : c.getMethods()) if (m.getName().equals(name) && m.getParameterCount() == params) return m;
        throw new IllegalStateException("no " + name + " on " + c);
    }

    private static boolean recording() throws Exception {
        return (Boolean) api.getMethod("isRecording").invoke(null);
    }

    private static void saveCfg(Object cfg) throws Exception {
        Object forge = cfg.getClass().getMethod("getConfigForge").invoke(cfg);
        forge.getClass().getMethod("save").invoke(forge);
    }

    private static JsonObject settings(Object cfg) throws Exception {
        JsonObject o = new JsonObject();
        for (Map.Entry<String, String> e : CFG.entrySet()) {
            Object v = get(cfgValue(cfg, e.getValue()));
            if (v instanceof Boolean) o.addProperty(e.getKey(), (Boolean) v);
            else if (v instanceof Number) o.addProperty(e.getKey(), (Number) v);
            else if (v instanceof Enum) o.addProperty(e.getKey(), ((Enum<?>) v).name().toLowerCase());
            else o.addProperty(e.getKey(), String.valueOf(v));
        }
        return o;
    }

    private static File captureDir() throws Exception {
        return (File) api.getMethod("getCapturePath").invoke(null);
    }

    private static JsonElement statusObj(int nFiles) throws Exception {
        return client(() -> {
            JsonObject o = new JsonObject();
            o.addProperty("version", String.valueOf(api.getMethod("getVersion").invoke(null)));
            boolean rec = recording();
            o.addProperty("recording", rec);
            Object sess = session.getField("singleton").get(null);
            Object time = session.getMethod("getTime").invoke(sess);
            if (time != null) {
                JsonObject t = new JsonObject();
                Class<?> tc = time.getClass();
                t.addProperty("frames", (Integer) tc.getMethod("getNumFrames").invoke(time));
                t.addProperty("video_time", String.valueOf(tc.getMethod("getVideoTimeString").invoke(time)));
                t.addProperty("real_time", String.valueOf(tc.getMethod("getRealTimeString").invoke(time)));
                t.addProperty("render_fps", J.r2((Double) tc.getMethod("getAverageFPS").invoke(time)));
                o.add(rec ? "progress" : "last_take", t);
            }
            Object fn = session.getMethod("getFilename").invoke(sess);
            if (fn != null) o.addProperty("file_name", String.valueOf(fn));
            Minecraft mc = Minecraft.getMinecraft();
            o.addProperty("window", mc.displayWidth + "x" + mc.displayHeight);
            o.addProperty("in_game", mc.world != null && mc.currentScreen == null);
            Object cfg = cfgObj();
            o.add("settings", settings(cfg));
            File dir = captureDir();
            o.addProperty("capture_dir", dir.getAbsolutePath());
            File[] fs = dir.listFiles();
            JsonArray files = new JsonArray();
            if (fs != null) {
                List<File> l = Arrays.asList(fs);
                l.sort((a, b) -> Long.compare(b.lastModified(), a.lastModified()));
                for (File f : l) {
                    if (files.size() >= nFiles) break;
                    JsonObject fo = new JsonObject();
                    fo.addProperty("name", f.getName());
                    fo.addProperty("mb", J.r2(f.length() / 1048576.0));
                    fo.addProperty("modified", new java.text.SimpleDateFormat("yyyy-MM-dd HH:mm:ss").format(new java.util.Date(f.lastModified())));
                    files.add(fo);
                }
                for (File f : l) {
                    if (f.getName().endsWith(".log")) {
                        try {
                            List<String> lines = Files.readAllLines(f.toPath(), StandardCharsets.UTF_8);
                            int from = Math.max(0, lines.size() - 4);
                            o.addProperty("ffmpeg_log_tail", f.getName() + ": " + String.join(" | ", lines.subList(from, lines.size())));
                        } catch (Exception ignored) {}
                        break;
                    }
                }
            }
            o.add("files", files);
            return o;
        });
    }

    // ---------------------------------------------------------------- tools

    static JsonElement status(JsonObject a) throws Exception {
        return statusObj(Math.max(0, Math.min(30, J.i(a, "files", 6))));
    }

    static JsonElement config(JsonObject a) throws Exception {
        return client(() -> {
            Object cfg = cfgObj();
            JsonArray changed = new JsonArray();
            for (Map.Entry<String, String> e : CFG.entrySet()) {
                if (!J.has(a, e.getKey())) continue;
                Object cv = cfgValue(cfg, e.getValue());
                Object cur = get(cv);
                JsonElement je = a.get(e.getKey());
                Object v;
                if (cur instanceof Boolean) v = je.getAsBoolean();
                else if (cur instanceof Integer) v = je.getAsInt();
                else if (cur instanceof Double) v = je.getAsDouble();
                else if (cur instanceof Float) v = je.getAsFloat();
                else v = je.getAsString();
                set(cv, v);
                changed.add(e.getKey());
            }
            saveCfg(cfg);
            JsonObject o = new JsonObject();
            o.add("changed", changed);
            o.add("settings", settings(cfg));
            return o;
        });
    }

    static JsonElement start(JsonObject a) throws Exception {
        String name = J.s(a, "name", null);
        boolean hide = J.b(a, "hide_gui", true);
        int frames = J.i(a, "frames", 0);
        JsonObject res = client(() -> {
            if (recording()) throw new IllegalStateException("Minema is already recording");
            Minecraft mc = Minecraft.getMinecraft();
            if (mc.world == null) throw new IllegalStateException("No world open");
            if (mc.currentScreen != null) mc.displayGuiScreen(null);
            Object cfg = cfgObj();
            int f = frames;
            if (f <= 0 && J.has(a, "seconds")) {
                double fps = ((Number) get(cfgValue(cfg, "frameRate"))).doubleValue();
                f = (int) Math.round(J.d(a, "seconds", 0) * fps);
            }
            if (f > 0) {
                Object lim = cfgValue(cfg, "frameLimit");
                restoreFrameLimit = (Integer) get(lim);
                set(lim, f);
            }
            if (name != null && !name.trim().isEmpty()) {
                Field cn = videoHandler.getDeclaredField("customName");
                cn.setAccessible(true);
                cn.set(null, name.trim().replaceAll("[\\\\/:*?\"<>|]", "_"));
            }
            String camFile = J.s(a, "camera_file", null);
            int camSamples = camFile == null ? 0 : com.serial.mcpbridge.client.CamPlayer.load(camFile);
            restoreHideGui = mc.gameSettings.hideGUI;
            mc.gameSettings.hideGUI = hide;
            try {
                api.getMethod("toggleRecording", boolean.class).invoke(null, true);
            } catch (java.lang.reflect.InvocationTargetException ex) {
                Throwable c = ex.getCause();
                String msg = c instanceof Exception ? String.valueOf(api.getMethod("getMessage", Exception.class).invoke(null, c)) : String.valueOf(c);
                restoreNow();
                throw new IllegalStateException("Minema failed to start: " + msg);
            }
            if (!recording()) {
                restoreNow();
                throw new IllegalStateException("Minema did not start (see game log)");
            }
            wasRecording = true;
            JsonObject o = new JsonObject();
            o.addProperty("recording", true);
            if (camFile != null) {
                com.serial.mcpbridge.client.CamPlayer.start(J.s(a, "sync_record", null), (float) J.d(a, "sync_offset", 0),
                        J.s(a, "frame_log", null), J.i(a, "end_padding", 4), MinemaTools::stopFromClient);
                o.addProperty("camera_samples", camSamples);
            }
            if (f > 0) o.addProperty("frame_limit", f);
            Object sess = session.getField("singleton").get(null);
            Object fn = session.getMethod("getFilename").invoke(sess);
            if (fn != null) { o.addProperty("file_name", String.valueOf(fn)); lastName = String.valueOf(fn); }
            return o;
        });
        JsonArray cmds = J.arr(a, "commands");
        if (cmds != null && cmds.size() > 0) {
            String asPlayer = J.s(a, "as_player", null);
            JsonArray out = Ctx.main(() -> {
                JsonArray arr = new JsonArray();
                for (JsonElement c : cmds) arr.add(CoreTools.exec(a, c.getAsString(), asPlayer));
                return arr;
            });
            res.add("commands", out);
        }
        return res;
    }

    static JsonElement stop(JsonObject a) throws Exception {
        boolean was = client(() -> {
            boolean r = recording();
            if (r) api.getMethod("toggleRecording", boolean.class).invoke(null, false);
            restoreNow();
            return r;
        });
        Thread.sleep(1500); // let ffmpeg finish the file
        JsonObject o = statusObj(6).getAsJsonObject();
        o.addProperty("stopped", was);
        return o;
    }

    static JsonElement waitRec(JsonObject a) throws Exception {
        long until = System.currentTimeMillis() + (long) (Math.max(1, Math.min(300, J.d(a, "timeout_seconds", 120))) * 1000);
        while (System.currentTimeMillis() < until) {
            if (!client(MinemaTools::recording)) break;
            Thread.sleep(500);
        }
        boolean rec = client(MinemaTools::recording);
        if (!rec) Thread.sleep(1500);
        JsonObject o = statusObj(6).getAsJsonObject();
        o.addProperty("finished", !rec);
        return o;
    }

    private static void restoreNow() {
        try {
            if (restoreFrameLimit != null) {
                set(cfgValue(cfgObj(), "frameLimit"), restoreFrameLimit);
                restoreFrameLimit = null;
            }
        } catch (Exception ex) {
            McpBridge.LOG.warn("MCP Bridge: could not restore Minema frame limit", ex);
        }
        if (restoreHideGui != null) {
            Minecraft.getMinecraft().gameSettings.hideGUI = restoreHideGui;
            restoreHideGui = null;
        }
        wasRecording = false;
    }

    /** Restores temporary settings when a take ends by itself (frame limit). */
    public static final class Listener {
        @SubscribeEvent
        public void onTick(TickEvent.ClientTickEvent e) {
            if (e.phase != TickEvent.Phase.END || !wasRecording) return;
            try {
                if (!recording()) restoreNow();
            } catch (Exception ignored) {}
        }
    }
}
