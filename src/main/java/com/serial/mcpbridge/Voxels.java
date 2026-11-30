package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import java.util.HashMap;
import java.util.Map;
import java.util.function.Function;

/**
 * Voxel art format shared by all builders:
 * { "palette": {"#": "minecraft:stone", "g": "minecraft:glass"},
 *   "layers": [ ["###", "#g#", "###"], ... ] }
 * layers[y][z].charAt(x). Bottom layer first. Space and '.' are skipped unless defined in the palette.
 */
final class Voxels {
    interface Visit<T> {
        void at(int x, int y, int z, T value) throws Exception;
    }

    static final class Parsed<T> {
        final Map<Character, T> palette = new HashMap<>();
        JsonArray layers;
        int width, depth, height;
    }

    private Voxels() {}

    static <T> Parsed<T> parse(JsonObject vox, Function<JsonElement, T> pal) {
        if (vox == null) throw new IllegalArgumentException("voxels object is missing");
        JsonObject p = J.obj(vox, "palette");
        JsonArray layers = J.arr(vox, "layers");
        if (p == null || layers == null) throw new IllegalArgumentException("voxels needs 'palette' (object) and 'layers' (array of arrays of strings)");
        Parsed<T> r = new Parsed<>();
        for (Map.Entry<String, JsonElement> e : p.entrySet()) {
            if (e.getKey().length() != 1) throw new IllegalArgumentException("Palette keys must be single characters, got '" + e.getKey() + "'");
            r.palette.put(e.getKey().charAt(0), pal.apply(e.getValue()));
        }
        r.layers = layers;
        r.height = layers.size();
        for (JsonElement l : layers) {
            JsonArray rows = l.getAsJsonArray();
            r.depth = Math.max(r.depth, rows.size());
            for (JsonElement row : rows) r.width = Math.max(r.width, row.getAsString().length());
        }
        return r;
    }

    static <T> int each(Parsed<T> v, Visit<T> visit) throws Exception {
        int n = 0;
        for (int y = 0; y < v.layers.size(); y++) {
            JsonArray rows = v.layers.get(y).getAsJsonArray();
            for (int z = 0; z < rows.size(); z++) {
                String row = rows.get(z).getAsString();
                for (int x = 0; x < row.length(); x++) {
                    char c = row.charAt(x);
                    if (!v.palette.containsKey(c)) {
                        if (c == ' ' || c == '.') continue;
                        throw new IllegalArgumentException("Unknown palette char '" + c + "' in layer " + y + " row " + z);
                    }
                    visit.at(x, y, z, v.palette.get(c));
                    n++;
                }
            }
        }
        return n;
    }

    /** Char palette for exporting regions in layer form. */
    static final String CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#@$%&*+=?!<>~^";
}
