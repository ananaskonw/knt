from mcp_client import McpClient


def main():
    mcp = McpClient()

    # 1. Save detail_help reference
    help_txt, _ = mcp.call("detail_help", {"topic": "all"})
    with open("builders/detail_help_ref.txt", "w", encoding="utf-8") as f:
        f.write(help_txt)
    print(f"Saved detail_help ({len(help_txt)} chars) to builders/detail_help_ref.txt")

    # 2. Fetch full Chisel block registry
    chisel_txt, _ = mcp.call("search_registry", {"kind": "blocks", "query": "chisel:", "limit": 300})
    with open("builders/chisel_blocks.txt", "w", encoding="utf-8") as f:
        f.write(chisel_txt)
    lines = [ln.strip() for ln in chisel_txt.splitlines() if "chisel:" in ln]
    print(f"Found {len(lines)} chisel block lines (saved to builders/chisel_blocks.txt)")
    interesting = [
        ln for ln in lines
        if any(k in ln for k in [
            "factory", "laboratory", "technical", "tyrian", "futura",
            "concrete", "iron", "steel", "copper", "bronze", "antiblock",
            "lapis", "glass", "planks", "basalt", "limestone", "brick",
            "carpet", "wool", "paper", "redstone", "glowstone", "cobble",
            "stonebrick", "andesite", "mossy", "dirt", "lavastone", "waterstone"
        ])
    ]
    print("Key Chisel blocks:")
    for ln in interesting[:90]:
        print(" ", ln)

    # 3. Test real placement of Chisel blocks in LittleTiles & Chisels and Bits
    print("\n=== TEST REAL PLACEMENT IN LITTLETILES & CHISELS AND BITS ===")
    test_blocks = [
        "chisel:factory:0",
        "chisel:factory:1",
        "chisel:factory:6",
        "chisel:factory:9",
        "chisel:laboratory:0",
        "chisel:laboratory:8",
        "chisel:concrete_gray:0",
        "chisel:concrete_gray:5",
        "chisel:technical:0",
        "chisel:technical:4",
        "chisel:tyrian:0",
        "chisel:antiblock:4",
        "chisel:lapis:0",
        "chisel:futura:0",
        "chisel:blocksteel:0",
        "chisel:blockcopper:0",
        "chisel:glass:0",
        "minecraft:concrete:7",
    ]
    for i, block in enumerate(test_blocks):
        for j, target in enumerate(["littletiles", "chisel"]):
            try:
                res, _ = mcp.detail(
                    origin=[500 + i * 2, 62, 500 + j * 2],
                    target=target,
                    dry_run=False,
                    ops=[{"type": "box", "from": [0, 0, 0], "to": [8, 8, 8], "mat": block}],
                )
                print(f"OK   [{target:11s}] {block:26s} -> {res.splitlines()[0]}")
            except Exception as e:
                print(f"FAIL [{target:11s}] {block:26s} -> {e}")

    # 4. Test preview rendering
    res, imgs = mcp.detail(
        origin=[500, 62, 510],
        target="littletiles",
        dry_run=True,
        preview={"views": ["ne"], "size": 256},
        ops=[
            {"type": "box", "from": [0, 0, 0], "to": [16, 4, 16], "mat": "chisel:concrete_gray:0"},
            {"type": "cylinder", "center": [8, 4, 8], "r": 5, "h": 12, "mat": "chisel:lapis:0"},
        ],
    )
    paths = mcp.save_images(imgs, "/tmp/verify", "probe_preview")
    print(f"\nPreview test: {res.splitlines()[0]} | images saved: {paths}")


if __name__ == "__main__":
    main()
