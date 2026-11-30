package com.serial.mcpbridge.detail;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import java.util.HashMap;
import java.util.Map;

/** A material maps a voxel position to a palette id: plain blocks, random mixes and procedural patterns. */
public abstract class Mat {
    public static final String HELP = "block id | \"id #RRGGBB\" | {block,color} | {mix:[m | [m,weight]...],scale,seed,smooth} | {vary:m,amount,levels,scale} | "
            + "{brick:m,mortar:m,size:[len,height],gap,bond,plane:wall|floor,along:x|z} | {checker:[a,b],size} | {stripes:[a,b..],axis,size} | "
            + "{gradient:[a,b..],axis,from,to,dither} | {select:\"expr of x,y,z\",of:[m..]} | \"none\"";

    /** Sample with op-local coordinates instead of model coordinates. */
    public boolean local;

    public abstract short at(int x, int y, int z);

    /** Palette id when the material is one plain block, otherwise 0. */
    public short solid() {
        return 0;
    }

    /** Named material definitions; lookups fall back to the parent scope. */
    public static final class Scope {
        final Scope parent;
        final JsonObject defs;
        final Palette pal;
        final Expr.Vars vars;
        final Map<String, Mat> cache = new HashMap<>();

        public Scope(Scope parent, JsonObject defs, Palette pal, Expr.Vars vars) {
            this.parent = parent;
            this.defs = defs;
            this.pal = pal;
            this.vars = vars;
        }

        public void alias(String name, Mat m) {
            cache.put(name, m);
        }
    }

    public static Mat compile(JsonElement e, Scope sc) {
        return compile(e, sc, 0);
    }

    static Mat compile(JsonElement e, Scope sc, int depth) {
        if (depth > 24) throw new IllegalArgumentException("Materials reference each other in a loop");
        if (e == null || e.isJsonNull()) throw new IllegalArgumentException("Material is missing");
        if (e.isJsonPrimitive()) {
            String s = e.getAsString().trim();
            Mat named = named(s, sc, depth);
            return named != null ? named : solid(s, null, sc);
        }
        if (e.isJsonArray()) {
            JsonObject o = new JsonObject();
            o.add("mix", e);
            return mix(o, sc, depth);
        }
        JsonObject o = e.getAsJsonObject();
        Mat m;
        if (o.has("block")) m = solid(o.get("block").getAsString(), o.has("color") && !o.get("color").isJsonNull() ? o.get("color").getAsString() : null, sc);
        else if (o.has("mix")) m = mix(o, sc, depth);
        else if (o.has("vary")) m = vary(o, sc, depth);
        else if (o.has("brick")) m = new Brick(o, sc, depth);
        else if (o.has("checker")) m = new Checker(o, sc, depth);
        else if (o.has("stripes")) m = new Stripes(o, sc, depth);
        else if (o.has("gradient")) m = new Gradient(o, sc, depth);
        else if (o.has("select")) m = new Select(o, sc, depth);
        else throw new IllegalArgumentException("Unknown material " + o + ". Use: " + HELP);
        if (o.has("space") && "local".equals(o.get("space").getAsString())) m.local = true;
        return m;
    }

    private static Mat named(String name, Scope sc, int depth) {
        for (Scope s = sc; s != null; s = s.parent) {
            Mat c = s.cache.get(name);
            if (c != null) return c;
            if (s.defs != null && s.defs.has(name)) {
                JsonElement def = s.defs.get(name);
                Mat m;
                if (def.isJsonPrimitive() && def.getAsString().trim().equals(name)) m = solid(name, null, s);
                else m = compile(def, s, depth + 1);
                s.cache.put(name, m);
                return m;
            }
        }
        return null;
    }

    static int parseColor(String c) {
        String s = c.trim();
        if (s.startsWith("#")) s = s.substring(1);
        if (s.startsWith("0x") || s.startsWith("0X")) s = s.substring(2);
        long v;
        try {
            v = Long.parseLong(s, 16);
        } catch (NumberFormatException e) {
            throw new IllegalArgumentException("Bad color '" + c + "', use #RRGGBB or #AARRGGBB");
        }
        if (s.length() <= 6) v |= 0xFF000000L;
        return (int) v;
    }

    private static Mat solid(String spec, String color, Scope sc) {
        String s = spec.trim();
        int h = s.indexOf('#');
        if (h >= 0) {
            if (color == null) color = s.substring(h);
            s = s.substring(0, h).trim();
        }
        if (s.equals("none") || s.equals("empty") || s.equals("air") || s.equals("minecraft:air")) return new Solid((short) 0);
        if (s.isEmpty()) throw new IllegalArgumentException("Empty block id in material '" + spec + "'");
        return new Solid(color == null ? sc.pal.id(s, false, 0) : sc.pal.id(s, true, parseColor(color)));
    }

    static final class Solid extends Mat {
        final short id;

        Solid(short id) {
            this.id = id;
        }

        @Override
        public short at(int x, int y, int z) {
            return id;
        }

        @Override
        public short solid() {
            return id;
        }
    }

    // ------------------------------------------------------------ json helpers

    private static double num(JsonObject o, String k, double d) {
        return o.has(k) && !o.get(k).isJsonNull() ? o.get(k).getAsDouble() : d;
    }

    private static int[] size3(JsonObject o, String k, int d) {
        int[] r = {d, d, d};
        if (o.has(k) && !o.get(k).isJsonNull()) {
            JsonElement e = o.get(k);
            if (e.isJsonArray()) {
                JsonArray a = e.getAsJsonArray();
                for (int i = 0; i < 3; i++) r[i] = a.get(Math.min(i, a.size() - 1)).getAsInt();
            } else {
                r[0] = r[1] = r[2] = e.getAsInt();
            }
        }
        for (int i = 0; i < 3; i++) if (r[i] < 1) r[i] = 1;
        return r;
    }

    private static int axis(JsonObject o, String k, String d) {
        String s = o.has(k) ? o.get(k).getAsString().toLowerCase() : d;
        if (s.equals("x")) return 0;
        if (s.equals("y")) return 1;
        if (s.equals("z")) return 2;
        throw new IllegalArgumentException("axis must be x, y or z, got '" + s + "'");
    }

    private static Mat[] list(JsonElement e, Scope sc, int depth, String what) {
        if (e == null || !e.isJsonArray() || e.getAsJsonArray().size() == 0)
            throw new IllegalArgumentException(what + " needs a non-empty list of materials");
        JsonArray a = e.getAsJsonArray();
        Mat[] r = new Mat[a.size()];
        for (int i = 0; i < r.length; i++) r[i] = compile(a.get(i), sc, depth + 1);
        return r;
    }

    // ------------------------------------------------------------ patterns

    static final class Mix extends Mat {
        final Mat[] items;
        final double[] cum;
        final int sx, sy, sz, seed;
        final double smooth;

        Mix(Mat[] items, double[] weights, int[] scale, int seed, double smooth) {
            this.items = items;
            this.cum = new double[items.length];
            double total = 0;
            for (double w : weights) total += Math.max(0, w);
            if (total <= 0) throw new IllegalArgumentException("mix weights must be positive");
            double acc = 0;
            for (int i = 0; i < items.length; i++) {
                acc += Math.max(0, weights[i]) / total;
                cum[i] = acc;
            }
            this.sx = scale[0];
            this.sy = scale[1];
            this.sz = scale[2];
            this.seed = seed;
            this.smooth = smooth;
        }

        @Override
        public short at(int x, int y, int z) {
            double h;
            if (smooth > 0) {
                // two octaves, stretched back to roughly uniform
                double v = Hash.noise(x / (smooth * sx), y / (smooth * sy), z / (smooth * sz), seed) * 0.7
                        + Hash.noise(x / (smooth * sx) * 2.3, y / (smooth * sy) * 2.3, z / (smooth * sz) * 2.3, seed + 1) * 0.3;
                h = Math.max(0, Math.min(0.999999, (v - 0.25) * 2));
            } else {
                h = Hash.unit(Math.floorDiv(x, sx), Math.floorDiv(y, sy), Math.floorDiv(z, sz), seed);
            }
            for (int i = 0; i < cum.length; i++) if (h < cum[i]) return items[i].at(x, y, z);
            return items[items.length - 1].at(x, y, z);
        }
    }

    private static Mat mix(JsonObject o, Scope sc, int depth) {
        JsonElement e = o.get("mix");
        if (!e.isJsonArray() || e.getAsJsonArray().size() == 0) throw new IllegalArgumentException("mix needs a non-empty list");
        JsonArray a = e.getAsJsonArray();
        Mat[] items = new Mat[a.size()];
        double[] w = new double[a.size()];
        for (int i = 0; i < items.length; i++) {
            JsonElement it = a.get(i);
            w[i] = 1;
            if (it.isJsonArray() && it.getAsJsonArray().size() == 2 && it.getAsJsonArray().get(1).isJsonPrimitive()
                    && it.getAsJsonArray().get(1).getAsJsonPrimitive().isNumber()) {
                w[i] = it.getAsJsonArray().get(1).getAsDouble();
                it = it.getAsJsonArray().get(0);
            }
            items[i] = compile(it, sc, depth + 1);
        }
        return new Mix(items, w, size3(o, "scale", 1), (int) num(o, "seed", 1), num(o, "smooth", 0));
    }

    private static int shade(int argb, double f) {
        int r = (int) Math.round(((argb >> 16) & 255) * f), g = (int) Math.round(((argb >> 8) & 255) * f), b = (int) Math.round((argb & 255) * f);
        return (argb & 0xFF000000) | (Math.min(255, r) << 16) | (Math.min(255, g) << 8) | Math.min(255, b);
    }

    private static Mat vary(JsonObject o, Scope sc, int depth) {
        Mat base = compile(o.get("vary"), sc, depth + 1);
        short id = base.solid();
        if (id == 0) throw new IllegalArgumentException("vary needs one plain block (optionally with a color), got " + o.get("vary"));
        Palette.Entry en = sc.pal.get(id);
        double amount = Math.max(0, Math.min(0.9, num(o, "amount", 0.15)));
        int levels = (int) Math.max(2, Math.min(16, num(o, "levels", 4)));
        int baseColor = en.tinted ? en.color : 0xFFFFFFFF;
        Mat[] items = new Mat[levels];
        double[] w = new double[levels];
        for (int k = 0; k < levels; k++) {
            w[k] = 1;
            items[k] = k == 0 ? base : new Solid(sc.pal.id(en.block, true, shade(baseColor, 1 - amount * k / (levels - 1))));
        }
        return new Mix(items, w, size3(o, "scale", 1), (int) num(o, "seed", 1), num(o, "smooth", 0));
    }

    /** Running bond: courses along y (wall) or z (floor); each brick asks its material once, so a mix gives per brick variation. */
    static final class Brick extends Mat {
        final Mat brick, mortar;
        final int len, height, gap, mode;
        final double bond;
        final boolean floor;

        Brick(JsonObject o, Scope sc, int depth) {
            brick = compile(o.get("brick"), sc, depth + 1);
            mortar = o.has("mortar") ? compile(o.get("mortar"), sc, depth + 1) : null;
            int[] s = {8, 4};
            if (o.has("size")) {
                JsonArray a = o.get("size").getAsJsonArray();
                s[0] = a.get(0).getAsInt();
                s[1] = a.get(a.size() > 1 ? 1 : 0).getAsInt();
            }
            len = Math.max(1, s[0]);
            height = Math.max(1, s[1]);
            gap = mortar == null ? 0 : (int) Math.max(0, num(o, "gap", 1));
            bond = num(o, "bond", 0.5);
            floor = o.has("plane") && o.get("plane").getAsString().equals("floor");
            String al = o.has("along") ? o.get("along").getAsString() : "auto";
            mode = al.equals("x") ? 1 : al.equals("z") ? 2 : 0;
        }

        @Override
        public short at(int x, int y, int z) {
            int u = floor ? x : mode == 1 ? x : mode == 2 ? z : x + z;
            int v = floor ? z : y;
            int ph = height + gap, pl = len + gap;
            int course = Math.floorDiv(v, ph);
            int uu = u + (int) Math.round(course * bond * pl);
            if (gap > 0 && (Math.floorMod(v, ph) >= height || Math.floorMod(uu, pl) >= len)) return mortar.at(x, y, z);
            return brick.at(Math.floorDiv(uu, pl), course, floor ? y : 0);
        }
    }

    static final class Checker extends Mat {
        final Mat[] items;
        final int[] s;

        Checker(JsonObject o, Scope sc, int depth) {
            items = list(o.get("checker"), sc, depth, "checker");
            s = size3(o, "size", 1);
        }

        @Override
        public short at(int x, int y, int z) {
            int k = Math.floorDiv(x, s[0]) + Math.floorDiv(y, s[1]) + Math.floorDiv(z, s[2]);
            return items[Math.floorMod(k, items.length)].at(x, y, z);
        }
    }

    static final class Stripes extends Mat {
        final Mat[] items;
        final int[] end;
        final int axis, period;

        Stripes(JsonObject o, Scope sc, int depth) {
            items = list(o.get("stripes"), sc, depth, "stripes");
            axis = axis(o, "axis", "y");
            end = new int[items.length];
            int acc = 0;
            for (int i = 0; i < items.length; i++) {
                int w = 1;
                if (o.has("size")) {
                    JsonElement e = o.get("size");
                    w = e.isJsonArray() ? e.getAsJsonArray().get(Math.min(i, e.getAsJsonArray().size() - 1)).getAsInt() : e.getAsInt();
                }
                acc += Math.max(1, w);
                end[i] = acc;
            }
            period = acc;
        }

        @Override
        public short at(int x, int y, int z) {
            int p = Math.floorMod(axis == 0 ? x : axis == 1 ? y : z, period);
            for (int i = 0; i < end.length; i++) if (p < end[i]) return items[i].at(x, y, z);
            return items[0].at(x, y, z);
        }
    }

    static final class Gradient extends Mat {
        final Mat[] items;
        final int axis, seed;
        final double from, to;
        final boolean dither;

        Gradient(JsonObject o, Scope sc, int depth) {
            items = list(o.get("gradient"), sc, depth, "gradient");
            axis = axis(o, "axis", "y");
            from = num(o, "from", 0);
            to = num(o, "to", 16);
            if (to == from) throw new IllegalArgumentException("gradient needs different from / to");
            dither = !o.has("dither") || o.get("dither").getAsBoolean();
            seed = (int) num(o, "seed", 3);
        }

        @Override
        public short at(int x, int y, int z) {
            double c = (axis == 0 ? x : axis == 1 ? y : z) + 0.5;
            double t = Math.max(0, Math.min(1, (c - from) / (to - from))) * (items.length - 1);
            int k = (int) Math.floor(t);
            double f = t - k;
            if (dither ? Hash.unit(x, y, z, seed) < f : f >= 0.5) k++;
            return items[Math.min(k, items.length - 1)].at(x, y, z);
        }
    }

    static final class Select extends Mat {
        final Mat[] items;
        final Expr.Node expr;
        final double[] v;
        final int sx, sy, sz;

        Select(JsonObject o, Scope sc, int depth) {
            items = list(o.get("of"), sc, depth, "select 'of'");
            sx = sc.vars.slot("x");
            sy = sc.vars.slot("y");
            sz = sc.vars.slot("z");
            expr = Expr.compile(o.get("select").getAsString(), sc.vars);
            v = sc.vars.v;
        }

        @Override
        public short at(int x, int y, int z) {
            v[sx] = x + 0.5;
            v[sy] = y + 0.5;
            v[sz] = z + 0.5;
            double r = expr.eval(v);
            int k = Double.isNaN(r) ? 0 : (int) Math.floor(r);
            return items[Math.max(0, Math.min(items.length - 1, k))].at(x, y, z);
        }
    }
}
