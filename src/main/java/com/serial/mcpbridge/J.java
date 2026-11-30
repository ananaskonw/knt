package com.serial.mcpbridge;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.gson.JsonPrimitive;

import java.util.Collection;

/** Small JSON helpers. */
final class J {
    static final JsonParser P = new JsonParser();
    static final Gson G = new GsonBuilder().disableHtmlEscaping().create();

    private J() {}

    static JsonObject schema(String s) {
        return P.parse(s.replace('\'', '"')).getAsJsonObject();
    }

    static boolean has(JsonObject o, String k) {
        return o != null && o.has(k) && !o.get(k).isJsonNull();
    }

    static int i(JsonObject o, String k, int d) {
        return has(o, k) ? o.get(k).getAsInt() : d;
    }

    static int ireq(JsonObject o, String k) {
        if (!has(o, k)) throw new IllegalArgumentException("Missing required argument: " + k);
        return o.get(k).getAsInt();
    }

    static double d(JsonObject o, String k, double d) {
        return has(o, k) ? o.get(k).getAsDouble() : d;
    }

    static String s(JsonObject o, String k, String d) {
        return has(o, k) ? o.get(k).getAsString() : d;
    }

    static String sreq(JsonObject o, String k) {
        if (!has(o, k)) throw new IllegalArgumentException("Missing required argument: " + k);
        return o.get(k).getAsString();
    }

    static boolean b(JsonObject o, String k, boolean d) {
        return has(o, k) ? o.get(k).getAsBoolean() : d;
    }

    static JsonArray arr(JsonObject o, String k) {
        return has(o, k) && o.get(k).isJsonArray() ? o.getAsJsonArray(k) : null;
    }

    static JsonObject obj(JsonObject o, String k) {
        return has(o, k) && o.get(k).isJsonObject() ? o.getAsJsonObject(k) : null;
    }

    /** Accepts [x,y,z] or {"x":..,"y":..,"z":..}. */
    static int[] vec3(JsonElement e, String what) {
        if (e == null || e.isJsonNull()) throw new IllegalArgumentException("Missing " + what);
        if (e.isJsonPrimitive() && e.getAsJsonPrimitive().isString()) return Pos.parse(e.getAsString(), what);
        if (e.isJsonArray()) {
            JsonArray a = e.getAsJsonArray();
            if (a.size() != 3) throw new IllegalArgumentException(what + " must be [x,y,z]");
            return new int[]{a.get(0).getAsInt(), a.get(1).getAsInt(), a.get(2).getAsInt()};
        }
        JsonObject o = e.getAsJsonObject();
        return new int[]{ireq(o, "x"), ireq(o, "y"), ireq(o, "z")};
    }

    static JsonArray strs(Collection<String> c) {
        JsonArray a = new JsonArray();
        for (String s : c) a.add(new JsonPrimitive(s));
        return a;
    }

    static JsonArray ints(int... v) {
        JsonArray a = new JsonArray();
        for (int x : v) a.add(new JsonPrimitive(x));
        return a;
    }

    static double r2(double v) {
        return Math.round(v * 100.0) / 100.0;
    }
}
