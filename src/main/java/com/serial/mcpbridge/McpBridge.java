package com.serial.mcpbridge;

import net.minecraftforge.common.config.Configuration;
import net.minecraftforge.fml.common.Loader;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.common.event.FMLPreInitializationEvent;
import net.minecraftforge.fml.common.event.FMLInitializationEvent;
import net.minecraftforge.fml.common.FMLCommonHandler;
import net.minecraftforge.fml.common.event.FMLInitializationEvent;
import net.minecraftforge.fml.common.FMLCommonHandler;
import net.minecraftforge.fml.common.event.FMLServerStartedEvent;
import net.minecraftforge.fml.common.event.FMLServerStoppingEvent;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import java.security.SecureRandom;

@Mod(modid = Tags.MOD_ID, name = Tags.MOD_NAME, version = Tags.VERSION, acceptableRemoteVersions = "*",
        dependencies = "after:littletiles;after:chiselsandbits;after:blockbuster;after:metamorph")
public class McpBridge {

    public static final Logger LOG = LogManager.getLogger("MCPBridge");

    public static String bind = "127.0.0.1";
    public static int port = 25580;
    public static String token = "";
    public static int maxBlocks = 500000;
    public static int timeoutSec = 120;
    public static long maxVoxels = 48000000;

    private McpServer http;

    @Mod.EventHandler
    public void preInit(FMLPreInitializationEvent e) {
        Configuration c = new Configuration(e.getSuggestedConfigurationFile());
        c.load();
        bind = c.getString("bindAddress", "server", "127.0.0.1",
                "Address to listen on. 127.0.0.1 = only this PC (use a tunnel like ngrok to expose it). 0.0.0.0 = whole network.");
        port = c.getInt("port", "server", 25580, 1, 65535, "HTTP port. MCP endpoint is http://<host>:<port>/mcp");
        token = c.getString("token", "server", "",
                "Access token. Clients send 'Authorization: Bearer <token>' or add ?token=<token> to the URL. Generated automatically when empty. 'none' disables auth (unsafe).");
        if (token.trim().isEmpty()) {
            token = randomToken();
            c.get("server", "token", "").set(token);
        }
        maxBlocks = c.getInt("maxBlocksPerCall", "limits", 500000, 1, 50000000, "Max blocks one build call may change");
        timeoutSec = c.getInt("timeoutSeconds", "limits", 120, 5, 3600, "Max seconds a tool call may wait for the server thread");
        maxVoxels = c.getInt("maxDetailVoxels", "limits", 48000000, 1000000, 1000000000,
                "Working space of one detail_build / detail_read call in voxels (2 bytes each). 48 million is about 11700 blocks at grid 16.");
        if (c.hasChanged()) c.save();
    }

    @Mod.EventHandler
    public void init(FMLInitializationEvent e) {
        net.minecraftforge.common.MinecraftForge.EVENT_BUS.register(new EventLog());
        if (e.getSide().isClient()) { com.serial.mcpbridge.client.ClientCapture.init(); com.serial.mcpbridge.client.AutoLoad.init(); }
    }

    @Mod.EventHandler
    public void serverStarted(FMLServerStartedEvent e) {
        ToolRegistry reg = new ToolRegistry();
        CoreTools.register(reg);
        ShapeTools.register(reg);
        safe("Detail building", () -> DetailTools.register(reg));
        safe("Structures", () -> StructureTools.register(reg));
        WorldTools.register(reg);
        PlayerTools.register(reg);
        EntityTools.register(reg);
        QueryTools.register(reg);
        AgentTools.register(reg);
        reg.readOnly("status", "get_blocks", "heightmap", "get_block_nbt", "get_entities", "wait", "find_blocks", "detail_help", "detail_read", "chisel_read",
                "structure_list", "bb_record_info", "bb_scene_list", "bb_scene_get", "minema_status", "film_cam_status", "client_info");
        if (FMLCommonHandler.instance().getSide().isClient()) safe("Screenshots", () -> ScreenshotTools.register(reg));
        if (FMLCommonHandler.instance().getSide().isClient() && Loader.isModLoaded("minema")) safe("Minema", () -> { try { MinemaTools.register(reg); } catch (Exception ex) { throw new RuntimeException(ex); } });
        if (Loader.isModLoaded("chiselsandbits")) safe("Chisels & Bits", () -> ChiselTools.register(reg));
        if (Loader.isModLoaded("littletiles")) safe("LittleTiles", () -> LittleTilesTools.register(reg));
        if (Loader.isModLoaded("blockbuster")) safe("Blockbuster", () -> { BbSceneTools.register(reg); BbRecordTools.register(reg); });
        if (Loader.isModLoaded("blockbuster") && Loader.isModLoaded("minema")) safe("Film", () -> FilmTools.register(reg));
        try {
            http = new McpServer(reg);
            http.start();
            LOG.info("MCP Bridge listening on http://{}:{}/mcp with {} tools", bind, port, reg.tools.size());
        } catch (Exception ex) {
            LOG.error("Failed to start MCP Bridge HTTP server", ex);
        }
    }

    @Mod.EventHandler
    public void serverStopping(FMLServerStoppingEvent e) {
        if (http != null) {
            http.stop();
            http = null;
        }
        UndoLog.clear();
        EventLog.clear();
    }

    private static void safe(String name, Runnable r) {
        try {
            r.run();
            LOG.info("MCP Bridge: {} integration enabled", name);
        } catch (Throwable t) {
            LOG.error("MCP Bridge: {} integration failed to load", name, t);
        }
    }

    private static String randomToken() {
        String abc = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789";
        SecureRandom r = new SecureRandom();
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < 32; i++) sb.append(abc.charAt(r.nextInt(abc.length())));
        return sb.toString();
    }
}
