"""Nuzlocke balance runs: a careful player's team against each boss, over many seeds.

One run plays the whole story's bosses in order (the eight Gym Leaders, then
the Elite Four and Champion back to back), the way a careful Nuzlocke player
would, from the hack's own data:

- Encounters: the first Pokemon met in each area by the time of each boss
  (timeline.py), with the dupes clause, caught with the game's catch formula
  (Great Balls at low HP). Gifts come when the story gives them.
- Builds: the free team tuner gives every Pokemon 31 IVs and the nature that
  suits it; its moves are any level-up move up to its level, its egg moves,
  and the TMs reachable by then. EVs grow with level (all of them, by the
  cap, moved into its attacking stat and Speed with the tuner).
- Evolutions: by level, by any stone or item that can be had by then, by
  friendship (assumed once a Pokemon has been with the team for one boss).
- Levels: every Pokemon at the boss's level cap (the rematches and the Lucky
  Egg get a team there).
- The team: a core six that the player trains. Before each boss, Pokemon
  lost since the last one are replaced by the best of the box for that boss,
  and one more may be swapped in if it's clearly better. The League's five
  fights use one team, healed between fights.
- Moves: the four that do the most against the boss, then status, set-up and
  field moves in place of attacks where the battle shows they help (a short
  simulated fight against the boss's team decides). Hidden Power: the tuner
  sets its type to the best one for the boss; a casual player has whatever
  type its random IVs give.
- Badges: the player's stat boosts (Boulder, Thunder, Soul, Volcano).
- Items in battle: under the no-items rule (the tuned player's default) none,
  for the player or the boss (R31: the rule covers trainers too); otherwise a bag of the healing, status and X items for sale or found by
  then (BAG), stocked before each boss and once for the whole League.
- Battles: battle.py, with both sides' status, set-up and field moves. A
  Pokemon that faints is gone for good; a run ends when a whole team faints.

    python3 nuzlocke.py [--seeds N] [--player tuned|casual] [--items on|off] [--tree PATH]
prints, per boss, how often runs reach it, win it and how many Pokemon die.
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calc  # noqa: E402
import battle  # noqa: E402
from battle import Battler, fight  # noqa: E402
from data import Data  # noqa: E402
from timeline import ORDER, Timeline  # noqa: E402

STARTERS = ["SPECIES_BULBASAUR", "SPECIES_CHARMANDER", "SPECIES_SQUIRTLE"]
RIVAL_STARTER = {"SPECIES_BULBASAUR": "CHARMANDER", "SPECIES_CHARMANDER": "SQUIRTLE", "SPECIES_SQUIRTLE": "BULBASAUR"}


def rival_tid(tid: str, starter: str) -> str:
    """The rival's and Champion's teams depend on the player's starter: theirs is the one strong against it."""
    return tid.replace("*", RIVAL_STARTER.get(starter, "SQUIRTLE"))
# Gifts and prizes, first available before this boss (one each).
GIFTS = {
    "BROCK": ["SPECIES_MACHOP"],
    "MISTY": ["SPECIES_MAGIKARP"],
    "ERIKA": ["SPECIES_EEVEE", "SPECIES_ABRA", "SPECIES_CLEFAIRY", "SPECIES_DRATINI"],
    "KOGA": ["SPECIES_SCYTHER", "SPECIES_PORYGON"],
    "SABRINA": ["SPECIES_LAPRAS", "SPECIES_HITMONLEE"],
    "BLAINE": ["SPECIES_OMANYTE", "SPECIES_AERODACTYL"],
}


# Stationary Pokemon (not the legendaries) and in-game trades: the map they're on, and for a static,
# the key item it needs. A trade gives the received species for an alive Pokemon of the asked-for
# family (FireRed's side of each trade, src/data/ingame_trades.h).
STATICS = [("SPECIES_SNORLAX", "Route12", "ITEM_POKE_FLUTE"), ("SPECIES_SNORLAX", "Route16", "ITEM_POKE_FLUTE"),
           ("SPECIES_ELECTRODE", "PowerPlant", None), ("SPECIES_HYPNO", "ThreeIsland_BerryForest", None)]
# Legendaries, for rulesets that give unique encounters a free pass (--legends): the stop they're
# first available before. The birds are where FireRed has them; a knocked-out bird is gone until the
# Champion, so its catch is one attempt. The post-game ones wait for the first Hall of Fame, and in
# this hack one that's knocked out or fled from stays for another try, so they're always caught.
# Mewtwo isn't one of them: since R40 it won't battle until the round 2 Champion is beaten (a free
# pass for it alone made round 2 a walkover), but `--legends mewtwo` still adds it, for comparison.
BIRDS = [("SPECIES_ZAPDOS", "SABRINA"), ("SPECIES_ARTICUNO", "SABRINA"), ("SPECIES_MOLTRES", "GIOVANNI")]
POSTGAME_LEGENDS = ["SPECIES_MEW", "SPECIES_CELEBI", "SPECIES_RAIKOU", "SPECIES_ENTEI",
                    "SPECIES_SUICUNE", "SPECIES_REGIROCK", "SPECIES_REGICE", "SPECIES_REGISTEEL",
                    "SPECIES_KYOGRE", "SPECIES_GROUDON", "SPECIES_RAYQUAZA", "SPECIES_LATIAS", "SPECIES_LATIOS",
                    "SPECIES_JIRACHI", "SPECIES_LUGIA", "SPECIES_HO_OH", "SPECIES_DEOXYS"]
TRADES_FILE = "src/data/ingame_trades.h"
# how many balls a careful player throws before the encounter is lost: Abra teleports at once,
# Voltorb and Electrode may blow up
THROWS = {"SPECIES_ABRA": 1, "SPECIES_VOLTORB": 3, "SPECIES_ELECTRODE": 3}


def trades(d: Data) -> list:
    """[(map folder, received species, asked-for species)], FireRed's."""
    import re
    text = d.read(TRADES_FILE)
    text = re.sub(r"#elif.*?#endif|#else.*?#endif", "", text, flags=re.S)
    out = []
    for block in re.split(r"\[INGAME_TRADE_\w+\]\s*=", text)[1:]:
        got = re.search(r"\.species = (SPECIES_\w+)", block).group(1)
        asked = re.search(r"\.requestedSpecies = (SPECIES_\w+)", block).group(1)
        out.append([got, asked])
    names = re.findall(r"#define (INGAME_TRADE_\w+)\s+(\d+)", d.read("include/constants/trade.h"))
    import glob
    where = {}
    for f in glob.glob(os.path.join(d.tree, "data/maps/*/scripts.inc")):
        for name in re.findall(r"INGAME_TRADE_\w+", open(f, encoding="utf-8").read()):
            where[name] = os.path.basename(os.path.dirname(f))
    return [(where.get(name), *out[int(num)]) for name, num in names if int(num) < len(out) and name in where]


def catch(rng, d: Data, sp: str, stop) -> bool:
    ball = 2.0 if "ITEM_ULTRA_BALL" in stop.items else 1.5 if "ITEM_GREAT_BALL" in stop.items else 1.0
    p = catch_chance(d.species[sp]["catch"], ball)
    return rng.random() < 1 - (1 - p) ** THROWS.get(sp, 10)


def catch_chance(catch_rate: int, ball: float = 1.5) -> float:
    """Gen 3: one throw at a Pokemon at 1 HP, no status."""
    a = min(255, int(catch_rate * ball))
    if a >= 255:
        return 1.0
    b = 1048560 / math.sqrt(math.sqrt(16711680 / a))
    return (b / 65536) ** 4


class Mon:
    def __init__(self, species, since, rng=None):
        self.species = species
        self.since = since  # boss index it joined before
        self.alive = True
        # the IVs it was caught with: a player who doesn't tune gets their Hidden Power type
        ivs = [rng.randint(0, 31) for _ in range(6)] if rng else [15] * 6
        self.hidden_power = calc.hidden_power(ivs)


def evolve(d: Data, mon: Mon, level: int, stop, held_for: int) -> str:
    sp = mon.species
    for _ in range(3):
        nxt = None
        for method, param, target in d.evolutions.get(sp, []):
            if method.startswith("LEVEL") and method != "LEVEL_SHEDINJA" and param.isdigit() and int(param) <= level:
                nxt = target
            elif method.startswith("ITEM") and param in stop.items:
                nxt = target  # stones and items (and the male/female-only ones, close enough)
            elif method == "MOVE" and param in learnable(d, sp, level, stop):
                nxt = target  # Piloswine, Lickitung, Tangela...: the tuner teaches the move
            elif method == "MOVE_TYPE" and any(d.moves[m]["type"] == param.replace("TYPE_", "")
                                               for m in learnable(d, sp, level, stop)):
                nxt = target
            elif method.startswith("FRIENDSHIP") and held_for >= 1:
                nxt = target
            elif method == "TRADE" or (method == "TRADE_ITEM" and param in stop.items):
                nxt = target
            if nxt:
                break
        if not nxt:
            break
        sp = nxt
    return sp


# The player being modelled. "tuned" (the default) uses everything the hack offers; "casual"
# is a player who doesn't use the tuner, tutors or held items and trails the cap by two levels.
# items: whether items may be used in battle (a serious run plays by the no-items rule).
# "curve" is the tuned player at the level a team reaches without grinding (level_curve.py: the
# lowest of an even team of six, medium slow), never above the cap; as HeartGold QoL+Hard's
# "bosses at a player's levels".
PROFILE = {"tuned": dict(ivs=31, nature=True, ev_rate=8, extras=True, under_cap=0, items=False),
           "casual": dict(ivs=15, nature=False, ev_rate=4, extras=False, under_cap=2, items=True),
           "curve": dict(ivs=31, nature=True, ev_rate=8, extras=True, under_cap=0, items=False, curve=True)}
P = dict(PROFILE["tuned"])
P["name"] = "tuned"

# The bag before each boss: this many of each item that can be had by then (the League: twice as
# many, for all five fights). Money isn't modelled; these are what a careful player carries.
BAG = {"ITEM_POTION": 6, "ITEM_SUPER_POTION": 6, "ITEM_HYPER_POTION": 6, "ITEM_MAX_POTION": 3,
       "ITEM_FULL_RESTORE": 3, "ITEM_FRESH_WATER": 4, "ITEM_SODA_POP": 4, "ITEM_LEMONADE": 4,
       "ITEM_MOOMOO_MILK": 4, "ITEM_ENERGY_POWDER": 3, "ITEM_ENERGY_ROOT": 3, "ITEM_HEAL_POWDER": 3,
       "ITEM_FULL_HEAL": 4, "ITEM_AWAKENING": 3, "ITEM_PARALYZE_HEAL": 3, "ITEM_ANTIDOTE": 3,
       "ITEM_BURN_HEAL": 3, "ITEM_ICE_HEAL": 2, "ITEM_X_ATTACK": 2, "ITEM_X_SPECIAL": 2, "ITEM_X_SPEED": 2,
       "ITEM_X_DEFEND": 1}


def bag_for(stop) -> dict | None:
    if not P["items"]:
        return None
    n = 2 if stop.boss in ("LEAGUE", "ROUND2") else 1
    return {i: c * n for i, c in BAG.items() if i in stop.items}


_CURVE = {}


def player_level(d: Data, stop) -> int:
    """The team's level at this stop: the cap (less under_cap), or with the curve profile the
    level a team reaches without grinding, on arrival at the stop's first fight."""
    level = stop.cap - P["under_cap"]
    if not P.get("curve") or stop.boss == "ROUND2":  # no cap after the Champion: everyone can train up
        return level
    if not _CURVE:
        import level_curve
        import timeline as _tl
        plan = level_curve.stretches(d)
        rows = level_curve.run(plan, d, level_curve.GROWTH["medium slow"], "even")
        i = 0
        for b in _tl.ORDER:
            _CURVE[b] = rows[i][0]
            i += len(_tl.BOSS_TRAINERS[b])
    return min(level, _CURVE[stop.boss])


def learnable(d: Data, sp: str, level: int, stop) -> set:
    moves = {m for lv, m in d.level_up.get(sp, []) if lv <= level}
    for tm in stop.tms:
        if tm in d.tmhm.get(sp, set()) and tm in d.tm_moves:
            moves.add(d.tm_moves[tm])
    if not P["extras"]:
        return moves
    for pre in d.family(sp):
        if d.family_base(pre) == pre:
            moves |= set(d.egg_moves.get(pre, []))
    # The team tuner teaches every FireRed tutor move its badges allow (and the
    # tutors themselves teach theirs wherever the player has reached).
    moves |= {m for m in d.tutor_moves.get(sp, set())
              if m in stop.tutors or stop.badges >= d.tuner_tutor_badges.get(m, 99)}
    moves |= {m for m, need in d.modern_tutor.get(sp, {}).items() if stop.badges >= need}
    return moves


# Held items a player would give out: one of each found item, the buyable berries for several.
HOLD = (["ITEM_LEFTOVERS", "ITEM_CHOICE_BAND", "ITEM_QUICK_CLAW", "ITEM_FOCUS_BAND", "ITEM_KINGS_ROCK",
         "ITEM_RAZOR_FANG", "ITEM_SCOPE_LENS", "ITEM_RAZOR_CLAW", "ITEM_BRIGHT_POWDER", "ITEM_LAX_INCENSE",
         "ITEM_SHELL_BELL", "ITEM_WHITE_HERB", "ITEM_LIGHT_BALL", "ITEM_THICK_CLUB", "ITEM_SEA_INCENSE"]
        + sorted(calc.TYPE_ITEMS))
BERRIES = ["ITEM_SITRUS_BERRY", "ITEM_LUM_BERRY", "ITEM_CHESTO_BERRY", "ITEM_LIECHI_BERRY", "ITEM_PETAYA_BERRY",
           "ITEM_SALAC_BERRY", "ITEM_ORAN_BERRY", "ITEM_CHERI_BERRY", "ITEM_PECHA_BERRY", "ITEM_RAWST_BERRY"]
# move effects the bot doesn't play (two-turn moves, self-KOs, recharging): left out of its move sets
SKIP = ("EFFECT_EXPLOSION", "EFFECT_RECHARGE", "EFFECT_TWO_TURNS_ATTACK", "EFFECT_SOLAR_BEAM",
        "EFFECT_SEMI_INVULNERABLE", "EFFECT_OHKO", "EFFECT_FUTURE_SIGHT", "EFFECT_DREAM_EATER", "EFFECT_FOCUS_PUNCH",
        "EFFECT_SKY_ATTACK", "EFFECT_RAZOR_WIND", "EFFECT_SKULL_BASH", "EFFECT_BIDE", "EFFECT_COUNTER",
        "EFFECT_MIRROR_COAT", "EFFECT_ENDEAVOR", "EFFECT_FALSE_SWIPE", "EFFECT_SNORE",
        "EFFECT_FAKE_OUT", "EFFECT_SPIT_UP", "EFFECT_PURSUIT", "EFFECT_REVENGE", "EFFECT_RAMPAGE", "EFFECT_UPROAR",
        "EFFECT_ROLLOUT", "EFFECT_FURY_CUTTER", "EFFECT_PRESENT", "EFFECT_MAGNITUDE", "EFFECT_TRAP",
        "EFFECT_ERUPTION", "EFFECT_WATER_SPOUT", "EFFECT_SPIT_UP")
UTILITY = (battle.SLEEP | battle.PARA | battle.TOXIC | battle.POISON | battle.BURN | battle.CONFUSE | battle.RECOVER
           | set(battle.SETUP) | set(battle.LOWER) | set(battle.SCREENS) | set(battle.WEATHER)
           | {"EFFECT_YAWN", "EFFECT_REST", "EFFECT_LEECH_SEED", "EFFECT_SPIKES", "EFFECT_HAZE", "EFFECT_TAUNT",
              "EFFECT_FOCUS_ENERGY", "EFFECT_HACK_STAT_SET", "EFFECT_HACK_FIELD", "EFFECT_SUBSTITUTE",
              "EFFECT_PROTECT", "EFFECT_BATON_PASS", "EFFECT_ENCORE", "EFFECT_ROAR", "EFFECT_SWAGGER"})
_BUILDS = {}


def _value(d, b: Battler, foes, sims: int = 4) -> float:
    """One Pokemon alone against the boss's whole team, a few times: the share of the team's HP it
    takes, plus half the share of its own HP it keeps."""
    total = 0.0
    for k in range(sims):
        me = Battler(d, b.mon, b.moves)
        fs = [Battler(d, f.mon, f.moves) for f in foes]
        fight(d, [me], fs, [], random.Random(1000 + k), None, max_turns=60)
        total += sum(1 - f.hp / f.max_hp for f in fs) + 0.5 * me.hp / me.max_hp
    return total / sims


def build(d: Data, sp: str, level: int, stop, foes, mon: Mon = None, utility: bool = True) -> Battler:
    """A Pokemon for this boss: the ability (any of its species' slots, if tuned), the four moves that
    do the most against the boss's team, then status and set-up moves where they help."""
    held = mon is not None and stop.index > mon.since
    hp_fixed = None if P["extras"] or mon is None else mon.hidden_power
    key = (sp, level, stop.index, tuple(f.mon["species"] for f in foes), P["name"], hp_fixed, held, utility)
    if key not in _BUILDS:
        _BUILDS[key] = _build(d, sp, level, stop, foes, hp_fixed, held, utility)
    b = _BUILDS[key]
    return Battler(d, b.mon, b.moves)


def _build(d, sp, level, stop, foes, hp_fixed, held, utility) -> Battler:
    base = d.species[sp]["stats"]
    phys = base["atk"] >= base["spa"]
    plus, minus = (("atk", "spa") if phys else ("spa", "atk")) if P["nature"] else ("", "")
    evs = min(510, level * P["ev_rate"])
    ev = {("atk" if phys else "spa"): min(252, evs), "spe": min(252, max(0, evs - 252))}
    st = calc.stats(d, sp, level, P["ivs"], ev, plus, minus)
    moves = learnable(d, sp, level, stop)
    pool = []
    for m in sorted(moves):
        mv = d.moves[m]
        if not battle._damaging(d, m) or mv["effect"] in SKIP:
            continue
        if mv["effect"] == "EFFECT_HIDDEN_POWER":
            types = [hp_fixed[0]] if hp_fixed else calc.HP_TYPES
            pool += [(m, t) for t in types]
        else:
            pool.append((m, None))
    hp_power = hp_fixed[1] if hp_fixed else 70  # 31s (or 30s): 70
    best_b, best_s = None, None
    abilities = d.species[sp]["abilities"] or [""]
    for ability in dict.fromkeys(abilities if P["extras"] else abilities[:1]):
        me = dict(species=sp, level=level, stats=st, types=d.species[sp]["types"], ability=ability,
                  hp=st["hp"], max_hp=st["hp"], badges=stop.badges, friendship=255 if held else 140,
                  hp_power=hp_power, weight=d.weights.get(sp))

        def dmg(c, f):
            m, t = c
            if t:
                me["hp_type"] = t
            return calc.mean_damage(d, me, f.view(), m) * battle.EXPECTED_HITS.get(d.moves[m]["effect"], 1)

        chosen = []
        for _ in range(4):
            best, sc = None, -1
            for c in pool:
                if c in chosen or (c[1] and any(x[1] for x in chosen)):
                    continue
                v = sum(max(dmg(x, f) for x in chosen + [c]) / f.max_hp for f in foes)
                if v > sc:
                    best, sc = c, v
            if best is None:
                break
            chosen.append(best)
        hp_t = next((t for _m, t in chosen if t), None)
        me.pop("hp_type", None)
        if hp_t:
            me["hp_type"] = hp_t
        b = Battler(d, me, [m for m, _t in chosen] or ["MOVE_STRUGGLE"])
        v = score(d, b, foes)
        if best_s is None or v > best_s:
            best_b, best_s = b, v
    if utility:
        best_b = _add_utility(d, best_b, moves, foes)
    return best_b


def _add_utility(d, b: Battler, moves, foes) -> Battler:
    """Swap attacks for status, set-up and field moves while a simulated fight says it's better."""
    cands = {}
    for m in sorted(moves):
        mv = d.moves[m]
        if battle._damaging(d, m) or mv["effect"] not in UTILITY:
            continue
        if mv["effect"] == "EFFECT_HACK_FIELD" and m not in battle.HAZARD_MOVES \
                and m not in ("MOVE_TAILWIND", "MOVE_TRICK_ROOM", "MOVE_DEFOG"):
            continue
        key = m if mv["effect"] in ("EFFECT_HACK_STAT_SET", "EFFECT_HACK_FIELD") else mv["effect"]
        if key not in cands or (mv["acc"] or 101) > (d.moves[cands[key]]["acc"] or 101):
            cands[key] = m
    if not cands:
        return b
    cur, cur_v = b, _value(d, b, foes)
    for _slot in range(2):
        best, best_v = None, cur_v * 1.03 + 0.01
        for u in cands.values():
            if u in cur.moves:
                continue
            options = [cur.moves + [u]] if len(cur.moves) < 4 else                 [cur.moves[:i] + [u] + cur.moves[i + 1:] for i in range(len(cur.moves))
                 if battle._damaging(d, cur.moves[i])]
            for ms in options:
                if not any(battle._damaging(d, x) for x in ms):
                    continue
                t = Battler(d, cur.mon, ms)
                v = _value(d, t, foes)
                if v > best_v:
                    best, best_v = t, v
        if best is None:
            break
        cur, cur_v = best, best_v
    return cur


def equip(d: Data, builds: list, stop, foes) -> None:
    """Hand out the held items reachable by now, one of each, where each does the most good."""
    have = ([i for i in HOLD if i in stop.items] + [i for i in BERRIES if i in stop.items] * 6) \
        if P["extras"] else []
    base = [score(d, b, foes) for b in builds]
    gains = []
    for n, b in enumerate(builds):
        for item in dict.fromkeys(have):
            b.mon["item"] = item
            gains.append((score(d, b, foes) + _item_bonus(item) - base[n], n, item))
        b.mon["item"] = None
    left, given = Counter(have), set()
    for g, n, item in sorted(gains, reverse=True):
        if g > 0 and n not in given and left[item] > 0:
            builds[n].mon["item"] = item
            given.add(n)
            left[item] -= 1


def _item_bonus(item: str) -> float:
    """What score() can't see: Leftovers' and Sitrus Berry's healing, as a share of HP over a fight."""
    return {"ITEM_LEFTOVERS": 0.5, "ITEM_SITRUS_BERRY": 0.15, "ITEM_LUM_BERRY": 0.2, "ITEM_QUICK_CLAW": 0.15,
            "ITEM_FOCUS_BAND": 0.1, "ITEM_KINGS_ROCK": 0.08, "ITEM_RAZOR_FANG": 0.08, "ITEM_SCOPE_LENS": 0.08,
            "ITEM_RAZOR_CLAW": 0.08, "ITEM_BRIGHT_POWDER": 0.1, "ITEM_LAX_INCENSE": 0.05, "ITEM_SHELL_BELL": 0.1,
            "ITEM_CHESTO_BERRY": 0.05, "ITEM_LIECHI_BERRY": 0.08, "ITEM_PETAYA_BERRY": 0.08,
            "ITEM_SALAC_BERRY": 0.1, "ITEM_ORAN_BERRY": 0.04, "ITEM_WHITE_HERB": 0.03}.get(item, 0.0)


# Normal difficulty (R44): bosses keep their teams, levels, items and moves, but not their EVs or
# chosen natures, and their IVs are capped: HACK_NORMAL_IV in include/hack_challenge.h.
NORMAL = dict(iv=23)


def boss_team(d: Data, tid: str):
    t = d.trainers[tid]
    out = []
    normal = P.get("difficulty") == "normal"
    for p, pers in zip(t["party"], d.trainer_personalities(tid, natures=not normal)):
        iv = p["iv"] * 31 // 255
        evs = p.get("evs")
        if normal:
            iv, evs = min(iv, P.get("normal_iv", NORMAL["iv"])), None
        st = calc.stats(d, p["species"], p["lvl"], iv, evs, *calc.nature_stats(pers % 25))
        slots = (d.species[p["species"]]["ability_slots"] + ["ABILITY_NONE"] * 3)[:3]
        # GetAbilityBySpecies: slot 2 (hidden) or 1 if that slot has one, else slot 0.
        slot = p["ability_slot"] if p.get("ability_slot") is not None else pers & 1  # chosen (R34) or by personality
        ability = slots[slot] if slots[slot] != "ABILITY_NONE" else slots[0]
        me = dict(species=p["species"], level=p["lvl"], stats=st, types=d.species[p["species"]]["types"],
                  ability=ability,
                  item=p["item"], hp=st["hp"], max_hp=st["hp"], weight=d.weights.get(p["species"]))
        moves = p["moves"] or [m for _lv, m in d.level_up.get(p["species"], []) if _lv <= p["lvl"]][-4:]
        out.append(Battler(d, me, moves))
    return out, list(t["items"])


def score(d, b: Battler, foes) -> float:
    """How well one of ours does against the boss's team: damage dealt per turn minus taken, as shares of HP."""
    s = 0.0
    for f in foes:
        dealt = battle._max_mean(d, b, f) / f.max_hp
        taken = battle._max_mean(d, f, b) / b.max_hp
        fast = b.speed() >= f.speed()
        s += min(dealt, 1.5) * (1.2 if fast else 1.0) - min(taken, 1.5)
    return s


TRADES = []


def run(d: Data, tl: Timeline, rng: random.Random, verbose=False):
    if not TRADES:
        TRADES.extend(trades(d))
    box = [Mon(rng.choice(STARTERS), 0, rng)]
    starter = box[0].species
    core = []
    used_sections, families = set(), {d.family_base(box[0].species)}
    done = set()  # statics met and trades made
    results = []
    for i, boss in enumerate(ORDER):
        stop = tl.stops[i]
        # new encounters: the first Pokemon in each newly opened area
        for sec, mons in sorted(tl.encounter_areas(stop).items()):
            if sec in used_sections:
                continue
            land = [m for m in mons if m[4] == "land"] or mons
            if P.get("luck") == "worst":
                # the worst luck there is: the weakest new family on the table, however rare
                fresh = [m[0] for m in land if d.family_base(m[0]) not in families]
                sp = min(fresh, key=lambda x: (max(d.bst(f) for f in d.family(x)), x)) if fresh else land[0][0]
            for _try in range(10 if P.get("luck") != "worst" else 0):  # dupes clause: re-roll until a new family
                r = rng.uniform(0, sum(m[3] for m in land))
                for sp, _lo, _hi, pct, _meth in land:
                    r -= pct
                    if r <= 0:
                        break
                if d.family_base(sp) not in families or _try == 9:
                    break
            used_sections.add(sec)
            if d.family_base(sp) in families:
                continue
            if catch(rng, d, sp, stop):
                box.append(Mon(sp, i, rng))
                families.add(d.family_base(sp))
        dirs = {tl.map_dirs[mid][0] for mid in stop.maps}
        for n, (sp, mdir, need) in enumerate(STATICS):
            if n in done or mdir not in dirs or (need and need not in stop.items):
                continue
            done.add(n)
            if d.family_base(sp) not in families and catch(rng, d, sp, stop):
                box.append(Mon(sp, i, rng))
                families.add(d.family_base(sp))
        if P.get("legends") in ("birds", "all"):
            for sp, first in BIRDS:
                if ("L", sp) not in done and i >= ORDER.index(first):
                    done.add(("L", sp))
                    # put to sleep (twice the catch rate in Gen 3) and up to 40 balls
                    p = catch_chance(2 * d.species[sp]["catch"], 2.0 if "ITEM_ULTRA_BALL" in stop.items else 1.5)
                    if rng.random() < 1 - (1 - p) ** 40:
                        box.append(Mon(sp, i, rng))
                        families.add(d.family_base(sp))
        chosen = P.get("legends") or "none"
        if chosen not in ("none", "birds", "all"):
            chosen = ["SPECIES_" + x.strip().upper() for x in chosen.split(",")]
        if chosen != "none" and chosen != "birds" and boss == "ROUND2":
            for sp in (POSTGAME_LEGENDS if chosen == "all" else chosen):
                if sp in d.species and ("L", sp) not in done:
                    done.add(("L", sp))
                    box.append(Mon(sp, i, rng))
                    families.add(d.family_base(sp))
        for n, (mdir, got, asked) in enumerate(TRADES):
            if ("t", n) in done or mdir not in dirs or d.family_base(got) in families:
                continue
            give = [m for m in box if m.alive and d.family_base(m.species) == d.family_base(asked)]
            if give:
                done.add(("t", n))
                foes_now = [f for tid in [rival_tid(t, starter) for t in stop.trainers] for f in boss_team(d, tid)[0]]
                lv = player_level(d, stop)
                new = evolve(d, Mon(got, i), lv, stop, 1)
                old = evolve(d, give[0], lv, stop, i - give[0].since)
                if score(d, build(d, new, lv, stop, foes_now, utility=False), foes_now) > \
                        score(d, build(d, old, lv, stop, foes_now, utility=False), foes_now):
                    give[0].species, give[0].since = new, i  # a new Pokemon: its friendship starts over
                    families.add(d.family_base(got))
        for sp in GIFTS.get(boss, []):
            if d.family_base(sp) not in families:
                box.append(Mon(sp, i, rng))
                families.add(d.family_base(sp))
        # the bosses at this stop, one after another (the League is five in a row)
        alive_before = sum(m.alive for m in box)
        level = player_level(d, stop)
        lost = False
        for m in box:
            if m.alive:
                m.species = evolve(d, m, level, stop, i - m.since)
        arrived = [m.species for m in box if m.alive]  # what the player has to work with here (answers.py)
        # the team for this stop: the core six, refilled after losses, plus one swap if clearly better
        first, _ = boss_team(d, rival_tid(stop.trainers[-1], starter))
        allfoes = [f for tid in [rival_tid(t, starter) for t in stop.trainers] for f in boss_team(d, tid)[0]]
        built = {id(m): build(d, m.species, level, stop, allfoes, m, utility=False) for m in box if m.alive}
        sc = {k: score(d, b, allfoes) for k, b in built.items()}
        core = [m for m in core if m.alive]
        if P.get("team") == "best":
            core = []  # no loyalty: the best six in the box for each stop
        bench = sorted((m for m in box if m.alive and m not in core), key=lambda m: -sc[id(m)])
        while len(core) < 6 and bench:
            core.append(bench.pop(0))
        if bench and core:
            worst = min(core, key=lambda m: sc[id(m)])
            if sc[id(bench[0])] > sc[id(worst)] + 1.0:
                core[core.index(worst)] = bench.pop(0)
        bag = bag_for(stop)
        fights = []
        for tid in [rival_tid(t, starter) for t in stop.trainers]:
            foes, items = boss_team(d, tid)
            if not P["items"]:
                items = []  # the no-items rule stops trainers' bag items too
            team = [(m, build(d, m.species, level, stop, foes, m)) for m in core if m.alive]
            equip(d, [b for _m, b in team], stop, foes)
            left = sum(bag.values()) if bag else 0
            won, fainted = fight(d, [b for _m, b in team], foes, items, rng, bag)
            hp = sum(b.max_hp for _m, b in team)
            fights.append(dict(trainer=tid, won=won, deaths=sum(fainted), turns=battle.LAST["turns"],
                               hp_lost=1 - sum(max(b.hp, 0) for _m, b in team) / hp if hp else 1,
                               items=left - (sum(bag.values()) if bag else 0)))
            for (m, _b), dead in zip(team, fainted):
                if dead:
                    m.alive = False
            if not won:
                lost = True
                break
        deaths = alive_before - sum(m.alive for m in box)
        results.append(dict(boss=boss, won=not lost, deaths=deaths, team=len([m for m in box if m.alive]), fights=fights,
                            arrived=arrived))
        if verbose:
            print(boss, "won" if not lost else "LOST", "deaths", deaths, [m.species[8:] for m in box if m.alive])
        if lost or not any(m.alive for m in box):
            break
    return results


_WORLD = {}


def _one_run(args):
    """One seed's run (in a worker process: the data and timeline are loaded once per process)."""
    tree, give, profile, seed, verbose = args
    P.update(profile)
    key = (tree, tuple(give))
    if key not in _WORLD:
        d = Data(os.path.abspath(tree))
        tl = Timeline(d)
        for g in give:
            item, boss = g.split("@")
            for stop in tl.stops[ORDER.index(boss):]:
                stop.items.add(item)
                if item.startswith(("ITEM_TM", "ITEM_HM")):
                    stop.tms.add(item)
        _WORLD[key] = (d, tl)
    d, tl = _WORLD[key]
    return run(d, tl, random.Random(seed), verbose)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=200)
    ap.add_argument("--tree", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--player", choices=sorted(PROFILE), default="tuned")
    ap.add_argument("--items", choices=("on", "off"), help="items in battle (default: off tuned, on casual)")
    ap.add_argument("--give", action="append", default=[], metavar="ITEM@BOSS",
                    help="what if: the item can be had from this boss on (e.g. ITEM_TM10@MISTY)")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--difficulty", choices=("hard", "normal"), default="hard",
                    help="normal: bosses without EVs or chosen natures, IVs capped (the game's option)")
    ap.add_argument("--normal-iv", type=int, help="tuning: Normal's IV cap (default %d)" % NORMAL["iv"])
    ap.add_argument("--luck", choices=("normal", "worst"), default="normal",
                    help="worst: every first encounter is the weakest new family in its area (gifts, statics "
                         "and trades as usual)")
    ap.add_argument("--team", choices=("loyal", "best"), default="loyal",
                    help="loyal: keep a core six, refilled after losses, one swap per stop; best: the best six "
                         "in the box for each stop")
    ap.add_argument("--legends", default="none",
                    help="free-pass legendaries: none, birds (the three birds at their stops), all (those and "
                         "every post-game legendary that's there before round 2, so not Mewtwo), or a list of post-game ones to add "
                         "before round 2, e.g. mewtwo,latios")
    a = ap.parse_args()
    P.update(PROFILE[a.player])
    P["name"] = a.player
    P["luck"] = a.luck
    P["team"] = a.team
    P["legends"] = a.legends
    P["difficulty"] = a.difficulty
    if a.normal_iv is not None:
        P["normal_iv"] = a.normal_iv
    if a.items:
        P["items"] = a.items == "on"
    reached, won, deaths = Counter(), Counter(), defaultdict(list)
    args = [(a.tree, a.give, dict(P), seed, a.verbose) for seed in range(a.seeds)]
    if a.jobs > 1:
        import multiprocessing
        with multiprocessing.Pool(a.jobs) as pool:
            runs = pool.map(_one_run, args, chunksize=1)
    else:
        runs = [_one_run(x) for x in args]
    for results in runs:
        for r in results:
            reached[r["boss"]] += 1
            won[r["boss"]] += r["won"]
            deaths[r["boss"]].append(r["deaths"])
    print(f"{a.seeds} Nuzlocke runs ({a.player} player: {P}){' with ' + ', '.join(a.give) if a.give else ''}\n")
    print(f"{'Boss':<10}{'reached':>8}{'won':>7}{'win %':>7}{'deaths (mean)':>15}{'ends runs':>11}")
    for boss in ORDER:
        if reached[boss]:
            ends = reached[boss] - won[boss]
            print(f"{boss:<10}{reached[boss]:>8}{won[boss]:>7}{100 * won[boss] / reached[boss]:>6.0f}%"
                  f"{sum(deaths[boss]) / len(deaths[boss]):>15.2f}{ends:>11}")
    print(f"\nChampion in {won['LEAGUE']} of {a.seeds} runs ({100 * won['LEAGUE'] / a.seeds:.0f}%).")
    if reached["ROUND2"]:
        print(f"Round 2 Champion in {won['ROUND2']} of {a.seeds} runs ({100 * won['ROUND2'] / a.seeds:.0f}%), "
              f"{won['ROUND2']} of the {reached['ROUND2']} that got there.")
    pressure(runs)


TRAINER_NAMES = {"TRAINER_BOSS_GIOVANNI": "Rocket", "TRAINER_BOSS_GIOVANNI_2": "Silph G.",
                 "TRAINER_ELITE_FOUR_LORELEI": "Lorelei", "TRAINER_ELITE_FOUR_BRUNO": "Bruno",
                 "TRAINER_ELITE_FOUR_AGATHA": "Agatha", "TRAINER_ELITE_FOUR_LANCE": "Lance",
                 "TRAINER_ELITE_FOUR_LORELEI_2": "Lorelei 2", "TRAINER_ELITE_FOUR_BRUNO_2": "Bruno 2",
                 "TRAINER_ELITE_FOUR_AGATHA_2": "Agatha 2", "TRAINER_ELITE_FOUR_LANCE_2": "Lance 2"}


RIVAL_PLACES = {"ROUTE22_EARLY": "Rival Rt22", "CERULEAN": "Rival Cerul", "SS_ANNE": "Rival Anne",
                "POKEMON_TOWER": "Rival Tower", "SILPH": "Rival Silph", "ROUTE22_LATE": "Rival Rt22L"}


def fight_name(tid, boss):
    if tid in TRAINER_NAMES:
        return TRAINER_NAMES[tid]
    if "CHAMPION_REMATCH" in tid:
        return "Champion 2"
    if "CHAMPION" in tid:
        return "Champion"
    for k, v in RIVAL_PLACES.items():
        if "RIVAL_" + k in tid:
            return v
    return boss.title().replace("_", " ")


def pressure(runs):
    """How hard each fight pushed the team, over the runs that reached it: the share of the team's
    HP lost by the end (a faint counts as all of it), deaths, turns, bag items used, and how often a
    fight was a walkover (under 15% lost, nobody fainted) or a scare (over 60% lost, or a death)."""
    per = defaultdict(list)
    for results in runs:
        for r in results:
            for f in r.get("fights", []):
                name = fight_name(f["trainer"], r["boss"])
                per[name].append(f)
    print(f"\n{'Fight':<12}{'fights':>7}{'HP lost':>9}{'median':>8}{'deaths':>8}{'turns':>7}{'items':>7}"
          f"{'walkover':>10}{'scare':>7}")
    for name, fs in per.items():
        lost = sorted(f["hp_lost"] for f in fs)
        n = len(fs)
        walk = sum(f["hp_lost"] < 0.15 and not f["deaths"] for f in fs)
        scare = sum(f["hp_lost"] > 0.6 or f["deaths"] > 0 for f in fs)
        print(f"{name:<12}{n:>7}{100 * sum(lost) / n:>8.0f}%{100 * lost[n // 2]:>7.0f}%"
              f"{sum(f['deaths'] for f in fs) / n:>8.2f}{sum(f['turns'] for f in fs) / n:>7.1f}"
              f"{sum(f['items'] for f in fs) / n:>7.1f}{100 * walk / n:>9.0f}%{100 * scare / n:>6.0f}%")


if __name__ == "__main__":
    main()
