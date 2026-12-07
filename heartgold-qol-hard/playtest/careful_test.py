#!/usr/bin/env python3
"""Checks of the careful player's choices (careful.py) on hand-made positions, without the emulator.

    careful_test.py TREE

TREE is the hack's hg-engine tree (calc.py reads its move and item data). Each check builds the two Pokemon out
(and a bench where it matters) as calc.read_battler would read them, asks careful.turn (or the piece of it the
check is about) what to do, and says PASS or FAIL. Each is a held item or field effect the careful player weighs:
Leftovers and the other end-of-turn HP, a Choice item's lock, two-turn moves and the Power Herb, accuracy and the
lenses, screens and Light Clay, weather and its rocks, Shell Smash with a White Herb, and a status Guts wants. The
exit status is the number of failures.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import calc
import careful


def mon(species, types, moves, hp=200, atk=150, dfn=120, spa=150, spd=120, spe=100, level=50, item=None,
        ability=None, status=0, stages=None, max_hp=None):
    """A battler as calc.read_battler gives it."""
    return dict(species=species, types=types, level=level, moves=list(moves) + [None] * (4 - len(moves)),
                pp=[10, 10, 10, 10], stats=dict(atk=atk, **{"def": dfn}, spa=spa, spd=spd, spe=spe),
                stages=dict(stages or {}), hp=hp, max_hp=max_hp or hp, status=status, item=item, ability=ability,
                ivs=[31] * 6, weight=500, friendship=255, sex=0, slot=0)


FIELD = dict(weather=0, mine=0, theirs=0)
CHECKS = []


def check(fn):
    CHECKS.append(fn)
    return fn


@check
def leftovers_cost_a_hit(data):
    """A foe on Leftovers takes one hit more when each hit leaves it just over half."""
    foe = mon("Snorlax", ["NORMAL"], ["BODY_SLAM"], hp=300, dfn=150)
    dmg = 152
    plain = careful.hits_to_ko(dmg, 300)
    regen = careful.residual(data, dict(foe, item="LEFTOVERS"), FIELD)
    with_lefties = careful.hits_to_ko(dmg, 300, regen, 300)
    return plain == 2 and regen == 18 and with_lefties == 3, "hits %d -> %d (regen %d)" % (plain, with_lefties, regen)


@check
def residual_signs(data):
    """Poison Heal heals, a burn and the sandstorm chip, Black Sludge hurts all but a Poison type."""
    m = dict(max_hp=160, hp=160, types=["NORMAL"])
    r = lambda **k: careful.residual(data, dict(m, **k), k.pop("field", FIELD) if "field" in k else FIELD)
    heal = careful.residual(data, dict(m, ability="POISON_HEAL", status=0x8), FIELD)
    burn = careful.residual(data, dict(m, status=calc.STATUS_BURN), FIELD)
    sand = careful.residual(data, m, dict(FIELD, weather=calc.SAND))
    sludge_bad = careful.residual(data, dict(m, item="BLACK_SLUDGE"), FIELD)
    sludge_good = careful.residual(data, dict(m, item="BLACK_SLUDGE", types=["POISON"]), FIELD)
    ok = heal == 20 and burn == -10 and sand == -10 and sludge_bad == -20 and sludge_good == 10
    return ok, "poison heal %d, burn %d, sand %d, sludge %d/%d" % (heal, burn, sand, sludge_bad, sludge_good)


@check
def choice_lock(data):
    """A Choice Band holder keeps the move it chose (or switches), and never opens with Swords Dance."""
    me = mon("Scizor", ["BUG", "STEEL"], ["SWORDS_DANCE", "BULLET_PUNCH", "X_SCISSOR", "SUPERPOWER"], hp=250,
             atk=250, spe=90, item="CHOICE_BAND")
    foe1 = mon("Blissey", ["NORMAL"], ["SEISMIC_TOSS"], hp=500, dfn=60, atk=50, spa=50, spe=50)
    state = {}
    first = careful.turn(data, me, foe1, [], state, FIELD)
    if first["action"] != "fight" or me["moves"][first["slot"]] == "SWORDS_DANCE":
        return False, "first: %s" % first
    # a Ghost now: Superpower would do nothing, but the lock holds
    foe2 = mon("Gengar", ["GHOST", "POISON"], ["SHADOW_BALL"], hp=200, spa=200, spe=150, spd=100, dfn=90)
    second = careful.turn(data, me, foe2, [], state, FIELD)
    held = second["action"] == "fight" and second["slot"] == first["slot"] or second["action"] == "switch"
    # once it switches out, the lock is gone
    state["choice_lock"].pop(me["species"], None)
    return held, "%s, then %s" % (me["moves"][first["slot"]], second)


@check
def choice_unlocks_on_switch(data):
    """A switch away clears the lock."""
    me = mon("Machamp", ["FIGHTING"], ["CROSS_CHOP", "STONE_EDGE"], hp=60, max_hp=250, atk=230, spe=50,
             item="CHOICE_BAND")
    foe = mon("Alakazam", ["PSYCHIC"], ["PSYCHIC"], hp=180, spa=250, spe=200, dfn=80, spd=150)
    bench = [dict(mon("Tyranitar", ["ROCK", "DARK"], ["CRUNCH"], hp=300, atk=250, spd=200), slot=1)]
    state = {"choice_lock": {"Machamp": 0}}
    plan = careful.turn(data, me, foe, bench, state, FIELD)
    return plan["action"] == "switch" and "Machamp" not in state["choice_lock"], str(plan)


@check
def two_turn_moves(data):
    """Solar Beam is a two-turn move out of the sun: a one-turn move does more in a turn, unless a Power Herb or the
    sun makes Solar Beam hit at once."""
    foe = mon("Quagsire", ["WATER", "GROUND"], ["EARTHQUAKE"], hp=400, spd=150)
    me = mon("Venusaur", ["GRASS", "POISON"], ["SOLAR_BEAM", "GIGA_DRAIN"], spa=180)
    plain = careful.best_move(data, me, foe, FIELD)
    herb = careful.best_move(data, dict(me, item="POWER_HERB"), foe, FIELD)
    sun = careful.best_move(data, me, foe, dict(FIELD, weather=calc.SUN))
    ok = plain[1] == "GIGA_DRAIN" and herb[1] == "SOLAR_BEAM" and sun[1] == "SOLAR_BEAM"
    return ok, "plain %s, herb %s, sun %s" % (plain[1], herb[1], sun[1])


@check
def lenses(data):
    """The Wide Lens raises Stone Edge's accuracy by a tenth; the Zoom Lens by a fifth when moving last."""
    me = mon("Golem", ["ROCK", "GROUND"], ["STONE_EDGE"], spe=40)
    foe = mon("Charizard", ["FIRE", "FLYING"], ["FLAMETHROWER"], spe=120)
    base = careful.accuracy(data, me, foe, "STONE_EDGE", FIELD)
    wide = careful.accuracy(data, dict(me, item="WIDE_LENS"), foe, "STONE_EDGE", FIELD)
    zoom = careful.accuracy(data, dict(me, item="ZOOM_LENS"), foe, "STONE_EDGE", FIELD)
    zoom_fast = careful.accuracy(data, dict(me, item="ZOOM_LENS", stats=dict(me["stats"], spe=200)), foe,
                                 "STONE_EDGE", FIELD)
    ok = base == 80 and abs(wide - 88) < 0.01 and abs(zoom - 96) < 0.01 and zoom_fast == 80
    return ok, "base %s, wide %s, zoom %s (faster %s)" % (base, wide, zoom, zoom_fast)


@check
def reflect_turns_the_race(data):
    """Against a physical attacker that wins the race, Reflect turns it (and only when the race ends in time)."""
    me = mon("Bronzong", ["STEEL", "PSYCHIC"], ["REFLECT", "IRON_HEAD"], hp=460, dfn=120, atk=250, spe=30)
    foe = mon("Machamp", ["FIGHTING"], ["DYNAMIC_PUNCH"], hp=260, atk=200, dfn=110, spe=60)
    foe["moves"] = ["EARTHQUAKE", None, None, None]
    hit = careful.threat(data, foe, me, FIELD, 0)
    wins, margin = careful.race(data, me, foe, FIELD)
    plan = careful.screen(data, me, foe, FIELD, {}, careful.best_move(data, me, foe, FIELD), hit, wins, margin)
    screened = dict(FIELD, mine=calc.SIDE_REFLECT)
    after = careful.threat(data, foe, me, screened, calc.SIDE_REFLECT)
    ok = plan is not None and me["moves"][plan["slot"]] == "REFLECT" and after < hit
    return ok, "hit %d -> %d under Reflect; race %s; plan %s" % (hit, after, (wins, margin), plan)


@check
def light_clay_lasts(data):
    """A race too long for a 5-turn screen is one Light Clay's 8 turns cover."""
    me = mon("Bronzong", ["STEEL", "PSYCHIC"], ["LIGHT_SCREEN", "IRON_HEAD"], hp=400, spd=200, atk=300, spe=30)
    foe = mon("Starmie", ["WATER", "PSYCHIC"], ["SURF"], hp=300, spa=200, spd=120, dfn=140, spe=150)
    hit = careful.threat(data, foe, me, FIELD, 0)
    wins, margin = careful.race(data, me, foe, FIELD)
    pick = careful.best_move(data, me, foe, FIELD)
    plain = careful.screen(data, me, foe, FIELD, {}, pick, hit, wins, margin)
    clay = careful.screen(data, dict(me, item="LIGHT_CLAY"), foe, FIELD, {}, pick, hit, wins, margin)
    turns = careful.race_turns(data, me, foe, dict(FIELD, mine=calc.SIDE_LIGHT_SCREEN), hp=me["hp"] - hit)[2]
    ok = plain is None and clay is not None
    return ok, "needs %d turns: plain %s, clay %s" % (turns, plain, clay)


@check
def rain_dance_for_swift_swim(data):
    """A Swift Swim Pokemon slower than the foe sets rain when that turns the race."""
    me = mon("Kingdra", ["WATER", "DRAGON"], ["RAIN_DANCE", "SURF"], hp=250, spa=160, spe=110, dfn=130, spd=130,
             ability="SWIFT_SWIM")
    foe = mon("Jolteon", ["ELECTRIC"], ["SHADOW_BALL"], hp=230, spa=150, spe=170, spd=140, dfn=90)
    hit = careful.threat(data, foe, me, FIELD, 0)
    wins, margin = careful.race(data, me, foe, FIELD)
    plan = careful.weather_move(data, me, foe, FIELD, {}, careful.best_move(data, me, foe, FIELD), hit, wins,
                                margin)
    ok = plan is not None and me["moves"][plan["slot"]] == "RAIN_DANCE"
    return ok, "race %s; plan %s" % ((wins, margin), plan)


@check
def shell_smash_with_white_herb(data):
    """Shell Smash is a set-up move; with a White Herb its Defense drops are undone (the race only gets better)."""
    me = mon("Cloyster", ["WATER", "ICE"], ["SHELL_SMASH", "ICICLE_SPEAR"], hp=220, atk=160, dfn=280, spe=90)
    foe = mon("Nidoking", ["POISON", "GROUND"], ["EARTHQUAKE"], hp=260, atk=150, dfn=120, spe=110)
    hit = careful.threat(data, foe, me, FIELD, 0)
    wins, margin = careful.race(data, me, foe, FIELD)
    pick = careful.best_move(data, me, foe, FIELD)
    plain = careful.setup(data, me, foe, FIELD, {}, pick, hit, wins, margin)
    herb = careful.setup(data, dict(me, item="WHITE_HERB"), foe, FIELD, {}, pick, hit, wins, margin)
    ok = herb is not None and me["moves"][herb["slot"]] == "SHELL_SMASH"
    return ok, "race %s; plain %s; herb %s" % ((wins, margin), plain and plain["why"], herb and herb["why"])


@check
def guts_keeps_its_burn(data):
    """A burned Guts Pokemon isn't cured; a burned physical attacker without Guts is."""
    foe = mon("Slowbro", ["WATER", "PSYCHIC"], ["SURF"], hp=300, spa=60, dfn=200)
    me = mon("Heracross", ["BUG", "FIGHTING"], ["CLOSE_COMBAT"], hp=250, atk=200, spa=40, status=calc.STATUS_BURN,
             ability="GUTS")
    guts = careful.turn(data, me, foe, [], {"cure": 0}, FIELD)
    other = careful.turn(data, dict(me, ability="SWARM"), foe, [], {"cure": 0}, FIELD)
    return guts["action"] == "fight" and other["action"] == "cure", "guts %s, swarm %s" % (guts["action"],
                                                                                           other["action"])


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    data = calc.Data(sys.argv[1])
    failed = 0
    for fn in CHECKS:
        try:
            ok, detail = fn(data)
        except Exception as e:          # a check that breaks is a failure, with the reason
            ok, detail = False, "%s: %s" % (type(e).__name__, e)
        failed += not ok
        print("%s %s: %s" % ("PASS" if ok else "FAIL", fn.__name__, detail))
    print("%d of %d passed" % (len(CHECKS) - failed, len(CHECKS)))
    sys.exit(failed)


if __name__ == "__main__":
    main()
