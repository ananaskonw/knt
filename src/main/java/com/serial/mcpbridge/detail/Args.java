package com.serial.mcpbridge.detail;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import java.util.ArrayList;
import java.util.List;

/** Typed access to the fields of one op; every number may also be an expression string. */
public final class Args {
    public final JsonObject o;
    public final Model m;
    public final Mat.Scope scope;
    public final String type;

    Args(JsonObject o, Model m, Mat.Scope scope, String type) {
        this.o = o;
        this.m = m;
        this.scope = scope;
        this.type = type;
    }

    public boolean has(String k) {
        return o.has(k) && !o.get(k).isJsonNull();
    }

    public double num(String k, double def) {
        return has(k) ? m.eval(o.get(k), type + "." + k) : def;
    }

    public double req(String k) {
        if (!has(k)) throw new IllegalArgumentException(type + " needs '" + k + "'");
        return m.eval(o.get(k), type + "." + k);
    }

    public int integer(String k, int def) {
        return has(k) ? (int) Math.round(m.eval(o.get(k), type + "." + k)) : def;
    }

    public String str(String k, String def) {
        return has(k) ? o.get(k).getAsString() : def;
    }

    public boolean bool(String k, boolean def) {
        if (!has(k)) return def;
        JsonElement e = o.get(k);
        if (e.isJsonPrimitive() && e.getAsJsonPrimitive().isBoolean()) return e.getAsBoolean();
        return m.eval(e, type + "." + k) != 0;
    }

    /** Fixed length vector; returns def when the key is absent. A single number fills every component when scalarOk. */
    public double[] vec(String k, int n, double[] def, boolean scalarOk) {
        if (!has(k)) return def;
        return m.vec(o.get(k), n, type + "." + k, scalarOk);
    }

    public double[] vec(String k, int n, double[] def) {
        return vec(k, n, def, false);
    }

    public double[] vecReq(String k, int n) {
        double[] v = vec(k, n, null, false);
        if (v == null) throw new IllegalArgumentException(type + " needs '" + k + "' as a list of " + n + " numbers");
        return v;
    }

    public List<double[]> points(String k, int n) {
        if (!has(k) || !o.get(k).isJsonArray()) throw new IllegalArgumentException(type + " needs '" + k + "' as a list of points");
        JsonArray a = o.get(k).getAsJsonArray();
        List<double[]> r = new ArrayList<>();
        for (int i = 0; i < a.size(); i++) r.add(m.vec(a.get(i), n, type + "." + k + "[" + i + "]", false));
        return r;
    }

    public Mat mat(JsonElement e) {
        return Mat.compile(e, scope);
    }
}
