"""The hack's own data, read from this source tree, for the balance bot.

Everything the draft model and the battle simulation need, parsed from the
files the game is built from (never from memory of the original game):

    species      base stats, types, abilities (three slots), growth, catch rate
    moves        power, type, accuracy, PP, split, priority, effect, flags
    learnsets    level-up moves, TM/HM compatibility, tutor moves, egg moves
    evolutions   every method (level, items, friendship, move, held items...)
    encounters   every wild table (FireRed), with rates and levels
    trainers     every party (species, level, moves, held items, IVs)
    items        names, prices, hold effects
    level caps   the eight Gym Leaders' and the League's

    d = Data("/path/to/pokefirered")      # the hack's source tree
"""
from __future__ import annotations

import json
import os
import re
from functools import cached_property

STATS = ("hp", "atk", "def", "spe", "spa", "spd")
LAND_RATES = [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1]
WATER_RATES = [60, 30, 5, 4, 1]
FISH_RATES = {"OLD_ROD": (0, 2, [70, 30]), "GOOD_ROD": (2, 5, [60, 20, 20]), "SUPER_ROD": (5, 10, [40, 40, 15, 4, 1])}

LEADERS = ["BROCK", "MISTY", "LT_SURGE", "ERIKA", "KOGA", "SABRINA", "BLAINE", "GIOVANNI"]


class Data:
    def __init__(self, tree: str):
        self.tree = tree

    def read(self, path: str) -> str:
        with open(os.path.join(self.tree, path), encoding="utf-8") as f:
            return f.read()

    # ------------------------------------------------------------------ species
    @cached_property
    def species(self) -> dict:
        """SPECIES_X -> dict(stats, types, abilities, growth, catch, exp, gender, friendship)."""
        out = {}
        text = self.read("src/data/pokemon/species_info.h")
        parts = re.split(r"^    \[(SPECIES_\w+)\]\s*=", text, flags=re.M)
        for sp, body in zip(parts[1::2], parts[2::2]):
            b = {k: int(v) for k, v in re.findall(r"\.base(\w+) = (\d+)", body)}
            if not b:
                continue
            types = re.search(r"\.types = \{TYPE_(\w+), TYPE_(\w+)\}", body)
            abil = re.search(r"\.abilities = \{([^}]*)\}", body)
            growth = re.search(r"\.growthRate = (\w+)", body)
            catch = re.search(r"\.catchRate = (\d+)", body)
            exp = re.search(r"\.expYield = (\d+)", body)
            out[sp] = dict(
                stats=dict(hp=b.get("HP", 0), atk=b.get("Attack", 0), defn=b.get("Defense", 0),
                           spe=b.get("Speed", 0), spa=b.get("SpAttack", 0), spd=b.get("SpDefense", 0)),
                types=list(dict.fromkeys(types.groups())) if types else ["NORMAL"],
                abilities=[a for a in (abil.group(1).replace(" ", "").split(",") if abil else []) if a and a != "ABILITY_NONE"],
                ability_slots=[a for a in (abil.group(1).replace(" ", "").split(",") if abil else []) if a],
                growth=growth.group(1) if growth else "GROWTH_MEDIUM_FAST",
                catch=int(catch.group(1)) if catch else 45,
                exp=int(exp.group(1)) if exp else 50,
            )
        return out

    def bst(self, sp: str) -> int:
        return sum(self.species[sp]["stats"].values())

    # ------------------------------------------------------------------ moves
    @cached_property
    def moves(self) -> dict:
        """MOVE_X -> dict(power, type, acc, pp, split, priority, effect, chance, target, flags)."""
        out = {}
        text = self.read("src/data/battle_moves.h")
        for m, body in re.findall(r"\[(MOVE_\w+)\]\s*=\s*\{(.*?)\n    \}", text, re.S):
            g = lambda k, d="0": (re.search(r"\.%s = ([^,\n]+)" % k, body).group(1).strip()
                                  if re.search(r"\.%s = " % k, body) else d)
            out[m] = dict(power=int(g("power")), type=g("type", "TYPE_NORMAL")[5:], acc=int(g("accuracy")),
                          pp=int(g("pp")), split=g("split", "SPLIT_STATUS")[6:], priority=int(g("priority")),
                          effect=g("effect", "EFFECT_HIT"), chance=int(g("secondaryEffectChance")),
                          target=g("target", "MOVE_TARGET_SELECTED"), flags=g("flags", "0"))
        return out

    # ------------------------------------------------------------------ learnsets
    @cached_property
    def level_up(self) -> dict:
        """SPECIES_X -> [(level, MOVE_Y), ...]."""
        lists = {}
        for name, body in re.findall(r"static const u16 (s\w+LevelUpLearnset)\[\] = \{(.*?)\};",
                                     self.read("src/data/pokemon/level_up_learnsets.h"), re.S):
            lists[name] = [(int(l), m) for l, m in re.findall(r"LEVEL_UP_MOVE\(\s*(\d+),\s*(MOVE_\w+)\)", body)]
        out = {}
        for sp, name in re.findall(r"\[(SPECIES_\w+)\]\s*=\s*(s\w+LevelUpLearnset)",
                                   self.read("src/data/pokemon/level_up_learnset_pointers.h")):
            out[sp] = lists.get(name, [])
        return out

    @cached_property
    def tmhm(self) -> dict:
        """SPECIES_X -> set of TM/HM item names it can learn (ITEM_TM01...)."""
        out = {}
        text = self.read("src/data/pokemon/tmhm_learnsets.h")
        parts = re.split(r"^    \[(SPECIES_\w+)\]\s*=", text, flags=re.M)
        for sp, body in zip(parts[1::2], parts[2::2]):
            out[sp] = {"ITEM_" + t[:4] for t in re.findall(r"TMHM\((\w+)\)", body)}  # ITEM_TM06
        return out

    @cached_property
    def tm_moves(self) -> dict:
        """ITEM_TM01 -> MOVE_X (from the item descriptions' move table)."""
        m = re.search(r"sTMHMMoves\[\] =\s*\{(.*?)\};", self.read("src/data/party_menu.h"), re.S)
        moves = re.findall(r"MOVE_\w+", m.group(1)) if m else []
        names = re.findall(r"#define (ITEM_(?:TM|HM)\d\d\w*)\s", self.read("include/constants/items.h"))
        return dict(zip(names, moves))

    @cached_property
    def move_ids(self) -> dict:
        """Move number -> MOVE_X (include/constants/moves.h)."""
        out = {}
        for name, num in re.findall(r"#define (MOVE_\w+) (\d+)\n", self.read("include/constants/moves.h")):
            out.setdefault(int(num), name)
        return out

    @cached_property
    def tutor_moves(self) -> dict:
        """The original move tutors: SPECIES_X -> set of MOVE_Y it can be taught."""
        out = {}
        text = self.read("src/data/pokemon/tutor_learnsets.h")
        parts = re.split(r"^    \[(SPECIES_\w+)\]\s*=", text, flags=re.M)
        for sp, body in zip(parts[1::2], parts[2::2]):
            out[sp] = set(re.findall(r"TUTOR\((MOVE_\w+)\)", body))
        return out

    @cached_property
    def tuner_tutor_badges(self) -> dict:
        """The team tuner's FireRed tutor moves: MOVE_Y -> badges needed (sHackClassicTutorBadges)."""
        body = re.search(r"sHackClassicTutorBadges\[[^]]*\] = \{(.*?)\};", self.read("src/pokemon.c"), re.S).group(1)
        need = {f"MOVE_{t}": int(n) for t, n in re.findall(r"\[TUTOR_MOVE_(\w+)\]\s*=\s*(\d+)", body)}
        moves = {m for ms in self.tutor_moves.values() for m in ms}
        return {m: need.get(m, 0) for m in moves}

    @cached_property
    def modern_tutor(self) -> dict:
        """The hack's modern tutor (Viridian): SPECIES_X -> {MOVE_Y: badges needed}."""
        text = self.read("src/data/pokemon/hack_tutor_learnsets.h")
        first = int(re.search(r"#define (MOVE_FAIRY_WIND) (\d+)", self.read("include/constants/moves.h")).group(2))
        tiers = [int(x) for x in re.search(r"sHackTutorTier\[\] = \{([^}]*)\}", text).group(1).split(",")]
        need = {0: 0, 1: 3, 2: 5}
        out = {}
        for sp, body in re.findall(r"\[(SPECIES_\w+)\] = \{([^}]*)\}", text):
            bits = [int(x, 16) for x in body.split(",")]
            out[sp] = {self.move_ids[first + i]: need[tiers[i]] for i in range(len(tiers))
                       if bits[i // 8] & (1 << (i % 8)) and first + i in self.move_ids}
        return out

    @cached_property
    def egg_moves(self) -> dict:
        """SPECIES_X (family base) -> [MOVE_Y, ...]."""
        out = {}
        for sp, body in re.findall(r"egg_moves\((\w+),(.*?)\)", self.read("src/data/pokemon/egg_moves.h"), re.S):
            out["SPECIES_" + sp] = re.findall(r"MOVE_\w+", body)
        return out

    # ------------------------------------------------------------------ evolutions
    @cached_property
    def evolutions(self) -> dict:
        """SPECIES_X -> [(method, param, SPECIES_Y), ...] with method without the EVO_ prefix."""
        out = {}
        text = self.read("src/data/pokemon/evolution.h")
        for sp, body in re.findall(r"\[(SPECIES_\w+)\]\s*=\s*\{(.*?)\}\},", text, re.S):
            out[sp] = [(m[4:], p.strip(), t) for m, p, t in re.findall(r"\{(EVO_\w+), ([^,]+), (SPECIES_\w+)", body)]
        return out

    @cached_property
    def pre_evolution(self) -> dict:
        out = {}
        for sp, evos in self.evolutions.items():
            for _m, _p, t in evos:
                out.setdefault(t, sp)
        return out

    def family_base(self, sp: str) -> str:
        while sp in self.pre_evolution:
            sp = self.pre_evolution[sp]
        return sp

    def family(self, sp: str) -> set:
        base, out, todo = self.family_base(sp), set(), [self.family_base(sp)]
        while todo:
            s = todo.pop()
            if s not in out:
                out.add(s)
                todo += [t for _m, _p, t in self.evolutions.get(s, [])]
        return out

    # ------------------------------------------------------------------ encounters
    @cached_property
    def map_sections(self) -> dict:
        out = {}
        import glob
        for f in glob.glob(os.path.join(self.tree, "data/maps/*/map.json")):
            m = json.load(open(f, encoding="utf-8"))
            out[m["id"]] = m.get("region_map_section", "")
        return out

    @cached_property
    def encounters(self) -> dict:
        """MAP_X -> {method: [(SPECIES_Y, min, max, percent), ...]} (FireRed tables; fishing split by rod)."""
        d = json.loads(self.read("src/data/wild_encounters.json"))
        out = {}
        for g in d["wild_encounter_groups"]:
            for e in g["encounters"]:
                if "FireRed" not in e.get("base_label", ""):
                    continue
                t = out.setdefault(e["map"], {})
                for key, rates in (("land_mons", LAND_RATES), ("water_mons", WATER_RATES),
                                   ("rock_smash_mons", WATER_RATES)):
                    if key in e:
                        t[key[:-5]] = [(m["species"], m["min_level"], m["max_level"], r)
                                       for m, r in zip(e[key]["mons"], rates)]
                if "fishing_mons" in e:
                    mons = e["fishing_mons"]["mons"]
                    for rod, (a, b, rates) in FISH_RATES.items():
                        t[rod.lower()] = [(m["species"], m["min_level"], m["max_level"], r)
                                          for m, r in zip(mons[a:b], rates)]
        return out

    # ------------------------------------------------------------------ trainers
    @cached_property
    def natures(self) -> list:
        """NATURE_X names (without the prefix) in number order."""
        return [n for n, _ in sorted(re.findall(r"#define NATURE_(\w+)\s+(\d+)", self.read("include/constants/pokemon.h")),
                                     key=lambda x: int(x[1])) if n != "COUNT"][:25]

    @cached_property
    def trainers(self) -> dict:
        """TRAINER_X -> dict(cls, name, party=[dict(species, lvl, moves, item, iv)], double, items)."""
        parties = {}
        for name, body in re.findall(r"static const struct \w+ (sParty_\w+)\[\] = \{(.*?)\n\};",
                                     self.read("src/data/trainer_parties.h"), re.S):
            mons = []
            for mon in re.findall(r"\{(.*?)\n    \}", body, re.S):
                sp = re.search(r"\.species = (SPECIES_\w+)", mon)
                if not sp:
                    continue
                mv = re.search(r"\.moves = \{([^}]*)\}", mon)
                it = re.search(r"\.heldItem = (ITEM_\w+)", mon)
                iv = re.search(r"\.iv = (\d+)", mon)
                nat = re.search(r"\.nature = NATURE_(\w+) \+ 1", mon)
                evs = re.search(r"\.evs = \{([^}]*)\}", mon)
                ab = re.search(r"\.abilityNum = (\d+)", mon)
                mons.append(dict(species=sp.group(1), lvl=int(re.search(r"\.lvl = (\d+)", mon).group(1)),
                                 moves=[x for x in re.findall(r"MOVE_\w+", mv.group(1)) if x != "MOVE_NONE"] if mv else None,
                                 item=it.group(1) if it and it.group(1) != "ITEM_NONE" else None,
                                 iv=int(iv.group(1)) if iv else 0,
                                 nature=self.natures.index(nat.group(1)) if nat else None,
                                 evs=dict(zip(("hp", "atk", "defn", "spe", "spa", "spd"),
                                              map(int, evs.group(1).split(",")))) if evs else None,
                                 ability_slot=int(ab.group(1)) - 1 if ab and int(ab.group(1)) else None))
            parties[name] = mons
        out = {}
        text = self.read("src/data/trainers.h")
        for tid, body in re.findall(r"\[(TRAINER_\w+)\] = \{(.*?)\n    \},", text, re.S):
            p = re.search(r"\.party = \w+\((sParty_\w+)\)", body)
            if not p or p.group(1) not in parties:
                continue
            cls = re.search(r"\.trainerClass = TRAINER_CLASS_(\w+)", body)
            nm = re.search(r'\.trainerName = _\("([^"]*)"\)', body)
            items = re.search(r"\.items = \{([^}]*)\}", body)
            out[tid] = dict(cls=cls.group(1) if cls else "", name=nm.group(1) if nm else tid,
                            party=parties[p.group(1)],
                            double="doubleBattle = TRUE" in body, female="F_TRAINER_FEMALE" in body,
                            items=[x for x in re.findall(r"ITEM_\w+", items.group(1)) if x != "ITEM_NONE"] if items else [])
        return out

    @cached_property
    def charmap(self) -> dict:
        """One character -> its byte in the game's text encoding (charmap.txt)."""
        return {c: int(h, 16) for c, h in re.findall(r"^'(.)'\s*=\s*([0-9A-F]{2})\s*$", self.read("charmap.txt"), re.M)}

    def encode(self, text: str) -> list:
        return [self.charmap[c] for c in text]

    @cached_property
    def species_names(self) -> dict:
        return dict(re.findall(r'\[(SPECIES_\w+)\] = _\("([^"]*)"\)', self.read("src/data/text/species_names.h")))

    def trainer_personalities(self, tid: str, natures: bool = True) -> list:
        """The personality value of each of a trainer's Pokemon, as CreateNPCTrainerParty
        (battle_main.c) makes it: a base by gender, plus a name hash that is never reset
        between Pokemon (each one adds the trainer's name and its own species' name again)."""
        t = self.trainers[tid]
        base = 0x80 if t["double"] else 0x78 if t["female"] else 0x88
        h, out = 0, []
        for p in t["party"]:
            h += sum(self.encode(t["name"])) + sum(self.encode(self.species_names[p["species"]]))
            pers = (base + (h << 8)) & 0xFFFFFFFF
            while natures and p.get("nature") is not None and pers % 25 != p["nature"]:
                pers = (pers + 256) & 0xFFFFFFFF  # a chosen nature (R34): steps of 256 keep the low byte
            out.append(pers)
        return out

    # ------------------------------------------------------------------ items
    @cached_property
    def items(self) -> dict:
        d = json.loads(self.read("src/data/items.json"))
        return {it["itemId"]: dict(name=it.get("english", it["itemId"]), price=it.get("price", 0),
                                   hold=it.get("holdEffect", "HOLD_EFFECT_NONE"), param=it.get("holdEffectParam", 0))
                for it in d["items"]}

    # ------------------------------------------------------------------ level caps
    @cached_property
    def weights(self) -> dict:
        """SPECIES_X -> its Pokedex weight in tenths of a kg (Low Kick, Grass Knot, Heavy Slam, Heat Crash)."""
        import re
        dex = dict(re.findall(r"\[NATIONAL_DEX_(\w+)\]\s*=\s*\{.*?\.weight = (\d+)",
                              self.read("src/data/pokemon/pokedex_entries.h"), re.S))
        out = {}
        for sp in self.species:
            w = dex.get(sp[8:])
            if w is not None:
                out[sp] = int(w)
        return out

    @cached_property
    def level_caps(self) -> dict:
        """Each leader's cap (their strongest Pokemon), keyed by leader name, and LEAGUE."""
        caps = {}
        for name in LEADERS:
            t = self.trainers.get("TRAINER_LEADER_" + name)
            if t:
                caps[name] = max(m["lvl"] for m in t["party"])
        league = ["TRAINER_ELITE_FOUR_LORELEI", "TRAINER_ELITE_FOUR_BRUNO", "TRAINER_ELITE_FOUR_AGATHA",
                  "TRAINER_ELITE_FOUR_LANCE", "TRAINER_CHAMPION_FIRST_SQUIRTLE", "TRAINER_CHAMPION_FIRST_BULBASAUR",
                  "TRAINER_CHAMPION_FIRST_CHARMANDER"]
        caps["LEAGUE"] = max(m["lvl"] for t in league if t in self.trainers for m in self.trainers[t]["party"])
        # No cap after the first Champion. The bot's player is at the round 2 Champion's ace level.
        champ2 = [t for t in self.trainers if t.startswith("TRAINER_CHAMPION_REMATCH_")]
        if champ2:
            caps["ROUND2"] = max(m["lvl"] for t in champ2 for m in self.trainers[t]["party"])
        return caps
