package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import net.minecraft.command.ICommand;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.nbt.CompressedStreamTools;
import net.minecraft.server.MinecraftServer;
import net.minecraft.util.EnumParticleTypes;
import net.minecraft.util.ResourceLocation;
import net.minecraft.util.text.TextComponentTranslation;
import net.minecraftforge.common.DimensionManager;
import net.minecraftforge.fml.common.Loader;
import net.minecraftforge.fml.common.ModContainer;
import net.minecraftforge.fml.common.registry.ForgeRegistries;

import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.Collections;
import java.util.Date;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.regex.Pattern;

/** Tools about using the bridge itself: batching, tool search, game events, registries, commands, mods and files. */
public final class AgentTools {
    private AgentTools() {}

    private static final int MAX_READ = 200000;
    /** Folders agents may browse. Deliberately not the whole game folder: launcher account files live there. */
    private static final String[] ROOTS = {"config", "logs", "crash-reports", "screenshots", "mods", "resourcepacks", "world"};

    public static void register(ToolRegistry r) {
        r.add("batch", "Run several tool calls in ONE request, in order - saves round trips (e.g. build, wait, then screenshot; or ten fills). "
                        + "steps: [{tool, args}]. Returns every step result (images included). Stops at the first failing step unless stop_on_error=false. Max 100 steps.",
                "{'type':'object','properties':{'steps':{'type':'array','items':{'type':'object','properties':{'tool':{'type':'string'},'args':{'type':'object'}},'required':['tool']}},"
                        + "'stop_on_error':{'type':'boolean','description':'default true'}},'required':['steps']}", false, a -> batch(r, a));
        r.add("find_tools", "Search this tool list. query: words that must appear in a tool name or description (empty = list all names with a one-line summary). name: return the full description and argument schema of one tool.",
                "{'type':'object','properties':{'query':{'type':'string'},'name':{'type':'string'}}}", false, a -> findTools(r, a));
        r.add("get_events", "What happened in the game: player chat, join/leave, deaths, respawns, dimension changes and every block a player placed or broke (players can point at places that way). "
                        + "Pass the returned last_id as after to get only newer events. wait_seconds blocks until something new arrives - use it to wait for a player to answer in chat.",
                "{'type':'object','properties':{'after':{'type':'integer','description':'only events with a larger id. Default 0 = everything buffered (last 1000)'},"
                        + "'types':{'type':'array','items':{'type':'string','enum':['chat','join','leave','death','respawn','dimension','block_place','block_break']}},"
                        + "'wait_seconds':{'type':'number','description':'wait up to this long (max 300) when there is nothing new'},'limit':{'type':'integer','description':'default 100'}}}", false, AgentTools::events);
        r.add("search_registry", "Look up ids the game knows (including mods): kind = item, block, entity, biome, potion (effects), enchantment, sound, particle, dimension. query words must all appear in the id or display name.",
                "{'type':'object','properties':{'kind':{'type':'string','enum':['item','block','entity','biome','potion','enchantment','sound','particle','dimension']},'query':{'type':'string'},"
                        + "'limit':{'type':'integer','description':'default 100'}},'required':['kind']}", AgentTools::registry);
        r.add("list_commands", "Server commands available to run_command (vanilla and mods) with usage text. query filters by name.",
                "{'type':'object','properties':{'query':{'type':'string'},'limit':{'type':'integer','description':'default 200'}}}", AgentTools::commands);
        r.add("list_mods", "All loaded mods with id, name and version. query filters.",
                "{'type':'object','properties':{'query':{'type':'string'}}}", false, AgentTools::mods);
        r.add("list_files", "Browse game files (read only). Paths start with one of: config, logs, crash-reports, screenshots, mods, resourcepacks, world (the open save: blockbuster/, structures/, aperture/, data/ ...). Empty path lists these roots.",
                "{'type':'object','properties':{'path':{'type':'string','description':'e.g. logs, config/blockbuster, world/structures'},'recursive':{'type':'boolean'},'limit':{'type':'integer','description':'default 300'}}}",
                false, AgentTools::listFiles);
        r.add("read_file", "Read a text file from the folders of list_files, e.g. logs/latest.log (use tail_lines + grep to find errors), config/<mod>.cfg, crash-reports/<file>. "
                        + "NBT files (.dat, .nbt) are decoded to SNBT. grep is a regular expression applied per line.",
                "{'type':'object','properties':{'path':{'type':'string'},'tail_lines':{'type':'integer','description':'only the last N lines (after grep)'},'head_lines':{'type':'integer','description':'only the first N lines (after grep)'},"
                        + "'grep':{'type':'string'},'offset':{'type':'integer','description':'skip this many characters of the result (to page through long files)'}},'required':['path']}", false, AgentTools::readFile);
        r.readOnly("find_tools", "get_events", "search_registry", "list_commands", "list_mods", "list_files", "read_file");
    }

    // ------------------------------------------------------------------ batch

    static JsonElement batch(ToolRegistry r, JsonObject a) {
        JsonArray steps = J.arr(a, "steps");
        if (steps == null || steps.size() == 0) throw new IllegalArgumentException("steps is required: [{\"tool\":\"fill\",\"args\":{...}}, ...]");
        if (steps.size() > 100) throw new IllegalArgumentException("Too many steps (" + steps.size() + "), max 100 per batch.");
        boolean stop = J.b(a, "stop_on_error", true);
        JsonArray content = new JsonArray();
        int ok = 0, failed = 0, i = 0;
        for (JsonElement se : steps) {
            i++;
            JsonObject s = se.getAsJsonObject();
            String tool = J.s(s, "tool", J.s(s, "name", ""));
            JsonObject args = J.obj(s, "args");
            if (args == null) args = J.obj(s, "arguments");
            JsonObject res = "batch".equals(tool) ? ToolRegistry.text("Error: batch cannot be nested", true) : r.call(tool, args);
            boolean err = res.has("isError");
            if (err) failed++;
            else ok++;
            String head = "[" + i + "/" + steps.size() + "] " + tool + (err ? " FAILED" : "") + ": ";
            boolean first = true;
            for (JsonElement c : res.getAsJsonArray("content")) {
                JsonObject co = c.getAsJsonObject();
                if ("text".equals(J.s(co, "type", ""))) {
                    content.add(ToolRegistry.textItem((first ? head : "") + J.s(co, "text", "")));
                } else {
                    if (first) content.add(ToolRegistry.textItem(head));
                    content.add(co);
                }
                first = false;
            }
            if (err && stop) break;
        }
        String sum = "batch: " + ok + " ok, " + failed + " failed" + (i < steps.size() ? ", " + (steps.size() - i) + " not run (stopped at first error)" : "");
        JsonArray all = new JsonArray();
        all.add(ToolRegistry.textItem(sum));
        all.addAll(content);
        JsonObject out = new JsonObject();
        out.add("__mcp_content", all);
        if (failed > 0) out.addProperty("__mcp_error", true);
        return out;
    }

    static JsonElement findTools(ToolRegistry r, JsonObject a) {
        if (J.has(a, "name")) {
            String n = J.sreq(a, "name");
            ToolRegistry.Tool t = r.tools.get(n);
            if (t == null) throw new IllegalArgumentException("Unknown tool " + n + ". Similar: " + r.suggest(n, 8));
            JsonObject o = new JsonObject();
            o.addProperty("name", t.name);
            o.addProperty("description", t.description);
            o.addProperty("read_only", r.readOnly.contains(t.name));
            o.add("inputSchema", t.schema);
            return o;
        }
        String[] words = words(J.s(a, "query", ""));
        JsonObject out = new JsonObject();
        for (ToolRegistry.Tool t : r.tools.values()) {
            if (!matches((t.name + " " + t.description).toLowerCase(), words)) continue;
            int dot = t.description.indexOf(". ");
            String d = dot > 0 ? t.description.substring(0, dot + 1) : t.description;
            out.addProperty(t.name, d.length() > 160 ? d.substring(0, 160) + "..." : d);
        }
        if (out.entrySet().isEmpty()) throw new IllegalArgumentException("No tool matches '" + J.s(a, "query", "") + "'. Try one shorter word, or an empty query to list everything.");
        return out;
    }

    private static String[] words(String q) {
        q = q == null ? "" : q.trim().toLowerCase();
        return q.isEmpty() ? new String[0] : q.split("\\s+");
    }

    private static boolean matches(String hay, String[] words) {
        for (String w : words) if (!hay.contains(w)) return false;
        return true;
    }

    // ----------------------------------------------------------------- events

    static JsonElement events(JsonObject a) throws Exception {
        Set<String> types = null;
        JsonArray ta = J.arr(a, "types");
        if (ta != null && ta.size() > 0) {
            types = new HashSet<>();
            for (JsonElement e : ta) types.add(e.getAsString());
        }
        long wait = (long) (Math.max(0, Math.min(300, J.d(a, "wait_seconds", 0))) * 1000);
        int limit = Math.max(1, Math.min(1000, J.i(a, "limit", 100)));
        JsonArray ev = EventLog.since(J.has(a, "after") ? a.get("after").getAsLong() : 0, types, limit, wait);
        JsonObject o = new JsonObject();
        o.add("events", ev);
        // with a filter or limit the caller must not skip unseen events, so only advance to what was returned
        long last = ev.size() > 0 ? ev.get(ev.size() - 1).getAsJsonObject().get("id").getAsLong()
                : (types == null ? EventLog.lastId() : (J.has(a, "after") ? a.get("after").getAsLong() : 0));
        o.addProperty("last_id", last);
        return o;
    }

    // ------------------------------------------------------------- registries

    static JsonElement registry(JsonObject a) {
        String kind = J.sreq(a, "kind").toLowerCase();
        String[] words = words(J.s(a, "query", ""));
        int limit = Math.max(1, Math.min(2000, J.i(a, "limit", 100)));
        Map<String, String> all = new TreeMap<>();
        switch (kind) {
            case "item":
            case "items":
                for (Item it : ForgeRegistries.ITEMS.getValuesCollection()) {
                    String name = "";
                    try {
                        name = new ItemStack(it).getDisplayName();
                    } catch (Throwable ignored) {
                    }
                    all.put(String.valueOf(it.getRegistryName()), name);
                }
                break;
            case "block":
            case "blocks":
                for (net.minecraft.block.Block b : ForgeRegistries.BLOCKS.getValuesCollection()) {
                    String name = "";
                    try {
                        name = b.getLocalizedName();
                    } catch (Throwable ignored) {
                    }
                    all.put(String.valueOf(b.getRegistryName()), name);
                }
                break;
            case "entity":
            case "entities":
                keys(all, ForgeRegistries.ENTITIES.getKeys());
                break;
            case "biome":
            case "biomes":
                keys(all, ForgeRegistries.BIOMES.getKeys());
                break;
            case "potion":
            case "potions":
            case "effect":
                keys(all, ForgeRegistries.POTIONS.getKeys());
                break;
            case "enchantment":
            case "enchantments":
                for (net.minecraft.enchantment.Enchantment en : ForgeRegistries.ENCHANTMENTS.getValuesCollection())
                    all.put(String.valueOf(en.getRegistryName()), "numeric id " + net.minecraft.enchantment.Enchantment.getEnchantmentID(en) + ", max level " + en.getMaxLevel());
                break;
            case "sound":
            case "sounds":
                keys(all, ForgeRegistries.SOUND_EVENTS.getKeys());
                break;
            case "particle":
            case "particles":
                for (String p : EnumParticleTypes.getParticleNames()) all.put(p, "");
                break;
            case "dimension":
            case "dimensions":
                for (Integer id : DimensionManager.getStaticDimensionIDs())
                    all.put(String.valueOf(id), DimensionManager.getProviderType(id).getName() + (DimensionManager.getWorld(id) != null ? " (loaded)" : ""));
                break;
            default:
                throw new IllegalArgumentException("Unknown kind " + kind + ". Use item, block, entity, biome, potion, enchantment, sound, particle or dimension.");
        }
        JsonObject res = new JsonObject();
        JsonArray ids = new JsonArray();
        int total = 0;
        for (Map.Entry<String, String> e : all.entrySet()) {
            if (!matches((e.getKey() + " " + e.getValue()).toLowerCase(), words)) continue;
            total++;
            if (ids.size() >= limit) continue;
            ids.add(e.getValue().isEmpty() ? e.getKey() : e.getKey() + "  (" + e.getValue() + ")");
        }
        res.addProperty("kind", kind);
        res.addProperty("total", total);
        res.add("ids", ids);
        if (total > ids.size()) res.addProperty("note", "showing " + ids.size() + " of " + total + ": narrow the query or raise limit");
        return res;
    }

    private static void keys(Map<String, String> out, Collection<ResourceLocation> keys) {
        for (ResourceLocation k : keys) out.put(k.toString(), "");
    }

    static JsonElement commands(JsonObject a) {
        MinecraftServer s = Ctx.srv();
        String[] words = words(J.s(a, "query", ""));
        int limit = Math.max(1, Math.min(2000, J.i(a, "limit", 200)));
        Map<String, ICommand> cmds = new TreeMap<>(s.getCommandManager().getCommands());
        Set<ICommand> seen = new HashSet<>();
        JsonObject out = new JsonObject();
        int total = 0;
        for (Map.Entry<String, ICommand> e : cmds.entrySet()) {
            ICommand c = e.getValue();
            // aliases map to the same command object
            if (!e.getKey().equals(c.getName()) || !seen.add(c)) continue;
            String usage;
            try {
                usage = new TextComponentTranslation(c.getUsage(s)).getUnformattedText();
            } catch (Throwable t) {
                usage = "";
            }
            if (!matches((c.getName() + " " + c.getAliases() + " " + usage).toLowerCase(), words)) continue;
            total++;
            if (out.entrySet().size() < limit) out.addProperty(c.getName(), usage);
        }
        JsonObject res = new JsonObject();
        res.addProperty("total", total);
        res.add("commands", out);
        return res;
    }

    static JsonElement mods(JsonObject a) {
        String[] words = words(J.s(a, "query", ""));
        JsonArray arr = new JsonArray();
        for (ModContainer m : Loader.instance().getActiveModList()) {
            if (!matches((m.getModId() + " " + m.getName()).toLowerCase(), words)) continue;
            JsonObject o = new JsonObject();
            o.addProperty("id", m.getModId());
            o.addProperty("name", m.getName());
            o.addProperty("version", m.getVersion());
            arr.add(o);
        }
        JsonObject res = new JsonObject();
        res.addProperty("total", arr.size());
        res.add("mods", arr);
        return res;
    }

    // ------------------------------------------------------------------ files

    private static File root(String name) throws IOException {
        MinecraftServer s = Ctx.srv();
        if (name.equals("world")) return DimensionManager.getCurrentSaveRootDirectory().getCanonicalFile();
        return new File(s.getDataDirectory(), name).getCanonicalFile();
    }

    /** Maps "logs/latest.log" to a real file, refusing anything outside the allowed folders. */
    private static File resolve(String path) throws IOException {
        String p = path.replace('\\', '/').trim();
        while (p.startsWith("/") || p.startsWith("./")) p = p.substring(p.indexOf('/') + 1);
        int cut = p.indexOf('/');
        String head = cut < 0 ? p : p.substring(0, cut);
        if (!Arrays.asList(ROOTS).contains(head))
            throw new IllegalArgumentException("Path must start with one of " + Arrays.toString(ROOTS) + ", e.g. logs/latest.log");
        File base = root(head);
        File f = cut < 0 ? base : new File(base, p.substring(cut + 1)).getCanonicalFile();
        if (!f.equals(base) && !f.toPath().startsWith(base.toPath()))
            throw new IllegalArgumentException("Path leaves the " + head + " folder.");
        // the bridge config holds the access token
        if (f.getName().toLowerCase().startsWith("mcpbridge") && head.equals("config"))
            throw new IllegalArgumentException("The MCP Bridge config is not readable through the bridge.");
        return f;
    }

    static JsonElement listFiles(JsonObject a) throws Exception {
        String path = J.s(a, "path", "").trim();
        JsonObject res = new JsonObject();
        if (path.isEmpty() || path.equals("/") || path.equals(".")) {
            JsonArray roots = new JsonArray();
            for (String r : ROOTS) if (root(r).isDirectory()) roots.add(r + "/");
            res.add("roots", roots);
            return res;
        }
        File dir = resolve(path);
        if (!dir.exists()) throw new IllegalArgumentException("No such folder: " + path);
        if (!dir.isDirectory()) throw new IllegalArgumentException(path + " is a file. Use read_file.");
        int limit = Math.max(1, Math.min(5000, J.i(a, "limit", 300)));
        List<String> out = new ArrayList<>();
        int[] total = {0};
        walk(dir, "", J.b(a, "recursive", false), limit, out, total, 0);
        res.addProperty("path", path);
        res.addProperty("total", total[0]);
        res.add("entries", J.strs(out));
        if (total[0] > out.size()) res.addProperty("note", "showing " + out.size() + " of " + total[0] + ": list a subfolder or raise limit");
        return res;
    }

    private static void walk(File dir, String prefix, boolean rec, int limit, List<String> out, int[] total, int depth) {
        File[] fs = dir.listFiles();
        if (fs == null) return;
        Arrays.sort(fs);
        SimpleDateFormat df = new SimpleDateFormat("yyyy-MM-dd HH:mm");
        for (File f : fs) {
            if (f.getName().toLowerCase().startsWith("mcpbridge") && f.getName().endsWith(".cfg")) continue;
            total[0]++;
            if (out.size() < limit)
                out.add(f.isDirectory() ? prefix + f.getName() + "/" : prefix + f.getName() + "  (" + f.length() + " bytes, " + df.format(new Date(f.lastModified())) + ")");
            if (rec && f.isDirectory() && depth < 8 && !Files.isSymbolicLink(f.toPath())) walk(f, prefix + f.getName() + "/", true, limit, out, total, depth + 1);
        }
    }

    static JsonElement readFile(JsonObject a) throws Exception {
        String path = J.sreq(a, "path");
        File f = resolve(path);
        if (!f.exists()) throw new IllegalArgumentException("No such file: " + path + ". Use list_files to see what exists.");
        if (f.isDirectory()) throw new IllegalArgumentException(path + " is a folder. Use list_files.");
        String name = f.getName().toLowerCase();
        String text;
        if (name.endsWith(".dat") || name.endsWith(".nbt") || name.endsWith(".dat_old")) {
            if (f.length() > 32L * 1024 * 1024) throw new IllegalArgumentException("NBT file too large (" + f.length() + " bytes).");
            try (InputStream in = new FileInputStream(f)) {
                text = CompressedStreamTools.readCompressed(in).toString();
            } catch (IOException notGzip) {
                text = String.valueOf(CompressedStreamTools.read(f));
            }
        } else {
            if (name.endsWith(".jar") || name.endsWith(".zip") || name.endsWith(".png") || name.endsWith(".jpg") || name.endsWith(".mca") || name.endsWith(".gz") || name.endsWith(".ogg") || name.endsWith(".mp4"))
                throw new IllegalArgumentException(f.getName() + " is a binary file and cannot be read as text.");
            if (f.length() > 64L * 1024 * 1024) throw new IllegalArgumentException("File too large (" + f.length() + " bytes).");
            text = new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8);
        }
        boolean lines = J.has(a, "grep") || J.has(a, "tail_lines") || J.has(a, "head_lines");
        int totalLines = -1;
        if (lines) {
            List<String> ls = new ArrayList<>(Arrays.asList(text.split("\r?\n", -1)));
            totalLines = ls.size();
            if (J.has(a, "grep")) {
                Pattern p;
                try {
                    p = Pattern.compile(J.sreq(a, "grep"), Pattern.CASE_INSENSITIVE);
                } catch (Exception e) {
                    throw new IllegalArgumentException("grep is not a valid regular expression: " + e.getMessage());
                }
                List<String> keep = new ArrayList<>();
                for (int i = 0; i < ls.size(); i++) if (p.matcher(ls.get(i)).find()) keep.add((i + 1) + ": " + ls.get(i));
                ls = keep;
            }
            if (J.has(a, "head_lines")) ls = ls.subList(0, Math.min(ls.size(), Math.max(0, J.i(a, "head_lines", 0))));
            if (J.has(a, "tail_lines")) ls = ls.subList(Math.max(0, ls.size() - Math.max(0, J.i(a, "tail_lines", 0))), ls.size());
            text = String.join("\n", ls);
        }
        int off = Math.max(0, Math.min(text.length(), J.i(a, "offset", 0)));
        int end = Math.min(text.length(), off + MAX_READ);
        JsonObject o = new JsonObject();
        o.addProperty("path", path);
        o.addProperty("bytes", f.length());
        if (totalLines >= 0) o.addProperty("lines_in_file", totalLines);
        if (end < text.length()) o.addProperty("note", "truncated: showing characters " + off + "-" + end + " of " + text.length() + ". Continue with offset=" + end + ", or narrow with grep / tail_lines.");
        o.addProperty("text", text.substring(off, end));
        return o;
    }
}
