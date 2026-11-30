package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;
import net.minecraft.block.state.IBlockState;
import net.minecraft.entity.player.EntityPlayerMP;
import net.minecraft.init.Blocks;
import net.minecraft.nbt.JsonToNBT;
import net.minecraft.nbt.NBTTagCompound;
import net.minecraft.server.MinecraftServer;
import net.minecraft.tileentity.TileEntity;
import net.minecraft.util.Rotation;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.RayTraceResult;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.WorldServer;
import net.minecraftforge.fml.common.Loader;
import net.minecraftforge.fml.common.ModContainer;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public final class CoreTools {
    private CoreTools() {}

    static final String DIM = "'dimension':{'type':'integer','description':'Dimension id: 0 overworld, -1 nether, 1 end. Default: dimension of the first online player.'}";
    static final String VEC = "{'description':'[x,y,z], or a string: player, @Name, look, look@Name, spawn, or ~ ~1 ~ (relative to the first player)','anyOf':[{'type':'array','items':{'type':'integer'},'minItems':3,'maxItems':3},{'type':'string'}]}";
    static final String VOX = "{'type':'object','description':'Voxel art. palette maps ONE character to a block id. layers[y][z] is a string, char index = x. Bottom layer first. Space and . mean skip (keep existing) unless defined in palette.','properties':{'palette':{'type':'object','additionalProperties':{'type':'string'}},'layers':{'type':'array','items':{'type':'array','items':{'type':'string'}}}},'required':['palette','layers']}";

    public static void register(ToolRegistry r) {
        r.add("status",
                "Overview of the running game: versions, installed integrations (LittleTiles, Chisels and Bits, Blockbuster...), dimensions with time and weather, online players with position, rotation, facing, gamemode and the block they are looking at. Call this first.",
                "{'type':'object','properties':{}}", CoreTools::status);

        r.add("run_command",
                "Run any server command with OP rights: vanilla (time, weather, gamerule, tp, summon, effect, particle, playsound, title, clone, fill, setblock), WorldEdit, Blockbuster (/scene /record /action /model /modelblock), Metamorph (/morph), Aperture (/camera), CustomNPCs. Leading slash optional. Output is captured. Use as_player for commands that need a player sender (WorldEdit //commands, /morph self, /record); then output goes to that player chat.",
                "{'type':'object','properties':{'command':{'type':'string'},'as_player':{'type':'string','description':'Run as this online player'}," + DIM + ",'x':{'type':'number'},'y':{'type':'number'},'z':{'type':'number','description':'Sender position for ~ ~ ~ (default: first player position)'}},'required':['command']}",
                CoreTools::runCommand);

        r.add("run_commands", "Run several commands in order (same rules as run_command). Good for scene setup: time, weather, gamerules, titles, sounds.",
                "{'type':'object','properties':{'commands':{'type':'array','items':{'type':'string'}},'as_player':{'type':'string'}," + DIM + ",'stop_on_error':{'type':'boolean'}},'required':['commands']}",
                CoreTools::runCommands);

        r.add("get_blocks",
                "Read blocks of a box region (max 131072 blocks). format=layers returns layers[y][z] strings with a char palette (best for understanding a build, same format as build_voxels input). format=rle returns palette + run-length list in y,z,x order.",
                "{'type':'object','properties':{'from':" + VEC + ",'to':" + VEC + "," + DIM + ",'format':{'type':'string','enum':['layers','rle']}},'required':['from','to']}",
                CoreTools::getBlocks);

        r.add("set_blocks", "Set individual blocks. Each item {x,y,z,block,nbt?}. Coordinates are absolute, or relative to origin if origin is given. nbt is optional tile entity SNBT. Undoable.",
                "{'type':'object','properties':{'blocks':{'type':'array','items':{'type':'object','properties':{'x':{'type':'integer'},'y':{'type':'integer'},'z':{'type':'integer'},'block':{'type':'string'},'nbt':{'type':'string'}},'required':['x','y','z','block']}},'origin':" + VEC + "," + DIM + ",'updates':{'type':'boolean','description':'Notify neighbours / physics (default false)'}},'required':['blocks']}",
                CoreTools::setBlocks);

        r.add("fill",
                "Fill a box with a block. mode: replace (default), hollow (shell + air inside), outline (shell only), walls (only side walls), floor_ceiling, keep (only air). only_replace limits to one block type (e.g. minecraft:grass). Use minecraft:air to clear. Undoable.",
                "{'type':'object','properties':{'from':" + VEC + ",'to':" + VEC + ",'block':{'type':'string'},'mode':{'type':'string','enum':['replace','hollow','outline','walls','floor_ceiling','keep']},'only_replace':{'type':'string'}," + DIM + ",'updates':{'type':'boolean'}},'required':['from','to','block']}",
                CoreTools::fill);

        r.add("build_voxels",
                "Main building tool. Place a structure from voxel art at origin (min corner, bottom layer at origin y). layers[y][z] string, char index = x (+x east, +z south). rotate turns the build clockwise seen from above (also rotates stairs, logs, doors). Undoable.",
                "{'type':'object','properties':{'origin':" + VEC + ",'voxels':" + VOX + ",'rotate':{'type':'integer','enum':[0,90,180,270]}," + DIM + ",'updates':{'type':'boolean'}},'required':['origin','voxels']}",
                CoreTools::buildVoxels);

        r.add("heightmap", "Surface height (y of the top solid or liquid block, leaves ignored) for an x/z area, max 256x256. rows[z] = heights along x. Use it to place builds on terrain.",
                "{'type':'object','properties':{'from':{'type':'array','items':{'type':'integer'},'description':'[x,z]'},'to':{'type':'array','items':{'type':'integer'},'description':'[x,z]'}," + DIM + ",'with_blocks':{'type':'boolean','description':'Also return top block palette per column'}},'required':['from','to']}",
                CoreTools::heightmap);

        r.add("get_block_nbt", "Read one block and its tile entity NBT (SNBT). Works for chests, signs, LittleTiles, Chisels and Bits, Blockbuster model blocks etc.",
                "{'type':'object','properties':{'x':{'type':'integer'},'y':{'type':'integer'},'z':{'type':'integer'}," + DIM + "},'required':['x','y','z']}",
                CoreTools::getBlockNbt);

        r.add("set_block_nbt", "Write tile entity NBT (SNBT) of an existing block. merge=true (default) merges into existing NBT. Undoable.",
                "{'type':'object','properties':{'x':{'type':'integer'},'y':{'type':'integer'},'z':{'type':'integer'},'snbt':{'type':'string'},'merge':{'type':'boolean'}," + DIM + "},'required':['x','y','z','snbt']}",
                CoreTools::setBlockNbt);

        r.add("undo", "Revert the last N building operations done through this MCP (set_blocks, fill, build_voxels, chisel_build, littletiles_build, set_block_nbt). steps=0 only lists history.",
                "{'type':'object','properties':{'steps':{'type':'integer','description':'default 1'}}}",
                a -> {
                    int steps = J.i(a, "steps", 1);
                    return steps <= 0 ? UndoLog.history() : UndoLog.undo(steps);
                });
    }

    // ---------------------------------------------------------------- status

    static JsonElement status(JsonObject a) {
        MinecraftServer s = Ctx.srv();
        JsonObject o = new JsonObject();
        o.addProperty("minecraft", s.getMinecraftVersion());
        o.addProperty("mcpbridge", Tags.VERSION);
        JsonObject mods = new JsonObject();
        for (String id : new String[]{"littletiles", "creativecore", "chiselsandbits", "blockbuster", "mclib", "metamorph",
                "aperture", "worldedit", "chisel", "cmdcam", "minema", "customnpcs", "decocraft"}) {
            ModContainer mc = Loader.instance().getIndexedModList().get(id);
            mods.addProperty(id, mc == null ? "not installed" : mc.getVersion());
        }
        o.add("mods", mods);
        JsonArray dims = new JsonArray();
        for (WorldServer w : s.worlds) {
            JsonObject d = new JsonObject();
            d.addProperty("id", w.provider.getDimension());
            d.addProperty("type", w.provider.getDimensionType().getName());
            d.addProperty("time_of_day", w.getWorldTime() % 24000L);
            d.addProperty("day", w.getWorldTime() / 24000L);
            d.addProperty("raining", w.isRaining());
            d.addProperty("thundering", w.isThundering());
            d.addProperty("doDaylightCycle", w.getGameRules().getBoolean("doDaylightCycle"));
            d.addProperty("doWeatherCycle", w.getGameRules().getBoolean("doWeatherCycle"));
            dims.add(d);
        }
        o.add("dimensions", dims);
        JsonArray ps = new JsonArray();
        for (EntityPlayerMP p : s.getPlayerList().getPlayers()) ps.add(playerInfo(p));
        o.add("players", ps);
        return o;
    }

    static JsonObject playerInfo(EntityPlayerMP p) {
        JsonObject j = new JsonObject();
        j.addProperty("name", p.getName());
        j.addProperty("dimension", p.dimension);
        j.addProperty("x", J.r2(p.posX));
        j.addProperty("y", J.r2(p.posY));
        j.addProperty("z", J.r2(p.posZ));
        BlockPos bp = new BlockPos(p);
        j.add("block_pos", J.ints(bp.getX(), bp.getY(), bp.getZ()));
        j.addProperty("yaw", J.r2(p.rotationYaw));
        j.addProperty("pitch", J.r2(p.rotationPitch));
        j.addProperty("facing", p.getHorizontalFacing().getName());
        j.addProperty("gamemode", p.interactionManager.getGameType().getName());
        Vec3d eye = new Vec3d(p.posX, p.posY + p.getEyeHeight(), p.posZ);
        Vec3d look = p.getLook(1.0F);
        Vec3d end = new Vec3d(eye.x + look.x * 160, eye.y + look.y * 160, eye.z + look.z * 160);
        RayTraceResult rt = p.world.rayTraceBlocks(eye, end, false, true, false);
        if (rt != null && rt.typeOfHit == RayTraceResult.Type.BLOCK) {
            BlockPos hp = rt.getBlockPos();
            JsonObject la = new JsonObject();
            la.addProperty("x", hp.getX());
            la.addProperty("y", hp.getY());
            la.addProperty("z", hp.getZ());
            la.addProperty("block", BlockSpec.str(p.world.getBlockState(hp)));
            la.addProperty("face", rt.sideHit.getName());
            j.add("looking_at", la);
        }
        return j;
    }

    // -------------------------------------------------------------- commands

    static JsonElement runCommand(JsonObject a) {
        return exec(a, J.sreq(a, "command"), J.s(a, "as_player", null));
    }

    static JsonElement runCommands(JsonObject a) {
        JsonArray cmds = J.arr(a, "commands");
        if (cmds == null) throw new IllegalArgumentException("commands must be an array of strings");
        boolean stop = J.b(a, "stop_on_error", false);
        JsonArray res = new JsonArray();
        for (JsonElement c : cmds) {
            JsonObject r = exec(a, c.getAsString(), J.s(a, "as_player", null));
            res.add(r);
            if (stop && r.get("result").getAsInt() <= 0) break;
        }
        JsonObject o = new JsonObject();
        o.add("results", res);
        return o;
    }

    static JsonObject exec(JsonObject a, String cmd, String asPlayer) {
        MinecraftServer s = Ctx.srv();
        cmd = cmd.trim();
        if (cmd.startsWith("/") && !cmd.startsWith("//")) cmd = cmd.substring(1);
        JsonObject o = new JsonObject();
        o.addProperty("command", cmd);
        if (asPlayer != null && !asPlayer.isEmpty()) {
            EntityPlayerMP p = Ctx.player(asPlayer);
            int res;
            try {
                res = s.getCommandManager().executeCommand(p, cmd);
            } catch (Throwable t) {
                o.addProperty("error", t.toString());
                res = 0;
            }
            o.addProperty("result", res);
            o.addProperty("note", "executed as " + p.getName() + ", output went to their chat");
            return o;
        }
        WorldServer w = Ctx.world(a);
        Vec3d pos;
        if (J.has(a, "x") && J.has(a, "y") && J.has(a, "z")) {
            pos = new Vec3d(J.d(a, "x", 0), J.d(a, "y", 0), J.d(a, "z", 0));
        } else {
            EntityPlayerMP p = Ctx.firstPlayerIn(w);
            pos = p != null ? p.getPositionVector() : new Vec3d(w.getSpawnPoint());
        }
        CapturingSender cs = new CapturingSender(s, w, pos);
        int res;
        try {
            res = s.getCommandManager().executeCommand(cs, cmd);
        } catch (Throwable t) {
            cs.out.add("Exception: " + t);
            res = 0;
        }
        o.addProperty("result", res);
        o.add("output", J.strs(cs.out));
        return o;
    }

    // ---------------------------------------------------------------- blocks

    static int[] box(JsonObject a) {
        int[] f = J.vec3(a.get("from"), "from");
        int[] t = J.vec3(a.get("to"), "to");
        return new int[]{Math.min(f[0], t[0]), Math.min(f[1], t[1]), Math.min(f[2], t[2]),
                Math.max(f[0], t[0]), Math.max(f[1], t[1]), Math.max(f[2], t[2])};
    }

    static long volume(int[] b) {
        return (long) (b[3] - b[0] + 1) * (b[4] - b[1] + 1) * (b[5] - b[2] + 1);
    }

    static void checkLimit(long n) {
        if (n > McpBridge.maxBlocks)
            throw new IllegalArgumentException("Too many blocks in one call: " + n + " (limit " + McpBridge.maxBlocks + "). Split the build.");
    }

    static JsonElement getBlocks(JsonObject a) {
        WorldServer w = Ctx.world(a);
        int[] b = box(a);
        long vol = volume(b);
        if (vol > 131072) throw new IllegalArgumentException("Region too large: " + vol + " blocks (max 131072). Split it.");
        Map<String, Integer> pal = new LinkedHashMap<>();
        int sx = b[3] - b[0] + 1, sy = b[4] - b[1] + 1, sz = b[5] - b[2] + 1;
        int[] data = new int[(int) vol];
        int i = 0, nonAir = 0;
        BlockPos.MutableBlockPos mp = new BlockPos.MutableBlockPos();
        for (int y = b[1]; y <= b[4]; y++)
            for (int z = b[2]; z <= b[5]; z++)
                for (int x = b[0]; x <= b[3]; x++) {
                    mp.setPos(x, y, z);
                    IBlockState st = w.getBlockState(mp);
                    if (st.getBlock() != Blocks.AIR) nonAir++;
                    String k = BlockSpec.str(st);
                    Integer id = pal.get(k);
                    if (id == null) {
                        id = pal.size();
                        pal.put(k, id);
                    }
                    data[i++] = id;
                }
        JsonObject o = new JsonObject();
        o.add("origin", J.ints(b[0], b[1], b[2]));
        o.add("size", J.ints(sx, sy, sz));
        o.addProperty("non_air", nonAir);
        String format = J.s(a, "format", "layers");
        List<String> keys = new ArrayList<>(pal.keySet());
        if ("layers".equals(format) && keys.size() <= Voxels.CHARS.length()) {
            JsonObject palette = new JsonObject();
            char[] map = new char[keys.size()];
            int next = 0;
            for (int k = 0; k < keys.size(); k++) {
                if (keys.get(k).equals("minecraft:air")) {
                    map[k] = '.';
                } else {
                    map[k] = Voxels.CHARS.charAt(next++);
                    palette.addProperty(String.valueOf(map[k]), keys.get(k));
                }
            }
            JsonArray layers = new JsonArray();
            i = 0;
            for (int y = 0; y < sy; y++) {
                JsonArray rows = new JsonArray();
                for (int z = 0; z < sz; z++) {
                    StringBuilder sb = new StringBuilder(sx);
                    for (int x = 0; x < sx; x++) sb.append(map[data[i++]]);
                    rows.add(new JsonPrimitive(sb.toString()));
                }
                layers.add(rows);
            }
            o.addProperty("format", "layers[y][z] string, char index = x, '.' = air");
            o.add("palette", palette);
            o.add("layers", layers);
        } else {
            StringBuilder sb = new StringBuilder();
            int k = 0;
            while (k < data.length) {
                int v = data[k], run = 1;
                while (k + run < data.length && data[k + run] == v) run++;
                if (sb.length() > 0) sb.append(',');
                sb.append(v);
                if (run > 1) sb.append('*').append(run);
                k += run;
            }
            o.addProperty("format", "rle: palette index[*count], order y then z then x (x fastest)");
            o.add("palette", J.strs(keys));
            o.addProperty("data", sb.toString());
        }
        return o;
    }

    static JsonElement setBlocks(JsonObject a) throws Exception {
        WorldServer w = Ctx.world(a);
        JsonArray blocks = J.arr(a, "blocks");
        if (blocks == null) throw new IllegalArgumentException("blocks must be an array");
        checkLimit(blocks.size());
        int ox = 0, oy = 0, oz = 0;
        if (J.has(a, "origin")) {
            int[] o = J.vec3(a.get("origin"), "origin");
            ox = o[0];
            oy = o[1];
            oz = o[2];
        }
        int flags = J.b(a, "updates", false) ? 3 : 2;
        UndoLog.Op op = UndoLog.begin("set_blocks", w);
        int n = 0;
        try {
            for (JsonElement e : blocks) {
                JsonObject b = e.getAsJsonObject();
                BlockPos p = new BlockPos(ox + J.ireq(b, "x"), oy + J.ireq(b, "y"), oz + J.ireq(b, "z"));
                IBlockState st = BlockSpec.parse(J.sreq(b, "block"));
                op.capture(w, p);
                w.setBlockState(p, st, flags);
                if (J.has(b, "nbt")) applyNbt(w, p, J.sreq(b, "nbt"), true);
                n++;
            }
        } finally {
            UndoLog.commit(op);
        }
        JsonObject o = new JsonObject();
        o.addProperty("changed", n);
        return o;
    }

    static JsonElement fill(JsonObject a) {
        WorldServer w = Ctx.world(a);
        int[] b = box(a);
        checkLimit(volume(b));
        IBlockState st = BlockSpec.parse(J.sreq(a, "block"));
        IBlockState air = Blocks.AIR.getDefaultState();
        String mode = J.s(a, "mode", "replace");
        String only = J.s(a, "only_replace", null);
        IBlockState onlySt = only == null ? null : BlockSpec.parse(only);
        boolean onlyExact = only != null && only.contains("[") || (only != null && only.split(":").length == 3);
        int flags = J.b(a, "updates", false) ? 3 : 2;
        UndoLog.Op op = UndoLog.begin("fill " + mode, w);
        int n = 0;
        BlockPos.MutableBlockPos mp = new BlockPos.MutableBlockPos();
        try {
            for (int y = b[1]; y <= b[4]; y++)
                for (int z = b[2]; z <= b[5]; z++)
                    for (int x = b[0]; x <= b[3]; x++) {
                        boolean edgeX = x == b[0] || x == b[3];
                        boolean edgeY = y == b[1] || y == b[4];
                        boolean edgeZ = z == b[2] || z == b[5];
                        boolean shell = edgeX || edgeY || edgeZ;
                        IBlockState target;
                        switch (mode) {
                            case "hollow":
                                target = shell ? st : air;
                                break;
                            case "outline":
                                if (!shell) continue;
                                target = st;
                                break;
                            case "walls":
                                if (!(edgeX || edgeZ)) continue;
                                target = st;
                                break;
                            case "floor_ceiling":
                                if (!edgeY) continue;
                                target = st;
                                break;
                            case "keep":
                            case "replace":
                                target = st;
                                break;
                            default:
                                throw new IllegalArgumentException("Unknown mode " + mode);
                        }
                        mp.setPos(x, y, z);
                        IBlockState cur = w.getBlockState(mp);
                        if ("keep".equals(mode) && !w.isAirBlock(mp)) continue;
                        if (onlySt != null) {
                            if (onlyExact ? cur != onlySt : cur.getBlock() != onlySt.getBlock()) continue;
                        }
                        if (cur == target) continue;
                        op.capture(w, mp);
                        w.setBlockState(mp, target, flags);
                        n++;
                    }
        } finally {
            UndoLog.commit(op);
        }
        JsonObject o = new JsonObject();
        o.addProperty("changed", n);
        return o;
    }

    static JsonElement buildVoxels(JsonObject a) throws Exception {
        WorldServer w = Ctx.world(a);
        int[] o = J.vec3(a.get("origin"), "origin");
        Voxels.Parsed<IBlockState> v = Voxels.parse(J.obj(a, "voxels"), e -> BlockSpec.parse(e.getAsString()));
        checkLimit((long) v.width * v.depth * v.height);
        int rot = ((J.i(a, "rotate", 0) % 360) + 360) % 360;
        final Rotation rotation = rot == 90 ? Rotation.CLOCKWISE_90 : rot == 180 ? Rotation.CLOCKWISE_180
                : rot == 270 ? Rotation.COUNTERCLOCKWISE_90 : Rotation.NONE;
        final int W = v.width, D = v.depth;
        final int flags = J.b(a, "updates", false) ? 3 : 2;
        final UndoLog.Op op = UndoLog.begin("build_voxels", w);
        final Map<IBlockState, IBlockState> rotated = new HashMap<>();
        final int[] changed = {0};
        int placed;
        try {
            placed = Voxels.each(v, (x, y, z, st) -> {
                int rx, rz;
                switch (rotation) {
                    case CLOCKWISE_90:
                        rx = D - 1 - z;
                        rz = x;
                        break;
                    case CLOCKWISE_180:
                        rx = W - 1 - x;
                        rz = D - 1 - z;
                        break;
                    case COUNTERCLOCKWISE_90:
                        rx = z;
                        rz = W - 1 - x;
                        break;
                    default:
                        rx = x;
                        rz = z;
                }
                IBlockState s2 = st;
                if (rotation != Rotation.NONE) {
                    s2 = rotated.get(st);
                    if (s2 == null) {
                        s2 = st.withRotation(rotation);
                        rotated.put(st, s2);
                    }
                }
                BlockPos p = new BlockPos(o[0] + rx, o[1] + y, o[2] + rz);
                if (w.getBlockState(p) == s2) return;
                op.capture(w, p);
                w.setBlockState(p, s2, flags);
                changed[0]++;
            });
        } finally {
            UndoLog.commit(op);
        }
        JsonObject r = new JsonObject();
        r.addProperty("voxels", placed);
        r.addProperty("changed", changed[0]);
        int sx = rot == 90 || rot == 270 ? D : W, sz = rot == 90 || rot == 270 ? W : D;
        r.add("from", J.ints(o[0], o[1], o[2]));
        r.add("to", J.ints(o[0] + sx - 1, o[1] + v.height - 1, o[2] + sz - 1));
        return r;
    }

    static JsonElement heightmap(JsonObject a) {
        WorldServer w = Ctx.world(a);
        JsonArray f = J.arr(a, "from"), t = J.arr(a, "to");
        if (f == null || t == null || f.size() < 2 || t.size() < 2) throw new IllegalArgumentException("from/to must be [x,z]");
        int x1 = Math.min(f.get(0).getAsInt(), t.get(0).getAsInt()), x2 = Math.max(f.get(0).getAsInt(), t.get(0).getAsInt());
        int z1 = Math.min(f.get(1).getAsInt(), t.get(1).getAsInt()), z2 = Math.max(f.get(1).getAsInt(), t.get(1).getAsInt());
        if ((long) (x2 - x1 + 1) * (z2 - z1 + 1) > 65536) throw new IllegalArgumentException("Area too large (max 256x256)");
        boolean withBlocks = J.b(a, "with_blocks", false);
        Map<String, Character> pal = new LinkedHashMap<>();
        JsonArray rows = new JsonArray(), brows = new JsonArray();
        for (int z = z1; z <= z2; z++) {
            StringBuilder sb = new StringBuilder(), bb = new StringBuilder();
            for (int x = x1; x <= x2; x++) {
                BlockPos top = w.getTopSolidOrLiquidBlock(new BlockPos(x, 0, z)).down();
                if (sb.length() > 0) sb.append(' ');
                sb.append(top.getY());
                if (withBlocks) {
                    String k = BlockSpec.str(w.getBlockState(top));
                    Character c = pal.get(k);
                    if (c == null) {
                        c = pal.size() < Voxels.CHARS.length() ? Voxels.CHARS.charAt(pal.size()) : '?';
                        pal.put(k, c);
                    }
                    bb.append(c);
                }
            }
            rows.add(new JsonPrimitive(sb.toString()));
            if (withBlocks) brows.add(new JsonPrimitive(bb.toString()));
        }
        JsonObject o = new JsonObject();
        o.add("from", J.ints(x1, z1));
        o.add("to", J.ints(x2, z2));
        o.addProperty("format", "rows[z - from.z] = space separated surface y for x = from.x .. to.x");
        o.add("rows", rows);
        if (withBlocks) {
            JsonObject p = new JsonObject();
            for (Map.Entry<String, Character> e : pal.entrySet()) p.addProperty(String.valueOf(e.getValue()), e.getKey());
            o.add("top_block_palette", p);
            o.add("top_blocks", brows);
        }
        return o;
    }

    static JsonElement getBlockNbt(JsonObject a) {
        WorldServer w = Ctx.world(a);
        BlockPos p = new BlockPos(J.ireq(a, "x"), J.ireq(a, "y"), J.ireq(a, "z"));
        JsonObject o = new JsonObject();
        o.addProperty("block", BlockSpec.str(w.getBlockState(p)));
        TileEntity te = w.getTileEntity(p);
        if (te != null) {
            String s = te.writeToNBT(new NBTTagCompound()).toString();
            if (s.length() > 400000) s = s.substring(0, 400000) + "...(truncated)";
            o.addProperty("nbt", s);
        }
        return o;
    }

    static JsonElement setBlockNbt(JsonObject a) throws Exception {
        WorldServer w = Ctx.world(a);
        BlockPos p = new BlockPos(J.ireq(a, "x"), J.ireq(a, "y"), J.ireq(a, "z"));
        UndoLog.Op op = UndoLog.begin("set_block_nbt", w);
        op.capture(w, p);
        try {
            applyNbt(w, p, J.sreq(a, "snbt"), J.b(a, "merge", true));
        } finally {
            UndoLog.commit(op);
        }
        return getBlockNbt(a);
    }

    static void applyNbt(WorldServer w, BlockPos p, String snbt, boolean merge) throws Exception {
        TileEntity te = w.getTileEntity(p);
        if (te == null) throw new IllegalArgumentException("Block at " + p + " has no tile entity");
        NBTTagCompound in = JsonToNBT.getTagFromJson(snbt);
        NBTTagCompound tag = merge ? te.writeToNBT(new NBTTagCompound()) : new NBTTagCompound();
        if (!merge) {
            NBTTagCompound old = te.writeToNBT(new NBTTagCompound());
            tag.setString("id", old.getString("id"));
        }
        tag.merge(in);
        tag.setInteger("x", p.getX());
        tag.setInteger("y", p.getY());
        tag.setInteger("z", p.getZ());
        te.readFromNBT(tag);
        te.markDirty();
        IBlockState st = w.getBlockState(p);
        w.notifyBlockUpdate(p, st, st, 3);
    }
}
