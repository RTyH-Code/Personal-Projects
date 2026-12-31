"""Extract the whole world map from pret source, so the playtester can find its way.

    python tools/world_data.py <pokefirered checkout> > firered_ai/data/games/<name>.world.json
    gzip -9 firered_ai/data/games/<name>.world.json

For every map: its size, a grid of what each tile is (wall, water, grass,
ledge), its warps (doors, stairs) and connections (walking off an edge into
the next route), and its people (with the trainer each one battles), signs and
trigger tiles. Reads the source
as text; builds nothing.

Each grid cell is one byte:
    bit 0  wall (the map's collision bits)
    bit 1  surfable water
    bit 2  wild encounters on land (tall grass, caves)
    bit 3  wild encounters on water
    bits 4-6  ledge: 1 east, 2 west, 3 north, 4 south (you can jump that way only)
"""

from __future__ import annotations

import base64
import glob
import json
import os
import re
import struct
import sys

LEDGES = {"MB_JUMP_EAST": 1, "MB_JUMP_WEST": 2, "MB_JUMP_NORTH": 3, "MB_JUMP_SOUTH": 4}
# Spinning arrow floors (Rocket Hideout, Viridian Gym): kept apart from the cell bits.
SPINS = {"MB_SPIN_RIGHT": "R", "MB_SPIN_LEFT": "L", "MB_SPIN_UP": "U", "MB_SPIN_DOWN": "D",
         "MB_STOP_SPINNING": "S"}
NUM_METATILES_IN_PRIMARY = 640
WARP_BEHAVIORS: set = set()
ARROWS: dict = {}
FALL_WARP = -1
CURRENTS: set = set()


def arrow(tile_behaviors, w, h, e):
    """The direction an arrow warp tile leaves by, or "" for other warps."""
    if not (0 <= e["x"] < w and 0 <= e["y"] < h):
        return ""
    return ARROWS.get(tile_behaviors[e["y"] * w + e["x"]], "")
COUNTER = -1
PC = -1
WARP_DOOR = -1


def step_only(tile_behaviors, w, h, e):
    """A warp that works only by stepping onto it (a ladder, a cave mouth, a warp pad): standing
    on it, no press uses it (only arrow warps, and doors going north, do: TryArrowWarp, TryDoorWarp)."""
    if not (0 <= e["x"] < w and 0 <= e["y"] < h):
        return False
    b = tile_behaviors[e["y"] * w + e["x"]]
    return b in WARP_BEHAVIORS and b not in ARROWS and b != WARP_DOOR


def read(root, path):
    with open(os.path.join(root, path), encoding="utf-8") as f:
        return f.read()


def behaviors(root):
    names = dict((n, int(v, 0)) for n, v in re.findall(r"#define (MB_\w+) (0x[0-9A-Fa-f]+|\d+)",
                                                       read(root, "include/constants/metatile_behaviors.h")))
    code = read(root, "src/metatile_behavior.c")
    table = re.search(r"sBehaviorSurfable\[[^\]]*\]\s*=\s*\{(.*?)\};", code, re.S).group(1)
    surfable = {names[n] for n in re.findall(r"\[(MB_\w+)\]\s*=\s*TRUE", table)}
    # A waterfall is surfable but only climbed with HM07 (Waterfall): the world map treats
    # it as a wall (Icefall Cave's way to Lorelei goes round it).
    global WATERFALL, CURRENTS
    WATERFALL = names.get("MB_WATERFALL", -1)
    # Fast currents (Seafoam Islands) carry you along whatever you press: a route through them
    # goes wherever the water does. Walls to the world map, like a waterfall.
    CURRENTS = {v for n, v in names.items() if n.endswith("WARD_CURRENT")}
    ledges = {names[n]: v for n, v in LEDGES.items()}
    ledges.update({names[n]: v for n, v in SPINS.items()})  # spins ride along: see grid()
    # Tiles a warp event works on (IsWarpMetatileBehavior, arrow warps, stairs). A warp event
    # on plain floor is only where something else lands you (a hole above, a script).
    global WARP_BEHAVIORS, COUNTER, ARROWS, FALL_WARP, WARP_DOOR, PC
    COUNTER = names.get("MB_COUNTER", -1)
    PC = names.get("MB_PC", -1)
    WARP_DOOR = names.get("MB_WARP_DOOR", -1)
    FALL_WARP = names.get("MB_FALL_WARP", -1)
    ARROWS = {names[f"MB_{k}_ARROW_WARP"]: d for k, d in
              (("EAST", "RIGHT"), ("WEST", "LEFT"), ("NORTH", "UP"), ("SOUTH", "DOWN")) if f"MB_{k}_ARROW_WARP" in names}
    # Sideways stairs (the Game Corner's hidden stairs) work only walking into them sideways
    # (IsDirectionalStairWarpMetatileBehavior): east for the right-hand ones, west for the left.
    ARROWS.update({names[f"MB_{k}_STAIR_WARP"]: d for k, d in
                   (("UP_RIGHT", "RIGHT"), ("DOWN_RIGHT", "RIGHT"), ("UP_LEFT", "LEFT"), ("DOWN_LEFT", "LEFT"))
                   if f"MB_{k}_STAIR_WARP" in names})
    WARP_BEHAVIORS = {v for n, v in names.items() if any(k in n for k in ("WARP", "DOOR", "LADDER", "ESCALATOR", "STAIR"))}
    return surfable, ledges


def tileset_attributes(root):
    """Tileset symbol (gTileset_X) -> list of u32 metatile attributes."""
    paths = dict(re.findall(r"(gMetatileAttributes_\w+)\[\]\s*=\s*INCBIN_U32\(\"([^\"]+)\"\)",
                            read(root, "src/data/tilesets/metatiles.h")))
    headers = read(root, "src/data/tilesets/headers.h")
    out = {}
    for name, body in re.findall(r"const struct Tileset (gTileset_\w+)\s*=\s*\{(.*?)\};", headers, re.S):
        m = re.search(r"\.metatileAttributes\s*=\s*(gMetatileAttributes_\w+)", body)
        if m and m.group(1) in paths:
            data = open(os.path.join(root, paths[m.group(1)]), "rb").read()
            out[name] = list(struct.unpack(f"<{len(data) // 4}I", data))
    return out


def grid(root, layout, attrs, surfable, ledges):
    w, h = layout["width"], layout["height"]
    data = open(os.path.join(root, layout["blockdata_filepath"]), "rb").read()
    blocks = struct.unpack(f"<{w * h}H", data[: 2 * w * h])
    primary = attrs.get(layout["primary_tileset"], [])
    secondary = attrs.get(layout["secondary_tileset"], [])
    cells = bytearray(w * h)
    elevation = bytearray(w * h)
    spins = []
    behaviors = [0] * (w * h)
    for i, b in enumerate(blocks):
        metatile, collision = b & 0x3FF, (b >> 10) & 3
        elevation[i] = b >> 12
        if metatile < NUM_METATILES_IN_PRIMARY:
            a = primary[metatile] if metatile < len(primary) else 0
        else:
            j = metatile - NUM_METATILES_IN_PRIMARY
            a = secondary[j] if j < len(secondary) else 0
        behavior, encounter = a & 0x1FF, (a >> 24) & 7
        behaviors[i] = behavior
        c = 0
        if collision or behavior == WATERFALL or behavior in CURRENTS:
            c |= 1
        if behavior in surfable:
            c |= 2
        if encounter == 1:
            c |= 4
        if encounter == 2:
            c |= 8
        if behavior == COUNTER:
            c |= 0x80  # people can be talked to across it
        lj = ledges.get(behavior, 0)
        if isinstance(lj, str):
            spins.append([i % w, i // w, lj])
        else:
            c |= lj << 4
        cells[i] = c
    # Heights (0 and 15: any): walking between two other heights is blocked (cave platforms).
    elev = base64.b64encode(bytes(elevation)).decode() if len(set(elevation) - {0, 15}) > 1 else ""
    return w, h, base64.b64encode(bytes(cells)).decode(), spins, behaviors, elev


def all_scripts(root):
    """Script label -> its body, from every map's scripts.inc and data/scripts."""
    scripts = {}
    for f in glob.glob(os.path.join(root, "data", "maps", "*", "scripts.inc")) + \
            glob.glob(os.path.join(root, "data", "scripts", "*.inc")):
        text = open(f, encoding="utf-8").read()
        for m in re.finditer(r"^(\w+)::\n(.*?)(?=^\w+::|\Z)", text, re.S | re.M):
            scripts[m.group(1)] = m.group(2)
    return scripts


def flag_opens(root, scripts, map_dir):
    """[[flag, opened, closed]]: tiles ([[x, y], ...]) a map's on-load script makes walkable
    (setmetatile ..., 0) or blocks (..., 1) while a flag is set, like Lt. Surge's beams once
    both switches are found, or the Pokémon Mansion's doors."""
    path = os.path.join(root, "data", "maps", map_dir, "scripts.inc")
    if not os.path.exists(path):
        return []
    text = open(path, encoding="utf-8").read()
    alias = dict(re.findall(r"^\.equ\s+(\w+),\s*(\w+)", text, re.M))
    with open(os.path.join(root, "data", "maps", map_dir, "map.json"), encoding="utf-8") as f:
        warp_tiles = {(w["x"], w["y"]) for w in json.load(f).get("warp_events", [])}
    out = []
    for label in re.findall(r"map_script MAP_SCRIPT_ON_LOAD,\s*(\w+)", text):
        conds = re.findall(r"call_if_set\s+(\w+),\s*(\w+)", scripts.get(label, ""))
        # call_if_unset FLAG, X: X runs until the flag is set (the Game Corner hides the Rocket
        # Hideout's stairs until the poster's switch is pushed). Kept as "!FLAG".
        conds += [("!" + f, c) for f, c in re.findall(r"call_if_unset\s+(\w+),\s*(\w+)", scripts.get(label, ""))]
        # call_if_ne VAR, N, X: X runs while VAR isn't N (Victory Road's rock barriers, until a
        # boulder is on the floor switch); call_if_ge (Mt. Ember's cave, once Celio asks for
        # the Ruby) and the rest likewise. Kept as "VAR_NAME!=N", "VAR_NAME>=N"...
        conds += [(f"{v}{VAR_OPS[op]}{n}", c) for op, v, n, c in
                  re.findall(r"call_if_(ne|eq|ge|le|gt|lt)\s+(VAR_\w+),\s*(\d+),\s*(\w+)", scripts.get(label, ""))]
        for flag, callee in conds:
            body, seen, todo = "", set(), [callee]
            while todo:  # the script and whatever it calls (OnLoadOpenDoor1 -> OpenDoor1)
                name = todo.pop()
                if name in seen:
                    continue
                seen.add(name)
                body += scripts.get(name, "")
                todo += re.findall(r"^\s*call\s+(\w+)", scripts.get(name, ""), re.M)
            sets = re.findall(r"setmetatile\s+(\d+),\s*(\d+),\s*\w+,\s*(\w+)", body)
            opened = [[int(x), int(y)] for x, y, c in sets if c in ("0", "FALSE")]
            closed = [[int(x), int(y)] for x, y, c in sets if c in ("1", "TRUE")]
            if opened or closed:
                neg = flag.startswith("!")
                flag = flag.lstrip("!")
                if neg and not any(t in warp_tiles for t in map(tuple, opened)):
                    continue  # only hidden stairs: Silph Co.'s doors open with the Card Key (A at them)
                out.append([("!" if neg else "") + alias.get(flag, flag), opened, closed])
    return out


VAR_OPS = {"ne": "!=", "eq": "==", "ge": ">=", "le": "<=", "gt": ">", "lt": "<"}


WATERFALL = -1


def object_trainer(scripts, label):
    """(trainer constant without TRAINER_, double battle?) if the person's script battles them."""
    m = re.search(r"\btrainerbattle(\w*)\s+TRAINER_(\w+)", scripts.get(label, ""))
    if not m:
        return "", False
    return m.group(2), "double" in m.group(1)


def gate_scripts(root, scripts):
    """Trigger scripts that turn the player back ("You can't go through yet"): story gates."""

    def body(name, depth=0, seen=None):
        seen = seen if seen is not None else set()
        if name in seen:
            return ""
        seen.add(name)
        out = scripts.get(name, "")
        if depth < 3:
            for callee in re.findall(r"\b(?:call|goto)(?:_if_\w+\s+[\w,\s]+?,)?\s*(\w*EventScript_\w+)", out):
                out += "\n" + body(callee, depth + 1, seen)
        return out

    gates = set()
    for name in scripts:
        b = body(name)
        if re.search(r"applymovement (?:LOCALID_PLAYER|OBJ_EVENT_ID_PLAYER), \w*(?:Walk|Step|Push|Back)\w*", b) \
                and "trainerbattle" not in b:
            gates.add(name)
    return gates


def warp_id(v):
    try:
        return int(str(v), 0)
    except ValueError:
        return -1


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    root = sys.argv[1]
    surfable, ledges = behaviors(root)
    scripts = all_scripts(root)
    gates = gate_scripts(root, scripts)
    attrs = tileset_attributes(root)
    layouts = {l["id"]: l for l in json.loads(read(root, "data/layouts/layouts.json"))["layouts"] if "id" in l}
    maps = {}
    id_to_name = {}
    files = sorted(glob.glob(os.path.join(root, "data", "maps", "*", "map.json")))
    raw = [json.load(open(f, encoding="utf-8")) for f in files]
    for d in raw:
        id_to_name[d["id"]] = d["name"]
    for d in raw:
        layout = layouts.get(d["layout"])
        if layout is None or "blockdata_filepath" not in layout:
            continue
        w, h, cells, spins, tile_behaviors, elev = grid(root, layout, attrs, surfable, ledges)
        landing = lambda e: 0 <= e["x"] < w and 0 <= e["y"] < h and tile_behaviors[e["y"] * w + e["x"]] not in WARP_BEHAVIORS  # noqa: E731
        map_dir = os.path.basename(os.path.dirname(files[raw.index(d)]))
        maps[d["name"]] = {
            "w": w, "h": h, "grid": cells, "elevation": elev,
            "opens": flag_opens(root, scripts, map_dir),
            "spins": spins,  # [x, y, R/L/U/D (arrow) or S (stop)]
            # dest_warp -1: a dynamic warp (back to wherever you came from: elevators, some exits)
            # [x, y, dest map, dest warp index (-1: dynamic), landing only (no way out from it),
            #  arrow (the direction an arrow warp leaves by; walking across it otherwise is fine),
            #  step only (a ladder, a cave mouth: standing on it, no press uses it)]
            "warps": [[e["x"], e["y"], id_to_name.get(e["dest_map"], e["dest_map"]), warp_id(e["dest_warp_id"]), landing(e),
                       arrow(tile_behaviors, w, h, e), step_only(tile_behaviors, w, h, e)]
                      for e in d.get("warp_events") or []],
            "connections": [[c["direction"], c["offset"], id_to_name.get(c["map"], c["map"])]
                            for c in d.get("connections") or []],
            # [local id, x, y, script, hide flag, trainer (TRAINER_ without the prefix, or ""), double battle]
            # [local id, x, y, script, hide flag, trainer, double battle, reveal flag (a boulder
            #  that drops down a hole clears it: Victory Road's twin on the floor below)]
            "objects": [[o.get("local_id", ""), o["x"], o["y"], o.get("script", ""), o.get("flag", "0"),
                         *object_trainer(scripts, o.get("script", "")),
                         str(o.get("trainer_type", "")) if str(o.get("trainer_type", "")).startswith("FLAG_") else ""]
                        for o in d.get("object_events") or [] if "x" in o],
            # Holes a boulder drops through (MB_FALL_WARP)
            "holes": [[i % w, i // w] for i, b in enumerate(tile_behaviors) if b == FALL_WARP],
            # [x, y, type, script, the way the player must face (BG_EVENT_PLAYER_FACING_...)]
            "signs": [[b["x"], b["y"], b.get("type", ""), b.get("script", ""),
                       b.get("player_facing_dir", "").removeprefix("BG_EVENT_PLAYER_FACING_")]
                      for b in d.get("bg_events") or []]
                     # PCs (MB_PC, GetInteractedMetatileScript): read like a sign, from below
                     + [[i % w, i // w, "pc", "EventScript_PC", "NORTH"]
                        for i, b in enumerate(tile_behaviors) if b == PC],
            # [x, y, var, value, script, gate]: the script runs when var == value; a gate turns you back
            "triggers": [[c["x"], c["y"], c.get("var", ""), str(c.get("var_value", "")), c.get("script", ""),
                          c.get("script", "") in gates]
                         for c in d.get("coord_events") or [] if c.get("type") != "weather"],
        }
    # counter_bit: cells mark counters (0x80); older data didn't, so anything WALL was one
    json.dump({"maps": maps, "counter_bit": True}, sys.stdout, separators=(",", ":"))
    print(f"{len(maps)} maps", file=sys.stderr)


if __name__ == "__main__":
    main()
