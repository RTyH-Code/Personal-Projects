"""The hack's damage formula, as hg-engine computes it, for a bot that plays as a careful Nuzlocke player does.

A careful player looks up the boss's team and works out each matchup's damage before committing a turn: what the
foe's strongest hit does to each of their Pokemon at its worst (a critical hit on the top roll), and what their own
moves do back. This module gives a bot those numbers, from the same inputs the game uses: the battle's own copy of
each Pokemon (stats, stat stages, level, ability, held item, status, HP), the move data in data/Moves.c, the item
data in data/itemdata/itemdata.c, and the field (weather, screens).

It follows src/individual/CalcBaseDamage.c and src/battle/battle_calc_damage.c step by step, in their fixed-point
arithmetic (Q4.12: QMul_RoundUp chains modifiers, QMul_RoundDown applies them):

    1  custom base power (Gyro Ball, Hex, Eruption, Flail, Return, Acrobatics, Low Kick, ...)
    2  base power modifiers (Technician, Iron Fist, type-boosting items, Muscle Band, Knock Off, Facade, ...)
    3  attack: stat stages (a critical hit ignores drops), Hustle, then Guts, Blaze, Huge Power, Choice Band, Thick
       Fat, Heatproof, ...
    4  defense: stat stages (a critical hit ignores boosts), sandstorm and snow, Marvel Scale, Fur Coat, Eviolite,
       Assault Vest, ...
    5  base damage  ((2 * level / 5 + 2) * power * attack / defense) / 50 + 2
    6  weather, critical hit (x1.5), the random roll (85-100%), STAB (x1.5, Adaptability x2), type effectiveness,
       burn, then the final modifiers: screens, Tinted Lens, Filter, Sniper, Multiscale, Expert Belt, resist
       berries, Life Orb

    data = Data(tree)
    rolls(data, attacker, defender, "SURF", crit=False, field=None) -> [16 damages, top roll first]

attacker and defender are dicts as read_battler() returns from battle memory (or built by hand for tests):
species, types, level, stats (atk, def, spe, spa, spd), stages (atk, def, spe, spa, spd, acc, eva), hp, max_hp,
ability, item (names, upper case as in the constants), status (the condition word), weight (in hectograms),
moves, friendship. field: dict(weather=bits, side=bits of the defender's side, doubles=False).

What it leaves out: doubles, terrain, Z-moves, Dynamax, Tera, Parental Bond, the Ruin abilities, auras and the
rarest items. Those are not in this hack's single battles, or not on any trainer in it.
"""
import os
import re

TYPES = ["NORMAL", "FIGHTING", "FLYING", "POISON", "GROUND", "ROCK", "BUG", "GHOST", "STEEL", "FAIRY", "FIRE",
         "WATER", "GRASS", "ELECTRIC", "PSYCHIC", "ICE", "DRAGON", "DARK"]

# include/q412.h
Q = dict(ONE=4096, X2=8192, X1_5=6144, X1_2=4915, X1_1=4505, X1_1_UP=4506, X1_3=5325, X1_33=5448, X1_3333=5461,
         X1_25=5120, X0_75=3072, X0_5=2048, X0_33=1352, X0_6666=2732, LIFE_ORB=5324)

# include/constants/battle_constants.h
RAIN, SAND, SUN, HAIL = 0x1 | 0x2 | 0x2000000, 0x4 | 0x8, 0x10 | 0x20, 0x40 | 0x80
SNOW = 0x100000 | 0x200000
STATUS_SLEEP, STATUS_POISON_ALL, STATUS_BURN, STATUS_PARALYSIS, STATUS_FREEZE = 0x7, 0xF88, 0x10, 0x40, 0x20
STATUS_ALL, STATUS_FACADE_BOOST = 0xFF, 0xD8
# include/battle.h
SIDE_REFLECT, SIDE_LIGHT_SCREEN, SIDE_AURORA_VEIL = 0x1, 0x2, 0x8000
FLAG_CONTACT = 0x01

STAGE = [(2, 8), (2, 7), (2, 6), (2, 5), (2, 4), (2, 3), (2, 2), (3, 2), (4, 2), (5, 2), (6, 2), (7, 2), (8, 2)]
LOW_KICK = [(100, 20), (250, 40), (500, 60), (1000, 80), (2000, 100)]
CRIT_RATE = [24, 8, 2, 1, 1]          # one in this many, by critical stage (other_battle_calculators.c)


def q_up(i, q):
    """QMul_RoundUp: i * q in Q4.12, rounding half up; how modifiers are chained."""
    return i if q == 4096 else (i * q + 2048) >> 12


def q_down(i, q):
    """QMul_RoundDown: i * q in Q4.12, rounding half down; how a chained modifier is applied."""
    return i if q == 4096 else (i * q + 2047) >> 12


_CHART = {
    "NORMAL": {"ROCK": .5, "GHOST": 0, "STEEL": .5},
    "FIGHTING": {"NORMAL": 2, "FLYING": .5, "POISON": .5, "ROCK": 2, "BUG": .5, "GHOST": 0, "STEEL": 2, "FAIRY": .5,
                 "PSYCHIC": .5, "ICE": 2, "DARK": 2},
    "FLYING": {"FIGHTING": 2, "ROCK": .5, "BUG": 2, "STEEL": .5, "GRASS": 2, "ELECTRIC": .5},
    "POISON": {"POISON": .5, "GROUND": .5, "ROCK": .5, "GHOST": .5, "STEEL": 0, "FAIRY": 2, "GRASS": 2},
    "GROUND": {"FLYING": 0, "POISON": 2, "ROCK": 2, "BUG": .5, "STEEL": 2, "FIRE": 2, "GRASS": .5, "ELECTRIC": 2},
    "ROCK": {"FIGHTING": .5, "FLYING": 2, "GROUND": .5, "BUG": 2, "STEEL": .5, "FIRE": 2, "ICE": 2},
    "BUG": {"FIGHTING": .5, "FLYING": .5, "POISON": .5, "GHOST": .5, "STEEL": .5, "FAIRY": .5, "FIRE": .5,
            "GRASS": 2, "PSYCHIC": 2, "DARK": 2},
    "GHOST": {"NORMAL": 0, "GHOST": 2, "PSYCHIC": 2, "DARK": .5},
    "STEEL": {"ROCK": 2, "STEEL": .5, "FAIRY": 2, "FIRE": .5, "WATER": .5, "ELECTRIC": .5, "ICE": 2},
    "FAIRY": {"FIGHTING": 2, "POISON": .5, "STEEL": .5, "FIRE": .5, "DRAGON": 2, "DARK": 2},
    "FIRE": {"ROCK": .5, "BUG": 2, "STEEL": 2, "FIRE": .5, "WATER": .5, "GRASS": 2, "ICE": 2, "DRAGON": .5},
    "WATER": {"GROUND": 2, "ROCK": 2, "FIRE": 2, "WATER": .5, "GRASS": .5, "DRAGON": .5},
    "GRASS": {"FLYING": .5, "POISON": .5, "GROUND": 2, "ROCK": 2, "BUG": .5, "STEEL": .5, "FIRE": .5, "WATER": 2,
              "GRASS": .5, "DRAGON": .5},
    "ELECTRIC": {"FLYING": 2, "GROUND": 0, "WATER": 2, "GRASS": .5, "ELECTRIC": .5, "DRAGON": .5},
    "PSYCHIC": {"FIGHTING": 2, "POISON": 2, "STEEL": .5, "PSYCHIC": .5, "DARK": 0},
    "ICE": {"FLYING": 2, "GROUND": 2, "STEEL": .5, "FIRE": .5, "WATER": .5, "GRASS": 2, "ICE": .5, "DRAGON": 2},
    "DRAGON": {"STEEL": .5, "DRAGON": 2, "FAIRY": 0},
    "DARK": {"FIGHTING": .5, "GHOST": 2, "FAIRY": .5, "PSYCHIC": 2, "DARK": .5},
}
# abilities that take a type's moves whole (ability.c); Mold Breaker and its kin ignore them
IMMUNE = {"LEVITATE": "GROUND", "FLASH_FIRE": "FIRE", "WELL_BAKED_BODY": "FIRE", "VOLT_ABSORB": "ELECTRIC",
          "LIGHTNING_ROD": "ELECTRIC", "MOTOR_DRIVE": "ELECTRIC", "WATER_ABSORB": "WATER", "STORM_DRAIN": "WATER",
          "DRY_SKIN": "WATER", "SAP_SIPPER": "GRASS", "EARTH_EATER": "GROUND"}
MOLD_BREAKERS = {"MOLD_BREAKER", "TERAVOLT", "TURBOBLAZE"}
# the resist berry for each type (other_battle_calculators.c, typeToBerryMapping)
RESIST_BERRY = {"NORMAL": "CHILAN_BERRY", "FIGHTING": "CHOPLE_BERRY", "FLYING": "COBA_BERRY", "POISON": "KEBIA_BERRY",
                "GROUND": "SHUCA_BERRY", "ROCK": "CHARTI_BERRY", "BUG": "TANGA_BERRY", "GHOST": "KASIB_BERRY",
                "STEEL": "BABIRI_BERRY", "FAIRY": "ROSELI_BERRY", "FIRE": "OCCA_BERRY", "WATER": "PASSHO_BERRY",
                "GRASS": "RINDO_BERRY", "ELECTRIC": "WACAN_BERRY", "PSYCHIC": "PAYAPA_BERRY", "ICE": "YACHE_BERRY",
                "DRAGON": "HABAN_BERRY", "DARK": "COLBUR_BERRY"}
HIGH_CRIT = ("HIGH_CRIT",)            # move effects with a raised critical stage, by name


def effectiveness(move_type, defender_types, ability=None, scrappy=False, freeze_dry=False):
    """The type multiplier (0, 1/8 .. 8)."""
    m = 1.0
    for t in dict.fromkeys(defender_types):
        x = _CHART.get(move_type, {}).get(t, 1)
        if x == 0 and scrappy and t == "GHOST" and move_type in ("NORMAL", "FIGHTING"):
            x = 1
        if freeze_dry and t == "WATER":
            x = 2
        m *= x
    return m


class Data:
    """The hack's move, item and constant data, read from an hg-engine tree."""

    def __init__(self, tree):
        self.tree = tree
        read = lambda p: open(os.path.join(tree, p), encoding="utf-8", errors="replace").read()
        self.move_id = self._consts(read("include/constants/moves.h"), "MOVE_")
        self.item_id = self._consts(read("include/constants/item.h"), "ITEM_")
        self.ability_id = self._consts(read("include/constants/ability.h"), "ABILITY_")
        self.move_name = {v: k for k, v in self.move_id.items()}
        self.item_name = {v: k for k, v in self.item_id.items()}
        self.ability_name = {v: k for k, v in self.ability_id.items()}
        conf = {k: int(v) for k, v in re.findall(r"^#define (\w+)\s+(\d+)\s*$", read("include/config.h"), re.M)}
        # ((CHAMPIONS_POWER_CHANGES) ? (90) : (70)): the side the build's config.h picks
        pick = lambda v: re.sub(r"\(\((\w+)\) \? \(([^()]*)\) : \(([^()]*)\)\)",
                                lambda t: t[2] if conf.get(t[1], 0) else t[3], v)
        self.moves = {}
        for m in re.finditer(r"^    \[MOVE_(\w+)\] = \{\n(.*?)^    \},\n", read("data/Moves.c"), re.S | re.M):
            body = m.group(2)
            get = lambda k, d=None: pick((re.search(r"\.%s = (.+?),\n" % k, body) or [None, d])[1] or "") or d
            num = lambda k: int(re.sub(r"[^0-9-]", "", get(k, "0")) or 0)
            self.moves[m.group(1)] = dict(
                effect=get("effect", "").replace("MOVE_EFFECT_", ""), split=get("split", "").replace("SPLIT_", ""),
                power=num("power"), type=get("type", "").replace("TYPE_", ""), accuracy=num("accuracy"),
                pp=num("pp"), priority=num("priority"), chance=num("effectChance"),
                contact="FLAG_CONTACT" in (get("flags") or ""))
        self.hold = {}
        for m in re.finditer(r"^\[ITEM_(\w+)\] =\s*\{(.*?)^\},", read("data/itemdata/itemdata.c"), re.S | re.M):
            e = re.search(r"\.holdEffect = (\w+)", m.group(2))
            p = re.search(r"\.holdEffectParam = (\d+)", m.group(2))
            self.hold[m.group(1)] = ((e.group(1).replace("HOLD_EFFECT_", "") if e else "NONE"),
                                     int(p.group(1)) if p else 0)
        calcs = read("src/battle/other_battle_calculators.c")
        self.boost_type = {e.replace("HOLD_EFFECT_", ""): t.replace("TYPE_", "") for e, t in re.findall(
            r"\{ *(HOLD_EFFECT_\w+), *(TYPE_\w+) *\}", calcs.split("HeldItemPowerUpTable")[1].split("};")[0])}
        table = lambda name: set(re.findall(r"MOVE_(\w+)", calcs.split(name)[1].split("};")[0]))
        self.punch, self.bite, self.pulse, self.slice = (table(n) for n in (
            "PunchingMoveTable", "BitingMoveTable", "PulseMoveTable", "SlicingMoveTable"))
        self.multi = table("MultiHitMovesList")
        sound = re.search(r"SoundBasedMoveList\[\][^{]*\{(.*?)\};", read("src/battle/battle_pokemon.c") + calcs, re.S)
        self.sound = set(re.findall(r"MOVE_(\w+)", sound.group(1))) if sound else set()

    @staticmethod
    def _consts(text, prefix):
        out = {}
        for name, value in re.findall(r"^#define %s(\w+)\s+\(?(\d+|0x[0-9A-Fa-f]+)\)?\s*(?://.*)?$" % prefix, text, re.M):
            out.setdefault(name, int(value, 0))
        return out

    def hold_effect(self, item):
        return self.hold.get(item or "NONE", ("NONE", 0))[0]


def _stage(value, stage):
    n, d = STAGE[max(-6, min(6, stage)) + 6]
    return (value * n // d) % 65536


MOVES_LAST = ("PAYBACK", "AVALANCHE", "REVENGE")    # twice the power when the user moves after its target


SPEED_ITEMS = {"CHOICE_SCARF": 1.5, "IRON_BALL": 0.5, "MACHO_BRACE": 0.5, "POWER_ANKLET": 0.5, "POWER_BAND": 0.5,
               "POWER_BELT": 0.5, "POWER_BRACER": 0.5, "POWER_LENS": 0.5, "POWER_WEIGHT": 0.5}


def eff_speed(mon, weather=0):
    """Effective speed: stat stage, paralysis, Choice Scarf and the like, the weather abilities."""
    s = _stage(mon["stats"]["spe"], mon.get("stages", {}).get("spe", 0))
    s *= SPEED_ITEMS.get(mon.get("item"), 1)
    ab = mon.get("ability")
    if ab == "SWIFT_SWIM" and weather & RAIN or ab == "CHLOROPHYLL" and weather & SUN \
            or ab == "SAND_RUSH" and weather & SAND or ab == "SLUSH_RUSH" and weather & (HAIL | SNOW):
        s *= 2
    if ab == "QUICK_FEET" and mon.get("status"):
        s *= 1.5
    elif mon.get("status", 0) & STATUS_PARALYSIS:
        s *= 0.5
    return s


def power(data, a, d, move, mv, field):
    """Steps 1 and 2: the move's base power for this attacker and defender, with its modifiers applied."""
    p = mv["power"]
    weather = (field or {}).get("weather", 0)
    if move == "GYRO_BALL":                       # the battle's effective speeds (stat stages and all)
        sa, sd = int(eff_speed(a, weather)), int(eff_speed(d, weather))
        p = 1 if not sa else min(150, 25 * sd // sa + 1)
    elif move == "ELECTRO_BALL":
        sa, sd = int(eff_speed(a, weather)), int(eff_speed(d, weather))
        r = sa // sd if sd else 0
        p = [40, 60, 80, 120][r] if r < 4 else 150
    elif move in ("LOW_KICK", "GRASS_KNOT"):     # weight unknown (a Pokemon not out yet): take the most
        p = next((bp for w, bp in LOW_KICK if w >= d["weight"]), 120) if d.get("weight") else 120
    elif move in ("HEAVY_SLAM", "HEAT_CRASH"):
        r = a.get("weight", 0) // d["weight"] if d.get("weight") else 5
        p = [40, 40, 60, 80, 100][r] if r < 5 else 120
    elif move in ("ERUPTION", "WATER_SPOUT"):
        p = max(1, 150 * a["hp"] // a["max_hp"])
    elif move in ("FLAIL", "REVERSAL"):
        x = 48 * a["hp"] // a["max_hp"]
        p = 20 if x >= 32 else 40 if x >= 17 else 80 if x >= 10 else 100 if x >= 5 else 150 if x >= 2 else 200
    elif move in ("CRUSH_GRIP", "WRING_OUT"):
        p = q_down(120 * 100, d["hp"] * 4096 // d["max_hp"]) // 100
    elif move in MOVES_LAST and a.get("last"):     # a["last"]: it moves after its target this turn
        p *= 2
    elif move == "RETURN":
        p = max(1, a.get("friendship", 255) * 10 // 25)
    elif move == "FRUSTRATION":
        p = max(1, (255 - a.get("friendship", 255)) * 10 // 25)
    elif move in ("PUNISHMENT",):
        p = min(200, 60 + 20 * sum(max(0, s) for s in d.get("stages", {}).values()))
    elif move in ("STORED_POWER", "POWER_TRIP"):
        p = 20 + 20 * sum(max(0, s) for s in a.get("stages", {}).values())
    elif move == "ACROBATICS" and not a.get("item"):
        p *= 2
    elif move == "HEX" and (d.get("status", 0) & STATUS_ALL or d.get("ability") == "COMATOSE"):
        p *= 2
    elif move == "SMELLING_SALTS" and d.get("status", 0) & STATUS_PARALYSIS:
        p *= 2
    elif move == "WAKE_UP_SLAP" and d.get("status", 0) & STATUS_SLEEP:
        p *= 2
    elif move == "WEATHER_BALL" and weather & (RAIN | SAND | SUN | HAIL | SNOW):
        p *= 2
    elif move in ("ROLLOUT", "ICE_BALL"):
        p <<= max(0, 4 - a.get("rollout", 5))      # the count runs down from 5 as the uses go on
    elif move == "FURY_CUTTER":
        for _ in range(1, a.get("fury_cutter", 1)):
            if p >= 160:
                break
            p *= 2
    elif move == "SPIT_UP":
        p = 100 * a.get("stockpile", 0)
    elif move == "HIDDEN_POWER":
        p = hidden_power(a["ivs"])[1] if a.get("ivs") else 60
    elif move == "TRIPLE_KICK":
        p = 10
    elif move == "TRIPLE_AXEL":
        p = 20
    # step 2
    mod = Q["ONE"]
    status = a.get("status", 0)
    if a.get("effects", 0) & 0x200 and mv["type"] == "ELECTRIC":     # Charge (MOVE_EFFECT_FLAG_CHARGE)
        mod = q_up(mod, Q["X2"])
    if move == "FACADE" and status & STATUS_FACADE_BOOST:
        mod = q_up(mod, Q["X2"])
    elif move == "BRINE" and d["hp"] <= d["max_hp"] // 2:
        mod = q_up(mod, Q["X2"])
    elif move == "KNOCK_OFF" and d.get("item"):
        mod = q_up(mod, Q["X1_5"])
    elif move == "VENOSHOCK" and d.get("status", 0) & STATUS_POISON_ALL:
        mod = q_up(mod, Q["X2"])
    if weather & SAND == 0 and move in ("SOLAR_BEAM", "SOLAR_BLADE") and weather & (RAIN | SAND | HAIL | SNOW):
        mod = q_up(mod, Q["X0_5"])
    ab, ty = a.get("ability"), mv["type"]
    if ab == "IRON_FIST" and move in data.punch:
        mod = q_up(mod, Q["X1_2"])
    if ab == "RECKLESS" and ("RECOIL" in mv["effect"] or "CRASH_ON_MISS" in mv["effect"]):
        mod = q_up(mod, Q["X1_2"])
    if ab == "SHEER_FORCE" and mv["chance"]:
        mod = q_up(mod, Q["X1_3"])
    if ab == "SAND_FORCE" and weather & SAND and ty in ("GROUND", "ROCK", "STEEL"):
        mod = q_up(mod, Q["X1_3"])
    if ab == "TOUGH_CLAWS" and mv["contact"]:
        mod = q_up(mod, Q["X1_3"])
    if ab == "RIVALRY" and a.get("sex", 2) != 2 and d.get("sex", 2) != 2:     # 0 male, 1 female, 2 neither
        mod = q_up(mod, Q["X1_25"] if a["sex"] == d["sex"] else Q["X0_75"])
    if ab == "TECHNICIAN" and p <= 60:
        mod = q_up(mod, Q["X1_5"])
    if ab == "FLARE_BOOST" and status & STATUS_BURN and mv["split"] == "SPECIAL":
        mod = q_up(mod, Q["X1_5"])
    if ab == "TOXIC_BOOST" and status & STATUS_POISON_ALL and mv["split"] == "PHYSICAL":
        mod = q_up(mod, Q["X1_5"])
    if ab == "STRONG_JAW" and move in data.bite:
        mod = q_up(mod, Q["X1_5"])
    if ab == "MEGA_LAUNCHER" and move in data.pulse:
        mod = q_up(mod, Q["X1_5"])
    if ab == "SHARPNESS" and move in data.slice:
        mod = q_up(mod, Q["X1_5"])
    if ab == "STEELY_SPIRIT" and ty == "STEEL":
        mod = q_up(mod, Q["X1_5"])
    if ty == "FIRE" and d.get("ability") == "DRY_SKIN" and ab not in MOLD_BREAKERS:
        mod = q_up(mod, Q["X1_25"])
    he = data.hold_effect(a.get("item"))
    if he == "POWER_UP_PHYS" and mv["split"] == "PHYSICAL" or he == "POWER_UP_SPEC" and mv["split"] == "SPECIAL":
        mod = q_up(mod, Q["X1_1"])
    elif data.boost_type.get(he) == ty:
        mod = q_up(mod, Q["X1_2"])
    elif he == "INCREASE_PUNCHING_MOVE_DMG" and move in data.punch:
        mod = q_up(mod, Q["X1_1_UP"])
    return max(1, q_down(p, mod)) % 65536


def hidden_power(ivs):
    """(type, power) of Hidden Power for IVs in the game's order (HP, Attack, Defense, Speed, Sp. Atk, Sp. Def), as
    the game works them out (CalcHiddenPowerParams, Gen 4): the type from each IV's lowest bit, the power (30-70)
    from each one's second bit. The type numbers skip 9 (the Mystery type, TYPES' FAIRY slot)."""
    low = sum((v & 1) << i for i, v in enumerate(ivs))
    second = sum(((v >> 1) & 1) << i for i, v in enumerate(ivs))
    t = low * 15 // 63 + 1
    return TYPES[t + 1 if t >= 9 else t], second * 40 // 63 + 30


def rolls(data, a, d, move, crit=False, field=None, first_hit=True):
    """The sixteen damages the move can do, from the top roll (100%) down to the bottom (85%); all 0 if it can't
    hurt the defender. a and d as the module docstring says."""
    mv = data.moves[move]
    if mv["split"] == "STATUS" or mv["power"] <= 0 and move not in ("LOW_KICK", "GRASS_KNOT", "GYRO_BALL",
                                                                    "ELECTRO_BALL", "HEAVY_SLAM", "HEAT_CRASH"):
        return [0] * 16
    field = field or {}
    weather = field.get("weather", 0)
    ab, dab = a.get("ability"), d.get("ability")
    breaker = ab in MOLD_BREAKERS
    dab_on = None if breaker else dab
    ty = mv["type"]
    if move == "HIDDEN_POWER" and a.get("ivs"):
        ty = hidden_power(a["ivs"])[0]
    if move == "WEATHER_BALL":
        ty = "WATER" if weather & RAIN else "FIRE" if weather & SUN else "ROCK" if weather & SAND else \
            "ICE" if weather & (HAIL | SNOW) else "NORMAL"
    for ate, t in (("AERILATE", "FLYING"), ("PIXILATE", "FAIRY"), ("REFRIGERATE", "ICE"), ("GALVANIZE", "ELECTRIC")):
        if ab == ate and ty == "NORMAL":
            ty = t
    eff = effectiveness(ty, d["types"], scrappy=ab == "SCRAPPY", freeze_dry=move == "FREEZE_DRY")
    if eff == 0 or IMMUNE.get(dab_on) == ty or dab_on == "WONDER_GUARD" and eff < 2 \
            or dab_on == "SOUNDPROOF" and move in data.sound:
        return [0] * 16
    mv = dict(mv, type=ty)
    p = power(data, a, d, move, mv, field)
    # step 3: attack
    phys = mv["split"] == "PHYSICAL"
    if move == "FOUL_PLAY":
        atk, ast = d["stats"]["atk"], d["stages"].get("atk", 0)
    elif move == "BODY_PRESS":
        atk, ast = a["stats"]["def"], a["stages"].get("def", 0)
    else:
        atk, ast = (a["stats"]["atk"], a["stages"].get("atk", 0)) if phys else (a["stats"]["spa"], a["stages"].get("spa", 0))
    if dab_on == "UNAWARE":
        ast = 0
    if crit:
        ast = max(0, ast)
    atk = _stage(atk, ast)
    if ab == "HUSTLE" and phys:
        atk = q_down(atk, Q["X1_5"])
    mod = Q["ONE"]
    low = a["hp"] <= a["max_hp"] // 3
    status = a.get("status", 0)
    if ab == "DEFEATIST" and a["hp"] <= a["max_hp"] // 2:
        mod = q_up(mod, Q["X0_5"])
    if ab == "SOLAR_POWER" and weather & SUN and not phys:
        mod = q_up(mod, Q["X1_5"])
    if ab == "GUTS" and status and phys:
        mod = q_up(mod, Q["X1_5"])
    if low and (ab, ty) in (("OVERGROW", "GRASS"), ("BLAZE", "FIRE"), ("TORRENT", "WATER"), ("SWARM", "BUG")):
        mod = q_up(mod, Q["X1_5"])
    if ab == "STEELWORKER" and ty == "STEEL" or ab == "DRAGONS_MAW" and ty == "DRAGON" or ab == "ROCKY_PAYLOAD" and ty == "ROCK":
        mod = q_up(mod, Q["X1_5"])
    if ab in ("HUGE_POWER", "PURE_POWER") and phys or ab == "WATER_BUBBLE" and ty == "WATER":
        mod = q_up(mod, Q["X2"])
    if ab == "GORILLA_TACTICS" and phys:
        mod = q_up(mod, Q["X1_5"])
    if ab == "FLASH_FIRE" and a.get("flash_fire") and ty == "FIRE":
        mod = q_up(mod, Q["X1_5"])
    if ab == "TRANSISTOR" and ty == "ELECTRIC":
        mod = q_up(mod, Q["X1_3"])
    if dab_on == "HEATPROOF" and ty == "FIRE":
        mod = q_up(mod, Q["X0_5"])
    if dab_on == "THICK_FAT" and ty in ("FIRE", "ICE") or dab_on == "WATER_BUBBLE" and ty == "FIRE" \
            or dab_on == "PURIFYING_SALT" and ty == "GHOST":
        mod = q_up(mod, Q["X0_5"])
    he = data.hold_effect(a.get("item"))
    if he == "CHOICE_ATK" and phys or he == "CHOICE_SPATK" and not phys:
        mod = q_up(mod, Q["X1_5"])
    if he == "CUBONE_ATK_UP" and phys and a["species"] in ("CUBONE", "MAROWAK") \
            or he == "PIKA_SPATK_UP" and a["species"] == "PIKACHU":
        mod = q_up(mod, Q["X2"])
    atk = max(1, q_down(atk, mod)) % 65536
    # step 4: defense
    special_def = not phys and move not in ("PSYSHOCK", "PSYSTRIKE", "SECRET_SWORD")
    dfn, dst = (d["stats"]["spd"], d["stages"].get("spd", 0)) if special_def else (d["stats"]["def"], d["stages"].get("def", 0))
    if ab == "UNAWARE" or move in ("CHIP_AWAY", "SACRED_SWORD", "DARKEST_LARIAT"):
        dst = 0
    if crit:
        dst = min(0, dst)
    dfn = _stage(dfn, dst)
    if weather & SAND and "ROCK" in d["types"] and special_def:
        dfn = q_down(dfn, Q["X1_5"])
    if weather & SNOW and "ICE" in d["types"] and not special_def:
        dfn = q_down(dfn, Q["X1_5"])
    mod = Q["ONE"]
    if dab_on == "MARVEL_SCALE" and d.get("status", 0) and not special_def:
        mod = q_up(mod, Q["X1_5"])
    if dab_on == "FUR_COAT" and not special_def:
        mod = q_up(mod, Q["X2"])
    dhe = data.hold_effect(d.get("item"))
    if dhe == "EVIOLITE" and d.get("can_evolve", True):
        mod = q_up(mod, Q["X1_5"])
    if dhe == "SPDEF_BOOST_NO_STATUS_MOVES" and special_def:
        mod = q_up(mod, Q["X1_5"])
    dfn = max(1, q_down(dfn, mod)) % 65536
    # step 5
    base = (2 * a["level"] // 5 + 2) * p * atk // dfn // 50 + 2
    # step 6
    dmg = base
    if weather & RAIN and d.get("item") != "UTILITY_UMBRELLA":
        dmg = q_down(dmg, Q["X0_5"]) if ty == "FIRE" else q_down(dmg, Q["X1_5"]) if ty == "WATER" else dmg
    if weather & SUN and d.get("item") != "UTILITY_UMBRELLA":
        dmg = q_down(dmg, Q["X1_5"]) if ty == "FIRE" else q_down(dmg, Q["X0_5"]) if ty == "WATER" else dmg
    if crit:
        dmg = dmg * 150 // 100
    out = []
    for r in range(16):
        x = dmg * (100 - r) // 100
        if ty in a["types"]:
            x = q_down(x, Q["X2"] if ab == "ADAPTABILITY" else Q["X1_5"])
        steps = {0.125: -3, 0.25: -2, 0.5: -1, 1: 0, 2: 1, 4: 2, 8: 3}[eff]
        x = x << steps if steps >= 0 else x >> -steps
        if phys and status & STATUS_BURN and ab != "GUTS" and move != "FACADE":
            x = q_down(x, Q["X0_5"])
        fin = Q["ONE"]
        side = field.get("side", 0)
        if not crit and ab != "INFILTRATOR" and move not in ("BRICK_BREAK", "PSYCHIC_FANGS", "RAGING_BULL") and (
                phys and side & (SIDE_REFLECT | SIDE_AURORA_VEIL) or not phys and side & (SIDE_LIGHT_SCREEN | SIDE_AURORA_VEIL)):
            fin = q_up(fin, Q["X0_6666"] if field.get("doubles") else Q["X0_5"])
        if eff < 1 and ab == "TINTED_LENS":
            fin = q_up(fin, Q["X1_25"])
        if eff > 1 and ab == "NEUROFORCE":
            fin = q_up(fin, Q["X1_25"])
        if eff > 1 and (dab_on in ("SOLID_ROCK", "FILTER") or dab == "PRISM_ARMOR"):
            fin = q_up(fin, Q["X0_75"])
        if ab == "SNIPER" and crit:
            fin = q_up(fin, Q["X1_5"])
        if dab_on == "FLUFFY":
            if mv["contact"]:
                fin = q_up(fin, Q["X0_5"])
            if ty == "FIRE":
                fin = q_up(fin, Q["X2"])
        if (dab_on == "MULTISCALE" or dab == "SHADOW_SHIELD") and d["hp"] == d["max_hp"]:
            fin = q_up(fin, Q["X0_5"])
        if dab_on == "PUNK_ROCK" and move in data.sound or dab_on == "ICE_SCALES" and not phys:
            fin = q_up(fin, Q["X0_5"])
        if eff > 1 and he == "POWER_UP_SE":
            fin = q_up(fin, Q["X1_2"])
        if first_hit and d.get("item") == RESIST_BERRY.get(ty) and (ty == "NORMAL" or eff > 1) \
                and ab not in ("UNNERVE", "AS_ONE_GLASTRIER", "AS_ONE_SPECTRIER"):
            fin = q_up(fin, Q["X0_5"])
        if he == "HP_DRAIN_ON_ATK":
            fin = q_up(fin, Q["LIFE_ORB"])
        x = q_down(x, fin)
        out.append(max(1, x))
    return out


def crit_chance(data, a, move):
    """The chance this move lands a critical hit (other_battle_calculators.c, CalcCritical)."""
    mv = data.moves[move]
    if "ALWAYS_CRITICAL" in mv["effect"]:
        return 1.0
    stage = (2 if a.get("focus_energy") else 0) + (data.hold_effect(a.get("item")) == "CRITRATE_UP") \
        + any(h in mv["effect"] for h in HIGH_CRIT) + (a.get("ability") == "SUPER_LUCK")
    return 1.0 / CRIT_RATE[min(stage, 4)]


def hits(data, move, ability=None):
    """How many times the move strikes, as (fewest, most)."""
    if move not in data.multi:
        return 1, 1
    if move in ("DOUBLE_KICK", "BONEMERANG", "DOUBLE_HIT", "DUAL_CHOP", "TWINEEDLE", "GEAR_GRIND", "DUAL_WINGBEAT",
                "DOUBLE_IRON_BASH", "DRAGON_DARTS", "TWIN_BEAM"):
        return 2, 2
    if move in ("TRIPLE_KICK", "TRIPLE_AXEL", "SURGING_STRIKES", "TRIPLE_DIVE"):
        return 3, 3
    return (5, 5) if ability == "SKILL_LINK" else (2, 5)


def worst(data, a, d, move, field=None):
    """The most the move can do in one use: a critical hit on the top roll, every strike."""
    lo, hi = hits(data, move, a.get("ability"))
    can_crit = d.get("ability") not in ("BATTLE_ARMOR", "SHELL_ARMOR") or a.get("ability") in MOLD_BREAKERS
    top = rolls(data, a, d, move, crit=can_crit, field=field)[0]
    rest = rolls(data, a, d, move, crit=can_crit, field=field, first_hit=False)[0]
    return top + rest * (hi - 1)


def expected(data, a, d, move, field=None):
    """The damage the move does on average, counting the roll, critical hits, accuracy and the strikes."""
    lo, hi = hits(data, move, a.get("ability"))
    n = (lo + hi) / 2 if lo != hi else lo
    if lo == 2 and hi == 5:
        n = 3.1                                     # 2 and 3 strikes 35% each, 4 and 5 15% each
    c = crit_chance(data, a, move)
    plain = sum(rolls(data, a, d, move, field=field)) / 16.0
    crit = sum(rolls(data, a, d, move, crit=True, field=field)) / 16.0
    acc = data.moves[move]["accuracy"] / 100.0 if data.moves[move]["accuracy"] else 1.0
    return acc * n * ((1 - c) * plain + c * crit)


# ---- reading the battle's own copy of a Pokemon (include/battle.h, struct BattlePokemon, 0xC0 bytes)
BATTLE_MONS, BATTLE_MON_SIZE = 0x2D40, 0xC0


def read_battler(data, mem, at, species_names, species_types=None):
    """Battler at address at (BattleStruct + BATTLE_MONS + 0xC0 * battler) as rolls() wants it. mem indexes bytes."""
    u8 = lambda o: mem[at + o]
    s8 = lambda o: u8(o) - 256 if u8(o) > 127 else u8(o)
    u16 = lambda o: mem[at + o] | mem[at + o + 1] << 8
    u32 = lambda o: u16(o) | u16(o + 2) << 16
    species = species_names.get(u16(0), u16(0))
    types = [TYPES[u8(0x24 + k)] for k in range(2) if u8(0x24 + k) < len(TYPES)]
    return dict(
        species=species, types=list(dict.fromkeys(types)),
        stats={"atk": u16(2), "def": u16(4), "spe": u16(6), "spa": u16(8), "spd": u16(0xA)},
        moves=[data.move_name.get(u16(0x0C + 2 * k)) for k in range(4)],
        pp=[u8(0x2C + k) for k in range(4)],
        stages=dict(zip(("hp", "atk", "def", "spe", "spa", "spd", "acc", "eva"), (s8(0x18 + k) - 6 for k in range(8)))),
        ivs=[(u32(0x14) >> (5 * k)) & 31 for k in range(6)],
        weight=u32(0x20), level=u8(0x34), friendship=u8(0x35), hp=u32(0x4C), max_hp=u32(0x50),
        status=u32(0x6C), status2=u32(0x70), focus_energy=bool(u32(0x70) & 0x100000), effects=u32(0x80),
        rollout=(u32(0x88) >> 15) & 7, fury_cutter=(u32(0x88) >> 18) & 7, stockpile=(u32(0x88) >> 21) & 7,
        flash_fire=bool(u32(0x88) >> 31),
        item=data.item_name.get(u16(0x78)) if u16(0x78) else None,
        ability=data.ability_name.get(u16(0x7A)), sex=u8(0x7E) & 0xF)


def read_party(data, mon, species_names, species_types):
    """A party Pokemon (pkm.Mon, decrypted) as rolls() wants it: its stats from the party's battle stats, its
    ability, item and moves from its blocks. Stat stages are all 0, as for a Pokemon coming in."""
    import struct
    status, level, _, hp, max_hp, atk, dfn, spe, spa, spd = struct.unpack_from("<IBBHHHHHHH", bytes(mon.stats), 0)
    species = species_names.get(mon.species, mon.species)
    ability = mon.blocks[0x0D] | ((mon.u32(0x08) >> 31) & 1) << 8
    return dict(species=species, types=list(species_types.get(species, [])), level=level,
                stats={"atk": atk, "def": dfn, "spe": spe, "spa": spa, "spd": spd},
                stages={}, hp=hp, max_hp=max_hp, status=status, friendship=mon.blocks[0x0C],
                ivs=[(mon.u32(0x30) >> (5 * k)) & 31 for k in range(6)],
                item=data.item_name.get(mon.u16(0x02)) if mon.u16(0x02) else None,
                ability=data.ability_name.get(ability),
                moves=[data.move_name.get(mon.u16(0x20 + 2 * k)) for k in range(4)],
                pp=[mon.blocks[0x28 + k] for k in range(4)],
                sex=2 if mon.blocks[0x38] & 4 else 1 if mon.blocks[0x38] & 2 else 0)
