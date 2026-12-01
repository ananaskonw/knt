package com.serial.mcpbridge.detail;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Runs a list of ops (primitives, groups, parts, loops) into a voxel buffer. */
public final class Model {
    /** Saved parts that are not defined inline. Returns null when unknown. */
    public interface PartSource {
        JsonElement part(String name);
    }

    public final VoxelBuf buf;
    public final Palette pal;
    public final Expr.Vars vars = new Expr.Vars();
    public long work;
    public long maxWork = 2_000_000_000L;
    public long deadlineNanos = Long.MAX_VALUE;
    public int prims;

    private final PartSource lib;
    private final Map<String, Expr.Node> exprs = new HashMap<>();
    private JsonObject parts;
    /** Cells outside this box (inclusive cell indices) are never written: the model's 'clip'. */
    private int[] bound;

    private static final class Env {
        Xf xf;
        Mat mat;
        Mat.Scope scope;
        int mode;
        short only;
        int depth;
    }

    /** An error that already names the op it happened in. */
    private static final class OpError extends IllegalArgumentException {
        OpError(String m) {
            super(m);
        }
    }

    private static final int ADD = 0, CUT = 1, PAINT = 2, KEEP = 3;

    public Model(VoxelBuf buf, Palette pal, PartSource lib) {
        this.buf = buf;
        this.pal = pal;
        this.lib = lib;
        vars.set("grid", buf.n);
        vars.slot("x");
        vars.slot("y");
        vars.slot("z");
    }

    public void build(JsonObject spec) {
        JsonObject v = obj(spec, "vars");
        if (v != null) for (Map.Entry<String, JsonElement> e : v.entrySet()) vars.set(e.getKey(), eval(e.getValue(), "vars." + e.getKey()));
        Mat.Scope root = new Mat.Scope(null, obj(spec, "materials"), pal, vars);
        parts = obj(spec, "parts");
        JsonArray ops = arr(spec, "ops");
        if (ops == null || ops.size() == 0) throw new IllegalArgumentException("'ops' is missing or empty");
        Env env = new Env();
        env.xf = Xf.identity();
        env.scope = root;
        env.mode = ADD;
        if (spec.has("mat") && !spec.get("mat").isJsonNull()) env.mat = Mat.compile(spec.get("mat"), root);
        if (spec.has("clip") && !spec.get("clip").isJsonNull()) {
            double[] c = vec(spec.get("clip"), 6, "clip", false);
            bound = new int[6];
            for (int i = 0; i < 3; i++) {       // a cell belongs to the box when its centre does
                bound[i] = (int) Math.ceil(Math.min(c[i], c[i + 3]) - 0.5);
                bound[i + 3] = (int) Math.ceil(Math.max(c[i], c[i + 3]) - 0.5) - 1;
            }
        }
        runOps(ops, env);
    }

    // ------------------------------------------------------------------ values

    Expr.Node compile(String src) {
        Expr.Node n = exprs.get(src);
        if (n == null) {
            n = Expr.compile(src, vars);
            exprs.put(src, n);
        }
        return n;
    }

    double eval(JsonElement e, String what) {
        if (e != null && e.isJsonPrimitive()) {
            if (e.getAsJsonPrimitive().isNumber()) return e.getAsDouble();
            if (e.getAsJsonPrimitive().isBoolean()) return e.getAsBoolean() ? 1 : 0;
            double r = compile(e.getAsString()).eval(vars.v);
            if (Double.isNaN(r) || Double.isInfinite(r)) throw new IllegalArgumentException(what + ": expression \"" + e.getAsString() + "\" is not a finite number");
            return r;
        }
        throw new IllegalArgumentException(what + " must be a number or an expression string, got " + e);
    }

    double[] vec(JsonElement e, int n, String what, boolean scalarOk) {
        double[] r = new double[n];
        if (e != null && e.isJsonArray()) {
            JsonArray a = e.getAsJsonArray();
            if (a.size() != n) throw new IllegalArgumentException(what + " must have " + n + " numbers, got " + a);
            for (int i = 0; i < n; i++) r[i] = eval(a.get(i), what);
            return r;
        }
        if (scalarOk && e != null && e.isJsonPrimitive()) {
            double v = eval(e, what);
            for (int i = 0; i < n; i++) r[i] = v;
            return r;
        }
        throw new IllegalArgumentException(what + " must be a list of " + n + " numbers, got " + e);
    }

    private static JsonObject obj(JsonObject o, String k) {
        return o.has(k) && o.get(k).isJsonObject() ? o.getAsJsonObject(k) : null;
    }

    private static JsonArray arr(JsonObject o, String k) {
        return o.has(k) && o.get(k).isJsonArray() ? o.getAsJsonArray(k) : null;
    }

    private static String brief(JsonObject o) {
        String s = o.toString();
        return s.length() > 160 ? s.substring(0, 160) + "..." : s;
    }

    // ------------------------------------------------------------------ ops

    private void runOps(JsonArray ops, Env env) {
        for (JsonElement e : ops) {
            if (!e.isJsonObject()) throw new IllegalArgumentException("Each op must be an object, got " + e);
            JsonObject o = e.getAsJsonObject();
            try {
                runOp(o, env);
            } catch (OpError ex) {
                throw ex;
            } catch (IllegalArgumentException | IllegalStateException | ClassCastException | UnsupportedOperationException | IndexOutOfBoundsException
                     | NullPointerException ex) {
                throw new OpError((ex.getMessage() == null ? ex.toString() : ex.getMessage()) + "  [in op " + brief(o) + "]");
            }
        }
    }

    private static int mode(String s) {
        switch (s.toLowerCase()) {
            case "add": case "set": return ADD;
            case "cut": case "carve": case "remove": case "subtract": return CUT;
            case "paint": case "replace": return PAINT;
            case "keep": case "fill": return KEEP;
            default: throw new IllegalArgumentException("op must be add, cut, paint or keep, got '" + s + "'");
        }
    }

    private void runOp(JsonObject o, Env env) {
        String type = o.has("type") ? o.get("type").getAsString() : o.has("part") ? "part" : o.has("ops") ? "group" : null;
        if (type == null) throw new IllegalArgumentException("Op has no 'type'");
        if (type.equals("for")) {
            runFor(o, env);
            return;
        }
        Mat mat = o.has("mat") && !o.get("mat").isJsonNull() ? Mat.compile(o.get("mat"), env.scope) : env.mat;
        int mode = o.has("op") ? mode(o.get("op").getAsString()) : env.mode;
        short only = env.only;
        if (o.has("only")) {
            only = Mat.compile(o.get("only"), env.scope).solid();
            if (only == 0) throw new IllegalArgumentException("'only' must be one plain block material");
        }
        boolean part = type.equals("part");
        if (part || type.equals("group")) {
            if (env.depth > 24) throw new IllegalArgumentException("Groups / parts are nested too deeply (a part that contains itself?)");
            JsonArray ops;
            Mat.Scope scope = env.scope;
            if (part) {
                String name = o.has("part") ? o.get("part").getAsString() : o.has("name") ? o.get("name").getAsString() : null;
                if (name == null) throw new IllegalArgumentException("part needs 'name'");
                JsonElement def = parts != null && parts.has(name) ? parts.get(name) : lib != null ? lib.part(name) : null;
                if (def == null) throw new IllegalArgumentException("Unknown part '" + name + "'. Define it in 'parts' or save it with detail_part.");
                if (def.isJsonArray()) {
                    ops = def.getAsJsonArray();
                } else {
                    JsonObject d = def.getAsJsonObject();
                    ops = arr(d, "ops");
                    if (ops == null) throw new IllegalArgumentException("Part '" + name + "' has no 'ops'");
                    if (obj(d, "materials") != null) scope = new Mat.Scope(scope, obj(d, "materials"), pal, vars);
                    JsonObject params = obj(d, "params");
                    if (params != null) for (Map.Entry<String, JsonElement> e : params.entrySet()) vars.set(e.getKey(), eval(e.getValue(), "params." + e.getKey()));
                }
                JsonObject args = obj(o, "args");
                if (args != null) for (Map.Entry<String, JsonElement> e : args.entrySet()) vars.set(e.getKey(), eval(e.getValue(), "args." + e.getKey()));
                JsonObject mats = obj(o, "mats");
                if (mats != null) {
                    scope = new Mat.Scope(scope, null, pal, vars);
                    for (Map.Entry<String, JsonElement> e : mats.entrySet()) scope.alias(e.getKey(), Mat.compile(e.getValue(), env.scope));
                }
            } else {
                ops = arr(o, "ops");
                if (ops == null) throw new IllegalArgumentException("group needs 'ops'");
                JsonObject gv = obj(o, "vars");
                if (gv != null) for (Map.Entry<String, JsonElement> e : gv.entrySet()) vars.set(e.getKey(), eval(e.getValue(), "vars." + e.getKey()));
            }
            double[] pivot = {0, 0, 0};
            Xf local = localXf(o, pivot);
            for (Xf outer : instances(o, pivot, local)) {
                Env c = new Env();
                c.xf = env.xf.mul(outer).mul(local);
                c.mat = mat;
                c.scope = scope;
                c.mode = mode;
                c.only = only;
                c.depth = env.depth + 1;
                runOps(ops, c);
            }
            return;
        }
        Args a = new Args(o, this, env.scope, type);
        List<Shape> shapes = Shapes.make(type, a);
        double[] bb = null;
        for (Shape s : shapes) {
            if (bb == null) bb = s.bb.clone();
            else for (int i = 0; i < 3; i++) {
                bb[i] = Math.min(bb[i], s.bb[i]);
                bb[i + 3] = Math.max(bb[i + 3], s.bb[i + 3]);
            }
        }
        double[] pivot = {(bb[0] + bb[3]) / 2, (bb[1] + bb[4]) / 2, (bb[2] + bb[5]) / 2};
        double[] clip = o.has("clip") ? vec(o.get("clip"), 6, type + ".clip", false) : null;
        Xf local = localXf(o, pivot);
        for (Xf outer : instances(o, pivot, local)) {
            Xf w = env.xf.mul(outer).mul(local);
            for (Shape s : shapes) raster(s, w, mat, mode, only, clip);
        }
    }

    private void runFor(JsonObject o, Env env) {
        String var = o.has("var") ? o.get("var").getAsString() : "i";
        double from = o.has("from") ? eval(o.get("from"), "for.from") : 0;
        double step = o.has("step") ? eval(o.get("step"), "for.step") : 1;
        int count;
        if (o.has("count")) count = (int) Math.round(eval(o.get("count"), "for.count"));
        else if (o.has("to") && step != 0) count = (int) Math.floor((eval(o.get("to"), "for.to") - from) / step + 1e-9) + 1;
        else throw new IllegalArgumentException("for needs 'count' or 'to'");
        if (count > 100000) throw new IllegalArgumentException("for loop runs " + count + " times (max 100000)");
        JsonArray ops = arr(o, "ops");
        if (ops == null) throw new IllegalArgumentException("for needs 'ops'");
        for (int k = 0; k < count; k++) {
            vars.set(var, from + k * step);
            runOps(ops, env);
        }
    }

    // ------------------------------------------------------------------ transforms

    private Xf localXf(JsonObject o, double[] defPivot) {
        Xf m = Xf.identity();
        boolean any = false;
        if (o.has("mirror")) {
            String s = o.get("mirror").getAsString().toLowerCase();
            m = Xf.scale(s.contains("x") ? -1 : 1, s.contains("y") ? -1 : 1, s.contains("z") ? -1 : 1).mul(m);
            any = true;
        }
        if (o.has("scale")) {
            double[] s = vec(o.get("scale"), 3, "scale", true);
            m = Xf.scale(s[0], s[1], s[2]).mul(m);
            any = true;
        }
        if (o.has("rotate")) {
            JsonElement r = o.get("rotate");
            double rx = 0, ry = 0, rz = 0;
            if (r.isJsonArray()) {
                double[] a = vec(r, 3, "rotate", false);
                rx = a[0];
                ry = a[1];
                rz = a[2];
            } else {
                ry = eval(r, "rotate");
            }
            m = Xf.rotate(2, rz).mul(Xf.rotate(1, ry)).mul(Xf.rotate(0, rx)).mul(m);
            any = true;
        }
        if (any) {
            double[] p = o.has("pivot") ? vec(o.get("pivot"), 3, "pivot", false) : defPivot;
            m = m.about(p[0], p[1], p[2]);
        }
        if (o.has("move")) {
            double[] t = vec(o.get("move"), 3, "move", false);
            m = Xf.translate(t[0], t[1], t[2]).mul(m);
        }
        return m;
    }

    private static List<Xf> combine(List<Xf> outer, List<Xf> inner) {
        List<Xf> r = new ArrayList<>(outer.size() * inner.size());
        for (Xf a : outer) for (Xf b : inner) r.add(a.mul(b));
        if (r.size() > 50000) throw new IllegalArgumentException("Too many copies of one op (" + r.size() + ", max 50000)");
        return r;
    }

    /** Copies of an op: array (grid of translations), radial (around an axis), symmetry (mirror planes). */
    private List<Xf> instances(JsonObject o, double[] pivot, Xf local) {
        List<Xf> list = new ArrayList<>();
        list.add(Xf.identity());
        JsonObject ar = obj(o, "array");
        if (ar != null) {
            double[] step = vec(ar.get("step"), 3, "array.step", false);
            List<Xf> n = new ArrayList<>();
            JsonElement c = ar.get("count");
            if (c != null && c.isJsonArray()) {
                double[] cnt = vec(c, 3, "array.count", false);
                for (int iy = 0; iy < Math.max(1, (int) cnt[1]); iy++)
                    for (int iz = 0; iz < Math.max(1, (int) cnt[2]); iz++)
                        for (int ix = 0; ix < Math.max(1, (int) cnt[0]); ix++)
                            n.add(Xf.translate(ix * step[0], iy * step[1], iz * step[2]));
            } else {
                int cnt = (int) Math.round(eval(c, "array.count"));
                for (int k = 0; k < cnt; k++) n.add(Xf.translate(k * step[0], k * step[1], k * step[2]));
            }
            list = combine(n, list);
        }
        JsonObject rd = obj(o, "radial");
        if (rd != null) {
            int count = (int) Math.round(eval(rd.get("count"), "radial.count"));
            double[] c = rd.has("center") ? vec(rd.get("center"), 3, "radial.center", false) : new double[]{0, 0, 0};
            int ax = rd.has("axis") ? Shapes.axisOf(rd.get("axis").getAsString()) : 1;
            double angle = rd.has("angle") ? eval(rd.get("angle"), "radial.angle") : 360;
            double start = rd.has("start") ? eval(rd.get("start"), "radial.start") : 0;
            double rise = rd.has("rise") ? eval(rd.get("rise"), "radial.rise") : 0;
            boolean face = !rd.has("face") || rd.get("face").getAsBoolean();
            double stepA = Math.abs(angle) >= 360 - 1e-9 ? angle / Math.max(1, count) : count > 1 ? angle / (count - 1) : 0;
            double[] pv = new double[3], q = new double[3];
            local.apply(pivot[0], pivot[1], pivot[2], pv);
            List<Xf> n = new ArrayList<>();
            for (int j = 0; j < count; j++) {
                Xf rot = Xf.rotate(ax, start + j * stepA).about(c[0], c[1], c[2]);
                Xf t = rot;
                if (!face) {
                    rot.apply(pv[0], pv[1], pv[2], q);
                    t = Xf.translate(q[0] - pv[0], q[1] - pv[1], q[2] - pv[2]);
                }
                if (rise != 0) t = Xf.translate(ax == 0 ? rise * j : 0, ax == 1 ? rise * j : 0, ax == 2 ? rise * j : 0).mul(t);
                n.add(t);
            }
            list = combine(n, list);
        }
        JsonObject sy = obj(o, "symmetry");
        if (sy != null) {
            String[] names = {"x", "y", "z"};
            for (int i = 0; i < 3; i++) {
                if (!sy.has(names[i])) continue;
                double c = eval(sy.get(names[i]), "symmetry." + names[i]);
                Xf mir = Xf.scale(i == 0 ? -1 : 1, i == 1 ? -1 : 1, i == 2 ? -1 : 1).about(i == 0 ? c : 0, i == 1 ? c : 0, i == 2 ? c : 0);
                List<Xf> n = new ArrayList<>(list);
                for (Xf e : list) n.add(mir.mul(e));
                list = n;
            }
        }
        return list;
    }

    // ------------------------------------------------------------------ rasteriser

    private void raster(Shape s, Xf w, Mat mat, int mode, short only, double[] clip) {
        double[] bb = s.bb.clone();
        if (clip != null) {
            for (int i = 0; i < 3; i++) {
                bb[i] = Math.max(bb[i], Math.min(clip[i], clip[i + 3]));
                bb[i + 3] = Math.min(bb[i + 3], Math.max(clip[i], clip[i + 3]));
                if (bb[i] >= bb[i + 3]) return;
            }
        }
        double[] p = new double[3];
        double minx = Double.MAX_VALUE, miny = minx, minz = minx, maxx = -Double.MAX_VALUE, maxy = maxx, maxz = maxx;
        for (int c = 0; c < 8; c++) {
            w.apply(bb[(c & 1) == 0 ? 0 : 3], bb[(c & 2) == 0 ? 1 : 4], bb[(c & 4) == 0 ? 2 : 5], p);
            minx = Math.min(minx, p[0]);
            miny = Math.min(miny, p[1]);
            minz = Math.min(minz, p[2]);
            maxx = Math.max(maxx, p[0]);
            maxy = Math.max(maxy, p[1]);
            maxz = Math.max(maxz, p[2]);
        }
        if (maxx - minx > 1e7 || maxy - miny > 1e7 || maxz - minz > 1e7) throw new IllegalArgumentException("Shape is absurdly large");
        int x0 = (int) Math.floor(minx - 1e-6), x1 = (int) Math.ceil(maxx + 1e-6) - 1;
        int y0 = (int) Math.floor(miny - 1e-6), y1 = (int) Math.ceil(maxy + 1e-6) - 1;
        int z0 = (int) Math.floor(minz - 1e-6), z1 = (int) Math.ceil(maxz + 1e-6) - 1;
        if (bound != null) {
            x0 = Math.max(x0, bound[0]);
            y0 = Math.max(y0, bound[1]);
            z0 = Math.max(z0, bound[2]);
            x1 = Math.min(x1, bound[3]);
            y1 = Math.min(y1, bound[4]);
            z1 = Math.min(z1, bound[5]);
            if (x1 < x0 || y1 < y0 || z1 < z0) return;
        }
        long vol = (long) (x1 - x0 + 1) * (y1 - y0 + 1) * (z1 - z0 + 1);
        if (vol <= 0) return;
        work += vol;
        if (work > maxWork) throw new IllegalArgumentException("Model is too heavy for one call (more than " + maxWork + " voxel tests). Split it into several calls.");
        if (System.nanoTime() > deadlineNanos) throw new IllegalArgumentException("Model took too long to compute. Split it into several calls.");
        prims++;
        double[] m = w.inverse().m;
        for (int y = y0; y <= y1; y++) {
            double cy = y + 0.5;
            for (int z = z0; z <= z1; z++) {
                double cz = z + 0.5;
                double rx = m[1] * cy + m[2] * cz + m[3], ry = m[5] * cy + m[6] * cz + m[7], rz = m[9] * cy + m[10] * cz + m[11];
                for (int x = x0; x <= x1; x++) {
                    double cx = x + 0.5;
                    double lx = m[0] * cx + rx, ly = m[4] * cx + ry, lz = m[8] * cx + rz;
                    if (clip != null && (lx < bb[0] || lx >= bb[3] || ly < bb[1] || ly >= bb[4] || lz < bb[2] || lz >= bb[5])) continue;
                    if (!s.in(lx, ly, lz)) continue;
                    if (mode == CUT) {
                        if (only != 0 && buf.get(x, y, z) != only) continue;
                        buf.set(x, y, z, (short) 0);
                        continue;
                    }
                    short id = s.own(lx, ly, lz);
                    if (id == 0) continue;
                    if (id < 0) {
                        if (mat == null) throw new IllegalArgumentException("No material: set 'mat' on the op, on a parent group or on the build");
                        id = mat.local ? mat.at((int) Math.floor(lx), (int) Math.floor(ly), (int) Math.floor(lz)) : mat.at(x, y, z);
                        if (id == 0) continue;
                    }
                    if (mode == PAINT) {
                        short cur = buf.get(x, y, z);
                        if (cur == 0 || (only != 0 && cur != only)) continue;
                    } else if (mode == KEEP) {
                        if (buf.get(x, y, z) != 0) continue;
                    } else if (only != 0 && buf.get(x, y, z) != only) {
                        continue;
                    }
                    buf.set(x, y, z, id);
                }
            }
        }
    }
}
