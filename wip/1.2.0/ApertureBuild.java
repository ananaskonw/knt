package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import mchorse.aperture.camera.data.InterpolationType;
import mchorse.mclib.utils.Interpolation;
import mchorse.mclib.utils.keyframes.KeyframeEasing;
import mchorse.mclib.utils.keyframes.KeyframeInterpolation;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;

/** Turns a simple shot list into a native Aperture camera profile (plain JSON, validated later by Aperture's own parser). */
final class ApertureBuild {
    private ApertureBuild() {}

    static final String[] CHANNELS = {"x", "y", "z", "yaw", "pitch", "roll", "fov", "distance"};
    private static final String[] COMPONENTS = {"x", "y", "z", "yaw", "pitch", "roll", "fov"};

    /** JSON object reader that remembers which keys were asked for, so unknown keys can be rejected with the list of valid ones. */
    static final class Spec {
        final JsonObject o;
        final String where;
        final Set<String> known = new TreeSet<>();

        Spec(JsonElement e, String where) {
            if (e == null || !e.isJsonObject()) throw new IllegalArgumentException(where + " must be an object");
            this.o = e.getAsJsonObject();
            this.where = where;
        }

        boolean has(String k) {
            known.add(k);
            return J.has(o, k);
        }

        JsonElement el(String k) {
            return has(k) ? o.get(k) : null;
        }

        double d(String k, double def) {
            if (!has(k)) return def;
            try {
                return o.get(k).getAsDouble();
            } catch (RuntimeException ex) {
                throw new IllegalArgumentException(where + ": " + k + " must be a number");
            }
        }

        String s(String k, String def) {
            return has(k) ? o.get(k).getAsString() : def;
        }

        boolean b(String k, boolean def) {
            return has(k) ? o.get(k).getAsBoolean() : def;
        }

        void done() {
            for (Map.Entry<String, JsonElement> e : o.entrySet()) {
                if (!known.contains(e.getKey())) {
                    throw new IllegalArgumentException(where + ": unknown key " + e.getKey() + ". Valid keys here: " + String.join(", ", known));
                }
            }
        }
    }

    // ---------------------------------------------------------------- profile

    /** args: shots (required), modifiers (profile wide), fov (default for every shot). Returns {curves, modifiers, fixtures}. */
    static JsonObject build(JsonObject a) {
        JsonArray shots = J.arr(a, "shots");
        if (shots == null || shots.size() == 0) throw new IllegalArgumentException("shots must be a non-empty array, e.g. [{type:static, pos:[0,70,0], look_at:[5,65,5], seconds:3}]");
        double fov = J.d(a, "fov", 70);
        JsonArray fixtures = new JsonArray();
        for (int i = 0; i < shots.size(); i++) fixtures.add(shot(shots.get(i), "shots[" + i + "]", fov));
        JsonObject p = new JsonObject();
        p.add("curves", new JsonObject());
        p.add("modifiers", modifiers(a.get("modifiers"), "modifiers"));
        p.add("fixtures", fixtures);
        return p;
    }

    private static String shotType(Spec s) {
        String t = s.s("type", null);
        if (t == null) {
            if (J.has(s.o, "points")) t = "path";
            else if (J.has(s.o, "keys") || J.has(s.o, "channels")) t = "keyframe";
            else if (J.has(s.o, "samples")) t = "samples";
            else if (J.has(s.o, "center")) t = "orbit";
            else if (J.has(s.o, "to") || J.has(s.o, "distance")) t = "dolly";
            else if (J.has(s.o, "frames")) t = "manual";
            else if (J.has(s.o, "pos")) t = "static";
            else t = "hold";
        }
        switch (t.toLowerCase()) {
            case "static": case "idle": case "still": return "idle";
            case "path": return "path";
            case "dolly": case "push": case "pull": return "dolly";
            case "orbit": case "circular": case "circle": return "circular";
            case "keyframe": case "keyframes": case "keys": return "keyframe";
            case "samples": return "samples";
            case "hold": case "null": case "freeze": return "null";
            case "manual": return "manual";
            default:
                throw new IllegalArgumentException(s.where + ": unknown type " + t + ". Use static, path, dolly, orbit, keyframe, samples, hold or manual");
        }
    }

    private static JsonObject shot(JsonElement e, String where, double defFov) {
        Spec s = new Spec(e, where);
        String type = shotType(s);
        JsonObject f = new JsonObject();
        f.addProperty("type", type.equals("samples") ? "keyframe" : type);
        f.addProperty("name", s.s("name", ""));
        f.addProperty("color", (int) s.d("color", 0));
        long duration = -1;
        if (s.has("duration")) duration = Math.round(s.d("duration", 0));
        else if (s.has("seconds")) duration = Math.round(s.d("seconds", 0) * 20);
        if ((s.has("duration") || s.has("seconds")) && duration < 1) throw new IllegalArgumentException(where + ": duration must be at least 1 tick");
        f.addProperty("duration", duration);
        JsonArray mods = modifiers(s.el("modifiers"), where + ".modifiers");
        f.add("modifiers", mods);

        boolean aims = type.equals("idle") || type.equals("dolly") || type.equals("path") || type.equals("keyframe");
        if (!aims && J.has(s.o, "look_at")) {
            throw new IllegalArgumentException(where + ": look_at does not apply to " + type + " shots (an orbit looks at its center; use a look modifier {type:look, at:[x,y,z]} to aim elsewhere)");
        }
        double[] target = aims && s.has("look_at") ? vec(s.o.get("look_at"), where + ".look_at") : null;
        boolean track = aims && s.b("track", true);
        boolean moving = false;
        switch (type) {
            case "idle":
                f.add("position", position(pose(s, where, defFov, target, null)));
                break;
            case "dolly":
                dolly(s, f, where, defFov, target);
                moving = true;
                break;
            case "circular":
                orbit(s, f, where, defFov, mods);
                break;
            case "path":
                path(s, f, where, defFov, target);
                moving = true;
                break;
            case "keyframe":
                duration = keyframe(s, f, where, defFov, target, duration);
                moving = true;
                break;
            case "samples":
                duration = samples(s, f, where, defFov, duration);
                break;
            case "null":
                f.addProperty("previous", s.b("previous", true));
                break;
            case "manual":
                if (!s.has("frames") || !s.o.get("frames").isJsonArray()) {
                    throw new IllegalArgumentException(where + ": manual needs frames = one array per tick of render frames [x,y,z,yaw,pitch,roll,fov,partial]. For one sample per tick use type samples");
                }
                f.addProperty("speed", s.d("speed", 1));
                f.addProperty("shift", (int) s.d("shift", 0));
                f.add("frames", s.o.get("frames"));
                if (duration < 1) duration = Math.max(1, s.o.getAsJsonArray("frames").size());
                break;
            default:
                throw new IllegalStateException(type);
        }
        if (duration < 1) throw new IllegalArgumentException(where + ": give duration (ticks, 20 per second) or seconds");
        f.addProperty("duration", duration);
        if (moving && target != null && track) {
            // exact per-frame aim at a fixed point; the stored point angles are only what the editor shows
            JsonObject look = new JsonObject();
            look.addProperty("type", "look");
            look.addProperty("atBlock", true);
            look.add("block", point(target[0], target[1], target[2]));
            JsonArray withLook = new JsonArray();
            withLook.add(look);
            withLook.addAll(mods);
            f.add("modifiers", withLook);
        }
        JsonObject raw = s.has("native") ? J.obj(s.o, "native") : null;
        s.done();
        if (raw != null) for (Map.Entry<String, JsonElement> en : raw.entrySet()) f.add(en.getKey(), en.getValue());
        return f;
    }

    // ---------------------------------------------------------------- fixtures

    private static void dolly(Spec s, JsonObject f, String where, double defFov, double[] target) {
        double[] p = pose(s, where, defFov, target, null);
        f.add("position", position(p));
        double dist, yaw = p[3], pitch = p[4];
        if (s.has("to")) {
            double[] to = vec(s.o.get("to"), where + ".to");
            double dx = to[0] - p[0], dy = to[1] - p[1], dz = to[2] - p[2];
            dist = Math.sqrt(dx * dx + dy * dy + dz * dz);
            if (dist < 1e-6) throw new IllegalArgumentException(where + ": to equals pos, the dolly would not move");
            double[] dir = lookAngles(dx, dy, dz);
            yaw = dir[0];
            pitch = dir[1];
            s.has("distance");
            s.has("move_yaw");
            s.has("move_pitch");
        } else {
            if (!s.has("distance")) throw new IllegalArgumentException(where + ": dolly needs to [x,y,z] or distance (blocks along the view direction, negative = pull back)");
            dist = s.d("distance", 0);
            yaw = s.d("move_yaw", yaw);
            pitch = s.d("move_pitch", pitch);
        }
        f.addProperty("distance", dist);
        f.addProperty("interp", ease(s.s("ease", "LINEAR"), where + ".ease"));
        f.addProperty("yaw", yaw);
        f.addProperty("pitch", pitch);
    }

    private static void orbit(Spec s, JsonObject f, String where, double defFov, JsonArray mods) {
        if (!s.has("center")) throw new IllegalArgumentException(where + ": orbit needs center [x,y,z] (the point the camera circles and looks at)");
        double[] c = vec(s.o.get("center"), where + ".center");
        double radius, height, start;
        if (s.has("from")) {
            double[] from = vec(s.o.get("from"), where + ".from");
            double dx = from[0] - c[0], dz = from[2] - c[2];
            radius = Math.sqrt(dx * dx + dz * dz);
            height = from[1] - c[1];
            start = Math.toDegrees(Math.atan2(dz, dx));
            s.has("radius");
            s.has("height");
            s.has("start_angle");
        } else {
            radius = s.d("radius", 5);
            height = s.d("height", 0);
            start = s.d("start_angle", 0);
        }
        if (radius < 0.01) throw new IllegalArgumentException(where + ": orbit radius must be greater than 0");
        double pitch = s.d("pitch", Math.toDegrees(Math.atan2(height, radius)));
        f.add("start", point(c[0], c[1] + height, c[2]));
        f.addProperty("offset", start);
        f.addProperty("distance", radius);
        f.addProperty("circles", s.d("degrees", 360));
        f.addProperty("pitch", pitch);
        double fov = s.d("fov", defFov), roll = s.d("roll", 0);
        if (Math.abs(fov - 70) > 1e-6 || Math.abs(roll) > 1e-6) {
            // the native circular fixture always outputs fov 70 and roll 0
            JsonObject m = new JsonObject();
            m.addProperty("type", "angle");
            m.add("angle", angle(0, 0, roll, fov - 70));
            mods.add(m);
        }
    }

    private static void path(Spec s, JsonObject f, String where, double defFov, double[] target) {
        JsonArray pts = s.has("points") && s.o.get("points").isJsonArray() ? s.o.getAsJsonArray("points") : null;
        if (pts == null || pts.size() < 2) throw new IllegalArgumentException(where + ": path needs points = at least 2 of {pos:[x,y,z], look_at:[x,y,z] or yaw/pitch, fov, roll} (or [x,y,z,yaw,pitch,fov,roll])");
        double shotFov = s.d("fov", defFov), shotRoll = s.d("roll", 0);
        JsonArray out = new JsonArray();
        double[] prev = null;
        for (int i = 0; i < pts.size(); i++) {
            String w = where + ".points[" + i + "]";
            double[] p;
            JsonElement e = pts.get(i);
            if (e.isJsonArray()) {
                p = compact(e.getAsJsonArray(), w, shotFov, shotRoll, target);
            } else {
                Spec ps = new Spec(e, w);
                p = pose(ps, w, shotFov, target, shotRoll);
                ps.done();
            }
            if (prev != null && p[7] != 0) p[3] = near(p[3], prev[3]);
            prev = p;
            out.add(position(p));
        }
        f.add("points", out);
        String ip = pathInterp(s.s("interp", "hermite"), where + ".interp");
        f.addProperty("interpolation", ip);
        f.addProperty("interpolationAngle", pathInterp(s.s("interp_angle", ip), where + ".interp_angle"));
    }

    private static long keyframe(Spec s, JsonObject f, String where, double defFov, double[] target, long duration) {
        String defInterp = kfInterp(s.s("interp", "LINEAR"), where + ".interp");
        String defEasing = kfEasing(s.s("easing", "IN"), where + ".easing");
        Map<String, TreeMap<Long, JsonObject>> ch = new java.util.LinkedHashMap<>();
        for (String c : CHANNELS) ch.put(c, new TreeMap<>());
        long last = 0;
        JsonArray keys = s.has("keys") && s.o.get("keys").isJsonArray() ? s.o.getAsJsonArray("keys") : null;
        if (keys != null) {
            double prevYaw = Double.NaN;
            for (int i = 0; i < keys.size(); i++) {
                String w = where + ".keys[" + i + "]";
                Spec k = new Spec(keys.get(i), w);
                long t;
                if (k.has("t")) t = Math.round(k.d("t", 0));
                else if (k.has("tick")) t = Math.round(k.d("tick", 0));
                else if (k.has("s")) t = Math.round(k.d("s", 0) * 20);
                else throw new IllegalArgumentException(w + ": give t (ticks from the start of the shot) or s (seconds)");
                k.has("tick");
                k.has("s");
                if (t < 0) throw new IllegalArgumentException(w + ": t must not be negative");
                String ip = kfInterp(k.s("interp", defInterp), w + ".interp");
                String ea = kfEasing(k.s("easing", defEasing), w + ".easing");
                double[] pos = k.has("pos") ? vec(k.o.get("pos"), w + ".pos") : null;
                if (pos != null) {
                    put(ch, "x", t, pos[0], ip, ea, w);
                    put(ch, "y", t, pos[1], ip, ea, w);
                    put(ch, "z", t, pos[2], ip, ea, w);
                }
                double[] look = k.has("look_at") ? vec(k.o.get("look_at"), w + ".look_at") : target;
                boolean ownAngle = k.has("yaw") || k.has("pitch");
                k.has("pitch");
                if (ownAngle) {
                    if (k.has("yaw")) put(ch, "yaw", t, k.d("yaw", 0), ip, ea, w);
                    if (k.has("pitch")) put(ch, "pitch", t, k.d("pitch", 0), ip, ea, w);
                } else if (look != null) {
                    if (pos == null) throw new IllegalArgumentException(w + ": look_at needs pos in the same key");
                    double[] an = lookAngles(look[0] - pos[0], look[1] - pos[1], look[2] - pos[2]);
                    double yaw = Double.isNaN(prevYaw) ? an[0] : near(an[0], prevYaw);
                    prevYaw = yaw;
                    put(ch, "yaw", t, yaw, ip, ea, w);
                    put(ch, "pitch", t, an[1], ip, ea, w);
                }
                if (k.has("fov")) put(ch, "fov", t, k.d("fov", 70), ip, ea, w);
                if (k.has("roll")) put(ch, "roll", t, k.d("roll", 0), ip, ea, w);
                if (k.has("distance")) put(ch, "distance", t, k.d("distance", 0), ip, ea, w);
                k.done();
                last = Math.max(last, t);
            }
        }
        if (s.has("channels")) {
            Spec cs = new Spec(s.o.get("channels"), where + ".channels");
            for (String c : CHANNELS) {
                if (!cs.has(c)) continue;
                JsonArray arr = channel(cs.o.get(c), where + ".channels." + c, defInterp, defEasing);
                for (JsonElement ke : arr) {
                    JsonObject ko = ke.getAsJsonObject();
                    long t = ko.get("tick").getAsLong();
                    if (ch.get(c).put(t, ko) != null) throw new IllegalArgumentException(where + ".channels." + c + ": two keyframes at tick " + t);
                    last = Math.max(last, t);
                }
            }
            cs.done();
        }
        if (keys == null && !J.has(s.o, "channels")) throw new IllegalArgumentException(where + ": keyframe needs keys [{t, pos, look_at or yaw/pitch, fov, roll, interp, easing}] and/or channels {x:[[tick,value,interp,easing],...],...}");
        for (String c : new String[]{"x", "y", "z"}) {
            if (ch.get(c).isEmpty()) throw new IllegalArgumentException(where + ": no position keyframes. An empty channel would keep whatever the previous shot left; give pos in the first key");
        }
        if (ch.get("yaw").isEmpty() || ch.get("pitch").isEmpty()) {
            throw new IllegalArgumentException(where + ": no yaw/pitch keyframes; give look_at (per key or for the shot) or yaw and pitch in the first key");
        }
        // a cut must not inherit lens settings from the previous shot
        if (ch.get("fov").isEmpty()) ch.get("fov").put(0L, key(0, s.d("fov", defFov), defInterp, defEasing));
        else s.has("fov");
        if (ch.get("roll").isEmpty()) ch.get("roll").put(0L, key(0, s.d("roll", 0), defInterp, defEasing));
        else s.has("roll");
        for (String c : CHANNELS) {
            JsonArray arr = new JsonArray();
            for (JsonObject k : ch.get(c).values()) arr.add(k);
            f.add(c, arr);
        }
        return duration >= 1 ? duration : Math.max(1, last);
    }

    private static long samples(Spec s, JsonObject f, String where, double defFov, long duration) {
        JsonArray arr = s.has("samples") && s.o.get("samples").isJsonArray() ? s.o.getAsJsonArray("samples") : null;
        if (arr == null || arr.size() < 2) throw new IllegalArgumentException(where + ": samples needs at least 2 rows [x,y,z,yaw,pitch,fov,roll]");
        long every = Math.max(1, Math.round(s.d("every", 1)));
        double fov = s.d("fov", defFov), roll = s.d("roll", 0);
        JsonArray[] ch = new JsonArray[7];
        for (int c = 0; c < 7; c++) ch[c] = new JsonArray();
        boolean fovVaries = false, rollVaries = false;
        double[][] rows = new double[arr.size()][];
        for (int i = 0; i < arr.size(); i++) {
            String w = where + ".samples[" + i + "]";
            if (!arr.get(i).isJsonArray() || arr.get(i).getAsJsonArray().size() < 5) throw new IllegalArgumentException(w + " must be [x,y,z,yaw,pitch,fov,roll] (fov and roll optional)");
            double[] p = compact(arr.get(i).getAsJsonArray(), w, fov, roll, null);
            rows[i] = p;
            if (Math.abs(p[6] - rows[0][6]) > 1e-6) fovVaries = true;
            if (Math.abs(p[5] - rows[0][5]) > 1e-6) rollVaries = true;
        }
        for (int i = 0; i < rows.length; i++) {
            double[] p = rows[i];
            long t = i * every;
            ch[0].add(key(t, p[0], "LINEAR", "IN"));
            ch[1].add(key(t, p[1], "LINEAR", "IN"));
            ch[2].add(key(t, p[2], "LINEAR", "IN"));
            ch[3].add(key(t, p[3], "LINEAR", "IN"));
            ch[4].add(key(t, p[4], "LINEAR", "IN"));
            if (rollVaries || i == 0) ch[5].add(key(t, p[5], "LINEAR", "IN"));
            if (fovVaries || i == 0) ch[6].add(key(t, p[6], "LINEAR", "IN"));
        }
        for (int c = 0; c < 7; c++) f.add(CHANNELS[c], ch[c]);
        f.add("distance", new JsonArray());
        return duration >= 1 ? duration : Math.max(1, (rows.length - 1) * every);
    }

    private static void put(Map<String, TreeMap<Long, JsonObject>> ch, String c, long t, double v, String interp, String easing, String where) {
        if (ch.get(c).put(t, key(t, v, interp, easing)) != null) throw new IllegalArgumentException(where + ": a second " + c + " keyframe at tick " + t);
    }

    // ---------------------------------------------------------------- poses

    /** Returns {x, y, z, yaw, pitch, roll, fov, fromLookAt(1/0)}. */
    private static double[] pose(Spec s, String where, double defFov, double[] shotTarget, Double defRoll) {
        if (!s.has("pos")) throw new IllegalArgumentException(where + ": pos [x,y,z] (camera eye position) is required");
        double[] p = vec(s.o.get("pos"), where + ".pos");
        double[] out = new double[8];
        out[0] = p[0];
        out[1] = p[1];
        out[2] = p[2];
        boolean ownAngle = s.has("yaw") || s.has("pitch");
        s.has("pitch");
        double[] t = s.has("look_at") ? vec(s.o.get("look_at"), where + ".look_at") : shotTarget;
        if (ownAngle) {
            out[3] = s.d("yaw", 0);
            out[4] = s.d("pitch", 0);
        } else if (t != null) {
            double[] an = lookAngles(t[0] - p[0], t[1] - p[1], t[2] - p[2]);
            out[3] = an[0];
            out[4] = an[1];
            out[7] = 1;
        }
        out[5] = s.d("roll", defRoll == null ? 0 : defRoll);
        out[6] = s.d("fov", defFov);
        return out;
    }

    private static double[] compact(JsonArray a, String where, double defFov, double defRoll, double[] target) {
        if (a.size() < 3 || a.size() > 7 || a.size() == 4) throw new IllegalArgumentException(where + " must be [x,y,z], [x,y,z,yaw,pitch], [x,y,z,yaw,pitch,fov] or [x,y,z,yaw,pitch,fov,roll]");
        double[] v = new double[a.size()];
        for (int i = 0; i < v.length; i++) v[i] = a.get(i).getAsDouble();
        double[] out = new double[8];
        out[0] = v[0];
        out[1] = v[1];
        out[2] = v[2];
        if (v.length >= 5) {
            out[3] = v[3];
            out[4] = v[4];
        } else if (target != null) {
            double[] an = lookAngles(target[0] - v[0], target[1] - v[1], target[2] - v[2]);
            out[3] = an[0];
            out[4] = an[1];
            out[7] = 1;
        }
        out[6] = v.length >= 6 ? v[5] : defFov;
        out[5] = v.length >= 7 ? v[6] : defRoll;
        return out;
    }

    /** Minecraft angles for a direction: yaw 0 = south (+z), 90 = west (-x); pitch positive = down. */
    static double[] lookAngles(double dx, double dy, double dz) {
        double h = Math.sqrt(dx * dx + dz * dz);
        double yaw = h < 1e-9 ? 0 : Math.toDegrees(Math.atan2(-dx, dz));
        double pitch = -Math.toDegrees(Math.atan2(dy, h));
        return new double[]{yaw, pitch};
    }

    /** The angle equivalent to yaw that is closest to ref, so interpolation takes the short way round. */
    static double near(double yaw, double ref) {
        double d = (yaw - ref) % 360;
        if (d > 180) d -= 360;
        if (d < -180) d += 360;
        return ref + d;
    }

    static double[] vec(JsonElement e, String what) {
        if (e != null && e.isJsonObject()) {
            JsonObject o = e.getAsJsonObject();
            if (J.has(o, "x") && J.has(o, "y") && J.has(o, "z")) return new double[]{o.get("x").getAsDouble(), o.get("y").getAsDouble(), o.get("z").getAsDouble()};
        }
        if (e == null || !e.isJsonArray() || e.getAsJsonArray().size() != 3) throw new IllegalArgumentException(what + " must be [x,y,z]");
        JsonArray a = e.getAsJsonArray();
        try {
            return new double[]{a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsDouble()};
        } catch (RuntimeException ex) {
            throw new IllegalArgumentException(what + " must be three numbers [x,y,z]");
        }
    }

    static JsonObject point(double x, double y, double z) {
        JsonObject o = new JsonObject();
        o.addProperty("x", x);
        o.addProperty("y", y);
        o.addProperty("z", z);
        return o;
    }

    static JsonObject angle(double yaw, double pitch, double roll, double fov) {
        JsonObject o = new JsonObject();
        o.addProperty("yaw", (float) yaw);
        o.addProperty("pitch", (float) pitch);
        o.addProperty("roll", (float) roll);
        o.addProperty("fov", (float) fov);
        return o;
    }

    private static JsonObject position(double[] p) {
        JsonObject o = new JsonObject();
        o.add("point", point(p[0], p[1], p[2]));
        o.add("angle", angle(p[3], p[4], p[5], p[6]));
        return o;
    }

    static JsonObject key(long tick, double value, String interp, String easing) {
        JsonObject o = new JsonObject();
        o.addProperty("tick", tick);
        o.addProperty("value", value);
        o.addProperty("interp", interp);
        o.addProperty("easing", easing);
        o.addProperty("rx", 5F);
        o.addProperty("ry", 0F);
        o.addProperty("lx", 5F);
        o.addProperty("ly", 0F);
        return o;
    }

    /** Keyframe channel from [[tick,value,interp,easing],...] or native keyframe objects; sorted by tick. */
    static JsonArray channel(JsonElement e, String where, String defInterp, String defEasing) {
        if (e != null && e.isJsonObject() && J.arr(e.getAsJsonObject(), "keyframes") != null) e = e.getAsJsonObject().get("keyframes");
        if (e == null || !e.isJsonArray()) throw new IllegalArgumentException(where + " must be an array of [tick, value, interp, easing]");
        TreeMap<Long, JsonObject> sorted = new TreeMap<>();
        int i = 0;
        for (JsonElement k : e.getAsJsonArray()) {
            String w = where + "[" + (i++) + "]";
            JsonObject ko;
            if (k.isJsonArray()) {
                JsonArray ka = k.getAsJsonArray();
                if (ka.size() < 2) throw new IllegalArgumentException(w + " must be [tick, value, interp, easing]");
                ko = key(Math.round(ka.get(0).getAsDouble()), ka.get(1).getAsDouble(),
                        kfInterp(ka.size() > 2 ? ka.get(2).getAsString() : defInterp, w),
                        kfEasing(ka.size() > 3 ? ka.get(3).getAsString() : defEasing, w));
            } else if (k.isJsonObject()) {
                JsonObject src = k.getAsJsonObject();
                if (!J.has(src, "tick") || !J.has(src, "value")) throw new IllegalArgumentException(w + " needs tick and value");
                ko = key(Math.round(src.get("tick").getAsDouble()), src.get("value").getAsDouble(),
                        kfInterp(J.s(src, "interp", defInterp), w), kfEasing(J.s(src, "easing", defEasing), w));
                for (String h : new String[]{"rx", "ry", "lx", "ly"}) if (J.has(src, h)) ko.addProperty(h, src.get(h).getAsFloat());
            } else {
                throw new IllegalArgumentException(w + " must be [tick, value, interp, easing]");
            }
            if (sorted.put(ko.get("tick").getAsLong(), ko) != null) throw new IllegalArgumentException(w + ": two keyframes at the same tick");
        }
        JsonArray out = new JsonArray();
        for (JsonObject k : sorted.values()) out.add(k);
        return out;
    }

    // ---------------------------------------------------------------- names

    static String pathInterp(String v, String where) {
        String n = v.trim().toLowerCase();
        List<String> ok = new ArrayList<>();
        for (InterpolationType t : InterpolationType.values()) {
            if (t.name.equals(n)) return n;
            ok.add(t.name);
        }
        throw new IllegalArgumentException(where + ": unknown path interpolation " + v + ". Use one of: " + String.join(", ", ok));
    }

    static String ease(String v, String where) {
        String n = v.trim().toUpperCase();
        try {
            return Interpolation.valueOf(n).name();
        } catch (IllegalArgumentException ex) {
            List<String> ok = new ArrayList<>();
            for (Interpolation t : Interpolation.values()) ok.add(t.name());
            throw new IllegalArgumentException(where + ": unknown easing " + v + ". Use one of: " + String.join(", ", ok));
        }
    }

    static String kfInterp(String v, String where) {
        String n = v.trim().toUpperCase();
        try {
            return KeyframeInterpolation.valueOf(n).name();
        } catch (IllegalArgumentException ex) {
            List<String> ok = new ArrayList<>();
            for (KeyframeInterpolation t : KeyframeInterpolation.values()) ok.add(t.name());
            throw new IllegalArgumentException(where + ": unknown keyframe interpolation " + v + ". Use one of: " + String.join(", ", ok));
        }
    }

    static String kfEasing(String v, String where) {
        String n = v.trim().toUpperCase().replace("_", "");
        try {
            return KeyframeEasing.valueOf(n).name();
        } catch (IllegalArgumentException ex) {
            throw new IllegalArgumentException(where + ": unknown easing " + v + ". Use IN, OUT or INOUT");
        }
    }

    // ---------------------------------------------------------------- modifiers

    static JsonArray modifiers(JsonElement e, String where) {
        JsonArray out = new JsonArray();
        if (e == null || e.isJsonNull()) return out;
        if (!e.isJsonArray()) throw new IllegalArgumentException(where + " must be an array of {type:...}");
        int i = 0;
        for (JsonElement m : e.getAsJsonArray()) out.add(modifier(m, where + "[" + (i++) + "]"));
        return out;
    }

    /** Friendly keys are translated; every other key is passed through as a native Aperture key (the validator reports keys Aperture ignores). */
    private static JsonObject modifier(JsonElement e, String where) {
        if (e == null || !e.isJsonObject()) throw new IllegalArgumentException(where + " must be an object {type:...}");
        JsonObject src = e.getAsJsonObject();
        if (!J.has(src, "type")) throw new IllegalArgumentException(where + ": type is required (look, follow, orbit, shake, drag, translate, angle, math, remapper, dolly_zoom)");
        String type = src.get("type").getAsString().trim().toLowerCase();
        if (type.equals("look_at")) type = "look";
        if (type.equals("dollyzoom") || type.equals("zoom")) type = "dolly_zoom";
        JsonObject m = new JsonObject();
        m.addProperty("type", type);
        Set<String> eaten = new LinkedHashSet<>();
        Collections.addAll(eaten, "type", "envelope", "fade_in", "fade_out", "components");
        JsonObject env = envelope(src, where);
        if (env != null) m.add("envelope", env);
        if (J.has(src, "components")) m.addProperty("active", components(src.get("components"), where + ".components"));
        switch (type) {
            case "shake":
                if (!J.has(src, "components") && !J.has(src, "active")) m.addProperty("active", 24);
                m.addProperty("shake", (float) J.d(src, "shake", 6));
                m.addProperty("shakeAmount", (float) J.d(src, "amount", J.d(src, "shakeAmount", 0.5)));
                Collections.addAll(eaten, "shake", "amount", "shakeAmount");
                break;
            case "drag":
                if (!J.has(src, "components") && !J.has(src, "active")) m.addProperty("active", 127);
                break;
            case "math":
                if (!J.has(src, "expression")) throw new IllegalArgumentException(where + ": math needs expression (variables t o pt d p f v value x y z yaw pitch roll fov) and components");
                if (!J.has(src, "components") && !J.has(src, "active")) throw new IllegalArgumentException(where + ": math needs components, the values the expression replaces, e.g. [fov]");
                break;
            case "look":
                if (J.has(src, "at")) {
                    double[] p = vec(src.get("at"), where + ".at");
                    m.addProperty("atBlock", true);
                    m.add("block", point(p[0], p[1], p[2]));
                    eaten.add("at");
                } else if (!J.has(src, "selector") && !J.b(src, "forward", false) && !J.b(src, "atBlock", false)) {
                    throw new IllegalArgumentException(where + ": look needs selector (entity name or @e[...] selector), at [x,y,z] or forward true");
                }
                break;
            case "follow":
            case "orbit":
            case "tracker":
                if (!J.has(src, "selector")) throw new IllegalArgumentException(where + ": " + type + " needs selector (entity name or @e[...] selector)");
                break;
            case "translate":
                if (J.has(src, "offset") && !J.has(src, "translate")) {
                    double[] p = vec(src.get("offset"), where + ".offset");
                    m.add("translate", point(p[0], p[1], p[2]));
                    eaten.add("offset");
                }
                break;
            case "angle":
                if (!J.has(src, "angle")) {
                    m.add("angle", angle(J.d(src, "yaw", 0), J.d(src, "pitch", 0), J.d(src, "roll", 0), J.d(src, "fov", 0)));
                    Collections.addAll(eaten, "yaw", "pitch", "roll", "fov");
                }
                break;
            case "remapper":
                if (J.has(src, "keys")) {
                    m.addProperty("keyframes", true);
                    m.add("channel", channel(src.get("keys"), where + ".keys", "LINEAR", "IN"));
                    eaten.add("keys");
                } else if (!J.has(src, "expression") && !J.has(src, "channel")) {
                    throw new IllegalArgumentException(where + ": remapper needs keys [[tick, factor 0..1],...] or expression (variables t o pt d p f)");
                }
                break;
            default:
                break;
        }
        for (Map.Entry<String, JsonElement> en : src.entrySet()) {
            String k = en.getKey();
            if (eaten.contains(k)) continue;
            JsonElement v = en.getValue();
            // points may be written as [x,y,z]
            if (v.isJsonArray() && (k.equals("offset") || k.equals("block") || k.equals("translate"))) {
                double[] p = vec(v, where + "." + k);
                v = point(p[0], p[1], p[2]);
            } else if (k.equals("channel") && !type.equals("tracker")) {
                v = channel(v, where + ".channel", "LINEAR", "IN");
            }
            m.add(k, v);
        }
        if (!m.has("enabled")) m.addProperty("enabled", true);
        return m;
    }

    private static JsonObject envelope(JsonObject src, String where) {
        JsonObject in = J.obj(src, "envelope");
        boolean shorthand = J.has(src, "fade_in") || J.has(src, "fade_out");
        if (in == null && !shorthand) return null;
        JsonObject env = new JsonObject();
        env.addProperty("enabled", in == null || J.b(in, "enabled", true));
        double fadeIn = J.d(src, "fade_in", 0), fadeOut = J.d(src, "fade_out", 0);
        if (in != null) {
            Spec s = new Spec(in, where + ".envelope");
            s.has("enabled");
            fadeIn = s.d("fade_in", s.d("startDuration", fadeIn));
            fadeOut = s.d("fade_out", s.d("endDuration", fadeOut));
            env.addProperty("relative", s.b("relative", true));
            env.addProperty("startX", (float) s.d("start", s.d("startX", 0)));
            env.addProperty("endX", (float) s.d("end", s.d("endX", 0)));
            env.addProperty("interpolation", ease(s.s("ease", s.s("interpolation", "LINEAR")), where + ".envelope.ease"));
            if (s.has("keys") || s.has("channel")) {
                env.addProperty("keyframes", s.b("keyframes", true));
                env.add("channel", channel(s.has("keys") ? s.o.get("keys") : s.o.get("channel"), where + ".envelope.keys", "LINEAR", "IN"));
            } else {
                s.has("keyframes");
            }
            if (s.has("visible")) env.addProperty("visible", s.b("visible", false));
            s.done();
        }
        env.addProperty("startDuration", (float) fadeIn);
        env.addProperty("endDuration", (float) fadeOut);
        return env;
    }

    /** Bit mask of x y z yaw pitch roll fov (bits 0..6). */
    static int components(JsonElement e, String where) {
        if (e.isJsonPrimitive() && e.getAsJsonPrimitive().isNumber()) return e.getAsInt();
        List<String> names = new ArrayList<>();
        if (e.isJsonArray()) for (JsonElement x : e.getAsJsonArray()) names.add(x.getAsString());
        else if (e.isJsonPrimitive()) Collections.addAll(names, e.getAsString().split("[,\\s]+"));
        int mask = 0;
        for (String n : names) {
            String k = n.trim().toLowerCase();
            if (k.isEmpty()) continue;
            if (k.equals("position") || k.equals("pos")) { mask |= 7; continue; }
            if (k.equals("angle") || k.equals("rotation")) { mask |= 24; continue; }
            if (k.equals("all")) { mask |= 127; continue; }
            int bit = -1;
            for (int i = 0; i < COMPONENTS.length; i++) if (COMPONENTS[i].equals(k)) bit = i;
            if (bit < 0) throw new IllegalArgumentException(where + ": unknown component " + n + ". Use x, y, z, yaw, pitch, roll, fov, position, angle or all");
            mask |= 1 << bit;
        }
        if (mask == 0) throw new IllegalArgumentException(where + ": no components given");
        return mask;
    }
}
