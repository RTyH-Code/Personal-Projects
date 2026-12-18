"""The story timeline: what a player can reach before each boss.

Each stop is a boss fight, in the usual order. For each, the timeline says
which map sections are open (and so which wild tables, item balls, gifts and
shops), which ways of meeting Pokemon work (rods, Surf), which badges are
held, the level cap, and which evolution items can be had. Everything is
cumulative: a stop has all of the stops before it.

    t = Timeline(data)
    t.stop("ERIKA")  -> Stop(...)
"""
from __future__ import annotations

import glob
import json
import os
import re
from dataclasses import dataclass, field

# Map sections first reached before each boss (the usual order). A section
# covers a town's buildings too. Gyms are handled by name: a leader's own gym
# gives its rewards only after the fight.
STRETCHES = [
    ("BROCK", ["PALLET_TOWN", "ROUTE_1", "VIRIDIAN_CITY", "ROUTE_22", "ROUTE_2", "VIRIDIAN_FOREST", "PEWTER_CITY"], set()),
    ("MISTY", ["ROUTE_3", "MT_MOON", "ROUTE_4", "CERULEAN_CITY", "ROUTE_24", "ROUTE_25"], set()),
    ("LT_SURGE", ["ROUTE_5", "ROUTE_6", "VERMILION_CITY", "S_S_ANNE", "ROUTE_11", "DIGLETTS_CAVE"], {"old_rod"}),
    ("ERIKA", ["ROUTE_9", "ROUTE_10", "ROCK_TUNNEL", "LAVENDER_TOWN", "ROUTE_8", "ROUTE_7", "CELADON_CITY",
               "ROUTE_16"], set()),
    ("KOGA", ["POKEMON_TOWER", "ROUTE_12", "ROUTE_13", "ROUTE_14", "ROUTE_15", "ROUTE_17", "ROUTE_18",
              "FUCHSIA_CITY", "KANTO_SAFARI_ZONE"], {"good_rod", "super_rod"}),
    ("SABRINA", ["SAFFRON_CITY", "SILPH_CO", "POWER_PLANT", "ROUTE_19", "ROUTE_20", "SEAFOAM_ISLANDS",
                 "ROUTE_21", "CINNABAR_ISLAND"], {"water"}),
    ("BLAINE", ["POKEMON_MANSION"], set()),
    ("GIOVANNI", ["ONE_ISLAND", "KINDLE_ROAD", "TREASURE_BEACH", "MT_EMBER", "TWO_ISLAND", "CAPE_BRINK",
                  "THREE_ISLAND", "BOND_BRIDGE", "BERRY_FOREST", "THREE_ISLE_PORT"], {"rock_smash"}),
    ("LEAGUE", ["ROUTE_23", "KANTO_VICTORY_ROAD", "INDIGO_PLATEAU"], set()),
    # The post-game: Sevii Islands 4-7 and Cerulean Cave (it opens after the Sevii story, before most
    # players' round 2), then the round 2 League. Mewtwo and the legendaries' islands are left out:
    # a run doesn't count on them.
    ("ROUND2", ["CERULEAN_CAVE", "FOUR_ISLAND", "ICEFALL_CAVE", "FIVE_ISLAND", "FIVE_ISLE_MEADOW", "MEMORIAL_PILLAR",
                "RESORT_GORGEOUS", "WATER_LABYRINTH", "LOST_CAVE", "ROCKET_WAREHOUSE", "SIX_ISLAND",
                "WATER_PATH", "RUIN_VALLEY", "GREEN_PATH", "OUTCAST_ISLAND", "PATTERN_BUSH", "ALTERING_CAVE",
                "DOTTED_HOLE", "SEVEN_ISLAND", "TRAINER_TOWER", "TRAINER_TOWER_2", "CANYON_ENTRANCE",
                "SEVAULT_CANYON", "TANOBY_KEY", "TANOBY_RUINS"], set()),
]
# Each stop's fights in order, healed between them. "*" is the rival's starter, the one strong against
# the player's (nuzlocke.rival_tid fills it in).
BOSS_TRAINERS = {
    "BROCK": ["TRAINER_RIVAL_ROUTE22_EARLY_*", "TRAINER_LEADER_BROCK"],
    "MISTY": ["TRAINER_RIVAL_CERULEAN_*", "TRAINER_LEADER_MISTY"],
    "LT_SURGE": ["TRAINER_RIVAL_SS_ANNE_*", "TRAINER_LEADER_LT_SURGE"],
    "ERIKA": ["TRAINER_LEADER_ERIKA"],
    "KOGA": ["TRAINER_BOSS_GIOVANNI", "TRAINER_RIVAL_POKEMON_TOWER_*", "TRAINER_LEADER_KOGA"],
    "SABRINA": ["TRAINER_RIVAL_SILPH_*", "TRAINER_BOSS_GIOVANNI_2", "TRAINER_LEADER_SABRINA"],
    "BLAINE": ["TRAINER_LEADER_BLAINE"], "GIOVANNI": ["TRAINER_LEADER_GIOVANNI"],
    "LEAGUE": ["TRAINER_RIVAL_ROUTE22_LATE_*", "TRAINER_ELITE_FOUR_LORELEI", "TRAINER_ELITE_FOUR_BRUNO",
               "TRAINER_ELITE_FOUR_AGATHA", "TRAINER_ELITE_FOUR_LANCE", "TRAINER_CHAMPION_FIRST_*"],
    "ROUND2": ["TRAINER_ELITE_FOUR_LORELEI_2", "TRAINER_ELITE_FOUR_BRUNO_2", "TRAINER_ELITE_FOUR_AGATHA_2",
               "TRAINER_ELITE_FOUR_LANCE_2", "TRAINER_CHAMPION_REMATCH_*"],
}
GYM_MAPS = {"BROCK": "PewterCity_Gym", "MISTY": "CeruleanCity_Gym", "LT_SURGE": "VermilionCity_Gym",
            "ERIKA": "CeladonCity_Gym", "KOGA": "FuchsiaCity_Gym", "SABRINA": "SaffronCity_Gym",
            "BLAINE": "CinnabarIsland_Gym", "GIOVANNI": "ViridianCity_Gym"}
ORDER = [s[0] for s in STRETCHES]
# Celadon 4F sells the stones from the start; the newer held evolution items need five badges.
HELD_EVO_ITEMS = {"ITEM_RAZOR_CLAW", "ITEM_RAZOR_FANG", "ITEM_PROTECTOR", "ITEM_ELECTIRIZER", "ITEM_MAGMARIZER",
                  "ITEM_DUBIOUS_DISC", "ITEM_REAPER_CLOTH", "ITEM_PEAT_BLOCK", "ITEM_BLACK_AUGURITE"}


@dataclass
class Stop:
    boss: str
    index: int
    badges: int
    cap: int
    sections: set
    methods: set
    maps: set
    tms: set = field(default_factory=set)
    items: set = field(default_factory=set)  # anything buyable or found by now (evolution items included)
    tutors: set = field(default_factory=set)  # moves the original tutors on maps open by now teach

    @property
    def trainers(self):
        return BOSS_TRAINERS[self.boss]


class Timeline:
    def __init__(self, data):
        self.d = data
        self.map_dirs = {}
        for f in glob.glob(os.path.join(data.tree, "data/maps/*/map.json")):
            m = json.load(open(f, encoding="utf-8"))
            self.map_dirs[m["id"]] = (os.path.basename(os.path.dirname(f)), m.get("region_map_section", "")[7:])
        self.tutor_maps = self._tutor_maps()
        self.stops = self._build()

    def _tutor_maps(self) -> dict:
        """MOVE_X -> the map folder of the original tutor that teaches it."""
        moves = {re.sub(r"_", "", m).lower(): "MOVE_" + m
                 for m in re.findall(r"MOVETUTOR_(\w+)", self.d.read("data/scripts/move_tutors.inc"))}
        out = {}
        for p in glob.glob(os.path.join(self.d.tree, "data/maps/*/scripts.inc")) + \
                [os.path.join(self.d.tree, "data/scripts/move_tutors.inc")]:
            text = open(p, encoding="utf-8").read()
            mdir = os.path.basename(os.path.dirname(p))
            for m in re.finditer(r"^(\w*?)_?EventScript_(\w+)Tutor::", text, re.M):
                label, name = m.group(1), m.group(2)
                key = name.lower()
                if key not in moves:
                    continue
                if p.endswith("move_tutors.inc"):
                    if label:  # VictoryRoad_2F_EventScript_DoubleEdgeTutor
                        out.setdefault(moves[key], label)
                elif label == mdir:
                    out[moves[key]] = mdir
        return out

    def _items_on(self, map_dir: str) -> set:
        """Items from a map: item balls, gifts, and its marts."""
        out = set()
        mj = json.load(open(os.path.join(self.d.tree, "data/maps", map_dir, "map.json"), encoding="utf-8"))
        balls = self.d.read("data/scripts/item_ball_scripts.inc")
        for o in mj.get("object_events") or []:
            if "ITEM_BALL" in o.get("graphics_id", ""):
                m = re.search(r"^%s::\s*\n\s*finditem (ITEM_\w+)" % re.escape(o["script"]), balls, re.M)
                if m:
                    out.add(m.group(1))
        for b in mj.get("bg_events") or []:
            if b.get("type") == "hidden_item":
                out.add(b["item"])
        p = os.path.join(self.d.tree, "data/maps", map_dir, "scripts.inc")
        if os.path.exists(p):
            text = open(p, encoding="utf-8").read()
            out |= set(re.findall(r"giveitem(?:_msg [^,]+,)?\s+(ITEM_\w+)", text))
            out |= set(re.findall(r"\.2byte (ITEM_\w+)", text)) - {"ITEM_NONE"}
            out |= set(re.findall(r"setvar VAR_TEMP_1, (ITEM_\w+)", text))  # the Game Corner's prizes
        return out

    def _build(self) -> list:
        stops, sections, methods, maps, items = [], set(), {"land"}, set(), set()
        beaten = []
        for i, (boss, secs, new_methods) in enumerate(STRETCHES):
            sections |= set(secs)
            methods |= new_methods
            for mid, (mdir, sec) in self.map_dirs.items():
                if sec in sections and mid not in maps:
                    gym_leader = next((b for b, g in GYM_MAPS.items() if g == mdir), None)
                    if gym_leader and gym_leader not in beaten:
                        continue  # a gym's own rewards come after its fight
                    maps.add(mid)
                    items |= self._items_on(mdir)
            # gyms already beaten: their rewards
            for b in beaten:
                gm = "MAP_" + re.sub(r"(?<!^)(?=[A-Z])", "_", GYM_MAPS[b]).upper().replace("__", "_")
                for mid, (mdir, _sec) in self.map_dirs.items():
                    if mdir == GYM_MAPS[b] and mid not in maps:
                        maps.add(mid)
                        items |= self._items_on(mdir)
            badges = min(i, 8)
            dirs = {self.map_dirs[mid][0] for mid in maps}
            usable = {x for x in items if x not in HELD_EVO_ITEMS or badges >= 5}
            cap = self.d.level_caps.get(boss, self.d.level_caps["LEAGUE"])
            stops.append(Stop(boss, i, badges, cap, set(sections), set(methods), set(maps),
                              {x for x in usable if x.startswith(("ITEM_TM", "ITEM_HM"))}, set(usable),
                              {mv for mv, md in self.tutor_maps.items() if md in dirs}))
            if boss in GYM_MAPS:
                beaten.append(boss)
        return stops

    def stop(self, boss: str) -> Stop:
        return self.stops[ORDER.index(boss)]

    def encounter_areas(self, stop: Stop) -> dict:
        """Map section -> [(species, min, max, percent, method), ...] for the methods open by then."""
        out = {}
        for mid in sorted(stop.maps):
            sec = self.map_dirs[mid][1]
            for method, mons in self.d.encounters.get(mid, {}).items():
                if method in stop.methods:
                    out.setdefault(sec, []).extend((sp, lo, hi, pct, method) for sp, lo, hi, pct in mons)
        return out
