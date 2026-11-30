package com.serial.mcpbridge;

import net.minecraft.block.Block;
import net.minecraft.block.properties.IProperty;
import net.minecraft.block.state.IBlockState;
import net.minecraft.util.ResourceLocation;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Parses block specs:
 * minecraft:stone, stone, minecraft:wool:14, wool:14, minecraft:planks[variant=spruce], minecraft:wool:14[color=red]
 */
final class BlockSpec {
    private static final Map<String, IBlockState> CACHE = new ConcurrentHashMap<>();

    private BlockSpec() {}

    static IBlockState parse(String spec) {
        if (spec == null) throw new IllegalArgumentException("Block id is null");
        IBlockState cached = CACHE.get(spec);
        if (cached != null) return cached;
        IBlockState st = doParse(spec);
        if (CACHE.size() < 10000) CACHE.put(spec, st);
        return st;
    }

    @SuppressWarnings({"rawtypes", "unchecked"})
    private static IBlockState doParse(String spec) {
        String s = spec.trim();
        String props = null;
        int b = s.indexOf('[');
        if (b >= 0) {
            int e = s.lastIndexOf(']');
            if (e < b) throw new IllegalArgumentException("Bad block spec (missing ]): " + spec);
            props = s.substring(b + 1, e);
            s = s.substring(0, b).trim();
        }
        int meta = -1;
        String[] parts = s.split(":");
        if (parts.length == 3 && isInt(parts[2])) {
            meta = Integer.parseInt(parts[2]);
            s = parts[0] + ":" + parts[1];
        } else if (parts.length == 2 && isInt(parts[1])) {
            meta = Integer.parseInt(parts[1]);
            s = parts[0];
        }
        Block block;
        if (isInt(s)) {
            block = Block.getBlockById(Integer.parseInt(s));
        } else {
            ResourceLocation rl = new ResourceLocation(s);
            if (!Block.REGISTRY.containsKey(rl)) throw new IllegalArgumentException("Unknown block: " + spec);
            block = Block.REGISTRY.getObject(rl);
        }
        IBlockState st = meta >= 0 ? block.getStateFromMeta(meta) : block.getDefaultState();
        if (props != null && !props.trim().isEmpty()) {
            for (String kv : props.split(",")) {
                String[] p = kv.split("=", 2);
                if (p.length != 2) throw new IllegalArgumentException("Bad property '" + kv + "' in " + spec);
                IProperty prop = block.getBlockState().getProperty(p[0].trim());
                if (prop == null) {
                    List<String> names = new ArrayList<>();
                    for (IProperty<?> ip : block.getBlockState().getProperties()) names.add(ip.getName());
                    throw new IllegalArgumentException("Block " + block.getRegistryName() + " has no property '" + p[0].trim() + "'. Valid: " + names);
                }
                st = with(st, prop, p[1].trim());
            }
        }
        return st;
    }

    private static <T extends Comparable<T>> IBlockState with(IBlockState st, IProperty<T> prop, String v) {
        com.google.common.base.Optional<T> o = prop.parseValue(v);
        if (!o.isPresent()) {
            List<String> vals = new ArrayList<>();
            for (T t : prop.getAllowedValues()) vals.add(prop.getName(t));
            throw new IllegalArgumentException("Invalid value '" + v + "' for property " + prop.getName() + ". Valid: " + vals);
        }
        return st.withProperty(prop, o.get());
    }

    static String str(IBlockState st) {
        return st.toString();
    }

    private static boolean isInt(String s) {
        if (s.isEmpty() || s.length() > 6) return false;
        for (int i = 0; i < s.length(); i++) if (!Character.isDigit(s.charAt(i))) return false;
        return true;
    }
}
