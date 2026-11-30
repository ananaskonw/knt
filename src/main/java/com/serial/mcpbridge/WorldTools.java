package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityList;
import net.minecraft.entity.player.EntityPlayer;
import net.minecraft.util.ResourceLocation;
import net.minecraft.util.math.AxisAlignedBB;
import net.minecraft.world.WorldServer;

import java.util.List;

/** Entities and waiting. */
public final class WorldTools {
    private WorldTools() {}

    public static void register(ToolRegistry r) {
        String area = "'center':" + CoreTools.VEC + ",'radius':{'type':'number','description':'default 32'},'type':{'type':'string','description':'entity id filter, e.g. minecraft:zombie, blockbuster:actor, customnpcs:customnpc. Substring match.'},";
        r.add("get_entities", "List entities near center (default: first player). Returns id, name, uuid, position, rotation.",
                "{'type':'object','properties':{" + area + "'limit':{'type':'integer'}," + CoreTools.DIM + "}}", WorldTools::get);
        r.add("remove_entities", "Remove (kill silently) non-player entities near center matching type filter (type is required; use '*' for all non-players). Not undoable.",
                "{'type':'object','properties':{" + area + CoreTools.DIM + "},'required':['type']}", WorldTools::remove);
        r.add("wait", "Wait some time (e.g. let a Blockbuster scene play, let chunks load) before the next screenshot. ticks (20/s) or seconds, max 300 s.",
                "{'type':'object','properties':{'ticks':{'type':'integer'},'seconds':{'type':'number'}}}", false, WorldTools::waitTool);
    }

    private static List<Entity> find(JsonObject a, WorldServer w) {
        double cx, cy, cz;
        if (J.has(a, "center")) {
            int[] c = J.vec3(a.get("center"), "center");
            cx = c[0] + 0.5; cy = c[1]; cz = c[2] + 0.5;
        } else {
            EntityPlayer p = Ctx.firstPlayerIn(w);
            if (p == null) throw new IllegalArgumentException("center required (no player in this dimension)");
            cx = p.posX; cy = p.posY; cz = p.posZ;
        }
        double r = Math.min(512, J.d(a, "radius", 32));
        String type = J.s(a, "type", "*").toLowerCase();
        List<Entity> l = w.getEntitiesWithinAABB(Entity.class, new AxisAlignedBB(cx - r, cy - r, cz - r, cx + r, cy + r, cz + r),
                e -> {
                    if (type.equals("*") || type.isEmpty()) return true;
                    String id = idOf(e);
                    return id.contains(type);
                });
        final double fx = cx, fy = cy, fz = cz;
        l.sort((x, y) -> Double.compare(x.getDistanceSq(fx, fy, fz), y.getDistanceSq(fx, fy, fz)));
        return l;
    }

    private static String idOf(Entity e) {
        if (e instanceof EntityPlayer) return "player";
        ResourceLocation k = EntityList.getKey(e);
        return k == null ? e.getClass().getSimpleName().toLowerCase() : k.toString();
    }

    static JsonElement get(JsonObject a) {
        WorldServer w = Ctx.world(a);
        List<Entity> l = find(a, w);
        int lim = J.i(a, "limit", 100);
        JsonArray arr = new JsonArray();
        for (Entity e : l) {
            if (arr.size() >= lim) break;
            JsonObject o = new JsonObject();
            o.addProperty("id", idOf(e));
            o.addProperty("name", e.getName());
            o.addProperty("uuid", e.getUniqueID().toString());
            JsonArray p = new JsonArray();
            p.add(J.r2(e.posX)); p.add(J.r2(e.posY)); p.add(J.r2(e.posZ));
            o.add("pos", p);
            o.addProperty("yaw", J.r2(e.rotationYaw));
            o.addProperty("pitch", J.r2(e.rotationPitch));
            arr.add(o);
        }
        JsonObject o = new JsonObject();
        o.addProperty("total", l.size());
        o.add("entities", arr);
        return o;
    }

    static JsonElement remove(JsonObject a) {
        WorldServer w = Ctx.world(a);
        int n = 0;
        for (Entity e : find(a, w)) {
            if (e instanceof EntityPlayer) continue;
            e.setDead();
            n++;
        }
        JsonObject o = new JsonObject();
        o.addProperty("removed", n);
        return o;
    }

    static JsonElement waitTool(JsonObject a) throws Exception {
        double s = J.has(a, "ticks") ? J.i(a, "ticks", 0) / 20.0 : J.d(a, "seconds", 1);
        long ms = (long) (Math.max(0, Math.min(300, s)) * 1000);
        Thread.sleep(ms);
        JsonObject o = new JsonObject();
        o.addProperty("waited_ms", ms);
        return o;
    }
}
