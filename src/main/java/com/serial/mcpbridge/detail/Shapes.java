package com.serial.mcpbridge.detail;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Primitive solids. Coordinates are continuous grid units: voxel i spans [i, i+1) and is filled when its centre is
 * inside the shape, so a box at 0 with size 16 fills voxels 0..15 exactly.
 */
public final class Shapes {
    private Shapes() {}

    public static final String TYPES = "box sphere dome cylinder cone torus line path prism revolve wedge roof arch stairs voxels sprite expr";
    private static final double[] ZERO = {0, 0, 0};
    private static final double BIG = 1e9;

    public static List<Shape> make(String type, Args a) {
        switch (type) {
            case "box": return one(box(a));
            case "sphere": case "ellipsoid": return one(sphere(a, false));
            case "dome": return one(sphere(a, true));
            case "cylinder": case "tube": return one(cylinder(a, false));
            case "cone": return one(cylinder(a, true));
            case "torus": return one(torus(a));
            case "line": case "path": return path(a);
            case "prism": case "extrude": return one(prism(a));
            case "revolve": case "lathe": return one(revolve(a));
            case "wedge": return one(wedge(a));
            case "roof": return one(roof(a));
            case "arch": return one(arch(a));
            case "stairs": return one(stairs(a));
            case "voxels": return one(voxels(a));
            case "sprite": return one(sprite(a));
            case "expr": return one(expr(a));
            default:
                throw new IllegalArgumentException("Unknown op type '" + type + "'. Types: group part for " + TYPES);
        }
    }

    private static List<Shape> one(Shape s) {
        return Collections.singletonList(s);
    }

    static int axisOf(String s) {
        switch (s.toLowerCase()) {
            case "x": return 0;
            case "y": return 1;
            case "z": return 2;
            default: throw new IllegalArgumentException("axis must be x, y or z, got '" + s + "'");
        }
    }

    // axis frame (a, b, u): u runs along the axis. y: a=x b=z; x: a=z b=y; z: a=x b=y
    private static double fa(int ax, double x, double y, double z) {
        return ax == 0 ? z : x;
    }

    private static double fb(int ax, double x, double y, double z) {
        return ax == 1 ? z : y;
    }

    private static double fu(int ax, double x, double y, double z) {
        return ax == 0 ? x : ax == 1 ? y : z;
    }

    private static Shape frameBounds(Shape s, int ax, double[] c, double a1, double b1, double u1, double a2, double b2, double u2) {
        if (ax == 1) return s.bounds(c[0] + a1, c[1] + u1, c[2] + b1, c[0] + a2, c[1] + u2, c[2] + b2);
        if (ax == 0) return s.bounds(c[0] + u1, c[1] + b1, c[2] + a1, c[0] + u2, c[1] + b2, c[2] + a2);
        return s.bounds(c[0] + a1, c[1] + b1, c[2] + u1, c[0] + a2, c[1] + b2, c[2] + u2);
    }

    /** Circle or regular polygon cross section, optionally limited to an angular range. */
    private static final class Radial {
        final int sides;
        final double phase, a0, sweep;
        final boolean arc;

        Radial(Args a) {
            sides = a.integer("sides", 0);
            phase = Math.toRadians(a.num("phase", 0));
            double[] ar = a.vec("arc", 2, null);
            arc = ar != null;
            a0 = arc ? ar[0] : 0;
            sweep = arc ? ar[1] - ar[0] : 360;
        }

        /** Radius of the unit circle / unit polygon passing through (da, db): at most 1 means inside. */
        double norm(double da, double db) {
            double r = Math.sqrt(da * da + db * db);
            if (sides < 3) return r;
            double sec = 2 * Math.PI / sides;
            double th = Math.atan2(db, da) - phase;
            th -= Math.floor(th / sec) * sec;
            return r * Math.cos(th - sec / 2) / Math.cos(sec / 2);
        }

        boolean inArc(double da, double db) {
            if (!arc) return true;
            double d = Math.toDegrees(Math.atan2(db, da)) - a0;
            d -= Math.floor(d / 360.0) * 360.0;
            return d <= sweep;
        }
    }

    // ------------------------------------------------------------------ box

    private static boolean rounded(double x, double y, double z, double x1, double y1, double z1, double x2, double y2, double z2, double r, int rax) {
        double px = rax == 0 ? 0 : Math.max(0, Math.abs(x - (x1 + x2) / 2) - ((x2 - x1) / 2 - r));
        double py = rax == 1 ? 0 : Math.max(0, Math.abs(y - (y1 + y2) / 2) - ((y2 - y1) / 2 - r));
        double pz = rax == 2 ? 0 : Math.max(0, Math.abs(z - (z1 + z2) / 2) - ((z2 - z1) / 2 - r));
        return px * px + py * py + pz * pz <= r * r;
    }

    private static Shape box(Args a) {
        double[] size = a.vec("size", 3, null, true);
        if (size == null) throw new IllegalArgumentException("box needs 'size' [w,h,d]");
        double[] at;
        if (a.has("center")) {
            double[] c = a.vecReq("center", 3);
            at = new double[]{c[0] - size[0] / 2, c[1] - size[1] / 2, c[2] - size[2] / 2};
        } else {
            at = a.vec("at", 3, ZERO);
        }
        final double x1 = at[0], y1 = at[1], z1 = at[2], x2 = x1 + size[0], y2 = y1 + size[1], z2 = z1 + size[2];
        final double t = a.num("hollow", 0), r = a.num("round", 0);
        final int rax = a.has("round_axis") ? axisOf(a.str("round_axis", "y")) : -1;
        String open = a.str("open", "").toLowerCase();
        boolean top = open.contains("top");
        if (top) open = open.replace("top", "");
        final double ix1 = open.contains("x") ? -BIG : x1 + t, ix2 = open.contains("x") ? BIG : x2 - t;
        final double iy1 = open.contains("y") ? -BIG : y1 + t, iy2 = open.contains("y") || top ? BIG : y2 - t;
        final double iz1 = open.contains("z") ? -BIG : z1 + t, iz2 = open.contains("z") ? BIG : z2 - t;
        return new Shape() {
            @Override
            public boolean in(double x, double y, double z) {
                if (x < x1 || x >= x2 || y < y1 || y >= y2 || z < z1 || z >= z2) return false;
                if (r > 0 && !rounded(x, y, z, x1, y1, z1, x2, y2, z2, r, rax)) return false;
                if (t > 0 && x >= ix1 && x < ix2 && y >= iy1 && y < iy2 && z >= iz1 && z < iz2)
                    return r > t && !rounded(x, y, z, ix1, iy1, iz1, ix2, iy2, iz2, r - t, rax);
                return true;
            }
        }.bounds(x1, y1, z1, x2, y2, z2);
    }

    // ------------------------------------------------------------------ round things

    private static Shape sphere(Args a, final boolean dome) {
        final double[] c = a.vec("center", 3, a.vec("at", 3, ZERO));
        double r = a.num("r", 4);
        double[] rr = a.vec("radii", 3, null);
        final double rx = rr != null ? rr[0] : r, ry = rr != null ? rr[1] : r, rz = rr != null ? rr[2] : r;
        final double t = a.num("hollow", 0);
        final boolean hole = t > 0 && rx > t && ry > t && rz > t;
        return new Shape() {
            @Override
            public boolean in(double x, double y, double z) {
                double dx = x - c[0], dy = y - c[1], dz = z - c[2];
                if (dome && dy < 0) return false;
                if (sq(dx / rx) + sq(dy / ry) + sq(dz / rz) > 1) return false;
                return !hole || sq(dx / (rx - t)) + sq(dy / (ry - t)) + sq(dz / (rz - t)) > 1;
            }
        }.bounds(c[0] - rx, dome ? c[1] : c[1] - ry, c[2] - rz, c[0] + rx, c[1] + ry, c[2] + rz);
    }

    private static double sq(double v) {
        return v * v;
    }

    private static Shape cylinder(Args a, boolean cone) {
        final double[] base = a.vec("base", 3, a.vec("center", 3, a.vec("at", 3, ZERO)));
        final int ax = axisOf(a.str("axis", "y"));
        double r = a.num("r", 4);
        double[] rr = a.vec("radii", 2, null);
        final double ra = rr != null ? rr[0] : r, rb = rr != null ? rr[1] : r;
        final double h = a.req("h");
        if (h <= 0 || ra <= 0 || rb <= 0) throw new IllegalArgumentException(a.type + " needs positive r and h");
        final double f2 = a.has("r2") ? a.num("r2", 0) / Math.max(ra, rb) : cone ? 0 : 1;
        final double t = a.num("hollow", 0);
        final Radial rad = new Radial(a);
        Shape s = new Shape() {
            @Override
            public boolean in(double x, double y, double z) {
                double dx = x - base[0], dy = y - base[1], dz = z - base[2];
                double u = fu(ax, dx, dy, dz);
                if (u < 0 || u >= h) return false;
                double f = 1 + (f2 - 1) * (u / h);
                double qa = ra * f, qb = rb * f;
                if (qa <= 0 || qb <= 0) return false;
                double da = fa(ax, dx, dy, dz), db = fb(ax, dx, dy, dz);
                if (rad.norm(da / qa, db / qb) > 1) return false;
                if (t > 0 && qa > t && qb > t && rad.norm(da / (qa - t), db / (qb - t)) <= 1) return false;
                return rad.inArc(da, db);
            }
        };
        double m = Math.max(1, f2);
        return frameBounds(s, ax, base, -ra * m, -rb * m, 0, ra * m, rb * m, h);
    }

    private static Shape torus(Args a) {
        final double[] c = a.vec("center", 3, a.vec("at", 3, ZERO));
        final int ax = axisOf(a.str("axis", "y"));
        final double R = a.num("R", a.num("major", 8)), r = a.num("r", a.num("minor", 2));
        final double t = a.num("hollow", 0);
        final Radial rad = new Radial(a);
        Shape s = new Shape() {
            @Override
            public boolean in(double x, double y, double z) {
                double dx = x - c[0], dy = y - c[1], dz = z - c[2];
                double da = fa(ax, dx, dy, dz), db = fb(ax, dx, dy, dz), u = fu(ax, dx, dy, dz);
                double q = Math.sqrt(da * da + db * db) - R;
                double d2 = q * q + u * u;
                if (d2 > r * r) return false;
                if (t > 0 && r > t && d2 <= (r - t) * (r - t)) return false;
                return rad.inArc(da, db);
            }
        };
        return frameBounds(s, ax, c, -R - r, -R - r, -r, R + r, R + r, r);
    }

    // ------------------------------------------------------------------ lines and paths

    private static List<double[]> spline(List<double[]> p, int steps) {
        List<double[]> out = new ArrayList<>();
        int n = p.size();
        for (int i = 0; i < n - 1; i++) {
            double[] p0 = p.get(Math.max(i - 1, 0)), p1 = p.get(i), p2 = p.get(i + 1), p3 = p.get(Math.min(i + 2, n - 1));
            for (int s = 0; s < steps; s++) {
                double t = (double) s / steps, t2 = t * t, t3 = t2 * t;
                double[] q = new double[p1.length];
                for (int k = 0; k < q.length; k++)
                    q[k] = 0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                            + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3);
                out.add(q);
            }
        }
        out.add(p.get(n - 1));
        return out;
    }

    private static Shape capsule(final double[] p, final double[] q, final double r0, final double r1) {
        final double dx = q[0] - p[0], dy = q[1] - p[1], dz = q[2] - p[2];
        final double len2 = dx * dx + dy * dy + dz * dz;
        double m = Math.max(r0, r1);
        return new Shape() {
            @Override
            public boolean in(double x, double y, double z) {
                double vx = x - p[0], vy = y - p[1], vz = z - p[2];
                double t = len2 == 0 ? 0 : Math.max(0, Math.min(1, (vx * dx + vy * dy + vz * dz) / len2));
                double ex = vx - dx * t, ey = vy - dy * t, ez = vz - dz * t;
                double rr = r0 + (r1 - r0) * t;
                return ex * ex + ey * ey + ez * ez <= rr * rr;
            }
        }.bounds(Math.min(p[0], q[0]) - m, Math.min(p[1], q[1]) - m, Math.min(p[2], q[2]) - m,
                Math.max(p[0], q[0]) + m, Math.max(p[1], q[1]) + m, Math.max(p[2], q[2]) + m);
    }

    private static List<Shape> path(Args a) {
        List<double[]> pts;
        if (a.has("points")) {
            pts = a.points("points", 3);
        } else {
            pts = new ArrayList<>();
            pts.add(a.vecReq("from", 3));
            pts.add(a.vecReq("to", 3));
        }
        if (pts.size() < 2) throw new IllegalArgumentException(a.type + " needs at least 2 points");
        if (a.bool("closed", false)) pts.add(pts.get(0));
        double sag = a.num("sag", 0);
        if (sag != 0) {
            List<double[]> s = new ArrayList<>();
            for (int i = 0; i < pts.size() - 1; i++) {
                double[] p = pts.get(i), q = pts.get(i + 1);
                for (int k = 0; k < 12; k++) {
                    double t = k / 12.0;
                    s.add(new double[]{p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t - sag * 4 * t * (1 - t), p[2] + (q[2] - p[2]) * t});
                }
            }
            s.add(pts.get(pts.size() - 1));
            pts = s;
        } else if (a.bool("smooth", false) && pts.size() > 2) {
            pts = spline(pts, 8);
        }
        double r = a.num("r", 0.5), r2 = a.num("r2", r);
        double total = 0;
        double[] acc = new double[pts.size()];
        for (int i = 1; i < pts.size(); i++) {
            double[] p = pts.get(i - 1), q = pts.get(i);
            total += Math.sqrt(sq(q[0] - p[0]) + sq(q[1] - p[1]) + sq(q[2] - p[2]));
            acc[i] = total;
        }
        List<Shape> out = new ArrayList<>();
        for (int i = 1; i < pts.size(); i++) {
            double t0 = total == 0 ? 0 : acc[i - 1] / total, t1 = total == 0 ? 1 : acc[i] / total;
            out.add(capsule(pts.get(i - 1), pts.get(i), r + (r2 - r) * t0, r + (r2 - r) * t1));
        }
        return out;
    }

    // ------------------------------------------------------------------ polygons

    private static boolean inPoly(double[] px, double[] py, double x, double y) {
        boolean in = false;
        for (int i = 0, j = px.length - 1; i < px.length; j = i++) {
            if ((py[i] > y) != (py[j] > y) && x < (px[j] - px[i]) * (y - py[i]) / (py[j] - py[i]) + px[i]) in = !in;
        }
        return in;
    }

    private static double segDist2(double x, double y, double ax, double ay, double bx, double by) {
        double dx = bx - ax, dy = by - ay;
        double l2 = dx * dx + dy * dy;
        double t = l2 == 0 ? 0 : Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l2));
        return sq(x - ax - dx * t) + sq(y - ay - dy * t);
    }

    private static double polyDist2(double[] px, double[] py, double x, double y, boolean closed) {
        double best = Double.MAX_VALUE;
        for (int i = closed ? 0 : 1; i < px.length; i++) {
            int j = i == 0 ? px.length - 1 : i - 1;
            best = Math.min(best, segDist2(x, y, px[j], py[j], px[i], py[i]));
        }
        return best;
    }

    private static Shape prism(Args a) {
        List<double[]> pts = a.points("points", 2);
        if (pts.size() < 3) throw new IllegalArgumentException("prism needs at least 3 points");
        final int n = pts.size();
        final double[] px = new double[n], py = new double[n];
        double minU = BIG, maxU = -BIG, minV = BIG, maxV = -BIG;
        for (int i = 0; i < n; i++) {
            px[i] = pts.get(i)[0];
            py[i] = pts.get(i)[1];
            minU = Math.min(minU, px[i]);
            maxU = Math.max(maxU, px[i]);
            minV = Math.min(minV, py[i]);
            maxV = Math.max(maxV, py[i]);
        }
        final int ax = axisOf(a.str("axis", "z"));
        final double w0 = a.num("from", 0), w1 = w0 + a.num("depth", a.num("h", 1));
        final double t = a.num("hollow", 0);
        // (u, v, w): z -> (x, y, z); y -> (x, z, y); x -> (z, y, x)
        Shape s = new Shape() {
            @Override
            public boolean in(double x, double y, double z) {
                double u = ax == 0 ? z : x, v = ax == 1 ? z : y, w = ax == 0 ? x : ax == 1 ? y : z;
                if (w < w0 || w >= w1) return false;
                if (!inPoly(px, py, u, v)) return false;
                return t <= 0 || polyDist2(px, py, u, v, true) <= t * t;
            }
        };
        if (ax == 2) return s.bounds(minU, minV, w0, maxU, maxV, w1);
        if (ax == 1) return s.bounds(minU, w0, minV, maxU, w1, maxV);
        return s.bounds(w0, minV, minU, w1, maxV, maxU);
    }

    private static Shape revolve(Args a) {
        final double[] base = a.vec("base", 3, a.vec("center", 3, a.vec("at", 3, ZERO)));
        final int ax = axisOf(a.str("axis", "y"));
        List<double[]> pts = a.points("profile", 2);
        if (pts.size() < 2) throw new IllegalArgumentException("revolve needs a profile of at least 2 [radius,height] points");
        if (a.bool("smooth", false) && pts.size() > 2) pts = spline(pts, 8);
        final boolean closed = a.bool("closed", false);
        final int m = pts.size();
        final double[] lr = new double[m], lh = new double[m];
        double maxR = 0, minH = BIG, maxH = -BIG;
        for (int i = 0; i < m; i++) {
            lr[i] = Math.max(0, pts.get(i)[0]);
            lh[i] = pts.get(i)[1];
            maxR = Math.max(maxR, lr[i]);
            minH = Math.min(minH, lh[i]);
            maxH = Math.max(maxH, lh[i]);
        }
        // an open profile is closed along the axis
        final int n = closed ? m : m + 2;
        final double[] px = new double[n], py = new double[n];
        System.arraycopy(lr, 0, px, 0, m);
        System.arraycopy(lh, 0, py, 0, m);
        if (!closed) {
            px[m] = 0;
            py[m] = lh[m - 1];
            px[m + 1] = 0;
            py[m + 1] = lh[0];
        }
        final double t = a.num("hollow", 0);
        final Radial rad = new Radial(a);
        Shape s = new Shape() {
            @Override
            public boolean in(double x, double y, double z) {
                double dx = x - base[0], dy = y - base[1], dz = z - base[2];
                double da = fa(ax, dx, dy, dz), db = fb(ax, dx, dy, dz), u = fu(ax, dx, dy, dz);
                double r = rad.norm(da, db);
                if (!inPoly(px, py, r, u)) return false;
                if (t > 0 && polyDist2(lr, lh, r, u, closed) > t * t) return false;
                return rad.inArc(da, db);
            }
        };
        double e = rad.sides >= 3 ? maxR / Math.cos(Math.PI / rad.sides) : maxR;
        return frameBounds(s, ax, base, -e, -e, minH, e, e, maxH);
    }

    // ------------------------------------------------------------------ architecture helpers

    private static int dirOf(String d) {
        switch (d.toLowerCase()) {
            case "+x": case "x": case "east": return 0;
            case "-x": case "west": return 1;
            case "+z": case "z": case "south": return 2;
            case "-z": case "north": return 3;
            default: throw new IllegalArgumentException("dir must be +x, -x, +z or -z, got '" + d + "'");
        }
    }

    private static double along(int dir, double fx, double fz) {
        return dir == 0 ? fx : dir == 1 ? 1 - fx : dir == 2 ? fz : 1 - fz;
    }

    private static Shape wedge(Args a) {
        final double[] at = a.vec("at", 3, ZERO), s = a.vecReq("size", 3);
        final int dir = dirOf(a.str("dir", "+x"));
        final boolean flip = a.bool("flip", false);
        return new Shape() {
            @Override
            public boolean in(double x, double y, double z) {
                double fx = (x - at[0]) / s[0], fy = (y - at[1]) / s[1], fz = (z - at[2]) / s[2];
                if (fx < 0 || fx >= 1 || fy < 0 || fy >= 1 || fz < 0 || fz >= 1) return false;
                return (flip ? 1 - fy : fy) <= along(dir, fx, fz);
            }
        }.bounds(at[0], at[1], at[2], at[0] + s[0], at[1] + s[1], at[2] + s[2]);
    }

    private static Shape roof(Args a) {
        final double[] at = a.vec("at", 3, ZERO), s = a.vecReq("size", 3);
        final double w = s[0], h = s[1], d = s[2];
        String st = a.str("style", "gable").toLowerCase();
        final int style;
        switch (st) {
            case "gable": style = 0; break;
            case "hip": style = 1; break;
            case "pyramid": style = 2; break;
            case "shed": style = 3; break;
            default: throw new IllegalArgumentException("roof style must be gable, hip, pyramid or shed, got '" + st + "'");
        }
        final boolean ridgeX = a.has("ridge") ? axisOf(a.str("ridge", "x")) == 0 : w >= d;
        final int dir = dirOf(a.str("dir", "+x"));
        final double t = a.num("thickness", 0), p = a.num("curve", 1);
        return new Shape() {
            @Override
            public boolean in(double x, double y, double z) {
                double xr = x - at[0], yr = y - at[1], zr = z - at[2];
                if (xr < 0 || xr >= w || zr < 0 || zr >= d || yr < 0 || yr >= h) return false;
                double q;
                if (style == 0) q = ridgeX ? 1 - Math.abs(zr - d / 2) / (d / 2) : 1 - Math.abs(xr - w / 2) / (w / 2);
                else if (style == 1) q = Math.min(Math.min(xr, w - xr), Math.min(zr, d - zr)) / (Math.min(w, d) / 2);
                else if (style == 2) q = Math.min(1 - Math.abs(xr - w / 2) / (w / 2), 1 - Math.abs(zr - d / 2) / (d / 2));
                else q = along(dir, xr / w, zr / d);
                q = Math.max(0, Math.min(1, q));
                double top = h * (p == 1 ? q : Math.pow(q, p));
                return yr <= top && (t <= 0 || yr > top - t);
            }
        }.bounds(at[0], at[1], at[2], at[0] + w, at[1] + h, at[2] + d);
    }

    /** Opening profile: u across (centred), v up. */
    private static boolean archProfile(double u, double v, double half, double h, double rise, int style) {
        if (half <= 0 || h <= 0 || v < 0 || v >= h || Math.abs(u) > half) return false;
        double sp = h - rise;
        if (v <= sp || rise <= 0) return true;
        if (style == 1 && rise > half) {
            double c = (rise * rise - half * half) / (2 * half), R = half + c;
            return sq(Math.abs(u) + c) + sq(v - sp) <= R * R;
        }
        double R = (half * half + rise * rise) / (2 * rise);
        return u * u + sq(v - (h - R)) <= R * R;
    }

    private static Shape arch(Args a) {
        final double[] at = a.vec("at", 3, ZERO), s = a.vecReq("size", 3);
        final double w = s[0], h = s[1], depth = s[2], half = w / 2;
        final boolean alongX = axisOf(a.str("axis", "z")) == 0;
        String st = a.str("style", "round").toLowerCase();
        final int style;
        double defRise;
        switch (st) {
            case "round": style = 0; defRise = half; break;
            case "pointed": case "gothic": style = 1; defRise = w * 0.866; break;
            case "segmental": style = 0; defRise = half * 0.45; break;
            case "flat": style = 2; defRise = 0; break;
            default: throw new IllegalArgumentException("arch style must be round, pointed, segmental or flat, got '" + st + "'");
        }
        final double rise = Math.max(0, Math.min(h, a.num("rise", defRise)));
        final double f = a.num("frame", 0);
        Shape sh = new Shape() {
            @Override
            public boolean in(double x, double y, double z) {
                double u = (alongX ? z - at[2] : x - at[0]) - half, v = y - at[1], q = alongX ? x - at[0] : z - at[2];
                if (q < 0 || q >= depth) return false;
                if (!archProfile(u, v, half, h, rise, style)) return false;
                return f <= 0 || !archProfile(u, v, half - f, h - f, rise * (half - f) / half, style);
            }
        };
        return alongX ? sh.bounds(at[0], at[1], at[2], at[0] + depth, at[1] + h, at[2] + w)
                : sh.bounds(at[0], at[1], at[2], at[0] + w, at[1] + h, at[2] + depth);
    }

    private static Shape stairs(Args a) {
        final double[] at = a.vec("at", 3, ZERO), s = a.vecReq("size", 3);
        final int dir = dirOf(a.str("dir", "+x"));
        final int steps = Math.max(1, a.integer("steps", (int) Math.max(1, Math.round(s[1]))));
        final boolean open = a.bool("open", false);
        return new Shape() {
            @Override
            public boolean in(double x, double y, double z) {
                double fx = (x - at[0]) / s[0], fy = (y - at[1]) / s[1], fz = (z - at[2]) / s[2];
                if (fx < 0 || fx >= 1 || fy < 0 || fy >= 1 || fz < 0 || fz >= 1) return false;
                int k = Math.min(steps - 1, (int) Math.floor(along(dir, fx, fz) * steps));
                double f = fy * steps;
                return f < k + 1 && (!open || f >= k);
            }
        }.bounds(at[0], at[1], at[2], at[0] + s[0], at[1] + s[1], at[2] + s[2]);
    }

    // ------------------------------------------------------------------ pixel art and formulas

    private static Map<Character, Mat> charPalette(Args a) {
        if (!a.has("palette") || !a.o.get("palette").isJsonObject())
            throw new IllegalArgumentException(a.type + " needs 'palette' {char: material}");
        Map<Character, Mat> map = new HashMap<>();
        for (Map.Entry<String, JsonElement> e : a.o.getAsJsonObject("palette").entrySet()) {
            if (e.getKey().length() != 1) throw new IllegalArgumentException("Palette keys must be single characters, got '" + e.getKey() + "'");
            map.put(e.getKey().charAt(0), a.mat(e.getValue()));
        }
        return map;
    }

    private static void checkRow(String row, Map<Character, Mat> pal, String where) {
        for (int i = 0; i < row.length(); i++) {
            char c = row.charAt(i);
            if (c != ' ' && c != '.' && !pal.containsKey(c)) throw new IllegalArgumentException("Unknown palette char '" + c + "' in " + where);
        }
    }

    private static Shape voxels(Args a) {
        final double[] at = a.vec("at", 3, ZERO);
        final Map<Character, Mat> pal = charPalette(a);
        if (!a.has("layers") || !a.o.get("layers").isJsonArray()) throw new IllegalArgumentException("voxels needs 'layers' [[rows of layer 0], ...]");
        JsonArray layers = a.o.getAsJsonArray("layers");
        final String[][] rows = new String[layers.size()][];
        int w = 0, d = 0;
        for (int y = 0; y < rows.length; y++) {
            JsonArray l = layers.get(y).getAsJsonArray();
            rows[y] = new String[l.size()];
            d = Math.max(d, l.size());
            for (int z = 0; z < l.size(); z++) {
                rows[y][z] = l.get(z).getAsString();
                w = Math.max(w, rows[y][z].length());
                checkRow(rows[y][z], pal, "layer " + y + " row " + z);
            }
        }
        final int fw = w, fd = d, fh = rows.length;
        return new Shape() {
            @Override
            public boolean in(double x, double y, double z) {
                double lx = x - at[0], ly = y - at[1], lz = z - at[2];
                return lx >= 0 && lx < fw && ly >= 0 && ly < fh && lz >= 0 && lz < fd;
            }

            @Override
            public short own(double x, double y, double z) {
                int ix = (int) Math.floor(x - at[0]), iy = (int) Math.floor(y - at[1]), iz = (int) Math.floor(z - at[2]);
                String[] l = rows[iy];
                if (iz >= l.length || ix >= l[iz].length()) return 0;
                Mat m = pal.get(l[iz].charAt(ix));
                return m == null ? 0 : m.at(ix, iy, iz);
            }
        }.bounds(at[0], at[1], at[2], at[0] + w, at[1] + rows.length, at[2] + d);
    }

    private static Shape sprite(Args a) {
        final double[] at = a.vec("at", 3, ZERO);
        final Map<Character, Mat> pal = charPalette(a);
        if (!a.has("rows") || !a.o.get("rows").isJsonArray()) throw new IllegalArgumentException("sprite needs 'rows' (strings, top row first)");
        JsonArray ja = a.o.getAsJsonArray("rows");
        final String[] rows = new String[ja.size()];
        int w = 0;
        for (int i = 0; i < rows.length; i++) {
            rows[i] = ja.get(i).getAsString();
            w = Math.max(w, rows[i].length());
            checkRow(rows[i], pal, "row " + i);
        }
        final int facing = axisOf(a.str("facing", "z"));
        final double px = Math.max(1e-6, a.num("pixel", 1)), depth = a.num("depth", 1);
        final double sw = w * px, sh = rows.length * px;
        Shape s = new Shape() {
            private int col(double x, double y, double z) {
                return (int) Math.floor((facing == 0 ? z - at[2] : x - at[0]) / px);
            }

            private int row(double x, double y, double z) {
                if (facing == 1) return (int) Math.floor((z - at[2]) / px);
                return rows.length - 1 - (int) Math.floor((y - at[1]) / px);
            }

            @Override
            public boolean in(double x, double y, double z) {
                double q = facing == 0 ? x - at[0] : facing == 1 ? y - at[1] : z - at[2];
                if (q < 0 || q >= depth) return false;
                int c = col(x, y, z), r = row(x, y, z);
                return r >= 0 && r < rows.length && c >= 0 && c < rows[r].length();
            }

            @Override
            public short own(double x, double y, double z) {
                int c = col(x, y, z), r = row(x, y, z);
                Mat m = pal.get(rows[r].charAt(c));
                return m == null ? 0 : m.at(c, rows.length - 1 - r, 0);
            }
        };
        if (facing == 2) return s.bounds(at[0], at[1], at[2], at[0] + sw, at[1] + sh, at[2] + depth);
        if (facing == 0) return s.bounds(at[0], at[1], at[2], at[0] + depth, at[1] + sh, at[2] + sw);
        return s.bounds(at[0], at[1], at[2], at[0] + sw, at[1] + depth, at[2] + sh);
    }

    private static Shape expr(Args a) {
        final double[] at = a.vec("at", 3, ZERO), s = a.vecReq("size", 3);
        if (!a.has("inside")) throw new IllegalArgumentException("expr needs 'inside': an expression of x, y, z (relative to 'at') that is non-zero inside the shape");
        final Expr.Vars vars = a.m.vars;
        final int sx = vars.slot("x"), sy = vars.slot("y"), sz = vars.slot("z");
        final Expr.Node n = a.m.compile(a.str("inside", "0"));
        final double[] v = vars.v;
        return new Shape() {
            @Override
            public boolean in(double x, double y, double z) {
                double lx = x - at[0], ly = y - at[1], lz = z - at[2];
                if (lx < 0 || lx >= s[0] || ly < 0 || ly >= s[1] || lz < 0 || lz >= s[2]) return false;
                v[sx] = lx;
                v[sy] = ly;
                v[sz] = lz;
                return n.eval(v) != 0;
            }
        }.bounds(at[0], at[1], at[2], at[0] + s[0], at[1] + s[1], at[2] + s[2]);
    }
}
