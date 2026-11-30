package com.serial.mcpbridge;

import com.creativemd.littletiles.common.action.LittleAction;
import com.creativemd.littletiles.common.tile.LittleTile;
import com.creativemd.littletiles.common.tile.LittleTileColored;
import com.creativemd.littletiles.common.tile.math.box.LittleBox;
import com.creativemd.littletiles.common.tile.parent.IParentTileList;
import com.creativemd.littletiles.common.tile.preview.LittleAbsolutePreviews;
import com.creativemd.littletiles.common.tileentity.TileEntityLittleTiles;
import com.creativemd.littletiles.common.util.grid.LittleGridContext;
import com.creativemd.littletiles.common.util.place.Placement;
import com.creativemd.littletiles.common.util.place.PlacementHelper;
import com.creativemd.littletiles.common.util.place.PlacementMode;
import com.creativemd.littletiles.common.util.place.PlacementPreview;
import com.creativemd.littletiles.common.util.place.PlacementResult;
import com.google.gson.JsonObject;
import com.serial.mcpbridge.detail.Palette;
import com.serial.mcpbridge.detail.VoxelBuf;
import net.minecraft.block.Block;
import net.minecraft.block.state.IBlockState;
import net.minecraft.init.Blocks;
import net.minecraft.tileentity.TileEntity;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.WorldServer;

/** LittleTiles side of the detail tools. Only loaded when LittleTiles is installed. */
final class DetailLT {
    private DetailLT() {}

    private static final int BATCH = 20000;

    static void checkGrid(int grid) {
        LittleGridContext ctx;
        try {
            ctx = LittleGridContext.get(grid);
        } catch (Exception e) {
            ctx = null;
        }
        if (ctx == null || ctx.size != grid)
            throw new IllegalArgumentException("Grid " + grid + " is not allowed by the LittleTiles config. Allowed: " + LittleGridContext.getNames());
    }

    static boolean usable(IBlockState st) {
        try {
            return LittleAction.isBlockValid(st);
        } catch (Throwable t) {
            return true;
        }
    }

    static boolean isTiles(TileEntity te) {
        return te instanceof TileEntityLittleTiles;
    }

    // first voxel whose centre lies at or after v/s, on an n grid
    private static int edge(int v, int s, int n) {
        return Math.max(0, Math.min(n, (int) Math.ceil((double) v * n / s - 0.5)));
    }

    /** Voxelises the tiles of one block onto an n grid. Sloped tiles are read as their bounding box. */
    static void read(TileEntity t, int n, Palette pal, short[] dst) {
        TileEntityLittleTiles te = (TileEntityLittleTiles) t;
        int s = te.getContext().size;
        for (IParentTileList list : te.groups()) {
            for (LittleTile tile : list) {
                Block block = tile.getBlock();
                LittleBox b = tile.getBox();
                if (block == null || block == Blocks.AIR || b == null) continue;
                boolean col = tile instanceof LittleTileColored;
                short id;
                try {
                    id = pal.id(block.getRegistryName() + ":" + tile.getMeta(), col, col ? ((LittleTileColored) tile).color : 0);
                } catch (IllegalArgumentException e) {
                    continue;
                }
                int x1 = edge(b.minX, s, n), x2 = edge(b.maxX, s, n), y1 = edge(b.minY, s, n), y2 = edge(b.maxY, s, n), z1 = edge(b.minZ, s, n), z2 = edge(b.maxZ, s, n);
                for (int y = y1; y < y2; y++)
                    for (int z = z1; z < z2; z++) {
                        int row = (y * n + z) * n;
                        for (int x = x1; x < x2; x++) dst[row + x] = id;
                    }
            }
        }
    }

    private static final class Batch {
        final WorldServer w;
        final BlockPos origin;
        final LittleGridContext ctx;
        final PlacementMode mode;
        LittleAbsolutePreviews previews;
        int pending, tiles, placed, unplaceable;

        Batch(WorldServer w, BlockPos origin, LittleGridContext ctx, PlacementMode mode) {
            this.w = w;
            this.origin = origin;
            this.ctx = ctx;
            this.mode = mode;
        }

        void add(IBlockState st, Palette.Entry e, int x1, int y1, int z1, int x2, int y2, int z2) {
            if (previews == null) previews = new LittleAbsolutePreviews(origin, ctx);
            Block block = st.getBlock();
            int meta = block.getMetaFromState(st);
            LittleTile tile = e.tinted ? new LittleTileColored(block, meta, e.color) : new LittleTile(block, meta);
            tile.setBox(new LittleBox(x1, y1, z1, x2, y2, z2));
            previews.addWithoutCheckingPreview(tile.getPreviewTile());
            pending++;
            tiles++;
        }

        void flush() throws Exception {
            if (previews == null || pending == 0) return;
            PlacementPreview pp = PlacementHelper.getAbsolutePreviews(w, previews, origin, mode);
            Placement placement = new Placement(Ctx.fake(w), pp).setPlaySounds(false);
            PlacementResult res = placement.place();
            if (res != null && res.placedPreviews != null) placed += res.placedPreviews.size();
            if (placement.unplaceableTiles != null) unplaceable += placement.unplaceableTiles.size();
            previews = null;
            pending = 0;
        }
    }

    /**
     * Places the model. edit = every changed block is rebuilt from the buffer, otherwise the model is stamped onto
     * the world with the given placement mode. Uniform blocks of a plain full cube become ordinary blocks when fullBlocks is set.
     */
    static JsonObject write(final WorldServer w, final BlockPos origin, VoxelBuf buf, final Palette pal, boolean edit, String modeName,
                            boolean fullBlocks, UndoLog.Op op) throws Exception {
        final int n = buf.n;
        LittleGridContext ctx = LittleGridContext.get(n);
        String mn = modeName == null ? "overwrite" : modeName;
        if ("normal".equals(mn)) mn = "default";
        if (!mn.contains(".")) mn = "placement.mode." + mn;
        PlacementMode mode = PlacementMode.getMode(mn);
        if (mode == null) throw new IllegalArgumentException("Unknown placement mode " + modeName + ". Use overwrite, normal, fill, all, overwrite_all, replace");
        boolean replaces = edit || mode == PlacementMode.overwrite || mode == PlacementMode.overwrite_all;
        final Batch batch = new Batch(w, origin, ctx, edit ? PlacementMode.overwrite : mode);
        IBlockState air = Blocks.AIR.getDefaultState();
        int full = 0, cleared = 0, skipped = 0, blocks = 0;
        for (final VoxelBuf.Blk b : buf.blocks()) {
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
                w.setBlockState(pos, air, 2);
                cleared++;
                continue;
            }
            if (uni > 0 && fullBlocks && replaces) {
                Palette.Entry e = pal.get(uni);
                IBlockState st = (IBlockState) e.data;
                if (!e.tinted && st.isFullCube()) {
                    w.setBlockState(pos, st, 2);
                    full++;
                    continue;
                }
            }
            if (edit) w.setBlockState(pos, air, 2);
            final int ox = b.bx * n, oy = b.by * n, oz = b.bz * n;
            VoxelBuf.mesh(b.v, n, (x1, y1, z1, x2, y2, z2, id) -> {
                Palette.Entry e = pal.get(id);
                batch.add((IBlockState) e.data, e, ox + x1, oy + y1, oz + z1, ox + x2, oy + y2, oz + z2);
            });
            if (batch.pending >= BATCH) batch.flush();
        }
        batch.flush();
        JsonObject r = new JsonObject();
        r.addProperty("blocks_changed", blocks);
        r.addProperty("tiles", batch.tiles);
        r.addProperty("tiles_placed", batch.placed);
        if (batch.unplaceable > 0) r.addProperty("tiles_unplaceable", batch.unplaceable);
        if (full > 0) r.addProperty("full_blocks", full);
        if (cleared > 0) r.addProperty("blocks_cleared", cleared);
        if (skipped > 0) r.addProperty("blocks_outside_world_height", skipped);
        return r;
    }
}
