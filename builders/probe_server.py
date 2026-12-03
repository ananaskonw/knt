import re
from mcp_client import McpClient


def main():
    mcp = McpClient()
    raw = open("builders/chisel_blocks.txt", "r", encoding="utf-8").read()
    ids = sorted(set(re.findall(r"chisel:[a-z0-9_]+", raw)))
    print(f"Total unique chisel block IDs: {len(ids)}")
    for b in ids:
        if any(k in b for k in [
            "factory", "lab", "tech", "tyrian", "futura", "concrete", "iron",
            "steel", "copper", "bronze", "anti", "lapis", "glass", "plank",
            "basalt", "brick", "andesite", "cobble", "moss", "dirt", "stone",
            "redstone", "glowstone", "carpet", "wool", "quartz", "tin", "lead",
            "nickel", "silver", "aluminum", "cobalt", "invar", "electrum", "paper"
        ]):
            print(" ", b)

    print("\n=== TEST PLACEMENT IN LITTLETILES & CHISELS AND BITS ===")
    candidates = [
        "chisel:factory:0",
        "chisel:factory:1",
        "chisel:factory:2",
        "chisel:factory:6",
        "chisel:factory:9",
        "chisel:factory:10",
        "chisel:factory1:0",
        "chisel:laboratory:0",
        "chisel:laboratory:3",
        "chisel:laboratory:8",
        "chisel:laboratory:15",
        "chisel:technical:0",
        "chisel:technical:1",
        "chisel:technical:4",
        "chisel:technical:10",
        "chisel:technicalnew:0",
        "chisel:tyrian:0",
        "chisel:tyrian:4",
        "chisel:futura:0",
        "chisel:futura:2",
        "chisel:concrete_gray:0",
        "chisel:concrete_gray:5",
        "chisel:concrete_lightgray:0",
        "chisel:concrete_black:0",
        "chisel:concrete_cyan:0",
        "chisel:concrete_white:0",
        "chisel:blocksteel:0",
        "chisel:blockcopper:0",
        "chisel:blockiron:0",
        "chisel:antiblock:3",
        "chisel:antiblock:4",
        "chisel:antiblock:11",
        "chisel:antiblock:14",
        "chisel:lapis:0",
        "chisel:lapis:6",
        "chisel:glass:0",
        "chisel:glass:4",
        "chisel:planks-spruce:0",
        "chisel:planks-oak:0",
        "chisel:andesite:0",
        "chisel:basalt:0",
        "chisel:bricks:0",
        "chisel:dirt:0",
        "chisel:cobblestonemossy:0",
        "chisel:quartz:0",
        "minecraft:concrete:7",
    ]
    ok_lt, ok_cb = [], []
    for i, b in enumerate(candidates):
        row = []
        for j, target in enumerate(["littletiles", "chisel"]):
            try:
                mcp.detail(
                    origin=[500 + (i % 16) * 2, 62 + (i // 16) * 2, 500 + j * 4],
                    target=target,
                    dry_run=False,
                    ops=[{"type": "box", "at": [0, 0, 0], "size": [8, 8, 8], "mat": b}],
                )
                row.append(f"{target}=OK")
                if target == "littletiles":
                    ok_lt.append(b)
                else:
                    ok_cb.append(b)
            except Exception as e:
                msg = str(e).splitlines()[0][:55]
                row.append(f"{target}=ERR({msg})")
        print(f"  {b:28s} | {' | '.join(row)}")

    print(f"\nSummary: LT OK={len(ok_lt)}/{len(candidates)}, CB OK={len(ok_cb)}/{len(candidates)}")

    # Preview test
    res, imgs = mcp.detail(
        origin=[500, 62, 520],
        target="littletiles",
        dry_run=True,
        preview=["iso", "front"],
        ops=[
            {"type": "box", "at": [0, 0, 0], "size": [16, 4, 16], "mat": "chisel:concrete_gray:0"},
            {"type": "cylinder", "base": [8, 4, 8], "r": 5, "h": 12, "mat": "chisel:lapis:0"},
        ],
    )
    paths = mcp.save_images(imgs, "/tmp/verify", "probe_preview")
    print(f"Preview test: {res.splitlines()[0]} | images: {paths}")


if __name__ == "__main__":
    main()
