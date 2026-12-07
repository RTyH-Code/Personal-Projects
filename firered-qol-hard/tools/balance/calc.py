"""Stats and damage as this hack computes them (Gen 3 formula, modern move data).

The hack keeps the Gen 3 damage formula (src/pokemon.c CalculateBaseDamage
and the battle script's modifiers) with the physical/special split by move,
the Fairy type and modern move power. This module gives the bot those
numbers:

    stats(data, species, level, ivs, evs, nature)  -> dict(hp, atk, defn, spe, spa, spd)
    damage_rolls(data, attacker, defender, move)   -> [16 rolls], low to high

attacker and defender are dicts: species, level, stats, types, ability, item,
status ("" or "brn"/"par"/...), stages (atk, defn, spa, spd, spe), hp, max_hp.

What it covers: base damage, stat stages, burn, critical hits (x2 in Gen 3),
STAB, the type chart (Fairy included), the random roll, Huge/Pure Power,
Guts, Hustle, Thick Fat, the type-immunity abilities (Levitate, Water and
Volt Absorb, Flash Fire, Lightning Rod), Wonder Guard, type-boosting held
items (x1.1), Choice Band, Light Ball and Thick Club, and the pinch abilities
(Blaze, Torrent, Overgrow, Swarm). What it leaves out: weather, screens,
doubles, and the rarer abilities and items. Close fights are for the emulator.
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
              "ITEM_DRAGON_FANG": "DRAGON", "ITEM_BLACK_GLASSES": "DARK"}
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
    power, mtype, split = mv["power"], mv["type"], mv["split"]
    if power <= 1 or split == "STATUS":
        return [0] * 16
    eff = effectiveness(mtype, d["types"], d.get("ability", ""))
    if eff == 0:
        return [0] * 16
    phys = split == "PHYSICAL"
    ak, dk = ("atk", "defn") if phys else ("spa", "spd")
    atk, dfn = a["stats"][ak], d["stats"][dk]
    sa, sd = a.get("stages", {}).get(ak, 0), d.get("stages", {}).get(dk, 0)
    if crit:
        sa, sd = max(sa, 0), min(sd, 0)
    atk, dfn = _stage(atk, sa), _stage(dfn, sd)
    abil, item = a.get("ability", ""), a.get("item")
    if phys and abil in ("ABILITY_HUGE_POWER", "ABILITY_PURE_POWER"):
        atk *= 2
    if phys and abil == "ABILITY_HUSTLE":
        atk = atk * 3 // 2
    if phys and abil == "ABILITY_GUTS" and a.get("status"):
        atk = atk * 3 // 2
    if phys and item == "ITEM_CHOICE_BAND":
        atk = atk * 3 // 2
    if item == "ITEM_LIGHT_BALL" and a["species"] == "SPECIES_PIKACHU" and not phys:
        atk *= 2
    if item == "ITEM_THICK_CLUB" and a["species"] in ("SPECIES_CUBONE", "SPECIES_MAROWAK") and phys:
        atk *= 2
    if d.get("ability") == "ABILITY_THICK_FAT" and mtype in ("FIRE", "ICE"):
        atk //= 2
    if TYPE_ITEMS.get(item) == mtype:
        power = power * 11 // 10
    if PINCH.get(abil) == mtype and a.get("hp", 1) * 3 <= a.get("max_hp", 1):
        power = power * 3 // 2
    base = (2 * a["level"] // 5 + 2) * power * atk // max(1, dfn) // 50
    if phys and a.get("status") == "brn" and abil != "ABILITY_GUTS":
        base //= 2
    base += 2
    if crit:
        base *= 2
    if mtype in a["types"]:
        base = base * 3 // 2
    base = int(base * eff)
    return [max(1, base * r // 100) for r in range(85, 101)]


def mean_damage(data, a, d, move) -> float:
    """Expected damage of one use: the mean roll times accuracy, with Gen 3's 1/16 critical hits."""
    mv = data.moves[move]
    acc = (mv["acc"] or 100) / 100
    normal = sum(damage_rolls(data, a, d, move)) / 16
    crit = sum(damage_rolls(data, a, d, move, crit=True)) / 16
    return acc * (normal * 15 / 16 + crit / 16)
