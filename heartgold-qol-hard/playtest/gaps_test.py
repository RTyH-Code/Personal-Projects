#!/usr/bin/env python3
"""Checks of the bot's newer tools without the emulator: the encounter kinds that open after the Champion, Shedinja,
and the held items the player is given (Nuzlocke.fit_item, prepare with --held).

    gaps_test.py TREE DUMP

TREE and DUMP are as for nuzlocke.py. The careful player's side of the same items is careful_test.py. Each check says
PASS or FAIL; the exit status is the number of failures.
"""
import collections
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ARGS = sys.argv[1:]
sys.argv[1:] = ["--postgame"]        # nuzlocke.py reads this as it loads: the fights after the Champion too
import nuzlocke as N

CHECKS = []


def check(fn):
    CHECKS.append(fn)
    return fn


def tally(nz, t, how, allowed, n=6000, swarm=1.0):
    """The share of each species over n encounters of one way, as the game sets the slots."""
    nz.swarm_on, nz.extra_rng, r, c = swarm, random.Random(1), random.Random(2), collections.Counter()
    for _ in range(n):
        slots, odds = nz.slots(t, how, allowed, nz.extra_rng)
        i = r.choices(range(len(slots)), odds[:len(slots)])[0]
        c[slots[i][2]] += 1
    return {k: v / float(n) for k, v in c.items()}


def table(nz, code):
    return next(t for t in nz.guide.encounters if t["code"] == code)


@check
def postgame_ways(nz):
    """The Kanto sets meet by the Super Rod, swarms and the radio; the Johto ones don't."""
    kanto = nz.allowed(N.team_sets.SETS["kanto_open"])
    johto = nz.allowed(N.team_sets.SETS["elite_four_v2"])
    ok = all(w in kanto for w in N.POSTGAME_WAYS) and not any(w in johto for w in N.POSTGAME_WAYS)
    return ok, "Kanto %s; League %s" % (kanto, johto)


@check
def swarm_slots(nz):
    """A fishing swarm takes every Super Rod slot and the Good Rod's 0, 2 and 3 (65%), on its own map only."""
    allowed = nz.allowed(N.team_sets.SETS["kanto_open"])
    code = next(c for c, k in nz.swarm_maps.items() if k == "fishing" and table(nz, c).get("super"))
    t = table(nz, code)
    sw = t["fish_swarm"]
    sup, good = tally(nz, t, "super rod", allowed).get(sw, 0), tally(nz, t, "good rod", allowed).get(sw, 0)
    off = tally(nz, t, "super rod", allowed, swarm=0).get(sw, 0)
    base = sum(p for (_, _, n), p in zip(t["good"], N.ROD_ODDS) if n == sw) / 100.0
    ok = sup == 1.0 and abs(good - max(0.65, base)) < 0.03 and off < 1.0
    return ok, "%s %s: super %.2f, good %.2f, super with no swarm %.2f" % (code, sw, sup, good, off)


@check
def land_swarm_and_radio(nz):
    """A land swarm is 40% of walking; the radio's two Hoenn or Sinnoh Pokemon take 20% each when it plays."""
    allowed = nz.allowed(N.team_sets.SETS["kanto_open"])
    code = next(c for c, k in nz.swarm_maps.items() if k == "grass" and table(nz, c).get("land")
                and table(nz, c)["land_swarm"] != "NONE")
    t = table(nz, code)
    share = tally(nz, t, "walking", allowed).get(t["land_swarm"], 0)
    radio = tally(nz, t, "walking", allowed, swarm=0)
    hoenn = sum(radio.get(n, 0) for n in set(t["hoenn"])) - sum(
        p for (_, _, n), p in zip([(0, 0, n) for n in t["land"]["Day"]], [x / 100.0 for x in N.LAND_ODDS])
        if n in set(t["hoenn"]))
    ok = 0.38 < share < 0.48 and 0.08 < hoenn < 0.18
    return ok, "%s: swarm %s %.2f; Hoenn Sound adds %.2f" % (code, t["land_swarm"], share, hoenn)


@check
def night_fishing(nz):
    """At night (a third of the time) the Good Rod's slot 3 is the area's night fish: about 3%."""
    allowed = nz.allowed(N.team_sets.SETS["pryce_v2"])
    t = next(t for t in nz.guide.encounters if t.get("good") and t["night_fish"] != "NONE"
             and all(n != t["night_fish"] for _, _, n in t["good"]))
    share = tally(nz, t, "good rod", allowed).get(t["night_fish"], 0)
    return 0.02 < share < 0.05, "%s: %s %.3f" % (t["code"], t["night_fish"], share)


@check
def shedinja(nz):
    """A run with a Nincada gets a Shedinja beside its Ninjask once the level cap reaches 20; Shedinja dies with the
    Nincada (a trade's rule) and is its own line."""
    for seed in range(21, 400):
        _, out = nz.roll(seed, catch_all=True)
        for fight, box, log in out:
            if "SHEDINJA" in box:
                spec = N.team_sets.SETS[dict((f, s) for f, _, s in N.FIGHTS)[fight]]
                ninjask = [n for n in box if nz.base(n) == "NINCADA"]
                ok = bool(ninjask) and spec["level"] >= 20 and nz.base("SHEDINJA") == "SHEDINJA" \
                    and (fight, "NINCADA", "SHEDINJA") in nz.trades_made \
                    and nz.evolve("NINCADA", spec) == ["NINJASK"] and nz.evolve("SHEDINJA", spec) == ["SHEDINJA"]
                return ok, "seed %d, %s: %s and Shedinja" % (seed, fight, ninjask)
    return False, "no Nincada caught in 380 seeds"


FOES = [dict(species="MACHAMP", moves=["CROSS_CHOP"]), dict(species="ALAKAZAM", moves=["PSYCHIC"]),
        dict(species="STARMIE", moves=["SURF"])]
FIT = [  # (Pokemon, moves, ability, badges, after the Champion, physical, the item)
    ("SCIZOR", ["BULLET_PUNCH", "X_SCISSOR", "SUPERPOWER", "AERIAL_ACE"], "TECHNICIAN", 8, False, True, "CHOICE_SCARF"),
    ("AERODACTYL", ["STONE_EDGE", "CRUNCH", "EARTHQUAKE", "ICE_FANG"], "ROCK_HEAD", 8, False, True, "CHOICE_BAND"),
    ("HERACROSS", ["FACADE", "CLOSE_COMBAT", "MEGAHORN", "SWORDS_DANCE"], "GUTS", 8, True, True, "FLAME_ORB"),
    ("GLIGAR", ["EARTHQUAKE", "ROOST", "U_TURN", "X_SCISSOR"], "POISON_HEAL", 8, True, True, "TOXIC_ORB"),
    ("NINETALES", ["SUNNY_DAY", "FLAMETHROWER", "SOLAR_BEAM", "WILL_O_WISP"], "DROUGHT", 8, True, False, "HEAT_ROCK"),
    ("VENUSAUR", ["SOLAR_BEAM", "SLEEP_POWDER", "SLUDGE_BOMB", "SYNTHESIS"], "OVERGROW", 4, False, False, "POWER_HERB"),
    ("CLOYSTER", ["SHELL_SMASH", "ICICLE_SPEAR", "ROCK_BLAST", "SURF"], "SKILL_LINK", 4, False, True, "WHITE_HERB"),
    ("BRONZONG", ["REFLECT", "LIGHT_SCREEN", "GYRO_BALL", "HYPNOSIS"], "LEVITATE", 4, False, True, "LIGHT_CLAY"),
    ("GOLEM", ["STONE_EDGE", "EARTHQUAKE", "ROCK_SLIDE", "SUCKER_PUNCH"], "STURDY", 4, False, True, "ZOOM_LENS"),
    ("ABSOL", ["NIGHT_SLASH", "PSYCHO_CUT", "SUCKER_PUNCH", "SWORDS_DANCE"], "SUPER_LUCK", 4, False, True, "SCOPE_LENS"),
    ("GARCHOMP", ["SWORDS_DANCE", "EARTHQUAKE", "DRAGON_CLAW", "FIRE_FANG"], "SAND_VEIL", 6, False, True, "SALAC_BERRY"),
    ("WEAVILE", ["SWORDS_DANCE", "CRUNCH", "ICE_SHARD", "LOW_KICK"], "PRESSURE", 6, False, True, "LIECHI_BERRY"),
    ("SKARMORY", ["ROOST", "BRAVE_BIRD", "SPIKES", "WHIRLWIND"], "STURDY", 5, False, True, "LEFTOVERS"),
    ("TENTACRUEL", ["RECOVER", "SURF", "SLUDGE_BOMB", "TOXIC_SPIKES"], "CLEAR_BODY", 5, False, False, "BLACK_SLUDGE"),
]


@check
def fit_items(nz):
    """Each held item goes to the Pokemon it fits (fit_item), and only from the badges it is sold at."""
    wrong = []
    for name, moves, ability, badges, kanto, physical, want in FIT:
        got = nz.fit_item(name, moves, ability, badges, kanto, FOES, physical)
        early = nz.fit_item(name, moves, ability, 3, False, FOES, physical)
        if got != want or early is not None:
            wrong.append("%s: %s (want %s), at 3 badges %s" % (name, got, want, early))
    return not wrong, "; ".join(wrong) or "%d picks right" % len(FIT)


@check
def prepare_with_held(nz):
    """With --held a drafted team for a late boss holds items from the wider list (and none before their badges)."""
    seen = collections.Counter()
    saved = N.Nuzlocke.held, N.Nuzlocke.tools
    N.Nuzlocke.held, N.Nuzlocke.tools = True, True
    try:
        for seed in range(21, 41):
            _, out = nz.roll(seed, catch_all=True)
            for fight, box, _ in out:
                if fight not in ("Bugsy", "Clair", "Lance", "Red"):
                    continue
                spec = N.team_sets.SETS[dict((f, s) for f, _, s in N.FIGHTS)[fight]]
                level = N.level_cap(nz, fight)
                team, _ = nz.draft(box, fight, spec, level)
                if team:
                    _, items = nz.prepare(team, fight, spec, level)
                    seen.update((fight, i) for i in items.values())
    finally:
        N.Nuzlocke.held, N.Nuzlocke.tools = saved
    new = {"LEFTOVERS", "BLACK_SLUDGE", "CHOICE_BAND", "CHOICE_SPECS", "CHOICE_SCARF", "WHITE_HERB", "POWER_HERB",
           "LIGHT_CLAY", "WIDE_LENS", "ZOOM_LENS", "SCOPE_LENS", "SHELL_BELL", "FLAME_ORB", "TOXIC_ORB", "SALAC_BERRY",
           "LIECHI_BERRY", "PETAYA_BERRY", "GANLON_BERRY", "APICOT_BERRY", "HEAT_ROCK", "DAMP_ROCK", "SMOOTH_ROCK",
           "ICY_ROCK"}
    late = {i for (f, i) in seen if f != "Bugsy"} & new
    early = {i for (f, i) in seen if f == "Bugsy"} & new
    return bool(late) and not early, "after Bugsy: %s; at Bugsy: %s" % (sorted(late), sorted(early))


def main():
    if len(ARGS) != 2:
        sys.exit(__doc__)
    tree, dump = ARGS
    nz = N.Nuzlocke(tree, dump)
    failed = 0
    for fn in CHECKS:
        try:
            ok, detail = fn(nz)
        except Exception as e:
            import traceback
            traceback.print_exc()
            ok, detail = False, "%s: %s" % (type(e).__name__, e)
        failed += not ok
        print("%s %s: %s" % ("PASS" if ok else "FAIL", fn.__name__, detail), flush=True)
    print("%d of %d passed" % (len(CHECKS) - failed, len(CHECKS)))
    sys.exit(failed)


if __name__ == "__main__":
    main()
