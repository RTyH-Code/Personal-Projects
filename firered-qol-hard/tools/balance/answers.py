#!/usr/bin/env python3
"""Does the player have an answer to each boss, and how much does a Nuzlocke's luck decide it?

For every boss fight, in story order:

1. **The threat.** The boss team's attack types (weighted by power, STAB counted), the status it
   inflicts (moves, and contact abilities like Poison Touch), its set-up moves.
2. **The answers reachable before the fight**, from the same timeline the balance bot uses:
   - Pokemon that can be caught, given or traded by then, evolved as far as the level cap and the
     items allow. A *good* answer takes the boss's attacks well (weak to none of the types that
     make up 10% or more of its damage, no more than neutral on average, resisting one of its
     main types) and can learn by then a move (power 60 or more) that hits at least half of the
     boss's team super effectively. A *partial* answer does one of the two.
   - For each status: the held berries on sale or found by then (the "no items in battle" rule
     still allows held items), and the Pokemon whose type or tuner ability blocks it.
   - For set-up: Pokemon that learn Haze, Roar, Whirlwind, Taunt, Encore, Clear Smog, Dragon
     Tail or Circle Throw by then, or have Unaware.
3. **Luck.** A Nuzlocke gets the first Pokemon in each area. The chance that the first encounters
   alone give at least one good answer by then (land tables, as the bot plays), and whether a
   gift, a static Pokemon or the starter guarantees one.
4. **The bot's runs, split by luck** (`--runs N`): for each fight, the quarter of runs that arrived
   with the fewest good answers in the box against the rest, and how each fared.

A gap is flagged when:
- no good answer is reachable at all before the fight;
- one is, but the first encounters give one in under half of runs and nothing guarantees it;
- the boss inflicts a status with no held berry and no type or ability against it by then;
- the unluckiest quarter of the bot's runs win the fight less than 3/4 as often as the rest (at
  least 5 such runs).

    python3 tools/hack/balance/answers.py [--runs 100] [--jobs 4] [--cache runs.pkl] [--out report.md]
"""
from __future__ import annotations

import argparse
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import battle  # noqa: E402
import calc  # noqa: E402
import nuzlocke  # noqa: E402
from data import Data  # noqa: E402
from timeline import BOSS_TRAINERS, ORDER, Timeline  # noqa: E402

STATUS_NAMES = {"poison": "poison", "par": "paralysis", "brn": "burn", "slp": "sleep", "confuse": "confusion"}
# move effects -> the status they inflict (a primary status move, or a hit with 30%+ chance)
PRIMARY = {**{e: "slp" for e in battle.SLEEP | {"EFFECT_YAWN"}}, **{e: "par" for e in battle.PARA},
           **{e: "poison" for e in battle.TOXIC | battle.POISON}, **{e: "brn" for e in battle.BURN},
           **{e: "confuse" for e in battle.CONFUSE}}
SECONDARY = {"EFFECT_PARALYZE_HIT": "par", "EFFECT_BURN_HIT": "brn", "EFFECT_POISON_HIT": "poison",
             "EFFECT_BADLY_POISON_HIT": "poison", "EFFECT_CONFUSE_HIT": "confuse"}
CONTACT = {"ABILITY_STATIC": "par", "ABILITY_FLAME_BODY": "brn", "ABILITY_POISON_POINT": "poison",
           "ABILITY_POISON_TOUCH": "poison", "ABILITY_EFFECT_SPORE": "slp"}
BERRIES = {"poison": {"ITEM_PECHA_BERRY", "ITEM_LUM_BERRY"}, "par": {"ITEM_CHERI_BERRY", "ITEM_LUM_BERRY"},
           "brn": {"ITEM_RAWST_BERRY", "ITEM_LUM_BERRY"}, "slp": {"ITEM_CHESTO_BERRY", "ITEM_LUM_BERRY"},
           "confuse": {"ITEM_PERSIM_BERRY", "ITEM_LUM_BERRY"}}
IMMUNE_TYPES = {"poison": ("POISON", "STEEL"), "brn": ("FIRE",)}
IMMUNE_ABILITIES = {"poison": {"ABILITY_IMMUNITY"}, "par": {"ABILITY_LIMBER"}, "brn": {"ABILITY_WATER_VEIL"},
                    "slp": {"ABILITY_INSOMNIA", "ABILITY_VITAL_SPIRIT"}, "confuse": {"ABILITY_OWN_TEMPO"}}
ANTI_SETUP = {"MOVE_HAZE", "MOVE_ROAR", "MOVE_WHIRLWIND", "MOVE_TAUNT", "MOVE_ENCORE", "MOVE_CLEAR_SMOG",
              "MOVE_DRAGON_TAIL", "MOVE_CIRCLE_THROW"}

FIGHT_NAMES = {"TRAINER_BOSS_GIOVANNI": "Giovanni, Rocket Hideout", "TRAINER_BOSS_GIOVANNI_2": "Giovanni, Silph Co.",
               "TRAINER_LEADER_GIOVANNI": "Giovanni", "TRAINER_LEADER_LT_SURGE": "Lt. Surge"}
RIVAL_PLACES = {"ROUTE22_EARLY": "Rival, Route 22", "CERULEAN": "Rival, Cerulean", "SS_ANNE": "Rival, S.S. Anne",
                "POKEMON_TOWER": "Rival, Pokémon Tower", "SILPH": "Rival, Silph Co.",
                "ROUTE22_LATE": "Rival, Route 22 (late)", "CHAMPION_FIRST": "Champion",
                "CHAMPION_REMATCH": "Champion 2"}


def fight_name(tid: str) -> str:
    if tid in FIGHT_NAMES:
        return FIGHT_NAMES[tid]
    for k, v in RIVAL_PLACES.items():
        if k in tid:
            return v
    name = tid.replace("TRAINER_LEADER_", "").replace("TRAINER_ELITE_FOUR_", "")
    two = name.endswith("_2")
    return name.replace("_2", "").replace("_", " ").title() + (" 2" if two else "")


def pretty(sp: str) -> str:
    return sp.replace("SPECIES_", "").replace("_", " ").title()


# ------------------------------------------------------------------------------------------ the threat
def threat(d: Data, party: list) -> dict:
    types, status, setup = Counter(), defaultdict(set), []
    for m in party:
        sp = m["species"]
        own = d.species[sp]["types"]
        moves = m["moves"] or [mv for _lv, mv in d.level_up.get(sp, []) if _lv <= m["lvl"]][-4:]
        for mv in moves:
            md = d.moves.get(mv)
            if not md:
                continue
            e = md["effect"]
            if md["split"] != "STATUS" and md["power"]:
                power = md["power"] if md["power"] > 1 else 60
                types[md["type"]] += power * (1.5 if md["type"] in own else 1)
                if e in SECONDARY and md["chance"] >= 30:
                    status[SECONDARY[e]].add(f"{pretty(sp)}'s {pretty(mv[5:])}")
            elif e in PRIMARY:
                status[PRIMARY[e]].add(f"{pretty(sp)}'s {pretty(mv[5:])}")
            if e in battle.SETUP:
                setup.append(f"{pretty(sp)}'s {pretty(mv[5:])}")
        slots = d.species[sp]["ability_slots"]
        if slots:
            ab = slots[min(m.get("ability_slot") or 0, len(slots) - 1)]
            if ab in CONTACT:
                status[CONTACT[ab]].add(f"{pretty(sp)}'s {pretty(ab[8:])}")
    total = sum(types.values()) or 1
    main = [t for t, w in types.most_common() if w / total >= 0.2] or [t for t, _w in types.most_common(2)]
    return dict(types={t: w / total for t, w in types.most_common()}, main=main, status=dict(status),
                setup=setup, foes=[d.species[m["species"]]["types"] for m in party])


# ------------------------------------------------------------------------------------------ the answers
class Pool:
    """What the player can have before stop i: {evolved species: [sources]}."""

    def __init__(self, d: Data, tl: Timeline):
        self.d, self.tl = d, tl
        self.trades = nuzlocke.trades(d)
        self._learn = {}

    def evolved(self, sp: str, stop) -> str:
        return nuzlocke.evolve(self.d, nuzlocke.Mon(sp, 0), stop.cap, stop, 99)

    def learn(self, sp: str, stop) -> set:
        key = (sp, stop.index)
        if key not in self._learn:
            self._learn[key] = nuzlocke.learnable(self.d, sp, stop.cap, stop)
        return self._learn[key]

    def sources(self, i: int) -> dict:
        stop = self.tl.stops[i]
        out = defaultdict(set)
        for sec, mons in self.tl.encounter_areas(stop).items():
            for sp, _lo, _hi, _pct, method in mons:
                where = sec.replace("_", " ").title() + ("" if method == "land" else f" ({method})")
                out[self.evolved(sp, stop)].add(where)
        for b in ORDER[:i + 1]:
            for sp in nuzlocke.GIFTS.get(b, []):
                out[self.evolved(sp, stop)].add("gift")
        dirs = {self.tl.map_dirs[mid][0] for mid in stop.maps}
        for sp, mdir, need in nuzlocke.STATICS:
            if mdir in dirs and (not need or need in stop.items):
                out[self.evolved(sp, stop)].add("static")
        for mdir, got, asked in self.trades:
            if mdir in dirs:
                out[self.evolved(got, stop)].add(f"trade for {pretty(asked)}")
        return out

    def first_encounter_odds(self, i: int, good: set) -> float:
        """The chance the first land encounter in some area open by now evolves into a good answer."""
        stop = self.tl.stops[i]
        miss = 1.0
        for _sec, mons in self.tl.encounter_areas(stop).items():
            land = [m for m in mons if m[4] == "land"] or mons
            total = sum(m[3] for m in land) or 1
            hit = sum(m[3] for m in land if self.evolved(m[0], stop) in good)
            miss *= 1 - hit / total
        return 1 - miss


def best_effectiveness(d: Data, sp: str, mtype: str) -> float:
    """How well this species takes a type, with the best ability the tuner can give it."""
    types = d.species[sp]["types"]
    return min([calc.effectiveness(mtype, types, ab) for ab in d.species[sp]["ability_slots"] or [""]] +
               [calc.effectiveness(mtype, types)])


def rate(d: Data, pool: Pool, sp: str, stop, th: dict) -> tuple:
    """(takes the boss's attacks well, share of the boss's team it hits super effectively).

    Taking them well: weak to none of the attack types that make up 10% or more of the boss's damage,
    no more than neutral damage on average over all of it, and resisting one of the main types.
    (Normal never hits anything super effectively, so a resistance to it isn't asked for.)"""
    eff = {t: best_effectiveness(d, sp, t) for t in th["types"]}
    weak = [t for t, share in th["types"].items() if share >= 0.10 and eff[t] >= 2]
    average = sum(share * eff[t] for t, share in th["types"].items())
    strong = [t for t in th["main"] if t != "NORMAL"]
    resists = not weak and average <= 1.0 and (not strong or any(eff[t] <= 0.5 for t in strong))
    hit_types = {d.moves[m]["type"] for m in pool.learn(sp, stop)
                 if m in d.moves and d.moves[m]["split"] != "STATUS" and d.moves[m]["power"] >= 60}
    se = sum(any(calc.effectiveness(t, foe) >= 2 for t in hit_types) for foe in th["foes"])
    return resists, se / len(th["foes"])


def assess(d: Data, tl: Timeline, pool: Pool, i: int, tid: str, starters: list) -> dict:
    stop = tl.stops[i]
    party = d.trainers[tid]["party"]
    th = threat(d, party)
    src = pool.sources(i)
    good, partial = {}, {}
    for sp, where in src.items():
        resists, cover = rate(d, pool, sp, stop, th)
        if resists and cover >= 0.5:
            good[sp] = where
        elif resists or cover >= 0.5:
            partial[sp] = where
    guaranteed = sorted(sp for sp, w in good.items() if w & {"gift", "static"})
    starters = [st for st in starters if (lambda r: r[0] and r[1] >= 0.5)(rate(d, pool, pool.evolved(st, stop), stop, th))]
    odds = pool.first_encounter_odds(i, set(good))
    status = {}
    for st, by in th["status"].items():
        berries = sorted(b for b in BERRIES[st] if b in stop.items)
        blockers = sorted(sp for sp in src if any(t in d.species[sp]["types"] for t in IMMUNE_TYPES.get(st, ())) or
                          IMMUNE_ABILITIES[st] & set(d.species[sp]["ability_slots"]))
        status[st] = dict(by=sorted(by), berries=berries, blockers=blockers)
    anti = sorted(sp for sp in src if ANTI_SETUP & pool.learn(sp, stop) or
                  "ABILITY_UNAWARE" in d.species[sp]["ability_slots"]) if th["setup"] else []
    return dict(tid=tid, name=fight_name(tid), stop=ORDER[i], threat=th, good=good, partial=partial,
                guaranteed=guaranteed, starters=starters, odds=odds, status=status, anti=anti)


# ------------------------------------------------------------------------------------------ the bot's runs
def luck_split(d: Data, tl: Timeline, pool: Pool, runs: list, rows: dict) -> dict:
    """For each fight: (runs, won, deaths) for the unluckiest quarter of runs that got there (fewest
    good answers in the box on arrival), and for the rest; plus how many of the unlucky had none."""
    seen = defaultdict(list)  # fight -> [(good answers in the box, won, deaths)]
    for results in runs:
        for r in results:
            i = ORDER.index(r["boss"])
            for f in r["fights"]:
                row = rows.get((i, f["trainer"]))
                if row:
                    seen[(i, f["trainer"])].append((sum(sp in row["good"] for sp in r["arrived"]), f["won"], f["deaths"]))
    return {key: _split(v) for key, v in seen.items()}


def _split(v: list) -> dict:
    v = sorted(v, key=lambda x: x[0])
    cut = max(1, len(v) // 4)
    low, rest = v[:cut], v[cut:]
    tally = lambda xs: [len(xs), sum(x[1] for x in xs), sum(x[2] for x in xs)]
    return {False: tally(low), True: tally(rest), "none": sum(x[0] == 0 for x in v),
            "range": (low[-1][0] if low else 0, v[len(v) // 2][0] if v else 0)}


def run_bot(tree: str, seeds: int, jobs: int) -> list:
    args = [(tree, [], dict(nuzlocke.PROFILE["tuned"], name="tuned"), seed, False) for seed in range(seeds)]
    if jobs > 1:
        import multiprocessing
        with multiprocessing.Pool(jobs) as p:
            return p.map(nuzlocke._one_run, args, chunksize=1)
    return [nuzlocke._one_run(a) for a in args]


# ------------------------------------------------------------------------------------------ the report
def where_list(good: dict, n: int = 4) -> str:
    items = sorted(good.items(), key=lambda kv: (not (kv[1] & {"gift", "static"}), pretty(kv[0])))
    parts = [f"{pretty(sp)} ({', '.join(sorted(w)[:2])}{'…' if len(w) > 2 else ''})" for sp, w in items[:n]]
    more = len(good) - n
    return "; ".join(parts) + (f"; and {more} more" if more > 0 else "")


def report(rows: list, split: dict | None) -> str:
    out = ["# Boss answers: does the player have one, and how much is luck?", "",
           "Generated by `tools/hack/balance/answers.py`. A *good* answer is weak to none of the boss's attack",
           "types that make up 10%+ of its damage, takes no more than neutral damage on average, resists",
           "one of its main types (20%+), and can learn, by then, a move that hits at least half of its team super effectively.",
           "*Odds* is the chance that the first encounters alone give at least one by then (land tables).",
           "Rival fights show the player's starter that makes them hardest. *Guaranteed by* lists gifts,",
           "statics and the starters (the player picks one) that are good answers.", ""]
    if split is not None:
        out += ["*Unluckiest quarter* is the quarter of the tuned bot's runs reaching the fight with the fewest",
                "good answers in the box (how many, and how many had none), against *the rest*: fights won, and",
                "the player's Pokémon lost per fight.", ""]
    out += ["| Fight | Main threat | Good answers by then | Odds | Guaranteed by | Unluckiest quarter | The rest |",
            "|---|---|--:|--:|---|---|---|"]
    gaps = []
    for r in rows:
        th = r["threat"]
        main = ", ".join(f"{t.title()} {th['types'][t]:.0%}" for t in th["main"])
        guar = ", ".join(pretty(s) for s in r["guaranteed"] + r["starters"]) or "—"
        cells = ["", ""]
        if split is not None:
            s = split.get((ORDER.index(r["stop"]), r["tid"]))
            if s:
                for k, has in enumerate((False, True)):
                    n, won, dead = s[has]
                    cells[k] = f"{won}/{n} won, {dead / n:.1f} lost" if n else "—"
                lo, mid = s["range"]
                cells[0] = f"≤{lo} ({s['none']} had none): " + cells[0]
                cells[1] = f"median {mid}: " + cells[1]
                n0, w0, _ = s[False]
                n1, w1, _ = s[True]
                if n0 >= 5 and n1 and (w0 / n0) < 0.75 * (w1 / n1):
                    gaps.append((r, f"bad luck hurts: the unluckiest quarter (≤{lo} good answers) won {w0}/{n0}, "
                                    f"the rest {w1}/{n1}"))
        out.append(f"| {r['name']} | {main} | {len(r['good'])} | {r['odds']:.0%} | {guar} | {cells[0]} | {cells[1]} |")
        if not r["good"]:
            gaps.append((r, f"no good answer reachable ({len(r['partial'])} partial)"))
        elif r["odds"] < 0.5 and not r["guaranteed"]:
            st = f"; only the {' or '.join(pretty(x) for x in r['starters'])} starter covers it" if r["starters"] else ""
            gaps.append((r, f"a good answer is luck: {r['odds']:.0%} from first encounters, no gift or static{st}"))
        for st, s in r["status"].items():
            if not s["berries"] and not s["blockers"]:
                gaps.append((r, f"{STATUS_NAMES[st]} ({', '.join(s['by'])}) with no berry or blocker by then"))
    out += ["", "## Gaps", ""]
    if not gaps:
        out.append("None.")
    for r, why in gaps:
        out.append(f"- **{r['name']}:** {why}.")
    out += ["", "## Each fight", ""]
    for r in rows:
        th = r["threat"]
        out.append(f"### {r['name']}")
        out.append("")
        out.append("- **Attacks:** " + ", ".join(f"{t.title()} {w:.0%}" for t, w in list(th["types"].items())[:5]) + ".")
        if r["good"]:
            out.append(f"- **Good answers ({len(r['good'])}):** {where_list(r['good'])}.")
        else:
            out.append(f"- **Good answers:** none. Partial: {where_list(r['partial'])}.")
        for st, s in r["status"].items():
            ans = []
            if s["berries"]:
                ans.append("hold " + " or ".join(pretty(b.replace("ITEM_", "")) for b in s["berries"]))
            if s["blockers"]:
                ans.append(f"{len(s['blockers'])} Pokémon that block it")
            out.append(f"- **{STATUS_NAMES[st].capitalize()}** ({', '.join(s['by'])}): "
                       + ("; ".join(ans) if ans else "**nothing by then**") + ".")
        if th["setup"]:
            out.append(f"- **Set-up** ({', '.join(th['setup'])}): {len(r['anti'])} Pokémon by then learn Haze, "
                       "Roar, Whirlwind, Taunt, Encore, Clear Smog, Dragon Tail or Circle Throw, or have Unaware.")
        out.append("")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
    ap.add_argument("--runs", type=int, default=0, help="also run the tuned bot this many times and split by luck")
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--cache", help="keep the bot's runs in this file and reuse them")
    ap.add_argument("--out")
    a = ap.parse_args()
    tree = os.path.abspath(a.tree)
    d = Data(tree)
    tl = Timeline(d)
    pool = Pool(d, tl)
    rows, keyed = [], {}
    for i, boss in enumerate(ORDER):
        for t in BOSS_TRAINERS[boss]:
            if "*" in t:
                options = [assess(d, tl, pool, i, nuzlocke.rival_tid(t, st), [st]) for st in nuzlocke.STARTERS
                           if nuzlocke.rival_tid(t, st) in d.trainers]
            else:
                options = [assess(d, tl, pool, i, t, list(nuzlocke.STARTERS))] if t in d.trainers else []
            if not options:
                continue
            worst = min(options, key=lambda r: (len(r["good"]) > 0, bool(r["starters"]), r["odds"]))
            rows.append(worst)
            for r in options:
                keyed[(i, r["tid"])] = r
    split = None
    if a.runs:
        import pickle
        runs = None
        if a.cache and os.path.exists(a.cache):
            runs = pickle.load(open(a.cache, "rb"))
        if not runs or len(runs) != a.runs:
            runs = run_bot(tree, a.runs, a.jobs)
            if a.cache:
                pickle.dump(runs, open(a.cache, "wb"))
        split = luck_split(d, tl, pool, runs, keyed)
        # a rival's row stands for all three of its teams: each run is scored against its own rival's team
        for r in rows:
            for st in ("SQUIRTLE", "BULBASAUR", "CHARMANDER"):
                if r["tid"].endswith(st):
                    i = ORDER.index(r["stop"])
                    seen = []
                    for results in runs:
                        for res in results:
                            if ORDER.index(res["boss"]) == i:
                                for f in res["fights"]:
                                    if f["trainer"].rsplit("_", 1)[0] == r["tid"].rsplit("_", 1)[0] and \
                                            f["trainer"].endswith(("SQUIRTLE", "BULBASAUR", "CHARMANDER")):
                                        row = keyed[(i, f["trainer"])]
                                        seen.append((sum(sp in row["good"] for sp in res["arrived"]), f["won"], f["deaths"]))
                    if seen:
                        split[(i, r["tid"])] = _split(seen)
    text = report(rows, split)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
