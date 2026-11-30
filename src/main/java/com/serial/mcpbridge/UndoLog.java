package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import net.minecraft.block.state.IBlockState;
import net.minecraft.nbt.NBTTagCompound;
import net.minecraft.tileentity.TileEntity;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;
import net.minecraft.world.WorldServer;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Set;

/** Remembers old blocks (with tile entity NBT) so AI edits can be reverted. */
final class UndoLog {
    private static final int MAX_OPS = 50;
    private static final long MAX_ENTRIES = 6_000_000L;
    private static final Deque<Op> STACK = new ArrayDeque<>();

    private UndoLog() {}

    static final class Op {
        final String label;
        final int dim;
        final long time = System.currentTimeMillis();
        final List<BlockPos> pos = new ArrayList<>();
        final List<IBlockState> states = new ArrayList<>();
        final List<NBTTagCompound> nbt = new ArrayList<>();
        private Set<BlockPos> seen = new HashSet<>();

        Op(String label, int dim) {
            this.label = label;
            this.dim = dim;
        }

        void capture(World w, BlockPos p) {
            BlockPos ip = p.toImmutable();
            if (!seen.add(ip)) return;
            pos.add(ip);
            states.add(w.getBlockState(ip));
            TileEntity te = w.getTileEntity(ip);
            nbt.add(te == null ? null : te.writeToNBT(new NBTTagCompound()));
        }
    }

    static Op begin(String label, World w) {
        return new Op(label, w.provider.getDimension());
    }

    static synchronized void commit(Op op) {
        op.seen = null;
        if (op.pos.isEmpty()) return;
        STACK.push(op);
        long total = 0;
        for (Op o : STACK) total += o.pos.size();
        while (STACK.size() > MAX_OPS || (total > MAX_ENTRIES && STACK.size() > 1)) {
            Op removed = STACK.removeLast();
            total -= removed.pos.size();
        }
    }

    static synchronized void clear() {
        STACK.clear();
    }

    static synchronized JsonObject history() {
        JsonArray a = new JsonArray();
        Iterator<Op> it = STACK.iterator();
        while (it.hasNext()) {
            Op o = it.next();
            JsonObject j = new JsonObject();
            j.addProperty("label", o.label);
            j.addProperty("dimension", o.dim);
            j.addProperty("blocks", o.pos.size());
            j.addProperty("seconds_ago", (System.currentTimeMillis() - o.time) / 1000);
            a.add(j);
        }
        JsonObject r = new JsonObject();
        r.add("history", a);
        return r;
    }

    static synchronized JsonObject undo(int steps) {
        JsonArray done = new JsonArray();
        for (int s = 0; s < steps && !STACK.isEmpty(); s++) {
            Op op = STACK.pop();
            WorldServer w = Ctx.srv().getWorld(op.dim);
            for (int i = op.pos.size() - 1; i >= 0; i--) {
                BlockPos p = op.pos.get(i);
                IBlockState st = op.states.get(i);
                NBTTagCompound tag = op.nbt.get(i);
                w.setBlockState(p, st, 2);
                if (tag != null) {
                    TileEntity te = w.getTileEntity(p);
                    if (te == null) {
                        te = TileEntity.create(w, tag);
                        if (te != null) w.setTileEntity(p, te);
                    } else {
                        te.readFromNBT(tag);
                    }
                    if (te != null) te.markDirty();
                    w.notifyBlockUpdate(p, st, st, 3);
                }
            }
            JsonObject j = new JsonObject();
            j.addProperty("undone", op.label);
            j.addProperty("blocks", op.pos.size());
            done.add(j);
        }
        JsonObject r = new JsonObject();
        r.add("undone", done);
        r.addProperty("remaining_history", STACK.size());
        return r;
    }
}
