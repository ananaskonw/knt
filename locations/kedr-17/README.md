# КЕДР-17 · Kedr-17

**A forestry depot, a night shift that never signed out, and a second vehicle that does not belong there.** A playable exploration map for **Minecraft Java 1.12.2**. No resource pack, commands, or external server are needed to play.

## Open the world

1. Use **Forge 14.23.5.2860** with [Chisel MC1.12.2-1.0.2.45](https://www.curseforge.com/minecraft/mc-mods/chisel/files/2915375), [CTM 1.0.2.31](https://www.curseforge.com/minecraft/mc-mods/ctm/files/2915363), [LittleTiles 1.5.87](https://www.curseforge.com/minecraft/mc-mods/littletiles/files/5180387), and [CreativeCore 1.10.71](https://www.curseforge.com/minecraft/mc-mods/creativecore/files/4722163). Use these 1.12.2 versions, not their modern ports. The micro-geometry is **LittleTiles**, on its default 16 grid; Chisels & Bits and MCP Bridge are not required.
2. Download [Kedr-17.zip](Kedr-17.zip) and extract it into that instance’s **saves** folder. The result should be **saves/Kedr-17/level.dat**, not a ZIP in the saves folder or two nested Kedr-17 folders.
3. Open **КЕДР-17 / Kedr-17** in Singleplayer. Use normal brightness and allow a few seconds for the first LittleTiles meshes to appear. Do not open and save it in vanilla: the modded geometry would be lost.

You arrive on the forestry road at **−232.5, 71, 285.5**, facing the gate. The map starts in Adventure, at late afternoon, with no hostile spawns. There are no quest markers. The gate ledger, the archives’ carbon copy, and the survey party’s notebook can all be opened and read.

<details>
<summary>Field directions (spoilers)</summary>

Follow the broken asphalt, pass the lorry, and enter the loading bay. The red freight container with a missing door is hollow. Pass **left of the vault wheel**. The concrete stair has six flights; the neighbouring hoist is a dead end.

At the foot, follow the transfer gallery around the east side of the lift, then south to the long sector corridor. Its branches lead to the tape room and the core observation glass, archives, quarantine, the test chair, the isolation cells and the dormitory stores. The cross-passage between the command and laboratory wings leads to the reactor catwalk, with a second ladder down to cooling level.

The low amber-lit passages west of the test lab and behind the reactor form a service loop back to the descent. There is a short duck-under bypass, but the normal-height route also reaches the escape ladder. Climb beside the stump, look up and **use** the wooden hatch. No mining, teleporting or flight is necessary.

</details>

## Set notes

The public reference was MyNeosha’s [*Зона отчуждения — Другое измерение*](https://www.youtube.com/watch?v=SR104FYAX7U). Kedr-17 has its own site plan, props, lettering and incident. The upper depot still looks like a forestry operation; the lower plant speaks through its dated machinery and the evidence of two different visits. One failing fluorescent is driven by a concealed circulating rivet, not a command block.

## Rebuilding the authored save

The ZIP is the deliverable; these instructions are only for changing the build. The Python source works on an **unmodified, closed, disposable** seed world and writes a separate ZIP. It reads Forge’s saved block registry rather than hard-coding mod IDs. It does not patch the bridge mod.

Use a fresh 1.12.2 Forge server with the mods above and these properties for the first generation:

```properties
level-name=survey
level-seed=1986111703
level-type=customized
generator-settings={"fixedBiome":5,"useVillages":false,"useMineShafts":false,"useStrongholds":false,"useMonuments":false,"useMansions":false}
generate-structures=false
```

Wait for the server’s **Done** message, then use **save-all flush** and **stop**. From this directory, using Python 3.11 or newer:

```sh
python3 -m venv .venv
.venv/bin/pip install -r source/requirements.txt
.venv/bin/python source/build_map.py /path/to/survey ./Kedr-17.zip
```

The source coordinates are relative to survey benchmark **X −288, Z 208**; elevations are absolute. Whole blocks form the shell and terrain. Fittings are constructed in sixteenths, clipped at block boundaries, meshed into nonoverlapping cuboids and serialized as native LittleTiles. Stairs, ladders, the escape hatch, fluid blocks, storage and the maintenance relay retain their native game behavior.
