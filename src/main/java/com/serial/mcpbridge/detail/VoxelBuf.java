package com.serial.mcpbridge.detail;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Sparse voxel model: one short[n*n*n] per world block that is touched. Voxel coordinates are grid units relative to
 * the min corner of the origin block, value 0 = empty, otherwise a palette id.
 */
public final class VoxelBuf {
    /** Fills dst with what is already in the world for that block (edit mode). */
    public interface Loader {
        void load(int bx, int by, int bz, short[] dst);
    }

    public interface BoxSink {
        void box(int x1, int y1, int z1, int x2, int y2, int z2, short id);
    }

    public static final class Blk {
        public final int bx, by, bz;
        public final short[] v;
        public boolean dirty;

        Blk(int bx, int by, int bz, int size) {
            this.bx = bx;
            this.by = by;
            this.bz = bz;
            this.v = new short[size];
        }
    }

    public final int n;
    private final int n3;
    private final Map<Long, Blk> map = new HashMap<>();
    private final Loader loader;
    private final long maxVoxels;
    private Blk last;

    /** loader != null switches to edit mode: every touched block starts with its world content. */
    public VoxelBuf(int n, Loader loader, long maxVoxels) {
        if (n < 1 || n > 64) throw new IllegalArgumentException("grid must be 1..64");
        this.n = n;
        this.n3 = n * n * n;
        this.loader = loader;
        this.maxVoxels = maxVoxels;
    }

    public static long key(int bx, int by, int bz) {
        return ((long) (bx & 0x1FFFFF) << 42) | ((long) (by & 0x1FFFFF) << 21) | (bz & 0x1FFFFF);
    }

    public boolean editing() {
        return loader != null;
    }

    public Iterable<Blk> blocks() {
        return map.values();
    }

    public int blockCount() {
        return map.size();
    }

    public Blk find(int bx, int by, int bz) {
        Blk l = last;
        if (l != null && l.bx == bx && l.by == by && l.bz == bz) return l;
        Blk b = map.get(key(bx, by, bz));
        if (b != null) last = b;
        return b;
    }

    public Blk obtain(int bx, int by, int bz) {
        Blk b = find(bx, by, bz);
        if (b != null) return b;
        if ((long) (map.size() + 1) * n3 > maxVoxels)
            throw new IllegalArgumentException("Model is too large for one call: more than " + maxVoxels + " voxels of working space ("
                    + map.size() + " blocks at grid " + n + "). Split it into several calls or use a smaller grid.");
        b = new Blk(bx, by, bz, n3);
        if (loader != null) loader.load(bx, by, bz, b.v);
        map.put(key(bx, by, bz), b);
        last = b;
        return b;
    }

    private int idx(int x, int y, int z) {
        return (Math.floorMod(y, n) * n + Math.floorMod(z, n)) * n + Math.floorMod(x, n);
    }

    public short get(int x, int y, int z) {
        int bx = Math.floorDiv(x, n), by = Math.floorDiv(y, n), bz = Math.floorDiv(z, n);
        Blk b = loader != null ? obtain(bx, by, bz) : find(bx, by, bz);
        return b == null ? 0 : b.v[idx(x, y, z)];
    }

    public void set(int x, int y, int z, short id) {
        int bx = Math.floorDiv(x, n), by = Math.floorDiv(y, n), bz = Math.floorDiv(z, n);
        Blk b;
        if (id == 0 && loader == null) {
            b = find(bx, by, bz);
            if (b == null) return;
        } else {
            b = obtain(bx, by, bz);
        }
        int i = idx(x, y, z);
        if (b.v[i] != id) {
            b.v[i] = id;
            b.dirty = true;
        }
    }

    /** id when every voxel of the block has the same value (0 = completely empty), otherwise -1. */
    public static int uniform(short[] v) {
        short f = v[0];
        for (int i = 1; i < v.length; i++) if (v[i] != f) return -1;
        return f;
    }

    /** Greedy merge of equal voxels into cuboids (half open, block local grid coordinates). Returns the number of boxes. */
    public static int mesh(short[] v, int n, BoxSink sink) {
        boolean[] used = new boolean[v.length];
        int count = 0;
        for (int y = 0; y < n; y++) {
            for (int z = 0; z < n; z++) {
                for (int x = 0; x < n; x++) {
                    int i = (y * n + z) * n + x;
                    short id = v[i];
                    if (id == 0 || used[i]) continue;
                    int x2 = x + 1;
                    while (x2 < n && v[i + (x2 - x)] == id && !used[i + (x2 - x)]) x2++;
                    int z2 = z + 1;
                    grow:
                    while (z2 < n) {
                        int row = (y * n + z2) * n;
                        for (int xx = x; xx < x2; xx++) if (v[row + xx] != id || used[row + xx]) break grow;
                        z2++;
                    }
                    int y2 = y + 1;
                    up:
                    while (y2 < n) {
                        for (int zz = z; zz < z2; zz++) {
                            int row = (y2 * n + zz) * n;
                            for (int xx = x; xx < x2; xx++) if (v[row + xx] != id || used[row + xx]) break up;
                        }
                        y2++;
                    }
                    for (int yy = y; yy < y2; yy++)
                        for (int zz = z; zz < z2; zz++) {
                            int row = (yy * n + zz) * n;
                            for (int xx = x; xx < x2; xx++) used[row + xx] = true;
                        }
                    sink.box(x, y, z, x2, y2, z2, id);
                    count++;
                }
            }
        }
        return count;
    }

    public static final class Stats {
        public long voxels;
        public int blocks, dirtyBlocks, fullBlocks;
        /** min x,y,z and max x,y,z (inclusive) of the filled voxels, null when the model is empty. */
        public int[] bounds;
        public long[] perId;
    }

    public Stats stats(int paletteSize) {
        Stats s = new Stats();
        s.perId = new long[paletteSize + 1];
        int[] b = null;
        for (Blk k : map.values()) {
            s.blocks++;
            if (k.dirty) s.dirtyBlocks++;
            boolean any = false, all = true;
            int i = 0;
            for (int y = 0; y < n; y++)
                for (int z = 0; z < n; z++)
                    for (int x = 0; x < n; x++, i++) {
                        short id = k.v[i];
                        if (id == 0) {
                            all = false;
                            continue;
                        }
                        any = true;
                        s.voxels++;
                        if (id > 0 && id < s.perId.length) s.perId[id]++;
                        int gx = k.bx * n + x, gy = k.by * n + y, gz = k.bz * n + z;
                        if (b == null) b = new int[]{gx, gy, gz, gx, gy, gz};
                        else {
                            if (gx < b[0]) b[0] = gx;
                            if (gy < b[1]) b[1] = gy;
                            if (gz < b[2]) b[2] = gz;
                            if (gx > b[3]) b[3] = gx;
                            if (gy > b[4]) b[4] = gy;
                            if (gz > b[5]) b[5] = gz;
                        }
                    }
            if (any && all) s.fullBlocks++;
        }
        s.bounds = b;
        return s;
    }

    public List<long[]> keys() {
        List<long[]> l = new ArrayList<>();
        for (Blk k : map.values()) l.add(new long[]{k.bx, k.by, k.bz});
        return l;
    }
}
