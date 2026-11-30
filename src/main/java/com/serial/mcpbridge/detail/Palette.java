package com.serial.mcpbridge.detail;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Distinct (block, tint) pairs used by one model. Voxel ids are index + 1; 0 is empty. */
public final class Palette {
    public static final class Entry {
        public final String block;
        public final boolean tinted;
        /** ARGB tint, only meaningful when tinted. */
        public final int color;
        /** Resolved game object, set by the resolver. */
        public Object data;

        Entry(String block, boolean tinted, int color) {
            this.block = block;
            this.tinted = tinted;
            this.color = color;
        }

        public String label() {
            return tinted ? block + " #" + String.format("%08X", color) : block;
        }
    }

    /** Validates a block id when it is first used and returns a handle for it; throws IllegalArgumentException for unknown blocks. */
    public interface Resolver {
        Object resolve(String block);
    }

    private final List<Entry> list = new ArrayList<>();
    private final Map<String, Short> index = new HashMap<>();
    /** Ids by resolved game object and tint, so every spelling of one block state gets the same id. */
    private final Map<List<Object>, Short> resolved = new HashMap<>();
    private final Resolver resolver;

    public Palette(Resolver resolver) {
        this.resolver = resolver;
    }

    public short id(String block, boolean tinted, int color) {
        String key = tinted ? block + '#' + color : block;
        Short id = index.get(key);
        if (id != null) return id;
        Object data = resolver != null ? resolver.resolve(block) : null;
        // minecraft:stone, minecraft:stone:0 and minecraft:stone[variant=stone] are one material: 'only', paint and
        // tile merging compare ids, and blocks read from the world arrive with their meta spelled out.
        List<Object> same = data == null ? null : Arrays.<Object>asList(data, tinted ? Integer.valueOf(color) : null);
        if (same != null && (id = resolved.get(same)) != null) {
            index.put(key, id);
            return id;
        }
        if (list.size() >= 32000) throw new IllegalArgumentException("Too many different materials (32000)");
        Entry e = new Entry(block, tinted, color);
        e.data = data;
        list.add(e);
        id = (short) list.size();
        index.put(key, id);
        if (same != null) resolved.put(same, id);
        return id;
    }

    public Entry get(int id) {
        return list.get(id - 1);
    }

    public int size() {
        return list.size();
    }
}
