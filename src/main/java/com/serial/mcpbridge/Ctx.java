package com.serial.mcpbridge;

import com.google.gson.JsonObject;
import com.mojang.authlib.GameProfile;
import net.minecraft.entity.player.EntityPlayerMP;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.GameType;
import net.minecraft.world.WorldServer;
import net.minecraftforge.common.util.FakePlayer;
import net.minecraftforge.common.util.FakePlayerFactory;
import net.minecraftforge.fml.common.FMLCommonHandler;

import java.util.List;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.TimeUnit;

/** Access to server, worlds and players. */
final class Ctx {
    private static final GameProfile PROFILE =
            new GameProfile(UUID.fromString("6d63705f-6272-6964-6765-5f6169000001"), "[MCPBridge]");

    private Ctx() {}

    static MinecraftServer srv() {
        MinecraftServer s = FMLCommonHandler.instance().getMinecraftServerInstance();
        if (s == null) throw new IllegalStateException("No world is running. Open a world in Minecraft first.");
        return s;
    }

    static int defaultDim() {
        List<EntityPlayerMP> ps = srv().getPlayerList().getPlayers();
        return ps.isEmpty() ? 0 : ps.get(0).dimension;
    }

    static WorldServer world(JsonObject a) {
        int dim = J.has(a, "dimension") ? a.get("dimension").getAsInt() : defaultDim();
        WorldServer w = srv().getWorld(dim);
        if (w == null) throw new IllegalArgumentException("Unknown dimension " + dim);
        return w;
    }

    static EntityPlayerMP player(String name) {
        EntityPlayerMP p = srv().getPlayerList().getPlayerByUsername(name);
        if (p == null) throw new IllegalArgumentException("Player not online: " + name);
        return p;
    }

    static EntityPlayerMP firstPlayerIn(WorldServer w) {
        for (EntityPlayerMP p : srv().getPlayerList().getPlayers()) {
            if (p.world == w) return p;
        }
        return null;
    }

    static FakePlayer fake(WorldServer w) {
        FakePlayer fp = FakePlayerFactory.get(w, PROFILE);
        fp.interactionManager.setGameType(GameType.CREATIVE);
        fp.capabilities.isCreativeMode = true;
        return fp;
    }
    static <T> T main(Callable<T> c) throws Exception {
        MinecraftServer s = srv();
        if (s.isCallingFromMinecraftThread()) return c.call();
        return s.callFromMainThread(c).get(McpBridge.timeoutSec, TimeUnit.SECONDS);
    }
}