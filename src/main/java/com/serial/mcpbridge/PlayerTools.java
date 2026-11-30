package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import net.minecraft.entity.Entity;
import net.minecraft.entity.player.EntityPlayer;
import net.minecraft.entity.player.EntityPlayerMP;
import net.minecraft.inventory.EntityEquipmentSlot;
import net.minecraft.item.ItemStack;
import net.minecraft.network.play.server.SPacketTitle;
import net.minecraft.potion.Potion;
import net.minecraft.potion.PotionEffect;
import net.minecraft.server.MinecraftServer;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.text.TextComponentString;
import net.minecraft.util.text.TextFormatting;
import net.minecraft.world.GameType;
import net.minecraft.world.World;
import net.minecraft.world.WorldServer;
import net.minecraftforge.common.DimensionManager;
import net.minecraftforge.common.util.ITeleporter;

import java.util.List;
import java.util.UUID;

/** Players: details, inventory, state, teleporting and talking to them. */
public final class PlayerTools {
    private PlayerTools() {}

    private static final String PLAYER = "'player':{'type':'string','description':'Player name. Default: first online player.'}";
    private static final String[] ARMOR = {"feet", "legs", "chest", "head"};

    public static void register(ToolRegistry r) {
        r.add("get_player", "Everything about one player: position, look target, gamemode, health, food, xp, potion effects, held item and full inventory (slot 0-8 hotbar, 9-35 main).",
                "{'type':'object','properties':{" + PLAYER + ",'inventory':{'type':'boolean','description':'include inventory, default true'}}}", PlayerTools::get);
        r.add("set_player", "Change a player: gamemode, health, food, xp level, flying, potion effects, hotbar slot, spawn point. Only the given fields change.",
                "{'type':'object','properties':{" + PLAYER + ",'gamemode':{'type':'string','enum':['survival','creative','adventure','spectator']},"
                        + "'health':{'type':'number'},'food':{'type':'integer','description':'0-20'},'xp_level':{'type':'integer'},'fly':{'type':'boolean','description':'allow and start/stop flying'},"
                        + "'clear_effects':{'type':'boolean'},'effects':{'type':'array','description':'potion effects to add','items':{'type':'object','properties':{'id':{'type':'string','description':'e.g. minecraft:night_vision'},'seconds':{'type':'number','description':'default 60'},'level':{'type':'integer','description':'1 = level I (default)'},'particles':{'type':'boolean','description':'default false'}},'required':['id']}},"
                        + "'selected_slot':{'type':'integer','description':'hotbar slot 0-8'},'spawn_point':" + CoreTools.VEC + "}}", PlayerTools::set);
        r.add("give_item", "Put items into a player inventory. Without slot the item is added to free space (overflow drops at their feet); with slot (0-35, mainhand, offhand, head, chest, legs, feet) that slot is replaced. clear=true empties the inventory first.",
                "{'type':'object','properties':{" + PLAYER + ",'item':" + Util.ITEM + ",'items':{'type':'array','items':" + Util.ITEM + "},'clear':{'type':'boolean'}}}", PlayerTools::give);
        r.add("teleport", "Move a player or any entity. target: player name or entity uuid (default first player). to: position (decimals allowed, whole numbers = block centre) - omit to only turn. "
                        + "look_at: point to face, or give yaw/pitch (yaw 0 = south, pitch positive = down). dimension moves across dimensions.",
                "{'type':'object','properties':{'target':{'type':'string'},'to':" + CoreTools.VEC + ",'look_at':" + CoreTools.VEC
                        + ",'yaw':{'type':'number'},'pitch':{'type':'number'},'dimension':{'type':'integer','description':'destination dimension, default: stay'}}}", PlayerTools::teleport);
        r.add("message", "Talk to players: chat line (default), big title, subtitle or actionbar text. player omitted = everyone. Use it to answer chat seen in get_events.",
                "{'type':'object','properties':{'text':{'type':'string'}," + PLAYER.replace("Default: first online player.", "Default: all players.")
                        + ",'kind':{'type':'string','enum':['chat','title','subtitle','actionbar']},'color':{'type':'string','description':'e.g. gold, red, aqua, green'},'prefix':{'type':'boolean','description':'chat only: show the [MCP] sender prefix, default true'}},'required':['text']}", PlayerTools::message);
        r.readOnly("get_player");
    }

    static EntityPlayerMP player(JsonObject a) {
        if (J.has(a, "player")) return Ctx.player(J.sreq(a, "player"));
        List<EntityPlayerMP> ps = Ctx.srv().getPlayerList().getPlayers();
        if (ps.isEmpty()) throw new IllegalStateException("No player is online.");
        return ps.get(0);
    }

    static JsonElement get(JsonObject a) {
        EntityPlayerMP p = player(a);
        JsonObject j = CoreTools.playerInfo(p);
        j.addProperty("health", J.r2(p.getHealth()));
        j.addProperty("max_health", J.r2(p.getMaxHealth()));
        j.addProperty("food", p.getFoodStats().getFoodLevel());
        j.addProperty("armor", p.getTotalArmorValue());
        j.addProperty("xp_level", p.experienceLevel);
        j.addProperty("flying", p.capabilities.isFlying);
        j.addProperty("on_ground", p.onGround);
        j.addProperty("selected_slot", p.inventory.currentItem);
        if (p.getRidingEntity() != null) j.addProperty("riding", p.getRidingEntity().getName());
        JsonArray fx = new JsonArray();
        for (PotionEffect e : p.getActivePotionEffects()) {
            JsonObject o = new JsonObject();
            o.addProperty("id", String.valueOf(e.getPotion().getRegistryName()));
            o.addProperty("level", e.getAmplifier() + 1);
            o.addProperty("seconds", e.getDuration() / 20);
            fx.add(o);
        }
        j.add("effects", fx);
        if (!p.getHeldItemMainhand().isEmpty()) j.add("held", Util.stackJson(p.getHeldItemMainhand()));
        if (J.b(a, "inventory", true)) {
            JsonArray inv = new JsonArray();
            for (int i = 0; i < p.inventory.mainInventory.size(); i++) slot(inv, i, null, p.inventory.mainInventory.get(i));
            for (int i = 0; i < 4; i++) slot(inv, -1, ARMOR[i], p.inventory.armorInventory.get(i));
            slot(inv, -1, "offhand", p.inventory.offHandInventory.get(0));
            j.add("inventory", inv);
        }
        return j;
    }

    private static void slot(JsonArray inv, int idx, String name, ItemStack s) {
        if (s.isEmpty()) return;
        JsonObject o = Util.stackJson(s);
        if (name != null) o.addProperty("slot", name);
        else o.addProperty("slot", idx);
        inv.add(o);
    }

    static JsonElement set(JsonObject a) {
        EntityPlayerMP p = player(a);
        if (J.has(a, "gamemode")) {
            String g = J.sreq(a, "gamemode").toLowerCase();
            GameType type = null;
            for (GameType t : GameType.values()) if (t != GameType.NOT_SET && (t.getName().equals(g) || t.getName().startsWith(g))) type = t;
            if (type == null) throw new IllegalArgumentException("Unknown gamemode " + g + " (survival, creative, adventure, spectator)");
            p.setGameType(type);
        }
        if (J.has(a, "health")) p.setHealth((float) Math.max(0, Math.min(p.getMaxHealth(), J.d(a, "health", 20))));
        if (J.has(a, "food")) p.getFoodStats().setFoodLevel(Math.max(0, Math.min(20, J.i(a, "food", 20))));
        if (J.has(a, "xp_level")) p.addExperienceLevel(J.i(a, "xp_level", 0) - p.experienceLevel);
        if (J.has(a, "fly")) {
            boolean f = J.b(a, "fly", true);
            if (f) p.capabilities.allowFlying = true;
            p.capabilities.isFlying = f;
            p.sendPlayerAbilities();
        }
        if (J.b(a, "clear_effects", false)) p.clearActivePotions();
        JsonArray fx = J.arr(a, "effects");
        if (fx != null) {
            for (JsonElement e : fx) {
                JsonObject o = e.getAsJsonObject();
                String id = J.sreq(o, "id");
                Potion pot = Potion.getPotionFromResourceLocation(id);
                if (pot == null) throw new IllegalArgumentException("Unknown potion effect '" + id + "'. Look ids up with search_registry kind=potion.");
                int ticks = (int) Math.min(Integer.MAX_VALUE / 2, J.d(o, "seconds", 60) * 20);
                p.addPotionEffect(new PotionEffect(pot, ticks, Math.max(0, J.i(o, "level", 1) - 1), false, J.b(o, "particles", false)));
            }
        }
        if (J.has(a, "selected_slot")) {
            int s = J.i(a, "selected_slot", 0);
            if (s < 0 || s > 8) throw new IllegalArgumentException("selected_slot must be 0-8");
            p.inventory.currentItem = s;
            p.connection.sendPacket(new net.minecraft.network.play.server.SPacketHeldItemChange(s));
        }
        if (J.has(a, "spawn_point")) {
            int[] v = J.vec3(a.get("spawn_point"), "spawn_point");
            p.setSpawnPoint(new BlockPos(v[0], v[1], v[2]), true);
        }
        JsonObject inv = new JsonObject();
        inv.addProperty("inventory", false);
        inv.addProperty("player", p.getName());
        return get(inv);
    }

    static JsonElement give(JsonObject a) throws Exception {
        EntityPlayerMP p = player(a);
        List<JsonElement> specs = Util.list(a, "items", "item");
        boolean clear = J.b(a, "clear", false);
        if (specs.isEmpty() && !clear) throw new IllegalArgumentException("Give item or items (or clear=true).");
        if (clear) p.inventory.clear();
        int given = 0, dropped = 0;
        for (JsonElement spec : specs) {
            ItemStack s = Util.stack(spec);
            JsonElement slot = spec.isJsonObject() && J.has(spec.getAsJsonObject(), "slot") ? spec.getAsJsonObject().get("slot") : null;
            if (slot != null) {
                s.setCount(Math.min(s.getCount(), s.getMaxStackSize()));
                String sn = slot.getAsString().toLowerCase();
                EntityEquipmentSlot eq = null;
                for (EntityEquipmentSlot q : EntityEquipmentSlot.values()) if (q.getName().equals(sn)) eq = q;
                if (eq != null) {
                    p.setItemStackToSlot(eq, s);
                } else {
                    int i;
                    try {
                        i = Integer.parseInt(sn);
                    } catch (NumberFormatException e) {
                        throw new IllegalArgumentException("Unknown slot '" + sn + "'. Use 0-35, mainhand, offhand, head, chest, legs or feet.");
                    }
                    if (i < 0 || i >= p.inventory.mainInventory.size()) throw new IllegalArgumentException("Slot " + i + " out of range 0-35");
                    p.inventory.mainInventory.set(i, s);
                }
                given += s.getCount();
                continue;
            }
            int left = s.getCount();
            if (left > 64 * 36) throw new IllegalArgumentException("count " + left + " is more than an inventory holds");
            while (left > 0) {
                ItemStack part = s.copy();
                part.setCount(Math.min(left, s.getMaxStackSize()));
                left -= part.getCount();
                int n = part.getCount();
                if (!p.inventory.addItemStackToInventory(part) || !part.isEmpty()) {
                    dropped += part.getCount();
                    given += n - part.getCount();
                    if (!part.isEmpty()) p.dropItem(part, false);
                } else {
                    given += n;
                }
            }
        }
        p.inventoryContainer.detectAndSendChanges();
        JsonObject o = new JsonObject();
        o.addProperty("player", p.getName());
        o.addProperty("given", given);
        if (dropped > 0) o.addProperty("dropped_inventory_full", dropped);
        return o;
    }

    static JsonElement teleport(JsonObject a) {
        MinecraftServer srv = Ctx.srv();
        Entity e;
        if (J.has(a, "target")) {
            String t = J.sreq(a, "target");
            e = srv.getPlayerList().getPlayerByUsername(t);
            if (e == null) {
                try {
                    e = srv.getEntityFromUuid(UUID.fromString(t));
                } catch (IllegalArgumentException ignored) {
                }
            }
            if (e == null) throw new IllegalArgumentException("No online player or entity uuid '" + t + "'. get_entities lists uuids.");
        } else {
            e = player(a);
        }
        double x = e.posX, y = e.posY, z = e.posZ;
        if (J.has(a, "to")) {
            double[] d = Util.dvec(a.get("to"), "to");
            x = d[0];
            y = d[1];
            z = d[2];
        }
        float yaw = (float) J.d(a, "yaw", e.rotationYaw);
        float pitch = (float) J.d(a, "pitch", e.rotationPitch);
        if (J.has(a, "look_at")) {
            double[] t = Util.dvec(a.get("look_at"), "look_at");
            double dx = t[0] - x, dy = t[1] + 0.5 - (y + e.getEyeHeight()), dz = t[2] - z;
            yaw = (float) (MathHelper.atan2(dz, dx) * 180 / Math.PI) - 90f;
            pitch = (float) -(MathHelper.atan2(dy, Math.sqrt(dx * dx + dz * dz)) * 180 / Math.PI);
        }
        pitch = MathHelper.clamp(pitch, -90f, 90f);
        int dim = J.i(a, "dimension", e.dimension);
        if (dim != e.dimension) {
            if (!DimensionManager.isDimensionRegistered(dim)) throw new IllegalArgumentException("Unknown dimension " + dim);
            final double fx = x, fy = y, fz = z;
            final float fyaw = yaw, fpitch = pitch;
            ITeleporter tp = new ITeleporter() {
                @Override
                public void placeEntity(World world, Entity entity, float oldYaw) {
                    entity.setLocationAndAngles(fx, fy, fz, fyaw, fpitch);
                }
            };
            if (e instanceof EntityPlayerMP) {
                srv.getPlayerList().transferPlayerToDimension((EntityPlayerMP) e, dim, tp);
            } else {
                Entity moved = e.changeDimension(dim, tp);
                if (moved == null) throw new IllegalStateException("The entity refused to change dimension.");
                e = moved;
            }
        }
        if (e.isRiding()) e.dismountRidingEntity();
        if (e instanceof EntityPlayerMP) {
            ((EntityPlayerMP) e).connection.setPlayerLocation(x, y, z, yaw, pitch);
        } else {
            e.setLocationAndAngles(x, y, z, yaw, pitch);
            e.setRotationYawHead(yaw);
        }
        JsonObject o = new JsonObject();
        o.addProperty("target", e.getName());
        o.addProperty("dimension", e.dimension);
        o.add("pos", Util.darr(x, y, z));
        o.addProperty("yaw", J.r2(yaw));
        o.addProperty("pitch", J.r2(pitch));
        return o;
    }

    static JsonElement message(JsonObject a) {
        MinecraftServer srv = Ctx.srv();
        String kind = J.s(a, "kind", "chat").toLowerCase();
        String text = J.sreq(a, "text");
        TextComponentString c = new TextComponentString(kind.equals("chat") && J.b(a, "prefix", true) ? "[MCP] " + text : text);
        if (J.has(a, "color")) {
            TextFormatting f = TextFormatting.getValueByName(J.sreq(a, "color"));
            if (f == null || !f.isColor()) throw new IllegalArgumentException("Unknown color. Use black, dark_blue, dark_green, dark_aqua, dark_red, dark_purple, gold, gray, dark_gray, blue, green, aqua, red, light_purple, yellow or white.");
            c.getStyle().setColor(f);
        }
        List<EntityPlayerMP> to = J.has(a, "player")
                ? java.util.Collections.singletonList(Ctx.player(J.sreq(a, "player"))) : srv.getPlayerList().getPlayers();
        SPacketTitle.Type type = null;
        switch (kind) {
            case "chat":
                break;
            case "title":
                type = SPacketTitle.Type.TITLE;
                break;
            case "subtitle":
                type = SPacketTitle.Type.SUBTITLE;
                break;
            case "actionbar":
                type = SPacketTitle.Type.ACTIONBAR;
                break;
            default:
                throw new IllegalArgumentException("Unknown kind " + kind + " (chat, title, subtitle, actionbar)");
        }
        for (EntityPlayerMP p : to) {
            if (type == null) {
                p.sendMessage(c);
            } else {
                // a subtitle only shows together with a title
                if (type == SPacketTitle.Type.SUBTITLE) p.connection.sendPacket(new SPacketTitle(SPacketTitle.Type.TITLE, new TextComponentString("")));
                p.connection.sendPacket(new SPacketTitle(type, c));
            }
        }
        JsonObject o = new JsonObject();
        o.addProperty("sent_to", to.size());
        return o;
    }
}
