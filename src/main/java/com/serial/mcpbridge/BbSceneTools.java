package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import mchorse.blockbuster.CommonProxy;
import mchorse.blockbuster.recording.RecordUtils;
import mchorse.blockbuster.recording.scene.Replay;
import mchorse.blockbuster.recording.scene.Scene;
import mchorse.metamorph.api.MorphManager;
import mchorse.metamorph.api.morphs.AbstractMorph;
import net.minecraft.nbt.JsonToNBT;
import net.minecraft.nbt.NBTTagCompound;
import net.minecraft.world.WorldServer;
import net.minecraftforge.fml.common.Loader;

import java.util.Map;

/** Blockbuster scenes: list, get, save, add actors, playback control and whole-scene setup. */
public final class BbSceneTools {
    private BbSceneTools() {}

    public static void register(ToolRegistry r) {
        r.add("bb_scene_list", "List Blockbuster scenes (files and loaded ones with playing state) and recordings.",
                "{'type':'object','properties':{}}", BbSceneTools::list);

        r.add("bb_scene_get", "Get a Blockbuster scene as SNBT (title, loops, start/stop commands, audio, replays with record id, actor name, morph, flags) plus a short summary. Edit the SNBT and send it back with bb_scene_save.",
                "{'type':'object','properties':{'name':{'type':'string'}," + CoreTools.DIM + "},'required':['name']}", BbSceneTools::get);

        r.add("bb_scene_save", "Create or overwrite a Blockbuster scene from SNBT (same structure as bb_scene_get returns). ",
                "{'type':'object','properties':{'name':{'type':'string'},'snbt':{'type':'string'}," + CoreTools.DIM + "},'required':['name','snbt']}", BbSceneTools::save);

        r.add("bb_scene_add_actor",
                "Add an actor (replay) to a scene, creating the scene if needed. record = recording id (file name) the actor plays. morph_snbt = Metamorph morph NBT, e.g. {Name:\"blockbuster.fred\"} or {Name:\"blockbuster.alex\",Skin:\"blockbuster:textures/entity/alex.png\"} or {Name:\"Zombie\"}.",
                "{'type':'object','properties':{'scene':{'type':'string'},'record':{'type':'string'},'actor_name':{'type':'string'},'morph_snbt':{'type':'string'},'invincible':{'type':'boolean'},'invisible':{'type':'boolean'}," + CoreTools.DIM + "},'required':['scene','record']}",
                BbSceneTools::addActor);

        r.add("bb_scene_control", "Control scene playback: play, stop, toggle, loop, goto (needs tick). Also sets scene flags: set_loops, set_title, set_start_command, set_stop_command via value.",
                "{'type':'object','properties':{'name':{'type':'string'},'action':{'type':'string','enum':['play','stop','toggle','loop','goto','set_loops','set_title','set_start_command','set_stop_command']},'tick':{'type':'integer'},'value':{'type':'string'}," + CoreTools.DIM + "},'required':['name','action']}",
                BbSceneTools::control);

        r.add("bb_scene_build",
                "Create/replace a Blockbuster scene with the given actors. actors: [{record, name?, morph_snbt?, invisible?}]. Scene must not be playing.",
                "{'type':'object','properties':{'name':{'type':'string'},'actors':{'type':'array','items':{'type':'object'}},'start_command':{'type':'string'},'stop_command':{'type':'string'}},'required':['name','actors']}",
                BbSceneTools::sceneBuild);
    }

    static JsonElement list(JsonObject a) {
        JsonObject o = new JsonObject();
        o.add("scene_files", J.strs(CommonProxy.scenes.sceneFiles()));
        JsonArray loaded = new JsonArray();
        for (Map.Entry<String, Scene> e : CommonProxy.scenes.getScenes().entrySet()) {
            JsonObject s = new JsonObject();
            s.addProperty("id", e.getKey());
            s.addProperty("title", e.getValue().title);
            s.addProperty("playing", e.getValue().playing);
            s.addProperty("replays", e.getValue().replays.size());
            loaded.add(s);
        }
        o.add("loaded_scenes", loaded);
        try {
            o.add("recordings", J.strs(RecordUtils.getReplays()));
        } catch (Throwable t) {
            o.addProperty("recordings_error", t.toString());
        }
        o.addProperty("aperture_installed", Loader.isModLoaded("aperture"));
        return o;
    }

    static Scene scene(String name, WorldServer w, boolean create) {
        Scene s = null;
        try {
            s = CommonProxy.scenes.get(name, w);
        } catch (Throwable ignored) {
        }
        if (s == null && create) {
            s = new Scene();
            s.setId(name);
            s.title = name;
        }
        if (s == null) throw new IllegalArgumentException("Scene not found: " + name + ". Existing: " + CommonProxy.scenes.sceneFiles());
        return s;
    }

    static JsonElement get(JsonObject a) {
        WorldServer w = Ctx.world(a);
        Scene s = scene(J.sreq(a, "name"), w, false);
        NBTTagCompound tag = new NBTTagCompound();
        s.toNBT(tag);
        JsonObject o = new JsonObject();
        o.addProperty("name", s.getId());
        o.addProperty("title", s.title);
        o.addProperty("loops", s.loops);
        o.addProperty("playing", s.playing);
        JsonArray reps = new JsonArray();
        for (Replay r : s.replays) {
            JsonObject j = new JsonObject();
            j.addProperty("record", r.id);
            j.addProperty("name", r.name);
            j.addProperty("morph", r.morph == null ? null : r.morph.name);
            j.addProperty("enabled", r.enabled);
            reps.add(j);
        }
        o.add("replays", reps);
        o.addProperty("snbt", tag.toString());
        return o;
    }

    static void store(String name, Scene s) throws Exception {
        s.setId(name);
        CommonProxy.scenes.save(name, s);
        Scene loaded = CommonProxy.scenes.getScenes().get(name);
        if (loaded != null && loaded != s && !loaded.playing) loaded.copy(s);
    }

    static JsonElement save(JsonObject a) throws Exception {
        String name = J.sreq(a, "name");
        Scene s = new Scene();
        s.fromNBT(JsonToNBT.getTagFromJson(J.sreq(a, "snbt")));
        store(name, s);
        JsonObject o = new JsonObject();
        o.addProperty("saved", name);
        o.addProperty("replays", s.replays.size());
        return o;
    }

    static JsonElement addActor(JsonObject a) throws Exception {
        WorldServer w = Ctx.world(a);
        String name = J.sreq(a, "scene");
        Scene s = scene(name, w, true);
        if (s.playing) throw new IllegalStateException("Scene is playing, stop it first");
        Replay r = new Replay(J.sreq(a, "record"));
        r.name = J.s(a, "actor_name", "");
        r.invincible = J.b(a, "invincible", true);
        r.invisible = J.b(a, "invisible", false);
        if (J.has(a, "morph_snbt")) {
            AbstractMorph m = MorphManager.INSTANCE.morphFromNBT(JsonToNBT.getTagFromJson(J.sreq(a, "morph_snbt")));
            if (m == null) throw new IllegalArgumentException("Unknown morph: " + J.sreq(a, "morph_snbt"));
            r.morph = m;
        }
        s.replays.add(r);
        store(name, s);
        JsonObject o = new JsonObject();
        o.addProperty("scene", name);
        o.addProperty("replays", s.replays.size());
        return o;
    }

    static JsonElement control(JsonObject a) throws Exception {
        WorldServer w = Ctx.world(a);
        String name = J.sreq(a, "name");
        String action = J.sreq(a, "action");
        switch (action) {
            case "play":
            case "stop":
            case "toggle":
            case "loop":
                return CoreTools.exec(a, "scene " + action + " " + name, null);
            case "goto": {
                Scene s = scene(name, w, false);
                s.goTo(J.ireq(a, "tick"), true);
                break;
            }
            case "set_loops":
            case "set_title":
            case "set_start_command":
            case "set_stop_command": {
                Scene s = scene(name, w, false);
                String v = J.s(a, "value", "");
                if (action.equals("set_loops")) s.loops = Boolean.parseBoolean(v);
                else if (action.equals("set_title")) s.title = v;
                else if (action.equals("set_start_command")) s.startCommand = v;
                else s.stopCommand = v;
                CommonProxy.scenes.save(name, s);
                break;
            }
            default:
                throw new IllegalArgumentException("Unknown action " + action);
        }
        JsonObject o = new JsonObject();
        o.addProperty("ok", true);
        return o;
    }

    static JsonElement sceneBuild(JsonObject a) throws Exception {
        WorldServer w = Ctx.world(a);
        String name = J.sreq(a, "name");
        Scene s = BbSceneTools.scene(name, w, true);
        if (s.playing) throw new IllegalStateException("Scene is playing, stop it first");
        s.replays.clear();
        for (JsonElement e : J.arr(a, "actors")) {
            JsonObject o = e.getAsJsonObject();
            Replay r = new Replay(J.sreq(o, "record"));
            r.name = J.s(o, "name", "");
            r.invincible = true;
            r.invisible = J.b(o, "invisible", false);
            if (J.has(o, "morph_snbt")) {
                AbstractMorph m = MorphManager.INSTANCE.morphFromNBT(JsonToNBT.getTagFromJson(J.sreq(o, "morph_snbt")));
                if (m == null) throw new IllegalArgumentException("Unknown morph: " + J.sreq(o, "morph_snbt"));
                r.morph = m;
            }
            s.replays.add(r);
        }
        s.loops = false;
        s.title = name;
        s.startCommand = J.s(a, "start_command", "");
        s.stopCommand = J.s(a, "stop_command", "");
        BbSceneTools.store(name, s);
        JsonObject o = new JsonObject();
        o.addProperty("scene", name);
        o.addProperty("replays", s.replays.size());
        return o;
    }
}
