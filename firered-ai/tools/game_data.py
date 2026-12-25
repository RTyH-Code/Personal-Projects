"""Extract what the playtester needs to know about a game from its pret source.

    python tools/game_data.py <pokefirered checkout> <profile name> > firered_ai/data/games/<name>.json

Run it on vanilla pret/pokefirered, or on a checkout with the FireRed QoL +
Hard patches applied (git am firered-qol-hard/source-patches/*.patch). It
reads the source as text and builds nothing. The profile holds:

- the save layout offsets that depend on the species count,
- species and Pokédex numbers, maps (with their region map section),
- trainers (name, where they're fought, highest level), level caps,
- the flags and vars the playtester checks, bag sizes, item ranges,
- the hack's release string, so a ROM can be recognised without its checksum.
"""

from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
import re
import sys

KNOWN_VANILLA = {"sb2_dex_owned": 0x28, "sb2_dex_seen": 0x5C, "sb2_encryption_key": 0xF20, "dex_flag_bytes": 52}



def species_entries(text):
    """(name, body) for each [SPECIES_X] = ... entry of a species table. Splits at each
    entry's own line, so a one-line entry ([SPECIES_NONE] = {0},) can't swallow the next."""
    parts = re.split(r"^\s*\[SPECIES_(\w+)\]\s*=", text, flags=re.M)
    return list(zip(parts[1::2], parts[2::2]))

def read(root, path):
    with open(os.path.join(root, path), encoding="utf-8") as f:
        return f.read()


def strip_comments(text):
    return re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", text, flags=re.S))


class Consts:
    """#define and enum values from headers, with aliases and expressions resolved."""

    def __init__(self, root, headers):
        self.raw = {}
        for h in headers:
            text = strip_comments(read(root, h))
            for name, val in re.findall(r"^\s*#define\s+(\w+)[ \t]+([^\n]+)", text, re.M):
                self.raw.setdefault(name, val.strip())
            for body in re.findall(r"enum\s*\w*\s*\{(.*?)\}", text, re.S):
                i = -1
                for item in body.split(","):
                    item = item.strip()
                    if not item:
                        continue
                    if "=" in item:
                        name, val = (s.strip() for s in item.split("=", 1))
                        i = self.get(val) if not val.isdigit() else int(val)
                        self.raw.setdefault(name, str(i))
                    else:
                        i += 1
                        self.raw.setdefault(item, str(i))
        self.cache = {}

    def get(self, expr, depth=0):
        if isinstance(expr, int):
            return expr
        if expr in self.cache:
            return self.cache[expr]
        if depth > 40:
            raise ValueError(expr)
        val = self.raw.get(expr, expr)
        val = re.sub(r"\b[A-Za-z_]\w*\b",
                     lambda m: str(self.get(m.group(0), depth + 1)) if m.group(0) in self.raw else m.group(0), val)
        try:
            out = int(eval(val, {"__builtins__": {}}, {}))
        except Exception as e:
            raise ValueError(f"can't evaluate {expr} = {val}") from e
        if expr in self.raw:
            self.cache[expr] = out
        return out

    def names(self, prefix):
        out = {}
        for name in self.raw:
            if name.startswith(prefix):
                try:
                    out[name] = self.get(name)
                except ValueError:
                    pass
        return out


def save_layout(root, c):
    """Offsets of the Pokédex flags and encryption key, which move with NUM_SPECIES.

    Everything else the playtester reads is checked to sit where vanilla has it.
    """
    n = (c.get("NUM_SPECIES") + 7) // 8
    pokedex_size = (0x10 + 2 * n + 3) & ~3
    layout = {
        "dex_flag_bytes": n,
        "sb2_dex_owned": 0x18 + 0x10,
        "sb2_dex_seen": 0x18 + 0x10 + n,
        "sb2_encryption_key": 0xF20 + pokedex_size - 0x78,
    }
    # SaveBlock1: seen1[n] at 0x5F8 is followed by fields that end before
    # objectEvents (4-aligned at 0x6A0 in vanilla). Check the flags stay put.
    end = 0x5F8 + n
    end = (end + 1) & ~1  # u16 berryBlenderRecords
    end += 6 + 6  # berryBlenderRecords[3], unused_632[6]
    layout["sb1_rematch_steps"] = end  # trainerRematchStepCounter: low byte the VS Seeker's charge
    end += 2
    end = (end + 1) & ~1  # ALIGNED(2) trainerRematches
    layout["sb1_rematches"] = end  # by object local id: a rematch party waiting there
    end += c.get("MAX_REMATCH_ENTRIES")
    object_events = (end + 3) & ~3
    if object_events != 0x6A0:
        raise SystemExit(f"SaveBlock1 layout moved (objectEvents at {object_events:#x}); update ram.py")
    g = strip_comments(read(root, "include/global.h"))
    sb2 = re.search(r"struct SaveBlock2\s*\{(.*?)encryptionKey", g, re.S).group(1)
    vanilla_fields = ["playerName", "playerGender", "specialSaveWarpFlags", "playerTrainerId", "playTimeHours",
                      "pokedex", "filler_90", "localTimeOffset", "lastBerryTreeUpdate", "battleTower", "mapView"]
    for f in vanilla_fields:
        if not re.search(rf"\b{f}\b", sb2):
            raise SystemExit(f"SaveBlock2 field {f} missing; update ram.py")
    counts = {k: c.get(k) for k in ["PC_ITEMS_COUNT", "BAG_ITEMS_COUNT", "BAG_KEYITEMS_COUNT",
                                    "BAG_POKEBALLS_COUNT", "BAG_TMHM_COUNT", "BAG_BERRIES_COUNT"]}
    off = 0x298 + 4 * counts["PC_ITEMS_COUNT"]
    pockets = {}
    for pocket, key in [("items", "BAG_ITEMS_COUNT"), ("key_items", "BAG_KEYITEMS_COUNT"),
                        ("poke_balls", "BAG_POKEBALLS_COUNT"), ("tm_hm", "BAG_TMHM_COUNT"),
                        ("berries", "BAG_BERRIES_COUNT")]:
        pockets[pocket] = [off, counts[key]]
        off += 4 * counts[key]
    if off != 0x5F8:
        raise SystemExit(f"bag pockets end at {off:#x}, not 0x5F8; update ram.py")
    layout["sb1_bag_pockets"] = pockets
    # The hack's Nuzlocke used-area bits. The offset comes from the source's
    # own offset comment (the playtester double-checks it while it plays).
    m = re.search(r"/\*(0x[0-9A-Fa-f]+)\*/\s*u8\s+hackNuzlockeAreas\[(\d+)\]", read(root, "include/global.h"))
    if m:
        layout["sb1_nuzlocke_areas"] = [int(m.group(1), 16), int(m.group(2))]
    # The live object events (boulders' positions), from the build's symbol map if it's there.
    sym = os.path.join(root, "pokefirered.map")
    if os.path.exists(sym):
        m = re.search(r"^\s+(0x[0-9a-f]+)\s+gObjectEvents$", open(sym, encoding="utf-8").read(), re.M)
        if m:
            layout["g_object_events"] = int(m.group(1), 16)
        # The party menu's cursor (gPartyMenu.slotId) and which party slots are out in battle.
        for sym_name, key in (("gPartyMenu", "g_party_menu"), ("gBattlerPartyIndexes", "g_battler_party_indexes"),
                                  ("gBattleMons", "g_battle_mons")):
            m = re.search(rf"^\s+(0x[0-9a-f]+)\s+{sym_name}$", open(sym, encoding="utf-8").read(), re.M)
            if m:
                layout[key] = int(m.group(1), 16)
        # The summary screen's move picker (when a fifth move wants in): file-local, so not in
        # the map. Its address is the object's ewram_data section in the map plus nm's offset.
        sec = re.search(r"^ ewram_data\s+(0x[0-9a-f]+)\s+0x[0-9a-f]+ src/pokemon_summary_screen\.o$",
                        open(sym, encoding="utf-8").read(), re.M)
        obj = os.path.join(root, "build", "firered", "src", "pokemon_summary_screen.o")
        if sec and os.path.exists(obj) and shutil.which("arm-none-eabi-nm"):
            out = subprocess.run(["arm-none-eabi-nm", obj], capture_output=True, text=True).stdout
            for sym_name, key in (("sMonSummaryScreen", "s_mon_summary_screen"),
                                  ("sMoveSelectionCursorPos", "s_move_selection_cursor_pos")):
                m = re.search(rf"^([0-9a-f]+) d {sym_name}$", out, re.M)
                if m:
                    layout[key] = int(sec.group(1), 16) + int(m.group(1), 16)
        # A script's multichoice menu: open while its input task runs (gTasks holds it), and
        # its cursor is sMenu.cursorPos. Both file-local, found the same way.
        text = open(sym, encoding="utf-8").read()
        m = re.search(r"^\s+(0x[0-9a-f]+)\s+gTasks = \.$", text, re.M)
        if m:
            layout["g_tasks"] = int(m.group(1), 16)
        # The battle menus: which input handler the player's battlers run (gBattlerControllerFuncs),
        # and the action (FIGHT BAG / POKéMON RUN) and move cursors.
        m = re.search(r"^\s+(0x[0-9a-f]+)\s+gBattlerControllerFuncs = \.$", text, re.M)
        if m:
            layout["g_battler_controller_funcs"] = int(m.group(1), 16)
        # Teaching a TM: the START menu, the Bag and the TM Case, each read off its own state.
        for sym_name, key in (("gBagMenuState", "g_bag_menu_state"), ("Task_StartMenuHandleInput", "task_start_menu")):
            m = re.search(rf"^\s+(0x[0-9a-f]+)\s+{sym_name}$", text, re.M)
            if m:
                layout[key] = int(m.group(1), 16)
        for sym_name, key in (("gActionSelectionCursor", "g_action_selection_cursor"),
                              ("gMoveSelectionCursor", "g_move_selection_cursor"),
                              ("BattleMainCB2", "battle_main_cb2")):
            m = re.search(rf"^\s+(0x[0-9a-f]+)\s+{sym_name}$", text, re.M)
            if m:
                layout[key] = int(m.group(1), 16)
        for obj_name, section, sym_name, kind, key in (
                ("script_menu", r"\.text", "Task_MultichoiceMenu_HandleInput", "t", "multichoice_task"),
                # The PC: its main menu (WITHDRAW, DEPOSIT, ...) and the boxes' screen and cursor.
                # The naming screen ("RATTATA's nickname?"): over a battle after a catch, too.
                ("naming_screen", r"\.text", "CB2_NamingScreen", "[tT]", "cb2_naming_screen"),
                ("pokemon_storage_system_menu", r"\.text", "Task_PCMainMenu", "[tT]", "task_pc_main_menu"),
                ("pokemon_storage_system_tasks", r"\.text", "CB2_PokeStorage", "[tT]", "cb2_poke_storage"),
                ("pokemon_storage_system_data", "ewram_data", "sCursorArea", "[bdB]", "s_storage_cursor_area"),
                ("pokemon_storage_system_data", "ewram_data", "sCursorPosition", "[bdB]", "s_storage_cursor_pos"),
                ("menu", "ewram_data", "sMenu", "d", "s_menu"),
                ("battle_controller_player", r"\.text", "HandleInputChooseAction", "[tT]", "input_choose_action"),
                ("battle_controller_player", r"\.text", "HandleInputChooseMove", "[tT]", "input_choose_move"),
                ("battle_controller_player", r"\.text", "HandleInputChooseTarget", "[tT]", "input_choose_target"),
                ("overworld", r"\.text", "CB2_Overworld", "[tT]", "cb2_overworld"),
                # After a battle the evolution scene runs with the battle still on: B there cancels it.
                ("evolution_scene", r"\.text", "CB2_BeginEvolutionScene", "[tT]", "cb2_begin_evolution"),
                ("evolution_scene", r"\.text", "CB2_EvolutionSceneLoadGraphics", "[tT]", "cb2_evolution_graphics"),
                ("evolution_scene", r"\.text", "CB2_EvolutionSceneUpdate", "[tT]", "cb2_evolution_scene"),
                ("start_menu", "ewram_data", "sStartMenuCursorPos", "[bdB]", "s_start_menu_cursor_pos"),
                ("start_menu", "ewram_data", "sNumStartMenuItems", "[bdB]", "s_num_start_menu_items"),
                ("start_menu", "ewram_data", "sStartMenuOrder", "[bdB]", "s_start_menu_order"),
                ("start_menu", "ewram_data", "sStartMenuCallback", "[bdB]", "s_start_menu_callback"),
                ("start_menu", r"\.text", "StartCB_HandleInput", "[tT]", "start_cb_handle_input"),
                ("item_menu", r"\.text", "Task_BagMenu_HandleInput", "[tT]", "task_bag_input"),
                ("item_menu", r"\.text", "Task_FieldItemContextMenuHandleInput", "[tT]", "task_bag_context"),
                ("tm_case", "ewram_data", "sTMCaseStaticResources", "[bdB]", "s_tm_case_static"),
                ("tm_case", r"\.text", "Task_HandleListInput", "[tT]", "task_tm_list"),
                ("tm_case", r"\.text", "Task_ContextMenu_HandleInput", "[tT]", "task_tm_context"),
                ("party_menu", r"\.text", "Task_HandleChooseMonInput", "[tT]", "task_party_choose"),
                # Buying Poké Balls: the shop's BUY / SELL / SEE YA menu, its item list and how many.
                ("shop", r"\.text", "Task_ShopMenu", "[tT]", "task_shop_menu"),
                ("shop", r"\.text", "Task_BuyMenu", "[tT]", "task_buy_menu"),
                ("shop", r"\.text", "Task_BuyHowManyDialogueHandleInput", "[tT]", "task_buy_how_many"),
                ("shop", "ewram_data", "sShopData", "[bdB]", "s_shop_data"),
                ("party_menu", r"\.text", "Task_HandleReplaceMoveYesNoInput", "[tT]", "task_replace_move_yes_no"),
                # Flying: the party menu's action list (FLY in it), then the Fly map and its cursor.
                ("party_menu", r"\.text", "Task_HandleSelectionMenuInput", "[tT]", "task_party_actions"),
                ("party_menu", "ewram_data", "sPartyMenuInternal", "[bdB]", "s_party_menu_internal"),
                ("region_map", r"\.text", "Task_FlyMap", "[tT]", "task_fly_map"),
                ("region_map", "ewram_data", "sMapCursor", "[bdB]", "s_map_cursor"),
                # A script holds the player (a message, the nurse): the field reads as "overworld"
                # all the while, and START does nothing.
                ("script", r"\.bss", "sLockFieldControls", "[bB]", "s_lock_field_controls")):
            sec = re.search(rf"^ {section}\s+(0x[0-9a-f]+)\s+0x[0-9a-f]+ src/{obj_name}\.o$", text, re.M)
            obj = os.path.join(root, "build", "firered", "src", obj_name + ".o")
            if sec and os.path.exists(obj) and shutil.which("arm-none-eabi-nm"):
                out = subprocess.run(["arm-none-eabi-nm", obj], capture_output=True, text=True).stdout
                m = re.search(rf"^([0-9a-f]+) {kind} {sym_name}$", out, re.M)
                if m:
                    layout[key] = int(sec.group(1), 16) + int(m.group(1), 16)
    return layout


def species_and_dex(root, c):
    species = {}
    for name, num in c.names("SPECIES_").items():
        if name in ("SPECIES_NONE", "SPECIES_EGG", "SPECIES_SHINY_TAG") or name.startswith(("SPECIES_OLD_UNOWN", "SPECIES_UNOWN_")):
            continue
        if not 0 < num < c.get("NUM_SPECIES"):
            continue
        species.setdefault(num, name.removeprefix("SPECIES_"))
    dex = {}
    for num, name in species.items():
        base = name
        while base and "NATIONAL_DEX_" + base not in c.raw and "_" in base:
            base = base.rsplit("_", 1)[0]  # a forme (DEOXYS_ATTACK) shares its species' entry
        if "NATIONAL_DEX_" + base in c.raw:
            dex[num] = c.get("NATIONAL_DEX_" + base)
    return species, dex


def map_sections(root):
    data = json.loads(read(root, "src/data/region_map/region_map_sections.json"))
    return [m["id"] for m in data["map_sections"]]


def maps(root):
    groups = json.loads(read(root, "data/maps/map_groups.json"))
    sections = map_sections(root)
    out = []
    for gi, g in enumerate(groups["group_order"]):
        for mi, name in enumerate(groups[g]):
            sec = None
            p = os.path.join(root, "data", "maps", name, "map.json")
            if os.path.exists(p):
                sec = json.load(open(p, encoding="utf-8")).get("region_map_section")
            out.append({"group": gi, "num": mi, "name": name, "section": sec,
                        "section_index": sections.index(sec) if sec in sections else None})
    return out


def parties(root):
    return {name: [m[1] for m in mons] for name, mons in party_mons(root).items()}


def party_mons(root):
    """Each sParty_ table: [[species, level, [moves]]] (moves only where the party sets them)."""
    text = strip_comments(read(root, "src/data/trainer_parties.h"))
    out = {}
    for name, body in re.findall(r"static const struct \w+ (sParty_\w+)\[\]\s*=\s*\{(.*?)\n\};", text, re.S):
        mons = []
        for mon in re.split(r"\n    \},?", body):
            lvl = re.search(r"\.lvl\s*=\s*(\d+)", mon)
            sp = re.search(r"\.species\s*=\s*SPECIES_(\w+)", mon)
            if lvl and sp:
                mv = re.search(r"\.moves\s*=\s*\{([^}]*)\}", mon)
                moves = re.findall(r"MOVE_(\w+)", mv.group(1)) if mv else []
                mons.append([sp.group(1), int(lvl.group(1)), [m for m in moves if m != "NONE"]])
        out[name] = mons
    return out


def trainers(root, c):
    mons_of = party_mons(root)
    party_levels = {k: [m[1] for m in v] for k, v in mons_of.items()}
    text = strip_comments(read(root, "src/data/trainers.h"))
    where = {}
    for path in glob.glob(os.path.join(root, "data", "maps", "*", "scripts.inc")):
        m = os.path.basename(os.path.dirname(path))
        for t in re.findall(r"trainerbattle\w*\s+(TRAINER_\w+)", open(path, encoding="utf-8").read()):
            where.setdefault(t, set()).add(m)
    out = {}
    for tid, body in re.findall(r"\[(TRAINER_\w+)\]\s*=\s*\{(.*?)\n    \},", text, re.S):
        try:
            num = c.get(tid)
        except ValueError:
            continue
        name = re.search(r'\.trainerName\s*=\s*_\("([^"]*)"\)', body)
        cls = re.search(r"\.trainerClass\s*=\s*TRAINER_CLASS_(\w+)", body)
        party = re.search(r"\.party\s*=\s*\w+\((sParty_\w+)\)", body)
        levels = party_levels.get(party.group(1), []) if party else []
        out[num] = {
            "id": tid.removeprefix("TRAINER_"),
            "name": name.group(1) if name else "",
            "class": cls.group(1) if cls else "",
            "max_level": max(levels) if levels else 0,
            "maps": sorted(where.get(tid, ())),
        }
        if out[num]["class"] in ("LEADER", "ELITE_FOUR", "CHAMPION") and party:
            out[num]["party"] = mons_of.get(party.group(1), [])  # leaders and the League: teams to plan against
    return out


def level_caps(root, c, trainer_info):
    code = strip_comments(read(root, "src/pokemon.c"))
    leaders = re.search(r"sHackCapLeaders\[\]\s*=\s*\{(.*?)\};", code, re.S)
    if not leaders:
        return None
    league = re.search(r"sHackCapLeague\[\]\s*=\s*\{(.*?)\};", code, re.S)
    level = lambda t: trainer_info[c.get(t)]["max_level"]  # noqa: E731
    return {
        "leaders": [level(t) for t in re.findall(r"TRAINER_\w+", leaders.group(1))],
        "league": max(level(t) for t in re.findall(r"TRAINER_\w+", league.group(1))),
    }


def battle_data(root, c):
    """Moves, species types and the type chart, so the playtester can pick good moves."""
    text = strip_comments(read(root, "src/data/battle_moves.h"))
    moves = {}
    for name, body in re.findall(r"\[MOVE_(\w+)\]\s*=\s*\{(.*?)\n    \},", text, re.S):
        try:
            num = c.get("MOVE_" + name)
        except ValueError:
            continue

        def field(f, default=0):
            m = re.search(rf"\.{f}\s*=\s*(\w+)", body)
            if not m:
                return default
            v = m.group(1)
            return int(v) if v.isdigit() else v

        moves[num] = {
            "name": name, "power": field("power"), "type": c.get(field("type", "TYPE_NORMAL")),
            "accuracy": field("accuracy"), "pp": field("pp"), "effect": str(field("effect", "")),
        }
    info = strip_comments(read(root, "src/data/pokemon/species_info.h"))
    types = {}
    for name, body in species_entries(info):
        m = re.search(r"\.types\s*=\s*\{\s*(\w+)\s*,\s*(\w+)\s*\}", body)
        if m:
            try:
                types[c.get("SPECIES_" + name)] = [c.get(m.group(1)), c.get(m.group(2))]
            except ValueError:
                pass
    stats, abilities = {}, {}
    for name, body in species_entries(info):
        try:
            sid = c.get("SPECIES_" + name)
        except ValueError:
            continue
        vals = [re.search(rf"\.base{f}\s*=\s*(\d+)", body) for f in ("HP", "Attack", "Defense", "Speed", "SpAttack", "SpDefense")]
        if all(vals):
            stats[sid] = [int(v.group(1)) for v in vals]
        m = re.search(r"\.abilities\s*=\s*\{([^}]*)\}", body)
        if m:
            abilities[sid] = list(dict.fromkeys(a.strip().removeprefix("ABILITY_") for a in m.group(1).split(",")
                                                if a.strip() and a.strip() != "ABILITY_NONE"))
    sets = strip_comments(read(root, "src/data/pokemon/level_up_learnsets.h"))
    by_name = {n: [[int(l), c.get(mv)] for l, mv in re.findall(r"LEVEL_UP_MOVE\(\s*(\d+)\s*,\s*(MOVE_\w+)\s*\)", body)]
               for n, body in re.findall(r"(s\w+LevelUpLearnset)\[\]\s*=\s*\{(.*?)\};", sets, re.S)}
    levelup = {}
    for sp, n in re.findall(r"\[(SPECIES_\w+)\]\s*=\s*(s\w+LevelUpLearnset)",
                            read(root, "src/data/pokemon/level_up_learnset_pointers.h")):
        try:
            levelup[c.get(sp)] = by_name[n]
        except (ValueError, KeyError):
            pass
    code = strip_comments(read(root, "src/battle_main.c"))
    table = re.search(r"gTypeEffectiveness\[\w*\]\s*=\s*\{(.*?)\};", code, re.S).group(1)
    mul = {"TYPE_MUL_NO_EFFECT": 0, "TYPE_MUL_NOT_EFFECTIVE": 5, "TYPE_MUL_NORMAL": 10,
           "TYPE_MUL_SUPER_EFFECTIVE": 20}
    chart = []
    for a, d, m in re.findall(r"(TYPE_\w+)\s*,\s*(TYPE_\w+)\s*,\s*(TYPE_MUL_\w+)", table):
        if "FORESIGHT" in a or "ENDTABLE" in a:
            continue  # markers in the table, not types (the Ghost immunities after them still apply)
        chart.append([c.get(a), c.get(d), mul[m]])
    return {"moves": {str(k): v for k, v in sorted(moves.items())},
            "species_types": {str(k): v for k, v in sorted(types.items())},
            "type_chart": chart,
            "base_stats": {str(k): v for k, v in sorted(stats.items())},
            "abilities": {str(k): v for k, v in sorted(abilities.items())},
            "levelup": {str(k): v for k, v in sorted(levelup.items())}}


def tm_data(root, c):
    """Which TMs and HMs each species can learn (a mask, bit i: TM01 + i, HMs after the 50 TMs), and the
    move each one teaches, so the playtester can teach TMs for coverage as a person would."""
    moves = re.search(r"sTMHMMoves\[\]\s*=\s*\{(.*?)\};", strip_comments(read(root, "src/data/party_menu.h")), re.S)
    tm_moves = [c.get(m) for m in re.findall(r"MOVE_\w+", moves.group(1))]
    text = strip_comments(read(root, "src/data/pokemon/tmhm_learnsets.h"))
    first = c.get("ITEM_TM01")
    learn = {}
    for name, body in re.findall(r"\[SPECIES_(\w+)\]\s*=\s*TMHM_LEARNSET\((.*?)\),?\s*(?=\[SPECIES_|\};)", text, re.S):
        try:
            sp = c.get("SPECIES_" + name)
        except ValueError:
            continue
        mask = sum(1 << (c.get("ITEM_" + m) - first) for m in set(re.findall(r"TMHM\((\w+)\)", body)))
        if mask:
            learn[str(sp)] = mask
    return {"tm_moves": tm_moves, "tm_first_item": first, "tmhm_learnsets": learn}


def wild_levels(root):
    """Each map's wild Pokémon level on land (grass or cave floor), FireRed's tables: the mean of
    its slots' top levels. Where the team trains its bench (the strongest wild it can beat)."""
    import glob
    ids = {}
    for f in glob.glob(os.path.join(root, "data", "maps", "*", "map.json")):
        m = json.load(open(f, encoding="utf-8"))
        ids[m["id"]] = m["name"]
    data = json.load(open(os.path.join(root, "src", "data", "wild_encounters.json"), encoding="utf-8"))
    out = {}
    for group in data["wild_encounter_groups"]:
        for e in group["encounters"]:
            if "LeafGreen" in e.get("base_label", "") or "land_mons" not in e or e["map"] not in ids:
                continue
            tops = [m["max_level"] for m in e["land_mons"]["mons"]]
            out[ids[e["map"]]] = round(sum(tops) / len(tops), 1)
    return dict(sorted(out.items()))


LAND_RATES = (20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1)  # FireRed's land encounter slots, in percent


def wild_species(root):
    """Each map's wild Pokémon on land (grass or cave floor), FireRed's tables: {map: [[species,
    lowest level, highest level, percent of encounters]]}. Where to catch a team member."""
    import glob
    ids = {}
    for f in glob.glob(os.path.join(root, "data", "maps", "*", "map.json")):
        m = json.load(open(f, encoding="utf-8"))
        ids[m["id"]] = m["name"]
    data = json.load(open(os.path.join(root, "src", "data", "wild_encounters.json"), encoding="utf-8"))
    out = {}
    for group in data["wild_encounter_groups"]:
        for e in group["encounters"]:
            if "LeafGreen" in e.get("base_label", "") or "land_mons" not in e or e["map"] not in ids:
                continue
            seen = {}
            for rate, m in zip(LAND_RATES, e["land_mons"]["mons"]):
                sp = m["species"].removeprefix("SPECIES_")
                lo, hi, pct = seen.get(sp, (m["min_level"], m["max_level"], 0))
                seen[sp] = (min(lo, m["min_level"]), max(hi, m["max_level"]), pct + rate)
            out[ids[e["map"]]] = [[sp, lo, hi, pct] for sp, (lo, hi, pct) in seen.items()]
    return dict(sorted(out.items()))


def marts(root, c):
    """What each mart's clerk sells, in the buy list's order (the list itself is in ROM)."""
    out = {}
    for f in sorted(glob.glob(os.path.join(root, "data", "maps", "*_Mart", "scripts.inc"))):
        text = open(f, encoding="utf-8").read()
        labels = re.findall(r"pokemart (\w+)", text)
        if len(labels) != 1:
            continue
        body = re.search(rf"^{labels[0]}::\n(.*?)ITEM_NONE", text, re.S | re.M)
        if body:
            out[os.path.basename(os.path.dirname(f))] = [c.get(i) for i in re.findall(r"\.2byte (ITEM_\w+)", body.group(1))]
    return out


def evolutions(root):
    """Each species' evolutions: {"VULPIX": [["ITEM", "FIRE_STONE", "NINETALES"]], ...}; the
    method without EVO_, an item's or species' name without its prefix, a level as a number."""
    text = open(os.path.join(root, "src/data/pokemon/evolution.h"), encoding="utf-8").read()
    out = {}
    for sp, body in re.findall(r"\[SPECIES_(\w+)\]\s*=\s*\{(.*?)\}\s*,\s*(?=\[|\};|#|$)", text, re.S):
        for method, param, target in re.findall(r"\{\s*EVO_(\w+)\s*,\s*(\w+)\s*,\s*SPECIES_(\w+)\s*\}", body):
            param = int(param) if param.isdigit() else re.sub(r"^(ITEM|MOVE|TYPE)_", "", param)
            out.setdefault(sp, []).append([method, param, target])
    return out


def evo_items(root, c):
    """Items used from the Bag to evolve a Pokemon: {"FIRE_STONE": {"id", "price", "pocket"}}."""
    items = json.load(open(os.path.join(root, "src/data/items.json"), encoding="utf-8"))["items"]
    return {i["itemId"].removeprefix("ITEM_"): {"id": c.get(i["itemId"]), "price": i["price"],
                                                "pocket": i["pocket"].removeprefix("POCKET_")}
            for i in items if i.get("fieldUseFunc") == "FieldUseFunc_EvoItem"}


def store_marts(root, c, plain):
    """Clerks outside the *_Mart maps (the Celadon Dept. Store's floors) with their own list:
    {map: [{"items": [...], "flag": None}, {"items": [...], "flag": "BADGE05_GET"}]}, the second
    when a goto_if_set before the clerk's pokemart picks another list. Maps with more than one
    clerk script are left out (which clerk sells what is in the scripts' names)."""
    out = {}
    for f in sorted(glob.glob(os.path.join(root, "data", "maps", "*", "scripts.inc"))):
        name = os.path.basename(os.path.dirname(f))
        if name in plain:
            continue
        text = open(f, encoding="utf-8").read()
        objs = json.load(open(os.path.join(os.path.dirname(f), "map.json"), encoding="utf-8")).get("object_events", [])
        if sum(1 for o in objs if "Clerk" in (o.get("script") or "")) != 1:
            continue
        lists = []
        for label in re.findall(r"pokemart (\w+)", text):
            body = re.search(rf"^{label}::\n(.*?)ITEM_NONE", text, re.S | re.M)
            if not body:
                continue
            flag = None
            # A list reached through goto_if_set FLAG_X, <script> whose script runs this pokemart.
            for fl, target in re.findall(r"goto_if_set FLAG_(\w+), (\w+)", text):
                block = re.search(rf"^{target}::\n(.*?)(?=^\w+::)", text + "\nEND::", re.S | re.M)
                if block and re.search(rf"pokemart {label}\b", block.group(1)):
                    flag = fl
            lists.append({"items": [c.get(i) for i in re.findall(r"\.2byte (ITEM_\w+)", body.group(1))], "flag": flag})
        if lists:
            out[name] = lists
    return out


def fly(root, c):
    """Fly from the party menu (the hack: with HM02 and the Thunder Badge, no Pokemon need know
    it): the party menu's action for it, the maps it works on, and the Kanto towns to fly to,
    each with its visited flag, where a flight lands, and its square on the Fly map (the
    cursor's x, y index the map's layout)."""
    pm = open(os.path.join(root, "src/data/party_menu.h"), encoding="utf-8").read()
    enum = re.search(r"enum\s*\{\s*(CURSOR_OPTION_SUMMARY.*?)\}", pm, re.S).group(1)
    options = [e.strip().split("=")[0].strip() for e in enum.split(",") if e.strip()]
    fly_move = int(re.search(r"#define FIELD_MOVE_FLY\s+(\d+)", open(os.path.join(
        root, "include/constants/party_menu.h"), encoding="utf-8").read()).group(1))
    action = options.index("CURSOR_OPTION_FIELD_MOVES") + fly_move
    maps = []
    for f in sorted(glob.glob(os.path.join(root, "data", "maps", "*", "map.json"))):
        m = json.load(open(f, encoding="utf-8"))
        if m.get("map_type") in ("MAP_TYPE_ROUTE", "MAP_TYPE_TOWN", "MAP_TYPE_OCEAN_ROUTE", "MAP_TYPE_CITY"):
            maps.append(os.path.basename(os.path.dirname(f)))
    rm = open(os.path.join(root, "src/region_map.c"), encoding="utf-8").read()
    heal = {h["id"]: (h["map"].removeprefix("MAP_"), h["x"], h["y"]) for h in json.load(
        open(os.path.join(root, "src/data/heal_locations.json"), encoding="utf-8"))["heal_locations"]}
    flags = dict(re.findall(r"case (MAPSEC_\w+):\s*return FlagGet\(FLAG_(WORLD_MAP_\w+)\)", rm))
    layout = open(os.path.join(root, "src/data/region_map/region_map_layout_kanto.h"), encoding="utf-8").read()
    rows = re.findall(r"\{(MAPSEC_[^{}]*)\}", layout.split("LAYER_DUNGEON")[0] if "LAYER_DUNGEON" in layout else layout)
    grid = [[x.strip() for x in r.split(",") if x.strip()] for r in rows][:15]
    # The map names as in data/maps: MAP_PALLET_TOWN -> PalletTown, via each map.json's id.
    by_id = {}
    for f in glob.glob(os.path.join(root, "data", "maps", "*", "map.json")):
        m = json.load(open(f, encoding="utf-8"))
        by_id[m["id"].removeprefix("MAP_")] = os.path.basename(os.path.dirname(f))
    towns = []
    for mapsec, heal_name in re.findall(r"\[(MAPSEC_\w+)\s*- KANTO_MAPSEC_START\] = \{MAP\(MAP_\w+\),\s*(HEAL_LOCATION_\w+)\}", rm):
        if heal_name == "HEAL_LOCATION_NONE" or heal_name not in heal or mapsec not in flags:
            continue
        cells = [(x, y) for y, r in enumerate(grid) for x, v in enumerate(r) if v == mapsec]
        if not cells:
            continue  # a Sevii island: another page of the map
        mp, x, y = heal[heal_name]
        towns.append({"mapsec": mapsec.removeprefix("MAPSEC_"), "flag": flags[mapsec], "map": by_id.get(mp, mp),
                      "x": x, "y": y, "cursor": list(cells[0]), "cells": [list(c) for c in cells]})
    return {"action": action, "item": c.get("ITEM_HM02"), "badge": "BADGE03_GET", "maps": maps, "towns": towns}


GYM_LEADERS = ["LEADER_BROCK", "LEADER_MISTY", "LEADER_LT_SURGE", "LEADER_ERIKA", "LEADER_KOGA",
               "LEADER_SABRINA", "LEADER_BLAINE", "LEADER_GIOVANNI"]
LEAGUE = ["ELITE_FOUR_LORELEI", "ELITE_FOUR_BRUNO", "ELITE_FOUR_AGATHA", "ELITE_FOUR_LANCE",
          "CHAMPION_FIRST_SQUIRTLE", "CHAMPION_FIRST_BULBASAUR", "CHAMPION_FIRST_CHARMANDER"]


def gym_levels(trainer_info):
    """Each Gym Leader's highest level, then the Elite Four's and Champion's."""
    by_id = {t["id"]: t for t in trainer_info.values()}
    return {"leaders": [by_id[n]["max_level"] for n in GYM_LEADERS if n in by_id],
            "league": max((by_id[n]["max_level"] for n in LEAGUE if n in by_id), default=0)}


def encode(root, text):
    table = {}
    for line in read(root, "charmap.txt").splitlines():
        m = re.match(r"^'(.)'\s*=\s*([0-9A-Fa-f]{2})\s*$", line)
        if m:
            table.setdefault(m.group(1), int(m.group(2), 16))
    table[" "] = 0x00
    return [table[ch] for ch in text]


def release_info(root):
    """The 'QoL+HARD R14' string the Options screen shows, encoded as in the ROM."""
    p = os.path.join(root, "include", "hack_version.h")
    if not os.path.exists(p):
        return None
    release = re.search(r'HACK_RELEASE_STRING\s+"([^"]+)"', open(p).read()).group(1)
    prefix = "QoL+HARD "
    return {"release": release, "signature": encode(root, prefix), "release_chars": encode(root, "R0123456789")}


def rematches(root, c):
    """The VS Seeker's rematch table (src/vs_seeker.c sRematches): for each trainer, the map
    and the trainer id of each party (0 the first battle, 1 after the VS Seeker, 2 after
    Celadon, 3 after Fuchsia, 4 after the Hall of Fame, 5 later; None where it doesn't change)."""
    text = strip_comments(read(root, "src/vs_seeker.c"))
    body = re.search(r"sRematches\[\]\s*=\s*\{(.*?)\n\};", text, re.S).group(1)
    names = {}
    for name in os.listdir(os.path.join(root, "data", "maps")):
        p = os.path.join(root, "data", "maps", name, "map.json")
        if os.path.exists(p):
            names[json.load(open(p, encoding="utf-8"))["id"]] = name
    out = []
    for ids, mp in re.findall(r"\{\s*\{([^}]*)\}\s*,\s*MAP\((\w+)\)\s*\}", body):
        parties = [None if x.strip() == "SKIP" else c.get(x.strip()) for x in ids.split(",") if x.strip()]
        out.append({"map": names[mp], "parties": parties})
    return out


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    root, name = sys.argv[1], sys.argv[2]
    c = Consts(root, ["include/constants/species.h", "include/constants/pokedex.h", "include/constants/flags.h",
                      "include/constants/vars.h", "include/constants/opponents.h", "include/constants/items.h",
                      "include/constants/global.h", "include/constants/pokemon.h", "include/global.h",
                      "include/constants/battle.h", "include/constants/moves.h", "include/constants/vars.h"])
    species, dex = species_and_dex(root, c)
    trainer_info = trainers(root, c)
    flags = {k.removeprefix("FLAG_"): v for k, v in c.names("FLAG_").items() if 0 <= v < 0x900}
    story_vars = {k.removeprefix("VAR_"): v for k, v in c.names("VAR_").items() if 0x4000 <= v < 0x4100}
    profile = {
        "name": name,
        "release": release_info(root),
        "layout": save_layout(root, c),
        "num_species": c.get("NUM_SPECIES"),
        "dex_count": c.get("NATIONAL_DEX_COUNT"),
        "species": {str(k): v for k, v in sorted(species.items())},
        "species_dex": {str(k): v for k, v in sorted(dex.items())},
        "maps": maps(root),
        "trainer_flags_start": c.get("TRAINER_FLAGS_START"),
        "trainers": {str(k): v for k, v in sorted(trainer_info.items())},
        "level_caps": level_caps(root, c, trainer_info),
        "flags": dict(sorted(flags.items(), key=lambda kv: kv[1])),
        "vars": dict(sorted(story_vars.items(), key=lambda kv: kv[1])),
        "items_count": c.get("ITEMS_COUNT"),
        "poke_balls": [c.get("ITEM_MASTER_BALL"), c.get("ITEM_PREMIER_BALL")],
        "max_level": 100,
        "kanto_mapsec_start": map_sections(root).index("MAPSEC_PALLET_TOWN"),
        "battle_types": {k.removeprefix("BATTLE_TYPE_"): v for k, v in c.names("BATTLE_TYPE_").items() if v < 1 << 31},
        "shiny_odds": c.get("SHINY_ODDS"),
        "gym_levels": gym_levels(trainer_info),
        "items": {k.removeprefix("ITEM_"): v for k, v in sorted(c.names("ITEM_").items(), key=lambda kv: kv[1])
                  if 0 < v < c.get("ITEMS_COUNT")},
        **battle_data(root, c),
        **tm_data(root, c),
        "wild_levels": wild_levels(root),
        "wild_species": wild_species(root),
        "marts": marts(root, c),
        "store_marts": store_marts(root, c, marts(root, c)),
        "evolutions": evolutions(root),
        "evo_items": evo_items(root, c),
        "fly": fly(root, c),
        "rematches": rematches(root, c),
        # Whether a use empties the VS Seeker's battery (100 steps to recharge); R48 removed it.
        "vs_seeker_recharge": "return VSSEEKER_NOT_CHARGED" in open(os.path.join(root, "src/vs_seeker.c")).read(),
    }
    if name == "firered":
        for k, v in KNOWN_VANILLA.items():
            assert profile["layout"][k] == v, (k, profile["layout"][k], v)
    json.dump(profile, sys.stdout, indent=1)
    print()
    print(f"{name}: {len(species)} species (dex up to {profile['dex_count']}), {len(profile['maps'])} maps, "
          f"{len(trainer_info)} trainers, release {profile['release']['release'] if profile['release'] else '-'}, "
          f"level caps {profile['level_caps']}", file=sys.stderr)


if __name__ == "__main__":
    main()
