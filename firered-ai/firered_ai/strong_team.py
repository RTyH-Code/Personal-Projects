"""An overpowered party for continuity runs (--strong-team).

With the hack's harder bosses the playtester's simple battling can't get far,
so a continuity run swaps in a strong party once the starter is received. Fights
then never block it, and the run checks the story, scripts and hack features
from start to finish. Difficulty is left to the balance bot (tools/balance).

The party file is the game's own 600 bytes of gPlayerParty (six 100-byte
Pokémon), e.g. dumped from a run where the game built them. Each Pokémon is
re-signed with the player's Trainer ID and name, so it counts as theirs and
obeys whatever badges they have. Its data stays encrypted and checksummed the
way the game expects.
"""

from __future__ import annotations

import struct

from . import ram
from .ram import BOX_OT_ID, BOX_PERSONALITY, BOX_SECURE, MON_SIZE, SB1_VARS, VARS_START, _u32

BOX_OT_NAME = 0x14  # 7 bytes
SB2_PLAYER_NAME = 0x0  # 8 bytes
SB2_TRAINER_ID = 0xA  # 4 bytes


def resign(raw: bytes, ot_id: int, ot_name: bytes) -> bytes:
    """One Pokémon with a new Trainer ID and name, its secure data re-encrypted to match."""
    personality, old_ot = struct.unpack_from("<II", raw, BOX_PERSONALITY)
    old_key, new_key = personality ^ old_ot, personality ^ ot_id
    words = struct.unpack_from("<12I", raw, BOX_SECURE)
    out = bytearray(raw)
    struct.pack_into("<12I", out, BOX_SECURE, *(w ^ old_key ^ new_key for w in words))
    struct.pack_into("<I", out, BOX_OT_ID, ot_id)
    out[BOX_OT_NAME:BOX_OT_NAME + 7] = ot_name[:7]
    return bytes(out)


def inject(emu, addresses: dict, party: bytes) -> None:
    """Replace the player's party with `party` (whole Pokémon, 100 bytes each)."""
    sb2 = _u32(emu.read, addresses["gSaveBlock2Ptr"])
    name = emu.read(sb2 + SB2_PLAYER_NAME, 8)
    ot_id = struct.unpack("<I", emu.read(sb2 + SB2_TRAINER_ID, 4))[0]
    n = min(6, len(party) // MON_SIZE)
    data = b"".join(resign(party[i * MON_SIZE:(i + 1) * MON_SIZE], ot_id, name) for i in range(n))
    data = data.ljust(6 * MON_SIZE, b"\0")
    memory = emu.env.data.memory
    base = addresses["gPlayerParty"]
    for i, b in enumerate(data):
        memory.assign(base + i, "|u1", b)
    memory.assign(addresses["gPlayerPartyCount"], "|u1", n)
    emu._invalidate()


def wanted(s, game) -> bool:
    """Swap the party in now: the starter has been received, no battle is on, and the
    party isn't already the strong one."""
    f = game.flags.get("SYS_POKEMON_GET")
    return (s.valid and not s.in_battle and f is not None and s.flag(f) and bool(s.party)
            and max(m.level for m in s.party) < 100)


def worn(s) -> bool:
    """The strong party needs a top-up (out of battle): someone hurt, fainted, poisoned, or a
    move nearly out of PP. Continuity runs go hours without a Pokémon Center otherwise."""
    if not s.valid or s.in_battle or not s.party or min(m.level for m in s.party) < 100:
        return False
    return any(m.hp < m.max_hp or m.status or (m.pp and min(m.pp) <= 2) for m in s.party)


def keep_repel(emu, addresses: dict, game, s) -> None:
    """Keep a Repel going, so wild battles don't eat a continuity run's presses."""
    var = game.vars.get("REPEL_STEP_COUNT")
    if var is None or not s.valid or s.in_battle or s.var(var) >= 50:
        return
    sb1 = _u32(emu.read, addresses["gSaveBlock1Ptr"])
    a = sb1 + SB1_VARS + 2 * (var - VARS_START)
    emu.env.data.memory.assign(a, "|u1", 200)
    emu.env.data.memory.assign(a + 1, "|u1", 0)
    emu._invalidate()


DEX_FILL = 80  # Kanto entries marked caught after the Hall of Fame (Oak's National Dex wants 60)


def fill_dex(emu, addresses: dict, game, s) -> bool:
    """After the Hall of Fame, mark the first Kanto Pokédex entries seen and caught, so Oak
    hands over the National Pokédex (60 caught) and the Sevii story can go on: a continuity
    run with the strong party doesn't catch anything. True if it wrote anything."""
    clear = game.flags.get("SYS_GAME_CLEAR")
    if clear is None or not s.valid or s.in_battle or not s.flag(clear) or s.dex_owned >= 60:
        return False
    sb2 = _u32(emu.read, addresses["gSaveBlock2Ptr"])
    lay = game.layout
    for off in (lay["sb2_dex_owned"], lay["sb2_dex_seen"]):
        flags = bytearray(emu.read(sb2 + off, (DEX_FILL + 7) // 8))
        for n in range(DEX_FILL):
            flags[n // 8] |= 1 << (n % 8)
        for i, v in enumerate(flags):
            emu.env.data.memory.assign(sb2 + off + i, "|u1", v)
    emu._invalidate()
    return True


def _set_bit(emu, base: int, n: int, on: bool) -> None:
    a = base + n // 8
    v = emu.read(a, 1)[0]
    emu.env.data.memory.assign(a, "|u1", v | 1 << (n % 8) if on else v & ~(1 << (n % 8)))
    emu._invalidate()


def assist_story(emu, addresses: dict, game, s) -> bool:
    """Vanilla Sevii steps a continuity run takes as read, once the Rainbow Pass is in hand
    (the hack changes neither, and the bot can't do them):
    - Ruin Valley: Cut from the party menu, facing the Dotted Hole's braille.
    - Icefall Cave: Lorelei and the Rockets, past thin ice and a waterfall (the scene's
      outcome: the Rockets and the Ruin Valley scientist gone, Lorelei home).
    Doors and people change when their map next loads. True if it wrote anything."""
    from .ram import SB1_FLAGS
    rainbow = game.flags.get("SYS_SEVII_MAP_4567")
    if rainbow is None or not s.valid or s.in_battle or not s.flag(rainbow):
        return False
    sb1 = _u32(emu.read, addresses["gSaveBlock1Ptr"])
    wrote = False
    n = game.flags.get("USED_CUT_ON_RUIN_VALLEY_BRAILLE")
    if n is not None and not s.flag(n):
        _set_bit(emu, sb1 + SB1_FLAGS, n, True)
        wrote = True
    v = game.vars.get("MAP_SCENE_ICEFALL_CAVE_BACK")
    if v is not None and s.var(v) < 1:  # once, as the scene does it
        for name, on in (("HIDE_ICEFALL_CAVE_ROCKETS", True), ("HIDE_ICEFALL_CAVE_LORELEI", True),
                         ("HIDE_RUIN_VALLEY_SCIENTIST", True), ("HIDE_LORELEI_IN_HER_HOUSE", False)):
            f = game.flags.get(name)
            if f is not None:
                _set_bit(emu, sb1 + SB1_FLAGS, f, on)
        a = sb1 + SB1_VARS + 2 * (v - VARS_START)
        emu.env.data.memory.assign(a, "|u1", 1)
        emu.env.data.memory.assign(a + 1, "|u1", 0)
        emu._invalidate()
        wrote = True
    return wrote


def set_money(emu, addresses: dict, game, amount: int) -> None:
    """Set the player's money (stored XOR the save's encryption key)."""
    lay = {**ram.VANILLA_LAYOUT, **(game.layout or {})}
    sb1 = int.from_bytes(emu.read(addresses["gSaveBlock1Ptr"], 4), "little")
    sb2 = int.from_bytes(emu.read(addresses["gSaveBlock2Ptr"], 4), "little")
    key = int.from_bytes(emu.read(sb2 + lay["sb2_encryption_key"], 4), "little")
    emu.env.data.memory.assign(sb1 + ram.SB1_MONEY, "<u4", (amount ^ key) & 0xFFFFFFFF)
    emu._invalidate()


def warp(emu, addresses: dict, group: int, num: int, x: int, y: int) -> None:
    """Put the player at (x, y) on map (group, num), the way a debug menu's warp does it: set
    the warp destination (struct WarpData, warp id -1 for the coordinates) and load the map
    through CB2_LoadMap. Needs "sWarpDestination" and "CB2_LoadMap" in `addresses` (the
    release's pokefirered.elf: `arm-none-eabi-nm`)."""
    _load_at(emu, addresses, group, num, x, y)
    lock = addresses.get("s_lock_field_controls")
    if lock is not None:
        # Warped off a Seafoam current or out of the water, the new map can load with the field
        # controls still locked, and the player can't turn, walk or talk (Zapdos, R52 stretch 11).
        # A real player can't leave like that; a second warp from the new map loads it clean.
        emu.press((), 240)
        if emu.read(lock, 1)[0]:
            _load_at(emu, addresses, group, num, x, y)


def _load_at(emu, addresses: dict, group: int, num: int, x: int, y: int) -> None:
    m = emu.env.data.memory
    sb1 = _u32(emu.read, addresses["gSaveBlock1Ptr"])
    # WarpIntoMap's work before the load: the destination becomes the save's location
    # (SaveBlock1.location, read by LoadMapFromWarp) and the player's position (SaveBlock1.pos).
    for a in (addresses["sWarpDestination"], sb1 + ram.SB1_LOCATION):
        for off, v in ((0, group), (1, num), (2, 0xFF)):
            m.assign(a + off, "|u1", v & 0xFF)
        m.assign(a + 4, "<i2", x)
        m.assign(a + 6, "<i2", y)
    m.assign(sb1 + ram.SB1_POS, "<i2", x)
    m.assign(sb1 + ram.SB1_POS + 2, "<i2", y)
    m.assign(addresses["gMain"] + 4, "<u4", addresses["CB2_LoadMap"] | 1)  # callback2, Thumb
    emu._invalidate()


# The hack's one-time legendaries (data/scripts/hack_legendaries.inc) and Mewtwo: map, the
# Pokémon's tile, its "caught" flag. The assist lands the player beside one still to meet.
LEGEND_SPOTS = [
    ("ENTEI", "MtEmber_Exterior", 34, 21), ("SUICUNE", "TwoIsland_CapeBrink", 12, 36),
    ("REGIROCK", "SevenIsland_TanobyRuins_LiptooChamber", 11, 8),
    ("REGICE", "SevenIsland_TanobyRuins_WeepthChamber", 10, 8),
    ("REGISTEEL", "SevenIsland_TanobyRuins_DilfordChamber", 10, 8),
    ("KYOGRE", "SeafoamIslands_B3F", 20, 14), ("GROUDON", "MtEmber_RubyPath_B3F", 13, 3),
    ("RAYQUAZA", "SevenIsland_SevaultCanyon", 13, 4), ("LATIAS", "SixIsland_OutcastIsland", 10, 22),
    ("LATIOS", "FiveIsland_MemorialPillar", 12, 4), ("JIRACHI", "MtMoon_B2F", 11, 3),
    ("MEW", "PokemonMansion_B1F", 6, 4), ("CELEBI", "ViridianForest", 36, 16),
    ("RAIKOU", "PowerPlant", 40, 17),
]
MEWTWO_SPOT = ("MEWTWO", "CeruleanCave_B1F", 7, 12)
# The legendary birds: knocked out, each must be back on returning (R50), then caught.
BIRD_SPOTS = [("ARTICUNO", "SeafoamIslands_B4F", 9, 2), ("ZAPDOS", "PowerPlant", 5, 11),
              ("MOLTRES", "MtEmber_Summit", 9, 6)]
BIRDS = {b[0] for b in BIRD_SPOTS}
# Areas no playthrough had entered (all runs to R49), each with a tile inside its entrance.
AREAS = [("FourIsland", 18, 21), ("FourIsland_IcefallCave_Entrance", 17, 29),
         ("FiveIsland_LostCave_Entrance", 5, 7), ("FiveIsland_ResortGorgeous", 64, 14),
         ("FiveIsland_WaterLabyrinth", 7, 6), ("TrainerTower_Lobby", 9, 3), ("SilphCo_6F", 14, 3),
         ("SilphCo_8F", 16, 3), ("SilphCo_10F", 6, 3), ("Route18", 41, 8),
         ("ThreeIsland_DunsparceTunnel", 3, 3), ("SaffronCity_Dojo", 5, 13)]
# The S.S. Anne's cabins, kitchen, basement and deck, which no playthrough had entered (it
# goes from the rival to the Captain): a visit each once the S.S. Ticket is in the bag,
# before Cut, while the ship is still in port.
SS_ANNE_AREAS = [("SSAnne_1F_Corridor", 5, 9), ("SSAnne_Kitchen", 3, 2), ("SSAnne_B1F_Corridor", 2, 3),
                 ("SSAnne_2F_Corridor", 18, 11), ("SSAnne_3F_Corridor", 3, 2), ("SSAnne_Deck", 15, 8)]
LEGEND_WARP_TRIES = 3  # warps to one legend before it's left to the bot
# --tower-assist: a Trainer Tower climb after the Champion. Every floor has the same
# tiles: its battle trigger at (10, 13) (doubles at (9, 12) and (9, 13)), stairs up at
# (15, 6) taken by pressing LEFT on them, and the Owner at (9, 7) on the Roof.
TOWER_MODES = ["SINGLE", "DOUBLE", "KNOCKOUT", "MIXED"]  # the lobby's challenge menu, in order
TOWER_RECORDS = 0x3D38  # SaveBlock1.trainerTower[4]: timer, bestTime, floorsCleared, ... (12 bytes each)


def _walk(emu, d: str, n: int = 1) -> None:
    for _ in range(n):
        emu.press((d,), 16)
        emu.press((), 8)


def _mash(emu, n: int, gap: int = 60) -> None:
    for _ in range(n):
        emu.press(("A",), 6)
        emu.press((), gap)


def tower_record(emu, addresses: dict, mode: int) -> dict:
    """That challenge's record in the save: best time (frames) and floors cleared."""
    sb1 = _u32(emu.read, addresses["gSaveBlock1Ptr"])
    b = emu.read(sb1 + TOWER_RECORDS + 12 * mode, 12)
    return {"best": int.from_bytes(b[4:8], "little"), "floors": b[8]}


def tower_start(emu, addresses: dict, game, mode: int) -> None:
    """From anywhere: land in the lobby below the counter, step onto its entry trigger, say
    YES, pick the challenge (`mode`, an index into TOWER_MODES), and take the stairs to 1F."""
    # Outside first, below the door: arriving there ends any challenge left behind (the
    # island's map script resets the lobby's entry trigger). A player always walks out that
    # way; the assists' warps leave mid-climb, and the counter then never asks again (R52
    # stretch 11: "the KNOCKOUT challenge didn't start", five times).
    outside = next(k for k, m in game.maps.items() if m["name"] == "SevenIsland_TrainerTower")
    warp(emu, addresses, *outside, 58, 8)
    emu.press((), 200)
    lobby = next(k for k, m in game.maps.items() if m["name"] == "TrainerTower_Lobby")
    warp(emu, addresses, *lobby, 9, 8)
    emu.press((), 240)
    emu.press(("UP",), 20)
    emu.press((), 90)
    _mash(emu, 4)  # welcome, the floors, "challenge the waiting trainers?" YES
    for _ in range(mode):
        emu.press(("DOWN",), 6)
        emu.press((), 20)
    _mash(emu, 6)  # the challenge, then "get set... go!"
    _walk(emu, "UP", 5)
    _walk(emu, "RIGHT")  # the lobby's stairs to 1F
    emu.press((), 200)


def tower_trigger(emu, addresses: dict, map_id) -> None:
    """Land left of the floor's battle trigger and walk onto it; the trainer comes over."""
    warp(emu, addresses, *map_id, 8, 13)
    emu.press((), 200)
    _walk(emu, "RIGHT", 2)
    emu.press((), 60)
    for _ in range(8):
        emu.press(("A",), 6)
        emu.press((), 40)


def tower_stairs(emu, addresses: dict, map_id) -> None:
    """Take the floor's stairs up: stand on them and press LEFT."""
    warp(emu, addresses, *map_id, 15, 6)
    emu.press((), 200)
    emu.press(("LEFT",), 16)
    emu.press((), 200)


def tower_owner(emu, addresses: dict, map_id) -> None:
    """On the Roof: talk to the Owner, through the prize and the time."""
    warp(emu, addresses, *map_id, 9, 8)
    emu.press((), 200)
    emu.press(("UP",), 4)
    emu.press((), 20)
    _mash(emu, 16, 70)


def tower_elevator(emu, addresses: dict, game) -> None:
    """From the Roof: into the elevator, choose the lobby (one below the Roof) and ride down."""
    roof = next(k for k, m in game.maps.items() if m["name"] == "TrainerTower_Roof")
    warp(emu, addresses, *roof, 13, 6)
    emu.press((), 200)
    _walk(emu, "UP")
    emu.press((), 200)
    elev = next(k for k, m in game.maps.items() if m["name"] == "TrainerTower_Elevator")
    warp(emu, addresses, *elev, 1, 2)  # beside its floor panel
    emu.press((), 200)
    emu.press(("LEFT",), 4)
    emu.press((), 20)
    emu.press(("A",), 6)
    emu.press((), 90)
    emu.press(("DOWN",), 6)
    emu.press((), 20)
    emu.press(("A",), 6)
    emu.press((), 600)


FACE = {(0, 1): "UP", (-1, 0): "RIGHT", (1, 0): "LEFT", (0, -1): "DOWN"}  # landing offset -> facing


def legend_spot(name):
    return next(sp for sp in LEGEND_SPOTS + BIRD_SPOTS + [MEWTWO_SPOT] if sp[0] == name)


def talk_to_legend(emu, name, x, y) -> None:
    """Beside the legend after a warp: face it and press A through its cry to the battle
    (the script waits for a button after the cry)."""
    _n, _m, lx, ly = legend_spot(name)
    d = FACE[(x - lx, y - ly)]
    emu.press((d,), 4)
    emu.press((), 20)
    for _ in range(5):
        emu.press(("A",), 6)
        emu.press((), 80)


def give_item(emu, addresses: dict, game, pocket: str, item: int, qty: int) -> bool:
    """Put `qty` of `item` in a bag pocket (quantities are stored XOR the save's key): the
    item's own slot if it has one, else the first free one. False when the pocket is full."""
    lay = {**ram.VANILLA_LAYOUT, **(game.layout or {})}
    sb1 = int.from_bytes(emu.read(addresses["gSaveBlock1Ptr"], 4), "little")
    sb2 = int.from_bytes(emu.read(addresses["gSaveBlock2Ptr"], 4), "little")
    key = int.from_bytes(emu.read(sb2 + lay["sb2_encryption_key"], 4), "little")
    off, slots = lay["sb1_bag_pockets"][pocket]
    data = emu.read(sb1 + off, 4 * slots)
    ids = [int.from_bytes(data[4 * j:4 * j + 2], "little") for j in range(slots)]
    slot = ids.index(item) if item in ids else (ids.index(0) if 0 in ids else None)
    if slot is None:
        return False
    emu.env.data.memory.assign(sb1 + off + 4 * slot, "<u2", item)
    emu.env.data.memory.assign(sb1 + off + 4 * slot + 2, "<u2", (qty ^ key) & 0xFFFF)
    emu._invalidate()
    return True


def legend_species(game, name: str):
    return next((int(k) for k, v in game.p["species"].items() if v == name), None)


def legend_gone(game, s, name: str) -> bool:
    """The flag that keeps a legend away once its battle is over: caught (HACK_CAUGHT_X), or
    for Mewtwo, fought (caught or beaten, R40)."""
    f = f"FOUGHT_{name}" if name == "MEWTWO" or name in BIRDS else f"HACK_CAUGHT_{name}"
    return f in game.flags and s.flag(game.flags[f])


def legend_target(game, world, s, tries: dict):
    """The next legend to meet and the tile to land on: (name, group, num, x, y), or None.
    Each one still uncaught after the Champion, then Mewtwo after the round 2 Champion (R40)."""
    if not s.valid or s.in_battle or not s.flag(game.flags["SYS_GAME_CLEAR"]):
        return None
    spots = [sp for sp in BIRD_SPOTS + LEGEND_SPOTS if not legend_gone(game, s, sp[0])]
    end, fought = game.flags.get("HACK_TRUE_ENDGAME"), game.flags.get("FOUGHT_MEWTWO")
    if end is not None and s.flag(end) and fought is not None and not s.flag(fought):
        spots.append(MEWTWO_SPOT)
    ids = {m["name"]: (g, n) for (g, n), m in game.maps.items()}
    for name, map_name, x, y in spots:
        if tries.get(name, 0) >= LEGEND_WARP_TRIES or map_name not in ids or map_name not in world.maps:
            continue
        md = world.maps[map_name]
        for dx, dy in ((0, 1), (-1, 0), (1, 0), (0, -1)):  # below it first: face up and talk
            c = md.cell(x + dx, y + dy)
            if c is not None and not c & 3:  # WALL | WATER
                return (name, *ids[map_name], x + dx, y + dy)
    return None


def area_target(game, s, done: set):
    """The next area no playthrough had entered, to warp to: after the Champion (AREAS), or the
    S.S. Anne with the S.S. Ticket before Cut: (map, group, num, x, y), or None once each has had
    its visit."""
    if not s.valid or s.in_battle:
        return None
    if s.flag(game.flags["SYS_GAME_CLEAR"]):
        areas = AREAS
    elif s.item_count(game.item("SS_TICKET")) and not s.flag(game.flags["GOT_HM01"]):
        areas = SS_ANNE_AREAS
    else:
        return None
    ids = {m["name"]: (g, n) for (g, n), m in game.maps.items()}
    for name, x, y in areas:
        if name not in done and name in ids:
            return (name, *ids[name], x, y)
    return None
