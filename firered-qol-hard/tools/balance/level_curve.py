#!/usr/bin/env python3
"""The level curve: what level a player's team reaches by each boss without grinding.

    python3 level_curve.py [--tree PATH]

Ported from heartgold-qol-hard's playtest/level_curve.py. The story is split into the
timeline's stretches (timeline.py). Every trainer standing on the maps first opened in a
stretch is beaten once, in order, then the stretch's boss fights (BOSS_TRAINERS); each
boss's team counts towards the next stretch. Trainers far above the stretch's top boss are
left out (rematch and post-game teams sharing the map). Rival variants count once.

Experience follows the hack's formula (src/pokemon.c Hack_ScaleExp, battle_script_commands.c):
beating a Pokemon of level L with base yield b gives b*L/5 * ((2L+10)/(L+Lp+10))^2.5 + 1 to a
Pokemon of level Lp, doubled (R32), then half as much again from a trainer's Pokemon. Checked in the
emulator: tools/hack/playtest's exp_trainer and exp_brock checks get exactly these numbers.

Two ways to share it out, each for medium fast and medium slow (the starters' rate):
- even: six Pokemon from the start, each KO to whichever is lowest (a player who rotates)
- carry: one Pokemon takes every KO (the upper bound for a player's strongest)
The last columns count the wild KOs (the stretch's grass and caves, at their odds) the even team
also needs to have all six at the boss's average level on arrival.
"""
import argparse
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from data import Data  # noqa: E402
import timeline as tl  # noqa: E402

SLACK = 3
MULTIPLIER = 2  # R32's double Exp.
GROWTH = {
    "medium fast": lambda n: n ** 3,
    "medium slow": lambda n: int(1.2 * n ** 3 - 15 * n ** 2 + 100 * n - 140) if n > 1 else 0,
}
STARTERS = ("SQUIRTLE", "BULBASAUR", "CHARMANDER")
NAMES = {"BROCK": "Brock", "MISTY": "Misty", "LT_SURGE": "Lt. Surge", "ERIKA": "Erika", "KOGA": "Koga",
         "SABRINA": "Sabrina", "BLAINE": "Blaine", "GIOVANNI": "Giovanni", "LEAGUE": "League",
         "ROUND2": "Round 2"}


def exp_gain(base, level, lp, trainer=True):
    e = base * level // 5
    if e == 0:
        return 0
    g = (int(e * ((2 * level + 10) / (level + lp + 10)) ** 2.5) + 1) * MULTIPLIER
    return g * 3 // 2 if trainer else g


class Mon:
    def __init__(self, curve, level=5):
        self.curve, self.level, self.exp = curve, level, curve(level)

    def gain(self, n):
        self.exp += n
        while self.level < 100 and self.exp >= self.curve(self.level + 1):
            self.level += 1


def placed_trainers(tree):
    """map folder -> trainer ids in script order."""
    out = {}
    for p in sorted(glob.glob(os.path.join(tree, "data/maps/*/scripts.inc"))):
        ids = re.findall(r"trainerbattle\w*\s+(TRAINER_\w+)", open(p, encoding="utf-8").read())
        out[os.path.basename(os.path.dirname(p))] = list(dict.fromkeys(ids))
    return out


def one_variant(tid):
    for s in STARTERS[1:]:
        if tid.endswith("_" + s):
            return None
    return tid


def label(tid, d):
    t = d.trainers[tid]
    name = t["name"].title() if t["name"] != "TERRY" else "Rival"
    where = tid.replace("TRAINER_", "").replace("_SQUIRTLE", "").replace("_*", "")
    if "RIVAL" in tid:
        return "Rival, " + where.replace("RIVAL_", "").replace("_", " ").title()
    if "BOSS_GIOVANNI" in tid:
        return "Giovanni, " + ("Rocket Hideout" if tid.endswith("GIOVANNI") else "Silph Co.")
    if "CHAMPION" in tid:
        return "Champion"
    return name


def stretches(d):
    """[(label, boss party, [trainer parties on the way], wild pool)]."""
    timeline = tl.Timeline(d)
    placed = placed_trainers(d.tree)
    bosses = {t.replace("*", "SQUIRTLE") for ts in tl.BOSS_TRAINERS.values() for t in ts}
    seen, out, prev_maps = set(bosses), [], set()
    for stop in timeline.stops:
        fights = [t.replace("*", "SQUIRTLE") for t in stop.trainers]
        top = max(p["lvl"] for t in fights for p in d.trainers[t]["party"])
        new = sorted(stop.maps - prev_maps)
        dirs = [timeline.map_dirs[m][0] for m in new]
        if stop.boss in tl.GYM_MAPS:
            dirs.append(tl.GYM_MAPS[stop.boss])
        prev_maps = set(stop.maps)
        way = []
        for mdir in dirs:
            for tid in placed.get(mdir, []):
                tid = one_variant(tid)
                if not tid or tid in seen or tid not in d.trainers:
                    continue
                party = d.trainers[tid]["party"]
                if party and max(p["lvl"] for p in party) <= top + SLACK:
                    seen.add(tid)
                    way.append(party)
        pool = []
        for m in new:
            for method, mons in d.encounters.get(m, {}).items():
                if method == "land":
                    pool += [(sp, (lo + hi) / 2, pct) for sp, lo, hi, pct in mons]
        for i, tid in enumerate(fights):
            out.append((label(tid, d) if stop.boss == "LEAGUE" or i < len(fights) - 1 else NAMES[stop.boss],
                        d.trainers[tid]["party"], way if i == 0 else [], pool if i == 0 else []))
    return out


def run(plan, d, curve, mode, grind=False):
    team = [Mon(curve) for _ in range(6 if mode == "even" else 1)]
    rows, pool = [], []

    def base(sp):
        return d.species.get(sp, {}).get("exp", 50)

    def beat(party):
        for p in party:
            m = min(team, key=lambda x: (x.level, x.exp))
            m.gain(exp_gain(base(p["species"]), p["lvl"], m.level))

    def wild(m):
        total = sum(pct for _, _, pct in pool)
        return sum(pct * exp_gain(base(s), int(lv), m.level, trainer=False) for s, lv, pct in pool) // total

    for name, boss, way, new_pool in plan:
        pool = new_pool or pool
        for party in way:
            beat(party)
        kos = 0
        target = round(sum(p["lvl"] for p in boss) / len(boss))
        while grind and pool and min(m.level for m in team) < target and kos < 5000:
            m = min(team, key=lambda x: (x.level, x.exp))
            m.gain(max(1, wild(m)))
            kos += 1
        rows.append((min(m.level for m in team), max(m.level for m in team), len(way), kos))
        beat(boss)
    return rows


def span(r):
    return "%d" % r[0] if r[0] == r[1] else "%d-%d" % (r[0], r[1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default=os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
    a = ap.parse_args()
    d = Data(a.tree)
    plan = stretches(d)
    even = {g: run(plan, d, GROWTH[g], "even") for g in GROWTH}
    carry = {g: run(plan, d, GROWTH[g], "carry") for g in GROWTH}
    grinds = {g: run(plan, d, GROWTH[g], "even", grind=True) for g in GROWTH}
    print("| Boss | Their levels | Trainers on the way | Even team, medium fast | Even team, medium slow "
          "| One carry, medium fast | One carry, medium slow | Wild KOs to reach their average, medium fast "
          "| The same, medium slow |")
    print("|---|---|--:|---|---|--:|--:|--:|--:|")
    for i, (name, boss, way, pool) in enumerate(plan):
        lv = [p["lvl"] for p in boss]
        cells = [span(even[g][i]) for g in GROWTH] + ["%d" % carry[g][i][1] for g in GROWTH] + \
                ["%d" % grinds[g][i][3] for g in GROWTH]
        print("| %s | %d-%d (avg %.0f) | %d | %s |" % (name, min(lv), max(lv), sum(lv) / len(lv), len(way),
                                                    " | ".join(cells)))
    for g in GROWTH:
        print("\nwild KOs in all, %s: %d" % (g, sum(r[3] for r in grinds[g])))


if __name__ == "__main__":
    main()
