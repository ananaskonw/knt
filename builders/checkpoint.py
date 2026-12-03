"""Save the live Minecraft 1.12.2 world, archive it to world_export/, and push a GitHub checkpoint."""
import os
import subprocess
import sys
import tarfile
import time
from mcp_client import McpClient

WORLD_DIR = "run/object_47_complex"
EXPORT_ARCHIVE = "world_export/object_47_complex.tar.gz"


def run_cmd(cmd, check=True):
    print(f"$ {' '.join(cmd)}")
    res = subprocess.run(cmd, text=True, capture_output=True)
    if res.stdout:
        print(res.stdout.strip())
    if res.stderr:
        print(res.stderr.strip(), file=sys.stderr)
    if check and res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd)}")
    return res


def save_and_checkpoint(label, push=True):
    mcp = McpClient()
    print(f"=== Saving live world for checkpoint: {label} ===")
    mcp.call("run_command", {"command": "save-all flush"})
    time.sleep(2.5)

    if not os.path.isdir(WORLD_DIR):
        raise RuntimeError(f"World directory not found: {WORLD_DIR}")

    os.makedirs("world_export", exist_ok=True)
    tmp_archive = EXPORT_ARCHIVE + ".tmp"
    with tarfile.open(tmp_archive, "w:gz") as tar:
        tar.add(WORLD_DIR, arcname="object_47_complex")
    os.replace(tmp_archive, EXPORT_ARCHIVE)
    size_mb = os.path.getsize(EXPORT_ARCHIVE) / (1024 * 1024)
    print(f"Exported playable Minecraft 1.12.2 world save: {EXPORT_ARCHIVE} ({size_mb:.2f} MB)")

    # Stage builders/ and world_export/ (keep mod source untouched)
    run_cmd(["git", "add", "builders/", "world_export/"])
    status = run_cmd(["git", "status", "--porcelain"], check=False).stdout.strip()
    if not status:
        print("Nothing new to commit.")
        return
    run_cmd(["git", "commit", "-m", f"Checkpoint: {label}"])
    if push:
        branch = run_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip()
        run_cmd(["git", "push", "-u", "origin", branch])
    print(f"=== Checkpoint '{label}' pushed cleanly ===")


if __name__ == "__main__":
    lbl = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "manual-save"
    save_and_checkpoint(lbl)
