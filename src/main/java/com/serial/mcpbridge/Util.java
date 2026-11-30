package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import net.minecraft.block.state.IBlockState;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.nbt.JsonToNBT;
import net.minecraft.util.ResourceLocation;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;

/** Shared parsing/formatting for the convenience tools: item stacks, block matchers, decimal positions. */
final class Util {
    private Util() {}

    static final String ITEM = "{'description':'Item: id string like minecraft:diamond_sword or minecraft:wool:14, or an object','anyOf':[{'type':'string'},"
            + "{'type':'object','properties':{'id':{'type':'string'},'count':{'type':'integer'},'meta':{'type':'integer'},'nbt':{'type':'string','description':'SNBT tag, e.g. {display:{Name:\\\"Excalibur\\\"},ench:[{id:16,lvl:5}]}'},"
            + "'slot':{'description':'target slot: number, or mainhand/offhand/head/chest/legs/feet for players'}},'required':['id']}]}";

    // ------------------------------------------------------------------ items

    static JsonObject stackJson(ItemStack s) {
        JsonObject o = new JsonObject();
        o.addProperty("id", String.valueOf(s.getItem().getRegistryName()));
        o.addProperty("count", s.getCount());
        if (s.getMetadata() != 0) o.addProperty("meta", s.getMetadata());
        try {
            o.addProperty("name", s.getDisplayName());
        } catch (Throwable ignored) {
            // some modded items only resolve their name on the client
        }
        if (s.hasTagCompound()) {
            String t = String.valueOf(s.getTagCompound());
            o.addProperty("nbt", t.length() > 4000 ? t.substring(0, 4000) + "...(truncated)" : t);
        }
        return o;
    }

    /** Parses an item spec; count may exceed the stack size (callers split it). */
    static ItemStack stack(JsonElement e) throws Exception {
        String id;
        int count = 1;
        int meta = -1;
        String nbt = null;
        if (e.isJsonObject()) {
            JsonObject o = e.getAsJsonObject();
            id = J.s(o, "id", J.s(o, "item", null));
            if (id == null) throw new IllegalArgumentException("Item needs an id, e.g. {\"id\":\"minecraft:stone\",\"count\":64}");
            count = J.i(o, "count", 1);
            meta = J.i(o, "meta", -1);
            nbt = J.s(o, "nbt", null);
        } else {
            id = e.getAsString();
        }
        id = id.trim();
        Item item = Item.getByNameOrId(id);
        if (item == null) {
            int c = id.lastIndexOf(':');
            if (c > 0) {
                try {
                    int m = Integer.parseInt(id.substring(c + 1));
                    item = Item.getByNameOrId(id.substring(0, c));
                    if (meta < 0) meta = m;
                } catch (NumberFormatException ignored) {
                }
            }
        }
        if (item == null) throw new IllegalArgumentException("Unknown item '" + id + "'. Look ids up with search_registry kind=item.");
        if (count < 1) throw new IllegalArgumentException("Item count must be at least 1");
        ItemStack s = new ItemStack(item, count, Math.max(0, meta));
        if (nbt != null && !nbt.trim().isEmpty()) s.setTagCompound(JsonToNBT.getTagFromJson(nbt));
        return s;
    }

    static List<JsonElement> list(JsonObject a, String many, String one) {
        List<JsonElement> l = new ArrayList<>();
        if (J.has(a, many)) {
            JsonElement e = a.get(many);
            if (e.isJsonArray()) for (JsonElement x : e.getAsJsonArray()) l.add(x);
            else l.add(e);
        }
        if (one != null && J.has(a, one)) l.add(a.get(one));
        return l;
    }

    // ----------------------------------------------------------------- blocks

    interface Matcher {
        boolean test(IBlockState st);
    }

    /** minecraft:stone matches every variant, minecraft:stone:1 / [variant=..] one state, *ore* is a glob on the block id. */
    static Matcher matcher(String spec) {
        final String s = spec.trim();
        if (s.contains("*")) {
            StringBuilder re = new StringBuilder();
            for (String part : s.toLowerCase().split("\\*", -1)) {
                if (re.length() > 0) re.append(".*");
                re.append(Pattern.quote(part));
            }
            final Pattern p = Pattern.compile(re.toString());
            return st -> {
                ResourceLocation id = st.getBlock().getRegistryName();
                return id != null && p.matcher(id.toString()).matches();
            };
        }
        final IBlockState want = BlockSpec.parse(s);
        boolean exact = s.contains("[") || s.split(":").length == 3;
        return exact ? st -> st == want : st -> st.getBlock() == want.getBlock();
    }

    static Matcher matcher(List<JsonElement> specs) {
        final List<Matcher> ms = new ArrayList<>();
        for (JsonElement e : specs) ms.add(matcher(e.getAsString()));
        return st -> {
            for (Matcher m : ms) if (m.test(st)) return true;
            return false;
        };
    }

    // -------------------------------------------------------------- positions

    /** Like J.vec3 but keeps decimals. Whole numbers and position words mean the centre of that block (x/z + 0.5). */
    static double[] dvec(JsonElement e, String what) {
        if (e == null || e.isJsonNull()) throw new IllegalArgumentException("Missing " + what);
        if (e.isJsonArray()) {
            JsonArray a = e.getAsJsonArray();
            if (a.size() != 3) throw new IllegalArgumentException(what + " must be [x,y,z]");
            double[] d = new double[3];
            for (int i = 0; i < 3; i++) {
                d[i] = a.get(i).getAsDouble();
                boolean whole = !a.get(i).getAsString().contains(".");
                if (whole && i != 1) d[i] += 0.5;
            }
            return d;
        }
        int[] v = J.vec3(e, what);
        return new double[]{v[0] + 0.5, v[1], v[2] + 0.5};
    }

    static JsonArray darr(double x, double y, double z) {
        JsonArray a = new JsonArray();
        a.add(J.r2(x));
        a.add(J.r2(y));
        a.add(J.r2(z));
        return a;
    }

    static String cut(String s, int max) {
        return s.length() > max ? s.substring(0, max) + "...(truncated, " + s.length() + " chars)" : s;
    }
}
