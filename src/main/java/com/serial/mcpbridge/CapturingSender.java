package com.serial.mcpbridge;

import net.minecraft.command.CommandResultStats;
import net.minecraft.command.ICommandSender;
import net.minecraft.entity.Entity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.text.ITextComponent;
import net.minecraft.util.text.TextComponentString;
import net.minecraft.world.World;

import java.util.ArrayList;
import java.util.List;

/** Command sender with OP rights that records all command output. */
final class CapturingSender implements ICommandSender {
    final MinecraftServer server;
    final World world;
    final Vec3d pos;
    final List<String> out = new ArrayList<>();

    CapturingSender(MinecraftServer server, World world, Vec3d pos) {
        this.server = server;
        this.world = world;
        this.pos = pos;
    }

    @Override
    public String getName() {
        return "MCPBridge";
    }

    @Override
    public ITextComponent getDisplayName() {
        return new TextComponentString("MCPBridge");
    }

    @Override
    public void sendMessage(ITextComponent c) {
        if (out.size() < 500) out.add(c.getUnformattedText());
    }

    @Override
    public boolean canUseCommand(int permLevel, String commandName) {
        return true;
    }

    @Override
    public BlockPos getPosition() {
        return new BlockPos(pos);
    }

    @Override
    public Vec3d getPositionVector() {
        return pos;
    }

    @Override
    public World getEntityWorld() {
        return world;
    }

    @Override
    public Entity getCommandSenderEntity() {
        return null;
    }

    @Override
    public boolean sendCommandFeedback() {
        return true;
    }

    @Override
    public void setCommandStat(CommandResultStats.Type type, int amount) {
    }

    @Override
    public MinecraftServer getServer() {
        return server;
    }
}
