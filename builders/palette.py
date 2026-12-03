"""Shared Chisel 1.12.2 + Vanilla + LittleTiles tinted palette and helper primitives
for Object 47 (1980s Soviet Secret Underground Research Complex).
"""

from mcp_client import McpClient

# Verified Chisel 1.12.2 numeric metadata block IDs
B = {
    # Concrete & Asphalt (Chisel concrete_*)
    "conc_gray": "chisel:concrete_gray:0",           # cracked gray concrete
    "conc_gray_brick": "chisel:concrete_gray:2",     # cracked brick concrete
    "conc_gray_tile": "chisel:concrete_gray:7",      # large concrete tiles
    "conc_gray_dent": "chisel:concrete_gray:11",     # dented brutalist concrete
    "conc_gray_layer": "chisel:concrete_gray:15",    # layered poured concrete
    "conc_gray_panel": "chisel:concrete_gray1:2",    # precast concrete wall panel
    "conc_gray_road": "chisel:concrete_gray1:3",     # weathered gray road
    "conc_gray_pillar": "chisel:concrete_gray1:13",  # concrete structural column
    "conc_lgray": "chisel:concrete_lightgray:0",
    "conc_lgray_tile": "chisel:concrete_lightgray:7",
    "conc_lgray_panel": "chisel:concrete_lightgray1:2",
    "asphalt": "chisel:concrete_black1:3",           # cracked dark asphalt road
    "asphalt_crack": "chisel:concrete_black:0",      # fissured black concrete
    "asphalt_dent": "chisel:concrete_black:11",      # pitted asphalt
    "conc_cyan_panel": "chisel:concrete_cyan1:2",    # Soviet teal/cyan trim panel
    "conc_cyan": "chisel:concrete_cyan:0",           # cracked cyan trim
    "conc_white": "chisel:concrete_white:0",
    "conc_white_panel": "chisel:concrete_white1:2",
    "conc_white_tile": "chisel:concrete_white:8",
    "conc_green": "chisel:concrete_green:0",         # Soviet military olive/green concrete
    # Factory & Rust (Chisel factory / factory1)
    "fac_dots": "chisel:factory:0",
    "fac_rust2": "chisel:factory:1",
    "fac_rust": "chisel:factory:2",
    "fac_platex": "chisel:factory:3",
    "fac_wire_w": "chisel:factory:4",
    "fac_wire": "chisel:factory:5",
    "fac_hazard": "chisel:factory:6",                # yellow-black hazard stripes
    "fac_hazard_org": "chisel:factory:7",            # orange-white hazard stripes
    "fac_circuit": "chisel:factory:8",
    "fac_metalbox": "chisel:factory:9",
    "fac_plating": "chisel:factory:13",              # riveted dark steel plating
    "fac_rustplates": "chisel:factory:14",           # heavy rusted iron plates
    "fac_column": "chisel:factory:15",               # structural iron column
    "fac_vent": "chisel:factory1:3",                 # factory vent louver
    # Laboratory (Chisel laboratory)
    "lab_panel": "chisel:laboratory:0",
    "lab_dotted": "chisel:laboratory:1",
    "lab_largewall": "chisel:laboratory:2",
    "lab_roundel": "chisel:laboratory:3",
    "lab_vents": "chisel:laboratory:4",
    "lab_largetile": "chisel:laboratory:5",
    "lab_smalltile": "chisel:laboratory:6",
    "lab_floortile": "chisel:laboratory:7",
    "lab_checker": "chisel:laboratory:8",
    "lab_screen": "chisel:laboratory:9",
    "lab_fuzz": "chisel:laboratory:10",
    "lab_steel": "chisel:laboratory:11",
    "lab_smallsteel": "chisel:laboratory:12",
    "lab_infocon": "chisel:laboratory:15",           # 80s CRT computer console
    # Technical (Chisel technical / technical1 / technicalnew)
    "tech_scaffold": "chisel:technical:0",
    "tech_caution": "chisel:technical:1",
    "tech_relic": "chisel:technical:2",
    "tech_pipes_lg": "chisel:technical:3",
    "tech_pipes_sm": "chisel:technical:5",
    "tech_fan": "chisel:technical:6",
    "tech_vent": "chisel:technical:7",
    "tech_vent_glow": "chisel:technical:8",
    "tech_insul": "chisel:technical:9",
    "tech_cables": "chisel:technical:11",
    "tech_bolted_rust": "chisel:technical:12",
    "tech_grate": "chisel:technical:13",
    "tech_fan_broken": "chisel:technical:14",
    "tech_grate_rust": "chisel:technical:15",
    "tech_hex": "chisel:technical1:4",
    "tech_soviet_green": "chisel:technicalnew:0",    # weathered Soviet green panels
    "tech_soviet_rust": "chisel:technicalnew:1",     # weathered Soviet orange-rust panels
    "tech_sturdy": "chisel:technicalnew:2",
    "tech_exhaust": "chisel:technicalnew:4",
    "tech_makeshift": "chisel:technicalnew:5",
    "tech_piping": "chisel:technicalnew:8",
    # Tyrian & Futura
    "tyrian_rust": "chisel:tyrian:4",
    "tyrian_platform": "chisel:tyrian:7",
    "tyrian_dent": "chisel:tyrian:10",
    "tyrian_blue": "chisel:tyrian:11",
    "tyrian_black": "chisel:tyrian:12",
    "tyrian_plate": "chisel:tyrian:15",
    "futura_metal": "chisel:futura:0",
    "futura_cyan": "chisel:futura:1",
    "futura_ctrl": "chisel:futura:2",
    # Metals, Lapis, Antiblocks, Glass, Bricks, Stone, Wood
    "steel": "chisel:blocksteel:0",
    "copper": "chisel:blockcopper:0",
    "bronze": "chisel:blockbronze:0",
    "iron_dark": "chisel:blockiron:0",
    "lapis_chunk": "chisel:lapis:0",
    "lapis_panel": "chisel:lapis:1",
    "lapis_tile": "chisel:lapis:4",
    "lapis_smooth": "chisel:lapis:6",
    "anti_black": "chisel:antiblock:0",
    "anti_red": "chisel:antiblock:1",
    "anti_green": "chisel:antiblock:2",
    "anti_blue": "chisel:antiblock:4",
    "anti_cyan": "chisel:antiblock:6",
    "anti_lime": "chisel:antiblock:10",
    "anti_yellow": "chisel:antiblock:11",
    "anti_lblue": "chisel:antiblock:12",
    "anti_orange": "chisel:antiblock:14",
    "anti_white": "chisel:antiblock:15",
    "glass_dungeon": "chisel:glass:3",
    "glass_screen": "chisel:glass:7",
    "glass_steel": "chisel:glass:9",
    "glass_grid": "chisel:glass:12",
    "glass_thin": "chisel:glass:13",
    "glass_fence": "chisel:glass:14",
    "brick_cracked": "chisel:bricks:0",
    "brick_soft": "chisel:bricks:1",
    "brick_chaotic": "chisel:bricks:9",
    "andesite_tile": "chisel:andesite:7",
    "andesite_crack": "chisel:andesite:0",
    "basalt_crack": "chisel:basalt:0",
    "basalt_dent": "chisel:basalt:11",
    "stonebrick_crack": "chisel:stonebrick:0",
    "moss_cobble": "chisel:cobblestonemossy:0",
    "planks_spruce": "chisel:planks-spruce:0",
    "planks_oak": "chisel:planks-oak:0",
    "dirt_chisel": "chisel:dirt:0",
    # Vanilla functional / organic blocks
    "air": "minecraft:air",
    "grass": "minecraft:grass",
    "dirt": "minecraft:dirt:0",
    "coarse_dirt": "minecraft:dirt:1",
    "podzol": "minecraft:dirt:2",
    "gravel": "minecraft:gravel",
    "stone": "minecraft:stone:0",
    "andesite_pol": "minecraft:stone:6",
    "cobble": "minecraft:cobblestone",
    "moss_stone": "minecraft:mossy_cobblestone",
    "water": "minecraft:water",
    "spruce_log": "minecraft:log:1",
    "spruce_leaves": "minecraft:leaves:5",   # persistent (no decay!)
    "oak_leaves": "minecraft:leaves:4",      # persistent
    "fern": "minecraft:tallgrass:2",
    "tallgrass": "minecraft:tallgrass:1",
    "deadbush": "minecraft:deadbush",
    "iron_bars": "minecraft:iron_bars",
    "quartz": "minecraft:quartz_block:0",
    "sea_lantern": "minecraft:sea_lantern",
    "glowstone": "minecraft:glowstone",
    "redstone_lamp": "minecraft:lit_redstone_lamp",
    "redstone_block": "minecraft:redstone_block",
    "web": "minecraft:web",
    "ladder_e": "minecraft:ladder[facing=east]",
    "ladder_w": "minecraft:ladder[facing=west]",
    "ladder_n": "minecraft:ladder[facing=north]",
    "ladder_s": "minecraft:ladder[facing=south]",
    "vine_n": "minecraft:vine[north=true]",
    "vine_s": "minecraft:vine[south=true]",
    "vine_e": "minecraft:vine[east=true]",
    "vine_w": "minecraft:vine[west=true]",
}

# LittleTiles tinted concrete/plaster materials for crisp Soviet micro-detailing
LT = {
    "soviet_teal": "minecraft:concrete:0 #3E605B",
    "soviet_teal_dirty": "minecraft:concrete:0 #2F4945",
    "soviet_olive": "minecraft:concrete:0 #4A5438",
    "soviet_olive_rust": "minecraft:concrete:0 #5B4C32",
    "soviet_ochre": "minecraft:concrete:0 #8F7748",
    "rust_dark": "minecraft:concrete:0 #4E2C1E",
    "rust_mid": "minecraft:concrete:0 #733B22",
    "rust_bright": "minecraft:concrete:0 #9B5128",
    "iron_dark": "minecraft:concrete:0 #26292E",
    "iron_mid": "minecraft:concrete:0 #434952",
    "iron_light": "minecraft:concrete:0 #6E7680",
    "steel_clean": "minecraft:concrete:0 #9DA5AD",
    "rubber_black": "minecraft:concrete:0 #17181B",
    "scorch_black": "minecraft:concrete:0 #121215",
    "slag_glow": "minecraft:glowstone #FF6A1A",
    "hazard_yellow": "minecraft:concrete:0 #D4A71E",
    "warning_red": "minecraft:concrete:0 #A32420",
    "blood_dark": "minecraft:concrete:0 #4A1212",
    "copper_pipe": "minecraft:concrete:0 #9A5B3A",
    "copper_patina": "minecraft:concrete:0 #4E7A6A",
    "brass": "minecraft:concrete:0 #B8963E",
    "crt_case": "minecraft:concrete:0 #B8B29E",
    "crt_dark": "minecraft:concrete:0 #111F16",
    "crt_green": "minecraft:glowstone #38E868",
    "crt_cyan": "minecraft:glowstone #3CD8F0",
    "led_red": "minecraft:glowstone #FF2B2B",
    "led_amber": "minecraft:glowstone #FFA820",
    "led_green": "minecraft:glowstone #30E858",
    "lapis_glow": "minecraft:sea_lantern #2EA8FF",
    "lapis_core": "minecraft:glowstone #6CE0FF",
    "lapis_deep": "chisel:lapis:6 #1D55C8",
    "fluor_on": "minecraft:sea_lantern #E4F2F0",
    "fluor_dim": "minecraft:concrete:0 #859290",
    "emergency_red": "minecraft:glowstone #D8241C",
    "wood_crate": "minecraft:planks:0 #8F714B",
    "wood_rotten": "minecraft:planks:1 #4B3B2B",
    "wood_desk": "minecraft:planks:1 #5D412C",
    "leather": "minecraft:concrete:0 #3D281D",
    "paper_white": "minecraft:concrete:0 #DDD7C5",
    "paper_manila": "minecraft:concrete:0 #CBB57C",
    "blueprint_blue": "minecraft:concrete:0 #1F4E8C",
    "folder_red": "minecraft:concrete:0 #8F322E",
    "folder_green": "minecraft:concrete:0 #355E44",
    "banker_green": "minecraft:stained_glass:13 #1E8A42",
    "glass_clear": "minecraft:stained_glass:0 #C8DCE2",
    "glass_cyan": "minecraft:stained_glass:3 #6ACAE8",
    "glass_tint": "minecraft:stained_glass:7 #3A464C",
    "mattress": "minecraft:wool:0 #C4BEAE",
    "mattress_stain": "minecraft:wool:0 #826E5A",
    "curtain": "minecraft:wool:0 #94AFA6",
    "suv_black": "minecraft:concrete:0 #1B1E23",
    "suv_trim": "minecraft:concrete:0 #2D3138",
    "tire_black": "minecraft:concrete:0 #151618",
    "headlight": "minecraft:glowstone #F5E8B8",
    "taillight": "minecraft:glowstone #CC221C",
    "sandbag": "minecraft:wool:0 #9C8E6D",
    "moss_micro": "minecraft:wool:13 #3B542E",
    "oil_puddle": "minecraft:concrete:0 #14171A",
    "puddle_water": "minecraft:stained_glass:3 #3B5D6B",
    "xray_bg": "minecraft:sea_lantern #CFE6EE",
    "xray_bone": "minecraft:concrete:0 #273742",
}


# 3x5 / 4x5 compact pixel font for crisp 1/16 LittleTiles stenciled signs (Cyrillic + Latin + digits)
FONT_5 = {
    "A": ["010", "101", "111", "101", "101"],
    "B": ["110", "101", "110", "101", "110"],
    "C": ["011", "100", "100", "100", "011"],
    "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "110", "100", "111"],
    "F": ["111", "100", "110", "100", "100"],
    "G": ["011", "100", "101", "101", "011"],
    "H": ["101", "101", "111", "101", "101"],
    "I": ["111", "010", "010", "010", "111"],
    "K": ["101", "101", "110", "101", "101"],
    "L": ["100", "100", "100", "100", "111"],
    "M": ["101", "111", "111", "101", "101"],
    "N": ["101", "111", "111", "111", "101"],
    "O": ["010", "101", "101", "101", "010"],
    "P": ["110", "101", "110", "100", "100"],
    "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "010"],
    "V": ["101", "101", "101", "101", "010"],
    "W": ["101", "101", "111", "111", "101"],
    "X": ["101", "101", "010", "101", "101"],
    "Y": ["101", "101", "010", "010", "010"],
    "Z": ["111", "001", "010", "100", "111"],
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "111"],
    "-": ["000", "000", "111", "000", "000"],
    " ": ["00", "00", "00", "00", "00"],
    "!": ["1", "1", "1", "0", "1"],
    # Cyrillic glyphs
    "А": ["010", "101", "111", "101", "101"],
    "Б": ["111", "100", "111", "101", "111"],
    "В": ["110", "101", "110", "101", "110"],
    "Г": ["111", "100", "100", "100", "100"],
    "Д": ["0110", "0101", "0101", "1111", "1001"],
    "Е": ["111", "100", "110", "100", "111"],
    "З": ["110", "001", "010", "001", "110"],
    "И": ["101", "101", "111", "111", "101"],
    "Й": ["010", "101", "111", "111", "101"],
    "К": ["101", "101", "110", "101", "101"],
    "Л": ["011", "101", "101", "101", "101"],
    "М": ["101", "111", "111", "101", "101"],
    "Н": ["101", "101", "111", "101", "101"],
    "О": ["010", "101", "101", "101", "010"],
    "П": ["111", "101", "101", "101", "101"],
    "Р": ["110", "101", "110", "100", "100"],
    "С": ["011", "100", "100", "100", "011"],
    "Т": ["111", "010", "010", "010", "010"],
    "У": ["101", "101", "011", "001", "110"],
    "Х": ["101", "101", "010", "101", "101"],
    "Ц": ["1010", "1010", "1010", "1111", "0001"],
    "Ч": ["101", "101", "111", "001", "001"],
    "Ш": ["10101", "10101", "10101", "10101", "11111"],
    "Ъ": ["1100", "0100", "0111", "0101", "0111"],
    "Ы": ["1001", "1001", "1101", "1011", "1101"],
    "Ь": ["100", "100", "110", "101", "110"],
    "Я": ["011", "101", "011", "101", "101"],
}


def text_sprite_op(text, at, facing="z", depth=1, pixel=1, bg=".", fg="#",
                   fg_mat=None, bg_mat=None, border_mat=None, pad=1):
    """Build a detail_build sprite op for crisp 1/16 pixel stenciled signage."""
    text = text.upper()
    rows = [""] * 5
    for idx, ch in enumerate(text):
        glyph = FONT_5.get(ch, FONT_5[" "])
        for r in range(5):
            rows[r] += glyph[r].replace("1", fg).replace("0", bg)
            if idx < len(text) - 1:
                rows[r] += bg
    w = len(rows[0])
    if pad > 0:
        pad_row = bg * (w + 2 * pad)
        rows = [pad_row] * pad + [(bg * pad) + r + (bg * pad) for r in rows] + [pad_row] * pad
    if border_mat:
        bw = len(rows[0])
        b_char = "B"
        rows = [b_char * (bw + 2)] + [b_char + r + b_char for r in rows] + [b_char * (bw + 2)]
    palette = {
        fg: fg_mat or LT["paper_white"],
        bg: bg_mat or "none",
    }
    if border_mat:
        palette["B"] = border_mat
    return {
        "type": "sprite",
        "at": list(at),
        "rows": rows,
        "palette": palette,
        "facing": facing,
        "depth": depth,
        "pixel": pixel,
    }


def set_blocks_chunked(mcp, blocks, chunk_size=4000):
    """Place a list of {x, y, z, block} dicts in safe chunks."""
    total = 0
    for i in range(0, len(blocks), chunk_size):
        part = blocks[i:i + chunk_size]
        mcp.call("set_blocks", {"blocks": part}, timeout=240)
        total += len(part)
    return total


def init_world_settings(mcp):
    """Configure world gamerules, moody Soviet twilight time, and spawn point."""
    mcp.call("set_world", {
        "time": 12450,  # moody dusk over boreal forest; interior glows pop
        "weather": "clear",
        "difficulty": "peaceful",
        "spawn": [-20, 61, 34],
        "gamerules": {
            "doDaylightCycle": "false",
            "doWeatherCycle": "false",
            "doMobSpawning": "false",
            "doFireTick": "false",
            "randomTickSpeed": "0",
        },
    })
