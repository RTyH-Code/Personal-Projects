#!/usr/bin/env python3
"""The power-gap audit: what can the player use that the bot isn't using? Run it before every balance run.

    power_gap.py TREE DUMP

TREE and DUMP are as for nuzlocke.py. Each check reads the hack's own data (not its docs) and sets it against what
the Nuzlocke bot (nuzlocke.py and the modules it uses) knows about:

1. the hack's tools (tools/hack/*.py): every one must be in TOOLS below, with what the bot does about it. A new
   one is a gap until someone has looked at it and written that down;
2. what the shops sell (src/field/mart.c, before the Pokeathlon's): every item the bot names, or one of the
   kinds it handles as a kind (evolution items, mints, vitamins), or one in ITEMS_NOTED with why it doesn't count;
3. the TMs on sale: every shop with TMs must be one the bot reads (shop_tms, and TM10 in Violet);
4. the tutor moves: the bot's reading of src/field/move_tutor.c finds all of them;
5. evolutions: every way a Pokemon the player can have evolves, set against the ways team_sets.py allows;
6. wild encounters: every way to meet a Pokemon in the encounter data, against the ways the bot meets them, with
   the Pokemon met no other way.

Then the checks that can't be read from data (battle play, route choices) are printed as questions to answer by
hand. A gap isn't always a bug: some tools are left out on purpose (the bot plays with no items in battle). Those
go in TOOLS or ITEMS_NOTED with the reason, so the audit stays clean and every choice is written down. The exit
status is the number of gaps (0: clean). The full checklist and why it matters: BOT_LESSONS.md, section 1.
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# every hack tool, with what the bot does about it: "bot: ..." when the bot uses or models it, "n/a: ..." when it
# gives the player nothing the bot needs
TOOLS = {
    "beasts_stay.py": "bot: Raikou and Entei are one-try statics before Pryce (STATICS)",
    "boss_teams.py": "n/a: the bosses themselves; the bot fights them (and borrows its move picker)",
    "boss_tools.py": "bot: --tools, the found resist berries and the Goldenrod 4F held items",
    "breeding_wild.py": "bot: the encounter tables it reads include these",
    "catch_up.py": "bot: hidden abilities through --tuner's ability choice; the levels through the level cap",
    "challenge_rules.py": "bot: --no-items turns on the no-items rule; the level cap is the fights' level",
    "cianwood_wild.py": "bot: the encounter tables it reads include these",
    "corner_items.py": "bot: the items it moves are shop items, checked below",
    "difficulty.py": "n/a: trainers' levels, IVs and AI",
    "egg_relearner.py": "bot: egg moves in legal_moves",
    "encounters.py": "bot: the encounter tables it reads",
    "ev_iv_tuner.py": "bot: --tuned (IVs of 31) and EV totals by badges",
    "extra_wild.py": "bot: fishing, Headbutt and Rock Smash ways",
    "faster_breeding.py": "n/a: a Nuzlocke takes no eggs but the gifts",
    "fossil_reviver.py": "n/a: one fossil from Ruins of Alph, not modelled; a small gap at most",
    "gap_items.py": "bot: the items it moves are shop items, checked below",
    "hyper_training.py": "n/a: removed by tuner_only.py",
    "johto_wild.py": "bot: the encounter tables it reads",
    "kanto_headbutt.py": "bot: Headbutt in the Kanto sets",
    "kanto_wild.py": "bot: the encounter tables it reads",
    "later_evos.py": "bot: evolutions, checked below",
    "league_wild.py": "bot: the encounter tables it reads",
    "legend_hints.py": "n/a: text only",
    "legendaries.py": "bot: the legendaries are one-try statics (STATICS)",
    "levels.py": "n/a: level data",
    "move_reminder.py": "bot: legal_moves takes every level-up move up to the level",
    "park_bugs.py": "bot: the encounter tables it reads",
    "party_exp_share.py": "n/a: the bot fights at the level cap",
    "pp_shop.py": "n/a: PP isn't short in a single healed fight",
    "pryce_wild.py": "bot: the encounter tables it reads",
    "shops.py": "bot: the shop items, checked below",
    "side_wild.py": "bot: the encounter tables it reads",
    "super_rod.py": "bot: the encounter tables; whether it fishes with the Super Rod is checked below",
    "surf_wild.py": "bot: surfing",
    "trade_evos.py": "bot: trade evolutions by item in the evolution check",
    "trainer_evolutions.py": "n/a: trainers' Pokemon",
    "training_items.py": "bot: mints as --tuner's natures, EV and IV items as --tuned and the EV totals",
    "tuner_extras.py": "bot: --tuner, ability and Hidden Power; TM10 in Violet",
    "tuner_moves.py": "bot: legal_moves (level-up and egg moves remembered)",
    "tuner_natures.py": "bot: --tuner's nature",
    "tuner_only.py": "n/a: the tuner in the hyper trainer's place",
    "tutor_money.py": "bot: --tutors",
    "voltorb_wild.py": "bot: the encounter tables it reads",
    "wild_levels.py": "n/a: wild levels; the bot fights at the level cap",
    "wild_items.py": "n/a: wild held items, not modelled",
}

# shop items the bot doesn't use, and why that's fine (or a known gap: "gap: ...")
ITEMS_NOTED = {
    # in-battle items: the runs are under --no-items, the hardest rule; the X items are used without it (--shop)
    **{i: "n/a: an in-battle item, and the runs are under no items" for i in (
        "POTION", "SUPER_POTION", "HYPER_POTION", "MAX_POTION", "FULL_RESTORE", "REVIVE", "MAX_REVIVE",
        "ANTIDOTE", "BURN_HEAL", "ICE_HEAL", "AWAKENING", "PARLYZ_HEAL", "FULL_HEAL", "ETHER", "MAX_ETHER",
        "ELIXIR", "MAX_ELIXIR", "FRESH_WATER", "SODA_POP", "LEMONADE", "MOOMOO_MILK", "ENERGY_POWDER",
        "ENERGY_ROOT", "HEAL_POWDER", "REVIVAL_HERB", "BERRY_JUICE", "RAGE_CANDY_BAR", "X_ACCURACY", "X_SP_DEF",
        "X_DEFENSE", "DIRE_HIT", "GUARD_SPEC", "POKE_DOLL")},
    # out of battle and not about strength
    **{i: "n/a: not about strength" for i in (
        "REPEL", "SUPER_REPEL", "MAX_REPEL", "ESCAPE_ROPE", "TINY_MUSHROOM", "BIG_MUSHROOM")},
    # the catch model throws Poke, Great and Ultra Balls; the others raise a catch a little
    **{i: "n/a: the catch model's balls stand for these" for i in (
        "POKE_BALL", "GREAT_BALL", "ULTRA_BALL", "DUSK_BALL", "NEST_BALL", "NET_BALL", "QUICK_BALL", "DIVE_BALL",
        "LUXURY_BALL", "REPEAT_BALL", "TIMER_BALL", "HEAL_BALL", "PREMIER_BALL")},
    # EVs come as totals by badge count
    **{i: "bot: vitamins and EV berries are the EV totals by badges" for i in (
        "HP_UP", "PROTEIN", "IRON", "CALCIUM", "ZINC", "CARBOS", "POMEG_BERRY", "KELPSY_BERRY", "QUALOT_BERRY",
        "HONDEW_BERRY", "GREPA_BERRY", "TAMATO_BERRY", "PP_UP", "PP_MAX", "RARE_CANDY")},
    "PECHA_BERRY": "n/a: Lum covers poison from four badges; poison is slow damage",
    "ASPEAR_BERRY": "n/a: freeze is rare",
    # held items the battle bot can't play yet
    "LEFTOVERS": "gap: the battle bot doesn't count recovery at the end of a turn",
    "BLACK_SLUDGE": "gap: as Leftovers",
    "SHELL_BELL": "gap: as Leftovers",
    "CHOICE_BAND": "gap: the battle bot doesn't play a locked move",
    "CHOICE_SPECS": "gap: as the Choice Band",
    "CHOICE_SCARF": "gap: as the Choice Band",
    "LIGHT_CLAY": "gap: the bot doesn't use screens",
    "WHITE_HERB": "gap: no set-up moves that lower its own stats in the bot's play",
    "POWER_HERB": "gap: no two-turn moves in the bot's play",
    "FLAME_ORB": "gap: no Guts or Facade play",
    "TOXIC_ORB": "gap: no Poison Heal or Facade play",
    "HEAT_ROCK": "gap: weather is the bosses', the bot doesn't set it",
    "DAMP_ROCK": "gap: as the Heat Rock",
    "SMOOTH_ROCK": "gap: as the Heat Rock",
    "ICY_ROCK": "gap: as the Heat Rock",
    "WIDE_LENS": "gap: accuracy items aren't scored",
    "ZOOM_LENS": "gap: as the Wide Lens",
    "SCOPE_LENS": "gap: critical hits aren't scored",
    "SALAC_BERRY": "gap: pinch berries aren't scored",
    "GANLON_BERRY": "gap: as the Salac Berry",
    "PETAYA_BERRY": "gap: as the Salac Berry",
    "APICOT_BERRY": "gap: as the Salac Berry",
    "LIECHI_BERRY": "gap: as the Salac Berry",
    "METRONOME": "n/a: the bot doesn't repeat moves on purpose",
    "LUCKY_EGG": "n/a: the bot fights at the level cap",
    "ABILITY_CAPSULE": "bot: --tuner's ability choice",
    "ABILITY_PATCH": "bot: --tuner's ability choice",
}
MINT = re.compile(r"[A-Z]+_MINT$")
POWER = re.compile(r"POWER_(WEIGHT|BRACER|BELT|LENS|BAND|ANKLET)$")
MAIL = re.compile(r"\w+_MAIL$")

# evolutions the bot doesn't take, and why
EVOS_NOTED = {
    "SHEDINJA": "gap: Nincada's second Pokemon at Lv. 20 (a free party slot and a Poke Ball) isn't modelled",
}

# the encounter kinds in the spoiler guide's reading of the tables, and how the bot treats each
BOT_WAYS = {"walking", "surfing", "old rod", "good rod", "Headbutt", "rock smash"}
WAYS_NOTED = {
    "super rod": "gap: the bot fishes with the Old and Good Rods only",
    "swarm": "gap: swarms (one area a day, by the radio) aren't met",
    "fishing at night": "gap: the night fishing slot isn't met",
    "Hoenn Sound": "gap: the radio's Hoenn Sound isn't met",
    "Sinnoh Sound": "gap: the radio's Sinnoh Sound isn't met",
}

MANUAL = [
    "Battle play: does the bot use set-up, recovery, priority, switching and status where they are safe? Is each "
    "rule unit-tested on a hand-made position (careful.py)?",
    "Route choices: where the game lets the player choose an order (the Kanto leaders), does the bot choose "
    "(pick_gym)?",
    "Bot caps: has a cap written for the bosses (move power per level, NEVER_PICK) leaked into the player's picks?",
    "Utility slots: is every status move the bot is given one it plays?",
    "Since the last audit: what did the ROM add that a player can see in a screenshot (a menu, an NPC, a shop "
    "line), and does any check above read it?",
]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    tree, dump = sys.argv[1:]
    read = lambda p: open(os.path.join(tree, p), encoding="utf-8").read()
    bot = set()
    for f in glob.glob(os.path.join(HERE, "*.py")):
        if os.path.basename(f) != os.path.basename(__file__):
            bot |= set(re.findall(r"\b[A-Z][A-Z0-9_]{2,}\b", open(f, encoding="utf-8").read()))
    gaps, notes = [], []

    def gap(section, text):
        gaps.append((section, text))

    # 1. the hack's tools
    tools = sorted(os.path.basename(p) for p in glob.glob(os.path.join(tree, "tools/hack/*.py")))
    for t in tools:
        if t not in TOOLS:
            gap("tools", "%s isn't in the audit: what does it give the player, and does the bot use it?" % t)
    for t in sorted(set(TOOLS) - set(tools)):
        notes.append("tools: %s is in the audit but not in the tree" % t)

    # 2. the shop items
    mart = read("src/field/mart.c")
    mart = mart[:mart.index("sPokeathlonShop")]
    data_ = __import__("team_sets").Data(tree, dump)
    evo_items = {p.strip().replace("ITEM_", "") for _, method, p in data_.parents.values() if "ITEM" in p}
    known_gaps = []
    for item in sorted(set(re.findall(r"ITEM_(\w+)", mart)) - {"NONE"}):
        if item.startswith(("TM", "HM")) or item in bot:
            continue
        if item in evo_items:
            continue                                    # the evolution check counts it
        if MINT.match(item) or POWER.match(item) or MAIL.match(item):
            continue                                    # natures (--tuner), EV training, mail
        why = ITEMS_NOTED.get(item)
        if why is None:
            gap("shops", "%s is sold and the bot doesn't know it" % item)
        elif why.startswith("gap"):
            known_gaps.append("%s (%s)" % (item, why[5:]))

    # 3. the TMs on sale
    read_by_bot = {"sGoldenrodDepartment5F", "sCeladonDepartment3F", "sVioletCityMart"}
    for name, body in re.findall(r"u16 (s\w+)\[\] = \{(.*?)\};", mart, re.S):
        tms = re.findall(r"ITEM_(TM\d+)", body)
        if tms and name not in read_by_bot:
            gap("TMs", "%s sells %s and the bot doesn't read it" % (name, ", ".join(tms)))

    # 4. the tutor moves
    import nuzlocke
    table = read("src/field/move_tutor.c")
    total = len(re.findall(r"\{ MOVE_\w+, \d+, MOVE_TUTOR_NPC_\w+ \}", table))
    if len(nuzlocke.tutor_moves(tree)) != total or not total:
        gap("tutors", "the bot reads %d tutor moves of %d" % (len(nuzlocke.tutor_moves(tree)), total))

    def closure(start):
        out, grew = set(start), True
        while grew:
            grew = False
            for target, (parent, _, _) in data_.parents.items():
                if parent in out and target not in out:
                    out.add(target)
                    grew = True
        return out

    # 5. evolutions: the way each Pokemon the player can have evolves (the easiest, as team_sets keeps it)
    import team_sets as ts
    handled = ts.LEVEL_EVOS | ts.FREE_EVOS | ts.MOVE_EVOS | ts.ITEM_EVOS
    have = set(data_.found) | {n for n, _ in nuzlocke.GIFTS} | {n for n, _, _ in nuzlocke.STATICS} \
        | {g for _, g, _ in nuzlocke.TRADES} | ts.STARTERS
    reach = closure(have)
    for target, (parent, method, param) in sorted(data_.parents.items()):
        if parent in reach and method not in handled:
            if EVOS_NOTED.get(target, "").startswith("gap"):
                known_gaps.append("%s (%s)" % (target, EVOS_NOTED[target][5:]))
                continue
            gap("evolutions", "%s evolves into %s by %s (%s), a way the bot doesn't take" % (
                parent, target, method, param))

    # 6. wild encounters
    # what the bot can have without each way: its own ways, the gifts, statics, trades and starters, and evolutions
    bot_reach = closure({n for n, finds in data_.found.items() if any(h in BOT_WAYS for _, h in finds)}
                        | (have - set(data_.found)))
    ways = {}
    for name, finds in data_.found.items():
        for _, how in finds:
            ways.setdefault(how, set()).add(name)
    for how in sorted(ways):
        if how in BOT_WAYS:
            continue
        alone = sorted(ways[how] - bot_reach)
        why = WAYS_NOTED.get(how)
        text = "%s: %d Pokemon, %d met no way the bot meets them%s" % (
            how, len(ways[how]), len(alone), (" (%s)" % ", ".join(alone[:12]) + ("..." if len(alone) > 12 else ""))
            if alone else "")
        if why is None:
            gap("encounters", text + "; not in the audit")
        elif why.startswith("gap"):
            known_gaps.append("%s; %s" % (text, why[5:]))

    print("Power-gap audit of %s\n" % tree)
    if gaps:
        print("GAPS (%d): look at each, then teach the bot or note it here with the reason" % len(gaps))
        for section, text in gaps:
            print("  [%s] %s" % (section, text))
    else:
        print("No new gaps: everything the data offers is used by the bot or noted in this file.")
    if known_gaps:
        print("\nKnown gaps, left on purpose for now (worth a look when the bot grows):")
        for text in known_gaps:
            print("  - " + text)
    for text in notes:
        print("\nNote: " + text)
    print("\nBy hand (these can't be read from the data):")
    for i, text in enumerate(MANUAL, 1):
        print("  %d. %s" % (i, text))
    sys.exit(min(len(gaps), 100))


if __name__ == "__main__":
    main()
