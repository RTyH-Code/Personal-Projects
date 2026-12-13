"""Stats and damage as this hack computes them (Gen 3 formula, modern move data).

The hack keeps the Gen 3 damage formula (src/pokemon.c CalculateBaseDamage
and the battle script's modifiers) with the physical/special split by move,
the Fairy type and modern move power. This module gives the bot those
numbers:

    stats(data, species, level, ivs, evs, nature)  -> dict(hp, atk, defn, spe, spa, spd)
    damage_rolls(data, attacker, defender, move)   -> [16 rolls], low to high

attacker and defender are dicts: species, level, stats, types, ability, item,
status ("" or "brn"/"par"/...), stages (atk, defn, spa, spd, spe), hp, max_hp.

What it covers: base damage, stat stages, burn, critical hits (x2 in Gen 3;
crit_odds() gives the chance by stage), STAB, the type chart (Fairy
included), the random roll, Hidden Power (the attacker's hp_type and
hp_power), the player's badge boosts (badges: how many are held; Boulder
Attack, Soul Defense, Volcano Sp. Atk and Sp. Def), weather (weather: rain,
sun, sand, hail), Reflect and Light Screen (the defender's screens), the
type-immunity abilities, Wonder Guard, the damage abilities the hack has
(Huge/Pure Power, Hustle, Guts, Thick Fat, the pinch abilities, Technician,
Iron Fist, Reckless, Sheer Force, Sand Force, Normalize, Dry Skin, Toxic
Boost, Solar Power, Marvel Scale, Multiscale, Adaptability, Tinted Lens,
Filter, Solid Rock, Sniper), type-boosting held items, Choice Band, Light
Ball and Thick Club. What it leaves out: doubles, the moves whose power
depends on the battle (Gyro Ball, Hex...), and the rarer abilities and items.
Close fights are for the emulator.
"""
from __future__ import annotations

TYPES = ["NORMAL", "FIGHTING", "FLYING", "POISON", "GROUND", "ROCK", "BUG", "GHOST", "STEEL", "FIRE", "WATER",
         "GRASS", "ELECTRIC", "PSYCHIC", "ICE", "DRAGON", "DARK", "FAIRY"]

CHART = {
    "NORMAL": {"ROCK": .5, "GHOST": 0, "STEEL": .5},
    "FIGHTING": {"NORMAL": 2, "FLYING": .5, "POISON": .5, "ROCK": 2, "BUG": .5, "GHOST": 0, "STEEL": 2,
                 "PSYCHIC": .5, "ICE": 2, "DARK": 2, "FAIRY": .5},
    "FLYING": {"FIGHTING": 2, "ROCK": .5, "BUG": 2, "STEEL": .5, "GRASS": 2, "ELECTRIC": .5},
    "POISON": {"POISON": .5, "GROUND": .5, "ROCK": .5, "GHOST": .5, "STEEL": 0, "GRASS": 2, "FAIRY": 2},
    "GROUND": {"FLYING": 0, "POISON": 2, "ROCK": 2, "BUG": .5, "STEEL": 2, "FIRE": 2, "GRASS": .5, "ELECTRIC": 2},
    "ROCK": {"FIGHTING": .5, "FLYING": 2, "GROUND": .5, "BUG": 2, "STEEL": .5, "FIRE": 2, "ICE": 2},
    "BUG": {"FIGHTING": .5, "FLYING": .5, "POISON": .5, "GHOST": .5, "STEEL": .5, "FIRE": .5, "GRASS": 2,
            "PSYCHIC": 2, "DARK": 2, "FAIRY": .5},
    "GHOST": {"NORMAL": 0, "GHOST": 2, "PSYCHIC": 2, "DARK": .5},
    "STEEL": {"ROCK": 2, "STEEL": .5, "FIRE": .5, "WATER": .5, "ELECTRIC": .5, "ICE": 2, "FAIRY": 2},
    "FIRE": {"ROCK": .5, "BUG": 2, "STEEL": 2, "FIRE": .5, "WATER": .5, "GRASS": 2, "ICE": 2, "DRAGON": .5},
    "WATER": {"GROUND": 2, "ROCK": 2, "FIRE": 2, "WATER": .5, "GRASS": .5, "DRAGON": .5},
    "GRASS": {"FLYING": .5, "POISON": .5, "GROUND": 2, "ROCK": 2, "BUG": .5, "STEEL": .5, "FIRE": .5, "WATER": 2,
              "GRASS": .5, "DRAGON": .5},
    "ELECTRIC": {"FLYING": 2, "GROUND": 0, "WATER": 2, "GRASS": .5, "ELECTRIC": .5, "DRAGON": .5},
    "PSYCHIC": {"FIGHTING": 2, "POISON": 2, "STEEL": .5, "PSYCHIC": .5, "DARK": 0},
    "ICE": {"FLYING": 2, "GROUND": 2, "STEEL": .5, "FIRE": .5, "WATER": .5, "GRASS": 2, "ICE": .5, "DRAGON": 2},
    "DRAGON": {"STEEL": .5, "DRAGON": 2, "FAIRY": 0},
    "DARK": {"FIGHTING": .5, "GHOST": 2, "PSYCHIC": 2, "DARK": .5, "FAIRY": .5},
    "FAIRY": {"FIGHTING": 2, "POISON": .5, "STEEL": .5, "FIRE": .5, "DRAGON": 2, "DARK": 2},
}
IMMUNE = {"ABILITY_LEVITATE": "GROUND", "ABILITY_WATER_ABSORB": "WATER", "ABILITY_VOLT_ABSORB": "ELECTRIC",
          "ABILITY_FLASH_FIRE": "FIRE", "ABILITY_LIGHTNING_ROD": "ELECTRIC"}
PINCH = {"ABILITY_BLAZE": "FIRE", "ABILITY_TORRENT": "WATER", "ABILITY_OVERGROW": "GRASS", "ABILITY_SWARM": "BUG"}
TYPE_ITEMS = {"ITEM_SILK_SCARF": "NORMAL", "ITEM_BLACK_BELT": "FIGHTING", "ITEM_SHARP_BEAK": "FLYING",
              "ITEM_POISON_BARB": "POISON", "ITEM_SOFT_SAND": "GROUND", "ITEM_HARD_STONE": "ROCK",
              "ITEM_SILVER_POWDER": "BUG", "ITEM_SPELL_TAG": "GHOST", "ITEM_METAL_COAT": "STEEL",
              "ITEM_CHARCOAL": "FIRE", "ITEM_MYSTIC_WATER": "WATER", "ITEM_MIRACLE_SEED": "GRASS",
              "ITEM_MAGNET": "ELECTRIC", "ITEM_TWISTED_SPOON": "PSYCHIC", "ITEM_NEVER_MELT_ICE": "ICE",
              "ITEM_DRAGON_FANG": "DRAGON", "ITEM_BLACK_GLASSES": "DARK", "ITEM_SEA_INCENSE": "WATER"}
TYPE_ITEM_BOOST = {"ITEM_SEA_INCENSE": 5}  # the others: 10%, on the attacking stat
PUNCH = {"MOVE_MEGA_PUNCH", "MOVE_FIRE_PUNCH", "MOVE_ICE_PUNCH", "MOVE_THUNDER_PUNCH", "MOVE_COMET_PUNCH",
         "MOVE_DIZZY_PUNCH", "MOVE_DYNAMIC_PUNCH", "MOVE_FOCUS_PUNCH", "MOVE_DRAIN_PUNCH", "MOVE_BULLET_PUNCH",
         "MOVE_POWER_UP_PUNCH", "MOVE_HAMMER_ARM", "MOVE_MACH_PUNCH", "MOVE_METEOR_MASH", "MOVE_SKY_UPPERCUT",
         "MOVE_SHADOW_PUNCH"}
RECOIL = {"EFFECT_RECOIL", "EFFECT_DOUBLE_EDGE", "EFFECT_RECOIL_IF_MISS"}
NO_SHEER_FORCE = {"EFFECT_KNOCK_OFF", "EFFECT_OVERHEAT", "EFFECT_PAY_DAY", "EFFECT_RAMPAGE", "EFFECT_THIEF",
                  "EFFECT_TRAP", "EFFECT_UPROAR"}
HIGH_CRIT = {"EFFECT_HIGH_CRITICAL", "EFFECT_SKY_ATTACK", "EFFECT_BLAZE_KICK", "EFFECT_POISON_TAIL"}
CRIT_ODDS = (16, 8, 4, 3, 2)
# Hidden Power's type by index (15 * typeBits // 63), as the game and the tuner have it
HP_TYPES = ["FIGHTING", "FLYING", "POISON", "GROUND", "ROCK", "BUG", "GHOST", "STEEL", "FIRE", "WATER", "GRASS",
            "ELECTRIC", "PSYCHIC", "ICE", "DRAGON", "DARK"]


def hidden_power(ivs) -> tuple:
    """(type, power) from six IVs in the game's order: HP, Atk, Def, Speed, Sp. Atk, Sp. Def."""
    tb = sum((iv & 1) << i for i, iv in enumerate(ivs))
    pb = sum(((iv >> 1) & 1) << i for i, iv in enumerate(ivs))
    return HP_TYPES[15 * tb // 63], 40 * pb // 63 + 30


def _speed(b: dict) -> int:
    s = _stage(b["stats"]["spe"], b.get("stages", {}).get("spe", 0))
    return max(1, s // 4 if b.get("status") == "par" else s)


def _weight(b: dict):
    w = b.get("weight")
    if w is None:
        return None
    if b.get("ability") == "ABILITY_HEAVY_METAL":
        return w * 2
    if b.get("ability") == "ABILITY_LIGHT_METAL" and w > 1:
        return w // 2
    return max(1, w)


def variable_power(a: dict, d: dict, move: str, mv: dict, power: int) -> int:
    """The moves whose power depends on the battle (Hack_VariablePower, Hidden Power, Return, the weight
    moves: they need each side's weight, 0 power without it)."""
    e = mv["effect"]
    if e == "EFFECT_LOW_KICK":  # Low Kick, Grass Knot (Cmd_weightdamagecalculation)
        w = _weight(d)
        if w is None:
            return 0
        return next((p for lim, p in ((100, 20), (250, 40), (500, 60), (1000, 80), (2000, 100)) if lim > w), 120)
    if move in ("MOVE_HEAVY_SLAM", "MOVE_HEAT_CRASH"):
        wa, wd = _weight(a), _weight(d)
        if wa is None or wd is None:
            return 0
        r = wa // max(1, wd)
        return 120 if r >= 5 else 100 if r >= 4 else 80 if r >= 3 else 60 if r >= 2 else 40
    if e == "EFFECT_HIDDEN_POWER":
        return a.get("hp_power", 0)
    if e == "EFFECT_RETURN":
        return 10 * a.get("friendship", 70) // 25
    if e == "EFFECT_FRUSTRATION":
        return 10 * (255 - a.get("friendship", 70)) // 25
    if e == "EFFECT_FLAIL":
        r = 48 * a.get("hp", 1) // max(1, a.get("max_hp", 1))
        return 200 if r <= 1 else 150 if r <= 4 else 100 if r <= 9 else 80 if r <= 16 else 40 if r <= 32 else 20
    if move == "MOVE_HEX" and d.get("status"):
        return power * 2
    if move == "MOVE_VENOSHOCK" and d.get("status") in ("psn", "tox"):
        return power * 2
    if move == "MOVE_BRINE" and d.get("hp", 1) * 2 <= d.get("max_hp", 1):
        return power * 2
    if move == "MOVE_ACROBATICS" and not a.get("item"):
        return power * 2
    if move == "MOVE_KNOCK_OFF" and d.get("item"):
        return power * 3 // 2
    if move in ("MOVE_STORED_POWER", "MOVE_POWER_TRIP"):
        return 20 + 20 * sum(v for k, v in a.get("stages", {}).items() if v > 0)
    if move == "MOVE_PUNISHMENT":
        return min(200, 60 + 20 * sum(v for k, v in d.get("stages", {}).items() if v > 0))
    if move in ("MOVE_WRING_OUT", "MOVE_HARD_PRESS"):
        return max(1, (120 if move == "MOVE_WRING_OUT" else 100) * d.get("hp", 1) // max(1, d.get("max_hp", 1)))
    if move == "MOVE_GYRO_BALL":
        return min(150, 25 * _speed(d) // _speed(a) + 1)
    if move == "MOVE_ELECTRO_BALL":
        r = _speed(a) // _speed(d)
        return 150 if r >= 4 else 120 if r >= 3 else 80 if r >= 2 else 60 if r >= 1 else 40
    return power


def move_type(data, a: dict, move: str) -> str:
    mv = data.moves[move]
    if mv["effect"] == "EFFECT_HIDDEN_POWER":
        return a.get("hp_type", "NORMAL")
    return "NORMAL" if a.get("ability") == "ABILITY_NORMALIZE" else mv["type"]


def crit_odds(data, a: dict, move: str) -> float:
    """The chance of a critical hit (Cmd_critcalc)."""
    st = (a.get("focus", 0) * 2 + (data.moves[move]["effect"] in HIGH_CRIT)
          + (a.get("item") in ("ITEM_SCOPE_LENS", "ITEM_RAZOR_CLAW")) + (a.get("ability") == "ABILITY_SUPER_LUCK"))
    return 1 / CRIT_ODDS[min(st, 4)]
STAGE = {-6: (2, 8), -5: (2, 7), -4: (2, 6), -3: (2, 5), -2: (2, 4), -1: (2, 3), 0: (1, 1),
         1: (3, 2), 2: (4, 2), 3: (5, 2), 4: (6, 2), 5: (7, 2), 6: (8, 2)}
NATURE_UP = {"atk": "ADAMANT", "spa": "MODEST", "spe": "JOLLY"}  # what the tuner gives, by the stat that matters


NATURE_STATS = ("atk", "defn", "spe", "spa", "spd")


def nature_stats(nature: int) -> tuple:
    """A nature number (personality % 25) -> (the stat it raises, the one it lowers), or ("", "")."""
    up, down = NATURE_STATS[nature // 5], NATURE_STATS[nature % 5]
    return ("", "") if up == down else (up, down)


def effectiveness(move_type: str, types, ability: str = "") -> float:
    if IMMUNE.get(ability) == move_type:
        return 0.0
    m = 1.0
    for t in dict.fromkeys(types):
        m *= CHART.get(move_type, {}).get(t, 1)
    if ability == "ABILITY_WONDER_GUARD" and m <= 1:
        return 0.0
    return m


def stats(data, species: str, level: int, ivs=31, evs=None, plus: str = "", minus: str = "") -> dict:
    """Gen 3 stats. ivs: one value for all six; evs: dict per stat; plus/minus: the nature's stats."""
    base = data.species[species]["stats"]
    evs = evs or {}
    out = {}
    for k in ("hp", "atk", "defn", "spe", "spa", "spd"):
        core = (2 * base[k] + ivs + evs.get(k, 0) // 4) * level // 100
        if k == "hp":
            out[k] = 1 if species == "SPECIES_SHEDINJA" else core + level + 10
        else:
            v = core + 5
            out[k] = v * 11 // 10 if k == plus else v * 9 // 10 if k == minus else v
    return out


def _stage(v: int, s: int) -> int:
    n, d = STAGE[max(-6, min(6, s))]
    return v * n // d


def damage_rolls(data, a: dict, d: dict, move: str, crit: bool = False) -> list:
    """The 16 damage rolls (85..100%), low to high. 0s for a move that does nothing."""
    mv = data.moves[move]
    power, split = mv["power"], mv["split"]
    mtype = move_type(data, a, move)
    power = variable_power(a, d, move, mv, power)
    if power <= 1 or split == "STATUS":
        return [0] * 16
    if crit and d.get("ability") in ("ABILITY_BATTLE_ARMOR", "ABILITY_SHELL_ARMOR"):
        crit = False
    eff = effectiveness(mtype, d["types"], d.get("ability", ""))
    if eff == 0:
        return [0] * 16
    phys = split == "PHYSICAL"
    ak, dk = ("atk", "defn") if phys else ("spa", "spd")
    atk, dfn = a["stats"][ak], d["stats"][dk]
    sa, sd = a.get("stages", {}).get(ak, 0), d.get("stages", {}).get(dk, 0)
    if crit:
        sa, sd = max(sa, 0), min(sd, 0)
    abil, item, dab = a.get("ability", ""), a.get("item"), d.get("ability", "")
    weather = a.get("weather") or d.get("weather") or ""
    # power: the pinch abilities, then the others (Hack_AbilityPower)
    if PINCH.get(abil) == mtype and a.get("hp", 1) * 3 <= a.get("max_hp", 1):
        power = power * 3 // 2
    if abil == "ABILITY_TECHNICIAN" and power <= 60:
        power = power * 15 // 10
    elif abil == "ABILITY_IRON_FIST" and move in PUNCH:
        power = power * 12 // 10
    elif abil == "ABILITY_RECKLESS" and mv["effect"] in RECOIL:
        power = power * 12 // 10
    elif abil == "ABILITY_SHEER_FORCE" and mv["chance"] and mv["effect"] not in NO_SHEER_FORCE:
        power = power * 13 // 10
    elif abil == "ABILITY_SAND_FORCE" and weather == "sand" and mtype in ("ROCK", "GROUND", "STEEL"):
        power = power * 13 // 10
    elif abil == "ABILITY_NORMALIZE":
        power = power * 12 // 10
    if dab == "ABILITY_DRY_SKIN" and mtype == "FIRE":
        power = power * 125 // 100
    # the stats
    if phys and abil in ("ABILITY_HUGE_POWER", "ABILITY_PURE_POWER"):
        atk *= 2
    badges, dbadges = a.get("badges", 0), d.get("badges", 0)
    if phys and badges >= 1:
        atk = 110 * atk // 100
    if phys and dbadges >= 5:
        dfn = 110 * dfn // 100
    if not phys and badges >= 7:
        atk = 110 * atk // 100
    if not phys and dbadges >= 7:
        dfn = 110 * dfn // 100
    if TYPE_ITEMS.get(item) == mtype:
        atk = atk * (100 + TYPE_ITEM_BOOST.get(item, 10)) // 100
    if phys and item == "ITEM_CHOICE_BAND":
        atk = atk * 3 // 2
    if item == "ITEM_LIGHT_BALL" and a["species"] == "SPECIES_PIKACHU" and not phys:
        atk *= 2
    if item == "ITEM_THICK_CLUB" and a["species"] in ("SPECIES_CUBONE", "SPECIES_MAROWAK") and phys:
        atk *= 2
    if dab == "ABILITY_THICK_FAT" and mtype in ("FIRE", "ICE"):
        atk //= 2
    if phys and abil == "ABILITY_HUSTLE":
        atk = atk * 3 // 2
    if phys and abil == "ABILITY_GUTS" and a.get("status"):
        atk = atk * 3 // 2
    if phys and dab == "ABILITY_MARVEL_SCALE" and d.get("status"):
        dfn = dfn * 3 // 2
    if abil == "ABILITY_TOXIC_BOOST" and a.get("status") in ("psn", "tox") and phys:
        atk = atk * 15 // 10
    if abil == "ABILITY_SOLAR_POWER" and weather == "sun" and not phys:
        atk = atk * 15 // 10
    # the stat stages go on last in the game (APPLY_STAT_MOD on the modified stat)
    atk, dfn = _stage(atk, sa), _stage(dfn, sd)
    base = (2 * a["level"] // 5 + 2) * power * atk // max(1, dfn) // 50
    if phys and a.get("status") == "brn" and abil != "ABILITY_GUTS":
        base //= 2
    if not crit and ("reflect" if phys else "light_screen") in d.get("screens", ()):
        base //= 2
    if phys:
        base = max(1, base)
    if weather == "rain" and mtype in ("FIRE", "WATER"):
        base = base // 2 if mtype == "FIRE" else 15 * base // 10
    elif weather == "sun" and mtype in ("FIRE", "WATER"):
        base = 15 * base // 10 if mtype == "FIRE" else base // 2
    if weather in ("rain", "sand", "hail") and move == "MOVE_SOLAR_BEAM":
        base //= 2
    if dab == "ABILITY_MULTISCALE" and d.get("hp", 0) == d.get("max_hp", -1):
        base //= 2
    base += 2
    if crit:
        base *= 2
        if abil == "ABILITY_SNIPER":
            base = base * 3 // 2
    if mv["effect"] == "EFFECT_FACADE" and a.get("status") in ("psn", "tox", "brn", "par"):
        base *= 2
    if mtype in a["types"]:
        base = base * 2 if abil == "ABILITY_ADAPTABILITY" else base * 3 // 2
    base = int(base * eff)
    if eff > 1 and dab in ("ABILITY_FILTER", "ABILITY_SOLID_ROCK"):
        base = base * 3 // 4
    if 0 < eff < 1 and abil == "ABILITY_TINTED_LENS":
        base *= 2
    return [max(1, base * r // 100) for r in range(85, 101)]


ACC_STAGE = {-6: (33, 100), -5: (36, 100), -4: (43, 100), -3: (50, 100), -2: (60, 100), -1: (75, 100), 0: (1, 1),
             1: (133, 100), 2: (166, 100), 3: (2, 1), 4: (233, 100), 5: (133, 50), 6: (3, 1)}


def hit_chance(data, a: dict, d: dict, move: str) -> float:
    """Gen 3 accuracy: the move's, by the accuracy and evasion stages, BrightPowder and Lax Incense."""
    mv = data.moves[move]
    if not mv["acc"]:
        return 1.0
    acc = mv["acc"]
    if move == "MOVE_THUNDER" and (a.get("weather") == "rain"):
        return 1.0
    if a.get("ability") == "ABILITY_COMPOUND_EYES":
        acc = acc * 13 // 10
    if a.get("ability") == "ABILITY_HUSTLE" and mv["split"] == "PHYSICAL":
        acc = acc * 8 // 10
    st = max(-6, min(6, a.get("stages", {}).get("acc", 0) - d.get("stages", {}).get("eva", 0)))
    n, q = ACC_STAGE[st]
    acc = acc * n // q
    if d.get("item") == "ITEM_BRIGHT_POWDER":
        acc = acc * 90 // 100
    elif d.get("item") == "ITEM_LAX_INCENSE":
        acc = acc * 95 // 100
    return min(1.0, acc / 100)


def mean_damage(data, a, d, move) -> float:
    """Expected damage of one use: the mean roll times the hit chance, with the critical-hit odds."""
    normal = sum(damage_rolls(data, a, d, move)) / 16
    if not normal:
        return 0.0
    c = crit_odds(data, a, move)
    crit = sum(damage_rolls(data, a, d, move, crit=True)) / 16
    return hit_chance(data, a, d, move) * (normal * (1 - c) + crit * c)
