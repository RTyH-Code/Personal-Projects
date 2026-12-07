"""The power-gap audit: what can the player use that the balance bot doesn't?

Every tool the hack gives the player is in LEDGER with what the bot does
about it. A gap makes the game look harder than it is (or, for the bosses'
tools, easier). The script also checks the data: every evolution method and
encounter method in the hack must be one the bot handles or one listed with
a reason. Its exit code is the number of open gaps.

    python3 power_gap.py
"""
from __future__ import annotations

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data import Data  # noqa: E402

# tool: (status, what the bot does / why not). status: "used", "partial", "gap", "n/a"
LEDGER = {
    "Level-up moves up to the level (tuner relearner)": ("used", "learnable() in nuzlocke.py"),
    "Egg moves (tuner relearner)": ("used", "learnable(): the family's egg moves"),
    "TMs from shops, item balls and gifts, by the time of each boss": ("used", "timeline.py: Stop.tms"),
    "HMs": ("used", "they're TMs in the data, so learnable() offers them"),
    "Modern move tutor (Viridian, badge-gated)": ("used", "learnable(): data.modern_tutor, by its badge tiers"),
    "Original move tutors (Mega Punch, Rock Slide, Double-Edge...)": ("used", "learnable(): Stop.tutors, by where they are"),
    "Starter ultimates (Two Island, after the League)": ("n/a", "post-game"),
    "Nature (tuner)": ("used", "build(): +the attacking stat, -the other"),
    "IVs (tuner)": ("used", "build(): 31 in every stat"),
    "EVs (earned, moved by the tuner)": ("partial", "build(): 8 per level, attacking stat then Speed; a guess"),
    "Ability (tuner: any of its species' three)": ("used", "build(): the slot that scores best against the boss"),
    "Hidden Power type (tuner)": ("gap", "Hidden Power isn't chosen as a move"),
    "Evolutions by level, stone, item, trade, friendship and known move": ("used", "evolve() in nuzlocke.py"),
    "Held items (Leftovers, Choice Band, type boosters, berries...)": ("partial", "equip(): one of each reachable Leftovers, Sitrus Berry, Choice Band and type booster; not Quick Claw, Focus Band, King's Rock..."),
    "In-battle items (Potions, X items, status heals)": ("gap", "the player never uses an item (pessimistic)"),
    "Player's own status and setup moves (sleep, Swords Dance...)": ("gap", "only damaging moves are chosen"),
    "Switching": ("used", "battle.py: on a new foe and when about to be knocked out"),
    "Gifts and prizes (Magikarp, Eevee, Game Corner, Lapras, Hitmon, fossils)": ("used", "GIFTS in nuzlocke.py"),
    "Static Pokemon (Snorlax, the Power Plant's Voltorb and Electrode...)": ("gap", "not offered"),
    "Legendaries before the League (Zapdos, Articuno...)": ("n/a", "most Nuzlocke rules don't use them"),
    "In-game trades": ("gap", "not offered"),
    "Wild encounters: grass, caves, surf, rods, Rock Smash": ("used", "timeline.py: methods by boss"),
    "Levels: rematches, Lucky Egg, Party Exp. Share, catch-up": ("partial", "every Pokemon at the level cap"),
    "Boss status and setup moves": ("used", "battle.py: sleep, paralysis, Toxic, burn, confusion, setup, Recover"),
    "Boss held items and bag items": ("partial", "bag healing, Leftovers, Sitrus Berry and the damage items; not Quick Claw"),
    "Boss switching (Gen 3 AI)": ("used", "battle.py: ShouldSwitch's absorb, immune and resist rules; the most suitable replacement"),
    "Intimidate": ("used", "battle.py: on every switch-in, both sides"),
    "Boss natures and abilities (the trainer-name hash)": ("used", "data.trainer_personalities(): every boss lead's stats and ability match the game (validate_damage.py)"),
    "Secondary effects, multi-hit moves, flinching, Disable": ("used", "battle.py: SECONDARY, hits(), Disable for both sides"),
    "Weather, screens, entry hazards": ("gap", "not modelled (calc.py)"),
    "Double battles": ("n/a", "no boss fight is a double battle"),
}

# Evolution methods the bot handles (nuzlocke.evolve), and the encounter methods (timeline.STRETCHES).
HANDLED_EVO = ("LEVEL", "ITEM", "FRIENDSHIP", "TRADE", "MOVE")
HANDLED_ENC = {"land", "water", "old_rod", "good_rod", "super_rod", "rock_smash"}


def main():
    d = Data(os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")))
    gaps = [k for k, (st, _w) in LEDGER.items() if st == "gap"]
    print("Ledger:")
    for k, (st, why) in LEDGER.items():
        print(f"  [{st:>7}] {k}: {why}")
    methods = Counter(m for evos in d.evolutions.values() for m, _p, _t in evos)
    unknown = {m: n for m, n in methods.items() if not m.startswith(HANDLED_EVO)}
    print("\nEvolution methods in the data:", dict(methods))
    for m, n in unknown.items():
        print(f"  GAP: evolution method {m} ({n} evolutions) isn't handled")
        gaps.append(f"evolution {m}")
    enc = {k for t in d.encounters.values() for k in t}
    for k in sorted(enc - HANDLED_ENC):
        print(f"  GAP: encounter method {k} isn't handled")
        gaps.append(f"encounter {k}")
    print(f"\n{len(gaps)} open gaps.")
    return len(gaps)


if __name__ == "__main__":
    sys.exit(main())
