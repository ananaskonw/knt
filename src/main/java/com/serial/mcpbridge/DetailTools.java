package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;
import com.serial.mcpbridge.detail.Mat;
import com.serial.mcpbridge.detail.Model;
import com.serial.mcpbridge.detail.Palette;
import com.serial.mcpbridge.detail.Preview;
import com.serial.mcpbridge.detail.Shapes;
import com.serial.mcpbridge.detail.VoxelBuf;
import net.minecraft.block.Block;
import net.minecraft.block.state.IBlockState;
import net.minecraft.init.Blocks;
import net.minecraft.init.Items;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.tileentity.TileEntity;
import net.minecraft.util.EnumBlockRenderType;
import net.minecraft.util.ResourceLocation;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.WorldServer;
import net.minecraftforge.fml.common.FMLCommonHandler;
import net.minecraftforge.fml.common.Loader;

import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Base64;
import java.util.Date;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

/**
 * Parametric detail building: one call describes a model with shapes, cuts, copies and procedural materials, the
 * engine in the detail package turns it into voxels, and this class reads / writes them as LittleTiles, Chisels
 * and Bits or normal blocks.
 */
public final class DetailTools {
    private DetailTools() {}

    private static final int MAX_TILES = 400000;
    private static final VoxelBuf.Loader NOTHING = (bx, by, bz, dst) -> {};
    private static final IBlockState AIR = Blocks.AIR.getDefaultState();
    private static boolean lt, cb;

    public static void register(ToolRegistry r) {
        lt = Loader.isModLoaded("littletiles");
        cb = Loader.isModLoaded("chiselsandbits");
        String any = "{'description':'see detail_help'}";
        r.add("detail_build",
                "Best tool for detailed builds from small blocks. Describe a model as a list of ops in grid units (16 per block by default): shapes ("
                        + Shapes.TYPES + "), each with op add / cut / paint / keep, transforms (move, rotate, scale, mirror), copies (array, radial, symmetry), "
                        + "reusable parts, for loops and expressions. Materials can be plain blocks with a color tint or procedural (mix, vary, brick, checker, stripes, gradient). "
                        + "The model is merged into as few tiles as possible and placed as LittleTiles (default), Chisels and Bits or normal blocks. edit=true changes what is already built "
                        + "(cut openings into existing walls). dry_run + preview returns rendered images without changing the world. Undoable. CALL detail_help ONCE FIRST for the exact fields.",
                "{'type':'object','properties':{'origin':" + CoreTools.VEC + ",'target':{'type':'string','enum':['littletiles','chisel','blocks']},"
                        + "'grid':{'type':'integer','description':'units per block for littletiles: 1,2,4,8,16,32 (default 16)'},"
                        + "'materials':{'type':'object'},'mat':" + any + ",'vars':{'type':'object'},'parts':{'type':'object'},"
                        + "'ops':{'type':'array','items':{'type':'object'}},'edit':{'type':'boolean'},'mode':{'type':'string'},'full_blocks':{'type':'boolean'},"
                        + "'clip':{'type':'array','items':{'type':'number'},'minItems':6,'maxItems':6,'description':'[x1,y1,z1,x2,y2,z2] in model units: nothing is drawn outside this box'},"
                        + "'dry_run':{'type':'boolean'},'preview':{'description':'true, a view name or a list of views: iso iso2 iso3 iso4 front back left right top'},"
                        + "'preview_size':{'type':'integer'}," + CoreTools.DIM + "},'required':['origin','ops']}",
                false, DetailTools::build);
        r.add("detail_read",
                "Look at what is already built in a block region as a detail model: LittleTiles, chiseled blocks and full blocks are read onto one grid. "
                        + "format summary (materials, extent), boxes (merged cuboids [x,y,z,w,h,d,material index]) or layers (same layout as the voxels op, small regions only). "
                        + "preview returns rendered images of the region.",
                "{'type':'object','properties':{'origin':" + CoreTools.VEC + ",'size':{'type':'array','items':{'type':'integer'},'description':'region size in blocks [x,y,z], default [1,1,1]'},"
                        + "'grid':{'type':'integer','description':'default 16'},'format':{'type':'string','enum':['summary','boxes','layers']},'limit':{'type':'integer','description':'max boxes, default 400'},"
                        + "'preview':{'description':'true, a view name or a list of views'},'preview_size':{'type':'integer'}," + CoreTools.DIM + "},'required':['origin']}",
                false, DetailTools::read);
        r.add("detail_part",
                "Library of reusable parts for detail_build (windows, columns, furniture...). action save stores a part {params, materials, ops} under a name, "
                        + "later detail_build calls use it with {part: name}. Also list, get, delete. Parts are kept in the game folder mcpbridge/parts.",
                "{'type':'object','properties':{'action':{'type':'string','enum':['save','list','get','delete']},'name':{'type':'string'},"
                        + "'part':{'description':'list of ops, or object with params, materials and ops'}},'required':['action']}",
                false, DetailTools::part);
        r.add("detail_help", "Reference for detail_build: coordinates, materials, every shape and field, workflow and an example. topic: all (default), basics, materials, ops, workflow, example.",
                "{'type':'object','properties':{'topic':{'type':'string'}}}", false, a -> new JsonPrimitive(DetailHelp.text(J.s(a, "topic", "all"))));
        r.add("find_blocks", "Search block ids by words (matches id, name and variant names, e.g. 'red concrete', 'marble', 'spruce'). Returns ids with their meta variants, ready to use as materials.",
                "{'type':'object','properties':{'query':{'type':'string'},'limit':{'type':'integer','description':'default 40'},'full_only':{'type':'boolean','description':'only full cube blocks'}},'required':['query']}",
                DetailTools::findBlocks);
    }

    // ------------------------------------------------------------------ shared

    static String spec(IBlockState st) {
        Block b = st.getBlock();
        return b.getRegistryName() + ":" + b.getMetaFromState(st);
    }

    private static String target(JsonObject a) {
        String t = J.s(a, "target", lt ? "littletiles" : cb ? "chisel" : "blocks").toLowerCase();
        switch (t) {
            case "littletiles": case "lt": case "tiles":
                if (!lt) throw new IllegalArgumentException("LittleTiles is not installed. Use target chisel or blocks.");
                return "littletiles";
            case "chisel": case "chiselsandbits": case "bits":
                if (!cb) throw new IllegalArgumentException("Chisels and Bits is not installed. Use target littletiles or blocks.");
                return "chisel";
            case "blocks": case "vanilla":
                return "blocks";
            default:
                throw new IllegalArgumentException("target must be littletiles, chisel or blocks, got '" + t + "'");
        }
    }

    private static Palette palette(final String target) {
        return new Palette(s -> {
            IBlockState st = BlockSpec.parse(s);
            if (st.getBlock() == Blocks.AIR) throw new IllegalArgumentException("Use \"none\" for empty space instead of " + s);
            if (target.equals("littletiles") && !DetailLT.usable(st))
                throw new IllegalArgumentException("LittleTiles cannot use " + s + " as a material. Use a full block such as stone, planks, wool, concrete or glass.");
            return st;
        });
    }

    private static Model run(JsonObject a, VoxelBuf buf, Palette pal, long deadline) {
        Model m = new Model(buf, pal, DetailTools::loadPart);
        m.deadlineNanos = deadline;
        m.build(a);
        return m;
    }

    /** What is already in one world block, voxelised onto an n grid. Must run on the server thread. */
    private static void loadBlock(WorldServer w, BlockPos pos, int n, Palette pal, short[] dst) {
        if (pos.getY() < 0 || pos.getY() > 255) return;
        TileEntity te = w.getTileEntity(pos);
        if (lt && te != null && DetailLT.isTiles(te)) {
            DetailLT.read(te, n, pal, dst);
            return;
        }
        IBlockState st = w.getBlockState(pos);
        if (st.getBlock() == Blocks.AIR) return;
        try {
            if (n == 1) {
                dst[0] = pal.id(spec(st), false, 0);
                return;
            }
            if (cb && DetailCB.read(w, pos, n, pal, dst)) return;
            if (te == null && st.getRenderType() == EnumBlockRenderType.MODEL && Block.FULL_BLOCK_AABB.equals(st.getBoundingBox(w, pos)))
                Arrays.fill(dst, pal.id(spec(st), false, 0));
        } catch (IllegalArgumentException ignored) {
            // a block that cannot be a material counts as empty
        }
    }

    /** tiles, most tiles in one block, blocks that will be written. */
    private static int[] tiles(VoxelBuf buf, boolean edit) {
        final int[] r = new int[3];
        for (VoxelBuf.Blk b : buf.blocks()) {
            if (edit && !b.dirty) continue;
            int uni = VoxelBuf.uniform(b.v);
            if (uni == 0 && !edit) continue;
            r[2]++;
            if (uni >= 0) {
                if (uni > 0) r[0]++;
                continue;
            }
            int c = VoxelBuf.mesh(b.v, buf.n, (x1, y1, z1, x2, y2, z2, id) -> {});
            r[0] += c;
            if (c > r[1]) r[1] = c;
        }
        return r;
    }

    private static int mul(int rgb, int tint) {
        return (((rgb >> 16) & 255) * ((tint >> 16) & 255) / 255) << 16 | (((rgb >> 8) & 255) * ((tint >> 8) & 255) / 255) << 8 | ((rgb & 255) * (tint & 255) / 255);
    }

    private static int clientColor(IBlockState st) {
        try {
            return com.serial.mcpbridge.client.BlockTint.average(st);
        } catch (Throwable t) {
            return -1;
        }
    }

    private static int[] colors(Palette pal) {
        boolean client = FMLCommonHandler.instance().getSide().isClient();
        int[] rgb = new int[pal.size() + 1];
        for (int i = 1; i <= pal.size(); i++) {
            Palette.Entry e = pal.get(i);
            IBlockState st = (IBlockState) e.data;
            int c = client ? clientColor(st) : -1;
            if (c < 0) {
                try {
                    c = st.getMapColor(null, null).colorValue;
                    if (c == 0) c = 0xBFD8E0;
                } catch (Throwable t) {
                    c = 0x909090;
                }
            }
            rgb[i] = e.tinted ? mul(c, e.color) : c;
        }
        return rgb;
    }

    private static void parseView(JsonElement e, List<double[]> views, List<String> names) {
        if (e.isJsonArray()) {
            JsonArray a = e.getAsJsonArray();
            views.add(new double[]{a.get(0).getAsDouble(), a.size() > 1 ? a.get(1).getAsDouble() : 30});
            names.add("view" + (names.size() + 1));
            return;
        }
        for (String s : e.getAsString().split("[,\\s]+")) {
            if (s.isEmpty()) continue;
            views.add(Preview.view(s));
            names.add(s.toLowerCase());
        }
    }

    /** Renders the requested previews as PNG image content and saves them to screenshots/mcpbridge. */
    private static JsonArray previews(JsonObject a, VoxelBuf buf, Palette pal, int[] bounds, StringBuilder text) throws Exception {
        JsonArray out = new JsonArray();
        if (!J.has(a, "preview")) return out;
        JsonElement p = a.get("preview");
        List<double[]> views = new ArrayList<>();
        List<String> names = new ArrayList<>();
        if (p.isJsonPrimitive() && p.getAsJsonPrimitive().isBoolean()) {
            if (!p.getAsBoolean()) return out;
            parseView(new JsonPrimitive("iso"), views, names);
        } else if (p.isJsonArray() && p.getAsJsonArray().size() > 0 && p.getAsJsonArray().get(0).isJsonPrimitive()
                && p.getAsJsonArray().get(0).getAsJsonPrimitive().isNumber()) {
            parseView(p, views, names);
        } else if (p.isJsonArray()) {
            for (JsonElement e : p.getAsJsonArray()) parseView(e, views, names);
        } else {
            parseView(p, views, names);
        }
        if (views.size() > 6) throw new IllegalArgumentException("At most 6 preview views per call");
        if (bounds == null) return out;
        int size = Math.max(128, Math.min(2048, J.i(a, "preview_size", 640)));
        int[] rgb = colors(pal);
        File dir = new File("screenshots", "mcpbridge");
        dir.mkdirs();
        String stamp = new SimpleDateFormat("yyyyMMdd_HHmmss").format(new Date());
        for (int i = 0; i < views.size(); i++) {
            BufferedImage img = Preview.render(buf, rgb, bounds, views.get(i)[0], views.get(i)[1], size, 0xB8D4EC);
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            ImageIO.write(img, "png", bo);
            byte[] bytes = bo.toByteArray();
            File f = new File(dir, "detail_" + stamp + "_" + names.get(i) + ".png");
            try {
                Files.write(f.toPath(), bytes);
            } catch (Exception ignored) {
            }
            JsonObject o = new JsonObject();
            o.addProperty("type", "image");
            o.addProperty("mimeType", "image/png");
            o.addProperty("data", Base64.getEncoder().encodeToString(bytes));
            out.add(o);
            text.append("\npreview ").append(names.get(i)).append(" (").append(img.getWidth()).append('x').append(img.getHeight()).append(") -> ").append(f.getAbsolutePath());
        }
        return out;
    }

    private static JsonElement result(JsonObject r, JsonArray images, StringBuilder extra) {
        if (images.size() == 0) return r;
        JsonObject t = new JsonObject();
        t.addProperty("type", "text");
        t.addProperty("text", J.G.toJson(r) + extra);
        JsonArray all = new JsonArray();
        all.add(t);
        all.addAll(images);
        JsonObject out = new JsonObject();
        out.add("__mcp_content", all);
        return out;
    }

    private static void describe(JsonObject r, VoxelBuf.Stats st, Palette pal, int[] o, int grid, int maxMaterials) {
        r.addProperty("voxels", st.voxels);
        if (st.bounds == null) return;
        int[] b = st.bounds;
        r.add("model_from", J.ints(b[0], b[1], b[2]));
        r.add("model_to", J.ints(b[3] + 1, b[4] + 1, b[5] + 1));
        int x1 = o[0] + Math.floorDiv(b[0], grid), y1 = o[1] + Math.floorDiv(b[1], grid), z1 = o[2] + Math.floorDiv(b[2], grid);
        int x2 = o[0] + Math.floorDiv(b[3], grid), y2 = o[1] + Math.floorDiv(b[4], grid), z2 = o[2] + Math.floorDiv(b[5], grid);
        r.add("world_from", J.ints(x1, y1, z1));
        r.add("world_to", J.ints(x2, y2, z2));
        JsonObject orbit = new JsonObject();
        JsonArray tg = new JsonArray();
        tg.add(J.r2((x1 + x2 + 1) / 2.0));
        tg.add(J.r2((y1 + y2 + 1) / 2.0));
        tg.add(J.r2((z1 + z2 + 1) / 2.0));
        orbit.add("target", tg);
        orbit.addProperty("distance", J.r2(Math.max(4, Math.max(x2 - x1, Math.max(y2 - y1, z2 - z1)) * 1.3 + 3)));
        r.add("screenshot_orbit", orbit);
        Integer[] order = new Integer[pal.size()];
        for (int i = 0; i < order.length; i++) order[i] = i + 1;
        final long[] per = st.perId;
        Arrays.sort(order, (p, q) -> Long.compare(per[q], per[p]));
        JsonObject mats = new JsonObject();
        int shown = 0;
        for (Integer id : order) {
            if (per[id] == 0 || shown++ >= maxMaterials) break;
            mats.addProperty(pal.get(id).label(), per[id]);
        }
        r.add("materials", mats);
    }

    // ------------------------------------------------------------------ detail_build

    static JsonElement build(final JsonObject a) throws Exception {
        final long t0 = System.nanoTime();
        final int[] o = J.vec3(a.get("origin"), "origin");
        final String target = target(a);
        final int grid = target.equals("blocks") ? 1 : target.equals("chisel") ? 16 : J.i(a, "grid", 16);
        if (target.equals("littletiles")) DetailLT.checkGrid(grid);
        final boolean edit = J.b(a, "edit", false), dry = J.b(a, "dry_run", false);
        final Palette pal = palette(target);
        final long deadline = t0 + McpBridge.timeoutSec * 1_000_000_000L;
        VoxelBuf work;
        if (!edit) {
            work = new VoxelBuf(grid, null, McpBridge.maxVoxels);
            run(a, work, pal, deadline);
        } else {
            // pass 1 finds the blocks the model touches, the server thread loads them, pass 2 edits the loaded content
            VoxelBuf probe = new VoxelBuf(grid, NOTHING, McpBridge.maxVoxels);
            run(a, probe, pal, deadline);
            final List<long[]> keys = probe.keys();
            probe = null;
            final VoxelBuf loaded = new VoxelBuf(grid, NOTHING, McpBridge.maxVoxels);
            Ctx.main(() -> {
                WorldServer w = Ctx.world(a);
                for (long[] k : keys) {
                    VoxelBuf.Blk b = loaded.obtain((int) k[0], (int) k[1], (int) k[2]);
                    loadBlock(w, new BlockPos(o[0] + b.bx, o[1] + b.by, o[2] + b.bz), grid, pal, b.v);
                }
                return null;
            });
            work = loaded;
            run(a, work, pal, deadline);
        }
        final VoxelBuf buf = work;
        VoxelBuf.Stats st = buf.stats(pal.size());
        int[] tc = tiles(buf, edit);
        if (!edit && st.voxels == 0) throw new IllegalArgumentException("The model is empty: nothing was drawn. Check positions and sizes.");
        if (target.equals("littletiles") && tc[0] > MAX_TILES)
            throw new IllegalArgumentException("The model needs " + tc[0] + " tiles (max " + MAX_TILES + " per call). Split it into sections, use coarser patterns or a smaller grid.");
        CoreTools.checkLimit(tc[2]);

        JsonObject r = new JsonObject();
        r.addProperty("target", target);
        r.addProperty("grid", grid);
        if (edit) r.addProperty("edit", true);
        if (dry) r.addProperty("dry_run", true);
        describe(r, st, pal, o, grid, 12);
        r.addProperty("blocks", tc[2]);
        if (target.equals("littletiles")) {
            r.addProperty("tiles", tc[0]);
            r.addProperty("most_tiles_in_one_block", tc[1]);
            if (tc[1] > 700) r.addProperty("warning", "Some blocks hold over 700 tiles, which is slow to render. Use coarser patterns (scale 2+) or fewer mixed materials there.");
        }
        long t1 = System.nanoTime();
        r.addProperty("compute_ms", (t1 - t0) / 1000000);
        if (!dry) {
            JsonObject wr = Ctx.main(() -> write(a, target, o, buf, pal, edit));
            for (Map.Entry<String, JsonElement> e : wr.entrySet()) r.add(e.getKey(), e.getValue());
            r.addProperty("write_ms", (System.nanoTime() - t1) / 1000000);
            r.addProperty("undo", "undo reverts this call");
        }
        StringBuilder extra = new StringBuilder();
        return result(r, previews(a, buf, pal, st.bounds, extra), extra);
    }

    private static JsonObject write(JsonObject a, String target, int[] o, VoxelBuf buf, Palette pal, boolean edit) throws Exception {
        WorldServer w = Ctx.world(a);
        BlockPos origin = new BlockPos(o[0], o[1], o[2]);
        UndoLog.Op op = UndoLog.begin("detail_build " + target, w);
        try {
            if (target.equals("littletiles")) return DetailLT.write(w, origin, buf, pal, edit, J.s(a, "mode", null), J.b(a, "full_blocks", true), op);
            if (target.equals("chisel")) return DetailCB.write(w, origin, buf, pal, edit, op);
            return writeBlocks(w, origin, buf, pal, edit, J.b(a, "updates", false), op);
        } finally {
            UndoLog.commit(op);
        }
    }

    private static JsonObject writeBlocks(WorldServer w, BlockPos origin, VoxelBuf buf, Palette pal, boolean edit, boolean updates, UndoLog.Op op) {
        int n = 0, skipped = 0, flags = updates ? 3 : 2;
        for (VoxelBuf.Blk b : buf.blocks()) {
            if (edit && !b.dirty) continue;
            int id = b.v[0];
            if (id == 0 && !edit) continue;
            BlockPos pos = origin.add(b.bx, b.by, b.bz);
            if (pos.getY() < 0 || pos.getY() > 255) {
                skipped++;
                continue;
            }
            IBlockState st = id == 0 ? AIR : (IBlockState) pal.get(id).data;
            if (w.getBlockState(pos) == st) continue;
            op.capture(w, pos);
            w.setBlockState(pos, st, flags);
            n++;
        }
        JsonObject r = new JsonObject();
        r.addProperty("blocks_changed", n);
        if (skipped > 0) r.addProperty("blocks_outside_world_height", skipped);
        return r;
    }

    // ------------------------------------------------------------------ detail_read

    static JsonElement read(final JsonObject a) throws Exception {
        final int[] o = J.vec3(a.get("origin"), "origin");
        final int[] size = J.has(a, "size") ? J.vec3(a.get("size"), "size") : new int[]{1, 1, 1};
        final int grid = J.i(a, "grid", 16);
        if (size[0] < 1 || size[1] < 1 || size[2] < 1) throw new IllegalArgumentException("size must be positive");
        long blocks = (long) size[0] * size[1] * size[2];
        if (blocks > 200000 || blocks * grid * grid * grid > McpBridge.maxVoxels)
            throw new IllegalArgumentException("Region is too large to read at grid " + grid + ". Read a smaller region or use a smaller grid.");
        final Palette pal = palette("read");
        final VoxelBuf buf = new VoxelBuf(grid, NOTHING, McpBridge.maxVoxels);
        Ctx.main(() -> {
            WorldServer w = Ctx.world(a);
            for (int y = 0; y < size[1]; y++)
                for (int z = 0; z < size[2]; z++)
                    for (int x = 0; x < size[0]; x++)
                        loadBlock(w, new BlockPos(o[0] + x, o[1] + y, o[2] + z), grid, pal, buf.obtain(x, y, z).v);
            return null;
        });
        VoxelBuf.Stats st = buf.stats(pal.size());
        int[] tc = tiles(buf, false);
        JsonObject r = new JsonObject();
        r.add("origin", J.ints(o[0], o[1], o[2]));
        r.add("size_blocks", J.ints(size[0], size[1], size[2]));
        r.addProperty("grid", grid);
        describe(r, st, pal, o, grid, 40);
        r.addProperty("boxes_total", tc[0]);
        String format = J.s(a, "format", "summary");
        if (format.equals("boxes")) {
            JsonArray names = new JsonArray();
            for (int i = 1; i <= pal.size(); i++) names.add(pal.get(i).label());
            r.add("palette", names);
            final int limit = Math.max(1, Math.min(5000, J.i(a, "limit", 400)));
            final JsonArray boxes = new JsonArray();
            for (final VoxelBuf.Blk b : buf.blocks()) {
                if (boxes.size() >= limit) break;
                final int ox = b.bx * grid, oy = b.by * grid, oz = b.bz * grid;
                VoxelBuf.mesh(b.v, grid, (x1, y1, z1, x2, y2, z2, id) -> {
                    if (boxes.size() < limit) boxes.add(J.ints(ox + x1, oy + y1, oz + z1, x2 - x1, y2 - y1, z2 - z1, id - 1));
                });
            }
            r.addProperty("boxes_format", "[x,y,z,w,h,d,palette index] in grid units from the min corner of origin");
            r.add("boxes", boxes);
            if (tc[0] > limit) r.addProperty("truncated", "showing " + limit + " of " + tc[0] + " boxes; raise limit or read a smaller region");
        } else if (format.equals("layers")) {
            long cells = blocks * grid * grid * grid;
            if (cells > 120000) throw new IllegalArgumentException("layers output would be " + cells + " cells. Read a smaller region or use a smaller grid, or use format boxes.");
            if (pal.size() > Voxels.CHARS.length()) throw new IllegalArgumentException("Too many materials for layers output, use format boxes");
            JsonObject palette = new JsonObject();
            for (int i = 1; i <= pal.size(); i++) if (st.perId[i] > 0) palette.addProperty(String.valueOf(Voxels.CHARS.charAt(i - 1)), pal.get(i).label());
            JsonArray layers = new JsonArray();
            for (int y = 0; y < size[1] * grid; y++) {
                JsonArray rows = new JsonArray();
                for (int z = 0; z < size[2] * grid; z++) {
                    StringBuilder sb = new StringBuilder();
                    for (int x = 0; x < size[0] * grid; x++) {
                        short id = buf.get(x, y, z);
                        sb.append(id == 0 ? '.' : Voxels.CHARS.charAt(id - 1));
                    }
                    int end = sb.length();
                    while (end > 0 && sb.charAt(end - 1) == '.') end--;
                    rows.add(sb.substring(0, end));
                }
                layers.add(rows);
            }
            r.addProperty("layers_format", "layers[y][z] string, char index = x, '.' = empty, trailing empties trimmed; usable as a voxels op");
            r.add("palette", palette);
            r.add("layers", layers);
        } else if (!format.equals("summary")) {
            throw new IllegalArgumentException("format must be summary, boxes or layers");
        }
        StringBuilder extra = new StringBuilder();
        return result(r, previews(a, buf, pal, st.bounds, extra), extra);
    }

    // ------------------------------------------------------------------ parts library

    private static File partsDir() {
        return new File("mcpbridge", "parts");
    }

    private static File partFile(String name) {
        if (name == null || !name.matches("[A-Za-z0-9_\\-]{1,64}")) throw new IllegalArgumentException("Part names may contain letters, digits, _ and - only, got '" + name + "'");
        return new File(partsDir(), name + ".json");
    }

    private static JsonElement loadPart(String name) {
        if (name == null || !name.matches("[A-Za-z0-9_\\-]{1,64}")) return null;
        File f = new File(partsDir(), name + ".json");
        if (!f.isFile()) return null;
        try {
            return J.P.parse(new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8));
        } catch (Exception e) {
            throw new IllegalArgumentException("Saved part '" + name + "' cannot be read: " + e);
        }
    }

    static JsonElement part(JsonObject a) throws Exception {
        String action = J.sreq(a, "action");
        JsonObject r = new JsonObject();
        switch (action) {
            case "list": {
                JsonArray names = new JsonArray();
                File[] fs = partsDir().listFiles();
                if (fs != null) {
                    Arrays.sort(fs);
                    for (File f : fs) if (f.getName().endsWith(".json")) names.add(f.getName().substring(0, f.getName().length() - 5));
                }
                r.addProperty("folder", partsDir().getAbsolutePath());
                r.add("parts", names);
                return r;
            }
            case "get": {
                JsonElement p = loadPart(J.sreq(a, "name"));
                if (p == null) throw new IllegalArgumentException("No saved part named " + J.sreq(a, "name"));
                r.addProperty("name", J.sreq(a, "name"));
                r.add("part", p);
                return r;
            }
            case "delete": {
                File f = partFile(J.sreq(a, "name"));
                r.addProperty("deleted", f.isFile() && f.delete());
                return r;
            }
            case "save": {
                File f = partFile(J.sreq(a, "name"));
                JsonElement p = a.get("part");
                if (p == null || p.isJsonNull()) throw new IllegalArgumentException("save needs 'part': a list of ops or {params, materials, ops}");
                JsonArray ops = p.isJsonArray() ? p.getAsJsonArray() : p.isJsonObject() ? J.arr(p.getAsJsonObject(), "ops") : null;
                if (ops == null || ops.size() == 0) throw new IllegalArgumentException("The part has no ops");
                // run it once on its own so a broken part is rejected now instead of in a later build
                JsonObject spec = new JsonObject();
                JsonObject parts = new JsonObject();
                parts.add("p", p);
                spec.add("parts", parts);
                JsonArray use = new JsonArray();
                JsonObject inst = new JsonObject();
                inst.addProperty("part", "p");
                use.add(inst);
                spec.add("ops", use);
                spec.addProperty("mat", "minecraft:stone");
                // no block validation here: a part may use material names that the calling build defines
                Palette pal = new Palette(null);
                VoxelBuf buf = new VoxelBuf(16, null, McpBridge.maxVoxels);
                Model m = run(spec, buf, pal, System.nanoTime() + McpBridge.timeoutSec * 1_000_000_000L);
                VoxelBuf.Stats st = buf.stats(pal.size());
                f.getParentFile().mkdirs();
                Files.write(f.toPath(), J.G.toJson(p).getBytes(StandardCharsets.UTF_8));
                r.addProperty("saved", J.sreq(a, "name"));
                r.addProperty("file", f.getAbsolutePath());
                r.addProperty("voxels_at_grid_16", st.voxels);
                r.addProperty("shapes", m.prims);
                if (st.bounds != null) {
                    r.add("extent_from", J.ints(st.bounds[0], st.bounds[1], st.bounds[2]));
                    r.add("extent_to", J.ints(st.bounds[3] + 1, st.bounds[4] + 1, st.bounds[5] + 1));
                }
                return r;
            }
            default:
                throw new IllegalArgumentException("action must be save, list, get or delete");
        }
    }

    // ------------------------------------------------------------------ find_blocks

    static JsonElement findBlocks(JsonObject a) {
        String q = J.s(a, "query", "").toLowerCase().trim();
        String[] terms = q.isEmpty() ? new String[0] : q.split("\\s+");
        int limit = Math.max(1, Math.min(300, J.i(a, "limit", 40)));
        boolean fullOnly = J.b(a, "full_only", false);
        JsonArray arr = new JsonArray();
        int total = 0;
        for (Block b : Block.REGISTRY) {
            ResourceLocation id = b.getRegistryName();
            if (id == null || b == Blocks.AIR) continue;
            String name = "";
            boolean full = false;
            Map<Integer, String> metas = new TreeMap<>();
            try {
                name = b.getLocalizedName();
                full = b.getDefaultState().isFullCube();
                Item item = Item.getItemFromBlock(b);
                for (IBlockState st : b.getBlockState().getValidStates()) {
                    int m = b.getMetaFromState(st);
                    if (metas.containsKey(m)) continue;
                    String s = st.toString();
                    int br = s.indexOf('[');
                    String props = br >= 0 ? s.substring(br + 1, s.length() - 1) : "";
                    String label = "";
                    if (item != Items.AIR && item.getHasSubtypes()) {
                        try {
                            label = new ItemStack(item, 1, m).getDisplayName();
                        } catch (Throwable ignored) {
                        }
                    }
                    metas.put(m, label.isEmpty() ? props : props.isEmpty() ? label : label + " (" + props + ")");
                }
            } catch (Throwable ignored) {
            }
            String hay = (id + " " + name + " " + metas.values()).toLowerCase();
            boolean ok = true;
            for (String t : terms) if (!hay.contains(t)) ok = false;
            if (!ok || (fullOnly && !full)) continue;
            total++;
            if (arr.size() >= limit) continue;
            JsonObject o = new JsonObject();
            o.addProperty("id", id.toString());
            o.addProperty("name", name);
            o.addProperty("full_cube", full);
            if (metas.size() > 1) {
                JsonObject v = new JsonObject();
                int shown = 0;
                for (Map.Entry<Integer, String> e : metas.entrySet()) {
                    if (shown++ >= 16) break;
                    v.addProperty(id + ":" + e.getKey(), e.getValue());
                }
                o.add("variants", v);
            }
            arr.add(o);
        }
        JsonObject r = new JsonObject();
        r.addProperty("total", total);
        r.add("blocks", arr);
        if (total > arr.size()) r.addProperty("note", "showing " + arr.size() + " of " + total + ", narrow the query or raise limit");
        return r;
    }

    /** Material syntax reminder used in error messages of callers. */
    static String materialHelp() {
        return Mat.HELP;
    }
}
