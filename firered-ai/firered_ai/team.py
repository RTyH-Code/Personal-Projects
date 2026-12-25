"""Planning the team the way a player would before a hard fight.

A player who keeps losing to one trainer looks at their team against that trainer's: the member
that neither hits it hard nor takes its hits goes to the PC, and a wild Pokémon that does both
comes in. Two of the same evolution family is the first to go: no player brings a second Raticate
when a type the team lacks is in the grass. R48 own-team stretches 1-3: Venusaur, two Raticate,
Machamp, Gyarados and Ninetales, all at the League level cap, lost to Bruno 60 times.

Pure functions over the game profile (no emulator), so they can be tested on their own.
"""

from __future__ import annotations

BETTER_BY = 1.3  # a newcomer must score this many times the member it replaces
TRAINED_BETTER_BY = 2.0  # ... and this many times one already as strong as the strongest: a Lv64
# Machamp went to the PC for a Magneton yet to be caught and raised, 0.99 -> 1.69, between
# League attempts (R48 own-team stretch 4)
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


# Gen. 3 splits damage by type: these attack with Attack and hit Defense, the rest Sp. Atk / Sp. Def.
PHYSICAL = range(0, 9)  # Normal, Fighting, Flying, Poison, Ground, Rock, Bug, Ghost, Steel
FIRE, WATER, GROUND, ELECTRIC, ICE = 10, 11, 4, 13, 15
IMMUNE = {"LEVITATE": GROUND, "FLASH_FIRE": FIRE, "WATER_ABSORB": WATER, "VOLT_ABSORB": ELECTRIC}
FASTER = 1.25  # moving first in a damage race: a hit in before theirs
RACE_CAP = 4.0  # one foe swept counts for no more than this
LEVEL = 62  # the damage race is run at about the League's level
HALF = {"EFFECT_RECHARGE", "EFFECT_SOLAR_BEAM", "EFFECT_SOLARBEAM", "EFFECT_RAZOR_WIND", "EFFECT_SKY_ATTACK",
        "EFFECT_SKULL_BASH"}  # a turn to charge or recharge
HITS = {"EFFECT_MULTI_HIT": 3.0, "EFFECT_DOUBLE_HIT": 2.0, "EFFECT_TRIPLE_KICK": 2.0, "EFFECT_TWINEEDLE": 2.0}
SKIP = {"EFFECT_EXPLOSION", "EFFECT_DREAM_EATER", "EFFECT_MEMENTO", "EFFECT_FOCUS_PUNCH", "EFFECT_SNORE",
        "EFFECT_FAKE_OUT", "EFFECT_OHKO", "EFFECT_LEVEL_DAMAGE", "EFFECT_DRAGON_RAGE", "EFFECT_SONICBOOM",
        "EFFECT_SUPER_FANG", "EFFECT_COUNTER", "EFFECT_MIRROR_COAT", "EFFECT_BIDE", "EFFECT_FLAIL",
        "EFFECT_PSYWAVE", "EFFECT_FUTURE_SIGHT", "EFFECT_ENDEAVOR"}


def base(g, species: int) -> list[int]:
    """Base HP, Attack, Defense, Speed, Sp. Atk, Sp. Def."""
    return (g.p.get("base_stats") or {}).get(str(species)) or [70] * 6


def abilities(g, species: int) -> list[str]:
    return (g.p.get("abilities") or {}).get(str(species)) or [""]


def _stat(b: int) -> float:
    return (2 * b + 31) * LEVEL / 100 + 5


def _hp(b: int) -> float:
    return (2 * b + 31) * LEVEL / 100 + LEVEL + 10


def move_power(g, move) -> float:
    """What a damaging move is worth per turn: power by accuracy, less for a turn to charge or
    recharge, more for several hits. 0 for moves that don't do ordinary damage."""
    if move is None or move.get("power", 0) <= 0 or move.get("effect") in SKIP:
        return 0.0
    power = 70 if move["power"] == 1 else move["power"]  # Return, Low Kick and the like
    acc = move.get("accuracy") or 100
    p = power * min(acc, 100) / 100 * HITS.get(move.get("effect"), 1.0)
    return p / 2 if move.get("effect") in HALF else p


def hit(g, attacker: int, ability: str, moves, defender: int, d_ability: str) -> float:
    """The share of the defender's HP the attacker's best move takes per turn, at LEVEL."""
    a, d = base(g, attacker), base(g, defender)
    types = g.species_types.get(attacker, [])
    best = 0.0
    for m in moves:
        p = move_power(g, m)
        if not p:
            continue
        t = m["type"]
        if IMMUNE.get(d_ability) == t:
            continue
        mult = (1.5 if t in types else 1.0) * g.effectiveness(t, defender)
        if d_ability == "THICK_FAT" and t in (FIRE, ICE):
            mult *= 0.5
        if t in PHYSICAL:
            atk = _stat(a[1]) * (2 if ability in ("HUGE_POWER", "PURE_POWER") else 1.2 if ability == "HUSTLE" else 1)
            dfn = _stat(d[2]) / (0.8 if d_ability == "INTIMIDATE" else 1)
        else:
            atk, dfn = _stat(a[4]), _stat(d[5])
        dmg = ((2 * LEVEL / 5 + 2) * p * atk / dfn / 50 + 2) * mult
        best = max(best, dmg / _hp(d[0]))
    return best


def race(g, me: int, ability: str, moves, foe) -> float:
    """A damage race against one foe: how many of its hits it takes to bring us down over how
    many of ours it takes to bring it down, with a hit in first for the faster. Over 1 wins."""
    species, _lvl, foe_moves = foe
    f_ability = abilities(g, species)[0]
    by_name = {m["name"]: m for m in g.moves.values()}
    fm = [by_name[n] for n in foe_moves if n in by_name] or [
        {"power": 60, "type": t, "accuracy": 100} for t in dict.fromkeys(g.species_types.get(species, []))]
    ours = hit(g, me, ability, moves, species, f_ability)
    theirs = hit(g, species, f_ability, fm, me, ability)
    if ours <= 0:
        return 0.0
    if theirs <= 0:
        return RACE_CAP
    r = (1 / theirs) / (1 / ours)
    r *= FASTER if base(g, me)[3] > base(g, species)[3] else 1 / FASTER
    return min(r, RACE_CAP)


def score(g, species: int, moves, foes) -> float:
    """The mean damage race against the foes, with the best of the species' abilities (the
    tuner in every Pokémon Center sets any of them)."""
    if not foes:
        return 0.5
    return max(sum(race(g, species, ab, moves, f) for f in foes) / len(foes) for ab in abilities(g, species))


def member_score(g, mon, foes) -> float:
    """A team member against the foes, with the moves it has."""
    return score(g, mon.species, [g.moves[m] for m in mon.moves if m and m in g.moves], foes)


def learnable(g, species: int, cap: int) -> list[dict]:
    """The damaging moves `species` learns by leveling up to the cap."""
    out = {mv for lvl, mv in (g.p.get("levelup") or {}).get(str(species), []) if lvl <= cap}
    return [g.moves[m] for m in out if m in g.moves and move_power(g, g.moves[m]) > 0]


def species_score(g, species: int, foes, cap: int = 100) -> float:
    """A Pokémon not yet caught, with the four of its level-up moves that do the most against the
    foes (picked one at a time, each for the foes the others do least against)."""
    pool = learnable(g, species, cap)
    if not pool:  # no learnset in the profile: moves of its own types
        pool = [{"power": 80, "type": t, "accuracy": 100} for t in dict.fromkeys(g.species_types.get(species, []))]
    chosen: list = []
    for _ in range(4):
        rest = [m for m in pool if m not in chosen]
        if not rest:
            break
        chosen.append(max(rest, key=lambda m: score(g, species, chosen + [m], foes)))
    return score(g, species, chosen, foes)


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
    memo: dict[int, float] = {}  # species -> species_score, the same whoever goes
    for drop in order:
        p = _plan_for(g, live, fam, scores, dupes, drop, foes, maps, top, cap, catch_under, memo)
        if p is not None:
            return p
    return None


def _plan_for(g, live, fam, scores, dupes, drop, foes, maps, top, cap, catch_under, memo):
    """plan() with `drop` the one to go: the newcomer to catch for it, or None. With `drop` None,
    a place to fill: the best newcomer, however it compares."""
    ids = species_ids(g)
    # Not its own family either: a Lv44 Walrein went to the PC for a Spheal, its own moves
    # scoring under the best it could learn (R48 own-team probe). Moves are the tuner's job.
    others = set(fam)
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
            for f in finals(g, sp, cap):
                if f in ids and ids[f] not in memo:
                    memo[ids[f]] = species_score(g, ids[f], foes, cap)
            score = max(memo[ids[f]] * fits(ids[f]) for f in finals(g, sp, cap) if f in ids)
            best[ids[sp]] = max(best.get(ids[sp], 0.0), score)
    if not best:
        return None
    top_score = max(best.values())
    if drop is not None and drop not in dupes and top_score < scores[drop] * (
            TRAINED_BETTER_BY if live[drop].level >= top else BETTER_BY):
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
    return {"drop": None if drop is None else live[drop].personality, "want": want & here, "map": choice,
            "score": (0.0 if drop is None else round(scores[drop], 2), round(top_score, 2)), "dupe": drop in dupes}


def refill(g, party, foes, maps, top: int, cap: int, catch_under: int):
    """What to catch for an empty place on the team (a rebuild whose catch never came): plan()'s
    answer with nobody to send away."""
    names = g.p["species"]
    live = [m for m in party if not m.is_egg]
    if not live or not foes:
        return None
    fam = [family(g, names.get(str(m.species), "")) for m in live]
    return _plan_for(g, live, fam, [], set(), None, foes, maps, top, cap, catch_under, {})


def league_foes(g, room: str, champion: bool):
    """The team(s) waiting in a League room: round 2's after the Champion, else round 1's."""
    ids = species_ids(g)
    out = []
    for t in g.trainers.values():
        second = t["id"].endswith("_2") or t["id"].startswith("CHAMPION_REMATCH")
        if room in t.get("maps", ()) and t.get("party") and second == champion:
            out += [(ids[sp], lvl, moves) for sp, lvl, moves in t["party"] if sp in ids]
    return out


# --- in battle: the move a player picks -------------------------------------------------------
RAMPAGE = 0.75  # Thrash, Outrage, Petal Dance: locked in for turns, confused after
CHARGE = {"EFFECT_SOLAR_BEAM", "EFFECT_SOLARBEAM", "EFFECT_RAZOR_WIND", "EFFECT_SKY_ATTACK", "EFFECT_SKULL_BASH"}


def move_damage(g, mon, slot: int, foe) -> float:
    """One hit of the move in `slot` as a share of the foe's full HP, from both sides' real stats
    (Attack / Defense for the physical types, Sp. Atk / Sp. Def for the rest), at our level."""
    m = g.moves.get(mon.moves[slot]) if slot < len(mon.moves) and mon.moves[slot] else None
    if m is None or m.get("power", 0) <= 0 or m.get("effect") in SKIP or foe is None:
        return 0.0
    if slot < len(mon.pp) and mon.pp[slot] == 0:
        return 0.0
    t = m["type"]
    d_ab = abilities(g, foe.species)
    if any(IMMUNE.get(a) == t for a in d_ab) and len(d_ab) == 1:
        return 0.0
    power = 70 if m["power"] == 1 else m["power"]
    mult = (1.5 if t in g.species_types.get(mon.species, []) else 1.0) * g.effectiveness(t, foe.species)
    if mult == 0:
        return 0.0
    ours, theirs = tuple(mon.stats or ()), tuple(foe.stats or ())
    if len(ours) == 5 and len(theirs) == 5 and foe.max_hp:
        atk, dfn = (ours[0], theirs[1]) if t in PHYSICAL else (ours[3], theirs[4])
        hp = foe.max_hp
    else:  # no stats read: base stats at the League's level
        a, d = base(g, mon.species), base(g, foe.species)
        atk, dfn = (_stat(a[1]), _stat(d[2])) if t in PHYSICAL else (_stat(a[4]), _stat(d[5]))
        hp = _hp(d[0])
    level = getattr(mon, "level", LEVEL) or LEVEL
    dmg = ((2 * level / 5 + 2) * power * atk / max(1, dfn) / 50 + 2) * mult * HITS.get(m.get("effect"), 1.0)
    return dmg / max(1, hp)


def battle_move(g, mon, foe) -> int | None:
    """The move slot a player picks: one that knocks the foe out this turn if there is one (the
    surest of those), else the most damage per turn, counting the turn Solar Beam charges and
    Hyper Beam recharges and the lock-in of Thrash. Venusaur's Solar Beam into Jynx and
    Cloyster, Gyarados's Hyper Beam four times into Slowbro and Annihilape's Thrash into Starmie
    lost Lorelei's room (R48 own-team League probe). None: nothing does damage."""
    if mon is None or foe is None:
        return None
    left = foe.hp / foe.max_hp if foe.max_hp else 1.0
    best, best_v, ko, ko_v = None, 0.0, None, 0.0
    for slot in range(min(4, len(mon.moves))):
        dmg = move_damage(g, mon, slot, foe)
        if dmg <= 0:
            continue
        m = g.moves[mon.moves[slot]]
        acc = min(m.get("accuracy") or 100, 100) / 100
        eff = m.get("effect")
        if dmg * 0.85 >= left and eff not in CHARGE:  # knocks it out even on a low roll
            v = acc + (0.01 if eff != "EFFECT_RECHARGE" else 0)
            if v > ko_v:
                ko, ko_v = slot, v
        v = min(dmg, left) * acc
        if eff in HALF:
            v /= 2
        if eff == "EFFECT_RAMPAGE":
            v *= RAMPAGE
        if v > best_v:
            best, best_v = slot, v
    return ko if ko is not None else best
