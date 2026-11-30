package com.serial.mcpbridge.detail;

/** Integer hashing and value noise used by material patterns and expressions. */
public final class Hash {
    private Hash() {}

    public static int mix(int x, int y, int z, int seed) {
        int h = seed * 0x9E3779B1 + x * 0x85EBCA6B;
        h ^= h >>> 15;
        h *= 0x2C1B3C6D;
        h += y * 0xC2B2AE35;
        h ^= h >>> 13;
        h *= 0x297A2D39;
        h += z * 0x27D4EB2F;
        h ^= h >>> 16;
        h *= 0x85EBCA6B;
        h ^= h >>> 13;
        return h;
    }

    /** Uniform value in [0, 1) for an integer cell. */
    public static double unit(int x, int y, int z, int seed) {
        return (mix(x, y, z, seed) >>> 8) / 16777216.0;
    }

    /** Smooth value noise in [0, 1). */
    public static double noise(double x, double y, double z, int seed) {
        int x0 = (int) Math.floor(x), y0 = (int) Math.floor(y), z0 = (int) Math.floor(z);
        double fx = x - x0, fy = y - y0, fz = z - z0;
        fx = fx * fx * (3 - 2 * fx);
        fy = fy * fy * (3 - 2 * fy);
        fz = fz * fz * (3 - 2 * fz);
        double c00 = lerp(unit(x0, y0, z0, seed), unit(x0 + 1, y0, z0, seed), fx);
        double c10 = lerp(unit(x0, y0 + 1, z0, seed), unit(x0 + 1, y0 + 1, z0, seed), fx);
        double c01 = lerp(unit(x0, y0, z0 + 1, seed), unit(x0 + 1, y0, z0 + 1, seed), fx);
        double c11 = lerp(unit(x0, y0 + 1, z0 + 1, seed), unit(x0 + 1, y0 + 1, z0 + 1, seed), fx);
        return lerp(lerp(c00, c10, fy), lerp(c01, c11, fy), fz);
    }

    private static double lerp(double a, double b, double t) {
        return a + (b - a) * t;
    }
}
