package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;
import mchorse.blockbuster.recording.actions.Action;
import mchorse.blockbuster.recording.actions.ActionRegistry;
import mchorse.blockbuster.recording.actions.InteractBlockAction;
import mchorse.blockbuster.recording.actions.ItemUseBlockAction;
import mchorse.blockbuster.recording.actions.MorphAction;
import mchorse.blockbuster.recording.data.Record;
import net.minecraft.inventory.EntityEquipmentSlot;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.nbt.CompressedStreamTools;
import net.minecraft.nbt.JsonToNBT;
import net.minecraft.nbt.NBTTagCompound;
import net.minecraft.util.EnumFacing;
import net.minecraft.util.math.BlockPos;

import java.io.ByteArrayOutputStream;
import java.io.DataOutputStream;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.UUID;

/** Blockbuster actions: creation from registry name + NBT (and shorthands), listing, documentation, spatial transforms. */
final class BbActionUtil {
    private BbActionUtil() {}

    /** name -> {NBT keys, what it does, required NBT keys (csv), example NBT, example shorthand (single quoted JSON) or empty}. */
    private static final Map<String, String[]> DOCS = new LinkedHashMap<>();

    static {
        doc("chat", "Message (string)", "The actor says the message in chat: broadcast to all players with the chat prefix of the Blockbuster config.",
                "Message", "{Message:\"Hello there\"}", "{'type':'chat','message':'Hello there'}");
        doc("swipe", "none", "Swings the main hand (punch / use animation).", "", "{}", "{'type':'swipe'}");
        doc("drop", "Data (compound: item stack NBT)", "Throws the item stack from the eyes in the look direction.",
                "Data", "{Data:{id:\"minecraft:diamond\",Count:1b,Damage:0s}}", "{'type':'drop','item':'minecraft:diamond','count':1}");
        doc("equip", "Slot (byte: 0 mainhand, 1 feet, 2 legs, 3 chest, 4 head, 5 offhand), Data (compound item stack NBT, absent = empty the slot), HotbarSlot (byte, optional, player actors)",
                "Puts an item into a hand or armor slot (or empties it). This is how an actor draws a sword, puts on a helmet or holds a torch.",
                "Slot", "{Slot:0b,Data:{id:\"minecraft:diamond_sword\",Count:1b,Damage:0s}}", "{'type':'equip','slot':'mainhand','item':'minecraft:diamond_sword'}");
        doc("shoot_arrow", "Charge (byte: bow draw time in ticks, 20 = full power)", "Shoots an arrow in the look direction of the frame (yaw / pitch). Give the actor a bow with equip first.",
                "", "{Charge:20b}", "{'type':'shoot_arrow','charge':20}");
        doc("place_block", "X, Y, Z (int), Block (string: block registry name), Meta (byte: block metadata)", "Places the block at the position with the place sound. Changes the world for real.",
                "X,Y,Z,Block", "{X:10,Y:64,Z:-3,Block:\"minecraft:planks\",Meta:0b}", "{'type':'place_block','pos':[10,64,-3],'block':'minecraft:planks','meta':0}");
        doc("mounting", "Mounting (boolean: true mount, false dismount), Most + Least (long: UUID of the entity; when missing or not found the entity the actor looks at within 5 blocks is used)",
                "Mounts or dismounts an entity (horse, boat, minecart).", "", "{Mounting:1b}", "{'type':'mounting','mount':true}");
        doc("interact_block", "X, Y, Z (int)", "Right-clicks the block: opens doors, trapdoors and gates, presses buttons, flips levers.",
                "X,Y,Z", "{X:10,Y:64,Z:-3}", "{'type':'interact_block','pos':[10,64,-3]}");
        doc("break_block", "X, Y, Z (int), Drop (boolean: drop the items)", "Destroys the block with particles and sound. Changes the world for real.",
                "X,Y,Z", "{X:10,Y:64,Z:-3,Drop:0b}", "{'type':'break_block','pos':[10,64,-3],'drop':false}");
        doc("morph", "Morph (compound: Metamorph morph NBT; absent = remove the morph)", "Changes the look of the actor from this tick on: another model, skin, pose or an animated transition. "
                        + "Pose blended over 10 ticks: {Morph:{Name:\"blockbuster.fred\",Pose:\"sitting\",Animation:{Animates:1b,Duration:10}}}.",
                "", "{Morph:{Name:\"blockbuster.fred\",Skin:\"blockbuster:textures/entity/actor.png\"}}", "{'type':'morph','morph':'{Name:\\\"blockbuster.fred\\\",Pose:\\\"sitting\\\"}'}");
        doc("attack", "Damage (float, default 2)", "Hits the entity the actor looks at within 5 blocks for this damage. Combine with swipe for the arm swing.",
                "", "{Damage:4.0f}", "{'type':'attack','damage':4}");
        doc("damage", "Damage (float)", "The actor itself takes this damage (hurt animation, red flash; 200 kills it).",
                "Damage", "{Damage:1.0f}", "{'type':'damage','damage':1}");
        doc("morph_action", "none", "Triggers the action of the current morph (the ability of a mob morph, for example a creeper explosion or a ghast fireball).", "", "{}", "{'type':'morph_action'}");
        doc("command", "Command (string)", "Runs a server command with the actor as sender, at the actor position: ~ ~ ~ and @p are relative to the actor. "
                        + "Good for sounds, particles, summon, setblock, title.",
                "Command", "{Command:\"/playsound minecraft:entity.generic.explode master @a ~ ~ ~ 2 1\"}", "{'type':'command','command':'/particle explode ~ ~1 ~ 0.3 0.3 0.3 0.05 30'}");
        doc("break_animation", "X, Y, Z (int), Progress (int: 0..9 crack stage, -1 removes the cracks)", "Shows block breaking cracks on a block without breaking it.",
                "X,Y,Z", "{X:10,Y:64,Z:-3,Progress:5}", "{'type':'break_animation','pos':[10,64,-3],'progress':5}");
        doc("use_item", "Hand (byte: 0 main hand, 1 off hand)", "Right-clicks with the held item in the air (throw a snowball or ender pearl, start eating, raise a shield).",
                "", "{Hand:0b}", "{'type':'use_item','hand':'main'}");
        doc("use_item_block", "Hand (byte), PosX, PosY, PosZ (int), Facing (byte: 0 down, 1 up, 2 north, 3 south, 4 west, 5 east), HitX, HitY, HitZ (float 0..1 inside the block face)",
                "Right-clicks a block with the held item (place the held block, flint and steel, bone meal, bucket). Blockbuster saves HitX into HitY and HitZ as well, so keep the three equal.",
                "PosX,PosY,PosZ", "{Hand:0b,PosX:10,PosY:64,PosZ:-3,Facing:1b,HitX:0.5f,HitY:0.5f,HitZ:0.5f}", "{'type':'use_item_block','pos':[10,64,-3],'facing':'up','hand':'main'}");
        doc("use_gun", "Stack (compound: item stack NBT of a Blockbuster gun)", "Fires the Blockbuster gun item in the look direction.",
                "Stack", "{Stack:{id:\"blockbuster:gun\",Count:1b,Damage:0s}}", "{'type':'use_gun','item':'blockbuster:gun'}");
        doc("hotbar_change", "Slot (int: inventory slot 0..8), ItemStack (compound item stack NBT)", "Sets an inventory slot. Only works on player actors (fake player replays); normal actors ignore it, use equip.",
                "", "{Slot:0,ItemStack:{id:\"minecraft:bow\",Count:1b,Damage:0s}}", "{'type':'hotbar_change','slot':0,'item':'minecraft:bow'}");
        doc("interact_entity", "Hand (byte: 0 main hand, 1 off hand)", "Right-clicks the entity the actor looks at within 5 blocks (trade, feed, saddle, shear).",
                "", "{Hand:0b}", "{'type':'interact_entity','hand':'main'}");
        doc("close_container", "none", "Closes the container a player actor has open.", "", "{}", "{'type':'close_container'}");
    }

    private static void doc(String name, String keys, String does, String required, String nbt, String shorthand) {
        DOCS.put(name, new String[]{keys, does, required, nbt, shorthand});
    }

    static final String SHORTHANDS = "interact = interact_block, swing = swipe, use = use_item";

    private static String alias(String type) {
        switch (type) {
            case "interact": return "interact_block";
            case "swing": return "swipe";
            case "use": return "use_item";
            default: return type;
        }
    }

    // ------------------------------------------------------------------ action <-> data

    static String typeOf(Action a) {
        String n = ActionRegistry.NAME_TO_CLASS.inverse().get(a.getClass());
        return n == null ? a.getClass().getSimpleName() : n;
    }

    static NBTTagCompound nbt(Action a) {
        NBTTagCompound tag = new NBTTagCompound();
        a.toNBT(tag);
        if (a instanceof ItemUseBlockAction) {
            // toNBT writes hitX into all three keys
            ItemUseBlockAction u = (ItemUseBlockAction) a;
            tag.setFloat("HitY", u.hitY);
            tag.setFloat("HitZ", u.hitZ);
        }
        return tag;
    }

    static Action copy(Action a) {
        try {
            Action b = a.getClass().newInstance();
            b.fromNBT(nbt(a));
            return b;
        } catch (Exception e) {
            throw new IllegalStateException("Cannot copy action " + typeOf(a) + ": " + e);
        }
    }

    static List<Action> copy(List<Action> list) {
        if (list == null || list.isEmpty()) return null;
        List<Action> out = new ArrayList<>(list.size());
        for (Action a : list) out.add(copy(a));
        return out;
    }

    static JsonObject toJson(int tick, int index, Action a) {
        JsonObject o = new JsonObject();
        o.addProperty("t", tick);
        if (index >= 0) o.addProperty("i", index);
        o.addProperty("type", typeOf(a));
        o.addProperty("nbt", nbt(a).toString());
        return o;
    }

    static NBTTagCompound snbt(JsonElement e, String what) {
        if (e == null || e.isJsonNull()) return new NBTTagCompound();
        String s = e.isJsonPrimitive() ? e.getAsString().trim() : e.toString();
        if (s.isEmpty()) return new NBTTagCompound();
        try {
            return JsonToNBT.getTagFromJson(s);
        } catch (Exception ex) {
            throw new IllegalArgumentException(what + " is not valid SNBT (example {Key:1b,Text:\"abc\"}): " + ex.getMessage());
        }
    }

    /** Item stack NBT from SNBT ({id:..,Count:..}) or from a plain item id with optional count / meta. */
    static NBTTagCompound item(JsonObject o, String key) {
        JsonElement e = o.get(key);
        String s = e.isJsonPrimitive() ? e.getAsString().trim() : e.toString();
        if (s.startsWith("{")) {
            NBTTagCompound tag = snbt(new JsonPrimitive(s), key);
            if (!tag.hasKey("id")) throw new IllegalArgumentException(key + " SNBT needs an id, for example {id:\"minecraft:stick\",Count:1b}");
            if (!tag.hasKey("Count")) tag.setByte("Count", (byte) 1);
            if (new ItemStack(tag).isEmpty()) throw new IllegalArgumentException(key + ": unknown item or empty stack " + s);
            return tag;
        }
        Item it = Item.getByNameOrId(s);
        if (it == null) throw new IllegalArgumentException("Unknown item " + s + " (use a registry name like minecraft:diamond_sword or item SNBT)");
        return new ItemStack(it, Math.max(1, J.i(o, "count", 1)), J.i(o, "meta", 0)).writeToNBT(new NBTTagCompound());
    }

    private static boolean filled(JsonObject o, String key) {
        if (!J.has(o, key)) return false;
        JsonElement e = o.get(key);
        return !e.isJsonPrimitive() || !e.getAsString().trim().isEmpty();
    }

    private static byte hand(JsonObject o) {
        JsonElement e = o.get("hand");
        if (e.isJsonPrimitive() && e.getAsJsonPrimitive().isNumber()) return (byte) (e.getAsInt() == 0 ? 0 : 1);
        String s = e.getAsString().toLowerCase();
        if (s.startsWith("main")) return 0;
        if (s.startsWith("off")) return 1;
        throw new IllegalArgumentException("hand must be main or off");
    }

    /** Copies the friendly keys of an action spec into the NBT the action class reads. */
    private static void shorthand(String type, JsonObject o, NBTTagCompound tag) {
        Class<? extends Action> cls = ActionRegistry.NAME_TO_CLASS.get(type);
        boolean usesBlock = ItemUseBlockAction.class.isAssignableFrom(cls);
        if (J.has(o, "pos")) {
            JsonArray p = J.arr(o, "pos");
            if (p == null || p.size() != 3) throw new IllegalArgumentException("pos must be [x,y,z] (block position)");
            int x = (int) Math.floor(p.get(0).getAsDouble()), y = (int) Math.floor(p.get(1).getAsDouble()), z = (int) Math.floor(p.get(2).getAsDouble());
            if (usesBlock) {
                tag.setInteger("PosX", x);
                tag.setInteger("PosY", y);
                tag.setInteger("PosZ", z);
            } else if (InteractBlockAction.class.isAssignableFrom(cls)) {
                tag.setInteger("X", x);
                tag.setInteger("Y", y);
                tag.setInteger("Z", z);
            } else {
                throw new IllegalArgumentException("Action " + type + " has no block position");
            }
        }
        if (J.has(o, "hand")) tag.setByte("Hand", hand(o));
        switch (type) {
            case "chat":
                if (J.has(o, "message")) tag.setString("Message", J.s(o, "message", ""));
                break;
            case "command":
                if (J.has(o, "command")) tag.setString("Command", J.s(o, "command", ""));
                break;
            case "morph":
                if (filled(o, "morph")) tag.setTag("Morph", snbt(o.get("morph"), "morph"));
                // a bare morph ({Name:..}) given as nbt
                else if (!tag.hasKey("Morph") && tag.hasKey("Name")) {
                    NBTTagCompound morph = tag.copy();
                    for (String k : new ArrayList<>(tag.getKeySet())) tag.removeTag(k);
                    tag.setTag("Morph", morph);
                }
                break;
            case "equip":
                if (J.has(o, "slot")) {
                    JsonElement s = o.get("slot");
                    if (s.isJsonPrimitive() && s.getAsJsonPrimitive().isNumber()) tag.setByte("Slot", s.getAsByte());
                    else tag.setByte("Slot", (byte) EntityEquipmentSlot.fromString(s.getAsString().toLowerCase()).getSlotIndex());
                }
                if (filled(o, "item")) tag.setTag("Data", item(o, "item"));
                if (J.has(o, "hotbar")) tag.setByte("HotbarSlot", (byte) J.i(o, "hotbar", 0));
                break;
            case "drop":
                if (filled(o, "item")) tag.setTag("Data", item(o, "item"));
                break;
            case "use_gun":
                if (filled(o, "item")) tag.setTag("Stack", item(o, "item"));
                break;
            case "hotbar_change":
                if (J.has(o, "slot")) tag.setInteger("Slot", J.i(o, "slot", 0));
                if (filled(o, "item")) tag.setTag("ItemStack", item(o, "item"));
                break;
            case "attack":
            case "damage":
                if (J.has(o, "damage")) tag.setFloat("Damage", (float) J.d(o, "damage", 0));
                break;
            case "shoot_arrow":
                if (J.has(o, "charge")) tag.setByte("Charge", (byte) Math.max(0, Math.min(127, J.i(o, "charge", 20))));
                break;
            case "place_block":
                if (J.has(o, "block")) tag.setString("Block", J.s(o, "block", ""));
                if (J.has(o, "meta")) tag.setByte("Meta", (byte) J.i(o, "meta", 0));
                break;
            case "break_block":
                if (J.has(o, "drop")) tag.setBoolean("Drop", J.b(o, "drop", false));
                break;
            case "break_animation":
                if (J.has(o, "progress")) tag.setInteger("Progress", J.i(o, "progress", 0));
                break;
            case "mounting":
                if (J.has(o, "mount")) tag.setBoolean("Mounting", J.b(o, "mount", true));
                if (J.has(o, "uuid")) {
                    UUID id = UUID.fromString(J.s(o, "uuid", ""));
                    tag.setLong("Most", id.getMostSignificantBits());
                    tag.setLong("Least", id.getLeastSignificantBits());
                }
                break;
            case "use_item_block":
                if (J.has(o, "facing")) {
                    EnumFacing f = EnumFacing.byName(J.s(o, "facing", ""));
                    if (f == null) throw new IllegalArgumentException("facing must be down, up, north, south, west or east");
                    tag.setByte("Facing", (byte) f.ordinal());
                }
                if (J.has(o, "hit")) {
                    JsonArray h = J.arr(o, "hit");
                    if (h == null || h.size() != 3) throw new IllegalArgumentException("hit must be [x,y,z], each 0..1");
                    tag.setFloat("HitX", h.get(0).getAsFloat());
                    tag.setFloat("HitY", h.get(1).getAsFloat());
                    tag.setFloat("HitZ", h.get(2).getAsFloat());
                }
                break;
            default:
                break;
        }
    }

    static String registered() {
        List<String> names = new ArrayList<>(ActionRegistry.NAME_TO_CLASS.keySet());
        Collections.sort(names);
        return String.join(", ", names);
    }

    /** Action from {type, nbt?: SNBT, shorthand keys...}. type is a registry name (or an alias). */
    static Action fromJson(JsonObject o) {
        String type = alias(J.sreq(o, "type").trim());
        if (!ActionRegistry.NAME_TO_CLASS.containsKey(type))
            throw new IllegalArgumentException("Unknown action type " + type + ". Registered: " + registered() + " (details: bb_action_types)");
        NBTTagCompound tag = snbt(o.get("nbt"), "nbt of action " + type);
        try {
            shorthand(type, o, tag);
        } catch (IllegalArgumentException e) {
            throw new IllegalArgumentException("Action " + type + ": " + e.getMessage());
        }
        return build(type, tag);
    }

    static Action build(String type, NBTTagCompound tag) {
        String[] d = DOCS.get(type);
        if (d != null && !d[2].isEmpty()) {
            for (String k : d[2].split(",")) {
                if (!tag.hasKey(k)) throw new IllegalArgumentException("Action " + type + " needs NBT key " + k + ". Keys: " + d[0] + ". Example nbt: " + d[3]);
            }
        }
        Action a;
        try {
            a = ActionRegistry.fromName(type);
            a.fromNBT(tag);
            if (a instanceof ItemUseBlockAction) {
                ItemUseBlockAction u = (ItemUseBlockAction) a;
                if (u.pos == null || u.facing == null) throw new IllegalArgumentException("position or facing missing");
            }
            // proves the action can be saved (a missing compound would break the whole recording file)
            CompressedStreamTools.write(nbt(a), new DataOutputStream(new ByteArrayOutputStream()));
        } catch (Exception e) {
            throw new IllegalArgumentException("Bad NBT for action " + type + " (" + e + ")" + (d == null ? "" : ". Keys: " + d[0] + ". Example nbt: " + d[3]));
        }
        if (a instanceof MorphAction && ((MorphAction) a).morph == null && !tag.getCompoundTag("Morph").hasNoTags())
            throw new IllegalArgumentException("Action morph: Metamorph does not know the morph " + tag.getCompoundTag("Morph") + " (check Name; an empty nbt removes the morph)");
        return a;
    }

    static List<Action> at(Record r, int tick, boolean create) {
        List<Action> l = r.actions.get(tick);
        if (l == null && create) {
            l = new ArrayList<>();
            r.actions.set(tick, l);
        }
        return l;
    }

    /** Adds action specs [{t, type, ...}] to a record. base = tick number of frame 0 in the specs. */
    static int addAll(Record r, JsonArray specs, int base, String what) {
        int n = 0;
        if (specs == null) return 0;
        for (int k = 0; k < specs.size(); k++) {
            if (!specs.get(k).isJsonObject()) throw new IllegalArgumentException(what + "[" + k + "] must be an object {t, type, nbt}");
            JsonObject o = specs.get(k).getAsJsonObject();
            if (!J.has(o, "t") && !J.has(o, "tick")) throw new IllegalArgumentException(what + "[" + k + "]: t (tick) is required");
            int t = J.i(o, "t", J.i(o, "tick", 0)) - base;
            if (t < 0 || t >= r.frames.size())
                throw new IllegalArgumentException(what + "[" + k + "]: tick " + (t + base) + " is outside the frames (" + base + ".." + (base + r.frames.size() - 1) + ")");
            Action a;
            try {
                a = fromJson(o);
            } catch (IllegalArgumentException e) {
                throw new IllegalArgumentException(what + "[" + k + "]: " + e.getMessage());
            }
            int index = J.i(o, "i", -1);
            List<Action> l = at(r, t, true);
            if (index >= 0 && index < l.size()) l.add(index, a);
            else l.add(a);
            n++;
        }
        return n;
    }

    static int count(Record r) {
        int n = 0;
        for (List<Action> l : r.actions) if (l != null) n += l.size();
        return n;
    }

    static JsonObject countByType(Record r) {
        Map<String, Integer> m = new TreeMap<>();
        for (List<Action> l : r.actions) if (l != null) for (Action a : l) m.merge(typeOf(a), 1, Integer::sum);
        JsonObject o = new JsonObject();
        for (Map.Entry<String, Integer> e : m.entrySet()) o.addProperty(e.getKey(), e.getValue());
        return o;
    }

    // ------------------------------------------------------------------ spatial transform

    /** Horizontal affine map (rotation or mirror plus translation) with a vertical offset. */
    static final class Xform {
        double m00 = 1, m01 = 0, m10 = 0, m11 = 1, tx, ty, tz;
        float yawAdd;
        boolean mirror;
        float mirrorYaw;
        /** quarter turns of the rotation when it is a multiple of 90 degrees, else -1 */
        int quarter = 0;
        char mirrorAxis = 0;

        static Xform translate(double dx, double dy, double dz) {
            Xform x = new Xform();
            x.tx = dx;
            x.ty = dy;
            x.tz = dz;
            return x;
        }

        /** Rotation by angle degrees in the direction of growing yaw (south to west) around a vertical axis through (px, pz). */
        static Xform rotate(double angle, double px, double pz) {
            Xform x = new Xform();
            double q = angle / 90.0;
            double cos, sin;
            if (Math.abs(q - Math.rint(q)) < 1e-9) {
                int k = (int) (((long) Math.rint(q) % 4 + 4) % 4);
                cos = k == 0 ? 1 : k == 2 ? -1 : 0;
                sin = k == 1 ? 1 : k == 3 ? -1 : 0;
                x.quarter = k;
            } else {
                cos = Math.cos(Math.toRadians(angle));
                sin = Math.sin(Math.toRadians(angle));
                x.quarter = -1;
            }
            x.m00 = cos;
            x.m01 = -sin;
            x.m10 = sin;
            x.m11 = cos;
            x.tx = px - (cos * px - sin * pz);
            x.tz = pz - (sin * px + cos * pz);
            x.yawAdd = (float) angle;
            return x;
        }

        /** Mirror across the plane x = at (axis x) or z = at (axis z). */
        static Xform mirror(char axis, double at) {
            Xform x = new Xform();
            x.mirror = true;
            x.mirrorAxis = axis;
            if (axis == 'x') {
                x.m00 = -1;
                x.tx = 2 * at;
                x.mirrorYaw = 0;
            } else {
                x.m11 = -1;
                x.tz = 2 * at;
                x.mirrorYaw = 180;
            }
            return x;
        }

        Xform then(double dx, double dy, double dz) {
            tx += dx;
            ty += dy;
            tz += dz;
            return this;
        }

        double x(double x, double z) { return m00 * x + m01 * z + tx; }
        double z(double x, double z) { return m10 * x + m11 * z + tz; }
        double vx(double x, double z) { return m00 * x + m01 * z; }
        double vz(double x, double z) { return m10 * x + m11 * z; }
        float yaw(float yaw) { return mirror ? mirrorYaw - yaw : yaw + yawAdd; }

        BlockPos block(BlockPos p) {
            double cx = p.getX() + 0.5, cz = p.getZ() + 0.5;
            return new BlockPos(Math.floor(x(cx, cz)), Math.floor(p.getY() + ty + 0.5), Math.floor(z(cx, cz)));
        }
    }

    /** Moves the block position an action carries. Returns true when the action has one. */
    static boolean transform(Action a, Xform xf) {
        if (a instanceof InteractBlockAction) {
            InteractBlockAction b = (InteractBlockAction) a;
            b.pos = xf.block(b.pos);
            return true;
        }
        if (a instanceof ItemUseBlockAction) {
            ItemUseBlockAction u = (ItemUseBlockAction) a;
            u.pos = xf.block(u.pos);
            double hx = u.hitX - 0.5, hz = u.hitZ - 0.5;
            u.hitX = (float) Math.max(0, Math.min(1, xf.vx(hx, hz) + 0.5));
            u.hitZ = (float) Math.max(0, Math.min(1, xf.vz(hx, hz) + 0.5));
            if (u.facing.getAxis().isHorizontal()) {
                if (xf.mirror) {
                    if ((xf.mirrorAxis == 'x') == (u.facing.getAxis() == EnumFacing.Axis.X)) u.facing = u.facing.getOpposite();
                } else {
                    for (int k = 0; k < xf.quarter; k++) u.facing = u.facing.rotateY();
                }
            }
            return true;
        }
        return false;
    }

    static int transform(Record r, int from, int to, Xform xf) {
        int n = 0;
        for (int t = Math.max(0, from); t <= to && t < r.actions.size(); t++) {
            List<Action> l = r.actions.get(t);
            if (l != null) for (Action a : l) if (transform(a, xf)) n++;
        }
        return n;
    }

    // ------------------------------------------------------------------ tools

    static JsonElement types(JsonObject a) throws Exception {
        String only = J.s(a, "type", "");
        if (!only.isEmpty()) only = alias(only);
        Map<Integer, String> byId = new TreeMap<>();
        for (Map.Entry<String, Class<? extends Action>> e : ActionRegistry.NAME_TO_CLASS.entrySet()) {
            Byte id = ActionRegistry.NAME_TO_ID.get(e.getKey());
            byId.put(id == null ? 1000 + byId.size() : id.intValue(), e.getKey());
        }
        JsonArray out = new JsonArray();
        for (String name : byId.values()) {
            if (!only.isEmpty() && !only.equals(name)) continue;
            JsonObject o = new JsonObject();
            o.addProperty("type", name);
            String[] d = DOCS.get(name);
            if (d != null) {
                o.addProperty("does", d[1]);
                o.addProperty("nbt_keys", d[0]);
                if (!d[2].isEmpty()) o.addProperty("required", d[2]);
                o.addProperty("example_nbt", d[3]);
                if (!d[4].isEmpty()) o.add("example_shorthand", J.schema(d[4]));
            } else {
                // registered by another mod or a newer Blockbuster: show what a fresh instance saves
                o.addProperty("does", "Not documented by MCP Bridge (class " + ActionRegistry.NAME_TO_CLASS.get(name).getName() + ").");
                try {
                    o.addProperty("default_nbt", nbt(ActionRegistry.fromName(name)).toString());
                } catch (Throwable t) {
                    o.addProperty("default_nbt", "unknown (" + t + ")");
                }
            }
            out.add(o);
        }
        if (out.size() == 0) throw new IllegalArgumentException("Unknown action type " + only + ". Registered: " + registered());
        JsonObject res = new JsonObject();
        res.addProperty("count", out.size());
        res.add("types", out);
        res.addProperty("usage", "An action is {t: tick, type, nbt: SNBT string} or the shorthand keys shown in example_shorthand (plus t). "
                + "Aliases: " + SHORTHANDS + ". Item values are a registry name (with optional count, meta) or item SNBT. "
                + "Actions run on the server at their tick while the recording plays; add them with bb_record_actions, bb_record_frames or the actions of a bb_record_create waypoint.");
        return res;
    }

    static JsonElement recordActions(JsonObject a) throws Exception {
        String name = J.sreq(a, "name");
        String op = J.s(a, "op", "list");
        Record src = BbRecordTools.load(name);
        int last = src.frames.size() - 1;
        if (last < 0) throw new IllegalStateException("Recording " + name + " has no frames");
        String type = J.s(a, "type", "");
        if (!type.isEmpty()) type = alias(type);
        boolean single = J.has(a, "tick");
        int from = single ? BbRecordEdit.tick(a, "tick", 0, last) : BbRecordEdit.tick(a, "from", 0, last);
        int to = single ? from : BbRecordEdit.tick(a, "to", last, last);
        if (to < from) throw new IllegalArgumentException("to (" + to + ") is before from (" + from + ")");
        JsonObject res = new JsonObject();
        res.addProperty("name", name);

        if (op.equals("list")) {
            int limit = Math.max(1, J.i(a, "limit", 200));
            JsonArray list = new JsonArray();
            int total = 0;
            for (int t = from; t <= to && t < src.actions.size(); t++) {
                List<Action> l = src.actions.get(t);
                if (l == null) continue;
                for (int i = 0; i < l.size(); i++) {
                    if (!type.isEmpty() && !type.equals(typeOf(l.get(i)))) continue;
                    total++;
                    if (list.size() < limit) list.add(toJson(t, i, l.get(i)));
                }
            }
            res.addProperty("length_ticks", src.frames.size());
            res.addProperty("total", total);
            res.add("actions", list);
            if (total > list.size()) res.addProperty("truncated", "showing " + list.size() + " of " + total + "; narrow from / to / type or raise limit");
            return res;
        }

        Record r = BbRecordEdit.copy(src, name);
        switch (op) {
            case "add": {
                JsonArray specs = J.arr(a, "actions");
                if (specs == null && J.obj(a, "action") != null) {
                    specs = new JsonArray();
                    specs.add(J.obj(a, "action"));
                }
                if (specs == null || specs.size() == 0) throw new IllegalArgumentException("add needs actions: [{t, type, nbt}] (types: bb_action_types)");
                if (single) {
                    // tick on the call is the default for specs without their own t
                    JsonArray filled = new JsonArray();
                    for (JsonElement e : specs) {
                        if (e.isJsonObject() && !J.has(e.getAsJsonObject(), "t") && !J.has(e.getAsJsonObject(), "tick")) {
                            JsonObject c = J.P.parse(e.toString()).getAsJsonObject();
                            c.addProperty("t", from);
                            if (J.has(a, "index")) c.addProperty("i", J.i(a, "index", -1));
                            filled.add(c);
                        } else {
                            filled.add(e);
                        }
                    }
                    specs = filled;
                }
                res.addProperty("added", addAll(r, specs, 0, "actions"));
                break;
            }
            case "remove": {
                if (!single) throw new IllegalArgumentException("remove needs tick (and index for one action; see op=list). To remove a range use op=clear with from / to.");
                List<Action> l = r.actions.get(from);
                int size = l == null ? 0 : l.size();
                int removed = 0;
                if (J.has(a, "index")) {
                    int i = J.i(a, "index", 0);
                    if (i < 0 || i >= size) throw new IllegalArgumentException("Tick " + from + " has " + size + " action(s); index " + i + " does not exist (op=list shows them)");
                    l.remove(i);
                    removed = 1;
                } else {
                    removed = removeRange(r, from, from, type);
                }
                if (removed == 0) throw new IllegalArgumentException("No " + (type.isEmpty() ? "" : type + " ") + "action at tick " + from + " (op=list shows where actions are)");
                if (r.actions.get(from) != null && r.actions.get(from).isEmpty()) r.actions.set(from, null);
                res.addProperty("removed", removed);
                break;
            }
            case "clear": {
                int removed = removeRange(r, from, to, type);
                res.addProperty("removed", removed);
                res.addProperty("range", from + ".." + to);
                if (removed == 0) {
                    res.addProperty("note", "nothing matched, recording unchanged");
                    return res;
                }
                break;
            }
            case "replace": {
                if (!single || !J.has(a, "index")) throw new IllegalArgumentException("replace needs tick, index and action {type, nbt}");
                JsonObject spec = J.obj(a, "action");
                if (spec == null) {
                    JsonArray specs = J.arr(a, "actions");
                    if (specs != null && specs.size() == 1 && specs.get(0).isJsonObject()) spec = specs.get(0).getAsJsonObject();
                }
                if (spec == null) throw new IllegalArgumentException("replace needs action: {type, nbt}");
                List<Action> l = r.actions.get(from);
                int i = J.i(a, "index", 0);
                if (l == null || i < 0 || i >= l.size())
                    throw new IllegalArgumentException("Tick " + from + " has " + (l == null ? 0 : l.size()) + " action(s); index " + i + " does not exist (op=list shows them)");
                res.addProperty("replaced", typeOf(l.get(i)));
                l.set(i, fromJson(spec));
                break;
            }
            default:
                throw new IllegalArgumentException("op must be list, add, remove, clear or replace");
        }
        BbRecordTools.store(r, res);
        res.addProperty("total_actions", count(r));
        return res;
    }

    private static int removeRange(Record r, int from, int to, String type) {
        int removed = 0;
        for (int t = from; t <= to && t < r.actions.size(); t++) {
            List<Action> l = r.actions.get(t);
            if (l == null) continue;
            if (type.isEmpty()) {
                removed += l.size();
                l.clear();
            } else {
                for (int i = l.size() - 1; i >= 0; i--) {
                    if (type.equals(typeOf(l.get(i)))) {
                        l.remove(i);
                        removed++;
                    }
                }
            }
            if (l.isEmpty()) r.actions.set(t, null);
        }
        return removed;
    }
}
