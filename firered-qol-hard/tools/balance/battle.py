"""A damage-race battle between the player's team and a boss, played as a careful player would.

Each turn both sides pick a move, the faster (priority first) hits first,
damage is a random roll with Gen 3 critical hits (1 in 16) and accuracy.

The player (Set style, as the hack's challenge rule and default):
- attacks with the move most likely to knock the foe out, else the one doing
  the most damage on average;
- when the boss sends in a Pokemon, switches to a clearly better match if it
  can take the hit it switches into;
- mid-fight, switches out a Pokemon that would be knocked out this turn
  without knocking the foe out first, if another can take the hit and do
  better.
The boss's AI picks its strongest move most of the time, uses its bag's
healing items when a Pokemon is low, switches by Gen 3's rules (to an
absorbing ability, or to a Pokemon that's immune to or resists the player's
last move and hits back super effectively), and sends in its most suitable
Pokemon after a faint. Leftovers and Sitrus Berries work for
both sides.

    won, fainted = fight(data, team, foes, boss_items, rng)
fainted lists, for each of the player's Pokemon, whether it fainted.
"""
from __future__ import annotations

import calc

# Status and setup moves the bosses use (by effect).
SLEEP = {"EFFECT_SLEEP", "EFFECT_YAWN"}
PARA = {"EFFECT_PARALYZE"}
TOXIC = {"EFFECT_TOXIC", "EFFECT_POISON"}
BURN = {"EFFECT_WILL_O_WISP"}
CONFUSE = {"EFFECT_CONFUSE"}
RECOVER = {"EFFECT_RESTORE_HP", "EFFECT_SOFTBOILED", "EFFECT_MORNING_SUN", "EFFECT_SYNTHESIS", "EFFECT_MOONLIGHT"}
SETUP = {"EFFECT_CALM_MIND": {"spa": 1, "spd": 1}, "EFFECT_SPECIAL_ATTACK_UP_2": {"spa": 2},
         "EFFECT_DRAGON_DANCE": {"atk": 1, "spe": 1}, "EFFECT_BULK_UP": {"atk": 1, "defn": 1},
         "EFFECT_ATTACK_UP_2": {"atk": 2}, "EFFECT_SPEED_UP_2": {"spe": 2},
         "EFFECT_SPECIAL_DEFENSE_UP_2": {"spd": 2}, "EFFECT_DEFENSE_UP_2": {"defn": 2},
         "EFFECT_DEFENSE_UP": {"defn": 1}, "EFFECT_DEFENSE_CURL": {"defn": 1},
         "EFFECT_HACK_STAT_SET": {"atk": 2, "spa": 2, "spe": 2, "defn": -1, "spd": -1}}  # Shell Smash
LOWER = {"EFFECT_DEFENSE_DOWN_2": {"defn": -2}, "EFFECT_DEFENSE_DOWN": {"defn": -1},
         "EFFECT_SPEED_DOWN_2": {"spe": -2}}

HEALS = {"ITEM_FULL_RESTORE": 9999, "ITEM_MAX_POTION": 9999, "ITEM_HYPER_POTION": 200, "ITEM_SUPER_POTION": 50,
         "ITEM_POTION": 20}


class Battler:
    def __init__(self, data, mon: dict, moves):
        self.d = data
        self.mon = dict(mon)
        self.moves = [m for m in moves if m in data.moves] or ["MOVE_STRUGGLE"]
        self.max_hp = mon["max_hp"]
        self.hp = mon.get("hp", self.max_hp)
        self.reset()

    def reset(self):
        """Between battles: stages and volatile states go, status stays (healed at a center)."""
        self.stages = {}
        self.status, self.sleep, self.toxic, self.confused = "", 0, 0, 0
        self.disabled, self.disable_turns, self.last_move, self.flinched = None, 0, None, False

    def view(self) -> dict:
        v = dict(self.mon)
        v["hp"], v["max_hp"], v["stages"], v["status"] = self.hp, self.max_hp, self.stages, self.status
        return v

    def speed(self) -> int:
        s = calc._stage(self.mon["stats"]["spe"], self.stages.get("spe", 0))
        return s // 4 if self.status == "par" else s

    def boost(self, changes: dict):
        for k, v in changes.items():
            self.stages[k] = max(-6, min(6, self.stages.get(k, 0) + v))

    @property
    def name(self):
        return self.mon["species"][8:]


EXPECTED_HITS = {"EFFECT_MULTI_HIT": 3.0, "EFFECT_DOUBLE_HIT": 2.0, "EFFECT_TWINEEDLE": 2.0}


def _usable(a: Battler) -> list:
    return [m for m in a.moves if m != a.disabled] or ["MOVE_STRUGGLE"]


def _best_move(d, a: Battler, f: Battler) -> str:
    best, key = _usable(a)[0], (-1, -1.0)
    for m in _usable(a):
        rolls = calc.damage_rolls(d, a.view(), f.view(), m)
        acc = (d.moves[m]["acc"] or 100) / 100
        ko = acc if rolls[0] >= f.hp else 0.0
        k = (ko, calc.mean_damage(d, a.view(), f.view(), m) * EXPECTED_HITS.get(d.moves[m]["effect"], 1))
        if k > key:
            best, key = m, k
    return best


def _foe_move(d, f: Battler, a: Battler, rng) -> str:
    """The boss AI: heal when low, put the target to sleep or status it, set up when safe, else attack."""
    eff = {m: d.moves[m]["effect"] for m in _usable(f)}
    threat = _max_hit(d, a, f) / max(1, f.hp)
    for m, e in eff.items():
        if e in RECOVER and f.hp * 2 < f.max_hp and rng.random() < 0.6:
            return m
    if not a.status:
        for m, e in eff.items():
            if e in SLEEP and rng.random() < 0.6:
                return m
        for m, e in eff.items():
            if (e in PARA or e in TOXIC or e in BURN) and rng.random() < 0.4:
                return m
    for m, e in eff.items():
        if e in CONFUSE and not a.confused and rng.random() < 0.25:
            return m
        if e == "EFFECT_DISABLE" and a.last_move and not a.disabled and rng.random() < 0.3:
            return m
    for m, e in eff.items():
        if e in SETUP and threat < 0.4 and max(f.stages.get(k, 0) for k in SETUP[e]) < 2 and rng.random() < 0.6:
            return m
    dmg = [(calc.mean_damage(d, f.view(), a.view(), m) * EXPECTED_HITS.get(d.moves[m]["effect"], 1), m) for m in eff]
    dmg.sort(reverse=True)
    if dmg[0][0] <= 0 or rng.random() < 0.8:
        return dmg[0][1]
    return rng.choice(list(eff))


def _can_act(a: Battler, rng) -> bool:
    if a.flinched:
        a.flinched = False
        return False
    if a.status == "frz":
        if rng.random() < 0.2:
            a.status = ""
        else:
            return False
    if a.status == "slp":
        a.sleep -= 1
        if a.sleep > 0:
            return False
        a.status = ""
    if a.status == "par" and rng.random() < 0.25:
        return False
    if a.confused:
        a.confused -= 1
        if rng.random() < 0.5:  # hits itself (40-power typeless physical)
            a.hp = max(0, a.hp - max(1, (2 * a.mon["level"] // 5 + 2) * 40 * a.mon["stats"]["atk"]
                                     // max(1, a.mon["stats"]["defn"]) // 50 + 2))
            return False
    return True


SECONDARY = {"EFFECT_PARALYZE_HIT": "par", "EFFECT_BURN_HIT": "brn", "EFFECT_FREEZE_HIT": "frz",
             "EFFECT_POISON_HIT": "psn", "EFFECT_CONFUSE_HIT": "confuse", "EFFECT_FLINCH_HIT": "flinch",
             "EFFECT_FLINCH_MINIMIZE_HIT": "flinch", "EFFECT_SPEED_DOWN_HIT": {"spe": -1},
             "EFFECT_SPECIAL_DEFENSE_DOWN_HIT": {"spd": -1}, "EFFECT_SPECIAL_ATTACK_DOWN_HIT": {"spa": -1},
             "EFFECT_DEFENSE_DOWN_HIT": {"defn": -1}, "EFFECT_ATTACK_DOWN_HIT": {"atk": -1}}
IMMUNE_STATUS = {"par": ("ELECTRIC",), "brn": ("FIRE",), "frz": ("ICE",), "psn": ("POISON", "STEEL")}


def _status(f: Battler, st: str) -> None:
    if not f.status and not any(t in f.mon["types"] for t in IMMUNE_STATUS.get(st, ())):
        f.status = st


def hits(effect: str, rng) -> int:
    """Multi-hit moves: Gen 3 gives 2 or 3 hits 3/8 of the time each, 4 or 5 1/8 each."""
    if effect == "EFFECT_MULTI_HIT":
        return rng.choice((2, 2, 2, 3, 3, 3, 4, 5))
    if effect in ("EFFECT_DOUBLE_HIT", "EFFECT_TWINEEDLE"):
        return 2
    return 1


def _hit(d, a: Battler, f: Battler, move: str, rng, first: bool = False) -> None:
    mv = d.moves[move]
    if not _can_act(a, rng):
        return
    a.last_move = move
    if mv["acc"] and rng.random() * 100 >= mv["acc"]:
        return
    e = mv["effect"]
    types = f.mon["types"]
    if e in SLEEP and not f.status:
        f.status, f.sleep = "slp", rng.randint(2, 5)
    elif e in PARA and not f.status and not (mv["type"] == "ELECTRIC" and "GROUND" in types):
        _status(f, "par")
    elif e in TOXIC and not f.status and "POISON" not in types and "STEEL" not in types:
        f.status, f.toxic = "tox", 1
    elif e in BURN and not f.status and "FIRE" not in types:
        f.status = "brn"
    elif e in CONFUSE and not f.confused:
        f.confused = rng.randint(2, 5)
    elif e in RECOVER:
        a.hp = min(a.max_hp, a.hp + a.max_hp // 2)
    elif e in SETUP:
        a.boost(SETUP[e])
    elif e in LOWER:
        f.boost(LOWER[e])
    elif e == "EFFECT_DISABLE":
        if f.last_move and not f.disabled:
            f.disabled, f.disable_turns = f.last_move, rng.randint(2, 5)
    else:
        rolls = calc.damage_rolls(d, a.view(), f.view(), move)
        if not any(rolls):
            return
        for _ in range(hits(e, rng)):
            crit = rng.random() < 1 / 16
            f.hp = max(0, f.hp - rng.choice(calc.damage_rolls(d, a.view(), f.view(), move, crit)))
            _berry(f)
            if f.hp == 0:
                return
        sec = SECONDARY.get(e)
        if sec and rng.random() * 100 < (mv["chance"] or 0):
            if sec == "confuse":
                f.confused = f.confused or rng.randint(2, 5)
            elif sec == "flinch":
                f.flinched = first  # only works on a target that hasn't moved yet this turn
            elif isinstance(sec, dict):
                f.boost(sec)
            else:
                _status(f, sec)


def _berry(b: Battler):
    """Sitrus Berry (Gen 3: 30 HP once, at half HP or less)."""
    if b.hp and b.mon.get("item") == "ITEM_SITRUS_BERRY" and b.hp * 2 <= b.max_hp:
        b.hp = min(b.max_hp, b.hp + 30)
        b.mon["item"] = None


def _end_of_turn(b: Battler):
    if b.hp == 0:
        return
    if b.status == "brn":
        b.hp = max(0, b.hp - max(1, b.max_hp // 8))
    elif b.status == "tox":
        b.hp = max(0, b.hp - max(1, b.max_hp * b.toxic // 16))
        b.toxic += 1
    elif b.status == "psn":
        b.hp = max(0, b.hp - max(1, b.max_hp // 8))
    b.flinched = False
    if b.disabled:
        b.disable_turns -= 1
        if b.disable_turns <= 0:
            b.disabled = None
    if b.hp and b.mon.get("item") == "ITEM_LEFTOVERS":
        b.hp = min(b.max_hp, b.hp + max(1, b.max_hp // 16))
    _berry(b)


def _max_hit(d, a: Battler, f: Battler) -> int:
    return max(max(calc.damage_rolls(d, a.view(), f.view(), m)) for m in a.moves)


def _matchup(d, b: Battler, f: Battler) -> float:
    dealt = max(calc.mean_damage(d, b.view(), f.view(), m) for m in b.moves) / max(1, f.hp)
    taken = max(calc.mean_damage(d, f.view(), b.view(), m) for m in f.moves) / max(1, b.hp)
    return min(dealt, 2) * (1.25 if b.speed() > f.speed() else 1) - min(taken, 2)


def _enter(b: Battler, other: Battler) -> Battler:
    """A Pokemon comes in: its stages start fresh, and Intimidate lowers the other side's Attack."""
    b.stages, b.confused, b.disabled, b.flinched = {}, 0, None, False
    if b.mon.get("ability") == "ABILITY_INTIMIDATE" and other.hp:
        other.boost({"atk": -1})
    return b


ABSORB = {"FIRE": "ABILITY_FLASH_FIRE", "WATER": "ABILITY_WATER_ABSORB", "ELECTRIC": "ABILITY_VOLT_ABSORB"}


def _has_se(d, f: Battler, a: Battler) -> bool:
    return any(d.moves[m]["power"] > 1 and calc.effectiveness(d.moves[m]["type"], a.mon["types"], a.mon.get("ability", ""))
               > 1 for m in f.moves)


def _foe_switch(d, foe: Battler, bench, me: Battler, last, rng):
    """Gen 3's ShouldSwitch (battle_ai_switch_items.c), for one boss Pokemon after the player's
    last landed move `last`: to an absorbing ability, or to a Pokemon the move can't touch (1 in 2)
    or that resists it (1 in 3) and hits back super effectively. None: it stays in."""
    if not bench or not last or d.moves[last]["power"] <= 1:
        return None
    mtype = d.moves[last]["type"]
    se = _has_se(d, foe, me)
    absorb = ABSORB.get(mtype)
    if absorb and not (se and rng.random() < 2 / 3) and foe.mon.get("ability") != absorb:
        for b in bench:
            if b.mon.get("ability") == absorb and rng.random() < 0.5:
                return b
    if se or any(v > 0 for v in foe.stages.values()):
        return None
    for want, odds in ((0.0, 2), (0.5, 3)):
        for b in bench:
            eff = calc.effectiveness(mtype, b.mon["types"], b.mon.get("ability", ""))
            if (eff == 0 if want == 0 else 0 < eff < 1) and _has_se(d, b, me) and rng.randrange(odds) == 0:
                return b
    return None


def _replacement(d, bench, me: Battler) -> Battler:
    """Gen 3's GetMostSuitableMonToSwitchInto: the best types against the player's Pokemon that
    also has a super-effective move; failing that, the one that does the most damage."""
    def type_score(b):
        m = 1.0
        for t in dict.fromkeys(b.mon["types"]):
            m *= calc.effectiveness(t, me.mon["types"])
        return m
    for b in sorted(bench, key=type_score, reverse=True):
        if _has_se(d, b, me):
            return b
    return max(bench, key=lambda b: max(calc.mean_damage(d, b.view(), me.view(), m) for m in b.moves))


def fight(d, team, foes, items, rng, max_turns=300):
    items = list(items)
    foe = foes[0]
    last = None  # the player's last move to land on the boss's current Pokemon
    me = max((b for b in team), key=lambda b: _matchup(d, b, foe))
    _enter(me, foe)
    _enter(foe, me)
    turns = 0
    new_foe = True
    while turns < max_turns:
        turns += 1
        alive = [b for b in team if b.hp > 0]
        if not alive:
            return False, [b.hp == 0 for b in team]
        # switching
        switched = False
        if new_foe or me.hp == 0:
            best = max(alive, key=lambda b: _matchup(d, b, foe))
            if me.hp == 0:
                me = _enter(best, foe)  # a fainted Pokemon's replacement comes in for free
            elif best is not me and _matchup(d, best, foe) > _matchup(d, me, foe) + 0.5 \
                    and _max_hit(d, foe, best) < best.hp * 0.6:
                me, switched = _enter(best, foe), True
            new_foe = False
        elif not switched:
            danger = _max_hit(d, foe, me) >= me.hp
            my = _best_move(d, me, foe)
            ko_first = me.speed() > foe.speed() and min(calc.damage_rolls(d, me.view(), foe.view(), my)) >= foe.hp
            if danger and not ko_first:
                others = [b for b in alive if b is not me and _max_hit(d, foe, b) < b.hp * 0.6]
                if others:
                    best = max(others, key=lambda b: _matchup(d, b, foe))
                    if _matchup(d, best, foe) > _matchup(d, me, foe):
                        me, switched = _enter(best, foe), True
        # the boss's turn: switch (Gen 3's rules), heal when low, else attack
        bench = [f for f in foes if f.hp > 0 and f is not foe]
        incoming = None if switched else _foe_switch(d, foe, bench, me, last, rng)
        if incoming is not None:
            foe, last = _enter(incoming, me), None
            new_foe = True
            my_move = _best_move(d, me, foe)
            _hit(d, me, foe, my_move, rng)  # the switch takes the boss's turn: the player hits the new one
            last = my_move
            _end_of_turn(me)
            _end_of_turn(foe)
            if foe.hp == 0:
                bench = [f for f in foes if f.hp > 0]
                if not bench:
                    return True, [b.hp == 0 for b in team]
                foe, last = _enter(_replacement(d, bench, me), me), None
            continue
        heal = None
        if foe.hp * 4 < foe.max_hp and items and rng.random() < 0.5:
            heal = items.pop(0)
        foe_move = _foe_move(d, foe, me, rng)
        if switched:
            if heal:
                foe.hp = min(foe.max_hp, foe.hp + HEALS.get(heal, 20))
            else:
                _hit(d, foe, me, foe_move, rng)
            continue
        my_move = _best_move(d, me, foe)
        order = [(me, foe, my_move), (foe, me, foe_move)]
        pm, pf = d.moves[my_move]["priority"], d.moves[foe_move]["priority"]
        if (pf, foe.speed(), rng.random()) > (pm, me.speed(), rng.random()):
            order.reverse()
        for k, (a, t, m) in enumerate(order):
            if a.hp == 0 or t.hp == 0:
                continue
            if a is foe and heal:
                foe.hp = min(foe.max_hp, foe.hp + HEALS.get(heal, 20))
                continue
            _hit(d, a, t, m, rng, first=k == 0)
            if a is me:
                last = m
        _end_of_turn(me)
        _end_of_turn(foe)
        if foe.hp == 0:
            bench = [f for f in foes if f.hp > 0]
            if not bench:
                return True, [b.hp == 0 for b in team]
            foe, last = _enter(_replacement(d, bench, me), me), None
            new_foe = True
    return False, [b.hp == 0 for b in team]
