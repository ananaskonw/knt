package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import net.minecraft.entity.EntityLivingBase;
import net.minecraft.entity.player.EntityPlayer;
import net.minecraft.util.math.BlockPos;
import net.minecraftforge.common.util.FakePlayer;
import net.minecraftforge.event.ServerChatEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.world.BlockEvent;
import net.minecraftforge.fml.common.eventhandler.SubscribeEvent;
import net.minecraftforge.fml.common.gameevent.PlayerEvent;

import java.util.ArrayDeque;
import java.util.Deque;
import java.util.Set;

/** Ring buffer of things players did, so an agent can follow what happens in the game by polling get_events. */
public final class EventLog {
    private static final int MAX = 1000;
    private static final Deque<JsonObject> BUF = new ArrayDeque<>();
    private static long seq = 0;

    static synchronized void clear() {
        BUF.clear();
        EventLog.class.notifyAll();
    }

    static synchronized long lastId() {
        return seq;
    }

    private static synchronized void push(String type, JsonObject o) {
        JsonObject e = new JsonObject();
        e.addProperty("id", ++seq);
        e.addProperty("type", type);
        e.addProperty("time", System.currentTimeMillis());
        for (java.util.Map.Entry<String, com.google.gson.JsonElement> en : o.entrySet()) e.add(en.getKey(), en.getValue());
        BUF.addLast(e);
        while (BUF.size() > MAX) BUF.removeFirst();
        EventLog.class.notifyAll();
    }

    private static JsonArray collect(long after, Set<String> types, int limit) {
        JsonArray a = new JsonArray();
        for (JsonObject e : BUF) {
            if (e.get("id").getAsLong() <= after) continue;
            if (types != null && !types.contains(e.get("type").getAsString())) continue;
            if (a.size() >= limit) break;
            a.add(e);
        }
        return a;
    }

    /** Returns events with id > after; blocks up to waitMs until at least one matches. */
    static synchronized JsonArray since(long after, Set<String> types, int limit, long waitMs) throws InterruptedException {
        long end = System.currentTimeMillis() + waitMs;
        JsonArray a = collect(after, types, limit);
        while (a.size() == 0) {
            long left = end - System.currentTimeMillis();
            if (left <= 0) break;
            EventLog.class.wait(left);
            a = collect(after, types, limit);
        }
        return a;
    }

    private static JsonObject who(EntityPlayer p) {
        JsonObject o = new JsonObject();
        o.addProperty("player", p.getName());
        return o;
    }

    private static void at(JsonObject o, BlockPos p, int dim) {
        o.add("pos", J.ints(p.getX(), p.getY(), p.getZ()));
        o.addProperty("dimension", dim);
    }

    @SubscribeEvent
    public void chat(ServerChatEvent e) {
        JsonObject o = who(e.getPlayer());
        o.addProperty("message", e.getMessage());
        push("chat", o);
    }

    @SubscribeEvent
    public void join(PlayerEvent.PlayerLoggedInEvent e) {
        push("join", who(e.player));
    }

    @SubscribeEvent
    public void leave(PlayerEvent.PlayerLoggedOutEvent e) {
        push("leave", who(e.player));
    }

    @SubscribeEvent
    public void dimension(PlayerEvent.PlayerChangedDimensionEvent e) {
        JsonObject o = who(e.player);
        o.addProperty("from", e.fromDim);
        o.addProperty("to", e.toDim);
        push("dimension", o);
    }

    @SubscribeEvent
    public void respawn(PlayerEvent.PlayerRespawnEvent e) {
        push("respawn", who(e.player));
    }

    @SubscribeEvent
    public void death(LivingDeathEvent e) {
        EntityLivingBase l = e.getEntityLiving();
        if (l.world.isRemote) return;
        // every mob death would flood the buffer; players and named entities are the interesting ones
        if (!(l instanceof EntityPlayer) && !l.hasCustomName()) return;
        JsonObject o = new JsonObject();
        o.addProperty(l instanceof EntityPlayer ? "player" : "entity", l.getName());
        o.addProperty("cause", e.getSource().getDamageType());
        if (e.getSource().getTrueSource() != null) o.addProperty("killer", e.getSource().getTrueSource().getName());
        at(o, new BlockPos(l), l.dimension);
        push("death", o);
    }

    @SubscribeEvent
    public void breakBlock(BlockEvent.BreakEvent e) {
        EntityPlayer p = e.getPlayer();
        if (p == null || p instanceof FakePlayer || e.getWorld().isRemote) return;
        JsonObject o = who(p);
        o.addProperty("block", BlockSpec.str(e.getState()));
        at(o, e.getPos(), p.dimension);
        push("block_break", o);
    }

    @SubscribeEvent
    public void placeBlock(BlockEvent.PlaceEvent e) {
        EntityPlayer p = e.getPlayer();
        if (p == null || p instanceof FakePlayer || e.getWorld().isRemote) return;
        JsonObject o = who(p);
        o.addProperty("block", BlockSpec.str(e.getPlacedBlock()));
        at(o, e.getPos(), p.dimension);
        push("block_place", o);
    }
}
