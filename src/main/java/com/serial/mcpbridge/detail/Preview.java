package com.serial.mcpbridge.detail;

import java.awt.image.BufferedImage;
import java.util.Arrays;

/** Software renderer for a voxel model: orthographic view with depth buffer, face shading and outlines. No game client needed. */
public final class Preview {
    private Preview() {}

    public static final String VIEWS = "iso, iso2, iso3, iso4 (corner views), front (from south), back, left (from west), right, top, or [yaw, pitch] in degrees";

    /** yaw 0 = camera in the south looking north, 90 = camera in the east; pitch = degrees above the horizon. */
    public static double[] view(String name) {
        switch (name.toLowerCase()) {
            case "iso": return new double[]{35, 30};
            case "iso2": return new double[]{125, 30};
            case "iso3": return new double[]{215, 30};
            case "iso4": return new double[]{305, 30};
            case "front": case "south": return new double[]{0, 0};
            case "right": case "east": return new double[]{90, 0};
            case "back": case "north": return new double[]{180, 0};
            case "left": case "west": return new double[]{270, 0};
            case "top": return new double[]{0, 90};
            default: throw new IllegalArgumentException("Unknown view '" + name + "'. Views: " + VIEWS);
        }
    }

    private static final int[][] NORMALS = {{1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}};
    private static final double[] SHADE = {0.84, 0.62, 1.0, 0.45, 0.72, 0.54};

    /** rgb[id] = colour of palette id. bounds = min/max voxel (inclusive) of what should be framed. */
    public static BufferedImage render(VoxelBuf buf, int[] rgb, int[] bounds, double yawDeg, double pitchDeg, int maxSize, int background) {
        int n = buf.n;
        if (bounds == null) return blank(background);
        double yaw = Math.toRadians(yawDeg), pitch = Math.toRadians(Math.max(-89.9, Math.min(90, pitchDeg)));
        double cp = Math.cos(pitch), sp = Math.sin(pitch);
        // camera position direction c, forward f = -c, right r, up u = r x f
        double[] f = {-Math.sin(yaw) * cp, -sp, -Math.cos(yaw) * cp};
        double[] r = {Math.cos(yaw), 0, -Math.sin(yaw)};
        double[] u = {r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]};
        double minU = Double.MAX_VALUE, maxU = -minU, minV = minU, maxV = -minU;
        for (int c = 0; c < 8; c++) {
            double x = (c & 1) == 0 ? bounds[0] : bounds[3] + 1, y = (c & 2) == 0 ? bounds[1] : bounds[4] + 1, z = (c & 4) == 0 ? bounds[2] : bounds[5] + 1;
            double pu = x * r[0] + y * r[1] + z * r[2], pv = x * u[0] + y * u[1] + z * u[2];
            minU = Math.min(minU, pu);
            maxU = Math.max(maxU, pu);
            minV = Math.min(minV, pv);
            maxV = Math.max(maxV, pv);
        }
        int pad = 6;
        double span = Math.max(maxU - minU, maxV - minV);
        double s = Math.max(0.02, Math.min(12, (maxSize - 2 * pad) / Math.max(1e-6, span)));
        int w = (int) Math.ceil((maxU - minU) * s) + 2 * pad, h = (int) Math.ceil((maxV - minV) * s) + 2 * pad;
        float[] depth = new float[w * h];
        Arrays.fill(depth, Float.MAX_VALUE);
        int[] pix = new int[w * h];

        boolean[] vis = new boolean[6];
        for (int i = 0; i < 6; i++) vis[i] = NORMALS[i][0] * f[0] + NORMALS[i][1] * f[1] + NORMALS[i][2] * f[2] < -1e-6;
        int k = (int) Math.ceil(s * 1.6) + 1;
        double[] t = new double[k];
        for (int i = 0; i < k; i++) t[i] = (i + 0.5) / k;

        for (VoxelBuf.Blk b : buf.blocks()) {
            int ox = b.bx * n, oy = b.by * n, oz = b.bz * n;
            short[] v = b.v;
            int i = 0;
            for (int y = 0; y < n; y++)
                for (int z = 0; z < n; z++)
                    for (int x = 0; x < n; x++, i++) {
                        short id = v[i];
                        if (id == 0) continue;
                        int col = id > 0 && id < rgb.length ? rgb[id] : 0x808080;
                        for (int face = 0; face < 6; face++) {
                            if (!vis[face]) continue;
                            int[] nm = NORMALS[face];
                            int nx = x + nm[0], ny = y + nm[1], nz = z + nm[2];
                            short nb = nx >= 0 && nx < n && ny >= 0 && ny < n && nz >= 0 && nz < n
                                    ? v[(ny * n + nz) * n + nx] : peek(buf, ox + nx, oy + ny, oz + nz);
                            if (nb != 0) continue;
                            double sh = SHADE[face];
                            int c = 0xFF000000 | ((int) (((col >> 16) & 255) * sh) << 16) | ((int) (((col >> 8) & 255) * sh) << 8) | (int) ((col & 255) * sh);
                            int axis = face >> 1;
                            double fixed = (axis == 0 ? ox + x : axis == 1 ? oy + y : oz + z) + ((face & 1) == 0 ? 1 : 0);
                            for (int a = 0; a < k; a++)
                                for (int bq = 0; bq < k; bq++) {
                                    double px, py, pz;
                                    if (axis == 0) {
                                        px = fixed;
                                        py = oy + y + t[a];
                                        pz = oz + z + t[bq];
                                    } else if (axis == 1) {
                                        px = ox + x + t[a];
                                        py = fixed;
                                        pz = oz + z + t[bq];
                                    } else {
                                        px = ox + x + t[a];
                                        py = oy + y + t[bq];
                                        pz = fixed;
                                    }
                                    int sx = (int) ((px * r[0] + py * r[1] + pz * r[2] - minU) * s) + pad;
                                    int sy = (int) ((maxV - (px * u[0] + py * u[1] + pz * u[2])) * s) + pad;
                                    if (sx < 0 || sy < 0 || sx >= w || sy >= h) continue;
                                    float d = (float) (px * f[0] + py * f[1] + pz * f[2]);
                                    int idx = sy * w + sx;
                                    if (d < depth[idx]) {
                                        depth[idx] = d;
                                        pix[idx] = c;
                                    }
                                }
                        }
                    }
        }

        // outlines at depth steps make small details readable
        float edge = (float) Math.max(1.3, 2.2 / s);
        int[] out = new int[w * h];
        for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++) {
                int idx = y * w + x;
                float d = depth[idx];
                if (d == Float.MAX_VALUE) {
                    out[idx] = background;
                    continue;
                }
                boolean e = false;
                if (x + 1 < w && depth[idx + 1] - d > edge) e = true;
                else if (x > 0 && depth[idx - 1] - d > edge) e = true;
                else if (y + 1 < h && depth[idx + w] - d > edge) e = true;
                else if (y > 0 && depth[idx - w] - d > edge) e = true;
                int c = pix[idx];
                if (e) c = 0xFF000000 | ((((c >> 16) & 255) * 5 / 10) << 16) | ((((c >> 8) & 255) * 5 / 10) << 8) | ((c & 255) * 5 / 10);
                out[idx] = c;
            }
        BufferedImage img = new BufferedImage(w, h, BufferedImage.TYPE_INT_RGB);
        img.setRGB(0, 0, w, h, out, 0, w);
        return img;
    }

    private static short peek(VoxelBuf buf, int x, int y, int z) {
        int n = buf.n;
        VoxelBuf.Blk b = buf.find(Math.floorDiv(x, n), Math.floorDiv(y, n), Math.floorDiv(z, n));
        return b == null ? 0 : b.v[(Math.floorMod(y, n) * n + Math.floorMod(z, n)) * n + Math.floorMod(x, n)];
    }

    private static BufferedImage blank(int background) {
        BufferedImage img = new BufferedImage(64, 64, BufferedImage.TYPE_INT_RGB);
        for (int y = 0; y < 64; y++) for (int x = 0; x < 64; x++) img.setRGB(x, y, background);
        return img;
    }
}
