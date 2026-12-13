"""A battle between the player's team and a boss, played as a careful player would.

Each turn both sides pick an action, the faster (priority first) acts first,
damage is a random roll with Gen 3 critical hits and accuracy (calc.py).

The player:
- attacks with the move most likely to knock the foe out, else the one doing
  the most damage on average;
- uses its status and set-up moves when they pay off (see _choose): sleep,
  paralysis, Toxic, burns, confusion, Leech Seed, stat boosts, recovery,
  Reflect and Light Screen, weather, entry hazards, Haze, Taunt and the
  stat-lowering moves;
- uses items from its bag when the rules allow them (bag=None: none): heals
  a Pokemon that would be knocked out and that a heal saves, cures sleep,
  freezing and the status that hurts, and uses X items when it's safe;
- when the boss sends in a Pokemon, switches to a clearly better match if it
  can take the hit it switches into; mid-fight, switches out a Pokemon that
  would be knocked out this turn without knocking the foe out first, if
  another can take the hit and do better.
The boss's AI picks its strongest move most of the time, uses its status,
set-up and field moves (by chance, when they would do something), uses its
bag's healing items when a Pokemon is low, switches by Gen 3's rules (to an
absorbing ability, or to a Pokemon that's immune to or resists the player's
last move and hits back super effectively), and sends in its most suitable
Pokemon after a faint.

Both sides: the held items (Leftovers, the berries, Quick Claw, Focus Band,
King's Rock, Shell Bell, Choice Band's lock...), weather and the weather
abilities, screens, Safeguard, Stealth Rock, Spikes, Toxic Spikes, Sticky
Web, Tailwind, the status abilities (Insomnia, Limber, Natural Cure, Shed
Skin, Static...), Sturdy, Truant and Speed Boost.

    won, fainted = fight(data, team, foes, boss_items, rng, bag=None)
fainted lists, for each of the player's Pokemon, whether it fainted.
"""
from __future__ import annotations

import math

import calc

LAST = {"turns": 0}  # the last fight's length, for the reports

# --- move effects -------------------------------------------------------------------------------
SLEEP = {"EFFECT_SLEEP"}
PARA = {"EFFECT_PARALYZE"}
TOXIC = {"EFFECT_TOXIC"}
POISON = {"EFFECT_POISON"}
BURN = {"EFFECT_WILL_O_WISP"}
CONFUSE = {"EFFECT_CONFUSE", "EFFECT_TEETER_DANCE"}
SWAGGER = {"EFFECT_SWAGGER": {"atk": 2}, "EFFECT_FLATTER": {"spa": 1}}
RECOVER = {"EFFECT_RESTORE_HP", "EFFECT_SOFTBOILED", "EFFECT_MORNING_SUN", "EFFECT_SYNTHESIS", "EFFECT_MOONLIGHT"}
SUN_HEAL = {"EFFECT_MORNING_SUN", "EFFECT_SYNTHESIS", "EFFECT_MOONLIGHT"}
SETUP = {"EFFECT_CALM_MIND": {"spa": 1, "spd": 1}, "EFFECT_SPECIAL_ATTACK_UP_2": {"spa": 2},
         "EFFECT_SPECIAL_ATTACK_UP": {"spa": 1}, "EFFECT_DRAGON_DANCE": {"atk": 1, "spe": 1},
         "EFFECT_BULK_UP": {"atk": 1, "defn": 1}, "EFFECT_ATTACK_UP_2": {"atk": 2}, "EFFECT_ATTACK_UP": {"atk": 1},
         "EFFECT_SPEED_UP_2": {"spe": 2}, "EFFECT_SPECIAL_DEFENSE_UP_2": {"spd": 2},
         "EFFECT_DEFENSE_UP_2": {"defn": 2}, "EFFECT_DEFENSE_UP": {"defn": 1}, "EFFECT_DEFENSE_CURL": {"defn": 1},
         "EFFECT_COSMIC_POWER": {"defn": 1, "spd": 1}, "EFFECT_EVASION_UP": {"eva": 1},
         "EFFECT_MINIMIZE": {"eva": 1}, "EFFECT_BELLY_DRUM": {"atk": 12}, "EFFECT_CURSE": {"atk": 1, "defn": 1, "spe": -1}}
# EFFECT_HACK_STAT_SET moves, as sHackMoveStatChanges has them
STAT_SET = {"MOVE_QUIVER_DANCE": {"spa": 1, "spd": 1, "spe": 1},
            "MOVE_SHELL_SMASH": {"atk": 2, "spa": 2, "spe": 2, "defn": -1, "spd": -1},
            "MOVE_COIL": {"atk": 1, "defn": 1, "acc": 1}, "MOVE_HONE_CLAWS": {"atk": 1, "acc": 1},
            "MOVE_WORK_UP": {"atk": 1, "spa": 1}, "MOVE_COTTON_GUARD": {"defn": 3}}
# stat changes after a hit, on the user (the same table, plus the Gen 3 ones)
SELF_AFTER = {"MOVE_CLOSE_COMBAT": {"defn": -1, "spd": -1}, "MOVE_HAMMER_ARM": {"spe": -1},
              "MOVE_FLAME_CHARGE": {"spe": 1}, "MOVE_TRAILBLAZE": {"spe": 1}, "MOVE_CHARGE_BEAM": {"spa": 1},
              "MOVE_DRAGON_ASCENT": {"defn": -1, "spd": -1}, "MOVE_FELL_STINGER": {"atk": 3},
              "MOVE_OVERHEAT": {"spa": -2}, "MOVE_PSYCHO_BOOST": {"spa": -2}, "MOVE_SUPERPOWER": {"atk": -1, "defn": -1}}
LOWER = {"EFFECT_DEFENSE_DOWN_2": {"defn": -2}, "EFFECT_DEFENSE_DOWN": {"defn": -1}, "EFFECT_SPEED_DOWN_2": {"spe": -2},
         "EFFECT_SPEED_DOWN": {"spe": -1}, "EFFECT_ATTACK_DOWN": {"atk": -1}, "EFFECT_ATTACK_DOWN_2": {"atk": -2},
         "EFFECT_SPECIAL_DEFENSE_DOWN_2": {"spd": -2}, "EFFECT_SPECIAL_ATTACK_DOWN_2": {"spa": -2},
         "EFFECT_ACCURACY_DOWN": {"acc": -1}, "EFFECT_EVASION_DOWN": {"eva": -1},
         "EFFECT_TICKLE": {"atk": -1, "defn": -1}}
SCREENS = {"EFFECT_REFLECT": "reflect", "EFFECT_LIGHT_SCREEN": "light_screen", "EFFECT_SAFEGUARD": "safeguard"}
WEATHER = {"EFFECT_RAIN_DANCE": "rain", "EFFECT_SUNNY_DAY": "sun", "EFFECT_SANDSTORM": "sand", "EFFECT_HAIL": "hail"}
WEATHER_ABILITY = {"ABILITY_DRIZZLE": "rain", "ABILITY_DROUGHT": "sun", "ABILITY_SAND_STREAM": "sand",
                   "ABILITY_SNOW_WARNING": "hail"}
HAZARD_MOVES = {"MOVE_STEALTH_ROCK": "rock", "MOVE_SPIKES": "spikes", "MOVE_TOXIC_SPIKES": "tspikes",
                "MOVE_STICKY_WEB": "web"}
HAZARD_MAX = {"rock": 1, "spikes": 3, "tspikes": 2, "web": 1}
FIXED = {"EFFECT_LEVEL_DAMAGE", "EFFECT_SONICBOOM", "EFFECT_DRAGON_RAGE", "EFFECT_SUPER_FANG", "EFFECT_PSYWAVE"}
EXPECTED_HITS = {"EFFECT_MULTI_HIT": 3.0, "EFFECT_DOUBLE_HIT": 2.0, "EFFECT_TWINEEDLE": 2.0}

HEALS = {"ITEM_FULL_RESTORE": 9999, "ITEM_MAX_POTION": 9999, "ITEM_HYPER_POTION": 200, "ITEM_SUPER_POTION": 50,
         "ITEM_POTION": 20, "ITEM_FRESH_WATER": 50, "ITEM_SODA_POP": 60, "ITEM_LEMONADE": 80, "ITEM_MOOMOO_MILK": 100,
         "ITEM_ENERGY_POWDER": 50, "ITEM_ENERGY_ROOT": 200, "ITEM_BERRY_JUICE": 20}
ALL_STATUS = {"slp", "par", "psn", "tox", "brn", "frz", "confuse"}
CURES = {"ITEM_FULL_HEAL": ALL_STATUS, "ITEM_HEAL_POWDER": ALL_STATUS, "ITEM_FULL_RESTORE": ALL_STATUS,
         "ITEM_LAVA_COOKIE": ALL_STATUS, "ITEM_AWAKENING": {"slp"}, "ITEM_PARALYZE_HEAL": {"par"},
         "ITEM_ANTIDOTE": {"psn", "tox"}, "ITEM_BURN_HEAL": {"brn"}, "ITEM_ICE_HEAL": {"frz"}}
X_ITEMS = {"ITEM_X_ATTACK": {"atk": 1}, "ITEM_X_DEFEND": {"defn": 1}, "ITEM_X_SPEED": {"spe": 1},
           "ITEM_X_SPECIAL": {"spa": 1}, "ITEM_X_ACCURACY": {"acc": 1}, "ITEM_DIRE_HIT": {"focus": 1}}
STATUS_BERRY = {"ITEM_CHERI_BERRY": {"par"}, "ITEM_CHESTO_BERRY": {"slp"}, "ITEM_PECHA_BERRY": {"psn", "tox"},
                "ITEM_RAWST_BERRY": {"brn"}, "ITEM_ASPEAR_BERRY": {"frz"}, "ITEM_PERSIM_BERRY": {"confuse"},
                "ITEM_LUM_BERRY": ALL_STATUS}
HP_BERRY = {"ITEM_SITRUS_BERRY": 30, "ITEM_ORAN_BERRY": 10, "ITEM_BERRY_JUICE": 20}
PINCH_BERRY = {"ITEM_LIECHI_BERRY": "atk", "ITEM_GANLON_BERRY": "defn", "ITEM_SALAC_BERRY": "spe",
               "ITEM_PETAYA_BERRY": "spa", "ITEM_APICOT_BERRY": "spd"}
NO_SLEEP = {"ABILITY_INSOMNIA", "ABILITY_VITAL_SPIRIT"}
STATUS_ABILITY = {"par": {"ABILITY_LIMBER"}, "psn": {"ABILITY_IMMUNITY"}, "tox": {"ABILITY_IMMUNITY"},
                  "brn": {"ABILITY_WATER_VEIL"}, "frz": {"ABILITY_MAGMA_ARMOR"}, "slp": NO_SLEEP}
# Gen 3: no paralysis immunity for Electric types
IMMUNE_STATUS = {"brn": ("FIRE",), "frz": ("ICE",), "psn": ("POISON", "STEEL"), "tox": ("POISON", "STEEL")}
CONTACT_STATUS = {"ABILITY_STATIC": "par", "ABILITY_FLAME_BODY": "brn", "ABILITY_POISON_POINT": "psn"}
NO_LOWER = {"ABILITY_CLEAR_BODY", "ABILITY_WHITE_SMOKE"}


class Field:
    """The weather (turns: -1 for an ability's, which lasts), each side's screens and hazards, Tailwind."""

    def __init__(self):
        self.weather, self.weather_turns = "", 0
        self.screens = [{}, {}]  # side -> {"reflect": turns left, ...}
        self.hazards = [{}, {}]  # side -> {"rock": 1, "spikes": layers, ...}: on that side, hurting its Pokemon
        self.tailwind = [0, 0]
        self.trick_room = 0

    def set_weather(self, w: str, turns: int = 5) -> bool:
        if self.weather == w:
            return False
        self.weather, self.weather_turns = w, turns
        return True


class Battler:
    def __init__(self, data, mon: dict, moves):
        self.d = data
        self.mon = dict(mon)
        self.moves = [m for m in moves if m in data.moves] or ["MOVE_STRUGGLE"]
        self.max_hp = mon["max_hp"]
        self.hp = mon.get("hp", self.max_hp)
        self.side, self.field = 0, None
        self.reset()

    def reset(self):
        """Between battles: stages and volatile states go, status stays (healed at a center)."""
        self.stages = {}
        self.status, self.sleep, self.toxic = "", 0, 0
        self.volatile()

    def volatile(self):
        self.disabled, self.disable_turns, self.last_move, self.flinched = None, 0, None, False
        self.seeded, self.yawn, self.taunt, self.lock, self.focus, self.truant = False, 0, 0, None, 0, False
        self.confused, self.cursed = 0, False
        self.sub, self.protecting, self.protect_streak, self.encore, self.passing, self.forced_out = 0, False, 0, 0, \
            False, False

    def view(self) -> dict:
        v = dict(self.mon)
        v["hp"], v["max_hp"], v["stages"], v["status"], v["focus"] = (self.hp, self.max_hp, self.stages,
                                                                     self.status, self.focus)
        if self.field:
            v["weather"] = self.field.weather
            v["screens"] = tuple(self.field.screens[self.side])
        return v

    def speed(self) -> int:
        s = self.mon["stats"]["spe"]
        w = self.field.weather if self.field else ""
        ab = self.mon.get("ability", "")
        if (ab == "ABILITY_SWIFT_SWIM" and w == "rain") or (ab == "ABILITY_CHLOROPHYLL" and w == "sun") \
                or (ab == "ABILITY_SAND_RUSH" and w == "sand"):
            s *= 2
        s = calc._stage(s, self.stages.get("spe", 0))
        if self.mon.get("badges", 0) >= 3:
            s = s * 110 // 100
        if self.mon.get("item") == "ITEM_MACHO_BRACE":
            s //= 2
        if self.status == "par" and ab != "ABILITY_QUICK_FEET":
            s //= 4
        if ab == "ABILITY_QUICK_FEET" and self.status:
            s = s * 15 // 10
        if self.field and self.field.tailwind[self.side]:
            s *= 2
        return s

    def boost(self, changes: dict, by_foe: bool = False) -> bool:
        ab = self.mon.get("ability", "")
        changed = False
        for k, v in changes.items():
            if k == "focus":
                changed |= not self.focus
                self.focus = 1
                continue
            if by_foe and v < 0 and (ab in NO_LOWER or (ab == "ABILITY_HYPER_CUTTER" and k == "atk")
                                     or (ab == "ABILITY_KEEN_EYE" and k == "acc")):
                continue
            if ab == "ABILITY_SIMPLE":
                v *= 2
            if ab == "ABILITY_CONTRARY":
                v = -v
            new = max(-6, min(6, self.stages.get(k, 0) + v))
            changed |= new != self.stages.get(k, 0)
            self.stages[k] = new
        if self.mon.get("item") == "ITEM_WHITE_HERB" and any(v < 0 for v in self.stages.values()):
            self.stages = {k: max(0, v) for k, v in self.stages.items()}
            self.mon["item"] = None
        return changed

    @property
    def name(self):
        return self.mon["species"][8:]


# --- damage -------------------------------------------------------------------------------------
def rolls(d, a: Battler, f: Battler, m: str, crit: bool = False) -> list:
    """The 16 damage rolls, the fixed-damage moves included."""
    mv = d.moves[m]
    e = mv["effect"]
    if e in FIXED:
        if calc.effectiveness(mv["type"], f.mon["types"]) == 0:
            return [0] * 16
        lv = a.mon["level"]
        if e == "EFFECT_LEVEL_DAMAGE":
            return [lv] * 16
        if e == "EFFECT_SONICBOOM":
            return [20] * 16
        if e == "EFFECT_DRAGON_RAGE":
            return [40] * 16
        if e == "EFFECT_SUPER_FANG":
            return [max(1, f.hp // 2)] * 16
        return sorted(max(1, lv * (r * 10 // 15 + 5) // 10) for r in range(16))  # Psywave: 0.5x-1.5x
    return calc.damage_rolls(d, a.view(), f.view(), m, crit)


def mean(d, a: Battler, f: Battler, m: str) -> float:
    mv = d.moves[m]
    if mv["effect"] in FIXED:
        return calc.hit_chance(d, a.view(), f.view(), m) * sum(rolls(d, a, f, m)) / 16
    n = EXPECTED_HITS.get(mv["effect"], 1)
    if n > 2 and a.mon.get("ability") == "ABILITY_SKILL_LINK":
        n = 5
    return calc.mean_damage(d, a.view(), f.view(), m) * n


def _usable(a: Battler) -> list:
    if a.lock and a.lock in a.moves:
        return [a.lock]
    if a.encore and a.last_move in a.moves:
        return [a.last_move]
    ms = [m for m in a.moves if m != a.disabled]
    if a.taunt:
        ms = [m for m in ms if _damaging(a.d, m)]
    return ms or ["MOVE_STRUGGLE"]


def _damaging(d, m: str) -> bool:
    mv = d.moves[m]
    return mv["split"] != "STATUS" and (mv["power"] > 1 or mv["effect"] in FIXED or mv["effect"] in
                                        ("EFFECT_HIDDEN_POWER", "EFFECT_RETURN", "EFFECT_FRUSTRATION",
                                         "EFFECT_FLAIL", "EFFECT_LOW_KICK")
                                        or m in ("MOVE_GYRO_BALL", "MOVE_ELECTRO_BALL", "MOVE_HEAVY_SLAM",
                                                 "MOVE_HEAT_CRASH"))


def _max_hit(d, a: Battler, f: Battler) -> int:
    return max([max(rolls(d, a, f, m)) * (2 if d.moves[m]["effect"] in EXPECTED_HITS else 1)
                for m in _usable(a) if _damaging(d, m)] or [0])


def _max_mean(d, a: Battler, f: Battler) -> float:
    return max([mean(d, a, f, m) for m in _usable(a) if _damaging(d, m)] or [0.0])


def _best_move(d, a: Battler, f: Battler) -> str:
    best, key = None, (-1, -1.0)
    for m in _usable(a):
        if not _damaging(d, m):
            continue
        r = rolls(d, a, f, m)
        acc = calc.hit_chance(d, a.view(), f.view(), m)
        ko = acc if r[0] >= f.hp else 0.0
        k = (ko, mean(d, a, f, m))
        if k > key:
            best, key = m, k
    return best or _usable(a)[0]


def turns_to_ko(d, a: Battler, f: Battler, m: str = None) -> float:
    m = m or _best_move(d, a, f)
    dm = mean(d, a, f, m) if _damaging(d, m) else 0
    return math.ceil(f.hp / dm) if dm > 0 else 99


# --- status -------------------------------------------------------------------------------------
def can_status(f: Battler, st: str) -> bool:
    if f.status or (f.field and "safeguard" in f.field.screens[f.side]):
        return False
    if any(t in f.mon["types"] for t in IMMUNE_STATUS.get(st, ())):
        return False
    return f.mon.get("ability", "") not in STATUS_ABILITY.get(st, ())


def _status(f: Battler, st: str, rng=None, by=None) -> bool:
    if not can_status(f, st):
        return False
    f.status = st
    if st == "slp":
        f.sleep = rng.randint(2, 5) if rng else 3
        if f.mon.get("ability") == "ABILITY_EARLY_BIRD":
            f.sleep = max(1, f.sleep // 2)
    if st == "tox":
        f.toxic = 1
    if by is not None and f.mon.get("ability") == "ABILITY_SYNCHRONIZE" and st in ("par", "psn", "tox", "brn"):
        _status(by, "psn" if st == "tox" else st)
    _status_berry(f)
    return True


def _confuse(f: Battler, rng) -> bool:
    if f.confused or f.mon.get("ability") == "ABILITY_OWN_TEMPO":
        return False
    f.confused = rng.randint(2, 5)
    _status_berry(f)
    return True


def _status_berry(b: Battler):
    cures = STATUS_BERRY.get(b.mon.get("item"))
    if not cures:
        return
    if b.status in cures:
        b.status, b.sleep, b.toxic = "", 0, 0
        b.mon["item"] = None
    elif b.confused and "confuse" in cures:
        b.confused = 0
        b.mon["item"] = None


def _can_act(a: Battler, rng) -> bool:
    if a.mon.get("ability") == "ABILITY_TRUANT":
        a.truant = not a.truant
        if not a.truant:
            return False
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
             "EFFECT_POISON_HIT": "psn", "EFFECT_BADLY_POISON_HIT": "tox", "EFFECT_CONFUSE_HIT": "confuse",
             "EFFECT_FLINCH_HIT": "flinch", "EFFECT_FLINCH_MINIMIZE_HIT": "flinch", "EFFECT_TRI_ATTACK": "tri",
             "EFFECT_BLAZE_KICK": "brn", "EFFECT_POISON_TAIL": "psn", "EFFECT_THUNDER": "par",
             "EFFECT_TWINEEDLE": "psn", "EFFECT_SPEED_DOWN_HIT": {"spe": -1},
             "EFFECT_SPECIAL_DEFENSE_DOWN_HIT": {"spd": -1}, "EFFECT_SPECIAL_ATTACK_DOWN_HIT": {"spa": -1},
             "EFFECT_DEFENSE_DOWN_HIT": {"defn": -1}, "EFFECT_ATTACK_DOWN_HIT": {"atk": -1},
             "EFFECT_ACCURACY_DOWN_HIT": {"acc": -1}}
SELF_SECONDARY = {"EFFECT_ATTACK_UP_HIT": {"atk": 1}, "EFFECT_DEFENSE_UP_HIT": {"defn": 1},
                  "EFFECT_ALL_STATS_UP_HIT": {"atk": 1, "defn": 1, "spe": 1, "spa": 1, "spd": 1}}
DRAIN = {"EFFECT_ABSORB": 2, "EFFECT_DREAM_EATER": 2}
RECOIL = {"EFFECT_RECOIL": 4, "EFFECT_DOUBLE_EDGE": 3}


def hits(effect: str, rng, ability: str = "") -> int:
    """Multi-hit moves: Gen 3 gives 2 or 3 hits 3/8 of the time each, 4 or 5 1/8 each."""
    if effect == "EFFECT_MULTI_HIT":
        return 5 if ability == "ABILITY_SKILL_LINK" else rng.choice((2, 2, 2, 3, 3, 3, 4, 5))
    if effect in ("EFFECT_DOUBLE_HIT", "EFFECT_TWINEEDLE"):
        return 2
    return 1


def _damage(f: Battler, dmg: int, rng) -> int:
    """Take a hit: Sturdy (from full HP) and Focus Band hold at 1 HP. Returns the damage done."""
    if dmg >= f.hp:
        if f.mon.get("ability") == "ABILITY_STURDY" and f.hp == f.max_hp:
            dmg = f.hp - 1
        elif f.mon.get("item") == "ITEM_FOCUS_BAND" and rng.random() < 0.1:
            dmg = f.hp - 1
    dmg = min(dmg, f.hp)
    f.hp -= dmg
    return dmg


def _indirect(b: Battler, dmg: int):
    if b.mon.get("ability") != "ABILITY_MAGIC_GUARD" and b.hp:
        b.hp = max(0, b.hp - max(1, dmg))


def _heal(b: Battler, amount: int):
    if b.hp:
        b.hp = min(b.max_hp, b.hp + max(1, amount))


def _hit(d, a: Battler, f: Battler, move: str, rng, first: bool = False) -> None:
    mv = d.moves[move]
    if not _can_act(a, rng):
        return
    a.last_move = move
    if a.mon.get("item") == "ITEM_CHOICE_BAND":
        a.lock = move
    e = mv["effect"]
    fld = a.field
    on_foe = mv["target"] not in ("MOVE_TARGET_USER", "MOVE_TARGET_OPPONENTS_FIELD")
    if e != "EFFECT_PROTECT":
        a.protect_streak = 0
    if on_foe and f.protecting and "FLAG_PROTECT_AFFECTED" in mv["flags"]:
        return
    if on_foe and f.sub and not _damaging(d, move) and e not in ("EFFECT_ROAR", "EFFECT_HAZE"):
        return  # a substitute blocks status moves
    if on_foe and mv["acc"] and rng.random() >= calc.hit_chance(d, a.view(), f.view(), move):
        if e == "EFFECT_RECOIL_IF_MISS":
            _indirect(a, a.max_hp // 2)
        return
    types = f.mon["types"]
    if e == "EFFECT_PROTECT":
        if rng.random() < 1 / (2 ** a.protect_streak):
            a.protecting = True
            a.protect_streak += 1
        else:
            a.protect_streak = 0
    elif e == "EFFECT_SUBSTITUTE":
        if not a.sub and a.hp > a.max_hp // 4:
            a.hp -= a.max_hp // 4
            a.sub = a.max_hp // 4
    elif e == "EFFECT_BATON_PASS":
        a.passing = True
    elif e == "EFFECT_ENCORE":
        if f.last_move and not f.encore and f.last_move != "MOVE_ENCORE":
            f.encore = rng.randint(2, 6)
    elif e == "EFFECT_ROAR":
        if f.mon.get("ability") != "ABILITY_SUCTION_CUPS":
            f.forced_out = True
    elif move == "MOVE_TRICK_ROOM" and fld:
        fld.trick_room = 0 if fld.trick_room else 5
    elif e in SLEEP:
        _status(f, "slp", rng)
    elif e == "EFFECT_YAWN":
        if can_status(f, "slp") and not f.yawn:
            f.yawn = 2
    elif e in PARA:
        if not (mv["type"] == "ELECTRIC" and calc.effectiveness("ELECTRIC", types, f.mon.get("ability", "")) == 0):
            _status(f, "par", rng, by=a)
    elif e in TOXIC:
        _status(f, "tox", rng, by=a)
    elif e in POISON:
        _status(f, "psn", rng, by=a)
    elif e in BURN:
        _status(f, "brn", rng, by=a)
    elif e in CONFUSE:
        _confuse(f, rng)
    elif e in SWAGGER:
        f.boost(SWAGGER[e])
        _confuse(f, rng)
    elif e in RECOVER:
        w = fld.weather if fld else ""
        frac = (2 / 3 if w == "sun" else 1 / 4 if w else 1 / 2) if e in SUN_HEAL else 1 / 2
        _heal(a, int(a.max_hp * frac))
    elif e == "EFFECT_REST":
        if a.hp < a.max_hp and a.mon.get("ability", "") not in NO_SLEEP:
            a.hp, a.status, a.sleep, a.toxic = a.max_hp, "slp", 3, 0
            _status_berry(a)
    elif e == "EFFECT_BELLY_DRUM":
        if a.hp > a.max_hp // 2:
            a.hp -= a.max_hp // 2
            a.boost({"atk": 12})
    elif e == "EFFECT_CURSE" and "GHOST" in a.mon["types"]:
        a.hp = max(0, a.hp - a.max_hp // 2)
        f.cursed = True
    elif e in SETUP:
        a.boost(SETUP[e])
    elif move in STAT_SET:
        a.boost(STAT_SET[move])
    elif e == "EFFECT_FOCUS_ENERGY":
        a.focus = 1
    elif e in LOWER:
        f.boost(LOWER[e], by_foe=True)
    elif e == "EFFECT_HAZE":
        a.stages, f.stages = {}, {}
    elif e == "EFFECT_TAUNT":
        if not f.taunt:
            f.taunt = 3
    elif e == "EFFECT_LEECH_SEED":
        if "GRASS" not in types:
            f.seeded = True
    elif e in SCREENS and fld:
        fld.screens[a.side].setdefault(SCREENS[e], 5)
    elif e in WEATHER and fld:
        fld.set_weather(WEATHER[e])
    elif (move in HAZARD_MOVES or e == "EFFECT_SPIKES") and fld:
        h = HAZARD_MOVES.get(move, "spikes")
        side = fld.hazards[1 - a.side]
        side[h] = min(HAZARD_MAX[h], side.get(h, 0) + 1)
    elif move == "MOVE_TAILWIND" and fld:
        fld.tailwind[a.side] = fld.tailwind[a.side] or 4
    elif move == "MOVE_DEFOG" and fld:
        fld.hazards = [{}, {}]
        fld.screens[f.side] = {}
        f.boost({"eva": -1}, by_foe=True)
    elif e == "EFFECT_DISABLE":
        if f.last_move and not f.disabled:
            f.disabled, f.disable_turns = f.last_move, rng.randint(2, 5)
    elif _damaging(d, move):
        if not any(rolls(d, a, f, move)):
            return
        dealt = 0
        for _ in range(hits(e, rng, a.mon.get("ability", ""))):
            crit = e not in FIXED and rng.random() < calc.crit_odds(d, a.view(), move) and \
                f.mon.get("ability") not in ("ABILITY_BATTLE_ARMOR", "ABILITY_SHELL_ARMOR")
            dmg = rng.choice(rolls(d, a, f, move, crit))
            if f.sub:
                f.sub = max(0, f.sub - dmg)
                dealt += dmg
                continue
            dealt += _damage(f, dmg, rng)
            _berry(f)
            if f.hp == 0:
                break
        if e in DRAIN:
            _heal(a, dealt // DRAIN[e])
        if e in RECOIL and a.mon.get("ability") != "ABILITY_ROCK_HEAD":
            _indirect(a, dealt // RECOIL[e])
        if a.mon.get("item") == "ITEM_SHELL_BELL" and dealt:
            _heal(a, dealt // 8)
        if e == "EFFECT_RAPID_SPIN" and fld:
            fld.hazards[a.side] = {}
            a.seeded = False
        if "FLAG_MAKES_CONTACT" in mv["flags"] and a.hp:
            fab = f.mon.get("ability", "")
            if fab in ("ABILITY_ROUGH_SKIN", "ABILITY_IRON_BARBS"):
                _indirect(a, a.max_hp // 16)
            elif fab in CONTACT_STATUS and rng.random() < 1 / 3:
                _status(a, CONTACT_STATUS[fab], rng)
            elif fab == "ABILITY_EFFECT_SPORE" and rng.random() < 0.1:
                _status(a, rng.choice(("slp", "par", "psn")), rng)
        if move in SELF_AFTER:
            a.boost(SELF_AFTER[move])
        if f.hp == 0 or f.sub:
            return
        chance = (mv["chance"] or 0) * (2 if a.mon.get("ability") == "ABILITY_SERENE_GRACE" else 1)
        if a.mon.get("ability") == "ABILITY_SHEER_FORCE" and chance:
            return
        sec = SECONDARY.get(e)
        if sec and f.mon.get("ability") != "ABILITY_SHIELD_DUST" and rng.random() * 100 < chance:
            if sec == "confuse":
                _confuse(f, rng)
            elif sec == "flinch":
                if f.mon.get("ability") != "ABILITY_INNER_FOCUS":
                    f.flinched = first  # only works on a target that hasn't moved yet this turn
            elif sec == "tri":
                _status(f, rng.choice(("par", "brn", "frz")), rng)
            elif isinstance(sec, dict):
                f.boost(sec, by_foe=True)
            else:
                _status(f, sec, rng, by=a)
        elif e in SELF_SECONDARY and rng.random() * 100 < chance:
            a.boost(SELF_SECONDARY[e])
        elif sec != "flinch" and a.mon.get("item") in ("ITEM_KINGS_ROCK", "ITEM_RAZOR_FANG") \
                and "FLAG_KINGS_ROCK_AFFECTED" in mv["flags"] and rng.random() < 0.1 \
                and f.mon.get("ability") != "ABILITY_INNER_FOCUS":
            f.flinched = first


def _berry(b: Battler):
    """The HP berries (Gen 3: a fixed amount once, at half HP or less) and the pinch berries (a quarter)."""
    item = b.mon.get("item")
    if not b.hp:
        return
    if item in HP_BERRY and b.hp * 2 <= b.max_hp:
        _heal(b, HP_BERRY[item])
        b.mon["item"] = None
    elif item in PINCH_BERRY and b.hp * 4 <= b.max_hp:
        b.boost({PINCH_BERRY[item]: 1})
        b.mon["item"] = None
    elif item == "ITEM_LANSAT_BERRY" and b.hp * 4 <= b.max_hp:
        b.focus = 1
        b.mon["item"] = None


def _end_of_turn(b: Battler, other: Battler, rng):
    if b.hp == 0:
        return
    fld = b.field
    w = fld.weather if fld else ""
    ab = b.mon.get("ability", "")
    if w == "sand" and not set(b.mon["types"]) & {"ROCK", "GROUND", "STEEL"} and ab not in (
            "ABILITY_SAND_VEIL", "ABILITY_SAND_RUSH", "ABILITY_SAND_FORCE", "ABILITY_OVERCOAT"):
        _indirect(b, b.max_hp // 16)
    if w == "hail" and "ICE" not in b.mon["types"] and ab not in ("ABILITY_ICE_BODY", "ABILITY_OVERCOAT"):
        _indirect(b, b.max_hp // 16)
    if w == "rain" and ab in ("ABILITY_RAIN_DISH", "ABILITY_DRY_SKIN"):
        _heal(b, b.max_hp // (8 if ab == "ABILITY_DRY_SKIN" else 16))
    if w == "hail" and ab == "ABILITY_ICE_BODY":
        _heal(b, b.max_hp // 16)
    if b.mon.get("item") == "ITEM_LEFTOVERS":
        _heal(b, b.max_hp // 16)
    if b.seeded and other.hp:
        before = b.hp
        _indirect(b, b.max_hp // 8)
        _heal(other, before - b.hp)
    if ab == "ABILITY_POISON_HEAL" and b.status in ("psn", "tox"):
        _heal(b, b.max_hp // 8)
    elif b.status == "brn":
        _indirect(b, b.max_hp // 8)
    elif b.status == "tox":
        _indirect(b, b.max_hp * b.toxic // 16)
        b.toxic += 1
    elif b.status == "psn":
        _indirect(b, b.max_hp // 8)
    if b.cursed:
        _indirect(b, b.max_hp // 4)
    if b.status and ab == "ABILITY_SHED_SKIN" and rng.random() < 1 / 3:
        b.status, b.sleep, b.toxic = "", 0, 0
    b.flinched = False
    b.protecting = False
    if b.encore:
        b.encore -= 1
    if b.yawn:
        b.yawn -= 1
        if not b.yawn:
            _status(b, "slp", rng)
    if b.taunt:
        b.taunt -= 1
    if b.disabled:
        b.disable_turns -= 1
        if b.disable_turns <= 0:
            b.disabled = None
    if ab == "ABILITY_SPEED_BOOST":
        b.boost({"spe": 1})
    _berry(b)
    _status_berry(b)


def _field_turn(fld: Field):
    if fld.weather and fld.weather_turns > 0:
        fld.weather_turns -= 1
        if not fld.weather_turns:
            fld.weather = ""
    for side in (0, 1):
        for k in list(fld.screens[side]):
            fld.screens[side][k] -= 1
            if fld.screens[side][k] <= 0:
                del fld.screens[side][k]
        if fld.tailwind[side]:
            fld.tailwind[side] -= 1
    if fld.trick_room:
        fld.trick_room -= 1


# --- switching ----------------------------------------------------------------------------------
def _matchup(d, b: Battler, f: Battler) -> float:
    dealt = _max_mean(d, b, f) / max(1, f.hp)
    taken = _max_mean(d, f, b) / max(1, b.hp)
    return min(dealt, 2) * (1.25 if b.speed() > f.speed() else 1) - min(taken, 2)


def _grounded(b: Battler) -> bool:
    return "FLYING" not in b.mon["types"] and b.mon.get("ability") != "ABILITY_LEVITATE"


def _enter(b: Battler, other: Battler) -> Battler:
    """A Pokemon comes in: its stages and volatile states start fresh, the hazards on its side hit
    it, its weather ability starts the weather, and Intimidate lowers the other side's Attack."""
    b.stages = {}
    b.volatile()
    fld = b.field
    if fld:
        hz = fld.hazards[b.side]
        magic = b.mon.get("ability") == "ABILITY_MAGIC_GUARD"
        if hz.get("rock") and not magic:
            b.hp = max(0, b.hp - max(1, int(b.max_hp * calc.effectiveness("ROCK", b.mon["types"])) // 8))
        if _grounded(b):
            if hz.get("spikes") and not magic:
                b.hp = max(0, b.hp - max(1, b.max_hp // (8, 6, 4)[hz["spikes"] - 1]))
            if hz.get("tspikes"):
                if "POISON" in b.mon["types"]:
                    del hz["tspikes"]
                else:
                    _status(b, "tox" if hz["tspikes"] >= 2 else "psn")
            if hz.get("web"):
                b.boost({"spe": -1}, by_foe=True)
        w = WEATHER_ABILITY.get(b.mon.get("ability", ""))
        if w and b.hp:
            fld.set_weather(w, -1)
    if b.hp and b.mon.get("ability") == "ABILITY_INTIMIDATE" and other.hp:
        other.boost({"atk": -1}, by_foe=True)
    return b


def _leave(b: Battler):
    if b.mon.get("ability") == "ABILITY_NATURAL_CURE":
        b.status, b.sleep, b.toxic = "", 0, 0
    b.toxic = 1 if b.status == "tox" else 0


ABSORB = {"FIRE": "ABILITY_FLASH_FIRE", "WATER": "ABILITY_WATER_ABSORB", "ELECTRIC": "ABILITY_VOLT_ABSORB"}


def _has_se(d, f: Battler, a: Battler) -> bool:
    return any(_damaging(d, m) and calc.effectiveness(calc.move_type(d, f.mon, m), a.mon["types"],
                                                      a.mon.get("ability", "")) > 1 for m in f.moves)


def _foe_switch(d, foe: Battler, bench, me: Battler, last, rng):
    """Gen 3's ShouldSwitch (battle_ai_switch_items.c), for one boss Pokemon after the player's
    last landed move `last`: to an absorbing ability, or to a Pokemon the move can't touch (1 in 2)
    or that resists it (1 in 3) and hits back super effectively. None: it stays in."""
    if not bench or not last or not _damaging(d, last):
        return None
    mtype = calc.move_type(d, me.mon, last)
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
    return max(bench, key=lambda b: _max_mean(d, b, me))


# --- the player's choices -----------------------------------------------------------------------
def _with_stages(b: Battler, changes: dict) -> dict:
    old = dict(b.stages)
    b.boost(changes)
    return old


def _status_value(d, me: Battler, foe: Battler, m: str, n_ko: float, safe: bool, foe_bench: int) -> float:
    """What a status or set-up move is worth this turn, against attacking (1.0). 0: not worth it."""
    mv = d.moves[m]
    e = mv["effect"]
    acc = calc.hit_chance(d, me.view(), foe.view(), m) if mv["acc"] else 1.0
    fld = me.field
    foe_best = _best_move(d, foe, me)
    foe_mean = mean(d, foe, me, foe_best) if _damaging(d, foe_best) else 0.0
    asleep = foe.status == "frz" or (foe.status == "slp" and foe.sleep >= 2)
    calm = asleep or foe_mean * 3 < me.hp  # the foe can't do much to it while it sets up
    if e in SLEEP and can_status(foe, "slp") and n_ko >= 2 and (safe or _outspeeds(me, foe)):
        return 3.0 * acc
    if e == "EFFECT_YAWN" and can_status(foe, "slp") and not foe.yawn and n_ko >= 3 and safe:
        return 1.5
    if e in PARA and can_status(foe, "par") and n_ko >= 2 and safe and foe.speed() > me.speed() \
            and foe.speed() // 4 < me.speed() \
            and not (mv["type"] == "ELECTRIC" and calc.effectiveness("ELECTRIC", foe.mon["types"]) == 0):
        return 2.2 * acc
    if e in TOXIC and can_status(foe, "tox") and n_ko >= 3 and safe:
        return (1.6 + 0.8 * any(d.moves[x]["effect"] in RECOVER for x in foe.moves)) * acc
    if e in POISON and can_status(foe, "psn") and n_ko >= 4 and safe:
        return 1.1 * acc
    if e in BURN and can_status(foe, "brn") and n_ko >= 2 and safe and d.moves[foe_best]["split"] == "PHYSICAL":
        return 2.2 * acc
    if e in CONFUSE and not foe.confused and foe.mon.get("ability") != "ABILITY_OWN_TEMPO" and n_ko >= 3 and safe:
        return 1.2 * acc
    if e == "EFFECT_LEECH_SEED" and not foe.seeded and "GRASS" not in foe.mon["types"] and n_ko >= 3 and safe:
        return 1.4 * acc
    if e in SETUP or m in STAT_SET or e == "EFFECT_FOCUS_ENERGY":
        ch = SETUP.get(e) or STAT_SET.get(m) or {"focus": 1}
        if e == "EFFECT_BELLY_DRUM" and me.hp * 2 <= me.max_hp + 2:
            return 0.0
        if not calm or (e == "EFFECT_CURSE" and "GHOST" in me.mon["types"]):
            return 0.0
        best_now = _best_move(d, me, foe)
        before_ko, before_taken = turns_to_ko(d, me, foe, best_now), _max_mean(d, foe, me)
        before_fast = me.speed() > foe.speed()
        old, oldf = _with_stages(me, ch), me.focus
        after_ko, after_taken = turns_to_ko(d, me, foe), _max_mean(d, foe, me)
        after_fast = me.speed() > foe.speed()
        me.stages, me.focus = old, oldf
        gain = (before_ko - after_ko) + (after_fast and not before_fast) * 1.0
        gain += (before_taken - after_taken) / max(1, me.hp) * 3
        if foe_bench:
            gain *= 1.3  # the boost carries on to the next Pokemon
        return 0.8 + gain if gain > 0.3 else 0.0
    if e in RECOVER and me.hp * 2 < me.max_hp and foe_mean < me.max_hp * 0.4:
        return 2.5
    if e == "EFFECT_REST" and me.hp * 5 < me.max_hp * 2 and foe_mean * 3 < me.max_hp:
        return 1.5
    if e in SCREENS and fld and SCREENS[e] not in fld.screens[me.side] and safe:
        kind = SCREENS[e]
        if kind == "safeguard":
            return 0.9 if any(d.moves[x]["effect"] in SLEEP | PARA | TOXIC | BURN for x in foe.moves) else 0.0
        want = "PHYSICAL" if kind == "reflect" else "SPECIAL"
        if d.moves[foe_best]["split"] == want and (n_ko >= 2 or foe_bench):
            return 1.3 + 0.2 * foe_bench
    if e in WEATHER and fld and fld.weather != WEATHER[e] and safe and n_ko >= 2:
        old = fld.weather
        mine = _max_mean(d, me, foe) - _max_mean(d, foe, me)
        fld.weather = WEATHER[e]
        after = _max_mean(d, me, foe) - _max_mean(d, foe, me)
        fld.weather = old
        if after > mine * 1.15 + 5:
            return 1.2
    if (m in HAZARD_MOVES or e == "EFFECT_SPIKES") and fld and foe_bench >= 2 and safe:
        h = HAZARD_MOVES.get(m, "spikes")
        if fld.hazards[foe.side].get(h, 0) < HAZARD_MAX[h]:
            return {"rock": 1.4, "spikes": 1.1, "tspikes": 0.9, "web": 0.7}[h] + 0.1 * foe_bench
    if m == "MOVE_TAILWIND" and fld and not fld.tailwind[me.side] and foe.speed() > me.speed() and safe:
        return 1.2
    if e in LOWER and n_ko >= 3 and safe and foe.mon.get("ability") not in NO_LOWER:
        old = _with_stages(foe, LOWER[e])
        after_ko, after_taken = turns_to_ko(d, me, foe), _max_mean(d, foe, me)
        foe.stages = old
        gain = (n_ko - after_ko) + (foe_mean - after_taken) / max(1, me.hp) * 2
        return 0.7 + gain if gain > 0.4 else 0.0
    if e == "EFFECT_HAZE" and sum(v for v in foe.stages.values() if v > 0) >= 2:
        return 2.0
    if e == "EFFECT_ROAR" and foe_bench and (sum(v for v in foe.stages.values() if v > 0) >= 2
                                             or (fld and fld.hazards[foe.side] and n_ko >= 2)):
        return 1.8 if sum(v for v in foe.stages.values() if v > 0) >= 2 else 1.1
    if e == "EFFECT_SUBSTITUTE" and not me.sub and me.hp > me.max_hp * 0.55 and foe_mean < me.max_hp / 4 \
            and (any(d.moves[x]["split"] == "STATUS" for x in foe.moves) or any(
                (d.moves[x]["effect"] in SETUP or x in STAT_SET) for x in me.moves)):
        return 1.5
    if e == "EFFECT_PROTECT" and not me.protect_streak and (
            (foe.status in ("psn", "tox", "brn") or foe.seeded) and n_ko >= 2
            or me.mon.get("ability") == "ABILITY_SPEED_BOOST" and not me.stages.get("spe")):
        return 1.3
    if e == "EFFECT_ENCORE" and not foe.encore and foe.last_move and not _damaging(d, foe.last_move) \
            and me.speed() > foe.speed():
        return 1.6
    if e == "EFFECT_BATON_PASS" and sum(v for v in me.stages.values() if v > 0) >= 2 and not safe:
        return 2.0  # hand the boosts on before it's knocked out
    if m == "MOVE_DEFOG" and fld and (fld.hazards[me.side] or fld.screens[foe.side]) and safe:
        return 1.2 + 0.3 * bool(fld.screens[foe.side])
    if m == "MOVE_TRICK_ROOM" and fld and not fld.trick_room and foe.speed() > me.speed() * 1.2 and safe:
        return 1.3
    if e == "EFFECT_TAUNT" and not foe.taunt and n_ko >= 3 and safe and any(
            d.moves[x]["split"] == "STATUS" for x in foe.moves):
        return 1.1
    return 0.0


def _bag_choice(d, me: Battler, foe: Battler, bag, safe: bool, ko_first: bool, n_ko: float):
    """An item worth using now, or None. Using one takes the turn."""
    if not bag:
        return None
    have = [i for i, n in bag.items() if n > 0]
    if not have:
        return None
    foe_max = _max_hit(d, foe, me)
    foe_mean = _max_mean(d, foe, me)
    # cure what stops it acting, or what's hurting it
    bad = None
    if (me.status == "slp" and me.sleep >= 2) or me.status == "frz":
        bad = me.status
    elif me.status == "par" and foe.speed() > me.speed() and foe.speed() <= me.mon["stats"]["spe"]:
        bad = "par"
    elif me.status == "tox" and me.toxic >= 3 and n_ko >= 2:
        bad = "tox"
    elif me.status == "brn" and me.mon["stats"]["atk"] > me.mon["stats"]["spa"]:
        bad = "brn"
    elif me.confused >= 2 and n_ko >= 2:
        bad = "confuse"
    if bad and safe:
        cures = sorted((i for i in have if bad in CURES.get(i, ()) and i != "ITEM_FULL_RESTORE"),
                       key=lambda i: len(CURES[i]))
        if cures:
            return cures[0]
    # heal one that would be knocked out, when the heal saves it and outpaces the damage
    if not safe and not ko_first:
        for item in sorted((i for i in have if i in HEALS), key=lambda i: HEALS[i]):
            after = min(me.max_hp, me.hp + HEALS[item])
            if after > foe_max and after - me.hp > foe_mean * 1.1:
                return item
    # X items: like a set-up move, when the foe can't do much
    if safe and foe_mean * 3 < me.hp:
        best = _best_move(d, me, foe)
        stat = "atk" if d.moves[best]["split"] == "PHYSICAL" else "spa"
        for item in have:
            ch = X_ITEMS.get(item)
            if not ch or "focus" in ch:
                continue
            k = next(iter(ch))
            if k in (stat, "spe") and me.stages.get(k, 0) < 2:
                was_fast = me.speed() > foe.speed()
                old = _with_stages(me, ch)
                after, fast = turns_to_ko(d, me, foe), me.speed() > foe.speed()
                me.stages = old
                if after < n_ko or (k == "spe" and fast and not was_fast):
                    return item
    return None


def _use_item(me: Battler, item: str, bag: dict):
    bag[item] -= 1
    if item in HEALS:
        _heal(me, HEALS[item])
    cures = CURES.get(item, ())
    if me.status in cures:
        me.status, me.sleep, me.toxic = "", 0, 0
    if "confuse" in cures:
        me.confused = 0
    if item in X_ITEMS:
        me.boost(X_ITEMS[item])


def _choose(d, me: Battler, foe: Battler, foe_bench: int, bag):
    """The player's action this turn: ("move", m) or ("item", i)."""
    atk = _best_move(d, me, foe)
    foe_move = _best_move(d, foe, me)
    fast = (d.moves[atk]["priority"], _outspeeds(me, foe)) > (d.moves[foe_move]["priority"], not _outspeeds(me, foe))
    safe = _max_hit(d, foe, me) < me.hp
    ko_now = _damaging(d, atk) and rolls(d, me, foe, atk)[0] >= foe.hp \
        and calc.hit_chance(d, me.view(), foe.view(), atk) >= 0.9
    if ko_now and (fast or safe):
        return "move", atk
    n_ko = turns_to_ko(d, me, foe, atk)
    item = _bag_choice(d, me, foe, bag, safe, ko_now and fast, n_ko)
    if item:
        return "item", item
    best, val = atk, 1.0
    for m in _usable(me):
        if _damaging(d, m):
            continue
        v = _status_value(d, me, foe, m, n_ko, safe, foe_bench)
        if v > val:
            best, val = m, v
    return "move", best


# --- the boss's choices -------------------------------------------------------------------------
STATUS_OF = {**{x: "par" for x in PARA}, **{x: "tox" for x in TOXIC}, **{x: "psn" for x in POISON},
             **{x: "brn" for x in BURN}}


def _foe_move(d, f: Battler, a: Battler, rng, player_bench: int) -> str:
    """The boss AI: heal when low, put the target to sleep or status it, set up when safe, lay
    hazards and screens now and then, else attack (its strongest move most of the time)."""
    eff = {m: d.moves[m]["effect"] for m in _usable(f)}
    threat = _max_hit(d, a, f) / max(1, f.hp)
    fld = f.field
    for m, e in eff.items():
        if e in RECOVER and f.hp * 2 < f.max_hp and rng.random() < 0.6:
            return m
        if e == "EFFECT_REST" and f.hp * 3 < f.max_hp and rng.random() < 0.5:
            return m
    if not a.status:
        for m, e in eff.items():
            if e in SLEEP and can_status(a, "slp") and rng.random() < 0.6:
                return m
            if e == "EFFECT_YAWN" and can_status(a, "slp") and not a.yawn and rng.random() < 0.4:
                return m
        for m, e in eff.items():
            st = STATUS_OF.get(e)
            if st and can_status(a, st) and rng.random() < 0.4:
                return m
    for m, e in eff.items():
        if e in CONFUSE and not a.confused and rng.random() < 0.25:
            return m
        if e == "EFFECT_DISABLE" and a.last_move and not a.disabled and rng.random() < 0.3:
            return m
        if e == "EFFECT_LEECH_SEED" and not a.seeded and "GRASS" not in a.mon["types"] and rng.random() < 0.4:
            return m
        if fld and e in SCREENS and SCREENS[e] not in fld.screens[f.side] and rng.random() < 0.4:
            return m
        if fld and e in WEATHER and fld.weather != WEATHER[e] and rng.random() < 0.4:
            return m
        if fld and (m in HAZARD_MOVES or e == "EFFECT_SPIKES") and player_bench and rng.random() < 0.5:
            h = HAZARD_MOVES.get(m, "spikes")
            if fld.hazards[a.side].get(h, 0) < HAZARD_MAX[h]:
                return m
        if e == "EFFECT_HAZE" and sum(v for v in a.stages.values() if v > 0) >= 2 and rng.random() < 0.6:
            return m
        if e in LOWER and rng.random() < 0.15 and a.stages.get(next(iter(LOWER[e])), 0) > -2:
            return m
    for m, e in eff.items():
        ch = SETUP.get(e) or STAT_SET.get(m)
        if ch and threat < 0.4 and max(f.stages.get(k, 0) for k in ch) < 2 and rng.random() < 0.6:
            return m
    dmg = sorted(((mean(d, f, a, m), m) for m in eff if _damaging(d, m)), reverse=True)
    if dmg and dmg[0][0] > 0 and rng.random() < 0.8:
        return dmg[0][1]
    return rng.choice(list(eff))


def _order_key(d, b: Battler, m: str, rng):
    quick = b.mon.get("item") == "ITEM_QUICK_CLAW" and rng.random() < 0.2
    sp = b.speed()
    if b.field and b.field.trick_room:
        sp = -sp
    return (d.moves[m]["priority"], quick, sp, rng.random())


def _outspeeds(a: Battler, f: Battler) -> bool:
    if a.field and a.field.trick_room:
        return a.speed() < f.speed()
    return a.speed() > f.speed()


# --- the fight ----------------------------------------------------------------------------------
def fight(d, team, foes, items, rng, bag=None, max_turns=300):
    """team and foes: Battlers. items: the boss's bag. bag: the player's {item: count}, or None for
    the no-items rule; used items come out of it."""
    items = list(items)
    fld = Field()
    for b in team:
        b.side, b.field = 0, fld
    for f in foes:
        f.side, f.field = 1, fld
    alive = [b for b in team if b.hp > 0]
    if not alive:
        return False, [True for _ in team]
    foe = foes[0]
    me = max(alive, key=lambda b: _matchup(d, b, foe))
    _enter(me, foe)
    _enter(foe, me)
    state = {"foe": foe, "last": None, "new": True}  # last: the player's last move to land on the boss's Pokemon

    def next_foe() -> bool:
        while state["foe"].hp == 0:
            bench = [f for f in foes if f.hp > 0]
            if not bench:
                return False
            state["foe"], state["last"], state["new"] = _enter(_replacement(d, bench, me), me), None, True
        return True

    for _turn in range(max_turns):
        LAST["turns"] = _turn
        alive = [b for b in team if b.hp > 0]
        if not alive:
            return False, [b.hp == 0 for b in team]
        if not next_foe():
            return True, [b.hp == 0 for b in team]
        foe = state["foe"]
        # the player: switch, use an item or move
        action, what = None, None
        if state["new"] or me.hp == 0:
            best = max(alive, key=lambda b: _matchup(d, b, foe))
            if me.hp == 0:
                me = _enter(best, foe)  # a fainted Pokemon's replacement comes in for free
                if me.hp == 0:
                    continue
            elif best is not me and _matchup(d, best, foe) > _matchup(d, me, foe) + 0.5 \
                    and _max_hit(d, foe, best) < best.hp * 0.6:
                _leave(me)
                me, action = _enter(best, foe), "switch"
            state["new"] = False
        if action is None:
            danger = _max_hit(d, foe, me) >= me.hp
            my = _best_move(d, me, foe)
            ko_first = me.speed() > foe.speed() and _damaging(d, my) and min(rolls(d, me, foe, my)) >= foe.hp
            if danger and not ko_first and not _bag_choice(d, me, foe, bag, False, False, 9):
                others = [b for b in alive if b is not me and _max_hit(d, foe, b) < b.hp * 0.6]
                if others:
                    best = max(others, key=lambda b: _matchup(d, b, foe))
                    if _matchup(d, best, foe) > _matchup(d, me, foe):
                        _leave(me)
                        me, action = _enter(best, foe), "switch"
        if me.hp == 0:
            continue
        if action is None:
            action, what = _choose(d, me, foe, len([f for f in foes if f.hp > 0 and f is not foe]), bag)
        if action == "item":
            _use_item(me, what, bag)
        # the boss's turn: switch (Gen 3's rules), heal when low, else its move
        bench = [f for f in foes if f.hp > 0 and f is not foe]
        incoming = _foe_switch(d, foe, bench, me, state["last"], rng) if action == "move" else None
        if incoming is not None:
            _leave(foe)
            foe = state["foe"] = _enter(incoming, me)
            state["last"], state["new"] = None, True
            if foe.hp:
                _hit(d, me, foe, what, rng)  # the switch takes the boss's turn: the player hits the new one
                if _damaging(d, what):
                    state["last"] = what
        else:
            heal = None
            if foe.hp * 4 < foe.max_hp and items and rng.random() < 0.5:
                heal = items.pop(0)
            foe_move = _foe_move(d, foe, me, rng, len([b for b in team if b.hp > 0 and b is not me]))
            if action != "move":
                if heal:
                    _heal(foe, HEALS.get(heal, 20))
                else:
                    _hit(d, foe, me, foe_move, rng)
            else:
                order = [(me, foe, what), (foe, me, foe_move)]
                if _order_key(d, foe, foe_move, rng) > _order_key(d, me, what, rng):
                    order.reverse()
                for k, (a, t, m) in enumerate(order):
                    if a.hp == 0 or t.hp == 0:
                        continue
                    if a is foe and heal:
                        _heal(foe, HEALS.get(heal, 20))
                        continue
                    _hit(d, a, t, m, rng, first=k == 0)
                    if a is me and _damaging(d, m):
                        state["last"] = m
        # Roar and Whirlwind force a switch; Baton Pass hands the stages and substitute on
        if foe.hp and (foe.forced_out or foe.passing):
            bench = [f for f in foes if f.hp > 0 and f is not foe]
            if bench:
                keep = (dict(foe.stages), foe.sub, foe.focus) if foe.passing else None
                _leave(foe)
                foe = state["foe"] = _enter(rng.choice(bench) if foe.forced_out else _replacement(d, bench, me), me)
                if keep:
                    foe.stages, foe.sub, foe.focus = keep
                state["last"], state["new"] = None, True
            foe.forced_out = foe.passing = False
        if me.hp and (me.forced_out or me.passing):
            others = [b for b in team if b.hp > 0 and b is not me]
            if others:
                keep = (dict(me.stages), me.sub, me.focus) if me.passing else None
                _leave(me)
                me = _enter(rng.choice(others) if me.forced_out else max(others, key=lambda b: _matchup(d, b, foe)),
                            foe)
                if keep:
                    me.stages, me.sub, me.focus = keep
            me.forced_out = me.passing = False
        _end_of_turn(me, foe, rng)
        _end_of_turn(foe, me, rng)
        _field_turn(fld)
        if foe.hp == 0 and not next_foe():
            return True, [b.hp == 0 for b in team]
    return False, [b.hp == 0 for b in team]
