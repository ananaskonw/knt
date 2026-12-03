"""Period paints sit on real Chisel stock; the last field is lamp emission."""
STOCK = {
    'air':'air', 'stone':'stone', 'cast':'concrete:8', 'form':'chisel:concrete_lightgray:7', 'shutter':'chisel:concrete_lightgray:15', 'fracture':'chisel:concrete_lightgray:0', 'clear':'chisel:glass:5', 'tile':'stone:6',
    'crack':'stonebrick:2', 'mossbrick':'stonebrick:1', 'brick':'brick_block',
    'panel':'chisel:laboratory', 'ceramic':'chisel:laboratory:5',
    'labtile':'chisel:laboratory:6', 'checker':'chisel:laboratory:8',
    'vent':'chisel:laboratory:4', 'plate':'chisel:factory:13',
    'rust':'chisel:factory:1', 'flake':'chisel:factory:2', 'bolts':'chisel:technical:12',
    'grate':'chisel:technical:13', 'graterust':'chisel:technical:15',
    'hazard':'chisel:factory:6', 'casing':'chisel:factory:9',
    'duct':'chisel:factory:3', 'iron':'iron_block', 'teal':'stained_hardened_clay:9',
    'quartz':'quartz_block', 'coal':'coal_block', 'glass':'glass',
    'blueglass':'stained_glass:3', 'smoke':'stained_glass:7', 'lapis':'lapis_block',
    'wood':'planks:1', 'oldwood':'planks:5', 'timber':'log:1', 'birch':'log:2',
    'podzol':'dirt:2', 'loam':'dirt:1', 'dirt':'dirt', 'grass':'grass', 'gravel':'gravel',
    'moss':'mossy_cobblestone', 'water':'water', 'leaf':'leaves:5', 'fern':'tallgrass:2',
    'weed':'tallgrass:1', 'lamp':'sea_lantern', 'cobweb':'web',
    'bars':'iron_bars', 'fencewire':'chisel:ironpane:11', 'barb':'chisel:ironpane:2',
    'bedrock':'bedrock', 'white':'concrete:0', 'black':'concrete:15',
    'dark':'concrete:7', 'tan':'stained_hardened_clay:4', 'stairs':'stone_brick_stairs',
}
# A white substrate retains grain without tinting the underlying texture twice.
PAINT = {
    'gunmetal':0x374449, 'steel':0x788988, 'silver':0xb8c6bc, 'enamel':0xe2debb,
    'jade':0x4d7f77, 'viridian':0x265e5a, 'mint':0x9ebcaf, 'warning':0xe4ac46,
    'oxide':0x8b492e, 'copper':0xb47745, 'umber':0x544838, 'rubber':0x252b2c,
    'red':0xa43332, 'redlead':0x73382e, 'olive':0x65705a, 'canvas':0x827d60,
    'paper':0xe4dcb8, 'kraft':0xb38d5d, 'leather':0x684c3d, 'ink':0x273236,
    'chalk':0xe2e1d0, 'mossfelt':0x566645, 'slate':0x667782, 'linen':0xc4bd9f,
    'ochre':0xae873d, 'dryblood':0x663d36, 'asphalt':0x424443, 'mud':0x584c3c,
    'skyblue':0x78aec4, 'ochreblue':0x395f86, 'plum':0x755163,
    'zinc':0x75817e, 'patina':0x66756d, 'tar':0x444c4c, 'rain':0x80827a, 'spall':0x999789,
    'phosphor':0x8cffb6, 'aqua':0x74ddff, 'amber':0xffb84c, 'alarm':0xff6655,
    'tube':0xfff0c2, 'ice':0xc9fcff,
}
GLOW = {'phosphor','aqua','amber','alarm','tube','ice'}
def specification(m):
    if m in PAINT:
        return ('minecraft:sea_lantern' if m in GLOW else 'minecraft:concrete'), PAINT[m], m in GLOW
    s = STOCK.get(m, m)
    if s.split(':')[0] not in ('minecraft','chisel','littletiles'):
        s = 'minecraft:' + s
    return s, None, False
