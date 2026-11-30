package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;
import net.minecraft.init.Blocks;
import net.minecraft.util.Mirror;
import net.minecraft.util.ResourceLocation;
import net.minecraft.util.Rotation;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.WorldServer;
import net.minecraft.world.gen.structure.template.PlacementSettings;
import net.minecraft.world.gen.structure.template.Template;
import net.minecraft.world.gen.structure.template.TemplateManager;

import java.io.File;
import java.util.Arrays;

/** Vanilla structure templates: save / place / list / copy regions. Works with any blocks incl. LittleTiles, C&B, Blockbuster (tile entity NBT is kept). */
public final class StructureTools {
    private StructureTools() {}

    private static final String ROT = "'rotate':{'type':'integer','enum':[0,90,180,270],'description':'clockwise degrees'},"
            + "'mirror':{'type':'string','enum':['none','left_right','front_back']},"
            + "'include_air':{'type':'boolean','description':'true (default) = air in the template clears blocks; false = keep existing blocks where template has air'},"
            + "'include_entities':{'type':'boolean'}";

    public static void register(ToolRegistry r) {
        r.add("structure_save",
                "Save a region (from/to corners, inclusive) as a structure template <world>/structures/<name>.nbt. Includes tile entities, so LittleTiles, Chisels&Bits and other modded blocks are preserved. Structure void blocks are skipped. Max 32x32x32 is NOT enforced here (any size up to limits).",
                "{'type':'object','properties':{'name':{'type':'string','description':'lowercase name, e.g. house_1'},'from':" + CoreTools.VEC + ",'to':" + CoreTools.VEC
                        + ",'include_entities':{'type':'boolean'}," + CoreTools.DIM + "},'required':['name','from','to']}",
                StructureTools::save);
        r.add("structure_place",
                "Place a saved structure template. The min corner of the result (after rotation/mirror) is exactly at origin. Supports rotate and mirror. Undoable.",
                "{'type':'object','properties':{'name':{'type':'string'},'origin':" + CoreTools.VEC + "," + ROT + "," + CoreTools.DIM + "},'required':['name','origin']}",
                StructureTools::place);
        r.add("structure_list", "List saved structure templates (world/structures/*.nbt).",
                "{'type':'object','properties':{}}", StructureTools::list);
        r.add("copy_region",
                "Copy a region (from/to inclusive) to dest (min corner of the result, also after rotation), optionally rotated/mirrored. Keeps tile entities (LittleTiles, C&B...). Undoable. Use it to duplicate houses, trees, props.",
                "{'type':'object','properties':{'from':" + CoreTools.VEC + ",'to':" + CoreTools.VEC + ",'dest':" + CoreTools.VEC + "," + ROT + "," + CoreTools.DIM + "},'required':['from','to','dest']}",
                StructureTools::copy);
    }

    private static TemplateManager tm(WorldServer w) {
        return Ctx.srv().getWorld(0).getStructureTemplateManager();
    }

    private static ResourceLocation rl(String name) {
        String n = name.trim().toLowerCase().replace(' ', '_');
        if (!n.matches("[a-z0-9_./-]+")) throw new IllegalArgumentException("Bad structure name: " + name);
        return new ResourceLocation("minecraft", n);
    }

    private static Template capture(WorldServer w, JsonObject a, boolean ents) {
        int[] f = J.vec3(a.get("from"), "from"), t = J.vec3(a.get("to"), "to");
        BlockPos min = new BlockPos(Math.min(f[0], t[0]), Math.min(f[1], t[1]), Math.min(f[2], t[2]));
        BlockPos size = new BlockPos(Math.abs(f[0] - t[0]) + 1, Math.abs(f[1] - t[1]) + 1, Math.abs(f[2] - t[2]) + 1);
        CoreTools.checkLimit((long) size.getX() * size.getY() * size.getZ());
        Template tp = new Template();
        tp.takeBlocksFromWorld(w, min, size, ents, Blocks.STRUCTURE_VOID);
        tp.setAuthor("MCPBridge");
        return tp;
    }

    static JsonElement save(JsonObject a) {
        WorldServer w = Ctx.world(a);
        ResourceLocation id = rl(J.sreq(a, "name"));
        TemplateManager m = tm(w);
        Template src = capture(w, a, J.b(a, "include_entities", false));
        Template tp = m.getTemplate(Ctx.srv(), id);
        tp.read(src.writeToNBT(new net.minecraft.nbt.NBTTagCompound()));
        if (!m.writeTemplate(Ctx.srv(), id)) throw new IllegalStateException("Could not write structure file");
        JsonObject o = new JsonObject();
        o.addProperty("saved", id.toString());
        BlockPos s = tp.getSize();
        o.add("size", J.ints(s.getX(), s.getY(), s.getZ()));
        return o;
    }

    private static PlacementSettings settings(JsonObject a) {
        PlacementSettings ps = new PlacementSettings();
        int rot = ((J.i(a, "rotate", 0) % 360) + 360) % 360;
        ps.setRotation(rot == 90 ? Rotation.CLOCKWISE_90 : rot == 180 ? Rotation.CLOCKWISE_180 : rot == 270 ? Rotation.COUNTERCLOCKWISE_90 : Rotation.NONE);
        String m = J.s(a, "mirror", "none");
        ps.setMirror(m.equals("left_right") ? Mirror.LEFT_RIGHT : m.equals("front_back") ? Mirror.FRONT_BACK : Mirror.NONE);
        ps.setIgnoreEntities(!J.b(a, "include_entities", false));
        if (!J.b(a, "include_air", true)) ps.setReplacedBlock(Blocks.AIR);
        ps.setIgnoreStructureBlock(false);
        return ps;
    }

    private static JsonObject placeTemplate(WorldServer w, Template tp, BlockPos origin, PlacementSettings ps, String label) {
        BlockPos size = tp.getSize();
        if (size.getX() == 0) throw new IllegalArgumentException("Template is empty");
        BlockPos r1 = Template.transformedBlockPos(ps, BlockPos.ORIGIN);
        BlockPos r2 = Template.transformedBlockPos(ps, size.add(-1, -1, -1));
        // keep the min corner of the rotated/mirrored result at origin
        origin = origin.add(-Math.min(r1.getX(), r2.getX()), -Math.min(r1.getY(), r2.getY()), -Math.min(r1.getZ(), r2.getZ()));
        BlockPos c1 = r1.add(origin);
        BlockPos c2 = r2.add(origin);
        BlockPos min = new BlockPos(Math.min(c1.getX(), c2.getX()), Math.max(0, Math.min(c1.getY(), c2.getY())), Math.min(c1.getZ(), c2.getZ()));
        BlockPos max = new BlockPos(Math.max(c1.getX(), c2.getX()), Math.min(255, Math.max(c1.getY(), c2.getY())), Math.max(c1.getZ(), c2.getZ()));
        long n = (long) (max.getX() - min.getX() + 1) * (max.getY() - min.getY() + 1) * (max.getZ() - min.getZ() + 1);
        CoreTools.checkLimit(n);
        UndoLog.Op op = UndoLog.begin(label, w);
        try {
            for (BlockPos p : BlockPos.getAllInBoxMutable(min, max)) op.capture(w, p);
            tp.addBlocksToWorld(w, origin, ps, 2);
        } finally {
            UndoLog.commit(op);
        }
        JsonObject o = new JsonObject();
        o.add("bounds_from", J.ints(min.getX(), min.getY(), min.getZ()));
        o.add("bounds_to", J.ints(max.getX(), max.getY(), max.getZ()));
        o.addProperty("volume", n);
        return o;
    }

    static JsonElement place(JsonObject a) {
        WorldServer w = Ctx.world(a);
        ResourceLocation id = rl(J.sreq(a, "name"));
        Template tp = tm(w).get(Ctx.srv(), id);
        if (tp == null) throw new IllegalArgumentException("Structure not found: " + id + " (see structure_list)");
        int[] o = J.vec3(a.get("origin"), "origin");
        return placeTemplate(w, tp, new BlockPos(o[0], o[1], o[2]), settings(a), "structure_place " + J.sreq(a, "name"));
    }

    static JsonElement copy(JsonObject a) {
        WorldServer w = Ctx.world(a);
        Template tp = capture(w, a, J.b(a, "include_entities", false));
        int[] d = J.vec3(a.get("dest"), "dest");
        return placeTemplate(w, tp, new BlockPos(d[0], d[1], d[2]), settings(a), "copy_region");
    }

    static JsonElement list(JsonObject a) {
        File dir = new File(Ctx.srv().getWorld(0).getSaveHandler().getWorldDirectory(), "structures");
        JsonArray arr = new JsonArray();
        File[] fs = dir.listFiles();
        if (fs != null) {
            Arrays.sort(fs);
            for (File f : fs) if (f.getName().endsWith(".nbt")) arr.add(new JsonPrimitive(f.getName().substring(0, f.getName().length() - 4)));
        }
        JsonObject o = new JsonObject();
        o.addProperty("folder", dir.getAbsolutePath());
        o.add("structures", arr);
        return o;
    }
}
