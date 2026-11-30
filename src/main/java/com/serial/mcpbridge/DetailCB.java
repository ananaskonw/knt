package com.serial.mcpbridge;

import com.google.gson.JsonObject;
import com.serial.mcpbridge.detail.Palette;
import com.serial.mcpbridge.detail.VoxelBuf;
import mod.chiselsandbits.api.APIExceptions;
import mod.chiselsandbits.api.IBitAccess;
import mod.chiselsandbits.api.IBitBrush;
import mod.chiselsandbits.api.IChiselAndBitsAPI;
import net.minecraft.block.state.IBlockState;
import net.minecraft.init.Blocks;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.WorldServer;

import java.util.HashMap;
import java.util.Map;

/** Chisels and Bits side of the detail tools. Only loaded when Chisels and Bits is installed. */
final class DetailCB {
    private DetailCB() {}

    private static final IBlockState AIR = Blocks.AIR.getDefaultState();

    static boolean chiseled(WorldServer w, BlockPos pos) {
        IChiselAndBitsAPI api = CBAddon.API;
        return api != null && api.isBlockChiseled(w, pos);
    }

    /** Reads a chiseled block onto an n grid (nearest bit). Returns false when the block is not chiseled. */
    static boolean read(WorldServer w, BlockPos pos, int n, Palette pal, short[] dst) {
        IChiselAndBitsAPI api = CBAddon.API;
        if (api == null || !api.isBlockChiseled(w, pos)) return false;
        IBitAccess acc;
        try {
            acc = api.getBitAccess(w, pos);
        } catch (APIExceptions.CannotBeChiseled e) {
            return false;
        }
        Map<IBlockState, Short> ids = new HashMap<>();
        int i = 0;
        for (int y = 0; y < n; y++)
            for (int z = 0; z < n; z++)
                for (int x = 0; x < n; x++, i++) {
                    IBitBrush b = acc.getBitAt(Math.min(15, (int) ((x + 0.5) * 16 / n)), Math.min(15, (int) ((y + 0.5) * 16 / n)), Math.min(15, (int) ((z + 0.5) * 16 / n)));
                    if (b == null || b.isAir() || b.getState() == null) continue;
                    IBlockState st = b.getState();
                    Short id = ids.get(st);
                    if (id == null) {
                        try {
                            id = pal.id(DetailTools.spec(st), false, 0);
                        } catch (IllegalArgumentException e) {
                            id = 0;
                        }
                        ids.put(st, id);
                    }
                    dst[i] = id;
                }
        return true;
    }

    static JsonObject write(WorldServer w, BlockPos origin, VoxelBuf buf, Palette pal, boolean edit, UndoLog.Op op) throws Exception {
        IChiselAndBitsAPI api = ChiselTools.api();
        Map<Integer, IBitBrush> brushes = new HashMap<>();
        IBitBrush airBrush;
        try {
            airBrush = api.createBrushFromState(null);
        } catch (APIExceptions.InvalidBitItem e) {
            throw new IllegalStateException(e);
        }
        int n = buf.n, blocks = 0, full = 0, cleared = 0, skipped = 0, blocked = 0, failed = 0;
        long bits = 0;
        boolean tintIgnored = false;
        for (VoxelBuf.Blk b : buf.blocks()) {
            if (edit && !b.dirty) continue;
            int uni = VoxelBuf.uniform(b.v);
            if (uni == 0 && !edit) continue;
            BlockPos pos = origin.add(b.bx, b.by, b.bz);
            if (pos.getY() < 0 || pos.getY() > 255) {
                skipped++;
                continue;
            }
            op.capture(w, pos);
            blocks++;
            if (uni == 0) {
                w.setBlockState(pos, AIR, 2);
                cleared++;
                continue;
            }
            if (uni > 0) {
                w.setBlockState(pos, (IBlockState) pal.get(uni).data, 2);
                full++;
                continue;
            }
            IBitAccess acc;
            try {
                acc = api.getBitAccess(w, pos);
            } catch (APIExceptions.CannotBeChiseled ex) {
                // plants, chests and the like: replace with air and retry
                w.setBlockState(pos, AIR, 2);
                try {
                    acc = api.getBitAccess(w, pos);
                } catch (APIExceptions.CannotBeChiseled ex2) {
                    failed++;
                    continue;
                }
            }
            int i = 0;
            for (int y = 0; y < n; y++)
                for (int z = 0; z < n; z++)
                    for (int x = 0; x < n; x++, i++) {
                        int id = b.v[i];
                        if (id == 0 && !edit) continue;
                        IBitBrush br = airBrush;
                        if (id != 0) {
                            br = brushes.get(id);
                            if (br == null) {
                                Palette.Entry e = pal.get(id);
                                if (e.tinted) tintIgnored = true;
                                try {
                                    br = api.createBrushFromState((IBlockState) e.data);
                                } catch (APIExceptions.InvalidBitItem ex) {
                                    throw new IllegalArgumentException("This block cannot be used as a bit: " + e.block + " (use full solid blocks)");
                                }
                                brushes.put(id, br);
                            }
                        }
                        try {
                            acc.setBitAt(x, y, z, br);
                            if (id != 0) bits++;
                        } catch (APIExceptions.SpaceOccupied ex) {
                            blocked++;
                        }
                    }
            acc.commitChanges(true);
        }
        JsonObject r = new JsonObject();
        r.addProperty("blocks_changed", blocks);
        r.addProperty("bits", bits);
        if (full > 0) r.addProperty("full_blocks", full);
        if (cleared > 0) r.addProperty("blocks_cleared", cleared);
        if (blocked > 0) r.addProperty("bits_blocked_by_entities", blocked);
        if (failed > 0) r.addProperty("blocks_not_chiselable", failed);
        if (skipped > 0) r.addProperty("blocks_outside_world_height", skipped);
        if (tintIgnored) r.addProperty("note", "Chisels and Bits has no tint: colors were ignored, use target littletiles for colored materials");
        return r;
    }
}
