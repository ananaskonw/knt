#!/usr/bin/env python3
"""Headless build environment for the Deep Winter map (Ubuntu, root).

  game.py setup     install Xvfb + Mesa, the portablemc launcher, the Forge 1.12.2 client and the mods,
                    build MCP Bridge from this repository, write the configs, create the save
  game.py start     start Xvfb and the game; the save opens by itself (add --wait to block until the bridge answers)
  game.py wait [s]  wait until MCP Bridge answers (default 540 s)
  game.py stop      save, quit the world, close the game
  game.py status
  game.py save      wait until the game has written the world to disk (its autosave, every 45 s)
  game.py pull      copy the save from the game folder into map/world (do this before a git checkpoint)
  game.py push      copy map/world into the game folder (the game must be stopped)
  game.py bridge    rebuild MCP Bridge when its sources changed and install the jar (--force rebuilds always)

Environment: MC_DIR (default ~/mc), MC_SAVE (deepwinter), MC_DISPLAY (:99), MC_RES (1280x720), MC_HEAP (4096M, or
2560M on a machine with less than 12 GB), MC_MAP (map: the folder of the map in this repository; lazurit/game.py
sets it for the other map).
"""
import filecmp
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(HERE))
# MC_MAP names the map's folder in the repository. A map other than Deep Winter carries a settings.json:
# {"save": folder name in saves, "regions": ["0.0", ..] region files worth keeping, "level": {..} for make_level.py}
MAP_ROOT = os.path.join(REPO_ROOT, os.environ.get("MC_MAP", "map"))
sys.path.insert(0, HERE)
import mcp  # noqa: E402


def map_settings():
    try:
        with open(os.path.join(MAP_ROOT, "settings.json"), encoding="utf-8") as f:
            return json.load(f)
    except OSError:
        return {}


SETTINGS = map_settings()


def default_heap():
    """4 GB where there is room for it. With software OpenGL the game needs about 2.5 GB beside the Java heap, and a
    sandbox that kills the process near its memory limit takes the unsaved part of the world with it."""
    try:
        with open("/proc/meminfo") as f:
            total_mb = int(f.readline().split()[1]) // 1024
    except (OSError, ValueError, IndexError):
        total_mb = 16384
    return "4096M" if total_mb >= 12000 else "2560M"


MC_DIR = os.environ.get("MC_DIR", os.path.expanduser("~/mc"))
MC_SAVE = os.environ.get("MC_SAVE") or SETTINGS.get("save", "deepwinter")
MC_DISPLAY = os.environ.get("MC_DISPLAY", ":99")
MC_RES = os.environ.get("MC_RES", "1280x720")
MC_HEAP = os.environ.get("MC_HEAP") or default_heap()
FORGE = "1.12.2-14.23.5.2860"
SAVE_DIR = os.path.join(MC_DIR, "saves", MC_SAVE)
WORLD_DIR = os.path.join(MAP_ROOT, "world")
os.environ["PATH"] = os.pathsep.join([os.path.expanduser("~/.local/bin"), os.path.expanduser("~/.local/share/mise/shims"), os.environ["PATH"]])

APT = ("xvfb xauth x11-xserver-utils x11-utils mesa-utils libgl1-mesa-dri libglx-mesa0 libgl1 libglu1-mesa libxrandr2 "
       "libxcursor1 libxi6 libxxf86vm1 libxrender1 libxtst6 libxinerama1 libopenal1 libasound2t64 libpulse0 libfreetype6 "
       "fontconfig imagemagick libjemalloc2").split()


def jemalloc():
    """With software OpenGL every chunk mesh lives in the process, and glibc's allocator keeps what the game frees: the
    process then grows by about 1.5 GB more than it needs. jemalloc gives that memory back."""
    for d in ("/usr/lib/x86_64-linux-gnu", "/usr/lib/aarch64-linux-gnu", "/usr/lib64", "/usr/lib"):
        p = os.path.join(d, "libjemalloc.so.2")
        if os.path.isfile(p):
            return p
    return None

# The map needs the first three in the player's game as well. The rest is for filming and for MCP Bridge's film tools.
MODS = {
    "chiselsandbits-14.33.jar": "https://mediafilez.forgecdn.net/files/2720/655/chiselsandbits-14.33.jar",
    "Chisel-MC1.12.2-1.0.2.45.jar": "https://mediafilez.forgecdn.net/files/2915/375/Chisel-MC1.12.2-1.0.2.45.jar",
    "CTM-MC1.12.2-1.0.2.31.jar": "https://mediafilez.forgecdn.net/files/2915/363/CTM-MC1.12.2-1.0.2.31.jar",
    "blockbuster-2.7.1.jar": "https://cursemaven.com/curse/maven/blockbuster-254152/5492194/blockbuster-254152-5492194.jar",
    "mclib-2.4.3.jar": "https://cursemaven.com/curse/maven/mclib-304750/5440933/mclib-304750-5440933.jar",
    "metamorph-1.4.jar": "https://cursemaven.com/curse/maven/metamorph-256932/5440927/metamorph-256932-5440927.jar",
    "aperture-1.8.2.jar": "https://cursemaven.com/curse/maven/aperture-271561/5440944/aperture-271561-5440944.jar",
    "Minema-3.7-1.12.2.jar": "https://github.com/daipenger/minema/releases/download/v3.7-ShaderSync/Minema-3.7-1.12.2.jar",
}

BRIDGE_CFG = """# Configuration file

limits {
    I:maxBlocksPerCall=4000000
    I:maxDetailVoxels=96000000
    I:timeoutSeconds=900
}

server {
    S:bindAddress=127.0.0.1
    I:port=25580
    S:token=none
}
"""

OPTIONS = """version:1343
fov:0.0
gamma:0.5
renderDistance:8
guiScale:2
particles:0
bobView:false
maxFps:15
fboEnable:true
difficulty:0
fancyGraphics:true
ao:2
renderClouds:false
lang:en_us
pauseOnLostFocus:false
enableVsync:false
useVbo:true
mipmapLevels:4
tutorialStep:none
narrator:0
snooperEnabled:false
entityShadows:true
soundCategory_master:0.0
"""

# Region files beyond the generated landscape hold nothing but untouched flat chunks.
OUTSIDE = re.compile(r"^r\.(?!(?:-1|0)\.(?:-1|0)\.mca$)-?\d+\.-?\d+\.mca$")
if SETTINGS.get("regions"):
    OUTSIDE = re.compile(r"^r\.(?!(?:%s)\.mca$)-?\d+\.-?\d+\.mca$" % "|".join(re.escape(r) for r in SETTINGS["regions"]))
SKIP = {"session.lock", "playerdata", "advancements", "stats", "level.dat_old", "DIM-1", "DIM1", "forcedchunks.dat"}
BACKUP = re.compile(r"~\d+$")       # Blockbuster keeps older versions of a recording as name.dat~1, ~2, ...


def sh(cmd, **kw):
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, check=True, **kw)


def have(tool):
    return shutil.which(tool) is not None


def java8():
    try:
        out = subprocess.run(["mise", "where", "java@temurin-8"], capture_output=True, text=True, check=True).stdout.strip()
        return os.path.join(out, "bin", "java")
    except Exception:
        return shutil.which("java")


def pids(pattern):
    out = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True).stdout.split()
    return [int(p) for p in out if int(p) != os.getpid()]


def game_pids():
    return pids("net.minecraft.launchwrapper.Launch")


def bridge_jar():
    libs = os.path.join(REPO_ROOT, "build", "libs")
    if not os.path.isdir(libs):
        return None
    jars = [f for f in os.listdir(libs) if f.startswith("mcpbridge-") and f.endswith(".jar") and "-dev" not in f and "-sources" not in f]
    return os.path.join(libs, sorted(jars)[-1]) if jars else None


def newest_source():
    t = 0
    for root, _, files in os.walk(os.path.join(REPO_ROOT, "src")):
        for f in files:
            t = max(t, os.path.getmtime(os.path.join(root, f)))
    return t


def install_bridge(force=False):
    jar = bridge_jar()
    if force or jar is None or os.path.getmtime(jar) < newest_source():
        # Gradle 9 needs a current JDK to run; it downloads the Java 8 toolchain itself.
        subprocess.run(["mise", "install", "java@temurin-25"], capture_output=True)
        home = subprocess.run(["mise", "where", "java@temurin-25"], capture_output=True, text=True, check=True).stdout.strip()
        sh(["./gradlew", "build", "--no-daemon", "--console=plain", "-q"], cwd=REPO_ROOT, env=dict(os.environ, JAVA_HOME=home))
        jar = bridge_jar()
    mods = os.path.join(MC_DIR, "mods")
    for f in os.listdir(mods):
        if f.startswith("mcpbridge-"):
            os.remove(os.path.join(mods, f))
    shutil.copy2(jar, mods)
    print("installed", os.path.basename(jar))


def setup():
    if not (have("Xvfb") and have("xrandr") and have("glxinfo") and jemalloc()):
        env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")
        sh(["apt-get", "update", "-qq"], env=env)
        sh(["apt-get", "install", "-y", "-qq", "--no-install-recommends"] + APT, env=env)
    if have("mise"):
        subprocess.run(["mise", "install", "java@temurin-8"], capture_output=True)
    if not have("portablemc"):
        sh(["uv", "tool", "install", "portablemc"])
    for d in ("mods", "config", "saves"):
        os.makedirs(os.path.join(MC_DIR, d), exist_ok=True)
    if not os.path.isdir(os.path.join(MC_DIR, "versions", "forge-" + FORGE)):
        sh(["portablemc", "--main-dir", MC_DIR, "start", "forge::" + FORGE, "--dry", "--jvm", java8(), "-u", "Builder"])
    for name, url in MODS.items():
        path = os.path.join(MC_DIR, "mods", name)
        if not (os.path.isfile(path) and os.path.getsize(path) > 0):
            sh(["curl", "-fsSL", "-m", "300", "-o", path, url])
    install_bridge()
    with open(os.path.join(MC_DIR, "config", "mcpbridge.cfg"), "w") as f:
        f.write(BRIDGE_CFG)
    if not os.path.isfile(os.path.join(MC_DIR, "options.txt")):
        with open(os.path.join(MC_DIR, "options.txt"), "w") as f:
            f.write(OPTIONS)
    if not os.path.isfile(os.path.join(SAVE_DIR, "level.dat")):
        if os.path.isfile(os.path.join(WORLD_DIR, "level.dat")):
            push()
        else:
            level = [os.path.join(MAP_ROOT, "settings.json")] if SETTINGS.get("level") else []
            sh([sys.executable, os.path.join(HERE, "make_level.py"), SAVE_DIR] + level)
    print("setup done. Next: game.py start --wait")


def wait(seconds=540):
    start, end = time.time(), time.time() + seconds
    while time.time() < end:
        h = mcp.health()
        if h:
            print("ready:", h)
            return True
        if not game_pids() and time.time() - start > 30:   # the launcher needs a moment to spawn the game
            print("the game process is gone; see", os.path.join(MC_DIR, "game.log"))
            return False
        time.sleep(5)
    print("not ready after %d s (still starting?); see %s" % (seconds, os.path.join(MC_DIR, "game.log")))
    return False


def start(block):
    if mcp.health():
        print("already running:", mcp.health())
        return True
    if game_pids():
        print("a game process exists but the bridge does not answer yet; use 'game.py wait' or 'game.py stop'")
        return False
    if not pids("Xvfb " + MC_DISPLAY):
        subprocess.Popen(["Xvfb", MC_DISPLAY, "-screen", "0", MC_RES + "x24", "+extension", "GLX", "+render", "-noreset"],
                         stdin=subprocess.DEVNULL, stdout=open(os.path.join(MC_DIR, "xvfb.log"), "w"), stderr=subprocess.STDOUT,
                         start_new_session=True)
        time.sleep(2)
    if os.path.isfile(os.path.join(SAVE_DIR, "level.dat")):
        with open(os.path.join(MC_DIR, "config", "mcpbridge_autoload.txt"), "w") as f:
            f.write(MC_SAVE)
    env = dict(os.environ, DISPLAY=MC_DISPLAY, LIBGL_ALWAYS_SOFTWARE="1", GALLIUM_DRIVER="llvmpipe")
    if jemalloc() and "LD_PRELOAD" not in env:
        env.update(LD_PRELOAD=jemalloc(), MALLOC_CONF="background_thread:true,dirty_decay_ms:2000,muzzy_decay_ms:2000")
    cmd = ["portablemc", "--main-dir", MC_DIR, "start", "forge::" + FORGE, "--jvm", java8(),
           "--jvm-arg=-Xmx" + MC_HEAP, "--jvm-arg=-Xms1024M", "--jvm-arg=-XX:+UseG1GC", "--jvm-arg=-Dfml.queryResult=confirm",
           "--resolution", MC_RES, "-u", "Builder", "-i", "5b1f0c6e-3d1f-4c57-9c56-0f0d4a8f7a01"]
    subprocess.Popen(cmd, cwd=MC_DIR, env=env, stdin=subprocess.DEVNULL, stdout=open(os.path.join(MC_DIR, "game.log"), "w"),
                     stderr=subprocess.STDOUT, start_new_session=True)
    print("starting; log:", os.path.join(MC_DIR, "game.log"))
    return wait() if block else True


def stop():
    if mcp.health():
        try:
            mcp.call("game_quit", {"shutdown": True}, check=False)   # saves the world on the way out
        except Exception as e:  # the connection drops while the game closes
            print("quit:", e)
        for _ in range(45):
            if not game_pids():
                break
            time.sleep(2)
    for p in game_pids():
        print("killing", p)
        try:
            os.kill(p, 15)
        except OSError:
            pass
    time.sleep(3)
    for p in game_pids():
        try:
            os.kill(p, 9)
        except OSError:
            pass
    print("stopped")


def mirror(src, dst):
    """Makes dst equal to src, skipping per-player and lock files."""
    os.makedirs(dst, exist_ok=True)
    names = [n for n in os.listdir(src) if n not in SKIP and not n.endswith(".tmp") and not OUTSIDE.match(n) and not BACKUP.search(n)]
    for n in os.listdir(dst):
        if n not in names and n not in SKIP:
            p = os.path.join(dst, n)
            if os.path.isdir(p):
                shutil.rmtree(p)
            else:
                os.remove(p)
    for n in names:
        s, d = os.path.join(src, n), os.path.join(dst, n)
        if os.path.isdir(s):
            mirror(s, d)
        elif not (os.path.isfile(d) and filecmp.cmp(s, d, shallow=False)):
            shutil.copy2(s, d)


def flush_save(timeout=150):
    """Waits for the next autosave. A single-player world has no save-all command; it saves every 900 ticks."""
    if not mcp.health():
        return True
    level, t0 = os.path.join(SAVE_DIR, "level.dat"), time.time()
    while time.time() - t0 < timeout:
        if os.path.getmtime(level) > t0:
            time.sleep(5)   # chunk files are written by a background thread
            print("world saved after %.0f s" % (time.time() - t0))
            return True
        time.sleep(1)
    print("no autosave within %d s; the copy may miss the newest changes" % timeout)
    return False


def pull():
    flush_save()
    mirror(SAVE_DIR, WORLD_DIR)
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(WORLD_DIR) for f in fs)
    print("%s updated: %.1f MB" % (os.path.relpath(WORLD_DIR, REPO_ROOT), size / 1e6))


def push():
    if game_pids():
        print("stop the game first")
        return
    mirror(WORLD_DIR, SAVE_DIR)
    print("copied map/world to", SAVE_DIR)


def status():
    print("bridge:", mcp.health() or "down")
    print("game pids:", game_pids(), "xvfb:", "up" if pids("Xvfb " + MC_DISPLAY) else "down")


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "setup":
        setup()
    elif cmd == "start":
        return 0 if start("--wait" in argv) else 1
    elif cmd == "wait":
        return 0 if wait(int(argv[1]) if len(argv) > 1 else 540) else 1
    elif cmd == "stop":
        stop()
    elif cmd == "status":
        status()
    elif cmd == "save":
        return 0 if flush_save() else 1
    elif cmd == "pull":
        pull()
    elif cmd == "push":
        push()
    elif cmd == "bridge":
        install_bridge(force="--force" in argv)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
