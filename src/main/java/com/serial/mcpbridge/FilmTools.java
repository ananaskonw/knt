package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import net.minecraftforge.fml.common.FMLCommonHandler;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

/** Film production helpers: camera playback status, game quit and client video settings. */
public final class FilmTools {
    private FilmTools() {}

    public static void register(ToolRegistry r) {
        if (FMLCommonHandler.instance().getSide().isClient()) {
            r.add("film_cam_status", "Status of the camera path player (active, sync mode, current tick, logged frames).",
                    "{'type':'object','properties':{'stop':{'type':'boolean'}}}", false, FilmTools::camStatus);
            r.add("game_quit", "Save and quit the current world (and optionally shut the game down). autoload_folder = save folder name to open automatically at the next main menu (after a restart). The MCP connection drops when the world closes.",
                    "{'type':'object','properties':{'shutdown':{'type':'boolean'},'autoload_folder':{'type':'string'}}}", false, FilmTools::gameQuit);
            r.add("film_client_settings", "Read/change client video settings: gamma (0..1, higher = brighter), render_distance, clouds (0 off,1 fast,2 fancy), fancy (bool), smooth_lighting (0..2), entity_shadows (bool), particles (0 all..2 minimal), fov. Returns current values.",
                    "{'type':'object','properties':{'gamma':{'type':'number'},'render_distance':{'type':'integer'},'clouds':{'type':'integer'},'fancy':{'type':'boolean'},'smooth_lighting':{'type':'integer'},'entity_shadows':{'type':'boolean'},'particles':{'type':'integer'},'fov':{'type':'number'},'time':{'type':'number','description':'client-side forced world time for rendering (sky/light); <0 clears'},'fog_density':{'type':'number','description':'EXP2 fog density, <=0 clears (e.g. 0.02 light mist, 0.08 thick)'},'fog_color':{'type':'array','items':{'type':'number'}}}}",
                    false, FilmTools::clientSettings);
        }
    }

    static JsonElement clientSettings(JsonObject a) throws Exception {
        return MinemaTools.clientCall(() -> {
            net.minecraft.client.Minecraft mc = net.minecraft.client.Minecraft.getMinecraft();
            net.minecraft.client.settings.GameSettings g = mc.gameSettings;
            boolean reload = false;
            if (J.has(a, "gamma")) g.gammaSetting = (float) J.d(a, "gamma", 0.5);
            if (J.has(a, "render_distance")) { g.renderDistanceChunks = J.i(a, "render_distance", 12); reload = true; }
            if (J.has(a, "clouds")) g.clouds = J.i(a, "clouds", 2);
            if (J.has(a, "fancy")) { g.fancyGraphics = J.b(a, "fancy", true); reload = true; }
            if (J.has(a, "smooth_lighting")) { g.ambientOcclusion = J.i(a, "smooth_lighting", 2); reload = true; }
            if (J.has(a, "entity_shadows")) g.entityShadows = J.b(a, "entity_shadows", true);
            if (J.has(a, "particles")) g.particleSetting = J.i(a, "particles", 0);
            if (J.has(a, "fov")) g.fovSetting = (float) J.d(a, "fov", 70);
            if (J.has(a, "time")) com.serial.mcpbridge.client.CamPlayer.forcedTime = (long) J.d(a, "time", -1);
            if (J.has(a, "fog_density")) com.serial.mcpbridge.client.CamPlayer.fogDensity = (float) J.d(a, "fog_density", -1);
            if (J.has(a, "fog_color")) { com.google.gson.JsonArray fc = a.getAsJsonArray("fog_color"); com.serial.mcpbridge.client.CamPlayer.fogR = fc.get(0).getAsFloat(); com.serial.mcpbridge.client.CamPlayer.fogG = fc.get(1).getAsFloat(); com.serial.mcpbridge.client.CamPlayer.fogB = fc.get(2).getAsFloat(); }
            if (reload) mc.renderGlobal.loadRenderers();
            g.saveOptions();
            JsonObject o = new JsonObject();
            o.addProperty("gamma", g.gammaSetting);
            o.addProperty("render_distance", g.renderDistanceChunks);
            o.addProperty("clouds", g.clouds);
            o.addProperty("fancy", g.fancyGraphics);
            o.addProperty("smooth_lighting", g.ambientOcclusion);
            o.addProperty("entity_shadows", g.entityShadows);
            o.addProperty("particles", g.particleSetting);
            o.addProperty("fov", g.fovSetting);
            o.addProperty("time", com.serial.mcpbridge.client.CamPlayer.forcedTime);
            o.addProperty("fog_density", com.serial.mcpbridge.client.CamPlayer.fogDensity);
            return o;
        });
    }

    static JsonElement gameQuit(JsonObject a) throws Exception {
        String folder = J.s(a, "autoload_folder", null);
        if (folder != null) {
            File af = com.serial.mcpbridge.client.AutoLoad.file();
            af.getParentFile().mkdirs();
            Files.write(af.toPath(), folder.getBytes(StandardCharsets.UTF_8));
        }
        boolean sd = J.b(a, "shutdown", false);
        Thread t = new Thread(() -> {
            try { Thread.sleep(700); } catch (InterruptedException ignored) {}
            net.minecraft.client.Minecraft.getMinecraft().addScheduledTask(() -> com.serial.mcpbridge.client.AutoLoad.quitWorld(sd));
        }, "mcpbridge-quit");
        t.setDaemon(true);
        t.start();
        JsonObject o = new JsonObject();
        o.addProperty("quitting", true);
        o.addProperty("shutdown", sd);
        if (folder != null) o.addProperty("autoload", folder);
        return o;
    }

    static JsonElement camStatus(JsonObject a) throws Exception {
        return MinemaTools.clientCall(() -> {
            if (J.b(a, "stop", false)) com.serial.mcpbridge.client.CamPlayer.stop();
            return com.serial.mcpbridge.client.CamPlayer.status();
        });
    }
}
