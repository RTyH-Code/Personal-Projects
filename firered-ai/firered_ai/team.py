"""Planning the team the way a player would before a hard fight.

A player who keeps losing to one trainer looks at their team against that trainer's: the member
that neither hits it hard nor takes its hits goes to the PC, and a wild Pokémon that does both
comes in. Two of the same evolution family is the first to go: no player brings a second Raticate
when a type the team lacks is in the grass. R48 own-team stretches 1-3: Venusaur, two Raticate,
Machamp, Gyarados and Ninetales, all at the League level cap, lost to Bruno 60 times.

Pure functions over the game profile (no emulator), so they can be tested on their own.
"""

from __future__ import annotations

STAB = 1.5
WEAK_FLOOR = 0.25  # a defence score is never taken as better than this (immune to everything)
BETTER_BY = 1.3  # a newcomer must score this many times the member it replaces
NEAR_BEST = 0.85  # species within this share of the best newcomer's score are worth catching too
NEW_TYPE = 0.05  # per type a newcomer brings that the team lacks
SAME_TYPES = 0.8  # a newcomer whose types a kept member already has all of
FAMILY_EXTRA = ("FRIENDSHIP", "ITEM")  # evolutions a team gets to besides leveling up


def species_ids(g) -> dict[str, int]:
    return {name: int(k) for k, name in g.p["species"].items()}


def family(g, name: str) -> str:
    """The first stage of `name`'s evolution family (RATICATE -> RATTATA)."""
    back = {}
    for base, options in (g.p.get("evolutions") or {}).items():
        for o in options:
            back.setdefault(o[2], base)
    seen = set()
    while name in back and name not in seen:
        seen.add(name)
        name = back[name]
    return name


def finals(g, name: str, cap: int) -> list[str]:
    """The forms `name` gets to on a team raised to the level cap: by level (at or under the cap),
    friendship, or an item a clerk sells. Itself if none."""
    evos, items = g.p.get("evolutions") or {}, g.p.get("evo_items") or {}
    out = []
    for o in evos.get(name, []):
        method = o[0]
        if method.startswith("LEVEL") and isinstance(o[1], int) and o[1] > cap:
            continue
        if method.startswith("ITEM") and o[1] not in items:
            continue
        if method.startswith("LEVEL") or method in FAMILY_EXTRA or method.startswith("ITEM"):
            out += finals(g, o[2], cap)
    return out or [name]


def foe_attacks(g, foe) -> list[int]:
    """The types a League (or leader) Pokémon attacks with: its damaging moves, else its own types."""
    species, _lvl, moves = foe
    by_name = {m["name"]: m for m in g.moves.values()}
    types = [by_name[m]["type"] for m in moves if m in by_name and by_name[m]["power"] > 0]
    return types or list(g.species_types.get(species, []))


def taken(g, types, foes) -> float:
    """How hard the foes hit a Pokémon of these types: each foe's worst matchup, averaged."""
    out = []
    for foe in foes:
        worst = 0.0
        for at in foe_attacks(g, foe):
            mult = 1.0
            for t in dict.fromkeys(types):
                mult *= g.type_chart.get((at, t), 1.0)
            worst = max(worst, mult)
        out.append(worst)
    return max(sum(out) / len(out), WEAK_FLOOR) if out else 1.0


def dealt(g, attack, foes) -> float:
    """How hard attacks hit the foes: [(type, same-type bonus)] -> each foe's best, averaged."""
    if not attack or not foes:
        return 0.5
    return sum(max(b * g.effectiveness(t, foe[0]) for t, b in attack) for foe in foes) / len(foes)


def member_score(g, mon, foes) -> float:
    """A team member against the foes: its own damaging moves, and the hits its types take."""
    types = g.species_types.get(mon.species, [])
    attack = [(g.moves[m]["type"], STAB if g.moves[m]["type"] in types else 1.0)
              for m in mon.moves if m and m in g.moves and g.moves[m]["power"] > 0]
    return dealt(g, attack, foes) / taken(g, types, foes)


def species_score(g, species: int, foes) -> float:
    """A Pokémon not yet caught: it's taken to learn moves of its own types."""
    types = g.species_types.get(species, [])
    return dealt(g, [(t, STAB) for t in dict.fromkeys(types)], foes) / taken(g, types, foes)


def plan(g, party, foes, maps, top: int, cap: int, catch_under: int, keep=frozenset()):
    """Who goes to the PC and what to catch instead, or None if the team is as good as it gets.

    party: the team (with .species, .personality, .moves, .level, .is_egg).
    foes: [(species, level, [move names])] of the trainer(s) to beat.
    maps: {map: distance} of the maps it can reach, with land encounters in the profile.
    keep: personalities never sent away (newcomers this plan brought in).
    Returns {"drop": personality, "want": {species}, "map": name, "score": (old, new)}."""
    names = g.p["species"]
    ids = species_ids(g)
    live = [m for m in party if not m.is_egg]
    if len(live) < 2 or not foes:
        return None
    fam = [family(g, names.get(str(m.species), "")) for m in live]
    scores = [member_score(g, m, foes) for m in live]
    # A second of one family counts for nothing: it's the first to go.
    dupes = {i for i, f in enumerate(fam) if fam.index(f) != i}
    order = sorted((i for i in range(len(live)) if live[i].personality not in keep),
                   key=lambda i: (i not in dupes, scores[i]))
    if not order:
        return None
    drop = order[0]
    others = {f for i, f in enumerate(fam) if i != drop}
    kept_types = [set(g.species_types.get(m.species, [])) for i, m in enumerate(live) if i != drop]
    have = set().union(*kept_types) if kept_types else set()

    def fits(species: int) -> float:
        """A type the team lacks is worth a little; a copy of a kept member's types costs."""
        types = set(g.species_types.get(species, []))
        return (1 + NEW_TYPE * len(types - have)) * (SAME_TYPES if any(types <= k for k in kept_types) else 1.0)

    wild = g.p.get("wild_species") or {}
    best: dict[int, float] = {}
    for mp in maps:
        for sp, _lo, hi, _pct in wild.get(mp, []):
            if hi < top - catch_under or sp not in ids or family(g, sp) in others:
                continue
            score = max(species_score(g, ids[f], foes) * fits(ids[f]) for f in finals(g, sp, cap) if f in ids)
            best[ids[sp]] = max(best.get(ids[sp], 0.0), score)
    if not best:
        return None
    top_score = max(best.values())
    if drop not in dupes and top_score < scores[drop] * BETTER_BY:
        return None
    want = {sp for sp, v in best.items() if v >= top_score * NEAR_BEST}
    # The map: the best chance of meeting one per encounter, less for the walk there.
    choice, value = None, 0.0
    for mp, dist in maps.items():
        pct = sum(p * (best[ids[sp]] / top_score) ** 2 for sp, _lo, hi, p in wild.get(mp, [])
                  if sp in ids and ids[sp] in want and hi >= top - catch_under)
        v = pct / (1 + dist / 300)
        if pct and v > value:
            choice, value = mp, v
    if choice is None:
        return None
    here = {ids[sp] for sp, _lo, hi, _p in wild[choice] if sp in ids and hi >= top - catch_under}
    return {"drop": live[drop].personality, "want": want & here, "map": choice,
            "score": (round(scores[drop], 2), round(top_score, 2)), "dupe": drop in dupes}


def league_foes(g, room: str, champion: bool):
    """The team(s) waiting in a League room: round 2's after the Champion, else round 1's."""
    ids = species_ids(g)
    out = []
    for t in g.trainers.values():
        second = t["id"].endswith("_2") or t["id"].startswith("CHAMPION_REMATCH")
        if room in t.get("maps", ()) and t.get("party") and second == champion:
            out += [(ids[sp], lvl, moves) for sp, lvl, moves in t["party"] if sp in ids]
    return out
