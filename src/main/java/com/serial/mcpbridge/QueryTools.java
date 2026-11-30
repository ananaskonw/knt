package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import net.minecraft.block.state.IBlockState;
import net.minecraft.entity.player.EntityPlayerMP;
import net.minecraft.inventory.IInventory;
import net.minecraft.item.ItemStack;
import net.minecraft.tileentity.TileEntity;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.RayTraceResult;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.EnumDifficulty;
import net.minecraft.world.EnumSkyBlock;
import net.minecraft.world.GameRules;
import net.minecraft.world.WorldServer;
import net.minecraft.world.storage.WorldInfo;
import net.minecraftforge.items.CapabilityItemHandler;
import net.minecraftforge.items.IItemHandler;
import net.minecraftforge.items.IItemHandlerModifiable;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Looking at the world (search, count, raycast, inspect), containers and world settings. */
public final class QueryTools {
    private QueryTools() {}

    private static final long MAX_SCAN = 4_000_000L;
    private static final String BOX = "'from':" + CoreTools.VEC + ",'to':" + CoreTools.VEC + ",'center':" + CoreTools.VEC
            + ",'radius':{'type':'integer','description':'with center: half size of the cube to scan (default 24, max 79)'},";

    public static void register(ToolRegistry r) {
        r.add("inspect_pos", "Everything about one block position: block and actual state, tile entity NBT, biome, block/sky light, sky visibility, surface height of the column, whether the chunk is loaded.",
                "{'type':'object','properties':{'pos':" + CoreTools.VEC + "," + CoreTools.DIM + "},'required':['pos']}", QueryTools::inspect);
        r.add("locate_blocks", "Find where blocks are. Scans a box (from/to) or a cube around center (default: first player) for the given blocks and returns their positions, nearest first. "
                        + "blocks entries: minecraft:chest (any variant), minecraft:wool:14 or minecraft:log[axis=y] (exact state), *ore* (glob on the id). Max " + MAX_SCAN + " scanned blocks.",
                "{'type':'object','properties':{'blocks':{'type':'array','items':{'type':'string'}}," + BOX + "'limit':{'type':'integer','description':'max positions returned, default 200'}," + CoreTools.DIM + "},'required':['blocks']}",
                QueryTools::locate);
        r.add("count_blocks", "Block histogram of a box (from/to) or a cube around center: how many of each block, most common first. Good for a quick idea of what an area is made of. Max " + MAX_SCAN + " blocks.",
                "{'type':'object','properties':{" + BOX + "'states':{'type':'boolean','description':'count each block state separately (default: per block id)'},'include_air':{'type':'boolean'}," + CoreTools.DIM + "}}",
                QueryTools::count);
        r.add("replace_blocks", "Swap blocks inside a box: map is {from: to, ...}. Keys match like locate_blocks (id = any variant, id:meta / [props] = exact, *glob*), values are block ids. Undoable.",
                "{'type':'object','properties':{'from':" + CoreTools.VEC + ",'to':" + CoreTools.VEC + ",'map':{'type':'object','additionalProperties':{'type':'string'},'description':'e.g. {\\\"minecraft:dirt\\\":\\\"minecraft:grass\\\",\\\"*leaves*\\\":\\\"minecraft:air\\\"}'},"
                        + "'updates':{'type':'boolean','description':'send neighbour updates, default false'}," + CoreTools.DIM + "},'required':['from','to','map']}", QueryTools::replace);
        r.add("raycast", "Line of sight test. From a point (default: eyes of the first player) towards to, or along yaw/pitch (default: where that player looks). "
                        + "Returns the first block hit, the face, the exact hit point, the distance and place_pos (the free block in front of that face).",
                "{'type':'object','properties':{'from':" + CoreTools.VEC + ",'to':" + CoreTools.VEC + ",'yaw':{'type':'number'},'pitch':{'type':'number'},"
                        + "'max_distance':{'type':'number','description':'default 128, max 512'},'liquids':{'type':'boolean','description':'stop at water/lava, default false'}," + CoreTools.DIM + "}}", QueryTools::raycast);
        r.add("get_container", "List the items in a chest, barrel, furnace, hopper, shulker box or any modded inventory block.",
                "{'type':'object','properties':{'pos':" + CoreTools.VEC + "," + CoreTools.DIM + "},'required':['pos']}", QueryTools::getContainer);
        r.add("set_container", "Put items into a container block. Items with slot replace that slot, items without are added to free space. clear=true empties it first. Undoable.",
                "{'type':'object','properties':{'pos':" + CoreTools.VEC + ",'items':{'type':'array','items':" + Util.ITEM + "},'clear':{'type':'boolean'}," + CoreTools.DIM + "},'required':['pos']}", QueryTools::setContainer);
        r.add("set_world", "World settings in one call: time (ticks 0-23999 or sunrise/day/noon/sunset/night/midnight), weather (clear/rain/thunder, optional weather_seconds), "
                        + "gamerules ({doDaylightCycle:false, ...}), difficulty, world spawn. Only the given fields change; returns the resulting settings.",
                "{'type':'object','properties':{'time':{'description':'ticks or sunrise/day/noon/sunset/night/midnight'},'weather':{'type':'string','enum':['clear','rain','thunder']},'weather_seconds':{'type':'integer','description':'default 6000'},"
                        + "'gamerules':{'type':'object','description':'gamerule name -> value'},'difficulty':{'type':'string','enum':['peaceful','easy','normal','hard']},'spawn':" + CoreTools.VEC + "," + CoreTools.DIM + "}}",
                QueryTools::setWorld);
        r.readOnly("inspect_pos", "locate_blocks", "count_blocks", "raycast", "get_container");
    }

    private static BlockPos pos(JsonObject a) {
        int[] v = J.vec3(a.get("pos"), "pos");
        return new BlockPos(v[0], v[1], v[2]);
    }

    /** Box from from/to, or a cube around center (default first player). Clamped to the build height. */
    private static int[] scanBox(JsonObject a, WorldServer w) {
        int[] b;
        if (J.has(a, "from") || J.has(a, "to")) {
            b = CoreTools.box(a);
        } else {
            int[] c;
            if (J.has(a, "center")) {
                c = J.vec3(a.get("center"), "center");
            } else {
                EntityPlayerMP p = Ctx.firstPlayerIn(w);
                if (p == null) throw new IllegalArgumentException("Give from/to or center (no player in this dimension).");
                c = Pos.block(p);
            }
            int r = Math.max(0, Math.min(79, J.i(a, "radius", 24)));
            b = new int[]{c[0] - r, c[1] - r, c[2] - r, c[0] + r, c[1] + r, c[2] + r};
        }
        b[1] = Math.max(0, b[1]);
        b[4] = Math.min(255, b[4]);
        if (b[4] < b[1]) throw new IllegalArgumentException("The box is outside the world height 0-255.");
        long vol = CoreTools.volume(b);
        if (vol > MAX_SCAN) throw new IllegalArgumentException("Area too large: " + vol + " blocks (limit " + MAX_SCAN + "). Scan a smaller box.");
        return b;
    }

    static JsonElement inspect(JsonObject a) {
        WorldServer w = Ctx.world(a);
        BlockPos p = pos(a);
        JsonObject o = new JsonObject();
        o.add("pos", J.ints(p.getX(), p.getY(), p.getZ()));
        boolean loaded = w.isBlockLoaded(p);
        o.addProperty("loaded", loaded);
        IBlockState st = w.getBlockState(p);
        o.addProperty("block", BlockSpec.str(st));
        try {
            IBlockState actual = st.getActualState(w, p);
            if (actual != st) o.addProperty("actual_state", actual.toString());
        } catch (Throwable ignored) {
        }
        o.addProperty("solid", st.getMaterial().isSolid());
        o.addProperty("full_cube", st.isFullCube());
        o.addProperty("liquid", st.getMaterial().isLiquid());
        o.addProperty("replaceable", st.getBlock().isReplaceable(w, p));
        TileEntity te = w.getTileEntity(p);
        if (te != null) o.addProperty("nbt", Util.cut(te.writeToNBT(new net.minecraft.nbt.NBTTagCompound()).toString(), 20000));
        o.addProperty("biome", String.valueOf(w.getBiome(p).getRegistryName()));
        if (p.getY() >= 0 && p.getY() < 256) {
            o.addProperty("block_light", w.getLightFor(EnumSkyBlock.BLOCK, p));
            o.addProperty("sky_light", w.getLightFor(EnumSkyBlock.SKY, p));
        }
        o.addProperty("sees_sky", w.canSeeSky(p));
        o.addProperty("surface_y", w.getHeight(p.getX(), p.getZ()) - 1);
        o.addProperty("above", BlockSpec.str(w.getBlockState(p.up())));
        o.addProperty("below", BlockSpec.str(w.getBlockState(p.down())));
        return o;
    }

    static JsonElement locate(JsonObject a) {
        WorldServer w = Ctx.world(a);
        List<JsonElement> specs = Util.list(a, "blocks", null);
        if (specs.isEmpty()) throw new IllegalArgumentException("blocks is required, e.g. [\"minecraft:chest\",\"*ore*\"]");
        Util.Matcher m = Util.matcher(specs);
        int[] b = scanBox(a, w);
        int limit = Math.max(1, Math.min(5000, J.i(a, "limit", 200)));
        final double cx = (b[0] + b[3]) / 2.0, cy = (b[1] + b[4]) / 2.0, cz = (b[2] + b[5]) / 2.0;
        List<int[]> hits = new ArrayList<>();
        List<IBlockState> states = new ArrayList<>();
        Map<String, Integer> counts = new LinkedHashMap<>();
        BlockPos.MutableBlockPos mp = new BlockPos.MutableBlockPos();
        long total = 0;
        for (int y = b[1]; y <= b[4]; y++)
            for (int z = b[2]; z <= b[5]; z++)
                for (int x = b[0]; x <= b[3]; x++) {
                    IBlockState st = w.getBlockState(mp.setPos(x, y, z));
                    if (!m.test(st)) continue;
                    total++;
                    counts.merge(BlockSpec.str(st), 1, Integer::sum);
                    // keep memory bounded on huge matches; the nearest ones are picked from this sample
                    if (hits.size() < 200000) {
                        hits.add(new int[]{x, y, z});
                        states.add(st);
                    }
                }
        Integer[] order = new Integer[hits.size()];
        for (int i = 0; i < order.length; i++) order[i] = i;
        java.util.Arrays.sort(order, (i, j) -> Double.compare(dist(hits.get(i), cx, cy, cz), dist(hits.get(j), cx, cy, cz)));
        JsonArray arr = new JsonArray();
        for (int k = 0; k < order.length && k < limit; k++) {
            int[] h = hits.get(order[k]);
            JsonArray e = J.ints(h[0], h[1], h[2]);
            if (counts.size() > 1) e.add(BlockSpec.str(states.get(order[k])));
            arr.add(e);
        }
        JsonObject o = new JsonObject();
        o.addProperty("total", total);
        o.add("counts", countsJson(counts));
        o.add("box", J.ints(b));
        o.addProperty("returned", arr.size());
        o.add("positions", arr);
        return o;
    }

    private static double dist(int[] h, double x, double y, double z) {
        return (h[0] - x) * (h[0] - x) + (h[1] - y) * (h[1] - y) + (h[2] - z) * (h[2] - z);
    }

    private static JsonObject countsJson(Map<String, Integer> counts) {
        List<Map.Entry<String, Integer>> l = new ArrayList<>(counts.entrySet());
        l.sort((x, y) -> y.getValue() - x.getValue());
        JsonObject c = new JsonObject();
        for (Map.Entry<String, Integer> e : l) c.addProperty(e.getKey(), e.getValue());
        return c;
    }

    static JsonElement count(JsonObject a) {
        WorldServer w = Ctx.world(a);
        int[] b = scanBox(a, w);
        boolean states = J.b(a, "states", false), air = J.b(a, "include_air", false);
        Map<Object, Integer> raw = new java.util.HashMap<>();
        BlockPos.MutableBlockPos mp = new BlockPos.MutableBlockPos();
        long nonAir = 0;
        for (int y = b[1]; y <= b[4]; y++)
            for (int z = b[2]; z <= b[5]; z++)
                for (int x = b[0]; x <= b[3]; x++) {
                    IBlockState st = w.getBlockState(mp.setPos(x, y, z));
                    boolean isAir = st.getMaterial() == net.minecraft.block.material.Material.AIR;
                    if (!isAir) nonAir++;
                    if (isAir && !air) continue;
                    raw.merge(states ? st : st.getBlock(), 1, Integer::sum);
                }
        Map<String, Integer> counts = new LinkedHashMap<>();
        for (Map.Entry<Object, Integer> e : raw.entrySet()) {
            String k = e.getKey() instanceof IBlockState ? BlockSpec.str((IBlockState) e.getKey())
                    : String.valueOf(((net.minecraft.block.Block) e.getKey()).getRegistryName());
            counts.merge(k, e.getValue(), Integer::sum);
        }
        JsonObject o = new JsonObject();
        o.add("box", J.ints(b));
        o.addProperty("volume", CoreTools.volume(b));
        o.addProperty("non_air", nonAir);
        o.add("counts", countsJson(counts));
        return o;
    }

    static JsonElement replace(JsonObject a) {
        WorldServer w = Ctx.world(a);
        int[] b = CoreTools.box(a);
        CoreTools.checkLimit(CoreTools.volume(b));
        JsonObject map = J.obj(a, "map");
        if (map == null || map.entrySet().isEmpty()) throw new IllegalArgumentException("map is required, e.g. {\"minecraft:dirt\":\"minecraft:grass\"}");
        List<Util.Matcher> from = new ArrayList<>();
        List<IBlockState> to = new ArrayList<>();
        for (Map.Entry<String, JsonElement> e : map.entrySet()) {
            from.add(Util.matcher(e.getKey()));
            to.add(BlockSpec.parse(e.getValue().getAsString()));
        }
        int flags = J.b(a, "updates", false) ? 3 : 2;
        UndoLog.Op op = UndoLog.begin("replace_blocks", w);
        BlockPos.MutableBlockPos mp = new BlockPos.MutableBlockPos();
        int n = 0;
        try {
            for (int y = b[1]; y <= b[4]; y++)
                for (int z = b[2]; z <= b[5]; z++)
                    for (int x = b[0]; x <= b[3]; x++) {
                        IBlockState cur = w.getBlockState(mp.setPos(x, y, z));
                        for (int i = 0; i < from.size(); i++) {
                            if (!from.get(i).test(cur)) continue;
                            if (cur != to.get(i)) {
                                op.capture(w, mp);
                                w.setBlockState(mp, to.get(i), flags);
                                n++;
                            }
                            break;
                        }
                    }
        } finally {
            UndoLog.commit(op);
        }
        JsonObject o = new JsonObject();
        o.addProperty("changed", n);
        return o;
    }

    static JsonElement raycast(JsonObject a) {
        WorldServer w = Ctx.world(a);
        EntityPlayerMP p = Ctx.firstPlayerIn(w);
        Vec3d start;
        if (J.has(a, "from")) {
            double[] f = Util.dvec(a.get("from"), "from");
            // a whole-number y means that block: start from its centre, not its floor
            start = new Vec3d(f[0], f[1] == Math.floor(f[1]) ? f[1] + 0.5 : f[1], f[2]);
        } else {
            if (p == null) throw new IllegalArgumentException("from is required (no player in this dimension).");
            start = p.getPositionEyes(1f);
        }
        double max = Math.max(1, Math.min(512, J.d(a, "max_distance", 128)));
        Vec3d dir;
        if (J.has(a, "to")) {
            double[] t = Util.dvec(a.get("to"), "to");
            Vec3d end = new Vec3d(t[0], t[1] == Math.floor(t[1]) ? t[1] + 0.5 : t[1], t[2]);
            if (!J.has(a, "max_distance")) max = Math.min(512, start.distanceTo(end));
            dir = end.subtract(start).normalize();
        } else if (J.has(a, "yaw") || J.has(a, "pitch") || p == null) {
            double yaw = Math.toRadians(J.d(a, "yaw", p == null ? 0 : p.rotationYaw)), pitch = Math.toRadians(J.d(a, "pitch", p == null ? 0 : p.rotationPitch));
            dir = new Vec3d(-Math.sin(yaw) * Math.cos(pitch), -Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch));
        } else {
            dir = p.getLook(1f);
        }
        Vec3d end = start.add(dir.scale(max));
        RayTraceResult rt = w.rayTraceBlocks(start, end, J.b(a, "liquids", false), true, false);
        JsonObject o = new JsonObject();
        o.add("from", Util.darr(start.x, start.y, start.z));
        if (rt == null || rt.typeOfHit != RayTraceResult.Type.BLOCK) {
            o.addProperty("hit", false);
            o.addProperty("clear_distance", J.r2(max));
            return o;
        }
        BlockPos hp = rt.getBlockPos();
        BlockPos pp = hp.offset(rt.sideHit);
        o.addProperty("hit", true);
        o.add("pos", J.ints(hp.getX(), hp.getY(), hp.getZ()));
        o.addProperty("block", BlockSpec.str(w.getBlockState(hp)));
        o.addProperty("face", rt.sideHit.getName());
        o.add("hit_point", Util.darr(rt.hitVec.x, rt.hitVec.y, rt.hitVec.z));
        o.addProperty("distance", J.r2(start.distanceTo(rt.hitVec)));
        o.add("place_pos", J.ints(pp.getX(), pp.getY(), pp.getZ()));
        return o;
    }

    // ------------------------------------------------------------- containers

    /** Uniform view over vanilla IInventory and Forge item handlers. */
    private static final class Inv {
        final IInventory inv;
        final IItemHandler handler;

        Inv(WorldServer w, BlockPos p) {
            TileEntity te = w.getTileEntity(p);
            if (te == null) throw new IllegalArgumentException("No container at " + p.getX() + " " + p.getY() + " " + p.getZ() + " (" + BlockSpec.str(w.getBlockState(p)) + " has no tile entity).");
            inv = te instanceof IInventory ? (IInventory) te : null;
            handler = inv != null ? null : te.getCapability(CapabilityItemHandler.ITEM_HANDLER_CAPABILITY, null);
            if (inv == null && handler == null) throw new IllegalArgumentException(BlockSpec.str(w.getBlockState(p)) + " at " + p.getX() + " " + p.getY() + " " + p.getZ() + " holds no items.");
        }

        int size() {
            return inv != null ? inv.getSizeInventory() : handler.getSlots();
        }

        ItemStack get(int i) {
            return inv != null ? inv.getStackInSlot(i) : handler.getStackInSlot(i);
        }

        void set(int i, ItemStack s) {
            if (inv != null) inv.setInventorySlotContents(i, s);
            else if (handler instanceof IItemHandlerModifiable) ((IItemHandlerModifiable) handler).setStackInSlot(i, s);
            else throw new IllegalArgumentException("This modded container does not allow setting slots directly; add items without slot instead.");
        }

        /** Returns what did not fit. */
        ItemStack add(ItemStack s) {
            if (handler != null) {
                for (int i = 0; i < handler.getSlots() && !s.isEmpty(); i++) s = handler.insertItem(i, s, false);
                return s;
            }
            for (int pass = 0; pass < 2 && !s.isEmpty(); pass++)
                for (int i = 0; i < inv.getSizeInventory() && !s.isEmpty(); i++) {
                    ItemStack cur = inv.getStackInSlot(i);
                    int cap = Math.min(s.getMaxStackSize(), inv.getInventoryStackLimit());
                    if (pass == 0 && !cur.isEmpty() && cur.getCount() < cap && ItemStack.areItemsEqual(cur, s) && ItemStack.areItemStackTagsEqual(cur, s)) {
                        int n = Math.min(s.getCount(), cap - cur.getCount());
                        cur.grow(n);
                        s.shrink(n);
                    } else if (pass == 1 && cur.isEmpty() && inv.isItemValidForSlot(i, s)) {
                        inv.setInventorySlotContents(i, s.splitStack(Math.min(s.getCount(), cap)));
                    }
                }
            return s;
        }
    }

    static JsonElement getContainer(JsonObject a) {
        WorldServer w = Ctx.world(a);
        BlockPos p = pos(a);
        Inv inv = new Inv(w, p);
        JsonArray items = new JsonArray();
        for (int i = 0; i < inv.size(); i++) {
            ItemStack s = inv.get(i);
            if (s.isEmpty()) continue;
            JsonObject o = Util.stackJson(s);
            o.addProperty("slot", i);
            items.add(o);
        }
        JsonObject o = new JsonObject();
        o.addProperty("block", BlockSpec.str(w.getBlockState(p)));
        o.addProperty("slots", inv.size());
        o.addProperty("used", items.size());
        o.add("items", items);
        return o;
    }

    static JsonElement setContainer(JsonObject a) throws Exception {
        WorldServer w = Ctx.world(a);
        BlockPos p = pos(a);
        Inv inv = new Inv(w, p);
        List<JsonElement> specs = Util.list(a, "items", null);
        // parse everything first so a bad item leaves the container untouched
        List<ItemStack> stacks = new ArrayList<>();
        List<Integer> slots = new ArrayList<>();
        for (JsonElement spec : specs) {
            stacks.add(Util.stack(spec));
            int slot = -1;
            if (spec.isJsonObject() && J.has(spec.getAsJsonObject(), "slot")) {
                slot = spec.getAsJsonObject().get("slot").getAsInt();
                if (slot < 0 || slot >= inv.size()) throw new IllegalArgumentException("Slot " + slot + " out of range 0-" + (inv.size() - 1));
            }
            slots.add(slot);
        }
        UndoLog.Op op = UndoLog.begin("set_container", w);
        op.capture(w, p);
        int notFit = 0;
        try {
            if (J.b(a, "clear", false)) for (int i = 0; i < inv.size(); i++) if (!inv.get(i).isEmpty()) inv.set(i, ItemStack.EMPTY);
            for (int k = 0; k < stacks.size(); k++) {
                ItemStack s = stacks.get(k);
                if (slots.get(k) >= 0) {
                    s.setCount(Math.min(s.getCount(), s.getMaxStackSize()));
                    inv.set(slots.get(k), s);
                    continue;
                }
                int left = s.getCount();
                while (left > 0) {
                    ItemStack part = s.copy();
                    part.setCount(Math.min(left, s.getMaxStackSize()));
                    left -= part.getCount();
                    ItemStack rest = inv.add(part);
                    if (!rest.isEmpty()) {
                        notFit += rest.getCount() + left;
                        left = 0;
                    }
                }
            }
            TileEntity te = w.getTileEntity(p);
            if (te != null) te.markDirty();
        } finally {
            UndoLog.commit(op);
        }
        JsonObject o = (JsonObject) getContainer(a);
        if (notFit > 0) o.addProperty("did_not_fit", notFit);
        return o;
    }

    // ----------------------------------------------------------------- world

    static JsonElement setWorld(JsonObject a) {
        WorldServer w = Ctx.world(a);
        WorldInfo wi = w.getWorldInfo();
        if (J.has(a, "time")) {
            String t = a.get("time").getAsString().toLowerCase();
            long v;
            switch (t) {
                case "sunrise": v = 23000; break;
                case "day": v = 1000; break;
                case "noon": v = 6000; break;
                case "sunset": v = 12500; break;
                case "night": v = 14000; break;
                case "midnight": v = 18000; break;
                default:
                    try {
                        v = (long) Double.parseDouble(t);
                    } catch (NumberFormatException e) {
                        throw new IllegalArgumentException("time must be ticks or sunrise/day/noon/sunset/night/midnight");
                    }
            }
            w.setWorldTime(v);
        }
        if (J.has(a, "weather")) {
            int ticks = Math.max(1, J.i(a, "weather_seconds", 6000)) * 20;
            String wt = J.sreq(a, "weather").toLowerCase();
            boolean rain = wt.equals("rain") || wt.equals("thunder"), thunder = wt.equals("thunder");
            if (!rain && !wt.equals("clear")) throw new IllegalArgumentException("weather must be clear, rain or thunder");
            wi.setCleanWeatherTime(rain ? 0 : ticks);
            wi.setRainTime(rain ? ticks : 0);
            wi.setThunderTime(rain ? ticks : 0);
            wi.setRaining(rain);
            wi.setThundering(thunder);
        }
        GameRules gr = w.getGameRules();
        JsonObject rules = J.obj(a, "gamerules");
        if (rules != null) for (Map.Entry<String, JsonElement> e : rules.entrySet()) gr.setOrCreateGameRule(e.getKey(), e.getValue().getAsString());
        if (J.has(a, "difficulty")) {
            String d = J.sreq(a, "difficulty").toUpperCase();
            EnumDifficulty diff = null;
            for (EnumDifficulty x : EnumDifficulty.values()) if (x.name().equals(d)) diff = x;
            if (diff == null) throw new IllegalArgumentException("difficulty must be peaceful, easy, normal or hard");
            Ctx.srv().setDifficultyForAllWorlds(diff);
        }
        if (J.has(a, "spawn")) {
            int[] v = J.vec3(a.get("spawn"), "spawn");
            w.setSpawnPoint(new BlockPos(v[0], v[1], v[2]));
        }
        JsonObject o = new JsonObject();
        o.addProperty("dimension", w.provider.getDimension());
        o.addProperty("time", w.getWorldTime() % 24000);
        o.addProperty("day", w.getWorldTime() / 24000);
        o.addProperty("weather", wi.isRaining() ? (wi.isThundering() ? "thunder" : "rain") : "clear");
        o.addProperty("difficulty", w.getDifficulty().name().toLowerCase());
        BlockPos sp = w.getSpawnPoint();
        o.add("spawn", J.ints(sp.getX(), sp.getY(), sp.getZ()));
        JsonObject g = new JsonObject();
        for (String k : gr.getRules()) g.addProperty(k, gr.getString(k));
        o.add("gamerules", g);
        return o;
    }
}
