package com.serial.mcpbridge.client;

import net.minecraft.block.state.IBlockState;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.util.ResourceLocation;
import net.minecraftforge.fml.relauncher.Side;
import net.minecraftforge.fml.relauncher.SideOnly;

import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.InputStream;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/** Average texture colour of a block, used to colour the software previews. */
@SideOnly(Side.CLIENT)
public final class BlockTint {
    private BlockTint() {}

    private static final Map<IBlockState, Integer> CACHE = new ConcurrentHashMap<>();

    /** RGB, or -1 when the texture cannot be read. */
    public static int average(IBlockState st) {
        Integer c = CACHE.get(st);
        if (c != null) return c;
        int rgb = -1;
        try {
            Minecraft mc = Minecraft.getMinecraft();
            TextureAtlasSprite sp = mc.getBlockRendererDispatcher().getBlockModelShapes().getTexture(st);
            ResourceLocation icon = new ResourceLocation(sp.getIconName());
            ResourceLocation file = new ResourceLocation(icon.getNamespace(), "textures/" + icon.getPath() + ".png");
            try (InputStream in = mc.getResourceManager().getResource(file).getInputStream()) {
                BufferedImage img = ImageIO.read(in);
                int w = img.getWidth(), h = Math.min(img.getHeight(), w);
                long r = 0, g = 0, b = 0, n = 0;
                for (int y = 0; y < h; y++)
                    for (int x = 0; x < w; x++) {
                        int p = img.getRGB(x, y);
                        if ((p >>> 24) < 40) continue;
                        r += (p >> 16) & 255;
                        g += (p >> 8) & 255;
                        b += p & 255;
                        n++;
                    }
                if (n > 0) rgb = (int) (r / n) << 16 | (int) (g / n) << 8 | (int) (b / n);
            }
            if (rgb >= 0) {
                int m = mc.getBlockColors().colorMultiplier(st, null, null, 0);
                if (m != -1) rgb = (((rgb >> 16) & 255) * ((m >> 16) & 255) / 255) << 16 | (((rgb >> 8) & 255) * ((m >> 8) & 255) / 255) << 8 | ((rgb & 255) * (m & 255) / 255);
            }
        } catch (Throwable t) {
            rgb = -1;
        }
        CACHE.put(st, rgb);
        return rgb;
    }
}
