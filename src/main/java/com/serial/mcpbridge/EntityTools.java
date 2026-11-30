package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityList;
import net.minecraft.entity.EntityLiving;
import net.minecraft.entity.EntityLivingBase;
import net.minecraft.entity.player.EntityPlayer;
import net.minecraft.nbt.JsonToNBT;
import net.minecraft.nbt.NBTTagCompound;
import net.minecraft.util.ResourceLocation;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.WorldServer;
import net.minecraft.world.chunk.storage.AnvilChunkLoader;

import java.util.UUID;

/** Spawning and editing single entities (listing and removing live in WorldTools). */
public final class EntityTools {
    private EntityTools() {}

    public static void register(ToolRegistry r) {
        r.add("spawn_entity", "Spawn entities: id (minecraft:zombie, minecraft:armor_stand, modded ids - see search_registry kind=entity) at pos. "
                        + "Optional SNBT, custom name, no_ai (stands still), yaw, count (max 100). Returns the uuids for get_entity / set_entity_nbt / teleport / remove_entities.",
                "{'type':'object','properties':{'id':{'type':'string'},'pos':" + CoreTools.VEC + ",'nbt':{'type':'string','description':'SNBT, e.g. {IsBaby:1b}'},'name':{'type':'string'},"
                        + "'no_ai':{'type':'boolean'},'yaw':{'type':'number'},'count':{'type':'integer'}," + CoreTools.DIM + "},'required':['id','pos']}", EntityTools::spawn);
        r.add("get_entity", "Details of one entity by uuid (from get_entities / spawn_entity): type, position, health, equipment and full NBT.",
                "{'type':'object','properties':{'uuid':{'type':'string'},'nbt':{'type':'boolean','description':'include NBT, default true'}},'required':['uuid']}", EntityTools::get);
        r.add("set_entity_nbt", "Merge SNBT into an entity (like /entitydata), e.g. {NoAI:1b,CustomName:\"Bob\",Invulnerable:1b}. Not for players (use set_player). Not undoable.",
                "{'type':'object','properties':{'uuid':{'type':'string'},'snbt':{'type':'string'}},'required':['uuid','snbt']}", EntityTools::setNbt);
        r.readOnly("get_entity");
    }

    static Entity byUuid(String s) {
        UUID id;
        try {
            id = UUID.fromString(s.trim());
        } catch (IllegalArgumentException e) {
            throw new IllegalArgumentException("'" + s + "' is not a uuid. get_entities lists entity uuids.");
        }
        Entity e = Ctx.srv().getEntityFromUuid(id);
        if (e == null) throw new IllegalArgumentException("No loaded entity with uuid " + s + " (it may be dead or in an unloaded chunk).");
        return e;
    }

    static JsonObject info(Entity e) {
        JsonObject o = new JsonObject();
        ResourceLocation k = EntityList.getKey(e);
        o.addProperty("id", e instanceof EntityPlayer ? "player" : k == null ? e.getClass().getSimpleName().toLowerCase() : k.toString());
        o.addProperty("name", e.getName());
        o.addProperty("uuid", e.getUniqueID().toString());
        o.addProperty("dimension", e.dimension);
        o.add("pos", Util.darr(e.posX, e.posY, e.posZ));
        o.addProperty("yaw", J.r2(e.rotationYaw));
        o.addProperty("pitch", J.r2(e.rotationPitch));
        return o;
    }

    static JsonElement spawn(JsonObject a) throws Exception {
        WorldServer w = Ctx.world(a);
        String id = J.sreq(a, "id").trim();
        double[] p = Util.dvec(a.get("pos"), "pos");
        int count = Math.max(1, Math.min(100, J.i(a, "count", 1)));
        NBTTagCompound extra = J.has(a, "nbt") ? JsonToNBT.getTagFromJson(J.sreq(a, "nbt")) : null;
        ResourceLocation key = new ResourceLocation(id);
        if (!EntityList.isRegistered(key))
            throw new IllegalArgumentException("Unknown entity id '" + id + "'. Look ids up with search_registry kind=entity.");
        JsonArray out = new JsonArray();
        for (int i = 0; i < count; i++) {
            NBTTagCompound tag = extra == null ? new NBTTagCompound() : extra.copy();
            tag.setString("id", key.toString());
            Entity e = AnvilChunkLoader.readWorldEntityPos(tag, w, p[0], p[1], p[2], true);
            if (e == null) throw new IllegalStateException("Could not spawn " + id + " at " + p[0] + " " + p[1] + " " + p[2] + " (bad NBT, or the chunk refused it).");
            float yaw = (float) J.d(a, "yaw", e.rotationYaw);
            e.setLocationAndAngles(p[0], p[1], p[2], yaw, e.rotationPitch);
            // same as /summon: mobs without explicit NBT get their natural equipment and variants
            if (extra == null && e instanceof EntityLiving) ((EntityLiving) e).onInitialSpawn(w.getDifficultyForLocation(new BlockPos(e)), null);
            if (e instanceof EntityLivingBase) {
                e.setRotationYawHead(yaw);
                ((EntityLivingBase) e).renderYawOffset = yaw;
            }
            if (J.has(a, "name")) {
                e.setCustomNameTag(J.sreq(a, "name"));
                e.setAlwaysRenderNameTag(true);
            }
            if (J.b(a, "no_ai", false) && e instanceof EntityLiving) ((EntityLiving) e).setNoAI(true);
            out.add(e.getUniqueID().toString());
        }
        JsonObject o = new JsonObject();
        o.addProperty("spawned", out.size());
        o.add("uuids", out);
        return o;
    }

    static JsonElement get(JsonObject a) {
        Entity e = byUuid(J.sreq(a, "uuid"));
        JsonObject o = info(e);
        o.addProperty("alive", e.isEntityAlive());
        o.addProperty("on_ground", e.onGround);
        if (e.hasCustomName()) o.addProperty("custom_name", e.getCustomNameTag());
        if (e.getRidingEntity() != null) o.addProperty("riding", e.getRidingEntity().getUniqueID().toString());
        if (e instanceof EntityLivingBase) {
            EntityLivingBase l = (EntityLivingBase) e;
            o.addProperty("health", J.r2(l.getHealth()));
            o.addProperty("max_health", J.r2(l.getMaxHealth()));
            if (!l.getHeldItemMainhand().isEmpty()) o.add("held", Util.stackJson(l.getHeldItemMainhand()));
        }
        if (J.b(a, "nbt", true)) o.addProperty("nbt", Util.cut(e.writeToNBT(new NBTTagCompound()).toString(), 100000));
        return o;
    }

    static JsonElement setNbt(JsonObject a) throws Exception {
        Entity e = byUuid(J.sreq(a, "uuid"));
        if (e instanceof EntityPlayer) throw new IllegalArgumentException("Player NBT cannot be edited. Use set_player / give_item / teleport.");
        NBTTagCompound in = JsonToNBT.getTagFromJson(J.sreq(a, "snbt"));
        UUID id = e.getUniqueID();
        NBTTagCompound cur = e.writeToNBT(new NBTTagCompound());
        NBTTagCompound before = cur.copy();
        cur.merge(in);
        JsonObject o = info(e);
        if (cur.equals(before)) {
            o.addProperty("changed", false);
            return o;
        }
        e.readFromNBT(cur);
        e.setUniqueId(id);
        o = info(e);
        o.addProperty("changed", true);
        return o;
    }
}
