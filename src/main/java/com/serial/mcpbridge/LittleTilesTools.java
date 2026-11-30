package com.serial.mcpbridge;

import com.creativemd.littletiles.common.tile.LittleTile;
import com.creativemd.littletiles.common.tile.LittleTileColored;
import com.creativemd.littletiles.common.tile.math.box.LittleBox;
import com.creativemd.littletiles.common.tile.preview.LittleAbsolutePreviews;
import com.creativemd.littletiles.common.util.grid.LittleGridContext;
import com.creativemd.littletiles.common.util.place.Placement;
import com.creativemd.littletiles.common.util.place.PlacementHelper;
import com.creativemd.littletiles.common.util.place.PlacementMode;
import com.creativemd.littletiles.common.util.place.PlacementPreview;
import com.creativemd.littletiles.common.util.place.PlacementResult;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import net.minecraft.block.Block;
import net.minecraft.block.state.IBlockState;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.WorldServer;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** LittleTiles: tiles on a grid (default 16) inside blocks, any block texture plus optional color. */
public final class LittleTilesTools {
    private LittleTilesTools() {}

    private static final int MAX_TILES = 200000;

    static final class Mat {
        final Block block;
        final int meta;
        final Integer color;

        Mat(Block block, int meta, Integer color) {
            this.block = block;
            this.meta = meta;
            this.color = color;
        }

        LittleTile tile() {
            return color == null ? new LittleTile(block, meta) : new LittleTileColored(block, meta, color);
        }
    }

    public static void register(ToolRegistry r) {
        String mat = "{'description':'Block id string, or object {block, color} where color is #RRGGBB or #AARRGGBB (alpha makes it transparent)'}";
        String box = "{'type':'array','description':'Cuboids in GRID units (inclusive) relative to the min corner of the origin block','items':{'type':'object','properties':{'from':" + CoreTools.VEC + ",'to':" + CoreTools.VEC + ",'block':{'type':'string'},'color':{'type':'string'}},'required':['from','to','block']}}";
        String vox = "{'type':'object','description':'Voxel art in grid units. palette values: block id or {block,color}. layers[y][z] string, char = x.','properties':{'palette':{'type':'object'},'layers':{'type':'array','items':{'type':'array','items':{'type':'string'}}}},'required':['palette','layers']}";
        r.add("littletiles_build",
                "Build detailed models with LittleTiles. grid = tiles per block edge (default 16; 1,2,4,8,16,32 are typical). Coordinates are in GRID units relative to the min corner of origin block [x,y,z]; values >= grid continue in the next blocks, so a model can span many blocks. "
                        + "Any block can be used as texture (also non-full ones like glass, leaves), optional color tint. boxes = cuboids (efficient), voxels = pixel art (merged into boxes automatically). "
                        + "mode: overwrite (default, replaces tiles/blocks in the way), normal (only free space), fill, all, overwrite_all, replace. Undoable.",
                "{'type':'object','properties':{'origin':" + CoreTools.VEC + ",'grid':{'type':'integer'},'boxes':" + box + ",'voxels':" + vox + ",'voxels_offset':" + CoreTools.VEC + ",'mode':{'type':'string'}," + CoreTools.DIM + "},'required':['origin']}",
                LittleTilesTools::build);
    }

    static Mat mat(JsonElement e, String colorOverride) {
        String block;
        String color = colorOverride;
        if (e.isJsonObject()) {
            JsonObject o = e.getAsJsonObject();
            block = J.sreq(o, "block");
            if (color == null) color = J.s(o, "color", null);
        } else {
            block = e.getAsString();
        }
        IBlockState st = BlockSpec.parse(block);
        return new Mat(st.getBlock(), st.getBlock().getMetaFromState(st), color == null ? null : parseColor(color));
    }

    static int parseColor(String c) {
        String s = c.trim();
        if (s.startsWith("#")) s = s.substring(1);
        if (s.startsWith("0x")) s = s.substring(2);
        long v = Long.parseLong(s, 16);
        if (s.length() <= 6) v |= 0xFF000000L;
        return (int) v;
    }

    static JsonElement build(JsonObject a) throws Exception {
        WorldServer w = Ctx.world(a);
        int[] o = J.vec3(a.get("origin"), "origin");
        BlockPos origin = new BlockPos(o[0], o[1], o[2]);
        int grid = J.i(a, "grid", 16);
        LittleGridContext ctx;
        try {
            ctx = LittleGridContext.get(grid);
        } catch (Exception e) {
            throw new IllegalArgumentException("Grid " + grid + " is not allowed by the LittleTiles config");
        }
        if (ctx == null || ctx.size != grid) throw new IllegalArgumentException("Grid " + grid + " is not allowed by the LittleTiles config");
        String modeName = J.s(a, "mode", "overwrite");
        if ("normal".equals(modeName)) modeName = "default";
        if (!modeName.contains(".")) modeName = "placement.mode." + modeName;
        PlacementMode mode = PlacementMode.getMode(modeName);
        if (mode == null) throw new IllegalArgumentException("Unknown placement mode " + modeName + ". Use overwrite, normal, fill, all, overwrite_all, replace");

        LittleAbsolutePreviews previews = new LittleAbsolutePreviews(origin, ctx);
        Set<BlockPos> touched = new HashSet<>();
        int[] tiles = {0};

        JsonArray boxes = J.arr(a, "boxes");
        if (boxes != null) {
            for (JsonElement e : boxes) {
                JsonObject b = e.getAsJsonObject();
                int[] f = J.vec3(b.get("from"), "from"), t = J.vec3(b.get("to"), "to");
                Mat m = mat(b.get("block"), J.s(b, "color", null));
                add(previews, touched, grid, m, Math.min(f[0], t[0]), Math.min(f[1], t[1]), Math.min(f[2], t[2]),
                        Math.max(f[0], t[0]) + 1, Math.max(f[1], t[1]) + 1, Math.max(f[2], t[2]) + 1, tiles);
            }
        }
        JsonObject vox = J.obj(a, "voxels");
        if (vox != null) {
            Voxels.Parsed<Mat> v = Voxels.parse(vox, e -> mat(e, null));
            int[] off = J.has(a, "voxels_offset") ? J.vec3(a.get("voxels_offset"), "voxels_offset") : new int[3];
            addVoxels(previews, touched, grid, v, off, tiles);
        }
        if (tiles[0] == 0) throw new IllegalArgumentException("Nothing to build: give boxes and/or voxels");
        CoreTools.checkLimit(touched.size());

        UndoLog.Op op = UndoLog.begin("littletiles_build", w);
        for (BlockPos p : touched) op.capture(w, p);
        PlacementResult res;
        Placement placement;
        try {
            PlacementPreview pp = PlacementHelper.getAbsolutePreviews(w, previews, origin, mode);
            placement = new Placement(Ctx.fake(w), pp);
            res = placement.place();
        } finally {
            UndoLog.commit(op);
        }
        JsonObject r = new JsonObject();
        r.addProperty("tiles_requested", tiles[0]);
        r.addProperty("blocks_touched", touched.size());
        r.addProperty("placed", res != null && res.placedPreviews != null ? res.placedPreviews.size() : 0);
        r.addProperty("unplaceable", placement.unplaceableTiles != null ? placement.unplaceableTiles.size() : 0);
        r.addProperty("mode", modeName);
        return r;
    }

    private static void add(LittleAbsolutePreviews previews, Set<BlockPos> touched, int grid, Mat m,
                            int x1, int y1, int z1, int x2, int y2, int z2, int[] tiles) {
        if (++tiles[0] > MAX_TILES) throw new IllegalArgumentException("Too many tiles in one call (max " + MAX_TILES + ")");
        LittleTile tile = m.tile();
        tile.setBox(new LittleBox(x1, y1, z1, x2, y2, z2));
        previews.addWithoutCheckingPreview(tile.getPreviewTile());
        BlockPos o = previews.pos;
        for (int bx = Math.floorDiv(x1, grid); bx <= Math.floorDiv(x2 - 1, grid); bx++)
            for (int by = Math.floorDiv(y1, grid); by <= Math.floorDiv(y2 - 1, grid); by++)
                for (int bz = Math.floorDiv(z1, grid); bz <= Math.floorDiv(z2 - 1, grid); bz++)
                    touched.add(o.add(bx, by, bz));
    }

    /** Merges equal runs along x, then equal runs over consecutive z rows into rectangles, per layer. */
    private static void addVoxels(LittleAbsolutePreviews previews, Set<BlockPos> touched, int grid, Voxels.Parsed<Mat> v,
                                  int[] off, int[] tiles) {
        for (int y = 0; y < v.layers.size(); y++) {
            JsonArray rows = v.layers.get(y).getAsJsonArray();
            Map<String, int[]> open = new HashMap<>(); // key x0,x1,char -> [z0, zLast]
            Map<String, Mat> openMat = new HashMap<>();
            for (int z = 0; z <= rows.size(); z++) {
                Set<String> seen = new HashSet<>();
                if (z < rows.size()) {
                    String row = rows.get(z).getAsString();
                    int x = 0;
                    while (x < row.length()) {
                        char c = row.charAt(x);
                        if (!v.palette.containsKey(c)) {
                            if (c == ' ' || c == '.') {
                                x++;
                                continue;
                            }
                            throw new IllegalArgumentException("Unknown palette char '" + c + "' in layer " + y + " row " + z);
                        }
                        int x0 = x;
                        while (x < row.length() && row.charAt(x) == c) x++;
                        String key = x0 + "," + (x - 1) + "," + c;
                        seen.add(key);
                        int[] r = open.get(key);
                        if (r != null && r[1] == z - 1) {
                            r[1] = z;
                        } else {
                            if (r != null) emit(previews, touched, grid, openMat.get(key), key, r, y, off, tiles);
                            open.put(key, new int[]{z, z});
                            openMat.put(key, v.palette.get(c));
                        }
                    }
                }
                Iterator<Map.Entry<String, int[]>> it = open.entrySet().iterator();
                while (it.hasNext()) {
                    Map.Entry<String, int[]> en = it.next();
                    if (!seen.contains(en.getKey())) {
                        emit(previews, touched, grid, openMat.get(en.getKey()), en.getKey(), en.getValue(), y, off, tiles);
                        it.remove();
                    }
                }
            }
        }
    }

    private static void emit(LittleAbsolutePreviews previews, Set<BlockPos> touched, int grid, Mat m, String key, int[] zr,
                             int y, int[] off, int[] tiles) {
        if (m == null) return; // palette char mapped to null
        String[] k = key.split(",");
        int x0 = Integer.parseInt(k[0]), x1 = Integer.parseInt(k[1]);
        if (m.block == net.minecraft.init.Blocks.AIR) return; // air = leave empty
        add(previews, touched, grid, m, off[0] + x0, off[1] + y, off[2] + zr[0], off[0] + x1 + 1, off[1] + y + 1, off[2] + zr[1] + 1, tiles);
    }
}
