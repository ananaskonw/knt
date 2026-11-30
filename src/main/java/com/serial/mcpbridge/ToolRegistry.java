package com.serial.mcpbridge;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import java.util.LinkedHashMap;
import java.util.Map;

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

    /** Schema is JSON written with single quotes instead of double quotes. */
    public void add(String name, String description, String schema, Handler h) {
        add(name, description, schema, true, h);
    }

    public void add(String name, String description, String schema, boolean mainThread, Handler h) {
        tools.put(name, new Tool(name, description, J.schema(schema), h, mainThread));
    }
}
