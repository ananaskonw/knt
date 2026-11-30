package com.serial.mcpbridge.detail;

import java.util.ArrayList;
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
    private final Resolver resolver;

    public Palette(Resolver resolver) {
        this.resolver = resolver;
    }

    public short id(String block, boolean tinted, int color) {
        String key = tinted ? block + '#' + color : block;
        Short id = index.get(key);
        if (id != null) return id;
        if (list.size() >= 32000) throw new IllegalArgumentException("Too many different materials (32000)");
        Entry e = new Entry(block, tinted, color);
        if (resolver != null) e.data = resolver.resolve(block);
        list.add(e);
        id = (short) list.size();
        index.put(key, id);
        return id;
    }

    public Entry get(int id) {
        return list.get(id - 1);
    }

    public int size() {
        return list.size();
    }
}
