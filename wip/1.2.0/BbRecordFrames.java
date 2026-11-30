package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;
import mchorse.blockbuster.recording.actions.Action;
import mchorse.blockbuster.recording.actions.SwipeAction;
import mchorse.blockbuster.recording.data.Frame;
import net.minecraft.util.math.MathHelper;

import java.lang.reflect.Field;
import java.util.List;

/** Frame to JSON codec (compact array and extended object form) and frame math shared by the recording tools. */
final class BbRecordFrames {
    static final int F_AIRBORNE = 1, F_SNEAK = 2, F_SPRINT = 4, F_ELYTRA = 8, F_OFF_GROUND = 16;
    static final double EYE = 1.62, EYE_SNEAK = 1.54;

    // Blockbuster keeps these three private; they are saved with every frame
    private static final Field HOTBAR = field("hotbarSlot"), FOOD = field("foodLevel"), XP = field("totalExperience");

    private BbRecordFrames() {}

    private static Field field(String name) {
        try {
            Field f = Frame.class.getDeclaredField(name);
            f.setAccessible(true);
            return f;
        } catch (Throwable t) {
            return null;
        }
    }

    private static int get(Field fld, Frame f) {
        if (fld == null) return 0;
        try {
            return fld.getInt(f);
        } catch (Exception e) {
            return 0;
        }
    }

    private static void set(Field fld, Frame f, int v, String what) {
        if (fld == null) {
            if (v == 0) return;
            throw new IllegalStateException("This Blockbuster version has no per-frame " + what);
        }
        try {
            fld.setInt(f, v);
        } catch (Exception e) {
            throw new IllegalStateException("Cannot set " + what + ": " + e);
        }
    }

    static int hotbar(Frame f) { return get(HOTBAR, f); }
    static int food(Frame f) { return get(FOOD, f); }
    static int xp(Frame f) { return get(XP, f); }
    static void hotbar(Frame f, int v) { set(HOTBAR, f, v, "hotbar slot"); }
    static void food(Frame f, int v) { set(FOOD, f, v, "food level"); }
    static void xp(Frame f, int v) { set(XP, f, v, "experience"); }

    // ------------------------------------------------------------------ angles

    static float wrap(float a) {
        a %= 360f;
        if (a >= 180f) a -= 360f;
        if (a < -180f) a += 360f;
        return a;
    }

    static float lerpAngle(float a, float b, double t) {
        return (float) (a + wrap(b - a) * t);
    }

    /** Minecraft yaw of a horizontal direction: 0 = south (+z), 90 = west (-x). */
    static float yawTo(double dx, double dz, float fallback) {
        if (Math.abs(dx) < 1e-6 && Math.abs(dz) < 1e-6) return fallback;
        return (float) Math.toDegrees(Math.atan2(-dx, dz));
    }

    /** Minecraft pitch of a direction: negative = up. */
    static float pitchTo(double dx, double dy, double dz) {
        double h = Math.sqrt(dx * dx + dz * dz);
        if (h < 1e-6 && Math.abs(dy) < 1e-6) return 0;
        return (float) -Math.toDegrees(Math.atan2(dy, h));
    }

    static double eye(Frame f) {
        return f.y + (f.isSneaking ? EYE_SNEAK : EYE);
    }

    /** Moves from to towards target by at most step degrees, the short way round. */
    static float approach(float from, float target, float step) {
        float d = wrap(target - from);
        if (d > step) d = step;
        if (d < -step) d = -step;
        return from + d;
    }

    // ------------------------------------------------------------------ flags

    static int flags(Frame f) {
        int fl = 0;
        if (f.isAirBorne) fl |= F_AIRBORNE;
        if (f.isSneaking) fl |= F_SNEAK;
        if (f.isSprinting) fl |= F_SPRINT;
        if (f.flyingElytra) fl |= F_ELYTRA;
        if (!f.onGround && !f.isAirBorne) fl |= F_OFF_GROUND;
        return fl;
    }

    static void flags(Frame f, int fl) {
        f.isAirBorne = (fl & F_AIRBORNE) != 0;
        f.isSneaking = (fl & F_SNEAK) != 0;
        f.isSprinting = (fl & F_SPRINT) != 0;
        f.flyingElytra = (fl & F_ELYTRA) != 0;
        f.onGround = (fl & (F_AIRBORNE | F_OFF_GROUND)) == 0;
    }

    // ------------------------------------------------------------------ motion

    static void recalcMotion(List<Frame> frames, int from, int to) {
        for (int i = Math.max(0, from); i <= to && i < frames.size(); i++) {
            Frame f = frames.get(i);
            if (i == 0) {
                f.motionX = f.motionY = f.motionZ = 0;
            } else {
                Frame p = frames.get(i - 1);
                f.motionX = f.x - p.x;
                f.motionY = f.y - p.y;
                f.motionZ = f.z - p.z;
            }
        }
    }

    /** True when the stored motion is what a compact frame gets anyway: the step from the previous frame. */
    static boolean motionDerived(Frame f, Frame prev) {
        double dx = prev == null ? 0 : f.x - prev.x, dy = prev == null ? 0 : f.y - prev.y, dz = prev == null ? 0 : f.z - prev.z;
        if (f.motionX == dx && f.motionY == dy && f.motionZ == dz) return true;
        // Blockbuster saves motionX (as float) into all three motion keys, so this is the same frame after a reload
        float m = (float) dx;
        return f.motionX == m && f.motionY == m && f.motionZ == m;
    }

    // ------------------------------------------------------------------ JSON

    private static JsonPrimitive num(float v) {
        if (Float.isNaN(v) || Float.isInfinite(v)) v = 0;
        return new JsonPrimitive(v);
    }

    private static JsonPrimitive num(double v) {
        if (Double.isNaN(v) || Double.isInfinite(v)) v = 0;
        return new JsonPrimitive(v);
    }

    /**
     * Exact JSON of a frame. def = {hotbar, food, xp} values that compact frames get on import.
     * full = always the object form with every field spelled out.
     */
    static JsonElement toJson(Frame f, Frame prev, int[] def, boolean full) {
        boolean derived = motionDerived(f, prev);
        boolean compact = !full && f.hasBodyYaw && !f.isMounted && f.activeHands == 0 && f.roll == 0
                && hotbar(f) == def[0] && food(f) == def[1] && xp(f) == def[2] && !(f.isAirBorne && f.onGround);
        if (compact) {
            JsonArray a = new JsonArray();
            a.add(num(f.x));
            a.add(num(f.y));
            a.add(num(f.z));
            a.add(num(f.yaw));
            a.add(num(f.yawHead));
            a.add(num(f.pitch));
            a.add(num(f.bodyYaw));
            a.add(new JsonPrimitive(flags(f)));
            if (!derived || f.fallDistance != 0) {
                a.add(num(f.motionX));
                a.add(num(f.motionY));
                a.add(num(f.motionZ));
                if (f.fallDistance != 0) a.add(num(f.fallDistance));
            }
            return a;
        }
        JsonObject o = new JsonObject();
        o.add("x", num(f.x));
        o.add("y", num(f.y));
        o.add("z", num(f.z));
        o.add("yaw", num(f.yaw));
        o.add("head_yaw", num(f.yawHead));
        o.add("pitch", num(f.pitch));
        if (f.hasBodyYaw) o.add("body_yaw", num(f.bodyYaw));
        else o.addProperty("has_body_yaw", false);
        if (full) {
            o.addProperty("airborne", f.isAirBorne);
            o.addProperty("on_ground", f.onGround);
            o.addProperty("sneak", f.isSneaking);
            o.addProperty("sprint", f.isSprinting);
            o.addProperty("elytra", f.flyingElytra);
        } else {
            o.addProperty("flags", flags(f));
            if (f.isAirBorne && f.onGround) o.addProperty("on_ground", true);
        }
        if (full || !derived) {
            JsonArray m = new JsonArray();
            m.add(num(f.motionX));
            m.add(num(f.motionY));
            m.add(num(f.motionZ));
            o.add("motion", m);
        }
        if (full || f.fallDistance != 0) o.add("fall", num(f.fallDistance));
        if (full || f.activeHands != 0) o.addProperty("hands", f.activeHands);
        if (full || f.roll != 0) o.add("roll", num(f.roll));
        if (f.isMounted) {
            JsonArray m = new JsonArray();
            m.add(num(f.mountYaw));
            m.add(num(f.mountPitch));
            o.add("mount", m);
        }
        if (full || hotbar(f) != def[0]) o.addProperty("hotbar", hotbar(f));
        if (full || food(f) != def[1]) o.addProperty("food", food(f));
        if (full || xp(f) != def[2]) o.addProperty("xp", xp(f));
        return o;
    }

    /** Parses a frame in array or object form. prev = the frame one tick earlier (motion is derived from it unless given). */
    static Frame fromJson(JsonElement e, Frame prev, int[] def, int index) {
        Frame f = new Frame();
        boolean motion = false;
        int hot = def[0], food = def[1], xp = def[2];
        try {
            if (e != null && e.isJsonArray()) {
                JsonArray v = e.getAsJsonArray();
                int n = v.size();
                if (n < 3) throw new IllegalArgumentException("an array frame is [x,y,z,yaw,headYaw,pitch,bodyYaw,flags,mx,my,mz,fall], at least x,y,z");
                f.x = v.get(0).getAsDouble();
                f.y = v.get(1).getAsDouble();
                f.z = v.get(2).getAsDouble();
                f.yaw = n > 3 ? v.get(3).getAsFloat() : 0;
                f.yawHead = n > 4 ? v.get(4).getAsFloat() : f.yaw;
                f.pitch = n > 5 ? v.get(5).getAsFloat() : 0;
                f.bodyYaw = n > 6 ? v.get(6).getAsFloat() : f.yaw;
                f.hasBodyYaw = true;
                flags(f, n > 7 ? v.get(7).getAsInt() : 0);
                if (n > 8) {
                    if (n < 11) throw new IllegalArgumentException("motion needs three values mx,my,mz at positions 8..10");
                    f.motionX = v.get(8).getAsDouble();
                    f.motionY = v.get(9).getAsDouble();
                    f.motionZ = v.get(10).getAsDouble();
                    motion = true;
                }
                if (n > 11) f.fallDistance = v.get(11).getAsFloat();
            } else if (e != null && e.isJsonObject()) {
                JsonObject o = e.getAsJsonObject();
                if (!J.has(o, "x") || !J.has(o, "y") || !J.has(o, "z")) throw new IllegalArgumentException("x, y and z are required");
                f.x = o.get("x").getAsDouble();
                f.y = o.get("y").getAsDouble();
                f.z = o.get("z").getAsDouble();
                f.yaw = (float) J.d(o, "yaw", 0);
                f.yawHead = (float) J.d(o, "head_yaw", f.yaw);
                f.pitch = (float) J.d(o, "pitch", 0);
                f.hasBodyYaw = J.b(o, "has_body_yaw", true);
                f.bodyYaw = (float) J.d(o, "body_yaw", f.hasBodyYaw ? f.yaw : 0);
                flags(f, J.i(o, "flags", 0));
                if (J.has(o, "airborne")) {
                    f.isAirBorne = J.b(o, "airborne", false);
                    if (!J.has(o, "on_ground") && !J.has(o, "flags")) f.onGround = !f.isAirBorne;
                }
                f.isSneaking = J.b(o, "sneak", f.isSneaking);
                f.isSprinting = J.b(o, "sprint", f.isSprinting);
                f.flyingElytra = J.b(o, "elytra", f.flyingElytra);
                f.onGround = J.b(o, "on_ground", f.onGround);
                JsonArray m = J.arr(o, "motion");
                if (m != null) {
                    if (m.size() != 3) throw new IllegalArgumentException("motion must be [mx,my,mz]");
                    f.motionX = m.get(0).getAsDouble();
                    f.motionY = m.get(1).getAsDouble();
                    f.motionZ = m.get(2).getAsDouble();
                    motion = true;
                }
                f.fallDistance = (float) J.d(o, "fall", 0);
                f.activeHands = J.i(o, "hands", 0);
                f.roll = (float) J.d(o, "roll", 0);
                JsonArray mt = J.arr(o, "mount");
                if (mt != null) {
                    if (mt.size() != 2) throw new IllegalArgumentException("mount must be [mountYaw,mountPitch]");
                    f.isMounted = true;
                    f.mountYaw = mt.get(0).getAsFloat();
                    f.mountPitch = mt.get(1).getAsFloat();
                }
                hot = J.i(o, "hotbar", hot);
                food = J.i(o, "food", food);
                xp = J.i(o, "xp", xp);
            } else {
                throw new IllegalArgumentException("a frame is an array [x,y,z,yaw,...] or an object {x,y,z,...}");
            }
        } catch (IllegalArgumentException ex) {
            throw new IllegalArgumentException("frames[" + index + "]: " + ex.getMessage());
        } catch (RuntimeException ex) {
            throw new IllegalArgumentException("frames[" + index + "]: every value must be a number (" + ex + ")");
        }
        if (Double.isNaN(f.x + f.y + f.z) || Double.isInfinite(f.x + f.y + f.z))
            throw new IllegalArgumentException("frames[" + index + "]: position is not a finite number");
        if (!motion && prev != null) {
            f.motionX = f.x - prev.x;
            f.motionY = f.y - prev.y;
            f.motionZ = f.z - prev.z;
        }
        hotbar(f, hot);
        food(f, food);
        xp(f, xp);
        return f;
    }

    // ------------------------------------------------------------------ interpolation

    /** Frame between a and b (t 0..1). Flags and other discrete fields come from the nearer one. */
    static Frame lerp(Frame a, Frame b, double t) {
        if (t <= 0) return a.copy();
        if (t >= 1) return b.copy();
        Frame f = (t < 0.5 ? a : b).copy();
        f.x = a.x + (b.x - a.x) * t;
        f.y = a.y + (b.y - a.y) * t;
        f.z = a.z + (b.z - a.z) * t;
        f.yaw = lerpAngle(a.yaw, b.yaw, t);
        f.yawHead = lerpAngle(a.yawHead, b.yawHead, t);
        f.pitch = (float) (a.pitch + (b.pitch - a.pitch) * t);
        if (a.hasBodyYaw && b.hasBodyYaw) f.bodyYaw = lerpAngle(a.bodyYaw, b.bodyYaw, t);
        if (a.isMounted && b.isMounted) {
            f.mountYaw = lerpAngle(a.mountYaw, b.mountYaw, t);
            f.mountPitch = (float) (a.mountPitch + (b.mountPitch - a.mountPitch) * t);
        }
        f.roll = (float) (a.roll + (b.roll - a.roll) * t);
        f.fallDistance = (float) (a.fallDistance + (b.fallDistance - a.fallDistance) * t);
        return f;
    }

    // ------------------------------------------------------------------ body yaw

    /**
     * Body rotation the way vanilla computes it for a walking player (same maths as /record calculate_body_yaw):
     * the body turns into the walking direction and stays within 75 degrees of the look direction.
     */
    static void calcBodyYaw(List<Frame> frames, List<List<Action>> actions, int from, int to) {
        if (frames.isEmpty()) return;
        from = Math.max(0, from);
        to = Math.min(frames.size() - 1, to);
        Frame prev = from > 0 ? frames.get(from - 1) : null;
        float body = prev == null ? 0 : (prev.hasBodyYaw ? prev.bodyYaw : prev.yaw);
        int swing = 0;
        for (int i = from; i <= to; i++) {
            Frame frame = frames.get(i);
            List<Action> list = actions != null && i < actions.size() ? actions.get(i) : null;
            if (list != null) for (Action action : list) if (action instanceof SwipeAction) swing = 6;
            if (prev == null) {
                prev = frame;
                body = frame.yaw;
            }
            double dx = frame.x - prev.x, dz = frame.z - prev.z;
            float distSq = (float) (dx * dx + dz * dz);
            float target = body;
            if (distSq > 0.0025000002F) {
                float f1 = (float) MathHelper.atan2(dz, dx) * (180F / (float) Math.PI) - 90.0F;
                float f2 = MathHelper.abs(MathHelper.wrapDegrees(frame.yaw) - f1);
                target = 95.0F < f2 && f2 < 265.0F ? f1 - 180.0F : f1;
            }
            if (swing > 0) target = frame.yaw;
            body += MathHelper.wrapDegrees(target - body) * 0.3F;
            float diff = MathHelper.wrapDegrees(frame.yaw - body);
            if (diff < -75.0F) diff = -75.0F;
            if (diff >= 75.0F) diff = 75.0F;
            body = frame.yaw - diff;
            if (diff * diff > 2500.0F) body += diff * 0.2F;
            frame.hasBodyYaw = true;
            frame.bodyYaw = body;
            prev = frame;
            swing--;
        }
    }
}
