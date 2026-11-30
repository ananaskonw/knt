package com.serial.mcpbridge;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;
import com.serial.mcpbridge.client.ClientCapture;
import net.minecraft.entity.player.EntityPlayerMP;
import net.minecraft.world.GameType;

import javax.imageio.IIOImage;
import javax.imageio.ImageIO;
import javax.imageio.ImageWriteParam;
import javax.imageio.ImageWriter;
import javax.imageio.stream.ImageOutputStream;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Date;
import java.util.List;
import java.util.concurrent.TimeUnit;

/** Screenshots from any camera position (client side only). */
public final class ScreenshotTools {
    private ScreenshotTools() {}

    public static void register(ToolRegistry r) {
        String v3 = "{'type':'array','items':{'type':'number'},'minItems':3,'maxItems':3}";
        r.add("screenshot",
                "Take a screenshot of the game and return it as an image so you can SEE the result. Modes: (1) no camera = what the player sees; "
                        + "(2) camera [x,y,z] (eye position) + look_at [x,y,z] or yaw/pitch; (3) orbit {target, distance, height, count 1-8, start_angle} = several shots around a build. "
                        + "GUI and player model are hidden by default. If the camera is far from the player, the player is moved there temporarily in spectator mode and returned afterwards. "
                        + "Images are also saved to screenshots/mcpbridge. Use max_width 640 for quick checks, 1280+ for details.",
                "{'type':'object','properties':{'camera':" + v3 + ",'look_at':" + v3 + ",'yaw':{'type':'number'},'pitch':{'type':'number'},"
                        + "'orbit':{'type':'object','properties':{'target':" + v3 + ",'distance':{'type':'number'},'height':{'type':'number'},'count':{'type':'integer'},'start_angle':{'type':'number'}},'required':['target']},"
                        + "'fov':{'type':'number','description':'30..110, default = game setting'},'max_width':{'type':'integer','description':'default 960'},"
                        + "'hide_gui':{'type':'boolean'},'show_player':{'type':'boolean'},'settle_ms':{'type':'integer','description':'extra wait before capture, default 400'},'quality':{'type':'number','description':'JPEG quality 0.3..1, default 0.85'}}}",
                false, ScreenshotTools::shot);
        r.add("client_info", "Game window size, FOV, render distance, FPS and open screen.",
                "{'type':'object','properties':{}}", false, a -> new JsonPrimitive(ClientCapture.info()));
    }

    static double[] vec3d(JsonElement e, String what) {
        if (e == null || !e.isJsonArray() || e.getAsJsonArray().size() != 3) throw new IllegalArgumentException(what + " must be [x,y,z]");
        JsonArray a = e.getAsJsonArray();
        return new double[]{a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsDouble()};
    }

    static double[] lookAt(double cx, double cy, double cz, double[] t) {
        double dx = t[0] - cx, dy = t[1] - cy, dz = t[2] - cz;
        double yaw = Math.toDegrees(Math.atan2(-dx, dz));
        double pitch = -Math.toDegrees(Math.atan2(dy, Math.sqrt(dx * dx + dz * dz)));
        return new double[]{cx, cy, cz, yaw, pitch};
    }

    static JsonElement shot(JsonObject a) throws Exception {
        List<double[]> views = new ArrayList<>();
        JsonObject orbit = J.obj(a, "orbit");
        if (orbit != null) {
            double[] t = vec3d(orbit.get("target"), "orbit.target");
            double dist = J.d(orbit, "distance", 14);
            double h = J.d(orbit, "height", dist * 0.55);
            int n = Math.max(1, Math.min(8, J.i(orbit, "count", 4)));
            double start = J.d(orbit, "start_angle", 45);
            for (int i = 0; i < n; i++) {
                double ang = Math.toRadians(start + i * 360.0 / n);
                views.add(lookAt(t[0] + Math.sin(ang) * dist, t[1] + h, t[2] - Math.cos(ang) * dist, t));
            }
        } else if (J.has(a, "camera")) {
            double[] c = vec3d(a.get("camera"), "camera");
            if (J.has(a, "look_at")) views.add(lookAt(c[0], c[1], c[2], vec3d(a.get("look_at"), "look_at")));
            else views.add(new double[]{c[0], c[1], c[2], J.d(a, "yaw", 0), J.d(a, "pitch", 0)});
        }

        int maxW = Math.max(160, Math.min(3840, J.i(a, "max_width", 960)));
        float fov = (float) J.d(a, "fov", 0);
        boolean hide = J.b(a, "hide_gui", true);
        boolean show = J.b(a, "show_player", false);
        long settle = Math.max(0, J.i(a, "settle_ms", 400));
        float quality = (float) Math.max(0.3, Math.min(1.0, J.d(a, "quality", 0.85)));

        JsonArray content = new JsonArray();
        StringBuilder text = new StringBuilder();
        File dir = new File("screenshots", "mcpbridge");
        dir.mkdirs();
        String stamp = new SimpleDateFormat("yyyyMMdd_HHmmss").format(new Date());

        if (views.isEmpty()) {
            BufferedImage img = ClientCapture.request(false, 0, 0, 0, 0, 0, fov, hide, true, settle, 8000)
                    .get(20, TimeUnit.SECONDS);
            File f = new File(dir, stamp + "_player.jpg");
            content.add(image(img, maxW, quality, f));
            text.append("player view -> ").append(f.getAbsolutePath()).append('\n');
        } else {
            for (int i = 0; i < views.size(); i++) {
                double[] v = views.get(i);
                BufferedImage img = shootOne(v, fov, hide, show, settle);
                File f = new File(dir, stamp + "_" + (i + 1) + ".jpg");
                content.add(image(img, maxW, quality, f));
                text.append("shot ").append(i + 1).append(": camera [").append(J.r2(v[0])).append(", ").append(J.r2(v[1])).append(", ")
                        .append(J.r2(v[2])).append("] yaw ").append(J.r2(v[3])).append(" pitch ").append(J.r2(v[4]))
                        .append(" -> ").append(f.getAbsolutePath()).append('\n');
            }
        }
        JsonObject t = new JsonObject();
        t.addProperty("type", "text");
        t.addProperty("text", text.toString().trim());
        JsonArray all = new JsonArray();
        all.add(t);
        all.addAll(content);
        JsonObject out = new JsonObject();
        out.add("__mcp_content", all);
        return out;
    }

    private static BufferedImage shootOne(double[] v, float fov, boolean hide, boolean show, long settle) throws Exception {
        // Move the player close to the camera if chunks around the camera are not loaded on the client.
        final Object[] saved = Ctx.main(() -> {
            List<EntityPlayerMP> ps = Ctx.srv().getPlayerList().getPlayers();
            if (ps.isEmpty()) throw new IllegalStateException("No player online");
            EntityPlayerMP p = ps.get(0);
            int vd = Math.min(Ctx.srv().getPlayerList().getViewDistance(), ClientCapture.renderDistanceChunks());
            double dx = v[0] - p.posX, dz = v[2] - p.posZ;
            if (Math.sqrt(dx * dx + dz * dz) < Math.max(16, (vd - 2) * 16)) return null;
            Object[] s = new Object[]{p.getName(), p.posX, p.posY, p.posZ, p.rotationYaw, p.rotationPitch,
                    p.interactionManager.getGameType()};
            p.setGameType(GameType.SPECTATOR);
            p.connection.setPlayerLocation(v[0], v[1] - p.getEyeHeight(), v[2], (float) v[3], (float) v[4]);
            return s;
        });
        try {
            long min = settle + (saved != null ? 2500 : 0);
            return ClientCapture.request(true, v[0], v[1], v[2], (float) v[3], (float) v[4], fov, hide, show, min,
                    saved != null ? 15000 : 8000).get(30, TimeUnit.SECONDS);
        } finally {
            if (saved != null) {
                Ctx.main(() -> {
                    EntityPlayerMP p = Ctx.srv().getPlayerList().getPlayerByUsername((String) saved[0]);
                    if (p != null) {
                        p.connection.setPlayerLocation((Double) saved[1], (Double) saved[2], (Double) saved[3], (Float) saved[4], (Float) saved[5]);
                        p.setGameType((GameType) saved[6]);
                    }
                    return null;
                });
            }
        }
    }

    private static JsonObject image(BufferedImage src, int maxW, float quality, File file) throws Exception {
        BufferedImage img = src;
        int w = src.getWidth(), h = src.getHeight();
        if (w > maxW) {
            int nh = Math.max(1, (int) Math.round(h * (maxW / (double) w)));
            img = new BufferedImage(maxW, nh, BufferedImage.TYPE_INT_RGB);
            Graphics2D g = img.createGraphics();
            g.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_BILINEAR);
            g.setRenderingHint(RenderingHints.KEY_RENDERING, RenderingHints.VALUE_RENDER_QUALITY);
            g.drawImage(src, 0, 0, maxW, nh, null);
            g.dispose();
        } else if (src.getType() != BufferedImage.TYPE_INT_RGB) {
            img = new BufferedImage(w, h, BufferedImage.TYPE_INT_RGB);
            Graphics2D g = img.createGraphics();
            g.drawImage(src, 0, 0, null);
            g.dispose();
        }
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        ImageWriter writer = ImageIO.getImageWritersByFormatName("jpg").next();
        try (ImageOutputStream ios = ImageIO.createImageOutputStream(bo)) {
            writer.setOutput(ios);
            ImageWriteParam p = writer.getDefaultWriteParam();
            p.setCompressionMode(ImageWriteParam.MODE_EXPLICIT);
            p.setCompressionQuality(quality);
            writer.write(null, new IIOImage(img, null, null), p);
        } finally {
            writer.dispose();
        }
        byte[] bytes = bo.toByteArray();
        try (FileOutputStream fo = new FileOutputStream(file)) {
            fo.write(bytes);
        }
        JsonObject o = new JsonObject();
        o.addProperty("type", "image");
        o.addProperty("mimeType", "image/jpeg");
        o.addProperty("data", Base64.getEncoder().encodeToString(bytes));
        return o;
    }
}
