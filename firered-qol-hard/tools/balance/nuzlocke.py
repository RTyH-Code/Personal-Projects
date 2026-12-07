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
- Battles: a damage race (battle.py), with the bosses' status and setup
  moves. A Pokemon that faints is gone for good; a run ends when a whole
  team faints.

    python3 nuzlocke.py [--seeds N] [--tree PATH]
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
from battle import Battler, fight  # noqa: E402
from data import Data  # noqa: E402
from timeline import ORDER, Timeline  # noqa: E402

STARTERS = ["SPECIES_BULBASAUR", "SPECIES_CHARMANDER", "SPECIES_SQUIRTLE"]
# Gifts and prizes, first available before this boss (one each).
GIFTS = {
    "MISTY": ["SPECIES_MAGIKARP"],
    "ERIKA": ["SPECIES_EEVEE", "SPECIES_ABRA", "SPECIES_CLEFAIRY", "SPECIES_DRATINI"],
    "KOGA": ["SPECIES_SCYTHER", "SPECIES_PORYGON"],
    "SABRINA": ["SPECIES_LAPRAS", "SPECIES_HITMONLEE"],
    "BLAINE": ["SPECIES_OMANYTE", "SPECIES_AERODACTYL"],
}


def catch_chance(catch_rate: int, ball: float = 1.5) -> float:
    """Gen 3: a Pokemon at 1 HP, no status, in a Great Ball."""
    a = min(255, int(catch_rate * ball))
    if a >= 255:
        return 1.0
    b = 1048560 / math.sqrt(math.sqrt(16711680 / a))
    return (b / 65536) ** 4


class Mon:
    def __init__(self, species, since):
        self.species = species
        self.since = since  # boss index it joined before
        self.alive = True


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
PROFILE = {"tuned": dict(ivs=31, nature=True, ev_rate=8, extras=True, under_cap=0),
           "casual": dict(ivs=15, nature=False, ev_rate=4, extras=False, under_cap=2)}
P = dict(PROFILE["tuned"])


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
    moves |= d.tutor_moves.get(sp, set()) & stop.tutors
    moves |= {m for m, need in d.modern_tutor.get(sp, {}).items() if stop.badges >= need}
    return moves


# Held items a player would give out, one of each (the bag holds more Leftovers late, but one is the usual).
HOLD = ["ITEM_LEFTOVERS", "ITEM_CHOICE_BAND", "ITEM_SITRUS_BERRY"] + sorted(calc.TYPE_ITEMS)


def build(d: Data, sp: str, level: int, stop, foes) -> Battler:
    """A tuned Pokemon: the ability (any of its species' slots) and the four moves that do the most
    against this boss's team."""
    base = d.species[sp]["stats"]
    phys = base["atk"] >= base["spa"]
    plus, minus = (("atk", "spa") if phys else ("spa", "atk")) if P["nature"] else ("", "")
    evs = min(510, level * P["ev_rate"])
    ev = {("atk" if phys else "spa"): min(252, evs), "spe": min(252, max(0, evs - 252))}
    st = calc.stats(d, sp, level, P["ivs"], ev, plus, minus)
    pool = [m for m in learnable(d, sp, level, stop) if d.moves[m]["power"] > 1 and d.moves[m]["split"] != "STATUS"
            and d.moves[m]["effect"] not in ("EFFECT_EXPLOSION", "EFFECT_RECHARGE", "EFFECT_TWO_TURNS_ATTACK",
                                             "EFFECT_SOLAR_BEAM", "EFFECT_SEMI_INVULNERABLE", "EFFECT_OHKO",
                                             "EFFECT_FUTURE_SIGHT", "EFFECT_DREAM_EATER", "EFFECT_FOCUS_PUNCH")]
    best_b, best_s = None, None
    abilities = d.species[sp]["abilities"] or [""]
    for ability in dict.fromkeys(abilities if P["extras"] else abilities[:1]):
        me = dict(species=sp, level=level, stats=st, types=d.species[sp]["types"], ability=ability,
                  hp=st["hp"], max_hp=st["hp"])
        chosen = []
        for _ in range(4):
            best, sc = None, -1
            for m in pool:
                if m in chosen:
                    continue
                v = sum(max([calc.mean_damage(d, me, f.view(), x) for x in chosen + [m]]) / f.max_hp for f in foes)
                if v > sc:
                    best, sc = m, v
            if best is None:
                break
            chosen.append(best)
        b = Battler(d, me, chosen or ["MOVE_STRUGGLE"])
        v = score(d, b, foes)
        if best_s is None or v > best_s:
            best_b, best_s = b, v
    return best_b


def equip(d: Data, builds: list, stop, foes) -> None:
    """Hand out the held items reachable by now, one of each, where each does the most good."""
    have = [i for i in HOLD if i in stop.items] if P["extras"] else []
    base = [score(d, b, foes) for b in builds]
    gains = []
    for n, b in enumerate(builds):
        for item in have:
            b.mon["item"] = item
            gains.append((score(d, b, foes) + _item_bonus(item) - base[n], n, item))
        b.mon["item"] = None
    taken, given = set(), set()
    for g, n, item in sorted(gains, reverse=True):
        if g > 0 and n not in given and item not in taken:
            builds[n].mon["item"] = item
            given.add(n)
            taken.add(item)


def _item_bonus(item: str) -> float:
    """What score() can't see: Leftovers' and Sitrus Berry's healing, as a share of HP over a fight."""
    return {"ITEM_LEFTOVERS": 0.5, "ITEM_SITRUS_BERRY": 0.15}.get(item, 0.0)


def boss_team(d: Data, tid: str):
    t = d.trainers[tid]
    out = []
    for p, pers in zip(t["party"], d.trainer_personalities(tid)):
        iv = p["iv"] * 31 // 255
        st = calc.stats(d, p["species"], p["lvl"], iv, None, *calc.nature_stats(pers % 25))
        abil = d.species[p["species"]]["abilities"]
        me = dict(species=p["species"], level=p["lvl"], stats=st, types=d.species[p["species"]]["types"],
                  ability=(abil[pers & 1] if len(abil) > 1 else abil[0]) if abil else "",
                  item=p["item"], hp=st["hp"], max_hp=st["hp"])
        moves = p["moves"] or [m for _lv, m in d.level_up.get(p["species"], []) if _lv <= p["lvl"]][-4:]
        out.append(Battler(d, me, moves))
    return out, list(t["items"])


def score(d, b: Battler, foes) -> float:
    """How well one of ours does against the boss's team: damage dealt per turn minus taken, as shares of HP."""
    s = 0.0
    for f in foes:
        dealt = max((calc.mean_damage(d, b.view(), f.view(), m) for m in b.moves), default=0) / f.max_hp
        taken = max((calc.mean_damage(d, f.view(), b.view(), m) for m in f.moves), default=0) / b.max_hp
        fast = b.speed() >= f.speed()
        s += min(dealt, 1.5) * (1.2 if fast else 1.0) - min(taken, 1.5)
    return s


def run(d: Data, tl: Timeline, rng: random.Random, verbose=False):
    box = [Mon(rng.choice(STARTERS), 0)]
    core = []
    used_sections, families = set(), {d.family_base(box[0].species)}
    results = []
    for i, boss in enumerate(ORDER):
        stop = tl.stops[i]
        # new encounters: the first Pokemon in each newly opened area
        for sec, mons in sorted(tl.encounter_areas(stop).items()):
            if sec in used_sections:
                continue
            land = [m for m in mons if m[4] == "land"] or mons
            for _try in range(10):  # dupes clause: re-roll until a new family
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
            if rng.random() < catch_chance(d.species[sp]["catch"]):
                box.append(Mon(sp, i))
                families.add(d.family_base(sp))
        for sp in GIFTS.get(boss, []):
            if d.family_base(sp) not in families:
                box.append(Mon(sp, i))
                families.add(d.family_base(sp))
        # the bosses at this stop, one after another (the League is five in a row)
        alive_before = sum(m.alive for m in box)
        level = stop.cap - P["under_cap"]
        lost = False
        for m in box:
            if m.alive:
                m.species = evolve(d, m, level, stop, i - m.since)
        # the team for this stop: the core six, refilled after losses, plus one swap if clearly better
        first, _ = boss_team(d, stop.trainers[0])
        allfoes = [f for tid in stop.trainers for f in boss_team(d, tid)[0]]
        built = {id(m): build(d, m.species, level, stop, allfoes) for m in box if m.alive}
        sc = {k: score(d, b, allfoes) for k, b in built.items()}
        core = [m for m in core if m.alive]
        bench = sorted((m for m in box if m.alive and m not in core), key=lambda m: -sc[id(m)])
        while len(core) < 6 and bench:
            core.append(bench.pop(0))
        if bench and core:
            worst = min(core, key=lambda m: sc[id(m)])
            if sc[id(bench[0])] > sc[id(worst)] + 1.0:
                core[core.index(worst)] = bench.pop(0)
        for tid in stop.trainers:
            foes, items = boss_team(d, tid)
            team = [(m, build(d, m.species, level, stop, foes)) for m in core if m.alive]
            equip(d, [b for _m, b in team], stop, foes)
            won, fainted = fight(d, [b for _m, b in team], foes, items, rng)
            for (m, _b), dead in zip(team, fainted):
                if dead:
                    m.alive = False
            if not won:
                lost = True
                break
        deaths = alive_before - sum(m.alive for m in box)
        results.append(dict(boss=boss, won=not lost, deaths=deaths, team=len([m for m in box if m.alive])))
        if verbose:
            print(boss, "won" if not lost else "LOST", "deaths", deaths, [m.species[8:] for m in box if m.alive])
        if lost or not any(m.alive for m in box):
            break
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=200)
    ap.add_argument("--tree", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--player", choices=sorted(PROFILE), default="tuned")
    a = ap.parse_args()
    P.update(PROFILE[a.player])
    d = Data(os.path.abspath(a.tree))
    tl = Timeline(d)
    reached, won, deaths = Counter(), Counter(), defaultdict(list)
    for seed in range(a.seeds):
        for r in run(d, tl, random.Random(seed), a.verbose):
            reached[r["boss"]] += 1
            won[r["boss"]] += r["won"]
            deaths[r["boss"]].append(r["deaths"])
    print(f"{a.seeds} Nuzlocke runs ({a.player} player: {PROFILE[a.player]})\n")
    print(f"{'Boss':<10}{'reached':>8}{'won':>7}{'win %':>7}{'deaths (mean)':>15}{'ends runs':>11}")
    for boss in ORDER:
        if reached[boss]:
            ends = reached[boss] - won[boss]
            print(f"{boss:<10}{reached[boss]:>8}{won[boss]:>7}{100 * won[boss] / reached[boss]:>6.0f}%"
                  f"{sum(deaths[boss]) / len(deaths[boss]):>15.2f}{ends:>11}")
    print(f"\nChampion in {won['LEAGUE']} of {a.seeds} runs ({100 * won['LEAGUE'] / a.seeds:.0f}%).")


if __name__ == "__main__":
    main()
