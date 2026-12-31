"""Reading Pokémon FireRed's RAM.

Addresses are for FireRed (US, game code BPRE). They were checked against
pret/pokefirered, and are the same in v1.0 and v1.1: the two revisions
differ only in code and text, never in what's in RAM.

Some save offsets depend on the number of species, which the FireRed QoL +
Hard hack raises. Those come from the game profile (firered_ai/game.py,
generated from the source by tools/game_data.py). The global addresses below
hold for the hack too: its new RAM data is linked after them.

If you play a different hack, generate an address file from its linker map:
    python tools/symbols_from_map.py pokefirered.map > addresses.json
and pass it with --addresses.
"""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass, field
from typing import Callable

Reader = Callable[[int, int], bytes]  # (address, size) -> bytes

DEFAULT_ADDRESSES = {
    "gMain": 0x030030F0,
    "gSaveBlock1Ptr": 0x03005008,
    "gSaveBlock2Ptr": 0x0300500C,
    "gPlayerPartyCount": 0x02024029,
    "gPlayerParty": 0x02024284,
    "gEnemyParty": 0x0202402C,
    "gBattleTypeFlags": 0x02022B4C,
}

# Offsets inside structs (include/global.h, include/main.h, include/pokemon.h).
MAIN_HELD_KEYS_RAW = 0x28  # u16, updated by the game's main loop each frame
MAIN_IN_BATTLE = 0x439  # bit 1
SB1_POS = 0x0  # s16 x, s16 y
SB1_LOCATION = 0x4  # s8 mapGroup, s8 mapNum
SB1_MONEY = 0x290  # u32, XOR with SaveBlock2.encryptionKey
SB1_FLAGS = 0xEE0
SB1_VARS = 0x1000
NUM_FLAG_BYTES = 0x120
OBJECT_EVENT_SIZE = 0x24  # struct ObjectEvent (include/global.fieldmap.h)
OBJECT_EVENTS_COUNT = 16
MAP_OFFSET = 7  # object coordinates count from 7 tiles outside the map
VARS_START = 0x4000

# Vanilla values of the offsets that move with the species count.
VANILLA_LAYOUT = {
    "dex_flag_bytes": 52,
    "sb2_dex_owned": 0x28,
    "sb2_dex_seen": 0x5C,
    "sb2_encryption_key": 0xF20,
    "sb1_bag_pockets": {"items": [0x310, 42], "key_items": [0x3B8, 30], "poke_balls": [0x430, 13],
                        "tm_hm": [0x464, 58], "berries": [0x54C, 43]},
    "dex_count": 386,
}
# Kept for older code and tests: the vanilla layout.
SB2_DEX_OWNED = VANILLA_LAYOUT["sb2_dex_owned"]
SB2_DEX_SEEN = VANILLA_LAYOUT["sb2_dex_seen"]
SB2_ENCRYPTION_KEY = VANILLA_LAYOUT["sb2_encryption_key"]
DEX_FLAG_BYTES = VANILLA_LAYOUT["dex_flag_bytes"]

FLAG_BADGE01 = 0x820  # FLAG_BADGE01_GET .. FLAG_BADGE08_GET are consecutive
FLAG_SYS_POKEMON_GET = 0x828
FLAG_SYS_POKEDEX_GET = 0x829
FLAG_SYS_GAME_CLEAR = 0x82C  # set when you enter the Hall of Fame
FLAG_SYS_NATIONAL_DEX = 0x840

BATTLE_TYPE_DOUBLE = 1 << 0
BATTLE_TYPE_TRAINER = 1 << 3

MON_SIZE = 100
BOX_PERSONALITY, BOX_OT_ID, BOX_FLAGS, BOX_CHECKSUM, BOX_SECURE = 0x00, 0x04, 0x13, 0x1C, 0x20
MON_STATUS = 0x50
MON_LEVEL = 0x54
MON_HP = 0x56
MON_MAX_HP = 0x58
MON_STATS = 0x5A  # attack, defense, speed, sp. attack, sp. defense (u16 each)

# For personality % 24: the position (0-3) of the Growth, Attacks, EVs and
# Misc substructures. Copied from GetSubstruct's SUBSTRUCT_CASE table in
# src/pokemon.c.
SUBSTRUCT_POS = [
    (0, 1, 2, 3), (0, 1, 3, 2), (0, 2, 1, 3), (0, 3, 1, 2), (0, 2, 3, 1), (0, 3, 2, 1),
    (1, 0, 2, 3), (1, 0, 3, 2), (2, 0, 1, 3), (3, 0, 1, 2), (2, 0, 3, 1), (3, 0, 2, 1),
    (1, 2, 0, 3), (1, 3, 0, 2), (2, 1, 0, 3), (3, 1, 0, 2), (2, 3, 0, 1), (3, 2, 0, 1),
    (1, 2, 3, 0), (1, 3, 2, 0), (2, 1, 3, 0), (3, 1, 2, 0), (2, 3, 1, 0), (3, 2, 1, 0),
]
# The QoL + Hard hack marks fainted Nuzlocke Pokémon with bit 0 of
# unusedRibbons (DEAD_BIT in src/hack_challenge.c): bit 27 of the Misc ribbons word.
NUZLOCKE_DEAD_BIT = 1 << 27

EWRAM = range(0x02000000, 0x02040000)


def load_addresses(path: str | None) -> dict[str, int]:
    addrs = dict(DEFAULT_ADDRESSES)
    if path:
        with open(path) as f:
            for k, v in json.load(f).items():
                addrs[k] = int(v, 0) if isinstance(v, str) else int(v)
    return addrs


BATTLE_MON_PERSONALITY = 0x48  # struct BattlePokemon.personality
# struct PokemonSummaryScreenData (src/pokemon_summary_screen.c), offsets from the ARM compiler:
# the move picker that comes up when a fifth move wants in.
PSS_MODE, PSS_MOVE_IDS, PSS_CURRENT_MON = 0x3208, 0x3258, 0x3290
PSS_MODE_SELECT_MOVE = 2
TASK_SIZE, NUM_TASKS = 0x28, 16  # struct Task: func, isActive, prev, next, priority, data[16]
MENU_CURSOR_POS = 2  # struct Menu: left, top, cursorPos
PMI_ACTIONS, PMI_NUM_ACTIONS = 15, 23  # struct PartyMenuInternal: two pointers, a u32, windowId[3]
MAP_CURSOR_MOVE_COUNTER = 12  # struct MapCursor: x, y, spriteX, spriteY, the moves, moveCounter
# Teaching a TM from the START menu: which screen is up (by the task running its input) and its cursor.
TEACH_KEYS = ("g_tasks", "cb2_overworld", "task_start_menu", "s_start_menu_cursor_pos", "s_num_start_menu_items",
              "s_start_menu_order", "s_start_menu_callback", "start_cb_handle_input", "g_bag_menu_state",
              "task_bag_input", "task_bag_context", "s_tm_case_static", "task_tm_list", "task_tm_context",
              "task_party_choose", "task_replace_move_yes_no")
BAG_POCKET, BAG_ITEMS_ABOVE, BAG_CURSOR_POS = 6, 8, 14  # struct BagStruct: callback, location, bagOpen, pocket, [3], [3]
TM_CASE_ROW, TM_CASE_SCROLL = 8, 10  # sTMCaseStaticResources: selectedRow, scrollOffset
SHOP_KEYS = ("task_shop_menu", "task_buy_menu", "task_buy_how_many", "s_shop_data", "s_menu")
SHOP_ROW = 0x0C  # struct ShopData: selectedRow, scrollOffset
TASK_DATA = 8  # struct Task: data[16] after func, isActive, prev, next, priority
BATTLE_MENU_KEYS = ("g_battler_controller_funcs", "g_action_selection_cursor", "g_move_selection_cursor",
                    "battle_main_cb2", "input_choose_action", "input_choose_move", "input_choose_target")


@dataclass
class Mon:
    level: int
    hp: int
    max_hp: int
    status: int = 0
    species: int = 0
    exp: int = 0
    held_item: int = 0
    is_egg: bool = False
    bad_egg: bool = False  # the game's own "Bad Egg" flag
    checksum_ok: bool = True  # the encrypted data matches its checksum
    nuzlocke_dead: bool = False
    stats: tuple[int, ...] = ()
    raw_hp: int = 0  # current HP as stored, before clamping to max_hp
    personality: int = 0
    ot_id: int = 0
    moves: tuple[int, ...] = ()  # move numbers (0 = empty slot)
    pp: tuple[int, ...] = ()
    ivs: tuple[int, ...] = ()  # HP, Atk, Def, Speed, Sp. Atk, Sp. Def (the game's order)
    evs: tuple[int, ...] = ()  # HP, Atk, Def, Speed, Sp. Atk, Sp. Def

    def is_shiny(self, odds: int = 8) -> bool:
        p, t = self.personality, self.ot_id
        return ((t >> 16) ^ (t & 0xFFFF) ^ (p >> 16) ^ (p & 0xFFFF)) < odds


@dataclass
class GameState:
    valid: bool  # False until the save blocks exist (title screen, intro)
    map_group: int = 0
    map_num: int = 0
    x: int = 0
    y: int = 0
    in_battle: bool = False
    battle_type: int = 0
    party_cursor2: int = -1  # gPartyMenu.slotId2: where SWITCH's "Move to where?" points
    party_cursor: int = -1  # the party menu's highlighted slot, -1 if unknown
    party_menu_open: bool = False  # set by the explorer: in battle the party is then in battle order
    out_slots: tuple[int, ...] = ()  # party slots of our battlers, in field order (menu closed)
    out_personality: int | None = None  # the battle's own copy of our first battler
    enemy_slots: tuple[int, ...] = ()  # enemy party slots of the opposing battlers, in field order
    forget_moves: tuple[int, ...] = ()  # the move picker is up: the 4 known moves, then the new one
    forget_cursor: int = -1  # its cursor, 0-4 (4: the new move, i.e. don't learn it)
    forget_species: int = 0  # whose moves they are
    multichoice_open: bool = False  # a script's multichoice menu is up
    menu_cursor: int = -1  # its highlighted row (sMenu.cursorPos), -1 if unknown or closed
    battle_menu: str | None = None  # "action", "move" or "target" when a battler of ours waits on one
    battle_menu_battler: int = -1  # which of ours (0: the left / only one, 2: the right in doubles)
    battle_cursor: int = -1  # that menu's cursor: 0 1 / 2 3 (FIGHT BAG / POKéMON RUN, or the moves)
    battle_screen: bool = True  # False when the bag or party screen is over the battle
    evolving: bool = False  # the evolution scene is up (after a battle the battle is still "on")
    # Out of battle, the screen a TM is taught through: "overworld", "start", "bag", "bag_context",
    # "tm_list", "tm_context", "party_choose", "replace_yes_no", or None (text, a fade, another screen).
    ui_screen: str | None = None
    start_items: tuple[int, ...] = ()  # the START menu's rows (STARTMENU_* ids), top down
    start_cursor: int = -1
    bag_pocket: int = -1  # 0 Items, 1 Key Items, 2 Poké Balls
    bag_row: int = -1  # the highlighted row of that pocket's list
    tm_row: int = -1  # the TM Case list's highlighted row
    shop_cursor: int = -1  # the shop's BUY / SELL / SEE YA cursor
    pc_cursor: int = -1  # "pc_menu": the PC's WITHDRAW / DEPOSIT / ... cursor
    storage_cursor: tuple[int, int] | None = None  # "storage": (area, position); area 1 is the party
    naming: bool = False  # the naming screen is up (a nickname after a catch, the box names)
    in_field: bool = True  # gMain's callback is the overworld's (False on the title screen and its intro)
    field_locked: bool = False  # a script holds the player (text, a cutscene): START does nothing
    party_actions: tuple[int, ...] = ()  # "party_actions": a team member's menu (SUMMARY, FLY, ...)
    party_action_cursor: int = -1
    fly_cursor: tuple[int, int] | None = None  # "fly_map": the cursor's square, None while it moves
    buy_row: int = -1
    buy_count: int = 0  # how many, in the how-many box
    party: list[Mon] = field(default_factory=list)
    party_count: int = 0  # as the game stores it, before any sanity checks
    badges: int = 0  # bitmask, bit 0 = Boulder Badge
    money: int = 0
    raw_money: int = 0
    dex_owned: int = 0
    dex_seen: int = 0
    owned: frozenset[int] = frozenset()  # Pokédex numbers
    seen: frozenset[int] = frozenset()
    has_pokemon: bool = False
    has_pokedex: bool = False
    champion: bool = False
    national_dex: bool = False
    held_keys: int = 0  # gMain.heldKeysRaw
    flags: bytes = b""
    vars: bytes = b""  # story variables 0x4000-0x40FF
    bag: dict[str, list[tuple[int, int]]] = field(default_factory=dict)  # pocket -> [(item, quantity)]
    enemy: Mon | None = None  # the opposing lead, in battle
    enemy_party: list[Mon] = field(default_factory=list)  # the opposing team, in battle
    nuzlocke_areas: bytes = b""  # QoL + Hard: used-area bits
    vs_seeker_charge: int | None = None  # steps the VS Seeker has charged (100: ready); None: not read
    rematches: bytes = b""  # by object local id: nonzero where a trainer waits for a VS Seeker rematch
    # Live object events on the loaded map: (local id, spawn x, spawn y, x, y), map coordinates.
    objects: tuple = ()

    @property
    def map_id(self) -> tuple[int, int]:
        return (self.map_group, self.map_num)

    @property
    def badge_count(self) -> int:
        return bin(self.badges).count("1")

    @property
    def level_sum(self) -> int:
        return sum(m.level for m in self.party)

    @property
    def hp_fraction(self) -> float:
        max_hp = sum(m.max_hp for m in self.party)
        return sum(m.hp for m in self.party) / max_hp if max_hp else 0.0

    @property
    def all_fainted(self) -> bool:
        live = [m for m in self.party if not m.is_egg]
        return bool(live) and all(m.hp == 0 for m in live)

    @property
    def trainer_battle(self) -> bool:
        return self.in_battle and bool(self.battle_type & BATTLE_TYPE_TRAINER)

    def var(self, n: int) -> int:
        i = 2 * (n - VARS_START)
        return int.from_bytes(self.vars[i : i + 2], "little") if 0 <= i < len(self.vars) - 1 else 0

    def flag(self, n: int) -> bool:
        i = n // 8
        return i < len(self.flags) and bool(self.flags[i] >> (n % 8) & 1)

    @property
    def active(self) -> "Mon | None":
        """Our Pokémon in battle (else most likely: the first one that can still fight)."""
        if self.out_slots and not self.party_menu_open and self.out_slots[0] < len(self.party):
            mon = self.party[self.out_slots[0]]
            if mon.hp > 0:
                return mon
        return next((m for m in self.party if not m.is_egg and m.hp > 0), None)

    @property
    def active_enemy(self) -> "Mon | None":
        """The opposing Pokémon out. Trainers don't send theirs in party order (the Silph Co.
        rival sent Charizard, last, before Gyarados), so it's the battle's own index first."""
        for k in self.enemy_slots:
            if k < len(self.enemy_party) and self.enemy_party[k].hp > 0:
                return self.enemy_party[k]
        return next((m for m in self.enemy_party if m.hp > 0), self.enemy)

    def item_count(self, item: int) -> int:
        return sum(q for pocket in self.bag.values() for it, q in pocket if it == item)


def _u8(read: Reader, a: int) -> int:
    return read(a, 1)[0]


def _u32(read: Reader, a: int) -> int:
    return struct.unpack("<I", read(a, 4))[0]


def _dex_numbers(data: bytes, limit: int) -> frozenset[int]:
    return frozenset(n for n in (i * 8 + b + 1 for i, byte in enumerate(data) if byte for b in range(8) if byte >> b & 1)
                     if n <= limit)


def decode_mon(raw: bytes) -> Mon:
    """One 100-byte party Pokémon, with its encrypted data decrypted and checked."""
    personality, ot_id = struct.unpack_from("<II", raw, BOX_PERSONALITY)
    flags = raw[BOX_FLAGS]
    checksum = struct.unpack_from("<H", raw, BOX_CHECKSUM)[0]
    key = personality ^ ot_id
    words = struct.unpack_from("<12I", raw, BOX_SECURE)
    plain = struct.pack("<12I", *(w ^ key for w in words))
    ok = (sum(struct.unpack("<24H", plain)) & 0xFFFF) == checksum
    pos = SUBSTRUCT_POS[personality % 24]
    growth = plain[pos[0] * 12 : pos[0] * 12 + 12]
    attacks = plain[pos[1] * 12 : pos[1] * 12 + 12]
    effort = plain[pos[2] * 12 : pos[2] * 12 + 12]
    misc = plain[pos[3] * 12 : pos[3] * 12 + 12]
    moves = struct.unpack_from("<4H", attacks)
    pp = struct.unpack_from("<4B", attacks, 8)
    species, held_item, exp = struct.unpack_from("<HHI", growth)
    ivs, ribbons = struct.unpack_from("<II", misc, 4)
    hp, max_hp = struct.unpack_from("<HH", raw, MON_HP)
    return Mon(
        level=raw[MON_LEVEL],
        hp=min(hp, max_hp),
        max_hp=max_hp,
        status=struct.unpack_from("<I", raw, MON_STATUS)[0],
        species=species,
        exp=exp,
        held_item=held_item,
        is_egg=bool(flags & 0x4) or bool(ivs >> 30 & 1),
        bad_egg=bool(flags & 0x1),
        checksum_ok=ok,
        nuzlocke_dead=bool(ribbons & NUZLOCKE_DEAD_BIT),
        stats=struct.unpack_from("<5H", raw, MON_STATS),
        raw_hp=hp,
        personality=personality,
        ot_id=ot_id,
        moves=moves,
        pp=pp,
        ivs=tuple(ivs >> (5 * k) & 31 for k in range(6)),
        evs=tuple(effort[:6]),
    )


def read_state(read: Reader, addrs: dict[str, int] = DEFAULT_ADDRESSES, layout: dict | None = None) -> GameState:
    lay = {**VANILLA_LAYOUT, **(layout or {})}
    held = struct.unpack("<H", read(addrs["gMain"] + MAIN_HELD_KEYS_RAW, 2))[0]
    sb1 = _u32(read, addrs["gSaveBlock1Ptr"])
    sb2 = _u32(read, addrs["gSaveBlock2Ptr"])
    if sb1 not in EWRAM or sb2 not in EWRAM:
        return GameState(valid=False, held_keys=held)

    x, y = struct.unpack("<hh", read(sb1 + SB1_POS, 4))
    group, num = struct.unpack("<bb", read(sb1 + SB1_LOCATION, 2))

    stored_count = _u8(read, addrs["gPlayerPartyCount"])
    count = min(stored_count, 6)
    party_raw = read(addrs["gPlayerParty"], MON_SIZE * count)
    party = []
    for i in range(count):
        raw = party_raw[i * MON_SIZE : (i + 1) * MON_SIZE]
        if not any(raw[:BOX_SECURE]):  # empty slot
            continue
        party.append(decode_mon(raw))

    flags = read(sb1 + SB1_FLAGS, NUM_FLAG_BYTES)
    key = _u32(read, sb2 + lay["sb2_encryption_key"])
    raw_money = _u32(read, sb1 + SB1_MONEY) ^ key
    n = lay["dex_flag_bytes"]
    owned = _dex_numbers(read(sb2 + lay["sb2_dex_owned"], n), lay["dex_count"])
    seen = _dex_numbers(read(sb2 + lay["sb2_dex_seen"], n), lay["dex_count"])

    bag = {}
    for pocket, (off, slots) in lay["sb1_bag_pockets"].items():
        data = read(sb1 + off, 4 * slots)
        items = []
        for j in range(slots):
            item, qty = struct.unpack_from("<HH", data, 4 * j)
            if item:
                items.append((item, qty ^ (key & 0xFFFF)))
        bag[pocket] = items

    def flag(f):
        return bool(flags[f // 8] >> (f % 8) & 1)

    in_battle = bool(_u8(read, addrs["gMain"] + MAIN_IN_BATTLE) & 0x2)
    enemy = None
    enemy_party = []
    if in_battle:
        raw_all = read(addrs["gEnemyParty"], MON_SIZE * 6)
        for i in range(6):
            raw = raw_all[i * MON_SIZE : (i + 1) * MON_SIZE]
            if any(raw[:BOX_SECURE]):
                enemy_party.append(decode_mon(raw))
        enemy = enemy_party[0] if enemy_party else None
    areas = b""
    if "sb1_nuzlocke_areas" in lay:
        off, size = lay["sb1_nuzlocke_areas"]
        areas = read(sb1 + off, size)

    charge, rematches = None, b""
    if "sb1_rematch_steps" in lay:
        charge = read(sb1 + lay["sb1_rematch_steps"], 1)[0]
        rematches = read(sb1 + lay["sb1_rematches"], 100)

    objects = []
    if "g_object_events" in lay:
        raw = read(lay["g_object_events"], OBJECT_EVENT_SIZE * OBJECT_EVENTS_COUNT)
        for i in range(OBJECT_EVENTS_COUNT):
            o = raw[i * OBJECT_EVENT_SIZE:(i + 1) * OBJECT_EVENT_SIZE]
            # The player is local id 0xFF; slots left from another map name another map.
            if o[8] == 0xFF or (o[0x0A], o[9]) != (group, num) or not any(o[0x0C:0x10]):
                continue
            ix, iy, cx, cy = struct.unpack("<hhhh", o[0x0C:0x14])
            objects.append((o[8], ix - MAP_OFFSET, iy - MAP_OFFSET, cx - MAP_OFFSET, cy - MAP_OFFSET))
    cursor = cursor2 = -1
    if "g_party_menu" in lay:
        cursor, cursor2 = struct.unpack("<bb", read(lay["g_party_menu"] + 9, 2))  # slotId, slotId2
    active = enemy_active = ()
    if in_battle and "g_battler_party_indexes" in lay:
        idx = struct.unpack("<4H", read(lay["g_battler_party_indexes"], 8))
        double = _u32(read, addrs["gBattleTypeFlags"]) & 1
        active = (idx[0], idx[2]) if double else (idx[0],)
        enemy_active = (idx[1], idx[3]) if double else (idx[1],)
    forget, forget_cursor, forget_species = (), -1, 0
    if "s_mon_summary_screen" in lay:
        pss = _u32(read, lay["s_mon_summary_screen"])
        if 0x02000000 <= pss < 0x02040000 - PSS_CURRENT_MON - MON_SIZE and read(pss + PSS_MODE, 1)[0] == PSS_MODE_SELECT_MOVE:
            forget = struct.unpack("<5H", read(pss + PSS_MOVE_IDS, 10))
            forget_cursor = read(lay["s_move_selection_cursor_pos"], 1)[0]
            forget_species = decode_mon(read(pss + PSS_CURRENT_MON, MON_SIZE)).species
    multichoice, menu_cursor = False, -1
    if "g_tasks" in lay and "multichoice_task" in lay and "s_menu" in lay:
        tasks = read(lay["g_tasks"], TASK_SIZE * NUM_TASKS)
        multichoice = any(tasks[i * TASK_SIZE + 4] and _u32(lambda a, n: tasks[a:a + n], i * TASK_SIZE)
                          == lay["multichoice_task"] | 1 for i in range(NUM_TASKS))
        if multichoice:
            menu_cursor = struct.unpack("<b", read(lay["s_menu"] + MENU_CURSOR_POS, 1))[0]
    battle_menu, menu_battler, battle_cursor, battle_screen = None, -1, -1, True
    if in_battle and all(k in lay for k in BATTLE_MENU_KEYS):
        funcs = struct.unpack("<4I", read(lay["g_battler_controller_funcs"], 16))
        kinds = {lay["input_choose_action"] | 1: "action", lay["input_choose_move"] | 1: "move",
                 lay["input_choose_target"] | 1: "target"}
        for b in (0, 2):
            if funcs[b] in kinds:
                battle_menu, menu_battler = kinds[funcs[b]], b
                cur = "g_move_selection_cursor" if battle_menu == "move" else "g_action_selection_cursor"
                battle_cursor = read(lay[cur] + b, 1)[0]
                break
        battle_screen = _u32(read, addrs["gMain"] + 4) == lay["battle_main_cb2"] | 1
    ui = dict(ui_screen=None)
    evo = [lay[k] | 1 for k in ("cb2_begin_evolution", "cb2_evolution_graphics", "cb2_evolution_scene") if k in lay]
    if "cb2_naming_screen" in lay:
        ui["naming"] = _u32(read, addrs["gMain"] + 4) == lay["cb2_naming_screen"] | 1
    if "cb2_overworld" in lay:
        ui["in_field"] = _u32(read, addrs["gMain"] + 4) == lay["cb2_overworld"] | 1
    ui["evolving"] = bool(evo) and _u32(read, addrs["gMain"] + 4) in evo
    if all(k in lay for k in TEACH_KEYS):
        # In battle too: catching goes through the Bag (the same input tasks as in the field).
        tasks = read(lay["g_tasks"], TASK_SIZE * NUM_TASKS)
        funcs = [_u32(lambda a, n: tasks[a:a + n], i * TASK_SIZE) if tasks[i * TASK_SIZE + 4] else 0
                 for i in range(NUM_TASKS)]
        running = set(funcs)
        kinds = [("task_fly_map", "fly_map"), ("task_party_actions", "party_actions"),
                 ("task_replace_move_yes_no", "replace_yes_no"), ("task_party_choose", "party_choose"),
                 ("task_tm_context", "tm_context"), ("task_tm_list", "tm_list"),
                 ("task_bag_context", "bag_context"), ("task_bag_input", "bag"),
                 ("task_buy_how_many", "buy_how_many"), ("task_buy_menu", "buy_list"), ("task_shop_menu", "shop_menu")]
        screen = next((kind for key, kind in kinds if key in lay and lay[key] | 1 in running), None)
        if screen is None and "task_pc_main_menu" in lay and lay["task_pc_main_menu"] | 1 in running:
            screen = "pc_menu"
            ui["pc_cursor"] = struct.unpack("<b", read(lay["s_menu"] + MENU_CURSOR_POS, 1))[0]
        if (screen is None and "cb2_poke_storage" in lay
                and _u32(read, addrs["gMain"] + 4) == lay["cb2_poke_storage"] | 1):
            screen = "storage"
            area, pos = struct.unpack("<bb", read(lay["s_storage_cursor_area"], 2))
            ui["storage_cursor"] = (area, pos)
        if screen is None and lay["task_start_menu"] | 1 in running:
            if _u32(read, lay["s_start_menu_callback"]) == lay["start_cb_handle_input"] | 1:
                screen = "start"
        if screen is None and _u32(read, addrs["gMain"] + 4) == lay["cb2_overworld"] | 1:
            screen = "overworld"
        ui["ui_screen"] = screen
        if "s_lock_field_controls" in lay:
            ui["field_locked"] = bool(read(lay["s_lock_field_controls"], 1)[0])
        if screen == "start":
            n = read(lay["s_num_start_menu_items"], 1)[0]
            ui["start_items"] = tuple(read(lay["s_start_menu_order"], min(n, 9)))
            ui["start_cursor"] = read(lay["s_start_menu_cursor_pos"], 1)[0]
        elif screen in ("bag", "bag_context"):
            pocket = struct.unpack("<H", read(lay["g_bag_menu_state"] + BAG_POCKET, 2))[0]
            if pocket < 3:
                above = struct.unpack("<H", read(lay["g_bag_menu_state"] + BAG_ITEMS_ABOVE + 2 * pocket, 2))[0]
                pos = struct.unpack("<H", read(lay["g_bag_menu_state"] + BAG_CURSOR_POS + 2 * pocket, 2))[0]
                ui.update(bag_pocket=pocket, bag_row=above + pos)
        elif screen in ("tm_list", "tm_context"):
            row, scroll = struct.unpack("<HH", read(lay["s_tm_case_static"] + TM_CASE_ROW, 4))
            ui["tm_row"] = row + scroll
        elif screen == "shop_menu":
            ui["shop_cursor"] = struct.unpack("<b", read(lay["s_menu"] + MENU_CURSOR_POS, 1))[0]
        elif screen == "party_actions" and "s_party_menu_internal" in lay:
            p = _u32(read, lay["s_party_menu_internal"])
            if p:
                n = read(p + PMI_NUM_ACTIONS, 1)[0]
                ui["party_actions"] = tuple(read(p + PMI_ACTIONS, min(n, 8)))
                ui["party_action_cursor"] = struct.unpack("<b", read(lay["s_menu"] + MENU_CURSOR_POS, 1))[0]
        elif screen == "fly_map" and "s_map_cursor" in lay:
            p = _u32(read, lay["s_map_cursor"])
            if p:
                x, y = struct.unpack("<hh", read(p, 4))
                moving = struct.unpack("<H", read(p + MAP_CURSOR_MOVE_COUNTER, 2))[0]
                ui["fly_cursor"] = None if moving else (x, y)
        elif screen in ("buy_list", "buy_how_many"):
            shop = lay["s_shop_data"]
            row, scroll = struct.unpack("<HH", read(shop + SHOP_ROW, 4))
            ui["buy_row"] = row + scroll
            if screen == "buy_how_many":
                i = funcs.index(lay["task_buy_how_many"] | 1)
                ui["buy_count"] = struct.unpack_from("<h", tasks, i * TASK_SIZE + TASK_DATA + 2)[0]
    out_pid = None
    if in_battle and "g_battle_mons" in lay:
        out_pid = _u32(read, lay["g_battle_mons"] + BATTLE_MON_PERSONALITY)
    return GameState(
        party_cursor=cursor,
        party_cursor2=cursor2,
        out_slots=active,
        enemy_slots=enemy_active,
        forget_moves=forget,
        forget_cursor=forget_cursor,
        forget_species=forget_species,
        multichoice_open=multichoice,
        menu_cursor=menu_cursor,
        battle_menu=battle_menu,
        battle_menu_battler=menu_battler,
        battle_cursor=battle_cursor,
        battle_screen=battle_screen,
        **ui,
        out_personality=out_pid,
        objects=tuple(objects),
        valid=True,
        map_group=group,
        map_num=num,
        x=x,
        y=y,
        in_battle=in_battle,
        battle_type=_u32(read, addrs["gBattleTypeFlags"]),
        party=party,
        party_count=stored_count,
        badges=flags[FLAG_BADGE01 // 8],
        money=raw_money if raw_money <= 999999 else 0,
        raw_money=raw_money,
        dex_owned=len(owned),
        dex_seen=len(seen),
        owned=owned,
        seen=seen,
        has_pokemon=flag(FLAG_SYS_POKEMON_GET),
        has_pokedex=flag(FLAG_SYS_POKEDEX_GET),
        champion=flag(FLAG_SYS_GAME_CLEAR),
        national_dex=flag(FLAG_SYS_NATIONAL_DEX),
        held_keys=held,
        flags=flags,
        vars=read(sb1 + SB1_VARS, 0x200),
        bag=bag,
        enemy=enemy,
        enemy_party=enemy_party,
        nuzlocke_areas=areas,
        vs_seeker_charge=charge,
        rematches=rematches,
    )


def read_var(read: Reader, var: int, addrs: dict[str, int] = DEFAULT_ADDRESSES) -> int:
    sb1 = _u32(read, addrs["gSaveBlock1Ptr"])
    if sb1 not in EWRAM:
        return 0
    return struct.unpack("<H", read(sb1 + SB1_VARS + 2 * (var - VARS_START), 2))[0]
