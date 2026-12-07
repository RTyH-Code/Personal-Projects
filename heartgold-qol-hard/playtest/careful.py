"""A careful Nuzlocke player's turn, worked out with calc.py (STORY_CALC=1).

A good Nuzlocke player has read the boss's team and runs the numbers before each turn: can this Pokemon be knocked
out this turn, what does each of the boss's moves do to it and to each Pokemon on the bench, and what do its own
moves do back. This module makes those choices from the battle's own data, the same numbers the game will use:

    turn(data, me, foe, bench, state, field) -> dict(action="fight", slot=k) | dict(action="switch", slot=k)
                                                  | dict(action="heal") | dict(action="cure")
    replace(data, foe, bench, field) -> index into bench of who to send in after a faint

me and foe: calc.read_battler dicts of the two Pokemon out; bench: calc.read_party dicts of the player's others
still standing, each with its party-screen slot. field: dict(weather=, mine=side bits, theirs=side bits).

The heart of it is the damage race, as a player works it out: how many hits does each side need to knock the
other out, and who moves first. A Pokemon that wins the race stays in; one that loses it gives way to one that
wins it, if one does even after taking the foe's hit as it comes in. RISK sets how the foe's hits are counted:
"crit" a critical hit on the top roll every time, the worst that can happen; "roll" the top roll without one, as
most players count. The player's own hits are counted on the lowest roll, without a critical hit. A foe with a
sleep or confusion move costs the race turns (SLEEP_TURNS, CONFUSE_TURNS) unless it can't land.

1. A sure knock-out first: if one of its moves knocks the foe out on any roll before the foe moves, use it.
2. Losing the race:
   a. switch to the bench Pokemon that best wins the race after taking the foe's hit coming in;
   b. else, if the foe can't knock it out this turn, put the foe to sleep or paralyse it (if it is faster) with
      one of its own moves, when that turns the race (at most STATUS_TRIES times a foe);
   c. else, if the foe can knock it out this turn, heal when a potion puts it out of reach and it then wins the
      race;
   d. else fight on: it falls either way, and taking the hit spares the bench.
   e. a recovery move (Roost, Recover, Synthesis...) of its own, the same way as a potion: when the healed HP puts
      it out of the foe's reach this turn and it then wins the race (recover).
2f. A set-up move of its own (Swords Dance, Calm Mind, Dragon Dance...), the same way as an X item: when the foe
   needs three hits or more to knock it out and the raised stats turn the race or win it by two turns more (setup).
3. A status that costs it turns (asleep, frozen, badly poisoned, or a physical attacker burned): cure, if the foe
   can't knock it out this turn and a cure is left.
4. Fight with the move most likely to knock the foe out, then the one doing the most damage on average.

At most MAX_SWITCHES a battle, never two turns running, and never back to the Pokemon just switched out.

Held items and the field, in the race and in the choices:
- what each side gets back or loses at the end of each turn (residual): Leftovers, Black Sludge, Shell Bell, Poison
  Heal, Rain Dish, Ice Body and Dry Skin, and the chip of burn, poison, sandstorm, hail, Life Orb and Black Sludge on
  a Pokemon not a Poison type. hits_to_ko counts it between hits, so a foe on Leftovers takes a hit more;
- a Choice item locks the Pokemon into the first move it uses until it switches out (state["choice_lock"]): its
  choices are then that move or a switch, and a Choice holder never opens with a status, set-up or field move;
- two-turn moves (Solar Beam, Sky Attack...) take two turns unless the Pokemon holds a Power Herb (once) or, for
  Solar Beam and Solar Blade, the sun is out (charges);
- accuracy with the Wide Lens, the Zoom Lens (moving last), Compound Eyes, Hustle, accuracy and evasion stages, and
  Thunder and Hurricane in rain, Blizzard in hail (accuracy);
- 2g. Reflect, Light Screen and Aurora Veil (screen), and Sunny Day, Rain Dance, Sandstorm and Hail (weather_move),
  as set-up moves: when the foe needs three hits or more, the screen or weather turns the race or wins it by two
  turns more, and the race ends before it runs out (5 turns, 8 with Light Clay or the weather's rock);
- Shell Smash as a set-up move, its Defense drops undone by a White Herb;
- a status its ability thrives on (Guts, Quick Feet, Marvel Scale, Poison Heal, from a Flame or Toxic Orb) is not
  cured.
A pinch berry (Salac, Liechi, Petaya, Ganlon, Apicot) and a Scope Lens need nothing here: the raised stage is read
from the battle once the berry is eaten, and calc.crit_chance counts the Scope Lens.
"""
import os

import calc

RISK = os.environ.get("STORY_CALC_RISK", "crit")
SAFE = float(os.environ.get("STORY_CALC_SAFE", "0.75"))     # a switch-in takes at most this share of its HP
MAX_SWITCHES = int(os.environ.get("STORY_CALC_SWITCHES", "8"))
SLEEP_TURNS, CONFUSE_TURNS = 2, 1
SLEEP_MOVES = {"HYPNOSIS", "SLEEP_POWDER", "SPORE", "SING", "LOVELY_KISS", "GRASS_WHISTLE", "DARK_VOID", "YAWN"}
CONFUSE_MOVES = {"CONFUSE_RAY", "SUPERSONIC", "SWAGGER", "SWEET_KISS", "FLATTER", "TEETER_DANCE"}
POWDER = {"SLEEP_POWDER", "SPORE", "STUN_SPORE", "POISON_POWDER"}
PARALYZE_MOVES = {"THUNDER_WAVE", "STUN_SPORE", "GLARE", "NUZZLE"}
STATUS_TRIES = 2              # a status move tried at most this often on one foe (it can miss)
HEAL = {"POTION": 20, "SUPER_POTION": 60, "HYPER_POTION": 120, "MAX_POTION": 9999, "FULL_RESTORE": 9999}
CHOICE = {"CHOICE_BAND", "CHOICE_SPECS", "CHOICE_SCARF"}
TWO_TURN = {"SOLAR_BEAM", "SOLAR_BLADE", "SKY_ATTACK", "SKULL_BASH", "RAZOR_WIND", "FLY", "DIG", "DIVE", "BOUNCE",
            "SHADOW_FORCE", "PHANTOM_FORCE", "FREEZE_SHOCK", "ICE_BURN", "METEOR_BEAM", "ELECTRO_SHOT", "GEOMANCY"}
SCREENS = {"REFLECT": calc.SIDE_REFLECT, "LIGHT_SCREEN": calc.SIDE_LIGHT_SCREEN, "AURORA_VEIL": calc.SIDE_AURORA_VEIL}
WEATHER_MOVES = {"SUNNY_DAY": (calc.SUN, "HEAT_ROCK"), "RAIN_DANCE": (calc.RAIN, "DAMP_ROCK"),
                 "SANDSTORM": (calc.SAND, "SMOOTH_ROCK"), "HAIL": (calc.HAIL, "ICY_ROCK")}
FIELD_TURNS, FIELD_TURNS_ITEM = 5, 8
FIELD_PER_BATTLE = 2          # screens and weather set by the player in one battle, at most each
STATUS_LOVERS = {"GUTS", "QUICK_FEET", "MARVEL_SCALE", "POISON_HEAL", "TOXIC_BOOST", "FLARE_BOOST"}
SAND_PROOF = {"SAND_VEIL", "SAND_RUSH", "SAND_FORCE", "OVERCOAT", "MAGIC_GUARD"}
HAIL_PROOF = {"SNOW_CLOAK", "ICE_BODY", "SLUSH_RUSH", "OVERCOAT", "MAGIC_GUARD"}


def charges(data, me, move, weather=0):
    """Whether this move spends a turn charging before it hits (a two-turn move, without a Power Herb, or Solar Beam
    out of the sun)."""
    if move not in TWO_TURN or me.get("item") == "POWER_HERB":
        return False
    return not (move in ("SOLAR_BEAM", "SOLAR_BLADE") and weather & calc.SUN)


def accuracy(data, me, foe, move, field):
    """The chance in 100 the move lands, or None for one that never misses."""
    acc = data.moves[move]["accuracy"]
    weather = field.get("weather", 0)
    if not acc or me.get("ability") == "NO_GUARD" or foe.get("ability") == "NO_GUARD":
        return None
    if move in ("THUNDER", "HURRICANE") and weather & calc.RAIN or move == "BLIZZARD" and weather & (calc.HAIL | calc.SNOW):
        return None
    if move in ("THUNDER", "HURRICANE") and weather & calc.SUN:
        acc = 50
    stage = max(-6, min(6, me.get("stages", {}).get("acc", 0) - foe.get("stages", {}).get("eva", 0)))
    acc = acc * (3 + stage) / 3.0 if stage >= 0 else acc * 3.0 / (3 - stage)
    if me.get("ability") == "COMPOUND_EYES":
        acc *= 1.3
    if me.get("ability") == "HUSTLE" and data.moves[move]["split"] == "PHYSICAL":
        acc *= 0.8
    if me.get("item") == "WIDE_LENS":
        acc *= 1.1
    if me.get("item") == "ZOOM_LENS" and not first(data, me, foe, move, weather):
        acc *= 1.2
    return min(100.0, acc)


def residual(data, mon, field, dealt=0, attacking=True):
    """The HP mon gets back (positive) or loses (negative) at the end of each turn: its item, ability, status and the
    weather. dealt: the damage it does in a turn (Shell Bell); attacking: it hits this turn (Life Orb)."""
    mx, ab, item = mon["max_hp"], mon.get("ability"), mon.get("item")
    status, types, weather = mon.get("status", 0), mon.get("types", ()), field.get("weather", 0)
    out = 0
    if item == "LEFTOVERS" or item == "BLACK_SLUDGE" and "POISON" in types:
        out += mx // 16
    if item == "SHELL_BELL" and dealt:
        out += dealt // 8
    if ab == "RAIN_DISH" and weather & calc.RAIN or ab == "ICE_BODY" and weather & (calc.HAIL | calc.SNOW):
        out += mx // 16
    if ab == "DRY_SKIN" and weather & calc.RAIN:
        out += mx // 8
    if status & calc.STATUS_POISON_ALL and ab == "POISON_HEAL":
        out += mx // 8
    if ab == "MAGIC_GUARD":
        return out
    if status & calc.STATUS_POISON_ALL and ab != "POISON_HEAL":
        toxic = (status >> 8) & 0xF
        out -= max(1, mx * toxic // 16) if status & 0x80 else mx // 8
    elif status & calc.STATUS_BURN:
        out -= mx // 16
    if item == "BLACK_SLUDGE" and "POISON" not in types:
        out -= mx // 8
    if item == "LIFE_ORB" and attacking:
        out -= mx // 10
    if weather & calc.SAND and not {"ROCK", "GROUND", "STEEL"} & set(types) and ab not in SAND_PROOF \
            and item != "SAFETY_GOGGLES":
        out -= mx // 16
    if weather & calc.HAIL and "ICE" not in types and ab not in HAIL_PROOF and item != "SAFETY_GOGGLES":
        out -= mx // 16
    if ab == "DRY_SKIN" and weather & calc.SUN:
        out -= mx // 8
    return out



def damaging(data, move):
    mv = data.moves.get(move)
    return bool(mv) and mv["split"] != "STATUS"


def speed(data, mon, weather=0):
    """Effective speed (calc.eff_speed)."""
    return calc.eff_speed(mon, weather)


def first(data, me, foe, move, weather=0):
    """Whether me moves before foe when me uses move and foe uses its fastest-acting damaging move."""
    mine = data.moves[move]["priority"]
    theirs = max([data.moves[m]["priority"] for m in foe["moves"] if m and damaging(data, m)] or [0])
    if mine != theirs:
        return mine > theirs
    return speed(data, me, weather) > speed(data, foe, weather)


def threat(data, foe, target, field, side):
    """The most the foe's damaging moves can do to target in one turn, by RISK. Behind a screen that halves the
    move, the top roll without a critical hit (a critical hit ignores the screen: a player who sets one takes that
    one-in-24 chance)."""
    f = dict(weather=field.get("weather", 0), side=side)
    if speed(data, foe, field.get("weather", 0)) < speed(data, target, field.get("weather", 0)):
        foe = dict(foe, last=True)            # Payback and the like at twice the power
    out = 0
    for m in foe["moves"]:
        if not m or not damaging(data, m):
            continue
        phys = data.moves[m]["split"] == "PHYSICAL"
        screened = side & (calc.SIDE_AURORA_VEIL | (calc.SIDE_REFLECT if phys else calc.SIDE_LIGHT_SCREEN))
        if RISK == "crit" and not screened:
            out = max(out, calc.worst(data, foe, target, m, field=f))
        else:
            lo, hi = calc.hits(data, m, foe.get("ability"))
            out = max(out, calc.rolls(data, foe, target, m, field=f)[0] * hi)
    return out


def survives_one(mon):
    """Sturdy or a Focus Sash at full HP: no single hit knocks it out."""
    return mon["hp"] == mon["max_hp"] and (mon.get("ability") == "STURDY" or mon.get("item") == "FOCUS_SASH")


def ko_chance(data, me, foe, move, field):
    """The chance this move knocks the foe out this turn: rolls and critical hits, times accuracy."""
    f = dict(weather=field.get("weather", 0), side=field.get("theirs", 0))
    lo, hi = calc.hits(data, move, me.get("ability"))
    plain = calc.rolls(data, me, foe, move, field=f)
    crit = calc.rolls(data, me, foe, move, crit=True, field=f)
    if survives_one(foe) and hi == 1 or charges(data, me, move, field.get("weather", 0)):
        return 0.0
    n = lo if lo == hi else 3
    c = calc.crit_chance(data, me, move)
    p = (1 - c) * sum(x * n >= foe["hp"] for x in plain) / 16.0 + c * sum(x * n >= foe["hp"] for x in crit) / 16.0
    acc = accuracy(data, me, foe, move, field)
    return p * (acc / 100.0 if acc else 1.0)


def sure_ko(data, me, foe, move, field):
    """Knocks the foe out on its lowest roll, without a critical hit, and never misses."""
    f = dict(weather=field.get("weather", 0), side=field.get("theirs", 0))
    lo, hi = calc.hits(data, move, me.get("ability"))
    if survives_one(foe) and hi == 1 or charges(data, me, move, field.get("weather", 0)):
        return False
    acc = accuracy(data, me, foe, move, field)
    return calc.rolls(data, me, foe, move, field=f)[-1] * lo >= foe["hp"] and (not acc or acc >= 100)


def best_move(data, me, foe, field):
    """(slot, move) most likely to knock the foe out, then the most damage on average; None if no move can hurt."""
    f = dict(weather=field.get("weather", 0), side=field.get("theirs", 0))
    options = []
    for k, m in enumerate(me["moves"]):
        if not m or not damaging(data, m) or (me.get("pp") and me["pp"][k] == 0):
            continue
        ko = ko_chance(data, me, foe, m, field)
        avg = calc.expected(data, me, foe, m, field=f)
        if charges(data, me, m, field.get("weather", 0)):
            avg /= 2.0                        # a hit every other turn
        acc = accuracy(data, me, foe, m, field)
        options.append(((ko, avg * (acc / 100.0 if acc else 1.0)), k, m))
    if not options or max(o[0][1] for o in options) <= 0:
        return None
    _, k, m = max(options)
    return k, m


def hits_to_ko(dmg, hp, regen=0, cap=None):
    """How many hits of dmg knock out hp (99 for none), with regen HP back (or lost, if negative) at the end of
    each turn in between, up to cap."""
    if not regen:
        return 99 if dmg <= 0 else -(-hp // dmg)
    for k in range(1, 99):
        hp -= dmg
        if hp <= 0:
            return k
        hp = min(cap or hp + regen, hp + regen)
        if hp <= 0:
            return k
    return 99


def lost_turns(data, foe, target):
    """Turns the foe's sleep and confusion moves are likely to cost target."""
    if target.get("status", 0):
        sleepable = False                     # already has a status: no sleep on top of it
    else:
        sleepable = target.get("ability") not in ("INSOMNIA", "VITAL_SPIRIT", "SWEET_VEIL", "COMATOSE")
    lost = 0
    for m in foe["moves"]:
        if m in SLEEP_MOVES and sleepable and not (m in POWDER and ("GRASS" in target["types"]
                                                                    or target.get("ability") == "OVERCOAT")):
            lost = max(lost, SLEEP_TURNS)
        elif m in CONFUSE_MOVES and target.get("ability") != "OWN_TEMPO":
            lost = max(lost, CONFUSE_TURNS)
    if target.get("status", 0) & calc.STATUS_SLEEP:
        lost = max(lost, target["status"] & calc.STATUS_SLEEP)      # turns of sleep left
    return lost


def race(data, mon, foe, field, hp=None, incoming=False):
    """(wins, margin) for mon against foe from hp: wins if it knocks the foe out before the foe knocks it out.
    incoming: mon has just come in and took the foe's hit this turn already (hp is after it)."""
    return race_turns(data, mon, foe, field, hp, incoming)[:2]


def race_turns(data, mon, foe, field, hp=None, incoming=False):
    """(wins, margin, turns it needs to knock the foe out), as race."""
    hp = mon["hp"] if hp is None else hp
    if hp <= 0:
        return False, -99, 99
    pick = best_move(data, mon, foe, field)
    if not pick:
        return False, -99, 99
    f = dict(weather=field.get("weather", 0), side=field.get("theirs", 0))
    lo, hi = calc.hits(data, pick[1], mon.get("ability"))
    mine = calc.rolls(data, mon, foe, pick[1], field=f)[-1] * lo
    acc = accuracy(data, mon, foe, pick[1], field)
    n_me = hits_to_ko(mine, foe["hp"] + (1 if survives_one(foe) and hi == 1 and mine >= foe["hp"] else 0),
                      residual(data, foe, field, attacking=True), foe["max_hp"])
    if acc and acc < 100:
        n_me = int(-(-n_me * 100 // acc))     # misses, on average
    weather = field.get("weather", 0)
    if charges(data, mon, pick[1], weather):
        n_me *= 2
    elif pick[1] in TWO_TURN and mon.get("item") == "POWER_HERB" and not (pick[1] in ("SOLAR_BEAM", "SOLAR_BLADE")
                                                                         and weather & calc.SUN):
        n_me = 2 * n_me - 1                   # the herb is spent on the first
    n_me += lost_turns(data, foe, mon)
    n_foe = hits_to_ko(threat(data, foe, dict(mon, hp=hp), field, field.get("mine", 0)), hp,
                       residual(data, dict(mon, hp=hp), field, dealt=mine), mon["max_hp"])
    if foe.get("status", 0) & calc.STATUS_SLEEP:
        n_foe += foe["status"] & calc.STATUS_SLEEP              # it sleeps through these turns
    if survives_one(dict(mon, hp=hp)) and n_foe == 1:
        n_foe = 2
    fast = first(data, mon, foe, pick[1], field.get("weather", 0))
    wins = n_me <= n_foe if fast else n_me < n_foe
    return wins, n_foe - n_me + (1 if fast else 0), n_me


def status_move(data, me, foe, field, wins):
    """(slot, move, why) of a sleep or paralysis move worth a turn, else None. Sleep when the foe has no status
    and can be put to sleep; paralysis when the foe is faster and would no longer be. Either only if the race
    then turns in our favour (or sleep is the only way to stop a race we're losing)."""
    if foe.get("status", 0) or field.get("theirs", 0) & 0x8 or me.get("item") in CHOICE:   # a status, Safeguard
        return None
    best = None
    for k, m in enumerate(me["moves"]):
        if not m or (me.get("pp") and me["pp"][k] == 0):
            continue
        mv = data.moves.get(m)
        acc = (mv or {}).get("accuracy") or 100
        if m in POWDER and ("GRASS" in foe["types"] or foe.get("ability") == "OVERCOAT" or foe.get("item") == "SAFETY_GOGGLES"):
            continue
        if m in SLEEP_MOVES and m != "YAWN":
            if foe.get("ability") in ("INSOMNIA", "VITAL_SPIRIT", "SWEET_VEIL", "COMATOSE") \
                    or foe.get("item") in ("CHESTO_BERRY", "LUM_BERRY"):
                continue
            if acc < 75 and wins:
                continue
            if not race(data, me, dict(foe, status=SLEEP_TURNS + 1), field)[0]:
                continue
            cand = (2, acc, k, m, "put %s to sleep" % foe["species"])
        elif m in PARALYZE_MOVES:
            if "ELECTRIC" in foe["types"] or foe.get("ability") in ("LIMBER", "COMATOSE") \
                    or foe.get("item") in ("CHERI_BERRY", "LUM_BERRY") \
                    or m == "THUNDER_WAVE" and "GROUND" in foe["types"] or m == "GLARE" and "GHOST" in foe["types"]:
                continue
            weather = field.get("weather", 0)
            if speed(data, me, weather) >= speed(data, foe, weather):
                continue                                                 # already faster
            slowed = dict(foe, status=calc.STATUS_PARALYSIS)
            if speed(data, me, weather) <= speed(data, slowed, weather) or not race(data, me, slowed, field)[0]:
                continue
            cand = (1, acc, k, m, "paralyse %s to outspeed it" % foe["species"])
        else:
            continue
        best = max(best, cand) if best else cand
    return best and (best[2], best[3], best[4])


def turn(data, me, foe, bench, state, field):
    """The turn, with a Choice item's lock: once a Choice holder has used a move, that move or a switch."""
    locks = state.setdefault("choice_lock", {})
    key = me["species"]
    lock = locks.get(key) if me.get("item") in CHOICE else None
    view = me
    if lock is not None and me["moves"][lock] and not (me.get("pp") and me["pp"][lock] == 0):
        view = dict(me, moves=[m if k == lock else None for k, m in enumerate(me["moves"])])
    plan = _turn(data, view, foe, bench, state, field)
    if view is not me and plan["action"] == "fight" and plan.get("slot") is None:
        plan = dict(plan, slot=lock, why="the only move it has, locked by the %s" % me["item"].replace("_", " ").title())
    if plan["action"] == "switch":
        locks.pop(key, None)
    elif plan["action"] == "fight" and plan.get("slot") is not None and me.get("item") in CHOICE:
        locks[key] = plan["slot"]
        if lock is not None and "locked" not in plan["why"]:
            plan["why"] += " (locked by the %s)" % me["item"].replace("_", " ").title()
    return plan


def _turn(data, me, foe, bench, state, field):
    weather = field.get("weather", 0)
    moves = [(k, m) for k, m in enumerate(me["moves"]) if m and damaging(data, m)
             and not (me.get("pp") and me["pp"][k] == 0)]
    # 1. a sure knock-out before the foe moves
    sure = [(k, m) for k, m in moves if sure_ko(data, me, foe, m, field) and first(data, me, foe, m, weather)]
    if sure:
        k, m = max(sure, key=lambda km: (data.moves[km[1]]["accuracy"] or 101, data.moves[km[1]]["priority"]))
        return dict(action="fight", slot=k, why="sure KO with %s" % m)
    pick = best_move(data, me, foe, field)
    hit = threat(data, foe, me, field, field.get("mine", 0))
    outsped_ko = pick and first(data, me, foe, pick[1], weather) and ko_chance(data, me, foe, pick[1], field) >= 0.99
    danger = hit >= me["hp"] and not survives_one(me) and not outsped_ko       # can fall this turn
    wins, margin = race(data, me, foe, field)
    switches = state.setdefault("switches", 0)
    if not wins:
        # a. the bench Pokemon that best wins the race, after the foe's hit as it comes in
        safe = []
        for i, b in enumerate(bench):
            if b["hp"] <= 0 or b.get("slot") == state.get("left"):
                continue
            taken = threat(data, foe, b, field, field.get("mine", 0))
            if taken >= SAFE * b["hp"]:
                continue
            ok, m = race(data, b, foe, field, hp=b["hp"] - taken, incoming=True)
            if ok:
                safe.append(((m, -taken / max(b["hp"], 1)), i))
        if safe and switches < MAX_SWITCHES and state.get("last") != "switch":
            state["switches"] = switches + 1
            state["last"] = "switch"
            state["left"] = me.get("slot", 0)
            i = max(safe)[1]
            return dict(action="switch", slot=bench[i]["slot"], index=i,
                        why="%s loses the race (foe's hit %d, HP %d); %s wins it" % (me["species"], hit, me["hp"],
                                                                                      bench[i]["species"]))
        # b. a sleep or paralysis move that turns the race, when the foe can't knock it out this turn
        tries = state.setdefault("status_tries", {})
        key = (foe["species"], foe.get("level"))
        if not danger and tries.get(key, 0) < STATUS_TRIES and not foe.get("status", 0):
            s = status_move(data, me, foe, field, wins)
            if s:
                tries[key] = tries.get(key, 0) + 1
                state["last"] = "fight"
                return dict(action="fight", slot=s[0], why=s[2] + " with " + s[1])
        # c. a potion that puts it out of reach
        potion = state.get("potion")
        heals = state.setdefault("heals", {})
        if danger and potion and state.get("items", 0) > 0 and heals.get(me["species"], 0) < 2:
            after = min(me["max_hp"], me["hp"] + HEAL.get(potion, 0))
            if hit < after and race(data, me, foe, field, hp=after - hit)[0] and state.get("last") != "heal":
                heals[me["species"]] = heals.get(me["species"], 0) + 1
                state["items"] -= 1
                state["last"] = "heal"
                return dict(action="heal", why="%d would knock out %s; healed to %d" % (hit, me["species"], after))
        # e. a recovery move of its own, as a potion
        rec = recover(data, me, foe, field, state, hit, danger)
        if rec:
            return rec
    # 2f. a set-up move of its own, as an X item: a turn spent raising its stats, when that turns or shortens the race
    up = setup(data, me, foe, field, state, pick, hit, wins, margin)
    if up:
        return up
    # 2g. a screen or a weather of its own, the same way
    up = screen(data, me, foe, field, state, pick, hit, wins, margin) or \
        weather_move(data, me, foe, field, state, pick, hit, wins, margin)
    if up:
        return up
    # 2e. an X item (STORY_CALC_X): a turn spent raising the stat that turns or shortens the race, when the foe needs
    # three hits or more to knock it out, so the turn spent can't cost it
    boost = x_item(data, me, foe, field, state, pick, hit, wins, margin)
    if boost:
        return boost
    # 3. a status worth a turn, when not in danger
    status = me.get("status", 0)
    hurts = status & calc.STATUS_SLEEP and (status & calc.STATUS_SLEEP) > 1 or status & calc.STATUS_FREEZE \
        or status & 0x80 or status & calc.STATUS_BURN and me["stats"]["atk"] > me["stats"]["spa"]
    if me.get("ability") in STATUS_LOVERS and not status & (calc.STATUS_SLEEP | calc.STATUS_FREEZE):
        hurts = False                                    # Guts, Poison Heal and the like: the status is the point
    cures = state.setdefault("cures", {})
    if hurts and not danger and state.get("cure") is not None and cures.get(me["species"], 0) < 2 \
            and state.get("last") != "cure":
        cures[me["species"]] = cures.get(me["species"], 0) + 1
        state["last"] = "cure"
        return dict(action="cure", why="status %#x" % status)
    state["last"] = "fight"
    if pick:
        return dict(action="fight", slot=pick[0], why="%s (%s)" % (pick[1], "wins the race" if wins else
                                                                    "can fall this turn" if danger else "loses the race"))
    return dict(action="fight", slot=None, why="no damaging move")


X_STAT = {"X_ATTACK": "atk", "X_SP_ATK": "spa", "X_SPEED": "spe"}
X_MAX_STAGE = 2               # no X item past +2 in that stat
X_PER_MON = 2                 # X items used on one Pokemon in a battle, at most


def x_item(data, me, foe, field, state, pick, hit, wins, margin):
    """An X item for me, as dict(action="x_item", kind=...), or None. state["x_items"] holds the kinds left in
    the bag, in the order the bag shows them, with their counts. Only when the foe needs at least three hits to
    knock me out (a crit on the top roll counted), and the raised stat either turns a lost race into a won one or
    wins it by two turns more."""
    left = state.get("x_items") or {}
    if os.environ.get("STORY_CALC_X_FORCE") and not state.get("x_used") and pick:   # a check of the bag's menus
        kind = next((k for k in X_STAT if left.get(k, 0) > 0), None)
        if kind:
            left[kind] -= 1
            state["x_used"] = {me["species"]: 1}
            state["last"] = "x_item"
            return dict(action="x_item", kind=kind, why="forced (STORY_CALC_X_FORCE)")
    if not pick or hit * 2 >= me["hp"]:
        return None
    used = state.setdefault("x_used", {})
    if used.get(me["species"], 0) >= X_PER_MON or state.get("last") == "x_item":
        return None
    phys = data.moves[pick[1]]["split"] == "PHYSICAL"
    best = None
    for kind, stat in X_STAT.items():
        if left.get(kind, 0) <= 0 or kind == "X_ATTACK" and not phys or kind == "X_SP_ATK" and phys:
            continue
        stages = dict(me.get("stages", {}))
        if stages.get(stat, 0) >= X_MAX_STAGE:
            continue
        stages[stat] = stages.get(stat, 0) + 1
        ok, m = race(data, dict(me, stages=stages), foe, field, hp=me["hp"] - hit)
        if ok and (not wins or m >= margin + 2) and (best is None or m > best[0]):
            best = (m, kind)
    if not best:
        return None
    kind = best[1]
    left[kind] -= 1
    used[me["species"]] = used.get(me["species"], 0) + 1
    state["last"] = "x_item"
    return dict(action="x_item", kind=kind, why="%s: the race %s -> won by %d" % (
        kind, "won by %d" % margin if wins else "lost", best[0]))


# set-up moves: the stages each raises (Curse: a Pokemon that isn't a Ghost type). Growth raises both attacks
SETUP = {"SWORDS_DANCE": {"atk": 2}, "NASTY_PLOT": {"spa": 2}, "CALM_MIND": {"spa": 1, "spd": 1},
         "BULK_UP": {"atk": 1, "def": 1}, "DRAGON_DANCE": {"atk": 1, "spe": 1}, "AGILITY": {"spe": 2},
         "ROCK_POLISH": {"spe": 2}, "CURSE": {"atk": 1, "def": 1, "spe": -1}, "QUIVER_DANCE": {"spa": 1, "spd": 1, "spe": 1},
         "SHIFT_GEAR": {"atk": 1, "spe": 2}, "COIL": {"atk": 1, "def": 1}, "HONE_CLAWS": {"atk": 1},
         "WORK_UP": {"atk": 1, "spa": 1}, "GROWTH": {"atk": 1, "spa": 1}, "IRON_DEFENSE": {"def": 2},
         "ACID_ARMOR": {"def": 2}, "BARRIER": {"def": 2}, "AMNESIA": {"spd": 2}, "COSMIC_POWER": {"def": 1, "spd": 1},
         "DEFEND_ORDER": {"def": 1, "spd": 1}, "HOWL": {"atk": 1}, "MEDITATE": {"atk": 1}, "SHARPEN": {"atk": 1},
         "TAIL_GLOW": {"spa": 3}, "BELLY_DRUM": None,
         "SHELL_SMASH": {"atk": 2, "spa": 2, "spe": 2, "def": -1, "spd": -1}}
SETUP_MAX_STAGE = 4           # no set-up past +4 in the stat it is for
SETUP_PER_MON = 3             # set-up moves used by one Pokemon in a battle, at most
# recovery moves: half its HP (in sun, Synthesis, Moonlight and Morning Sun heal two thirds, in other weather a quarter)
RECOVER = {"ROOST", "RECOVER", "SLACK_OFF", "SOFT_BOILED", "MILK_DRINK", "HEAL_ORDER", "SYNTHESIS", "MOONLIGHT",
           "MORNING_SUN", "SHORE_UP"}
RECOVER_PER_MON = 3


def own_moves(me, names):
    """[(slot, move)] of me's moves in names with PP left."""
    return [(k, m) for k, m in enumerate(me["moves"]) if m in names and not (me.get("pp") and me["pp"][k] == 0)]


def setup(data, me, foe, field, state, pick, hit, wins, margin):
    """A set-up move of me's own, as dict(action="fight", slot=k), or None: as for an X item (x_item), only when the
    foe needs at least three hits to knock me out, and the raised stats either turn a lost race into a won one or win
    it by two turns more."""
    if not pick or hit * 2 >= me["hp"] or state.get("last") == "setup" or me.get("item") in CHOICE:
        return None
    used = state.setdefault("setups", {})
    if used.get(me["species"], 0) >= SETUP_PER_MON:
        return None
    phys = data.moves[pick[1]]["split"] == "PHYSICAL"
    best = None
    for k, m in own_moves(me, SETUP):
        raise_ = SETUP[m]
        if not raise_ or m == "CURSE" and "GHOST" in me.get("types", ()):
            continue
        if m == "SHELL_SMASH" and me.get("item") == "WHITE_HERB":
            raise_ = {s: v for s, v in raise_.items() if v > 0}       # the herb undoes the drops
        if ("atk" in raise_ and "spa" not in raise_ and not phys) or ("spa" in raise_ and "atk" not in raise_ and phys):
            continue
        stages = dict(me.get("stages", {}))
        if any(stages.get(s, 0) >= SETUP_MAX_STAGE for s, v in raise_.items() if v > 0):
            continue
        for s, v in raise_.items():
            stages[s] = max(-6, min(6, stages.get(s, 0) + v))
        ok, mg = race(data, dict(me, stages=stages), foe, field, hp=me["hp"] - hit)
        if ok and (not wins or mg >= margin + 2) and (best is None or mg > best[0]):
            best = (mg, k, m)
    if not best:
        return None
    used[me["species"]] = used.get(me["species"], 0) + 1
    state["last"] = "setup"
    return dict(action="fight", slot=best[1], why="%s: the race %s -> won by %d" % (
        best[2], "won by %d" % margin if wins else "lost", best[0]))


def recover(data, me, foe, field, state, hit, danger):
    """A recovery move of me's own, as dict(action="fight", slot=k), or None: as for a potion, when the foe could
    knock it out this turn (or it is under half its HP), the heal puts it out of the foe's reach, it then wins the
    race, and the foe can't out-damage the heal. If the foe moves first and can knock it out now, it can't."""
    moves = own_moves(me, RECOVER)
    if not moves or state.get("last") == "recover" or me.get("item") in CHOICE:
        return None
    heals = state.setdefault("recovers", {})
    if heals.get(me["species"], 0) >= RECOVER_PER_MON:
        return None
    if not (danger or me["hp"] * 2 < me["max_hp"]):
        return None
    k, m = moves[0]
    weather = field.get("weather", 0)
    share = 0.5
    if m in ("SYNTHESIS", "MOONLIGHT", "MORNING_SUN") and weather:
        share = 2 / 3.0 if weather & calc.SUN else 0.25
    amount = int(me["max_hp"] * share)
    if hit >= amount:                                     # it can't keep up
        return None
    slower = not first(data, me, foe, m, weather)
    if slower and hit >= me["hp"]:                        # it falls before it heals
        return None
    after = min(me["max_hp"], (me["hp"] - hit if slower else me["hp"]) + amount)
    if not slower and hit >= after:
        return None
    left = after if slower else after - hit
    if not race(data, me, foe, field, hp=left)[0]:
        return None
    heals[me["species"]] = heals.get(me["species"], 0) + 1
    state["last"] = "recover"
    return dict(action="fight", slot=k, why="%s: %d HP -> %d" % (m, me["hp"], after))


def field_move(data, me, foe, field, state, pick, hit, wins, margin, moves, change, label, item_for):
    """A screen or weather move of me's own, as dict(action="fight", slot=k), or None: as for a set-up move (setup),
    only when the foe needs three hits or more, the change turns a lost race or wins it by two turns more, and the
    race ends while it lasts (FIELD_TURNS, FIELD_TURNS_ITEM with its item)."""
    if not pick or hit * 2 >= me["hp"] or me.get("item") in CHOICE or state.get("last") == label:
        return None
    used = state.setdefault(label + "s", 0)
    if used >= FIELD_PER_BATTLE:
        return None
    best = None
    for k, m in own_moves(me, moves):
        f2 = change(m, field)
        if f2 is None:
            continue
        lasts = FIELD_TURNS_ITEM if me.get("item") == item_for(m) else FIELD_TURNS
        ok, mg, n = race_turns(data, me, foe, f2, hp=me["hp"] - hit)
        if ok and (not wins or mg >= margin + 2) and n <= lasts - 1 and (best is None or mg > best[0]):
            best = (mg, k, m)
    if not best:
        return None
    state[label + "s"] = used + 1
    state["last"] = label
    return dict(action="fight", slot=best[1], why="%s: the race %s -> won by %d" % (
        best[2], "won by %d" % margin if wins else "lost", best[0]))


def screen(data, me, foe, field, state, pick, hit, wins, margin):
    """Reflect, Light Screen or Aurora Veil (field_move), when the foe's strongest hit on me is one it halves."""
    def change(m, field):
        bit = SCREENS[m]
        if field.get("mine", 0) & bit or m == "AURORA_VEIL" and not field.get("weather", 0) & (calc.HAIL | calc.SNOW):
            return None
        f2 = dict(field, mine=field.get("mine", 0) | bit)
        return f2 if threat(data, foe, me, f2, f2["mine"]) < threat(data, foe, me, field, field.get("mine", 0)) else None
    return field_move(data, me, foe, field, state, pick, hit, wins, margin, SCREENS, change, "screen",
                      lambda m: "LIGHT_CLAY")


def weather_move(data, me, foe, field, state, pick, hit, wins, margin):
    """Sunny Day, Rain Dance, Sandstorm or Hail (field_move): the race in the new weather, its chip damage counted
    (residual), with the weather's rock for 8 turns."""
    def change(m, field):
        w = WEATHER_MOVES[m][0]
        if field.get("weather", 0) & w:
            return None
        return dict(field, weather=w)
    return field_move(data, me, foe, field, state, pick, hit, wins, margin, WEATHER_MOVES, change, "weather",
                      lambda m: WEATHER_MOVES[m][1])


def replace(data, foe, bench, field):
    """Who to send in after a faint: safe from the foe's strongest move if anyone is, then the one that hits it
    hardest; bench holds only Pokemon still standing."""
    if not bench:
        return None
    weather = field.get("weather", 0)

    def score(i):
        b = bench[i]
        taken = threat(data, foe, b, field, field.get("mine", 0))
        wins, margin = race(data, b, foe, field)        # a replacement comes in free: no hit taken
        back = best_move(data, b, foe, field)
        dealt = calc.expected(data, b, foe, back[1], field=dict(weather=weather)) if back else 0
        return (wins, margin, taken < b["hp"], -taken / max(b["hp"], 1), dealt)
    return max(range(len(bench)), key=score)
