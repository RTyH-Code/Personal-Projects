#!/usr/bin/env python3
"""Boss teams, built the HeartGold QoL+Hard way (R33 on).

    python3 tools/hack/boss_teams.py [--check]

The rules (see HACK_NOTES.md, Trainers):
- Kanto Pokemon first; another region's only where the leader's type has nothing in Kanto.
- Teams grow: Brock 3, Misty 4, Lt. Surge 4, Erika 5, Koga 5, then six for Sabrina, Blaine,
  Giovanni, each of the Elite Four and the Champion.
- Every Pokemon holds an item and has a chosen set. Items are dependable ones (berries,
  type boosters, Leftovers...), not luck (Quick Claw, Bright Powder, Focus Band, King's Rock).
- Every move is one the Pokemon can learn at its level: level-up, a TM/HM, a move tutor
  (the original ones or the hack's modern tutor) or an egg move.

From Koga on (as from HeartGold's fifth gym) bosses also get a nature and EVs, and may get a
chosen ability: a fifth entry, dict(nature="ADAMANT", evs=dict(atk=252, spe=252, hp=4),
ability="INTIMIDATE"). EVs follow the game's limits (255 a stat, 510 in all); the ability must
be one of the species' three.

TEAMS maps a party label to [(species, level, item, [moves], {extras})]; it replaces the whole party,
which becomes a TrainerMonItemCustomMoves party (trainers.h is updated to match). Batches are
added release by release; re-running is harmless. --check only validates.
"""
import os
import re
import sys

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(R, "tools", "hack", "balance"))
from data import Data  # noqa: E402

STATS = ("hp", "atk", "defn", "spe", "spa", "spd")  # the order of TrainerMonItemCustomMoves.evs
LUCK = {"QUICK_CLAW", "BRIGHT_POWDER", "FOCUS_BAND", "KINGS_ROCK", "LAX_INCENSE"}

TEAMS = {}


def team(label, *mons):
    TEAMS[label] = list(mons)


# ---------------------------------------------------------------- batch 1 (R33): Brock, Misty, Lt. Surge, early rivals
for st, ace in (("Squirtle", ("SQUIRTLE", ["TACKLE", "TAIL_WHIP", "WATER_GUN"])),
                ("Bulbasaur", ("BULBASAUR", ["TACKLE", "GROWL", "VINE_WHIP"])),
                ("Charmander", ("CHARMANDER", ["SCRATCH", "GROWL", "EMBER"]))):
    team(f"RivalRoute22Early{st}",
         ("PIDGEY", 10, "ORAN_BERRY", ["TACKLE", "SAND_ATTACK", "GUST"]),
         (ace[0], 10, "ORAN_BERRY", ace[1]))

team("LeaderBrock",
     ("GEODUDE", 13, "ORAN_BERRY", ["ROCK_TOMB", "BULLDOZE", "DEFENSE_CURL", "TACKLE"]),
     ("RHYHORN", 13, "HARD_STONE", ["ROCK_TOMB", "BULLDOZE", "TAIL_WHIP", "TACKLE"]),
     ("ONIX", 16, "ORAN_BERRY", ["ROCK_TOMB", "DRAGON_BREATH", "CURSE", "TACKLE"]))

CERULEAN = [("PIDGEOTTO", 20, "SHARP_BEAK", ["AERIAL_ACE", "QUICK_ATTACK", "SAND_ATTACK", "WHIRLWIND"]),
            ("ABRA", 18, "ORAN_BERRY", ["PSYSHOCK", "THUNDER_WAVE", "REFLECT"]),
            ("RATTATA", 17, "ORAN_BERRY", ["HYPER_FANG", "QUICK_ATTACK", "BITE", "TAIL_WHIP"])]
team("RivalCeruleanSquirtle", *CERULEAN, ("SQUIRTLE", 21, "ORAN_BERRY", ["WATER_PULSE", "BITE", "RAPID_SPIN", "WITHDRAW"]))
team("RivalCeruleanBulbasaur", *CERULEAN,
     ("BULBASAUR", 21, "ORAN_BERRY", ["RAZOR_LEAF", "SLEEP_POWDER", "POISON_POWDER", "LEECH_SEED"]))
team("RivalCeruleanCharmander", *CERULEAN,
     ("CHARMANDER", 21, "ORAN_BERRY", ["FIRE_FANG", "DRAGON_BREATH", "SLASH", "SMOKESCREEN"]))

team("LeaderMisty",
     ("PSYDUCK", 19, "ORAN_BERRY", ["WATER_PULSE", "CONFUSION", "DISABLE", "AERIAL_ACE"]),
     ("GOLDEEN", 20, "MYSTIC_WATER", ["HORN_ATTACK", "WATER_PULSE", "SUPERSONIC", "AGILITY"]),
     ("STARYU", 20, "ORAN_BERRY", ["WATER_PULSE", "SWIFT", "THUNDER_WAVE", "RAPID_SPIN"]),
     ("STARMIE", 23, "SITRUS_BERRY", ["WATER_PULSE", "POWER_GEM", "SWIFT", "THUNDER_WAVE"]))

ANNE = [("PIDGEOTTO", 22, "SHARP_BEAK", ["AERIAL_ACE", "TWISTER", "QUICK_ATTACK", "SAND_ATTACK"]),
        ("RATICATE", 18, "ORAN_BERRY", ["HYPER_FANG", "BITE", "QUICK_ATTACK", "FLAME_WHEEL"]),
        ("KADABRA", 21, "ORAN_BERRY", ["PSYBEAM", "SHOCK_WAVE", "REFLECT", "THUNDER_WAVE"])]
team("RivalSsAnneSquirtle", *ANNE, ("WARTORTLE", 23, "SITRUS_BERRY", ["WATER_PULSE", "BITE", "RAPID_SPIN", "PROTECT"]))
team("RivalSsAnneBulbasaur", *ANNE,
     ("IVYSAUR", 23, "SITRUS_BERRY", ["SEED_BOMB", "SLEEP_POWDER", "LEECH_SEED", "POISON_POWDER"]))
team("RivalSsAnneCharmander", *ANNE,
     ("CHARMELEON", 23, "SITRUS_BERRY", ["FIRE_FANG", "DRAGON_BREATH", "SLASH", "SMOKESCREEN"]))

team("LeaderLtSurge",
     ("VOLTORB", 24, "ORAN_BERRY", ["SHOCK_WAVE", "SWIFT", "LIGHT_SCREEN", "SCREECH"]),
     ("MAGNEMITE", 24, "MAGNET", ["SHOCK_WAVE", "FLASH_CANNON", "THUNDER_WAVE", "REFLECT"]),
     ("PIKACHU", 25, "MAGNET", ["SHOCK_WAVE", "QUICK_ATTACK", "TRAILBLAZE", "NUZZLE"]),
     ("RAICHU", 28, "SITRUS_BERRY", ["DISCHARGE", "TRAILBLAZE", "BRICK_BREAK", "THUNDER_WAVE"]))


# ---------------------------------------------------------------- checks and writing

# ---------------------------------------------------------------- batch 2 (R34): Erika, Koga, Sabrina, Giovanni, mid rivals
def ev(**kw):
    """An EV spread, e.g. ev(spa=252, spe=252, hp=4)."""
    return kw


def tuned(nature, evs, ability=None):
    out = dict(nature=nature, evs=evs)
    if ability:
        out["ability"] = ability
    return out


team("LeaderErika",
     ("TANGELA", 31, "SITRUS_BERRY", ["GIGA_DRAIN", "ANCIENT_POWER", "LEECH_SEED", "PROTECT"]),
     ("WEEPINBELL", 31, "POISON_BARB", ["SEED_BOMB", "ACID_SPRAY", "KNOCK_OFF", "STUN_SPORE"]),
     ("EXEGGCUTE", 32, "ORAN_BERRY", ["GIGA_DRAIN", "PSYSHOCK", "LEECH_SEED", "REFLECT"]),
     ("VICTREEBEL", 33, "MIRACLE_SEED", ["SEED_BOMB", "POISON_JAB", "SUCKER_PUNCH", "SWORDS_DANCE"]),
     ("VILEPLUME", 35, "SITRUS_BERRY", ["GIGA_DRAIN", "SLUDGE_BOMB", "SLEEP_POWDER", "MOONBLAST"]))

# Natures and EVs from Koga on (HeartGold QoL+Hard gives them from its fifth gym).
team("LeaderKoga",
     ("KOFFING", 36, "SITRUS_BERRY", ["SLUDGE_BOMB", "DARK_PULSE", "WILL_O_WISP", "TOXIC_SPIKES"],
      tuned("BOLD", ev(hp=252, defn=252, spd=4), "LEVITATE")),
     ("MUK", 36, "LEFTOVERS", ["POISON_JAB", "SHADOW_PUNCH", "DRAIN_PUNCH", "CURSE"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4), "POISON_TOUCH")),
     ("VENOMOTH", 37, "SILVER_POWDER", ["BUG_BUZZ", "SLUDGE_BOMB", "QUIVER_DANCE", "STUN_SPORE"],
      tuned("MODEST", ev(spa=252, spe=252, hp=4), "TINTED_LENS")),
     ("GOLBAT", 37, "ORAN_BERRY", ["ACROBATICS", "POISON_FANG", "BITE", "TAUNT"],
      tuned("JOLLY", ev(atk=252, spe=252, hp=4), "INNER_FOCUS")),
     ("WEEZING", 41, "POISON_BARB", ["SLUDGE_BOMB", "SHADOW_BALL", "FLAMETHROWER", "WILL_O_WISP"],
      tuned("MODEST", ev(hp=252, spa=252, spd=4), "LEVITATE")))

team("LeaderSabrina",
     ("MR_MIME", 41, "LEFTOVERS", ["PSYSHOCK", "DAZZLING_GLEAM", "LIGHT_SCREEN", "REFLECT"],
      tuned("TIMID", ev(spa=252, spe=252, hp=4), "FILTER")),
     ("HYPNO", 41, "SITRUS_BERRY", ["PSYCHIC", "FIRE_PUNCH", "DRAIN_PUNCH", "THUNDER_WAVE"],
      tuned("CALM", ev(hp=252, spd=252, defn=4), "INSOMNIA")),
     ("JYNX", 42, "NEVER_MELT_ICE", ["ICE_BEAM", "PSYSHOCK", "FOCUS_BLAST", "FAKE_OUT"],
      tuned("TIMID", ev(spa=252, spe=252, hp=4))),
     ("SLOWBRO", 42, "LEFTOVERS", ["SCALD", "PSYCHIC", "SLACK_OFF", "THUNDER_WAVE"],
      tuned("BOLD", ev(hp=252, defn=252, spd=4), "REGENERATOR")),
     ("EXEGGUTOR", 43, "SITRUS_BERRY", ["ENERGY_BALL", "PSYCHIC", "SLUDGE_BOMB", "LEECH_SEED"],
      tuned("MODEST", ev(hp=252, spa=252, spd=4), "HARVEST")),
     ("ALAKAZAM", 47, "TWISTED_SPOON", ["PSYCHIC", "SHADOW_BALL", "DAZZLING_GLEAM", "CALM_MIND"],
      tuned("TIMID", ev(spa=252, spe=252, hp=4), "MAGIC_GUARD")))

# Team Rocket's Giovanni: the Game Corner hideout (before Koga), then Silph Co.
team("BossGiovanni",
     ("ONIX", 29, "HARD_STONE", ["ROCK_SLIDE", "DIG", "CURSE", "STEALTH_ROCK"]),
     ("RHYHORN", 28, "ORAN_BERRY", ["BULLDOZE", "ROCK_SLIDE", "HORN_ATTACK", "SCARY_FACE"]),
     ("KANGASKHAN", 33, "SITRUS_BERRY", ["BODY_SLAM", "SUCKER_PUNCH", "BRICK_BREAK", "FAKE_OUT"]))

team("BossGiovanni2",
     ("NIDOKING", 43, "SOFT_SAND", ["EARTH_POWER", "SLUDGE_BOMB", "ICE_BEAM", "THUNDERBOLT"],
      tuned("MODEST", ev(spa=252, spe=252, hp=4), "SHEER_FORCE")),
     ("KANGASKHAN", 40, "SITRUS_BERRY", ["BODY_SLAM", "SUCKER_PUNCH", "CRUNCH", "FAKE_OUT"],
      tuned("ADAMANT", ev(atk=252, spe=252, hp=4), "SCRAPPY")),
     ("RHYDON", 43, "HARD_STONE", ["EARTHQUAKE", "ROCK_SLIDE", "ICE_FANG", "SWORDS_DANCE"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4), "LIGHTNING_ROD")),
     ("NIDOQUEEN", 47, "SITRUS_BERRY", ["EARTH_POWER", "SLUDGE_BOMB", "ICE_BEAM", "TOXIC_SPIKES"],
      tuned("MODEST", ev(hp=252, spa=252, spd=4), "SHEER_FORCE")))

# The rival in the Pokemon Tower (before Koga: no natures yet). Shared Pokemon first.
TOWER = {"PIDGEOTTO": ("SHARP_BEAK", ["AERIAL_ACE", "QUICK_ATTACK", "STEEL_WING", "ROOST"]),
         "GROWLITHE": ("CHARCOAL", ["FIRE_FANG", "BITE", "THUNDER_FANG", "ROAR"]),
         "EXEGGCUTE": ("ORAN_BERRY", ["GIGA_DRAIN", "CONFUSION", "LEECH_SEED", "HYPNOSIS"]),
         "GYARADOS": ("ORAN_BERRY", ["WATERFALL", "BITE", "ICE_FANG", "SCARY_FACE"]),
         "KADABRA": ("TWISTED_SPOON", ["PSYBEAM", "SHOCK_WAVE", "REFLECT", "CALM_MIND"])}
for st, order, ace in (
        ("Squirtle", (("PIDGEOTTO", 29), ("GROWLITHE", 26), ("EXEGGCUTE", 25), ("KADABRA", 25)),
         ("WARTORTLE", 29, "SITRUS_BERRY", ["WATER_PULSE", "BITE", "ICE_SPINNER", "PROTECT"])),
        ("Bulbasaur", (("PIDGEOTTO", 29), ("GYARADOS", 26), ("GROWLITHE", 25), ("KADABRA", 25)),
         ("IVYSAUR", 29, "SITRUS_BERRY", ["SEED_BOMB", "VENOSHOCK", "SLEEP_POWDER", "LEECH_SEED"])),
        ("Charmander", (("PIDGEOTTO", 29), ("EXEGGCUTE", 26), ("GYARADOS", 25), ("KADABRA", 25)),
         ("CHARMELEON", 29, "SITRUS_BERRY", ["FIRE_FANG", "DRAGON_BREATH", "SLASH", "ROCK_SLIDE"]))):
    team(f"RivalPokemonTower{st}", *[(sp, lv) + TOWER[sp] for sp, lv in order], ace)

# The rival in Silph Co. (Sabrina's stretch: natures and EVs). Growlithe and Exeggcute have evolved.
SILPH = {"PIDGEOT": ("SHARP_BEAK", ["BRAVE_BIRD", "QUICK_ATTACK", "STEEL_WING", "ROOST"],
                     tuned("JOLLY", ev(atk=252, spe=252, hp=4))),
         "ARCANINE": ("CHARCOAL", ["FLARE_BLITZ", "CRUNCH", "WILD_CHARGE", "EXTREME_SPEED"],
                      tuned("ADAMANT", ev(atk=252, spe=252, hp=4), "INTIMIDATE")),
         "EXEGGUTOR": ("MIRACLE_SEED", ["ENERGY_BALL", "EXTRASENSORY", "LEECH_SEED", "SYNTHESIS"],
                       tuned("MODEST", ev(hp=252, spa=252, spd=4))),
         "GYARADOS": ("LEFTOVERS", ["WATERFALL", "CRUNCH", "AQUA_TAIL", "EARTHQUAKE"],
                      tuned("ADAMANT", ev(atk=252, spe=252, hp=4), "INTIMIDATE")),
         "ALAKAZAM": ("TWISTED_SPOON", ["PSYCHIC", "SHADOW_BALL", "ENERGY_BALL", "RECOVER"],
                      tuned("TIMID", ev(spa=252, spe=252, hp=4), "MAGIC_GUARD"))}
for st, order, ace in (
        ("Squirtle", (("PIDGEOT", 43), ("ARCANINE", 44), ("EXEGGUTOR", 40), ("ALAKAZAM", 40)),
         ("BLASTOISE", 46, "SITRUS_BERRY", ["SURF", "ICE_BEAM", "DARK_PULSE", "RAPID_SPIN"],
          tuned("MODEST", ev(hp=252, spa=252, spd=4)))),
        ("Bulbasaur", (("PIDGEOT", 43), ("GYARADOS", 44), ("ARCANINE", 40), ("ALAKAZAM", 40)),
         ("VENUSAUR", 46, "SITRUS_BERRY", ["ENERGY_BALL", "SLUDGE_BOMB", "SLEEP_POWDER", "SYNTHESIS"],
          tuned("MODEST", ev(hp=252, spa=252, spd=4)))),
        ("Charmander", (("PIDGEOT", 43), ("EXEGGUTOR", 44), ("GYARADOS", 40), ("ALAKAZAM", 40)),
         ("CHARIZARD", 46, "SITRUS_BERRY", ["FLAMETHROWER", "AIR_SLASH", "DRAGON_PULSE", "FOCUS_BLAST"],
          tuned("TIMID", ev(spa=252, spe=252, hp=4))))):
    team(f"RivalSilph{st}", *[(sp, lv) + SILPH[sp] for sp, lv in order], ace)



# ---------------------------------------------------------------- batch 3 (R35): Blaine, Giovanni, the rival before the League
team("LeaderBlaine",
     ("NINETALES", 46, "SITRUS_BERRY", ["FLAMETHROWER", "EXTRASENSORY", "WILL_O_WISP", "HEX"],
      tuned("TIMID", ev(spa=252, spe=252, hp=4))),
     ("RAPIDASH", 46, "CHARCOAL", ["FLARE_BLITZ", "WILD_CHARGE", "DRILL_RUN", "AGILITY"],
      tuned("JOLLY", ev(atk=252, spe=252, hp=4), "FLASH_FIRE")),
     ("FLAREON", 46, "LEFTOVERS", ["FLARE_BLITZ", "QUICK_ATTACK", "BITE", "IRON_TAIL"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4))),
     ("MAGMAR", 47, "SITRUS_BERRY", ["FLAMETHROWER", "THUNDER_PUNCH", "FOCUS_BLAST", "CONFUSE_RAY"],
      tuned("MODEST", ev(spa=252, spe=252, hp=4))),
     ("CHARIZARD", 47, "SITRUS_BERRY", ["FLAMETHROWER", "AIR_SLASH", "DRAGON_PULSE", "ROOST"],
      tuned("TIMID", ev(spa=252, spe=252, hp=4))),
     ("ARCANINE", 51, "CHARCOAL", ["FLARE_BLITZ", "EXTREME_SPEED", "CRUNCH", "WILD_CHARGE"],
      tuned("ADAMANT", ev(atk=252, spe=252, hp=4), "INTIMIDATE")))

team("LeaderGiovanni",
     ("SANDSLASH", 48, "SOFT_SAND", ["EARTHQUAKE", "X_SCISSOR", "ROCK_SLIDE", "SWORDS_DANCE"],
      tuned("JOLLY", ev(atk=252, spe=252, hp=4))),
     ("DUGTRIO", 48, "SITRUS_BERRY", ["EARTHQUAKE", "SUCKER_PUNCH", "STONE_EDGE", "AERIAL_ACE"],
      tuned("JOLLY", ev(atk=252, spe=252, hp=4))),
     ("NIDOQUEEN", 49, "LEFTOVERS", ["EARTH_POWER", "ICE_BEAM", "SLUDGE_BOMB", "STEALTH_ROCK"],
      tuned("MODEST", ev(hp=252, spa=252, spd=4), "SHEER_FORCE")),
     ("NIDOKING", 50, "SITRUS_BERRY", ["EARTH_POWER", "SLUDGE_BOMB", "ICE_BEAM", "THUNDERBOLT"],
      tuned("MODEST", ev(spa=252, spe=252, hp=4), "SHEER_FORCE")),
     ("MAROWAK", 50, "HARD_STONE", ["BONEMERANG", "ROCK_SLIDE", "AERIAL_ACE", "SWORDS_DANCE"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4))),
     ("RHYDON", 54, "SOFT_SAND", ["EARTHQUAKE", "STONE_EDGE", "ICE_FANG", "THUNDER_FANG"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4), "LIGHTNING_ROD")))


def tune_from_party(label, ace_item="SITRUS_BERRY", fix=None):
    """Keep a party's Pokemon, levels and moves (with fixes), and give each an item, a nature and EVs by its
    moves: physical or special, fast or bulky by its base Speed."""
    d = Data(R)
    body = re.search(r"sParty_%s\[\] = \{(.*?)\n\};" % label, d.read("src/data/trainer_parties.h"), re.S).group(1)
    mons = []
    for m in re.findall(r"\{(.*?)\n    \}", body, re.S):
        sp = re.search(r"SPECIES_(\w+)", m).group(1)
        lv = int(re.search(r"lvl = (\d+)", m).group(1))
        moves = [(fix or {}).get(x, x) for x in re.findall(r"MOVE_(\w+)", m) if x != "NONE"]
        info = d.species["SPECIES_" + sp]
        phys = sum(d.moves["MOVE_" + x]["split"] == "PHYSICAL" for x in moves if "MOVE_" + x in d.moves)
        spec = sum(d.moves["MOVE_" + x]["split"] == "SPECIAL" for x in moves if "MOVE_" + x in d.moves)
        fast = info["stats"]["spe"] >= 80
        a, nat = ("atk", ("JOLLY" if fast else "ADAMANT")) if phys >= spec else ("spa", ("TIMID" if fast else "MODEST"))
        evs = ev(**{a: 252, "spe": 252, "hp": 4}) if fast else ev(**{"hp": 252, a: 252, "defn": 4})
        mons.append((sp, lv, ace_item, moves, tuned(nat, evs)))
    held = {"BLASTOISE": "MYSTIC_WATER", "VENUSAUR": "MIRACLE_SEED", "CHARIZARD": "CHARCOAL"}
    mons = [(sp, lv, held.get(sp, {0: "SHARP_BEAK", 1: "LEFTOVERS", 2: "SCOPE_LENS", 3: "TWISTED_SPOON"}.get(i, "SITRUS_BERRY")),
             mv, ex) for i, (sp, lv, _, mv, ex) in enumerate(mons)]
    team(label, *mons)


for _st in ("Squirtle", "Bulbasaur", "Charmander"):
    tune_from_party(f"RivalRoute22Late{_st}", fix={"MEGAHORN": "DRILL_RUN", "HYPNOSIS": "SYNTHESIS"})



# ---------------------------------------------------------------- batch 4 (R36): the Elite Four and the Champion (round 1)
# Six each, tuned; only the ace sets up. Aces 60, 61, 62, 63 and 64 (the League's level cap).
team("EliteFourLorelei",
     ("DEWGONG", 57, "LEFTOVERS", ["ICE_BEAM", "SURF", "TOXIC", "PROTECT"],
      tuned("CALM", ev(hp=252, spd=252, defn=4))),
     ("CLOYSTER", 57, "NEVER_MELT_ICE", ["ICICLE_SPEAR", "LIQUIDATION", "ICE_SHARD", "SPIKES"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4))),
     ("SLOWBRO", 57, "LEFTOVERS", ["SCALD", "PSYCHIC", "SLACK_OFF", "ICE_BEAM"],
      tuned("BOLD", ev(hp=252, defn=252, spd=4), "REGENERATOR")),
     ("STARMIE", 58, "SITRUS_BERRY", ["SURF", "PSYCHIC", "ICE_BEAM", "THUNDERBOLT"],
      tuned("TIMID", ev(spa=252, spe=252, hp=4))),
     ("JYNX", 58, "NEVER_MELT_ICE", ["ICE_BEAM", "PSYSHOCK", "FOCUS_BLAST", "FAKE_OUT"],
      tuned("TIMID", ev(spa=252, spe=252, hp=4))),
     ("LAPRAS", 60, "SITRUS_BERRY", ["ICE_BEAM", "SURF", "THUNDERBOLT", "PSYCHIC"],
      tuned("MODEST", ev(hp=252, spa=252, spd=4))))

team("EliteFourBruno",
     ("GOLEM", 59, "HARD_STONE", ["EARTHQUAKE", "STONE_EDGE", "STEALTH_ROCK", "SUCKER_PUNCH"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4))),
     ("KABUTOPS", 59, "CHOICE_BAND", ["STONE_EDGE", "WATERFALL", "KNOCK_OFF", "AQUA_JET"],
      tuned("JOLLY", ev(atk=252, spe=252, hp=4))),
     ("HITMONCHAN", 60, "SITRUS_BERRY", ["DRAIN_PUNCH", "BULLET_PUNCH", "ICE_PUNCH", "THUNDER_PUNCH"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4))),
     ("HITMONLEE", 60, "CHOICE_BAND", ["HI_JUMP_KICK", "ROCK_SLIDE", "BULLET_PUNCH", "SUCKER_PUNCH"],
      tuned("JOLLY", ev(atk=252, spe=252, hp=4))),
     ("POLIWRATH", 60, "LEFTOVERS", ["WATERFALL", "DRAIN_PUNCH", "POISON_JAB", "PAYBACK"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4))),
     ("MACHAMP", 61, "SITRUS_BERRY", ["CLOSE_COMBAT", "BULK_UP", "KNOCK_OFF", "STONE_EDGE"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4))))

team("EliteFourAgatha",
     ("CROBAT", 58, "SITRUS_BERRY", ["BRAVE_BIRD", "CROSS_POISON", "TAUNT", "ROOST"],
      tuned("JOLLY", ev(atk=252, spe=252, hp=4))),
     ("ARBOK", 59, "POISON_BARB", ["GUNK_SHOT", "EARTHQUAKE", "SUCKER_PUNCH", "ICE_FANG"],
      tuned("ADAMANT", ev(atk=252, spe=252, hp=4), "INTIMIDATE")),
     ("MISMAGIUS", 59, "SPELL_TAG", ["SHADOW_BALL", "DAZZLING_GLEAM", "THUNDERBOLT", "ENERGY_BALL"],
      tuned("TIMID", ev(spa=252, spe=252, hp=4))),
     ("MUK", 60, "CHOICE_BAND", ["GUNK_SHOT", "DRAIN_PUNCH", "PAYBACK", "SHADOW_SNEAK"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4), "POISON_TOUCH")),
     ("GENGAR", 60, "SITRUS_BERRY", ["SHADOW_BALL", "SLUDGE_BOMB", "ENERGY_BALL", "WILL_O_WISP"],
      tuned("TIMID", ev(spa=252, spe=252, hp=4))),
     ("GENGAR", 62, "SPELL_TAG", ["SHADOW_BALL", "SLUDGE_BOMB", "FOCUS_BLAST", "NASTY_PLOT"],
      tuned("TIMID", ev(spa=252, spe=252, hp=4))))

team("EliteFourLance",
     ("GYARADOS", 59, "LEFTOVERS", ["WATERFALL", "CRUNCH", "ICE_FANG", "EARTHQUAKE"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4), "INTIMIDATE")),
     ("DRAGONAIR", 59, "SITRUS_BERRY", ["DRAGON_PULSE", "ICE_BEAM", "THUNDER_WAVE", "SURF"],
      tuned("MODEST", ev(hp=252, spa=252, spd=4))),
     ("AERODACTYL", 60, "HARD_STONE", ["STONE_EDGE", "AERIAL_ACE", "EARTHQUAKE", "ICE_FANG"],
      tuned("JOLLY", ev(atk=252, spe=252, hp=4))),
     ("KINGDRA", 60, "MYSTIC_WATER", ["SURF", "DRAGON_PULSE", "ICE_BEAM", "FLASH_CANNON"],
      tuned("MODEST", ev(spa=252, spe=252, hp=4))),
     ("DRAGONITE", 60, "SITRUS_BERRY", ["DRAGON_PULSE", "FLAMETHROWER", "THUNDERBOLT", "ROOST"],
      tuned("MODEST", ev(hp=252, spa=252, spd=4))),
     ("DRAGONITE", 63, "LEFTOVERS", ["DRAGON_DANCE", "OUTRAGE", "EXTREME_SPEED", "EARTHQUAKE"],
      tuned("ADAMANT", ev(atk=252, spe=252, hp=4))))

# The Champion: his Route 22 team, all tuned, and his starter at the cap. Only the starter may set up.
CHAMP = {"PIDGEOT": ("SHARP_BEAK", ["HURRICANE", "STEEL_WING", "ROOST", "QUICK_ATTACK"],
                     tuned("TIMID", ev(spa=252, spe=252, hp=4))),
         "ALAKAZAM": ("TWISTED_SPOON", ["PSYCHIC", "DAZZLING_GLEAM", "FOCUS_BLAST", "RECOVER"],
                      tuned("TIMID", ev(spa=252, spe=252, hp=4), "MAGIC_GUARD")),
         "RHYDON": ("SOFT_SAND", ["EARTHQUAKE", "STONE_EDGE", "MEGAHORN", "STEALTH_ROCK"],
                    tuned("ADAMANT", ev(hp=252, atk=252, defn=4), "LIGHTNING_ROD")),
         "ARCANINE": ("CHARCOAL", ["FLARE_BLITZ", "EXTREME_SPEED", "CRUNCH", "WILD_CHARGE"],
                      tuned("ADAMANT", ev(atk=252, spe=252, hp=4), "INTIMIDATE")),
         "GYARADOS": ("LEFTOVERS", ["WATERFALL", "CRUNCH", "ICE_FANG", "EARTHQUAKE"],
                      tuned("ADAMANT", ev(hp=252, atk=252, defn=4), "INTIMIDATE")),
         "EXEGGUTOR": ("MIRACLE_SEED", ["ENERGY_BALL", "PSYCHIC", "LEECH_SEED", "SYNTHESIS"],
                       tuned("MODEST", ev(hp=252, spa=252, spd=4)))}
for st, order, ace in (
        ("Squirtle", (("PIDGEOT", 60), ("ALAKAZAM", 58), ("RHYDON", 60), ("ARCANINE", 60), ("EXEGGUTOR", 62)),
         ("BLASTOISE", 64, "SITRUS_BERRY", ["HYDRO_PUMP", "ICE_BEAM", "FLASH_CANNON", "RAPID_SPIN"],
          tuned("MODEST", ev(hp=252, spa=252, spd=4)))),
        ("Bulbasaur", (("PIDGEOT", 60), ("ALAKAZAM", 58), ("RHYDON", 60), ("GYARADOS", 60), ("ARCANINE", 62)),
         ("VENUSAUR", 64, "SITRUS_BERRY", ["GIGA_DRAIN", "SLUDGE_BOMB", "SLEEP_POWDER", "EARTH_POWER"],
          tuned("MODEST", ev(hp=252, spa=252, spd=4)))),
        ("Charmander", (("PIDGEOT", 60), ("ALAKAZAM", 58), ("RHYDON", 60), ("EXEGGUTOR", 60), ("GYARADOS", 62)),
         ("CHARIZARD", 64, "SITRUS_BERRY", ["FLAMETHROWER", "AIR_SLASH", "DRAGON_PULSE", "FOCUS_BLAST"],
          tuned("TIMID", ev(spa=252, spe=252, hp=4))))):
    team(f"ChampionFirst{st}", *[(sp, lv) + CHAMP[sp] for sp, lv in order], ace)



# ---------------------------------------------------------------- batch 5: the round 2 League (after the Sevii Islands)
# The bot's player is at the round 2 Champion's ace (86), as round 1's is at the cap (64). Levels were set
# with the balance bot for about half of the tuned runs that reach round 2 to win, the fights evened out.
# Same rules: six each, all tuned, only the ace sets up. Later Pokemon join (it's the post-game).
team("EliteFourLorelei2",
     ("CLOYSTER", 81, "NEVER_MELT_ICE", ["ICICLE_SPEAR", "LIQUIDATION", "DRILL_RUN", "SPIKES"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4))),
     ("WALREIN", 81, "LEFTOVERS", ["ICE_BEAM", "SURF", "TOXIC", "PROTECT"],
      tuned("CALM", ev(hp=252, spd=252, defn=4), "THICK_FAT")),
     ("SLOWKING", 81, "LEFTOVERS", ["SCALD", "PSYCHIC", "SLACK_OFF", "ICE_BEAM"],
      tuned("CALM", ev(hp=252, spd=252, defn=4), "REGENERATOR")),
     ("MAMOSWINE", 82, "NEVER_MELT_ICE", ["ICICLE_CRASH", "EARTHQUAKE", "ICE_SHARD", "STONE_EDGE"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4), "THICK_FAT")),
     ("JYNX", 82, "NEVER_MELT_ICE", ["ICE_BEAM", "PSYSHOCK", "FOCUS_BLAST", "FAKE_OUT"],
      tuned("TIMID", ev(spa=252, spe=252, hp=4))),
     ("LAPRAS", 83, "SITRUS_BERRY", ["ICE_BEAM", "SURF", "THUNDERBOLT", "PSYCHIC"],
      tuned("MODEST", ev(hp=252, spa=252, spd=4))))

team("EliteFourBruno2",
     ("STEELIX", 82, "LEFTOVERS", ["EARTHQUAKE", "IRON_HEAD", "STONE_EDGE", "STEALTH_ROCK"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4))),
     ("GOLEM", 82, "HARD_STONE", ["EARTHQUAKE", "STONE_EDGE", "SUCKER_PUNCH", "HEAVY_SLAM"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4))),
     ("HITMONCHAN", 83, "SITRUS_BERRY", ["DRAIN_PUNCH", "BULLET_PUNCH", "ICE_PUNCH", "THUNDER_PUNCH"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4))),
     ("HITMONLEE", 83, "CHOICE_BAND", ["HI_JUMP_KICK", "STONE_EDGE", "BULLET_PUNCH", "SUCKER_PUNCH"],
      tuned("JOLLY", ev(atk=252, spe=252, hp=4))),
     ("ANNIHILAPE", 83, "SPELL_TAG", ["CLOSE_COMBAT", "SHADOW_CLAW", "STONE_EDGE", "GUNK_SHOT"],
      tuned("JOLLY", ev(atk=252, spe=252, hp=4), "DEFIANT")),
     ("MACHAMP", 84, "SITRUS_BERRY", ["CLOSE_COMBAT", "BULK_UP", "KNOCK_OFF", "STONE_EDGE"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4))))

team("EliteFourAgatha2",
     ("ARBOK", 75, "SITRUS_BERRY", ["GUNK_SHOT", "EARTHQUAKE", "SUCKER_PUNCH", "ICE_FANG"],
      tuned("ADAMANT", ev(atk=252, spe=252, hp=4), "INTIMIDATE")),
     ("WEEZING", 76, "LEFTOVERS", ["SLUDGE_BOMB", "FLAMETHROWER", "WILL_O_WISP", "PAIN_SPLIT"],
      tuned("BOLD", ev(hp=252, defn=252, spd=4), "LEVITATE")),
     ("MISMAGIUS", 76, "SPELL_TAG", ["SHADOW_BALL", "DAZZLING_GLEAM", "MYSTICAL_FIRE", "THUNDER_WAVE"],
      tuned("TIMID", ev(spa=252, spe=252, hp=4))),
     ("DUSKNOIR", 77, "LEFTOVERS", ["SHADOW_PUNCH", "SHADOW_SNEAK", "EARTHQUAKE", "ICE_PUNCH"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4))),
     ("BANETTE", 77, "CHOICE_BAND", ["SHADOW_CLAW", "GUNK_SHOT", "SHADOW_SNEAK", "KNOCK_OFF"],
      tuned("ADAMANT", ev(atk=252, spe=252, hp=4))),
     ("GENGAR", 84, "SPELL_TAG", ["SHADOW_BALL", "SLUDGE_BOMB", "FOCUS_BLAST", "NASTY_PLOT"],
      tuned("TIMID", ev(spa=252, spe=252, hp=4))))

team("EliteFourLance2",
     ("GYARADOS", 77, "LEFTOVERS", ["WATERFALL", "CRUNCH", "ICE_FANG", "EARTHQUAKE"],
      tuned("ADAMANT", ev(hp=252, atk=252, defn=4), "INTIMIDATE")),
     ("KINGDRA", 77, "MYSTIC_WATER", ["SURF", "DRAGON_PULSE", "ICE_BEAM", "FLASH_CANNON"],
      tuned("MODEST", ev(spa=252, spe=252, hp=4))),
     ("AERODACTYL", 78, "HARD_STONE", ["STONE_EDGE", "AERIAL_ACE", "EARTHQUAKE", "ICE_FANG"],
      tuned("JOLLY", ev(atk=252, spe=252, hp=4))),
     ("SALAMENCE", 78, "SITRUS_BERRY", ["DRAGON_CLAW", "EARTHQUAKE", "FIRE_FANG", "AERIAL_ACE"],
      tuned("ADAMANT", ev(atk=252, spe=252, hp=4), "INTIMIDATE")),
     ("DRAGONITE", 78, "SITRUS_BERRY", ["DRAGON_PULSE", "FLAMETHROWER", "THUNDERBOLT", "ROOST"],
      tuned("MODEST", ev(hp=252, spa=252, spd=4))),
     ("DRAGONITE", 85, "LEFTOVERS", ["DRAGON_DANCE", "OUTRAGE", "EXTREME_SPEED", "EARTHQUAKE"],
      tuned("ADAMANT", ev(atk=252, spe=252, hp=4))))

# The round 2 Champion: his rematch team (Heracross and Tyranitar for Pidgeot and Rhydon), tuned.
CHAMP2 = dict(CHAMP)
CHAMP2.update({"HERACROSS": ("SITRUS_BERRY", ["MEGAHORN", "CLOSE_COMBAT", "STONE_EDGE", "EARTHQUAKE"],
                             tuned("JOLLY", ev(atk=252, spe=252, hp=4))),
               "TYRANITAR": ("LEFTOVERS", ["STONE_EDGE", "CRUNCH", "EARTHQUAKE", "FIRE_FANG"],
                             tuned("ADAMANT", ev(hp=252, atk=252, defn=4)))})
for st, order, ace in (
        ("Squirtle", (("HERACROSS", 80), ("ALAKAZAM", 78), ("TYRANITAR", 80), ("ARCANINE", 80), ("EXEGGUTOR", 82)),
         ("BLASTOISE", 86, "SITRUS_BERRY", ["HYDRO_PUMP", "ICE_BEAM", "FLASH_CANNON", "RAPID_SPIN"],
          tuned("MODEST", ev(hp=252, spa=252, spd=4)))),
        ("Bulbasaur", (("HERACROSS", 80), ("ALAKAZAM", 78), ("TYRANITAR", 80), ("GYARADOS", 80), ("ARCANINE", 82)),
         ("VENUSAUR", 86, "SITRUS_BERRY", ["GIGA_DRAIN", "SLUDGE_BOMB", "SLEEP_POWDER", "EARTH_POWER"],
          tuned("MODEST", ev(hp=252, spa=252, spd=4)))),
        ("Charmander", (("HERACROSS", 80), ("ALAKAZAM", 78), ("TYRANITAR", 80), ("EXEGGUTOR", 80), ("GYARADOS", 82)),
         ("CHARIZARD", 86, "SITRUS_BERRY", ["FLAMETHROWER", "AIR_SLASH", "DRAGON_PULSE", "FOCUS_BLAST"],
          tuned("TIMID", ev(spa=252, spe=252, hp=4))))):
    team(f"ChampionRematch{st}", *[(sp, lv) + CHAMP2[sp] for sp, lv in order], ace)


def pool(d, sp, level):
    """Every move SPECIES_X can know at this level, and how."""
    out = {}
    chain, s = [], sp
    while s:
        chain.append(s)
        s = d.pre_evolution.get(s)
    for s in chain:
        for lv, m in d.level_up.get(s, []):
            if lv <= level:
                out.setdefault(m, "level-up" if s == sp else "level-up as " + s[8:].title())
    for tm in d.tmhm.get(sp, set()):
        if tm in d.tm_moves:
            out.setdefault(d.tm_moves[tm], tm[5:])
    for m in d.tutor_moves.get(sp, set()):
        out.setdefault(m, "tutor")
    for m in d.modern_tutor.get(sp, {}):
        out.setdefault(m, "modern tutor")
    for m in d.egg_moves.get(d.family_base(sp), []):
        out.setdefault(m, "egg")
    return out


def check(d):
    items = set(re.findall(r"#define (ITEM_\w+)\s", d.read("include/constants/items.h")))
    bad = []
    for label, mons in TEAMS.items():
        for sp, lv, item, moves, *extra in mons:
            ex = extra[0] if extra else {}
            if set(ex) - {"nature", "evs", "ability"}:
                bad.append(f"{label}: {sp} has unknown extras {sorted(set(ex) - {'nature', 'evs', 'ability'})}")
            if "nature" in ex and ex["nature"] not in d.natures:
                bad.append(f"{label}: {sp} has unknown nature {ex['nature']}")
            evs = ex.get("evs", {})
            if set(evs) - set(STATS) or any(not 0 <= v <= 255 for v in evs.values()) or sum(evs.values()) > 510:
                bad.append(f"{label}: {sp} EVs {evs}")
            if "SPECIES_" + sp not in d.species:
                bad.append(f"{label}: unknown species {sp}")
                continue
            if "ITEM_" + item not in items:
                bad.append(f"{label}: {sp} holds unknown item {item}")
            if item in LUCK:
                bad.append(f"{label}: {sp} holds a luck item ({item})")
            if len(moves) != len(set(moves)) or not 1 <= len(moves) <= 4:
                bad.append(f"{label}: {sp} moves {moves}")
            if "ability" in ex and "ABILITY_" + ex["ability"] not in d.species["SPECIES_" + sp]["ability_slots"]:
                bad.append(f"{label}: {sp} can't have {ex['ability']}")
            can = pool(d, "SPECIES_" + sp, lv)
            for m in moves:
                if "MOVE_" + m not in can:
                    bad.append(f"{label}: Lv. {lv} {sp} can't learn {m}")
    return bad


def write(d):
    p = os.path.join(R, "src/data/trainer_parties.h")
    s = open(p, encoding="utf-8").read()
    for label, mons in TEAMS.items():
        body = []
        for sp, lv, item, moves, *extra in mons:
            ex = extra[0] if extra else {}
            mv = ", ".join("MOVE_" + m for m in moves + ["NONE"] * (4 - len(moves)))
            body += ["    {", "        .iv = 255,", f"        .lvl = {lv},", f"        .species = SPECIES_{sp},",
                     f"        .heldItem = ITEM_{item},", f"        .moves = {{{mv}}},"]
            if "nature" in ex:
                body.append(f"        .nature = NATURE_{ex['nature']} + 1,")
            if "evs" in ex:
                body.append("        .evs = {%s}," % ", ".join(str(ex["evs"].get(k, 0)) for k in STATS))
            if "ability" in ex:
                slot = d.species["SPECIES_" + sp]["ability_slots"].index("ABILITY_" + ex["ability"])
                body.append(f"        .abilityNum = {slot + 1},")
            body.append("    },")
        new = f"static const struct TrainerMonItemCustomMoves sParty_{label}[] = {{\n" + "\n".join(body) + "\n};"
        s, n = re.subn(r"static const struct \w+ sParty_%s\[\] = \{.*?\n\};" % label, lambda m: new, s, flags=re.S)
        assert n == 1, label
    open(p, "w", encoding="utf-8").write(s)
    p = os.path.join(R, "src/data/trainers.h")
    s = open(p, encoding="utf-8").read()
    for label in TEAMS:
        s, n = re.subn(r"\.party = \w+\(sParty_%s\)" % label, f".party = ITEM_CUSTOM_MOVES(sParty_{label})", s)
        assert n >= 1, label
    open(p, "w", encoding="utf-8").write(s)


def main():
    d = Data(R)
    bad = check(d)
    for b in bad:
        print(b)
    if bad:
        sys.exit(1)
    if "--check" not in sys.argv:
        write(d)
    print(f"{len(TEAMS)} parties {'checked' if '--check' in sys.argv else 'written'}")


if __name__ == "__main__":
    main()
