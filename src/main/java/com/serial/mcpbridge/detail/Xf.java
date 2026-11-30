package com.serial.mcpbridge.detail;

/** Affine transform (3x4, row major). */
public final class Xf {
    public final double[] m;

    private Xf(double[] m) {
        this.m = m;
    }

    public static Xf identity() {
        return new Xf(new double[]{1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0});
    }

    public static Xf translate(double x, double y, double z) {
        return new Xf(new double[]{1, 0, 0, x, 0, 1, 0, y, 0, 0, 1, z});
    }

    public static Xf scale(double x, double y, double z) {
        return new Xf(new double[]{x, 0, 0, 0, 0, y, 0, 0, 0, 0, z, 0});
    }

    // exact 0 / 1 / -1 for right angles so grid aligned models stay exact
    private static double snap(double v) {
        if (Math.abs(v) < 1e-12) return 0;
        if (Math.abs(v - 1) < 1e-12) return 1;
        if (Math.abs(v + 1) < 1e-12) return -1;
        return v;
    }

    /** axis 0 = x (+y turns to +z), 1 = y (+x turns to +z, clockwise seen from above), 2 = z (+x turns to +y). */
    public static Xf rotate(int axis, double deg) {
        double r = Math.toRadians(deg);
        double c = snap(Math.cos(r)), s = snap(Math.sin(r));
        if (axis == 0) return new Xf(new double[]{1, 0, 0, 0, 0, c, -s, 0, 0, s, c, 0});
        if (axis == 1) return new Xf(new double[]{c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0});
        return new Xf(new double[]{c, -s, 0, 0, s, c, 0, 0, 0, 0, 1, 0});
    }

    /** this * o: o is applied first. */
    public Xf mul(Xf o) {
        double[] a = m, b = o.m, r = new double[12];
        for (int i = 0; i < 3; i++) {
            for (int j = 0; j < 4; j++) {
                double v = a[i * 4] * b[j] + a[i * 4 + 1] * b[4 + j] + a[i * 4 + 2] * b[8 + j];
                if (j == 3) v += a[i * 4 + 3];
                r[i * 4 + j] = v;
            }
        }
        return new Xf(r);
    }

    public Xf about(double px, double py, double pz) {
        return translate(px, py, pz).mul(this).mul(translate(-px, -py, -pz));
    }

    public Xf inverse() {
        double a = m[0], b = m[1], c = m[2], d = m[4], e = m[5], f = m[6], g = m[8], h = m[9], i = m[10];
        double det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g);
        if (Math.abs(det) < 1e-12) throw new IllegalArgumentException("Transform is not invertible (scale 0?)");
        double[] r = new double[12];
        r[0] = snap((e * i - f * h) / det);
        r[1] = snap((c * h - b * i) / det);
        r[2] = snap((b * f - c * e) / det);
        r[4] = snap((f * g - d * i) / det);
        r[5] = snap((a * i - c * g) / det);
        r[6] = snap((c * d - a * f) / det);
        r[8] = snap((d * h - e * g) / det);
        r[9] = snap((b * g - a * h) / det);
        r[10] = snap((a * e - b * d) / det);
        r[3] = -(r[0] * m[3] + r[1] * m[7] + r[2] * m[11]);
        r[7] = -(r[4] * m[3] + r[5] * m[7] + r[6] * m[11]);
        r[11] = -(r[8] * m[3] + r[9] * m[7] + r[10] * m[11]);
        return new Xf(r);
    }

    public void apply(double x, double y, double z, double[] out) {
        out[0] = m[0] * x + m[1] * y + m[2] * z + m[3];
        out[1] = m[4] * x + m[5] * y + m[6] * z + m[7];
        out[2] = m[8] * x + m[9] * y + m[10] * z + m[11];
    }
}
