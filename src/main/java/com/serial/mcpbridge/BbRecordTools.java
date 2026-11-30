package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import mchorse.blockbuster.CommonProxy;
import mchorse.blockbuster.recording.RecordUtils;
import mchorse.blockbuster.recording.actions.Action;
import mchorse.blockbuster.recording.actions.CommandAction;
import mchorse.blockbuster.recording.actions.EquipAction;
import mchorse.blockbuster.recording.actions.InteractBlockAction;
import mchorse.blockbuster.recording.actions.MorphAction;
import mchorse.blockbuster.recording.actions.SwipeAction;
import mchorse.blockbuster.recording.data.Frame;
import mchorse.blockbuster.recording.data.Record;
import mchorse.metamorph.api.MorphManager;
import mchorse.metamorph.api.morphs.AbstractMorph;
import net.minecraft.inventory.EntityEquipmentSlot;
import net.minecraft.item.ItemStack;
import net.minecraft.nbt.JsonToNBT;
import net.minecraft.util.math.BlockPos;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;

/** Blockbuster recordings: info, generated waypoint movement and per-tick frame files. */
public final class BbRecordTools {
    private BbRecordTools() {}

    public static void register(ToolRegistry r) {
        r.add("bb_record_info", "Info about a Blockbuster recording: length in ticks, delays, start/end position. sample_every > 0 also returns frames (x,y,z,yaw,pitch) every N ticks.",
                "{'type':'object','properties':{'name':{'type':'string'},'sample_every':{'type':'integer'}},'required':['name']}", BbRecordTools::recordInfo);

        r.add("bb_record_create",
                "Generate an actor recording (animation of movement) without recording it by hand. The actor walks through waypoints in order at speed blocks/tick (walk 0.216, sprint 0.28, sneak 0.065). "
                        + "Waypoint: {x,y,z, yaw?, pitch?, wait?: ticks to stand still at this point, ticks?: travel time from previous point (overrides speed), sneak?, sprint?}. "
                        + "Yaw follows movement direction unless set (0 = south/+z, 90 = west, 180 = north, 270 = east). 20 ticks = 1 second. Then add it to a scene with bb_scene_add_actor.",
                "{'type':'object','properties':{'name':{'type':'string'},'waypoints':{'type':'array','items':{'type':'object'}},'speed':{'type':'number'},'pre_delay':{'type':'integer'},'post_delay':{'type':'integer'},'overwrite':{'type':'boolean'}},'required':['name','waypoints']}",
                BbRecordTools::recordCreate);

        r.add("bb_record_frames",
                "Create a Blockbuster recording from a JSON file with raw per-tick frames. File: {frames:[[x,y,z,yaw,headYaw,pitch,bodyYaw,flags],...], actions:[{t, type:'swipe'|'morph'|'interact'|'command', morph?:snbt, pos?:[x,y,z], command?:str}]}. flags bit0 = airborne, bit1 = sneak, bit2 = sprint.",
                "{'type':'object','properties':{'name':{'type':'string'},'file':{'type':'string'},'pre_delay':{'type':'integer'},'post_delay':{'type':'integer'}},'required':['name','file']}",
                BbRecordTools::recordFrames);
    }

    static JsonElement recordInfo(JsonObject a) throws Exception {
        String name = J.sreq(a, "name");
        Record r = CommonProxy.manager.get(name);
        if (r == null) throw new IllegalArgumentException("Recording not found: " + name);
        JsonObject o = new JsonObject();
        o.addProperty("name", name);
        o.addProperty("length_ticks", r.getLength());
        o.addProperty("seconds", J.r2(r.getLength() / 20.0));
        o.addProperty("pre_delay", r.preDelay);
        o.addProperty("post_delay", r.postDelay);
        if (!r.frames.isEmpty()) {
            o.add("first", frame(r.frames.get(0), 0));
            o.add("last", frame(r.frames.get(r.frames.size() - 1), r.frames.size() - 1));
        }
        int every = J.i(a, "sample_every", 0);
        if (every > 0) {
            JsonArray fr = new JsonArray();
            for (int i = 0; i < r.frames.size() && fr.size() < 2000; i += every) fr.add(frame(r.frames.get(i), i));
            o.add("frames", fr);
        }
        return o;
    }

    private static JsonObject frame(Frame f, int tick) {
        JsonObject j = new JsonObject();
        j.addProperty("tick", tick);
        j.addProperty("x", J.r2(f.x));
        j.addProperty("y", J.r2(f.y));
        j.addProperty("z", J.r2(f.z));
        j.addProperty("yaw", J.r2(f.yaw));
        j.addProperty("pitch", J.r2(f.pitch));
        return j;
    }

    static JsonElement recordCreate(JsonObject a) throws Exception {
        String name = J.sreq(a, "name");
        if (!name.matches("[A-Za-z0-9_\\-.]+")) throw new IllegalArgumentException("Recording name may contain only letters, digits, _ - .");
        if (!J.b(a, "overwrite", false) && RecordUtils.isReplayExists(name))
            throw new IllegalArgumentException("Recording " + name + " already exists (set overwrite=true)");
        JsonArray wps = J.arr(a, "waypoints");
        if (wps == null || wps.size() == 0) throw new IllegalArgumentException("waypoints required");
        double speed = J.d(a, "speed", 0.216);
        if (speed <= 0) throw new IllegalArgumentException("speed must be > 0");

        List<Frame> frames = new ArrayList<>();
        JsonObject first = wps.get(0).getAsJsonObject();
        double px = J.d(first, "x", 0), py = J.d(first, "y", 0), pz = J.d(first, "z", 0);
        float yaw = (float) J.d(first, "yaw", Double.NaN);
        if (Float.isNaN(yaw)) {
            yaw = 0;
            if (wps.size() > 1) {
                JsonObject n = wps.get(1).getAsJsonObject();
                yaw = yawTo(J.d(n, "x", px) - px, J.d(n, "z", pz) - pz, 0);
            }
        }
        float pitch = (float) J.d(first, "pitch", 0);
        boolean sneak = J.b(first, "sneak", false), sprint = J.b(first, "sprint", false);
        frames.add(mk(px, py, pz, yaw, pitch, 0, 0, 0, sneak, sprint));
        for (int k = 0; k < J.i(first, "wait", 0); k++) frames.add(mk(px, py, pz, yaw, pitch, 0, 0, 0, sneak, sprint));

        for (int i = 1; i < wps.size(); i++) {
            JsonObject wp = wps.get(i).getAsJsonObject();
            double tx = J.d(wp, "x", px), ty = J.d(wp, "y", py), tz = J.d(wp, "z", pz);
            sneak = J.b(wp, "sneak", sneak);
            sprint = J.b(wp, "sprint", sprint);
            double dx = tx - px, dy = ty - py, dz = tz - pz;
            double dist = Math.sqrt(dx * dx + dy * dy + dz * dz);
            int ticks = J.has(wp, "ticks") ? Math.max(1, J.i(wp, "ticks", 1)) : Math.max(1, (int) Math.ceil(dist / speed));
            float moveYaw = dist > 1e-4 ? yawTo(dx, dz, yaw) : yaw;
            float endYaw = J.has(wp, "yaw") ? (float) J.d(wp, "yaw", moveYaw) : moveYaw;
            float endPitch = (float) J.d(wp, "pitch", pitch);
            float startYaw = yaw;
            // turn smoothly into the new direction during the first ticks
            int turnTicks = Math.min(ticks, 5);
            for (int t = 1; t <= ticks; t++) {
                double f = (double) t / ticks;
                double x = px + dx * f, y = py + dy * f, z = pz + dz * f;
                float cy = t <= turnTicks ? lerpAngle(startYaw, moveYaw, (float) t / turnTicks) : moveYaw;
                if (t == ticks) cy = endYaw;
                float cp = (float) (pitch + (endPitch - pitch) * f);
                frames.add(mk(x, y, z, cy, cp, dx / ticks, dy / ticks, dz / ticks, sneak, sprint));
            }
            px = tx;
            py = ty;
            pz = tz;
            yaw = endYaw;
            pitch = endPitch;
            for (int k = 0; k < J.i(wp, "wait", 0); k++) frames.add(mk(px, py, pz, yaw, pitch, 0, 0, 0, sneak, sprint));
        }
        if (frames.size() > 20 * 60 * 30) throw new IllegalArgumentException("Recording too long (max 30 minutes)");

        Record r = new Record(name);
        r.frames.addAll(frames);
        r.preDelay = J.i(a, "pre_delay", 0);
        r.postDelay = J.i(a, "post_delay", 0);
        r.fillMissingActions();
        File file = RecordUtils.replayFile(name);
        if (file.getParentFile() != null) file.getParentFile().mkdirs();
        r.save(file);
        CommonProxy.manager.records.remove(name);
        JsonObject o = new JsonObject();
        o.addProperty("name", name);
        o.addProperty("ticks", frames.size());
        o.addProperty("seconds", J.r2(frames.size() / 20.0));
        o.addProperty("file", file.getAbsolutePath());
        return o;
    }

    private static float yawTo(double dx, double dz, float fallback) {
        if (Math.abs(dx) < 1e-6 && Math.abs(dz) < 1e-6) return fallback;
        return (float) Math.toDegrees(Math.atan2(-dx, dz));
    }

    private static float lerpAngle(float a, float b, float t) {
        float d = ((b - a) % 360 + 540) % 360 - 180;
        return a + d * t;
    }

    private static Frame mk(double x, double y, double z, float yaw, float pitch, double mx, double my, double mz,
                            boolean sneak, boolean sprint) {
        Frame f = new Frame();
        f.x = x;
        f.y = y;
        f.z = z;
        f.yaw = yaw;
        f.yawHead = yaw;
        f.bodyYaw = yaw;
        f.hasBodyYaw = true;
        f.pitch = pitch;
        f.motionX = mx;
        f.motionY = my;
        f.motionZ = mz;
        f.onGround = true;
        f.isSneaking = sneak;
        f.isSprinting = sprint;
        return f;
    }

    static JsonElement recordFrames(JsonObject a) throws Exception {
        String name = J.sreq(a, "name");
        if (!name.matches("[A-Za-z0-9_\\-.]+")) throw new IllegalArgumentException("bad name");
        String txt = new String(Files.readAllBytes(new File(J.sreq(a, "file")).toPath()), StandardCharsets.UTF_8);
        JsonObject d = new JsonParser().parse(txt).getAsJsonObject();
        JsonArray fr = d.getAsJsonArray("frames");
        if (fr == null || fr.size() == 0) throw new IllegalArgumentException("no frames");
        Record r = new Record(name);
        Frame prev = null;
        for (JsonElement e : fr) {
            JsonArray v = e.getAsJsonArray();
            Frame f = new Frame();
            f.x = v.get(0).getAsDouble();
            f.y = v.get(1).getAsDouble();
            f.z = v.get(2).getAsDouble();
            f.yaw = v.get(3).getAsFloat();
            f.yawHead = v.size() > 4 ? v.get(4).getAsFloat() : f.yaw;
            f.pitch = v.size() > 5 ? v.get(5).getAsFloat() : 0;
            f.bodyYaw = v.size() > 6 ? v.get(6).getAsFloat() : f.yaw;
            f.hasBodyYaw = true;
            int flags = v.size() > 7 ? v.get(7).getAsInt() : 0;
            f.onGround = (flags & 1) == 0;
            f.isAirBorne = (flags & 1) != 0;
            f.isSneaking = (flags & 2) != 0;
            f.isSprinting = (flags & 4) != 0;
            if (prev != null) {
                f.motionX = f.x - prev.x;
                f.motionY = f.y - prev.y;
                f.motionZ = f.z - prev.z;
            }
            r.frames.add(f);
            prev = f;
        }
        r.preDelay = J.i(a, "pre_delay", 0);
        r.postDelay = J.i(a, "post_delay", 0);
        r.fillMissingActions();
        int nAct = 0;
        JsonArray acts = d.getAsJsonArray("actions");
        if (acts != null) for (JsonElement e : acts) {
            JsonObject o = e.getAsJsonObject();
            int t = J.ireq(o, "t");
            if (t < 0 || t >= r.frames.size()) continue;
            String type = J.sreq(o, "type");
            Action act;
            switch (type) {
                case "swipe": act = new SwipeAction(); break;
                case "morph": {
                    AbstractMorph m = MorphManager.INSTANCE.morphFromNBT(JsonToNBT.getTagFromJson(J.sreq(o, "morph")));
                    if (m == null) throw new IllegalArgumentException("Unknown morph " + J.sreq(o, "morph"));
                    act = new MorphAction(m);
                    break;
                }
                case "interact": {
                    JsonArray p = J.arr(o, "pos");
                    act = new InteractBlockAction(new BlockPos(p.get(0).getAsInt(), p.get(1).getAsInt(), p.get(2).getAsInt()));
                    break;
                }
                case "command": act = new CommandAction(J.sreq(o, "command")); break;
                case "equip": {
                    EntityEquipmentSlot sl = EntityEquipmentSlot.fromString(J.s(o, "slot", "mainhand"));
                    String it = J.s(o, "item", "");
                    ItemStack st = it.isEmpty() ? ItemStack.EMPTY : new ItemStack(JsonToNBT.getTagFromJson(it));
                    act = new EquipAction((byte) sl.getSlotIndex(), st);
                    break;
                }
                default: throw new IllegalArgumentException("Unknown action type " + type);
            }
            r.addAction(t, act);
            nAct++;
        }
        File file = RecordUtils.replayFile(name);
        if (file.getParentFile() != null) file.getParentFile().mkdirs();
        r.save(file);
        CommonProxy.manager.records.remove(name);
        JsonObject o = new JsonObject();
        o.addProperty("name", name);
        o.addProperty("ticks", r.frames.size());
        o.addProperty("actions", nAct);
        return o;
    }
}
