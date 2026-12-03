from mcp_client import McpClient


def main():
    mcp = McpClient()

    print("=== MODS ===")
    t, _ = mcp.call("list_mods")
    print(t)

    print("\n=== STATUS ===")
    t, _ = mcp.call("status")
    print(t)

    print("\n=== CHISEL BLOCKS ===")
    t, _ = mcp.call("search_registry", {"kind": "blocks", "query": "chisel:", "limit": 200})
    print(t)

    print("\n=== TEST REAL PLACEMENT IN LITTLETILES & CHISELS AND BITS ===")
    for i, block in enumerate([
        "chisel:factory:0",
        "chisel:factory:6",
        "chisel:laboratory:0",
        "chisel:concrete_gray:0",
        "chisel:technical:0",
        "chisel:tyrian:0",
        "chisel:antiblock:4",
        "chisel:lapis:0",
        "minecraft:concrete:7",
    ]):
        for j, target in enumerate(["littletiles", "chisel"]):
            try:
                res, _ = mcp.detail(
                    origin=[500 + i * 2, 62, 500 + j * 2],
                    target=target,
                    dry_run=False,
                    ops=[{"box": [0, 0, 0, 8, 8, 8], "mat": block}],
                )
                print(f"OK   [{target:11s}] {block:26s} -> {res.splitlines()[0]}")
            except Exception as e:
                print(f"FAIL [{target:11s}] {block:26s} -> {e}")


if __name__ == "__main__":
    main()
