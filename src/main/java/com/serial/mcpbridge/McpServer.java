package com.serial.mcpbridge;

import com.google.common.util.concurrent.ListenableFuture;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;
import com.sun.net.httpserver.Headers;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import net.minecraft.server.MinecraftServer;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

/** Minimal MCP server (Streamable HTTP transport, JSON responses, no SSE). */
public final class McpServer {

    private static final List<String> VERSIONS = Arrays.asList("2024-11-05", "2025-03-26", "2025-06-18");

    private static final String INSTRUCTIONS =
            "You control a running Minecraft 1.12.2 (Forge) world. Call status first: it shows players, their positions "
            + "and the block each player is looking at. Coordinates are absolute world block coordinates, y is up. "
            + "Block ids: minecraft:stone, minecraft:wool:14 (legacy meta) or minecraft:planks[variant=spruce] (properties). "
            + "For normal builds use build_voxels / fill / set_blocks. For anything detailed (architecture, furniture, statues, ornaments) use detail_build: "
            + "it builds whole parametric models from small blocks (shapes, cuts, arrays, mirrored copies, parts, brick / plank / gradient materials) as LittleTiles, "
            + "Chisels and Bits or normal blocks, can edit what is already there and can render previews before placing. Call detail_help once before the first detail_build; "
            + "find_blocks looks up block ids, detail_read inspects existing detail work. chisel_build (16 bits per block) and littletiles_build "
            + "(grid 1..32 per block, supports colors) remain for raw boxes and pixel layers. Every building tool can be reverted with undo. "
            + "Use shape for spheres/domes/cylinders/cones/torus, structure_save/structure_place/copy_region to reuse builds. " + "ALWAYS verify your work visually: screenshot from any camera position (look_at a point, or orbit around it) and look at the images. " + "Weather, time, effects, mobs, teleport: run_command. Blockbuster scenes and actor recordings: bb_* tools. "
            + "Check results with get_blocks before building on top of something.";

    private final ToolRegistry reg;
    private HttpServer http;
    private ExecutorService pool;

    McpServer(ToolRegistry reg) {
        this.reg = reg;
    }

    void start() throws IOException {
        http = HttpServer.create(new InetSocketAddress(InetAddress.getByName(McpBridge.bind), McpBridge.port), 0);
        pool = Executors.newCachedThreadPool(r -> {
            Thread t = new Thread(r, "MCPBridge-HTTP");
            t.setDaemon(true);
            return t;
        });
        http.setExecutor(pool);
        http.createContext("/", this::handle);
        http.start();
    }

    void stop() {
        try {
            http.stop(0);
        } catch (Exception ignored) {
        }
        pool.shutdownNow();
    }

    private void handle(HttpExchange ex) throws IOException {
        try {
            Headers h = ex.getResponseHeaders();
            h.add("Access-Control-Allow-Origin", "*");
            h.add("Access-Control-Allow-Headers", "*");
            h.add("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS");
            h.add("Access-Control-Expose-Headers", "Mcp-Session-Id");
            String method = ex.getRequestMethod();
            String path = ex.getRequestURI().getPath();
            if ("OPTIONS".equals(method)) {
                send(ex, 204, null);
                return;
            }
            if ("/health".equals(path)) {
                send(ex, 200, "{\"ok\":true,\"tools\":" + reg.tools.size() + "}");
                return;
            }
            if (!authorized(ex)) {
                send(ex, 401, "{\"error\":\"unauthorized: send Authorization: Bearer <token> or ?token=<token>\"}");
                return;
            }
            if ("GET".equals(method)) {
                h.add("Allow", "POST, DELETE");
                send(ex, 405, null);
                return;
            }
            if ("DELETE".equals(method)) {
                send(ex, 200, null);
                return;
            }
            if (!"POST".equals(method)) {
                send(ex, 405, null);
                return;
            }
            String body = read(ex.getRequestBody());
            JsonElement req;
            try {
                req = J.P.parse(body);
            } catch (Exception pe) {
                send(ex, 400, J.G.toJson(err(JsonNull.INSTANCE, -32700, "Parse error")));
                return;
            }
            JsonElement out;
            if (req.isJsonArray()) {
                JsonArray a = new JsonArray();
                for (JsonElement e : req.getAsJsonArray()) {
                    JsonObject r = process(e.getAsJsonObject(), ex);
                    if (r != null) a.add(r);
                }
                out = a.size() == 0 ? null : a;
            } else {
                out = process(req.getAsJsonObject(), ex);
            }
            if (out == null) {
                send(ex, 202, null);
                return;
            }
            send(ex, 200, J.G.toJson(out));
        } catch (Throwable t) {
            McpBridge.LOG.error("MCP request failed", t);
            try {
                JsonObject o = new JsonObject();
                o.addProperty("error", String.valueOf(t));
                send(ex, 500, J.G.toJson(o));
            } catch (Exception ignored) {
            }
        } finally {
            ex.close();
        }
    }

    private boolean authorized(HttpExchange ex) {
        String token = McpBridge.token;
        if (token == null || "none".equalsIgnoreCase(token.trim())) return true;
        String auth = ex.getRequestHeaders().getFirst("Authorization");
        if (auth != null && auth.trim().equals("Bearer " + token)) return true;
        String key = ex.getRequestHeaders().getFirst("X-Api-Key");
        if (token.equals(key)) return true;
        String q = ex.getRequestURI().getRawQuery();
        if (q != null) {
            for (String part : q.split("&")) {
                int eq = part.indexOf('=');
                if (eq > 0 && "token".equals(part.substring(0, eq))) {
                    try {
                        if (token.equals(URLDecoder.decode(part.substring(eq + 1), "UTF-8"))) return true;
                    } catch (Exception ignored) {
                    }
                }
            }
        }
        return false;
    }

    private JsonObject process(JsonObject msg, HttpExchange ex) {
        boolean hasId = msg.has("id") && !msg.get("id").isJsonNull();
        JsonElement id = hasId ? msg.get("id") : JsonNull.INSTANCE;
        String method = J.s(msg, "method", null);
        if (method == null) return null; // a response from the client, ignore
        JsonObject params = J.obj(msg, "params");
        if (params == null) params = new JsonObject();
        try {
            JsonObject result = new JsonObject();
            switch (method) {
                case "initialize":
                    result = initialize(params);
                    ex.getResponseHeaders().add("Mcp-Session-Id", UUID.randomUUID().toString());
                    break;
                case "ping":
                case "logging/setLevel":
                    break;
                case "tools/list":
                    result = toolsList();
                    break;
                case "tools/call":
                    result = callTool(params);
                    break;
                case "resources/list":
                    result.add("resources", new JsonArray());
                    break;
                case "resources/templates/list":
                    result.add("resourceTemplates", new JsonArray());
                    break;
                case "prompts/list":
                    result.add("prompts", new JsonArray());
                    break;
                default:
                    if (!hasId) return null;
                    return err(id, -32601, "Method not found: " + method);
            }
            if (!hasId) return null;
            JsonObject r = new JsonObject();
            r.addProperty("jsonrpc", "2.0");
            r.add("id", id);
            r.add("result", result);
            return r;
        } catch (Exception e) {
            return hasId ? err(id, -32603, String.valueOf(e)) : null;
        }
    }

    private JsonObject initialize(JsonObject params) {
        String pv = J.s(params, "protocolVersion", "2025-03-26");
        if (!VERSIONS.contains(pv)) pv = "2025-06-18";
        JsonObject r = new JsonObject();
        r.addProperty("protocolVersion", pv);
        JsonObject caps = new JsonObject();
        JsonObject tools = new JsonObject();
        tools.addProperty("listChanged", false);
        caps.add("tools", tools);
        r.add("capabilities", caps);
        JsonObject info = new JsonObject();
        info.addProperty("name", "minecraft-mcpbridge");
        info.addProperty("version", Tags.VERSION);
        r.add("serverInfo", info);
        r.addProperty("instructions", INSTRUCTIONS);
        return r;
    }

    private JsonObject toolsList() {
        JsonArray arr = new JsonArray();
        for (ToolRegistry.Tool t : reg.tools.values()) {
            JsonObject o = new JsonObject();
            o.addProperty("name", t.name);
            o.addProperty("description", t.description);
            o.add("inputSchema", t.schema);
            arr.add(o);
        }
        JsonObject r = new JsonObject();
        r.add("tools", arr);
        return r;
    }

    private JsonObject callTool(JsonObject params) {
        String name = J.s(params, "name", "");
        JsonObject args = J.obj(params, "arguments");
        final JsonObject a = args == null ? new JsonObject() : args;
        ToolRegistry.Tool t = reg.tools.get(name);
        if (t == null) return textResult("Unknown tool: " + name, true);
        long start = System.currentTimeMillis();
        try {
            JsonElement out = t.mainThread ? onMainThread(() -> t.handler.call(a)) : t.handler.call(a);
            if (out != null && out.isJsonObject() && out.getAsJsonObject().has("__mcp_content")) {
                JsonObject r = new JsonObject();
                r.add("content", out.getAsJsonObject().get("__mcp_content"));
                McpBridge.LOG.info("MCP tool {} done in {} ms", name, System.currentTimeMillis() - start);
                return r;
            }
            String text = out == null ? "ok" : (out.isJsonPrimitive() ? out.getAsString() : J.G.toJson(out));
            McpBridge.LOG.info("MCP tool {} done in {} ms", name, System.currentTimeMillis() - start);
            return textResult(text, false);
        } catch (Throwable e) {
            Throwable c = e;
            while ((c instanceof ExecutionException || c.getClass() == RuntimeException.class) && c.getCause() != null) c = c.getCause();
            McpBridge.LOG.warn("MCP tool {} failed: {}", name, c.toString());
            String msg = c instanceof IllegalArgumentException || c instanceof IllegalStateException
                    ? c.getMessage() : c.toString();
            return textResult("Error: " + msg, true);
        }
    }

    static JsonElement onMainThread(Callable<JsonElement> c) throws Exception {
        MinecraftServer s = Ctx.srv();
        if (s.isCallingFromMinecraftThread()) return c.call();
        ListenableFuture<JsonElement> f = s.callFromMainThread(c);
        return f.get(McpBridge.timeoutSec, TimeUnit.SECONDS);
    }

    private static JsonObject textResult(String text, boolean isError) {
        JsonObject r = new JsonObject();
        JsonArray content = new JsonArray();
        JsonObject c = new JsonObject();
        c.addProperty("type", "text");
        c.addProperty("text", text);
        content.add(c);
        r.add("content", content);
        if (isError) r.add("isError", new JsonPrimitive(true));
        return r;
    }

    private static JsonObject err(JsonElement id, int code, String message) {
        JsonObject r = new JsonObject();
        r.addProperty("jsonrpc", "2.0");
        r.add("id", id);
        JsonObject e = new JsonObject();
        e.addProperty("code", code);
        e.addProperty("message", message);
        r.add("error", e);
        return r;
    }

    private static String read(InputStream in) throws IOException {
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        byte[] buf = new byte[8192];
        int n;
        while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
        return new String(bo.toByteArray(), StandardCharsets.UTF_8);
    }

    private static void send(HttpExchange ex, int code, String body) throws IOException {
        if (body == null) {
            ex.sendResponseHeaders(code, -1);
            return;
        }
        byte[] b = body.getBytes(StandardCharsets.UTF_8);
        ex.getResponseHeaders().set("Content-Type", "application/json; charset=utf-8");
        ex.sendResponseHeaders(code, b.length);
        try (OutputStream os = ex.getResponseBody()) {
            os.write(b);
        }
    }
}
