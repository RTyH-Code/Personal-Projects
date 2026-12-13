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

TEAMS maps a party label to [(species, level, item, [moves])]; it replaces the whole party,
which becomes a TrainerMonItemCustomMoves party (trainers.h is updated to match). Batches are
added release by release; re-running is harmless. --check only validates.
"""
import os
import re
import sys

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(R, "tools", "hack", "balance"))
from data import Data  # noqa: E402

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
        for sp, lv, item, moves in mons:
            if "SPECIES_" + sp not in d.species:
                bad.append(f"{label}: unknown species {sp}")
                continue
            if "ITEM_" + item not in items:
                bad.append(f"{label}: {sp} holds unknown item {item}")
            if item in LUCK:
                bad.append(f"{label}: {sp} holds a luck item ({item})")
            if len(moves) != len(set(moves)) or not 1 <= len(moves) <= 4:
                bad.append(f"{label}: {sp} moves {moves}")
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
        for sp, lv, item, moves in mons:
            mv = ", ".join("MOVE_" + m for m in moves + ["NONE"] * (4 - len(moves)))
            body += ["    {", "        .iv = 255,", f"        .lvl = {lv},", f"        .species = SPECIES_{sp},",
                     f"        .heldItem = ITEM_{item},", f"        .moves = {{{mv}}},", "    },"]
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
