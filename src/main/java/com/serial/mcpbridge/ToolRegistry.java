package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeoutException;

public final class ToolRegistry {
    public interface Handler {
        JsonElement call(JsonObject args) throws Exception;
    }

    public static final class Tool {
        final String name;
        final String description;
        final JsonObject schema;
        final Handler handler;
        final boolean mainThread;

        Tool(String name, String description, JsonObject schema, Handler handler, boolean mainThread) {
            this.name = name;
            this.description = description;
            this.schema = schema;
            this.handler = handler;
            this.mainThread = mainThread;
        }
    }

    final Map<String, Tool> tools = new LinkedHashMap<>();
    /** Tools that never change the game; advertised with readOnlyHint so clients can auto-approve them. */
    final Set<String> readOnly = new HashSet<>();

    /** Schema is JSON written with single quotes instead of double quotes. */
    public void add(String name, String description, String schema, Handler h) {
        add(name, description, schema, true, h);
    }

    public void add(String name, String description, String schema, boolean mainThread, Handler h) {
        tools.put(name, new Tool(name, description, J.schema(schema), h, mainThread));
    }

    public void readOnly(String... names) {
        readOnly.addAll(Arrays.asList(names));
    }

    /** Runs a tool and wraps the outcome as an MCP tools/call result ({content, isError}). Never throws. */
    JsonObject call(String name, JsonObject args) {
        final JsonObject a = args == null ? new JsonObject() : args;
        Tool t = tools.get(name);
        if (t == null) {
            List<String> near = suggest(name, 5);
            return text("Unknown tool: " + name + (near.isEmpty() ? "" : ". Did you mean: " + String.join(", ", near) + "?")
                    + " Use find_tools to search the tool list.", true);
        }
        long start = System.currentTimeMillis();
        try {
            JsonElement out = t.mainThread ? McpServer.onMainThread(() -> t.handler.call(a)) : t.handler.call(a);
            McpBridge.LOG.info("MCP tool {} done in {} ms", name, System.currentTimeMillis() - start);
            JsonObject r;
            if (out != null && out.isJsonObject() && out.getAsJsonObject().has("__mcp_content")) {
                r = new JsonObject();
                r.add("content", out.getAsJsonObject().get("__mcp_content"));
                if (out.getAsJsonObject().has("__mcp_error")) r.add("isError", new JsonPrimitive(true));
            } else {
                r = text(out == null ? "ok" : (out.isJsonPrimitive() ? out.getAsString() : J.G.toJson(out)), false);
            }
            String unknown = unknownArgs(t, a);
            if (unknown != null) r.getAsJsonArray("content").add(textItem(unknown));
            return r;
        } catch (Throwable e) {
            Throwable c = e;
            while ((c instanceof ExecutionException || c.getClass() == RuntimeException.class) && c.getCause() != null) c = c.getCause();
            McpBridge.LOG.warn("MCP tool {} failed: {}", name, c.toString());
            String msg = c instanceof IllegalArgumentException || c instanceof IllegalStateException
                    ? c.getMessage() : c.toString();
            if (c instanceof TimeoutException)
                msg = "Timed out after " + McpBridge.timeoutSec + " s waiting for the server thread (the operation may still finish). Split the work into smaller calls.";
            String unknown = unknownArgs(t, a);
            return text("Error: " + msg + (unknown == null ? "" : "\n" + unknown), true);
        }
    }

    /** Handlers silently ignore a misspelled argument, so point it out. */
    private static String unknownArgs(Tool t, JsonObject a) {
        if (!t.schema.has("properties") || !t.schema.get("properties").isJsonObject()) return null;
        JsonObject props = t.schema.getAsJsonObject("properties");
        List<String> bad = new ArrayList<>();
        for (Map.Entry<String, JsonElement> e : a.entrySet()) if (!props.has(e.getKey())) bad.add(e.getKey());
        if (bad.isEmpty()) return null;
        List<String> known = new ArrayList<>();
        for (Map.Entry<String, JsonElement> e : props.entrySet()) known.add(e.getKey());
        return "Note: ignored unknown argument(s) " + bad + ". " + t.name + " accepts: " + String.join(", ", known);
    }

    List<String> suggest(String name, int max) {
        String q = name == null ? "" : name.toLowerCase();
        List<String> out = new ArrayList<>();
        if (q.isEmpty()) return out;
        for (String n : tools.keySet()) if (out.size() < max && (n.contains(q) || q.contains(n))) out.add(n);
        for (String part : q.split("[_\\-. ]+")) {
            if (part.length() < 3) continue;
            for (String n : tools.keySet()) if (out.size() < max && !out.contains(n) && n.contains(part)) out.add(n);
        }
        return out;
    }

    static JsonObject textItem(String text) {
        JsonObject c = new JsonObject();
        c.addProperty("type", "text");
        c.addProperty("text", text);
        return c;
    }

    static JsonObject text(String text, boolean isError) {
        JsonObject r = new JsonObject();
        JsonArray content = new JsonArray();
        content.add(textItem(text));
        r.add("content", content);
        if (isError) r.add("isError", new JsonPrimitive(true));
        return r;
    }
}
