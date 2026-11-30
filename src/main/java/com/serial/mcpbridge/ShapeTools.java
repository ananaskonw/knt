package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import net.minecraft.block.state.IBlockState;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.WorldServer;

/** Geometric shapes: sphere, dome, ellipsoid, cylinder, cone, pyramid, torus, line. */
public final class ShapeTools {
    private ShapeTools() {}

    interface Inside {
        boolean at(int dx, int dy, int dz);
    }

    public static void register(ToolRegistry r) {
        r.add("shape",
                "Draw a geometric shape. type: sphere, dome (upper half sphere), ellipsoid (radii [rx,ry,rz]), cylinder, cone, pyramid (square), torus (major_radius, minor_radius), line (from, to, radius = thickness). "
                        + "center = middle for sphere/ellipsoid/torus, BASE center for dome/cylinder/cone/pyramid. axis = which way height goes (y default, x or z for lying shapes, tunnels, bridges). "
                        + "hollow = only the shell (thickness blocks). only_replace / keep like in fill. Great for towers, domes, hills, tunnels, roofs, rocks. Undoable.",
                "{'type':'object','properties':{'type':{'type':'string','enum':['sphere','dome','ellipsoid','cylinder','cone','pyramid','torus','line']},"
                        + "'center':" + CoreTools.VEC + ",'radius':{'type':'number'},'radii':{'type':'array','items':{'type':'number'}},'height':{'type':'integer'},"
                        + "'axis':{'type':'string','enum':['x','y','z']},'major_radius':{'type':'number'},'minor_radius':{'type':'number'},"
                        + "'from':" + CoreTools.VEC + ",'to':" + CoreTools.VEC + ",'hollow':{'type':'boolean'},'thickness':{'type':'integer'},"
                        + "'block':{'type':'string'},'only_replace':{'type':'string'},'keep':{'type':'boolean','description':'only place into air'}," + CoreTools.DIM + "},'required':['type','block']}",
                ShapeTools::shape);
    }

    static JsonElement shape(JsonObject a) {
        WorldServer w = Ctx.world(a);
        String type = J.sreq(a, "type");
        IBlockState st = BlockSpec.parse(J.sreq(a, "block"));
        String axis = J.s(a, "axis", "y");
        int cx, cy, cz;
        int[] bb; // bounding box relative to center: minA, minU, minB, maxA, maxU, maxB in local (a = first side axis, u = up axis, b = second side axis)
        Inside in;
        if ("line".equals(type)) {
            int[] f = J.vec3(a.get("from"), "from"), t = J.vec3(a.get("to"), "to");
            double rad = J.d(a, "radius", 0) + 0.5;
            cx = f[0];
            cy = f[1];
            cz = f[2];
            final double lx = t[0] - f[0], ly = t[1] - f[1], lz = t[2] - f[2];
            final double len2 = lx * lx + ly * ly + lz * lz;
            final double r2 = rad * rad;
            in = (dx, dy, dz) -> {
                double k = len2 == 0 ? 0 : Math.max(0, Math.min(1, (dx * lx + dy * ly + dz * lz) / len2));
                double ex = dx - k * lx, ey = dy - k * ly, ez = dz - k * lz;
                return ex * ex + ey * ey + ez * ez <= r2;
            };
            int rr = (int) Math.ceil(rad);
            int[] box = {Math.min(0, (int) lx) - rr, Math.min(0, (int) ly) - rr, Math.min(0, (int) lz) - rr,
                    Math.max(0, (int) lx) + rr, Math.max(0, (int) ly) + rr, Math.max(0, (int) lz) + rr};
            return draw(w, a, st, cx, cy, cz, box, in, "line");
        }
        int[] c = J.vec3(a.get("center"), "center");
        cx = c[0];
        cy = c[1];
        cz = c[2];
        double r = J.d(a, "radius", 5);
        double ra = r, ru = r, rb = r;
        JsonArray radii = J.arr(a, "radii");
        if (radii != null && radii.size() == 3) {
            // radii are given in world x,y,z order
            double rx = radii.get(0).getAsDouble(), ry = radii.get(1).getAsDouble(), rz = radii.get(2).getAsDouble();
            if ("x".equals(axis)) {
                ra = ry;
                ru = rx;
                rb = rz;
            } else if ("z".equals(axis)) {
                ra = rx;
                ru = rz;
                rb = ry;
            } else {
                ra = rx;
                ru = ry;
                rb = rz;
            }
        }
        final double A = ra + 0.5, U = ru + 0.5, B = rb + 0.5;
        final int h = Math.max(1, J.i(a, "height", (int) Math.round(r * 2)));
        int ia = (int) Math.ceil(ra), iu = (int) Math.ceil(ru), ib = (int) Math.ceil(rb);
        final double fr = r;
        Inside local;
        switch (type) {
            case "sphere":
            case "ellipsoid":
                local = (x, u, z) -> sq(x / A) + sq(u / U) + sq(z / B) <= 1;
                bb = new int[]{-ia, -iu, -ib, ia, iu, ib};
                break;
            case "dome":
                local = (x, u, z) -> u >= 0 && sq(x / A) + sq(u / U) + sq(z / B) <= 1;
                bb = new int[]{-ia, 0, -ib, ia, iu, ib};
                break;
            case "cylinder":
                local = (x, u, z) -> u >= 0 && u < h && sq(x / A) + sq(z / B) <= 1;
                bb = new int[]{-ia, 0, -ib, ia, h - 1, ib};
                break;
            case "cone":
                local = (x, u, z) -> {
                    if (u < 0 || u >= h) return false;
                    double k = 1.0 - (double) u / h;
                    return sq(x / (A * k + 0.01)) + sq(z / (B * k + 0.01)) <= 1;
                };
                bb = new int[]{-ia, 0, -ib, ia, h - 1, ib};
                break;
            case "pyramid":
                local = (x, u, z) -> {
                    if (u < 0 || u >= h) return false;
                    double s = fr * (1.0 - (double) u / h) + 0.5;
                    return Math.abs(x) <= s && Math.abs(z) <= s;
                };
                bb = new int[]{-ia, 0, -ia, ia, h - 1, ia};
                break;
            case "torus": {
                final double R = J.d(a, "major_radius", r), m = J.d(a, "minor_radius", Math.max(1, r / 3)) + 0.5;
                local = (x, u, z) -> sq(R - Math.sqrt(x * x + z * z)) + u * u <= m * m;
                int o = (int) Math.ceil(R + m), mu = (int) Math.ceil(m);
                bb = new int[]{-o, -mu, -o, o, mu, o};
                break;
            }
            default:
                throw new IllegalArgumentException("Unknown shape type " + type);
        }
        // map local (side a, up u, side b) to world dx,dy,dz
        final Inside L = local;
        int[] box;
        if ("x".equals(axis)) {
            in = (dx, dy, dz) -> L.at(dy, dx, dz);
            box = new int[]{bb[1], bb[0], bb[2], bb[4], bb[3], bb[5]};
        } else if ("z".equals(axis)) {
            in = (dx, dy, dz) -> L.at(dx, dz, dy);
            box = new int[]{bb[0], bb[2], bb[1], bb[3], bb[5], bb[4]};
        } else {
            in = L;
            box = bb;
        }
        return draw(w, a, st, cx, cy, cz, box, in, type);
    }

    private static double sq(double v) {
        return v * v;
    }

    private static JsonElement draw(WorldServer w, JsonObject a, IBlockState st, int cx, int cy, int cz, int[] box, Inside in, String label) {
        long vol = (long) (box[3] - box[0] + 1) * (box[4] - box[1] + 1) * (box[5] - box[2] + 1);
        if (vol > McpBridge.maxBlocks * 4L) throw new IllegalArgumentException("Shape too large (" + vol + " blocks in bounding box)");
        boolean hollow = J.b(a, "hollow", false);
        int t = Math.max(1, J.i(a, "thickness", 1));
        boolean keep = J.b(a, "keep", false);
        String only = J.s(a, "only_replace", null);
        IBlockState onlySt = only == null ? null : BlockSpec.parse(only);
        UndoLog.Op op = UndoLog.begin("shape " + label, w);
        int n = 0;
        BlockPos.MutableBlockPos mp = new BlockPos.MutableBlockPos();
        try {
            for (int dy = box[1]; dy <= box[4]; dy++)
                for (int dz = box[2]; dz <= box[5]; dz++)
                    for (int dx = box[0]; dx <= box[3]; dx++) {
                        if (!in.at(dx, dy, dz)) continue;
                        if (hollow && in.at(dx + t, dy, dz) && in.at(dx - t, dy, dz) && in.at(dx, dy + t, dz)
                                && in.at(dx, dy - t, dz) && in.at(dx, dy, dz + t) && in.at(dx, dy, dz - t)) continue;
                        mp.setPos(cx + dx, cy + dy, cz + dz);
                        if (mp.getY() < 0 || mp.getY() > 255) continue;
                        IBlockState cur = w.getBlockState(mp);
                        if (keep && !w.isAirBlock(mp)) continue;
                        if (onlySt != null && cur.getBlock() != onlySt.getBlock()) continue;
                        if (cur == st) continue;
                        if (++n > McpBridge.maxBlocks) throw new IllegalArgumentException("Too many blocks, limit " + McpBridge.maxBlocks);
                        op.capture(w, mp);
                        w.setBlockState(mp, st, 2);
                    }
        } finally {
            UndoLog.commit(op);
        }
        JsonObject o = new JsonObject();
        o.addProperty("changed", n);
        o.add("bounds_from", J.ints(cx + box[0], cy + box[1], cz + box[2]));
        o.add("bounds_to", J.ints(cx + box[3], cy + box[4], cz + box[5]));
        return o;
    }
}
