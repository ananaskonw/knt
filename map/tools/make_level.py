#!/usr/bin/env python3
"""Writes a fresh 1.12.2 level.dat for the map: superflat snow plain, surface at y=99, creative, cheats on.

usage: make_level.py <save folder>
Minecraft fills in everything that is missing on first load.
"""
import gzip
import os
import struct
import sys
import time

# bedrock, stone up to y=95, 3 dirt, snow block on top (y=99). Biome 30 = cold taiga, so "rain" is snowfall.
FLAT = "3;minecraft:bedrock,95*minecraft:stone,3*minecraft:dirt,minecraft:snow;30;"
SPAWN = (0, 100, 0)

RULES = {
    "doDaylightCycle": "false", "doWeatherCycle": "false", "doMobSpawning": "false", "doFireTick": "false",
    "mobGriefing": "false", "randomTickSpeed": "0", "keepInventory": "true", "commandBlockOutput": "false",
    "doTileDrops": "false", "doEntityDrops": "false", "doMobLoot": "false", "logAdminCommands": "false",
    "sendCommandFeedback": "true", "spectatorsGenerateChunks": "true", "showDeathMessages": "false",
    "naturalRegeneration": "true", "reducedDebugInfo": "false", "spawnRadius": "0", "maxEntityCramming": "24",
    "disableElytraMovementCheck": "false", "announceAdvancements": "false", "doLimitedCrafting": "false",
    "maxCommandChainLength": "65536", "gameLoopFunction": "-",
}


class Byte(int):
    pass


class Long(int):
    pass


class Double(float):
    pass


def _str(s):
    b = s.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def _payload(v):
    if isinstance(v, Byte):
        return 1, struct.pack(">b", v)
    if isinstance(v, Long):
        return 4, struct.pack(">q", v)
    if isinstance(v, Double):
        return 6, struct.pack(">d", v)
    if isinstance(v, int):
        return 3, struct.pack(">i", v)
    if isinstance(v, str):
        return 8, _str(v)
    if isinstance(v, dict):
        out = b""
        for k, x in v.items():
            t, p = _payload(x)
            out += bytes([t]) + _str(k) + p
        return 10, out + b"\x00"
    raise TypeError(type(v))


def main(folder, level=None):
    """level: optional {"flat", "spawn", "name", "seed", "day_time"} from a map's settings.json."""
    level = level or {}
    spawn = level.get("spawn", SPAWN)
    data = {
        "Version": {"Name": "1.12.2", "Id": 1343, "Snapshot": Byte(0)},
        "DataVersion": 1343,
        "RandomSeed": Long(level.get("seed", 20261130)),
        "generatorName": "flat", "generatorVersion": 0, "generatorOptions": level.get("flat", FLAT),
        "GameType": 1, "MapFeatures": Byte(0),
        "SpawnX": spawn[0], "SpawnY": spawn[1], "SpawnZ": spawn[2],
        "Time": Long(0), "DayTime": Long(level.get("day_time", 6000)), "SizeOnDisk": Long(0),
        "LastPlayed": Long(int(time.time() * 1000)),
        "LevelName": level.get("name", "Deep Winter"), "version": 19133,
        "clearWeatherTime": 0, "rainTime": 1000000, "raining": Byte(0), "thunderTime": 1000000, "thundering": Byte(0),
        "hardcore": Byte(0), "allowCommands": Byte(1), "initialized": Byte(1),
        "Difficulty": Byte(0), "DifficultyLocked": Byte(0),
        "GameRules": RULES,
    }
    _, body = _payload({"Data": data})
    os.makedirs(folder, exist_ok=True)
    with gzip.open(os.path.join(folder, "level.dat"), "wb") as f:
        f.write(b"\x0a" + _str("") + body)
    print("wrote", os.path.join(folder, "level.dat"))


if __name__ == "__main__":
    lvl = None
    if len(sys.argv) > 2:
        import json
        with open(sys.argv[2], encoding="utf-8") as fh:
            lvl = json.load(fh).get("level")
    main(sys.argv[1], lvl)
