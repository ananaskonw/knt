package com.serial.mcpbridge;

import net.minecraft.entity.player.EntityPlayerMP;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.RayTraceResult;
import net.minecraft.util.math.Vec3d;

import java.util.List;

/**
 * Position words accepted wherever a tool takes [x,y,z]:
 * player, @Name, look, look@Name, spawn, "x y z" / "x,y,z" where each part may be ~ or ~n (relative to the first player).
 */
final class Pos {
    static final double REACH = 128;

    private Pos() {}

    static int[] parse(String s, String what) {
        String t = s.trim();
        String low = t.toLowerCase();
        if (low.equals("player") || low.equals("here")) return block(anyPlayer(what));
        if (t.startsWith("@")) return block(Ctx.player(t.substring(1)));
        if (low.equals("look")) return look(anyPlayer(what), what);
        if (low.startsWith("look@")) return look(Ctx.player(t.substring(5)), what);
        if (low.equals("spawn")) {
            BlockPos p = Ctx.srv().getWorld(Ctx.defaultDim()).getSpawnPoint();
            return new int[]{p.getX(), p.getY(), p.getZ()};
        }
        String[] parts = t.split("[,\\s]+");
        if (parts.length != 3)
            throw new IllegalArgumentException(what + ": cannot read position '" + s + "'. Use [x,y,z], player, @Name, look, look@Name, spawn or '~ ~1 ~'.");
        int[] base = null;
        int[] out = new int[3];
        for (int i = 0; i < 3; i++) {
            String p = parts[i];
            try {
                if (p.startsWith("~")) {
                    if (base == null) base = block(anyPlayer(what));
                    out[i] = base[i] + (p.length() == 1 ? 0 : MathHelper.floor(Double.parseDouble(p.substring(1))));
                } else {
                    out[i] = MathHelper.floor(Double.parseDouble(p));
                }
            } catch (NumberFormatException e) {
                throw new IllegalArgumentException(what + ": '" + p + "' in '" + s + "' is not a number or ~offset");
            }
        }
        return out;
    }

    private static EntityPlayerMP anyPlayer(String what) {
        List<EntityPlayerMP> ps = Ctx.srv().getPlayerList().getPlayers();
        if (ps.isEmpty()) throw new IllegalArgumentException(what + ": no player is online, give absolute [x,y,z] coordinates");
        return ps.get(0);
    }

    static int[] block(EntityPlayerMP p) {
        return new int[]{MathHelper.floor(p.posX), MathHelper.floor(p.posY), MathHelper.floor(p.posZ)};
    }

    static RayTraceResult lookTrace(EntityPlayerMP p) {
        Vec3d eye = p.getPositionEyes(1f);
        Vec3d dir = p.getLook(1f);
        RayTraceResult rt = p.world.rayTraceBlocks(eye, eye.add(dir.scale(REACH)), false, true, false);
        return rt != null && rt.typeOfHit == RayTraceResult.Type.BLOCK ? rt : null;
    }

    private static int[] look(EntityPlayerMP p, String what) {
        RayTraceResult rt = lookTrace(p);
        if (rt == null)
            throw new IllegalArgumentException(what + ": " + p.getName() + " is not looking at a block within " + (int) REACH + " blocks");
        BlockPos b = rt.getBlockPos();
        return new int[]{b.getX(), b.getY(), b.getZ()};
    }
}
