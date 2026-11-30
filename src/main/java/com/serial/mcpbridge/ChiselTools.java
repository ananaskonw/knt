package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;
import mod.chiselsandbits.api.APIExceptions;
import mod.chiselsandbits.api.IBitAccess;
import mod.chiselsandbits.api.IBitBrush;
import mod.chiselsandbits.api.IChiselAndBitsAPI;
import net.minecraft.block.state.IBlockState;
import net.minecraft.init.Blocks;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.WorldServer;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Chisels and Bits: 16x16x16 bits per block. */
public final class ChiselTools {
    private ChiselTools() {}

    private static final long MAX_BITS = 8_000_000L;

    static IChiselAndBitsAPI api() {
        IChiselAndBitsAPI a = CBAddon.API;
        if (a == null) throw new IllegalStateException("Chisels and Bits API is not ready");
        return a;
    }

    public static void register(ToolRegistry r) {
        String box = "{'type':'array','description':'Solid boxes in BIT coordinates (inclusive) relative to the min corner of the origin block','items':{'type':'object','properties':{'from':" + CoreTools.VEC + ",'to':" + CoreTools.VEC + ",'block':{'type':'string'}},'required':['from','to','block']}}";
        r.add("chisel_build",
                "Pixel-level building with Chisels and Bits. 1 block = 16x16x16 bits. All coordinates are in BITS relative to the min corner of origin block [x,y,z]: bits 0..15 are inside the origin block, 16..31 inside the next block, negative values go to the previous block, so one call can cover many blocks. "
                        + "boxes = solid cuboids (fast, use for big parts), voxels = pixel art layers (layers[y][z] string, char = x bit; bottom first; voxels_offset shifts them). minecraft:air removes bits. "
                        + "clear_first empties every touched block before drawing. Bits must be full solid blocks (wool, concrete, planks, stone, glass, terracotta...). Undoable.",
                "{'type':'object','properties':{'origin':" + CoreTools.VEC + ",'boxes':" + box + ",'voxels':" + CoreTools.VOX + ",'voxels_offset':" + CoreTools.VEC + ",'clear_first':{'type':'boolean'}," + CoreTools.DIM + "},'required':['origin']}",
                ChiselTools::build);
        r.add("chisel_read", "Read the 16x16x16 bits of one block as palette + layers[y][z] strings (char = x bit, '.' = empty).",
                "{'type':'object','properties':{'x':{'type':'integer'},'y':{'type':'integer'},'z':{'type':'integer'}," + CoreTools.DIM + "},'required':['x','y','z']}",
                ChiselTools::read);
    }

    private static final IBlockState AIR = Blocks.AIR.getDefaultState();

    static JsonElement build(JsonObject a) throws Exception {
        WorldServer w = Ctx.world(a);
        int[] o = J.vec3(a.get("origin"), "origin");
        final BlockPos origin = new BlockPos(o[0], o[1], o[2]);
        final Map<BlockPos, Map<Integer, IBlockState>> plan = new LinkedHashMap<>();
        final long[] count = {0};

        JsonArray boxes = J.arr(a, "boxes");
        if (boxes != null) {
            for (JsonElement e : boxes) {
                JsonObject b = e.getAsJsonObject();
                int[] f = J.vec3(b.get("from"), "from"), t = J.vec3(b.get("to"), "to");
                IBlockState st = BlockSpec.parse(J.sreq(b, "block"));
                int x1 = Math.min(f[0], t[0]), x2 = Math.max(f[0], t[0]);
                int y1 = Math.min(f[1], t[1]), y2 = Math.max(f[1], t[1]);
                int z1 = Math.min(f[2], t[2]), z2 = Math.max(f[2], t[2]);
                long vol = (long) (x2 - x1 + 1) * (y2 - y1 + 1) * (z2 - z1 + 1);
                if (count[0] + vol > MAX_BITS) throw new IllegalArgumentException("Too many bits in one call (max " + MAX_BITS + ")");
                for (int y = y1; y <= y2; y++)
                    for (int z = z1; z <= z2; z++)
                        for (int x = x1; x <= x2; x++) put(plan, origin, x, y, z, st, count);
            }
        }
        JsonObject vox = J.obj(a, "voxels");
        if (vox != null) {
            Voxels.Parsed<IBlockState> v = Voxels.parse(vox, e -> BlockSpec.parse(e.getAsString()));
            final int[] off = J.has(a, "voxels_offset") ? J.vec3(a.get("voxels_offset"), "voxels_offset") : new int[3];
            if (count[0] + (long) v.width * v.depth * v.height > MAX_BITS) throw new IllegalArgumentException("Too many bits");
            Voxels.each(v, (x, y, z, st) -> put(plan, origin, off[0] + x, off[1] + y, off[2] + z, st, count));
        }
        if (plan.isEmpty()) throw new IllegalArgumentException("Nothing to build: give boxes and/or voxels");
        CoreTools.checkLimit(plan.size());

        IChiselAndBitsAPI api = api();
        boolean clear = J.b(a, "clear_first", false);
        Map<IBlockState, IBitBrush> brushes = new HashMap<>();
        IBitBrush air = brush(api, AIR, brushes);
        UndoLog.Op op = UndoLog.begin("chisel_build", w);
        int blocks = 0, bits = 0, occupied = 0;
        List<String> errors = new ArrayList<>();
        try {
            for (Map.Entry<BlockPos, Map<Integer, IBlockState>> en : plan.entrySet()) {
                BlockPos p = en.getKey();
                op.capture(w, p);
                IBitAccess acc;
                try {
                    acc = api.getBitAccess(w, p);
                } catch (APIExceptions.CannotBeChiseled ex) {
                    // replace unchiselable block (e.g. tall grass, flowers, chest) with air and retry
                    w.setBlockState(p, AIR, 2);
                    try {
                        acc = api.getBitAccess(w, p);
                    } catch (APIExceptions.CannotBeChiseled ex2) {
                        if (errors.size() < 20) errors.add("cannot chisel block at " + p);
                        continue;
                    }
                }
                if (clear) {
                    for (int y = 0; y < 16; y++)
                        for (int z = 0; z < 16; z++)
                            for (int x = 0; x < 16; x++) {
                                try {
                                    acc.setBitAt(x, y, z, air);
                                } catch (APIExceptions.SpaceOccupied ignored) {
                                }
                            }
                }
                for (Map.Entry<Integer, IBlockState> be : en.getValue().entrySet()) {
                    int k = be.getKey();
                    try {
                        acc.setBitAt(k & 15, (k >> 4) & 15, (k >> 8) & 15, brush(api, be.getValue(), brushes));
                        bits++;
                    } catch (APIExceptions.SpaceOccupied ex) {
                        occupied++;
                    }
                }
                acc.commitChanges(true);
                blocks++;
            }
        } finally {
            UndoLog.commit(op);
        }
        JsonObject r = new JsonObject();
        r.addProperty("blocks", blocks);
        r.addProperty("bits", bits);
        if (occupied > 0) r.addProperty("bits_blocked_by_entities", occupied);
        if (!errors.isEmpty()) r.add("errors", J.strs(errors));
        return r;
    }

    private static void put(Map<BlockPos, Map<Integer, IBlockState>> plan, BlockPos origin, int bx, int by, int bz,
                            IBlockState st, long[] count) {
        BlockPos p = origin.add(Math.floorDiv(bx, 16), Math.floorDiv(by, 16), Math.floorDiv(bz, 16));
        int key = Math.floorMod(bx, 16) | (Math.floorMod(by, 16) << 4) | (Math.floorMod(bz, 16) << 8);
        Map<Integer, IBlockState> m = plan.get(p);
        if (m == null) {
            m = new HashMap<>();
            plan.put(p, m);
        }
        if (m.put(key, st) == null) count[0]++;
    }

    private static IBitBrush brush(IChiselAndBitsAPI api, IBlockState st, Map<IBlockState, IBitBrush> cache) {
        IBitBrush b = cache.get(st);
        if (b != null) return b;
        try {
            b = api.createBrushFromState(st.getBlock() == Blocks.AIR ? null : st);
        } catch (APIExceptions.InvalidBitItem e) {
            throw new IllegalArgumentException("This block cannot be used as a bit: " + BlockSpec.str(st) + " (use full solid blocks)");
        }
        cache.put(st, b);
        return b;
    }

    static JsonElement read(JsonObject a) throws Exception {
        WorldServer w = Ctx.world(a);
        BlockPos p = new BlockPos(J.ireq(a, "x"), J.ireq(a, "y"), J.ireq(a, "z"));
        IChiselAndBitsAPI api = api();
        JsonObject o = new JsonObject();
        o.addProperty("block", BlockSpec.str(w.getBlockState(p)));
        boolean chiseled = api.isBlockChiseled(w, p);
        o.addProperty("chiseled", chiseled);
        if (!chiseled) return o;
        IBitAccess acc = api.getBitAccess(w, p);
        Map<String, Character> pal = new LinkedHashMap<>();
        JsonArray layers = new JsonArray();
        for (int y = 0; y < 16; y++) {
            JsonArray rows = new JsonArray();
            for (int z = 0; z < 16; z++) {
                StringBuilder sb = new StringBuilder(16);
                for (int x = 0; x < 16; x++) {
                    IBitBrush b = acc.getBitAt(x, y, z);
                    if (b == null || b.isAir() || b.getState() == null) {
                        sb.append('.');
                        continue;
                    }
                    String k = BlockSpec.str(b.getState());
                    Character c = pal.get(k);
                    if (c == null) {
                        c = pal.size() < Voxels.CHARS.length() ? Voxels.CHARS.charAt(pal.size()) : '?';
                        pal.put(k, c);
                    }
                    sb.append(c);
                }
                rows.add(new JsonPrimitive(sb.toString()));
            }
            layers.add(rows);
        }
        JsonObject palette = new JsonObject();
        for (Map.Entry<String, Character> e : pal.entrySet()) palette.addProperty(String.valueOf(e.getValue()), e.getKey());
        o.add("palette", palette);
        o.add("layers", layers);
        return o;
    }
}
