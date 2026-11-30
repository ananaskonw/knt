package com.serial.mcpbridge.client;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiMainMenu;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.common.eventhandler.SubscribeEvent;
import net.minecraftforge.fml.common.gameevent.TickEvent;
import net.minecraftforge.fml.relauncher.Side;
import net.minecraftforge.fml.relauncher.SideOnly;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

/** One-shot automatic world loading at the main menu (config/mcpbridge_autoload.txt = save folder name), and quitting for unattended restarts. */
@SideOnly(Side.CLIENT)
public final class AutoLoad {
    private static boolean done;
    private static int menuTicks;
    private static volatile boolean shutdownAfterQuit;

    public static void init() {
        MinecraftForge.EVENT_BUS.register(new AutoLoad());
    }

    public static File file() {
        return new File(Minecraft.getMinecraft().gameDir, "config/mcpbridge_autoload.txt");
    }

    /** Must run on the client thread. */
    public static void quitWorld(boolean shutdown) {
        Minecraft mc = Minecraft.getMinecraft();
        if (mc.world != null) {
            mc.world.sendQuittingDisconnectingPacket();
            mc.loadWorld(null);
        }
        mc.displayGuiScreen(new GuiMainMenu());
        if (shutdown) shutdownAfterQuit = true;
    }

    @SubscribeEvent
    public void onTick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getMinecraft();
        if (shutdownAfterQuit && mc.world == null) {
            shutdownAfterQuit = false;
            mc.shutdown();
            return;
        }
        if (done || !(mc.currentScreen instanceof GuiMainMenu)) return;
        if (++menuTicks < 40) return;
        done = true;
        File f = file();
        if (!f.exists()) return;
        try {
            String folder = new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8).trim();
            f.delete();
            if (!folder.isEmpty() && new File(mc.gameDir, "saves/" + folder).isDirectory()) {
                mc.launchIntegratedServer(folder, folder, null);
            }
        } catch (Throwable t) {
            com.serial.mcpbridge.McpBridge.LOG.error("MCP Bridge autoload failed", t);
        }
    }
}
