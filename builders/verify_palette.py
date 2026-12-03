from mcp_client import McpClient


def main():
    mcp = McpClient()
    # Test exact blockstate strings we want for our Soviet complex palette
    palette_candidates = {
        # Concrete & Brutalist walls
        "conc_gray_raw": "chisel:concrete_gray[variation=raw]",
        "conc_gray_cracked": "chisel:concrete_gray[variation=cracked]",
        "conc_gray_panel": "chisel:concrete_gray[variation=panel]",
        "conc_gray_dent": "chisel:concrete_gray[variation=dent]",
        "conc_gray_tiles": "chisel:concrete_gray[variation=tiles-large]",
        "conc_gray_road": "chisel:concrete_gray[variation=road]",
        "conc_gray_bricks": "chisel:concrete_gray[variation=bricks-cracked]",
        "conc_lgray_raw": "chisel:concrete_lightgray[variation=raw]",
        "conc_lgray_cracked": "chisel:concrete_lightgray[variation=cracked]",
        "conc_lgray_tiles": "chisel:concrete_lightgray[variation=tiles-medium]",
        "conc_black_road": "chisel:concrete_black[variation=road]",
        "conc_black_cracked": "chisel:concrete_black[variation=cracked]",
        "conc_black_raw": "chisel:concrete_black[variation=raw]",
        "conc_cyan_panel": "chisel:concrete_cyan[variation=panel]",
        "conc_cyan_raw": "chisel:concrete_cyan[variation=raw]",
        "conc_white_panel": "chisel:concrete_white[variation=panel]",
        "conc_white_tiles": "chisel:concrete_white[variation=tiles-small]",
        # Factory & Industrial metal
        "fac_dots": "chisel:factory[variation=dots]",
        "fac_rust": "chisel:factory[variation=rust]",
        "fac_rust2": "chisel:factory[variation=rust2]",
        "fac_rustplates": "chisel:factory[variation=rustplates]",
        "fac_plating": "chisel:factory[variation=plating]",
        "fac_platex": "chisel:factory[variation=platex]",
        "fac_hazard": "chisel:factory[variation=hazard]",
        "fac_hazardorange": "chisel:factory[variation=hazardorange]",
        "fac_vent": "chisel:factory[variation=vent]",
        "fac_wireframe": "chisel:factory[variation=wireframe]",
        "fac_metalbox": "chisel:factory[variation=metalbox]",
        "fac_column": "chisel:factory[variation=column]",
        "fac_circuit": "chisel:factory[variation=circuit]",
        "fac_grinder": "chisel:factory[variation=grinder]",
        # Laboratory
        "lab_wallpanel": "chisel:laboratory[variation=wallpanel]",
        "lab_largewall": "chisel:laboratory[variation=largewall]",
        "lab_wallvents": "chisel:laboratory[variation=wallvents]",
        "lab_floortile": "chisel:laboratory[variation=floortile]",
        "lab_checkertile": "chisel:laboratory[variation=checkertile]",
        "lab_largetile": "chisel:laboratory[variation=largetile]",
        "lab_smalltile": "chisel:laboratory[variation=smalltile]",
        "lab_infocon": "chisel:laboratory[variation=infocon]",
        "lab_fuzzscreen": "chisel:laboratory[variation=fuzzscreen]",
        "lab_clearscreen": "chisel:laboratory[variation=clearscreen]",
        "lab_largesteel": "chisel:laboratory[variation=largesteel]",
        "lab_smallsteel": "chisel:laboratory[variation=smallsteel]",
        "lab_dottedpanel": "chisel:laboratory[variation=dottedpanel]",
        # Technical
        "tech_cables": "chisel:technical[variation=cables]",
        "tech_wires": "chisel:technical[variation=wires]",
        "tech_pipeslarge": "chisel:technical[variation=pipeslarge]",
        "tech_pipessmall": "chisel:technical[variation=pipessmall]",
        "tech_grate": "chisel:technical[variation=grate]",
        "tech_graterusty": "chisel:technical[variation=graterusty]",
        "tech_rustybolted": "chisel:technical[variation=rustyboltedplates]",
        "tech_rustycover": "chisel:technical[variation=rustycover]",
        "tech_vent": "chisel:technical[variation=vent]",
        "tech_ventglow": "chisel:technical[variation=ventglowing]",
        "tech_caution": "chisel:technical[variation=cautiontape]",
        "tech_scaffold": "chisel:technical[variation=scaffold]",
        "tech_fanstill": "chisel:technical[variation=fanstill]",
        "tech_wallpads": "chisel:technical[variation=wallpads]",
        "tech_hexarmor": "chisel:technical[variation=hexarmorplating]",
        "tech_relic": "chisel:technical[variation=industrialrelic]",
        # Tyrian & Futura
        "tyrian_rust": "chisel:tyrian[variation=rust]",
        "tyrian_black": "chisel:tyrian[variation=black]",
        "tyrian_plate": "chisel:tyrian[variation=plate]",
        "tyrian_dent": "chisel:tyrian[variation=dent]",
        "tyrian_platform": "chisel:tyrian[variation=platform]",
        "futura_cyan": "chisel:futura[variation=screencyan]",
        "futura_metal": "chisel:futura[variation=screenmetallic]",
        "futura_ctrl": "chisel:futura[variation=controller]",
        # Lapis, Antiblock, Glass, Brick, Stone, Wood, Metals
        "lapis_panel": "chisel:lapis[variation=terrain-lapisblock-panel]",
        "lapis_smooth": "chisel:lapis[variation=a1-blocklapis-smooth]",
        "lapis_tile": "chisel:lapis[variation=terrain-lapistile]",
        "anti_lblue": "chisel:antiblock[color=light_blue]",
        "anti_cyan": "chisel:antiblock[color=cyan]",
        "anti_blue": "chisel:antiblock[color=blue]",
        "anti_red": "chisel:antiblock[color=red]",
        "anti_lime": "chisel:antiblock[color=lime]",
        "anti_yellow": "chisel:antiblock[color=yellow]",
        "anti_white": "chisel:antiblock[color=white]",
        "glass_steel": "chisel:glass[variation=terrain-glass-steelframe]",
        "glass_grid": "chisel:glass[variation=terrain-glass-thickgrid]",
        "glass_dungeon": "chisel:glass[variation=terrain-glassdungeon]",
        "bricks_cracked": "chisel:bricks[variation=cracked]",
        "bricks_chaotic": "chisel:bricks[variation=bricks-chaotic]",
        "andesite_tiles": "chisel:andesite[variation=tiles-medium]",
        "andesite_cracked": "chisel:andesite[variation=cracked]",
        "basalt_raw": "chisel:basalt[variation=raw]",
        "stonebrick_cracked": "chisel:stonebrick[variation=cracked]",
        "mossy_cobble": "chisel:cobblestonemossy[variation=raw]",
        "planks_spruce": "chisel:planks-spruce[variation=large]",
        "steel_block": "chisel:blocksteel:0",
        "copper_block": "chisel:blockcopper:0",
        "iron_block": "chisel:blockiron:0",
        "glow_neon": "chisel:glowstone[variation=neon]",
        "glow_panel": "chisel:glowstone[variation=neon-panel]",
    }

    # Test via dry_run detail_build in one call per block? Even faster: inspect set_blocks or one detail_build per group
    ok = {}
    failed = {}
    for k, spec in palette_candidates.items():
        try:
            mcp.detail(
                origin=[500, 62, 530],
                target="littletiles",
                dry_run=True,
                ops=[{"type": "box", "at": [0, 0, 0], "size": [4, 4, 4], "mat": spec}],
            )
            ok[k] = spec
        except Exception as e:
            failed[k] = (spec, str(e).splitlines()[0])

    print(f"OK: {len(ok)}/{len(palette_candidates)} | FAILED: {len(failed)}")
    for k, (spec, err) in failed.items():
        print(f"  FAIL {k:20s} ({spec}) -> {err}")

    # Also inspect what actual blockstate properties exist on factory1, concrete_gray1, technical1, antiblock, planks-spruce
    for probe in [
        "chisel:factory:0", "chisel:factory1:0", "chisel:technical:0", "chisel:technical1:0",
        "chisel:concrete_gray:0", "chisel:concrete_gray1:0", "chisel:concrete_gray2:0",
        "chisel:antiblock:0", "chisel:planks-spruce:0", "chisel:glowstone:0", "chisel:glowstone1:0",
        "chisel:glowstone2:0", "chisel:glass:0", "chisel:glass1:0"
    ]:
        mcp.call("set_blocks", {"blocks": [{"x": 510, "y": 64, "z": 530, "block": probe}]})
        info, _ = mcp.call("inspect_pos", {"pos": [510, 64, 530]})
        first_lines = " | ".join(info.splitlines()[:3])
        print(f"  PROBE {probe:26s} -> {first_lines}")


if __name__ == "__main__":
    main()
