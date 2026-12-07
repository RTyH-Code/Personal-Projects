#!/usr/bin/env python3
"""Nuzlocke balance: roll each area's first encounter, draft a team for each boss, and see how the bosses fare.

    nuzlocke.py TREE DUMP [--seeds N] [--first S] [--no-gifts] [--catch-all] [--starter NAME] [--show SEED]

TREE and DUMP are as for team_sets.py. Nothing walks: the encounters are rolled from the hack's own
encounter tables, and each run is a seed, so a run can be made again exactly.

The rules (standard Nuzlocke):
- the first Pokemon met in each area is the only one that area gives; a failed catch spends it. Areas are the
  game's own (Union Cave is one area, all floors). An area is met at the first boss by which the story has
  passed through it and the player has a way to meet something there: walking first, then surfing, then the
  Old Rod and Good Rod as the team sets allow them (team_sets.py's *_v2 sets, the player's way);
- dupes clause: a Pokemon whose evolution line the player already has is met again, by any way and in any part
  of the area, until one is new; an area with nothing new to give gives nothing;
- the shiny clause does not come up (1 in 8192);
- a Pokemon that faints is gone for good (in the fights, see --fight);
- the starter is the player's (chosen at random per seed unless --starter); the gifts are the Togepi egg
  (from Bugsy on), Bill's Eevee (from Morty on), Cianwood's Shuckle (from Jasmine on), Mt. Mortar's Tyrogue (from
  Pryce on) and the Dragon's Den Dratini (from the Elite Four on). --no-gifts leaves them out, as some hardcore
  rules do;
- the one-of-a-kind Pokemon (Sudowoodo, the Union Cave Lapras, the red Gyarados, the legendaries: STATICS) are one
  try each, met once the story opens them and the level cap nears their level; a failed catch spends it, and the
  dupes clause skips one whose line the player has. --no-statics leaves them out.

The catch: the Pokemon is weakened to about a third of its HP and the player throws up to five of the best
balls they have by then (Poke Balls, Great Balls from one badge, Ultra Balls from three), each caught with
the game's chance for that catch rate; with a 5% chance each turn that the Pokemon faints or flees first.
--catch-all catches every one.

The draft, for each boss: every Pokemon still alive, evolved as far as it can by the boss's top level (the
level cap: by level, friendship or a known move, and by the evolution items Goldenrod Department Store 4F sells by
the boss's badges, from two badges; in Kanto all of them; on a branch such as Gloom's or Eevee's, the form that does
best against this boss, and once a Pokemon has been drafted evolved, its branch is kept for the rest of the run), with
the boss team tool's moves from its level-up moves and the TMs had by then. Each is scored against each of the
boss's Pokemon: the damage it can do (move power, type, same-type bonus and its attacking stat) over the worst
the boss's Pokemon can do to it. The six are picked one at a time, each the one that most raises the team's
best answer to every one of the boss's Pokemon.

The report, per boss: the box's size, and the drafted team's score against the boss as a share of the score of
the team set built the player's way (the *_v2 sets, which the story bot beats the bosses with), over the
seeds: the typical run (the median), an unlucky one (the 10th percentile) and the worst seen. --show SEED
prints that seed's encounters and drafts.

    nuzlocke.py TREE DUMP --fight TEST_ROM OUT [--seeds N] [--first S] [--no-items] [--fresh] [--from FIGHT] [--only FIGHTS] [...]

plays each seed's run in the emulator (a build with the test harness, as for rematch_test.py): for each boss in
turn, the drafted team at the level cap fights it once, with smart turns (STORY_SMART=1), from a save state at
the bedroom PC as rematch_test.py does. Every one of ours that faints is gone for the rest of the run; a loss
ends the run there. --no-items is the hardcore rule of no items in battle (the bot's potions are not stocked,
and the game's own rule from challenge_rules.py is on, so the bosses use none either; held items stay). Each fight goes to OUT/nuzlocke.jsonl, and the summary is printed at the end, or at any time
with --report OUT: per boss, how many runs reached it, how many it ended, and the deaths it cost.

--fresh fights every boss with the whole box caught by then, as if no one had died before it, and a loss does
not end the run: each boss on its own, for the bosses the runs seldom reach (in the report, "Ended here" is
then the losses). --from FIGHT skips the bosses before it; --only FIGHT,FIGHT plays just those.
--dead-from NUZLOCKE_JSONL takes the losses from an earlier full run's log: each boss is fought with the box that
run had left on reaching it, and a seed whose run never reached the boss is skipped. With --only, it replays
one boss as the runs met it, to set one version of that boss against another. --cap LEVEL fights at that level
cap in place of the boss's top level in TREE, for a test ROM whose boss has other levels.

--player plays more as a player who has read the boss's team: the lead is the best against the boss's lead,
each of the six holds an item the shops sell by then, picked against the boss's team (Nuzlocke.prepare: a resist
berry, a Chesto or Lum Berry against sleep, a Rawst or Lum against Will-O-Wisp, a Silk Scarf, else a Sitrus or
Oran Berry), and the bot's switches and replacements weigh the foe's moves, not its types (smart.py,
STORY_SMART_PLAYER=1). --careful does the same with the careful player's turns (careful.py, worked out with
calc.py: damage races, and its own sleep and paralysis moves when they turn the race). --tuned gives the boxes
IVs of 31, as the stat tuner in every Pokemon Center does for free. --tools gives the player the boss tools
(tools/hack/boss_tools.py): the resist berries found on the way and the held items Goldenrod 4F sells.
--shop has the player buy what the shops sell, as a player who reads the bosses would: TMs on Goldenrod 5F from
two badges, each as its badge lock allows (shop_tms; reusable, so one teaches the team), one for each badge from
two as the money allows, the ones the team would use most (buy_tms), and X Attack,
X Sp. Atk and X Speed in the bag (STORY_CALC_X), which the careful player uses when a raised stat turns the race
(careful.x_item). Meant with --tools, which puts the X items in the Violet City Mart before Falkner.
--tuner uses the stat tuner's ability and Hidden Power choices and TM10 from the Violet City Mart (patch 0059,
tools/hack/tuner_extras.py): for each Pokemon that can learn it, Hidden Power of the type that does most against the
boss in place of its least useful move (Nuzlocke.tune), with the IVs the tuner sets for that type, and the most
useful of its abilities, hidden ones too (a rough score: ABILITY_VALUE, and ABSORB against the boss's move types).
And the nature that does most against the boss's team (patch 0060, tools/hack/tuner_natures.py).
--tutors has the stat tuner teach tutor moves for money (patch 0063, tools/hack/tutor_money.py): a lesson (one
move for one Pokemon) for each two badges over the run, kept with that line, each spent before a boss on the move
that adds the most damage against it (buy_tutors). Sucker Punch stays out (the bot doesn't play it).
--held gives the player the rest of the shops' held items (prepare, fit_item: the Choice items, Leftovers and Black
Sludge, the herbs, the lenses, the pinch berries, Light Clay, and after the Champion the Orbs and the weather rocks)
and lets the draft pick screens, weather moves and Shell Smash, which the careful player now plays (careful.py;
careful_test.py checks them on hand-made positions). Off by default, so earlier runs can be made again.

After the Champion (--postgame) the player also meets Pokemon by the Super Rod, swarms and the radio's Hoenn and
Sinnoh Sound, as the game sets up those slots (POSTGAME_WAYS); --swarms P is the chance a swarm is on when an area is
first met (1/20 by default: one of the 20 swarm maps a day; 1, a player who waits for each). Night fishing counts from
the start. A Nincada that reaches the level cap of 20 leaves a Shedinja too (a Pokemon of its own: if the Nincada
died first, there is none). gaps_test.py checks these.

--postgame goes on past the Champion (POSTGAME): the seven Kanto leaders, Blue, the Elite Four's second round and
Lance's, and Red, each at its top level. Every Kanto area is met on arriving in Vermilion, before any Kanto fight (a
player can go round all of Kanto first; only Misty waits on the Power Plant's errand, whose areas are open too), and
the leaders are fought in the order the drafted team does best against (pick_gym), Blue once all seven are beaten. With --dead-from a log of runs that stopped at Lance, and --from Surge, it carries on the runs that became
Champion with the box each had left.

Between bosses, the rivals, the executives and the trainers on the routes are not played, so the runs are kinder
than a real one: read the deaths as a floor. Every fight starts with the team healed, PP and status too, as from
a Pokemon Center; for the Elite Four, with no Center between them, that stands for the potions, Ethers and
Elixirs a player saves for the League and uses between battles (with --no-items too: the rule is for in battle).
"""
import argparse
import os
import random
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import smart
import team_sets

LAND_ODDS = [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1]
WATER_ODDS = [60, 30, 5, 4, 1]
ROD_ODDS = [40, 30, 15, 10, 5]

# (fight, trainer id, the v2 team set whose places, ways, TMs and badges hold by then)
FIGHTS = [("Falkner", 20, "falkner_v2"), ("Bugsy", 21, "bugsy_v2"), ("Whitney", 30, "whitney_v2"),
          ("Morty", 31, "morty_v2"), ("Chuck", 34, "chuck_v2"), ("Jasmine", 33, "jasmine_v2"),
          ("Pryce", 32, "pryce_v2"), ("Clair", 35, "clair_v2"), ("Will", 245, "elite_four_v2"),
          ("Koga", 247, "elite_four_v2"), ("Bruno", 418, "elite_four_v2"), ("Karen", 246, "elite_four_v2"),
          ("Lance", 244, "elite_four_v2")]
# after the Champion (--postgame): the seven Kanto leaders, Blue once they are beaten, the Elite Four's second round
# and Lance's, then Red. From Vermilion on nearly all of Kanto is open (the Power Plant's errand comes before Misty,
# and its areas are open too), so a player can go round catching before any fight: every Kanto area is met before
# the first Kanto leader (the set kanto_open: all of Kanto's places and TMs), and the leaders are fought in the order
# the player has the most answers for (pick_gym). The order below is only the list they are picked from
POSTGAME = [("Surge", 255, "kanto_open"), ("Sabrina", 258, "kanto_open"), ("Erika", 256, "kanto_open"),
            ("Misty", 254, "kanto_open"), ("Janine", 257, "kanto_open"), ("Brock", 253, "kanto_open"),
            ("Blaine", 259, "kanto_open"), ("Blue", 261, "kanto_open"),
            ("Will 2", 702, "elite_four_2"), ("Koga 2", 703, "elite_four_2"), ("Bruno 2", 704, "elite_four_2"),
            ("Karen 2", 705, "elite_four_2"), ("Lance 2", 701, "elite_four_2"), ("Red", 260, "red")]
CHAMPION = "Lance"
KANTO_GYMS = ["Surge", "Sabrina", "Erika", "Misty", "Janine", "Brock", "Blaine"]
team_sets.SETS["kanto_open"] = team_sets.kanto(64, 8, "VIRIDIAN_K", team_sets.SETS["surge"]["team"])
if "--postgame" in sys.argv:
    FIGHTS = FIGHTS + POSTGAME
GIFTS = [("TOGEPI", "Bugsy"), ("EEVEE", "Morty"), ("SHUCKLE", "Jasmine"), ("TYROGUE", "Pryce"), ("DRATINI", "Will")]
THROWS, SLIP = 5, 0.05
# the one-of-a-kind encounters (legendaries and the like), one try each: (Pokemon, level, the fight it is first met
# before). Each comes once the story has opened it and the level cap is near its level (cap >= its level - 5); the
# Kanto ones after the Champion are met with the rest of Kanto, before the first Kanto leader, and the last ones
# (the Kanto League's 16 badges and the Pokemon that need them) before the Elite Four's second round
STATICS = [("SUDOWOODO", 22, "Morty"), ("LAPRAS", 22, "Chuck"), ("GYARADOS", 34, "Pryce"),
           ("RAIKOU", 46, "Pryce"), ("ENTEI", 46, "Pryce"), ("HO_OH", 52, "Clair")] + [
    (name, level, "Surge") for name, level in [
        ("SUICUNE", 60), ("LATIAS", 60), ("LATIOS", 60), ("REGIROCK", 60), ("REGICE", 60), ("REGISTEEL", 60),
        ("UXIE", 60), ("MESPRIT", 60), ("AZELF", 60), ("HEATRAN", 65), ("CRESSELIA", 65), ("CELEBI", 65),
        ("SHAYMIN", 65), ("MANAPHY", 65), ("ARTICUNO", 65), ("ZAPDOS", 65), ("MOLTRES", 65), ("LUGIA", 70),
        ("SNORLAX", 65)]] + [
    (name, level, "Will 2") for name, level in [
        ("KYOGRE", 70), ("GROUDON", 70), ("MEWTWO", 80), ("DIALGA", 75), ("PALKIA", 75), ("GIRATINA", 75)]]
# a static Pokemon can be put to sleep and worn down with care, and the player brings plenty of their best balls
STATIC_THROWS, STATIC_SLIP, STATIC_STATUS = 30, 0.01, 2.0
# the in-game trades (the ROM's NPC trade data, a/1/1/2: the Pokemon asked for at offset 0x4C, the one given at 0):
# (asked for, given, the first fight the place is reached by). A player trades when it is worth it: the line given
# is new to them and ends stronger (the base stats of its last stage) than the line asked for. Trades of a Pokemon
# for the same one, and gifts made through the trade code (Shuckie, Kenya), are left out
TRADES = [("BELLSPROUT", "ONIX", "Falkner"), ("DROWZEE", "MACHOP", "Whitney"), ("KRABBY", "VOLTORB", "Chuck"),
          ("DRAGONAIR", "DODRIO", "Clair"), ("DUGTRIO", "MAGNETON", "Surge"), ("HAUNTER", "XATU", "Surge"),
          ("BONSLY", "RHYHORN", "Surge"), ("FORRETRESS", "BELDUM", "Surge")]
HEADBUTT_ODDS = None          # the trees' slots, taken as even
SMASH_ODDS = [90, 10]
# the ways that open after the Champion (sets with every evolution item: the Kanto ones): the Super Rod (Route 12's
# Fishing Guru), swarms (Professor Oak turns them on at Olivine Port as the S.S. Aqua sails: enable_mass_outbreaks)
# and the Pokegear radio's Hoenn and Sinnoh Sound (a Champion check, national_dex.py). How each changes the slots is
# the game's own (pokeheartgold src/field/encounter_check.c):
# - a land swarm takes walking slots 0 and 1 (40%), a surfing swarm slot 0 (60%), a fishing swarm the Old Rod's slot
#   2, the Good Rod's 0, 2 and 3 and every Super Rod slot; only on the map whose swarm it is that day, one of the 20
#   in src/swarms.c, each with its kind (grass, surfing or fishing). SWARM_ON is the chance the swarm is on when the
#   player first meets that area (one map a day: 1/20); --swarms P sets it (1: the player waits for each one);
# - Hoenn Sound puts its first Pokemon in walking slots 2 and 3 and its second in 4 and 5; Sinnoh Sound the same. The
#   player has the radio off, on Hoenn Sound or on Sinnoh Sound, at random (RADIO);
# - at night the Good Rod's slot 3 and the Super Rod's slot 1 are the area's night fish (from the start).
POSTGAME_WAYS = ("super rod", "swarm", "radio")
SWARM_ON = 1 / 20.0
RADIO = (None, "hoenn", "sinnoh")


class _FixedPart:
    """The second stream, with the time of day already chosen (walking takes it from the run's own stream)."""

    def __init__(self, rng, part):
        self.rng, self.part = rng, part

    def choice(self, seq):
        return self.part if seq == ["Morning", "Day", "Night"] else self.rng.choice(seq)

    def random(self):
        return self.rng.random()


class Nuzlocke:
    def __init__(self, tree, dump):
        self.data = team_sets.Data(tree, dump)
        self.bt = self.data.bt
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
        import spoiler_guide
        self.guide = spoiler_guide.Data(os.path.abspath(tree), os.path.abspath(dump))
        text = open(os.path.join(tree, "data/Species.c"), encoding="utf-8").read()
        self.catch_rate, self.types = {}, {}
        for m in re.finditer(r"^    \[SPECIES_(\w+)\] = \{\n(.*?)^    \},\n", text, re.S | re.M):
            rate = re.search(r"\.catchRate = (\d+)", m.group(2))
            types = re.search(r"\.types = \{(.*?)\}", m.group(2))
            if rate and types:
                self.catch_rate[m.group(1)] = int(rate.group(1))
                self.types[m.group(1)] = list(dict.fromkeys(re.findall(r"TYPE_(\w+)", types.group(1))))
        self.children = {}
        for child, (parent, method, param) in self.data.parents.items():
            self.children.setdefault(parent, []).append(child)
        hidden = open(os.path.join(tree, "data/HiddenAbilityTable.c"), encoding="utf-8").read()
        self.hidden_ability = dict(re.findall(r"\[SPECIES_(\w+?)\s*\] = ABILITY_(\w+),", hidden))
        self.hp = {}            # Hidden Power's type for each Pokemon the tuner set it for (--tuner)
        self.plan = {}          # (moves, IVs, ability, nature) per Pokemon the tuner and TM10 changed (--tuner)
        self.taken = {}         # stage: the evolution it took, in this run (an evolution can't be undone)
        self.bosses = {}
        for name, trainer, _ in FIGHTS:
            label, built, _ = self.bt.build(trainer)
            self.bosses[name] = built
        # the 20 swarm maps and each one's kind (src/swarms.c), and the chance a swarm is on (--swarms)
        swarms = open(os.path.join(tree, "src/swarms.c"), encoding="utf-8").read()
        kinds = {"SWARM_GRASS": "grass", "SWARM_SURFING": "surfing", "SWARM_FISHING": "fishing"}
        self.swarm_maps = {m: kinds[k] for m, k in re.findall(r"\{ MAP_(\w+), (SWARM_\w+) \}", swarms)}
        self.swarm_on = SWARM_ON
        self.extra_rng = random.Random(0)
        self.areas = self.area_order()
        self.player_moves()
        # the Johto sets get the evolution items the Goldenrod Department Store sells by their badges (the Kanto
        # sets have them all already)
        shop = self.shop_evo_items(tree)
        for _, _, set_name in FIGHTS:
            s = team_sets.SETS[set_name]
            if s.get("evo_items") != "all":
                team_sets.SETS[set_name] = dict(s, evo_items=[i for b, i in shop if s["badges"] >= b])

    def player_moves(self):
        """The boss team tool picks the player's moves too (team_sets.Data.moves); its rules for the bosses are not
        the player's. From here on (the bosses are built), for the player: any TM's power at any level (the bosses'
        cap keeps early TMs weak), the strong moves with a drawback the careful player can weigh (Close Combat and
        the like), and the one utility slot only for a move the careful player uses: sleep, paralysis, set-up and
        recovery (careful.py), not screens, Toxic or weather, which it never would and which would leave a slot
        empty. And egg moves, which the Move Reminders teach for free."""
        import careful
        bt = self.bt
        bt.taught_power_cap = lambda level: 999
        bt.NEVER_PICK = set(bt.NEVER_PICK) - {"CLOSE_COMBAT", "SUPERPOWER", "HAMMER_ARM", "OVERHEAT", "LEAF_STORM",
                                              "DRACO_METEOR", "PSYCHO_BOOST"}
        bt.UTILITY = (["SPORE", "SLEEP_POWDER", "HYPNOSIS", "LOVELY_KISS", "SING", "GRASS_WHISTLE", "DARK_VOID"]
                      + ["DRAGON_DANCE", "QUIVER_DANCE", "SHIFT_GEAR", "SWORDS_DANCE", "NASTY_PLOT", "CALM_MIND",
                         "BULK_UP", "COIL", "TAIL_GLOW", "AGILITY", "ROCK_POLISH", "CURSE"]
                      + ["ROOST", "RECOVER", "SLACK_OFF", "SOFT_BOILED", "MILK_DRINK", "SHORE_UP", "HEAL_ORDER",
                         "MOONLIGHT", "SYNTHESIS", "MORNING_SUN"]
                      + ["THUNDER_WAVE", "STUN_SPORE", "GLARE", "NUZZLE"])
        if self.held:       # the screens, weather and Shell Smash the careful player now plays (--held)
            bt.UTILITY = bt.UTILITY + ["SHELL_SMASH", "REFLECT", "LIGHT_SCREEN", "SUNNY_DAY", "RAIN_DANCE",
                                       "SANDSTORM", "HAIL"]
        bt.PHYSICAL_SETUP = set(bt.PHYSICAL_SETUP) | {"SHIFT_GEAR", "COIL"}
        bt.SPECIAL_SETUP = set(bt.SPECIAL_SETUP) | {"QUIVER_DANCE", "TAIL_GLOW"}
        assert all(m in careful.SETUP or m in careful.RECOVER or m in careful.SLEEP_MOVES | careful.PARALYZE_MOVES
                   or m in careful.SCREENS or m in careful.WEATHER_MOVES for m in bt.UTILITY)
        # egg moves, from either Move Reminder for free (egg_relearner.py): the species' own and its first stage's
        if not getattr(bt, "_egg_moves", False):
            level_legal = bt.legal_moves

            def legal_moves(species, level, extra, tutors=True):
                pool = level_legal(species, level, extra)
                stages = [species]
                while stages[-1] in bt.PARENT:
                    stages.append(bt.PARENT[stages[-1]][0])
                for s in (species, stages[-1]):
                    pool.update(m[5:] for m in bt.LEARNSETS.get("SPECIES_" + s, {}).get("EggMoves", [])
                                if m[5:] in bt.MOVES and bt.MOVES[m[5:]]["usable"])
                # tutor moves (--tutors): the ones taught to this line (TUTOR_TAUGHT, by its first stage), or, while
                # choosing what to buy, every one on sale (TUTOR_OPEN)
                taught = bt.TUTOR_TAUGHT.get(stages[-1], set()) | (bt.TUTOR_OPEN or set())
                if taught and tutors:
                    pool.update(m[5:] for m in bt.LEARNSETS.get("SPECIES_" + species, {}).get("TutorMoves", [])
                                if m[5:] in taught and m[5:] in bt.MOVES and bt.MOVES[m[5:]]["usable"])
                return pool
            bt.legal_moves = legal_moves
            bt._egg_moves = True
            bt.TUTOR_TAUGHT, bt.TUTOR_OPEN = {}, None

    # ------------------------------------------------------------------ encounters

    def area_order(self):
        """[(fight, [area, ...])]: the areas first met before each fight, with their encounter tables."""
        tables = {}
        for t in self.guide.encounters:
            area, place = self.guide.place(t["code"])
            tables.setdefault(area, []).append((place, t))
        # Headbutt trees (data/Headbutt.c, by map name: route29, ilexForest...): the ordinary trees, as a table of
        # their own in the map's area
        norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
        named = {}
        for code in self.guide.map_names:
            area, place = self.guide.place(code)
            named.setdefault(norm(place), (area, place))
        for h in self.guide.headbutt:
            if norm(h["name"]) in named and h["normal"]:
                area, place = named[norm(h["name"])]
                tables.setdefault(area, []).append((place, dict(code=None, land=None, surf=[], old=[], good=[],
                                                                smash=[], headbutt=[(a, b, s) for s, a, b in h["normal"]])))
        seen, out = set(), []
        for fight, _, set_name in FIGHTS:
            spec = team_sets.SETS[set_name]
            new = []
            for area, entries in tables.items():
                if area in seen:
                    continue
                usable = [(place, t) for place, t in entries if place in spec["places"] and self.ways(t, self.allowed(spec))]
                if usable:
                    usable.sort(key=lambda e: spec["places"].index(e[0]))
                    new.append((area, usable))
                    seen.add(area)
            new.sort(key=lambda a: min(spec["places"].index(p) for p, _ in a[1]))
            out.append((fight, new))
        return out

    @staticmethod
    def ways(t, allowed):
        out = []
        if t["land"] and "walking" in allowed:
            out.append("walking")
        if t["surf"] and "surfing" in allowed:
            out.append("surfing")
        if t["old"] and "old rod" in allowed:
            out.append("old rod")
        if t["good"] and "good rod" in allowed:
            out.append("good rod")
        if t.get("headbutt") and "Headbutt" in allowed:
            out.append("headbutt")
        if t.get("smash") and "rock smash" in allowed:
            out.append("rock smash")
        if t.get("super") and "super rod" in allowed:
            out.append("super rod")
        return out

    @staticmethod
    def allowed(spec):
        """The ways to meet Pokemon by a set: its own, and Rock Smash with Headbutt from three badges (Rock Smash
        is given on Route 36 once Sudowoodo is out of the way, after Whitney)."""
        ways = tuple(spec["ways"])
        if "Headbutt" in ways and spec["badges"] >= 3:
            ways += ("rock smash",)
        if spec.get("evo_items") == "all":         # after the Champion
            ways += POSTGAME_WAYS
        return ways

    def slots(self, t, how, allowed, rng):
        """The area's slots for one way, as the game sets them up for this encounter: [(low, high, species)] and the
        odds. rng (the run's second stream) rolls the time of day, the radio and whether a swarm is on."""
        swarm = self.swarm_maps.get(t.get("code")) if "swarm" in allowed else None
        swarm_on = swarm is not None and rng.random() < self.swarm_on
        if how == "walking":
            part = rng.choice(["Morning", "Day", "Night"])
            names = list(t["land"][part])
            music = rng.choice(RADIO) if "radio" in allowed else None
            if music and t.get(music) and len(t[music]) == 2:
                names[2:6] = [t[music][0]] * 2 + [t[music][1]] * 2
            if swarm_on and swarm == "grass" and t.get("land_swarm", "NONE") != "NONE":
                names[0:2] = [t["land_swarm"]] * 2
            return [(lv, lv, n) for n, lv in zip(names, t["levels"])], LAND_ODDS
        slots, odds = {"surfing": (t["surf"], WATER_ODDS), "old rod": (t["old"], ROD_ODDS),
                       "good rod": (t["good"], ROD_ODDS), "super rod": (t.get("super"), ROD_ODDS),
                       "rock smash": (t.get("smash"), SMASH_ODDS), "headbutt": (t.get("headbutt"), HEADBUTT_ODDS)}[how]
        slots = list(slots)
        swap = lambda idx, name: [(e[0], e[1], name) if i in idx else e for i, e in enumerate(slots)]
        if how in ("good rod", "super rod") and t.get("night_fish", "NONE") != "NONE" and rng.random() < 1 / 3.0:
            slots = swap({3} if how == "good rod" else {1}, t["night_fish"])
        if swarm_on and swarm == "surfing" and how == "surfing" and t.get("surf_swarm", "NONE") != "NONE":
            slots = swap({0}, t["surf_swarm"])
        if swarm_on and swarm == "fishing" and how in ("old rod", "good rod", "super rod") \
                and t.get("fish_swarm", "NONE") != "NONE":
            slots = swap({"old rod": {2}, "good rod": {0, 2, 3}, "super rod": {0, 1, 2, 3, 4}}[how], t["fish_swarm"])
        return slots, odds

    def meet(self, rng, entries, allowed, anyhow=False):
        """The first Pokemon met in an area: (species, level, how). anyhow: by any way and place the area has
        (a dupe's retry, as the player may go on looking anywhere in the area), not the first."""
        if anyhow:
            pairs = [(place, t, how) for place, t in entries for how in self.ways(t, allowed)]
            if not pairs:
                return None
            place, t, how = rng.choice(pairs)
            entries, allowed = [(place, t)], (how,)
        for place, t in entries:
            for how in self.ways(t, allowed):
                if how == "walking":
                    # the time of day from the run's own stream, as before the radio and swarms; they use the second
                    part = rng.choice(["Morning", "Day", "Night"])
                    slots, _ = self.slots(dict(t, land={part: t["land"][part]}), how, allowed,
                                          _FixedPart(self.extra_rng, part))
                    i = rng.choices(range(len(LAND_ODDS)), LAND_ODDS)[0]
                    return slots[i][2], t["levels"][i], how
                slots, odds = self.slots(t, how, allowed, self.extra_rng)
                i = rng.choices(range(len(slots)), odds[:len(slots)] if odds else None)[0]
                low, high, name = slots[i]
                return name, rng.randint(low, high), how
        return None

    def species_in(self, entries, allowed):
        """Every Pokemon the area can give by the ways allowed."""
        out = set()
        for place, t in entries:
            for how in self.ways(t, allowed):
                if how == "walking":
                    for part in ("Morning", "Day", "Night"):
                        out.update(n for n in t["land"][part] if n)
                    if "radio" in allowed:
                        out.update(n for music in RADIO if music for n in t.get(music, ()) if n != "NONE")
                    if self.swarm_maps.get(t.get("code")) == "grass" and "swarm" in allowed:
                        out.add(t["land_swarm"])
                else:
                    slots = {"surfing": t["surf"], "old rod": t["old"], "good rod": t["good"], "super rod": t.get("super"),
                             "rock smash": t.get("smash"), "headbutt": t.get("headbutt")}[how]
                    out.update(n for _, _, n in slots if n)
                    if how in ("good rod", "super rod"):
                        out.add(t.get("night_fish", "NONE"))
                    kind = self.swarm_maps.get(t.get("code")) if "swarm" in allowed else None
                    if kind == "surfing" and how == "surfing" or kind == "fishing" and how.endswith("rod"):
                        out.add(t.get("surf_swarm" if how == "surfing" else "fish_swarm", "NONE"))
        out.discard("NONE")
        return out

    def base(self, name):
        # Shedinja is a Pokemon of its own in a run (it comes with Ninjask, not in its place): its own line, for the
        # dupes clause and for deaths
        return name if name == "SHEDINJA" else self.data.line(name)[-1][0]

    def final_bst(self, name):
        """The best total base stats among the line's last stages from this Pokemon."""
        kids = self.children.get(name, [])
        if not kids:
            return sum(self.data.species[name]["stats"].values())
        return max(self.final_bst(k) for k in kids)

    def catch(self, rng, name, badges, throws=THROWS, slip=SLIP, status=1.0):
        ball = 2.0 if badges >= 3 else 1.5 if badges >= 1 else 1.0
        a = min(255.0, (3 - 2 / 3.0) / 3 * self.catch_rate.get(name, 45) * ball * status)
        p = a / 255.0
        for _ in range(throws):
            if rng.random() < slip:
                return False
            if rng.random() < p:
                return True
        return False

    def roll(self, seed, gifts=True, catch_all=False, starter=None, statics=True):
        """One run's box as it grows: [(fight, [caught before it], [log lines])]."""
        rng = random.Random(seed)
        self.extra_rng = random.Random(seed * 104729 + 3)     # the radio, swarms and night fishing: their own stream
        static_rng = random.Random(seed * 7919 + 1)      # its own, so the areas roll as they did without them
        start = starter or rng.choice(sorted(team_sets.STARTERS))
        box, lines = [start], set(self.base(start) for _ in [0])
        log = ["New Bark Town: %s (starter)" % start.title()]
        out = []
        self.trades_made = []       # (fight, asked for, given), for fight_runs: no trade if the one asked for died
        order = [f for f, _ in self.areas]
        for fight, areas in self.areas:
            spec = team_sets.SETS[dict((f, s) for f, _, s in FIGHTS)[fight]]
            if gifts:
                for gift, when in GIFTS:
                    if when == fight and self.base(gift) not in lines:
                        box.append(gift)
                        lines.add(self.base(gift))
                        log.append("gift: %s" % gift.title())
            for name, level, when in (STATICS if statics else []):
                if when != fight or self.base(name) in lines or name not in self.catch_rate:
                    continue
                caught = catch_all or self.catch(static_rng, name, spec["badges"], STATIC_THROWS, STATIC_SLIP,
                                                 STATIC_STATUS)
                log.append("static: %s Lv. %d%s" % (name.title(), level, "" if caught else ", got away"))
                lines.add(self.base(name))
                if caught:
                    box.append(name)
            for give, get, when in TRADES:
                if when not in order or order.index(when) > order.index(fight) or self.base(get) in lines:
                    continue
                # the very Pokemon asked for, or an earlier stage the player can evolve into it (a Pokemon can't be
                # taken back a stage)
                mine = [n for n in box if n == give or n in [s for s, _, _ in self.data.line(give)[1:]]]
                if mine and self.final_bst(get) > self.final_bst(give):
                    box.remove(mine[0])
                    box.append(get)
                    lines.add(self.base(get))
                    self.trades_made.append((fight, mine[0], get))
                    log.append("trade: %s for %s" % (mine[0].title(), get.title()))
            # Nincada evolving at Lv. 20 leaves a Shedinja too, with a free party slot and a Poke Ball (EVO_LEVEL_SHEDINJA):
            # at the first fight whose level cap reaches it, with the Nincada (or its Ninjask) in the box. fight_runs
            # takes it as a trade: no Shedinja if the Nincada died before then
            shed = self.data.parents.get("SHEDINJA")
            if shed and "SHEDINJA" not in lines and spec["level"] >= int(shed[2]) \
                    and any(self.base(n) == shed[0] for n in box):
                box.append("SHEDINJA")
                lines.add("SHEDINJA")
                self.trades_made.append((fight, shed[0], "SHEDINJA"))
                log.append("Shedinja, from %s's evolution" % shed[0].title())
            for area, entries in areas:
                met = None
                possible = self.species_in(entries, self.allowed(spec))
                if any(self.base(n) not in lines for n in possible):   # else the area has only dupes
                    for k in range(1000):
                        met = self.meet(rng, entries, self.allowed(spec), anyhow=k > 0)
                        if met and self.base(met[0]) not in lines:
                            break
                if not met or self.base(met[0]) in lines:
                    log.append("%s: only dupes" % area)
                    continue
                name, level, how = met
                caught = catch_all or self.catch(rng, name, spec["badges"])
                log.append("%s: %s Lv. %d (%s)%s" % (area, name.title(), level, how, "" if caught else ", got away"))
                lines.add(self.base(name))       # met is spent either way; dupes clause by line
                if caught:
                    box.append(name)
            out.append((fight, list(box), list(log)))
        return start, out

    # ------------------------------------------------------------------ the draft

    def evolve(self, name, spec):
        """Every form the Pokemon can have by the set's level, by the team sets' rules (level, friendship, a known
        move, and the evolution items the set has), as far as each branch goes: [form]. A branch already taken in
        this run (self.taken, from an earlier draft: an evolution can't be undone) is the only one followed."""
        out = []
        frontier = [name]
        while frontier:
            n = frontier.pop()
            kids = []
            for child in self.children.get(n, []):
                if child == "SHEDINJA":         # not an evolution of the Nincada: a second Pokemon (roll)
                    continue
                if n in self.taken and self.taken[n] != child:
                    continue
                trial = dict(spec, team=[child], moves={}, gifts=[self.base(child)])
                if not self.data.check("nuzlocke", trial):
                    kids.append(child)
            if kids:
                frontier.extend(kids)
            else:
                out.append(n)
        return out or [name]

    def take(self, form):
        """The player evolved one of theirs into `form`: its branch is fixed for the rest of the run."""
        line = [n for n, _, _ in self.data.line(form)]
        for child, parent in zip(line, line[1:]):
            self.taken[parent] = child

    def shop_evo_items(self, tree):
        """[(badges, item)]: what Goldenrod Department Store 4F sells, from how many badges (src/field/mart.c), for
        the item evolutions the Johto sets allow: Goldenrod is reached after Bugsy, so none before two badges."""
        mart = open(os.path.join(tree, "src/field/mart.c"), encoding="utf-8").read()
        stock = re.findall(r"ITEM_(\w+)", re.search(r"sGoldenrodDepartment4F\[\] = \{(.*?)\};", mart, re.S).group(1))
        block = re.search(r"sBadgeLockedMartItems\[\] = \{(.*?)\};", mart, re.S).group(1)
        locks = {n: int(b) for n, b in re.findall(r"\{ ITEM_(\w+), (\d+) \}", block)}
        return [(max(2, locks.get(i, 0)), i) for i in stock]

    def stats(self, name, level):
        s = self.data.species[name]["stats"]
        iv = team_sets.IV
        core = lambda k: (2 * s[k] + iv) * level // 100 + 5
        return dict(hp=(2 * s["hp"] + iv) * level // 100 + level + 10, attack=core("attack"), defense=core("defense"),
                    spAttack=core("spAttack"), spDefense=core("spDefense"), speed=core("speed"))

    def mine(self, name, level):
        """One of ours: its stats with the nature the stat tuner gave it (--tuner; else neutral)."""
        st = self.stats(name, level)
        nature = self.plan.get(name, (None, None, None, team_sets.NEUTRAL))[3]
        return {k: team_sets.nature_stat(nature, k, v) for k, v in st.items()}

    def damage(self, attacker, atk_types, atk_stats, moves, defender_types, def_stats):
        """The most damage one move does, as a share of the defender's HP (a rough Gen 4 damage formula)."""
        best = 0.0
        for m in moves:
            mv = self.bt.MOVES.get(m)
            if m == "HIDDEN_POWER" and mv:     # its type and power from the IVs: set by the tuner, else all IV
                import calc
                ty, power = (self.hp[attacker], 70) if attacker in self.hp else calc.hidden_power([team_sets.IV] * 6)
                mv = dict(mv, type=ty, power=power)
            if not mv or mv["split"] == "STATUS" or mv["power"] <= 1:
                continue
            phys = mv["split"] == "PHYSICAL"
            a = atk_stats["attack" if phys else "spAttack"]
            d = def_stats["defense" if phys else "spDefense"]
            level = atk_stats["level"]
            dmg = ((2 * level / 5 + 2) * mv["power"] * a / d / 50 + 2)
            dmg *= 1.5 if mv["type"] in atk_types else 1
            dmg *= smart.hit(mv["type"], defender_types) * mv["accuracy"] / 100.0 if mv["accuracy"] else smart.hit(mv["type"], defender_types)
            best = max(best, dmg / def_stats["hp"])
        return best

    def matchup(self, name, level, spec, foe):
        """How well one of ours does against one of the boss's: our share of its HP per hit over its share of
        ours, with speed as a tiebreak."""
        me = dict(self.mine(name, level), level=level)
        them = dict(self.stats(foe["species"], foe["level"]), level=foe["level"])
        mine = self.data.moves(name, dict(spec, level=level))
        out = self.damage(name, self.types[name], me, mine, self.types[foe["species"]], them)
        back = self.damage(foe["species"], self.types[foe["species"]], them, foe["moves"], self.types[name], me)
        faster = 1.15 if me["speed"] > them["speed"] else 1.0
        return out * faster / max(back, 0.05)

    tuner = False
    HP_TYPES = ["FIGHTING", "FLYING", "POISON", "GROUND", "ROCK", "BUG", "GHOST", "STEEL",
                "FIRE", "WATER", "GRASS", "ELECTRIC", "PSYCHIC", "ICE", "DRAGON", "DARK"]
    # abilities a player would reach for, roughly by how much they do in any fight (the stat tuner sets any of
    # the species' own, hidden ones too)
    ABILITY_VALUE = dict(HUGE_POWER=10, PURE_POWER=10, SPEED_BOOST=6, ADAPTABILITY=5, INTIMIDATE=5, MOXIE=4,
                         TECHNICIAN=4, SHEER_FORCE=4, TOUGH_CLAWS=4, GUTS=3, SERENE_GRACE=3, MAGIC_GUARD=3,
                         MULTISCALE=3, REGENERATOR=2, NATURAL_CURE=2, SHED_SKIN=2, STURDY=2, FILTER=2,
                         SOLID_ROCK=2, SNIPER=1, SUPER_LUCK=1, IRON_FIST=2, RECKLESS=2, STRONG_JAW=2, SKILL_LINK=3,
                         TINTED_LENS=3, BLAZE=1, TORRENT=1, OVERGROW=1, SWARM=1, CLEAR_BODY=1, INNER_FOCUS=1,
                         KEEN_EYE=0, RUN_AWAY=0, PICKUP=0, ILLUMINATE=0)
    # abilities that take one type's moves, worth as much as the boss's Pokemon with moves of that type
    ABSORB = dict(LEVITATE="GROUND", FLASH_FIRE="FIRE", WATER_ABSORB="WATER", STORM_DRAIN="WATER", DRY_SKIN="WATER",
                  VOLT_ABSORB="ELECTRIC", LIGHTNING_ROD="ELECTRIC", MOTOR_DRIVE="ELECTRIC", SAP_SIPPER="GRASS",
                  THICK_FAT="FIRE ICE", HEATPROOF="FIRE")

    def tune(self, name, level, spec, foes):
        """What the stat tuner (tuner_extras.py) and TM10 give one Pokemon against this boss: Hidden Power of the
        type that does most against the boss's team in place of its least useful move, with the IVs the tuner
        sets for that type (fewest changes from 31: some 30s), and the best of its abilities, hidden ones too.
        Then the nature that does most against the boss's team (the tuner sets any).
        Goes into self.plan[name] = (moves, IVs, ability, nature) and self.hp[name] = the type; spec["moves"] too."""
        import calc
        moves = list(self.data.moves(name, spec))
        me = dict(self.stats(name, level), level=level)
        them = [(f, dict(self.stats(f["species"], f["level"]), level=f["level"])) for f in foes]
        score = lambda ms: sum(self.damage(name, self.types[name], me, ms, self.types[f["species"]], st)
                               for f, st in them)
        ivs, best = None, None
        saved = self.bt.MACHINES
        self.bt.MACHINES = set(spec["tms"])
        try:
            legal = "HIDDEN_POWER" in self.bt.legal_moves(name, level, False)
        finally:
            self.bt.MACHINES = saved
        if legal:
            base = [m for m in moves if m != "HIDDEN_POWER"]
            now = score(base)
            for t in self.HP_TYPES:
                self.hp[name] = t
                import careful      # never in place of the sleep and paralysis moves the careful player uses
                keep = careful.SLEEP_MOVES | careful.PARALYZE_MOVES | set(careful.SETUP) | careful.RECOVER
                tries = [base + ["HIDDEN_POWER"]] if len(base) < 4 else \
                    [base[:k] + base[k + 1:] + ["HIDDEN_POWER"] for k in range(len(base)) if base[k] not in keep]
                for ms in tries:
                    v = score(ms)
                    if v > now * 1.05 and (best is None or v > best[0]):
                        best = (v, t, ms)
            self.hp.pop(name, None)
            if best:
                _, t, moves = best
                self.hp[name] = t
                ivs = [31] * 6
                for k in range(64):     # the tuner's way: the fewest IVs moved by one, a 31 to 30
                    trial = [31 - ((k >> i) & 1) for i in range(6)]
                    if calc.hidden_power(trial)[0] == t:
                        if ivs == [31] * 6 or sum(v == 30 for v in trial) < sum(v == 30 for v in ivs):
                            ivs = trial
                spec["moves"][name] = moves
        # the ability: the species' own and its hidden one, the most useful against this boss
        own = [a for a in self.data.species[name]["abilities"] if a != "NONE"]
        if self.hidden_ability.get(name) and self.hidden_ability[name] != "NONE":
            own.append(self.hidden_ability[name])
        boss_types = [self.bt.MOVES[m]["type"] for f in foes for m in f["moves"]
                      if self.bt.MOVES.get(m) and self.bt.MOVES[m]["split"] != "STATUS"]
        value = lambda a: self.ABILITY_VALUE.get(a, 1) + sum(
            1.5 for t in boss_types if t in self.ABSORB.get(a, "").split())
        ability = max(own, key=value) if own else None
        # the nature, by how the Pokemon does against each of the boss's (more damage out, less in, outspeeding):
        # a player's way, lowering the attacking stat its moves don't use (else Defense or Sp. Def: never Speed,
        # which the rough score only counts as faster or not), or a neutral one
        self.plan[name] = (moves, ivs, ability, team_sets.NEUTRAL)
        tuned = dict(spec, moves=dict(spec.get("moves", {}), **{name: moves}))
        splits = {self.bt.MOVES[m]["split"] for m in self.data.moves(name, tuned)
                  if self.bt.MOVES.get(m) and self.bt.MOVES[m]["power"] > 1}
        downs = [k for k, sp in ((0, "PHYSICAL"), (3, "SPECIAL")) if sp not in splits] or [1, 4]
        best_nature, best_value = team_sets.NEUTRAL, None
        for nature in [team_sets.NEUTRAL] + [5 * up + d for d in downs for up in range(5) if up != d]:
            self.plan[name] = (moves, ivs, ability, nature)
            v = sum(self.matchup(name, level, tuned, f) for f in foes)
            if best_value is None or v > best_value * 1.001:
                best_nature, best_value = nature, v
        self.plan[name] = (moves, ivs, ability, best_nature)

    def draft(self, box, fight, spec, level):
        """Six (or fewer) from the box against the boss: [(species, score against each of the boss's)]."""
        spec = dict(spec, level=level)
        foes = self.bosses[fight]
        table = {}
        if self.tuner:
            self.hp, self.plan = {}, {}
            spec = dict(spec, moves=dict(spec.get("moves", {})))
        for name in box:
            # each form it can have by now; on a branch (Gloom, Eevee, Slowpoke), the one that does best here
            options = {}
            for form in self.evolve(name, spec):
                if self.tuner:
                    self.tune(form, level, spec, foes)
                options[form] = [self.matchup(form, level, spec, f) for f in foes]
            evolved = max(sorted(options), key=lambda f: sum(options[f]))
            table[evolved] = options[evolved]
        team, left = [], set(table)

        def gain(n):
            cand = team + [n]
            return sum(max(table[c][i] for c in cand) for i in range(len(foes))) + 0.01 * sum(table[n])
        while left and len(team) < 6:
            pick = max(sorted(left), key=gain)
            team.append(pick)
            left.discard(pick)
        return team, {n: table[n] for n in team}

    RESIST = dict(FIRE="OCCA", WATER="PASSHO", ELECTRIC="WACAN", GRASS="RINDO", ICE="YACHE", FIGHTING="CHOPLE",
                  POISON="KEBIA", GROUND="SHUCA", FLYING="COBA", PSYCHIC="PAYAPA", BUG="TANGA", ROCK="CHARTI",
                  GHOST="KASIB", DRAGON="HABAN", DARK="COLBUR", STEEL="BABIRI", FAIRY="ROSELI")

    # --tools (tools/hack/boss_tools.py): the resist berries in item balls on the way, by the badges held when
    # they are found and how many there are, and the held items Goldenrod 4F sells, by badges
    FOUND = {"COBA": (0, 2), "TANGA": (1, 1), "KASIB": (3, 1), "CHOPLE": (4, 1), "BABIRI": (4, 1), "SHUCA": (4, 1),
             "YACHE": (6, 2), "HABAN": (7, 2)}
    tools = False

    held = False        # --held: the rest of the shops' held items (fit_item), and screens, weather and Shell Smash
    SELF_DROP = {"OVERHEAT", "DRACO_METEOR", "LEAF_STORM", "PSYCHO_BOOST", "CLOSE_COMBAT", "SUPERPOWER", "V_CREATE",
                 "FLEUR_CANNON", "HAMMER_ARM"}

    def fit_item(self, n, moves, ability, badges, kanto, foes, physical):
        """With --held, the item that fits what this Pokemon does, if one does (each from the badges Goldenrod 4F
        and 3F sell it at; the Orbs and the weather rocks from Celadon 4F, after the Champion):
        - a Toxic Orb for Poison Heal, a Flame Orb for Guts, Quick Feet, Marvel Scale or a physical Facade (a Toxic
          Orb for a Fire type), and the rock for a weather move of its own (after the Champion);
        - a Choice item for one with only attacks (eight badges): the Scarf if it is slower than most of the boss's
          team, else the Band or the Specs;
        - from four badges: a Power Herb for a two-turn move as its strongest; a White Herb for Shell Smash or a
          strongest move that lowers its own stats; Light Clay for a screen; a Zoom Lens (slower) or Wide Lens for a
          strongest move under 90% accuracy; a Scope Lens for Super Luck, Sniper or a high-critical strongest move;
        - from six badges, for a set-up move: a Salac Berry if slower, else a Liechi or Petaya Berry; a Ganlon or
          Apicot Berry for a set-up move that raises only its defences;
        - from five badges, for a recovery move: Leftovers (Black Sludge for a Poison type).
        None if nothing fits."""
        import careful
        mv = self.bt.MOVES
        types = self.types[n]
        spe = self.data.species[n]["stats"]["speed"]
        slower = sum(self.data.species[f["species"]]["stats"]["speed"] > spe for f in foes) * 2 > len(foes)
        known = [m for m in moves if m and mv.get(m)]
        hitting = [m for m in known if mv[m]["split"] != "STATUS" and mv[m]["power"] > 1]
        top = max(hitting, key=lambda m: mv[m]["power"] * (1.5 if mv[m]["type"] in types else 1), default=None)
        if kanto:
            if ability == "POISON_HEAL":
                return "TOXIC_ORB"
            if ability in ("GUTS", "QUICK_FEET", "MARVEL_SCALE") or "FACADE" in known and physical:
                if "FIRE" not in types:
                    return "FLAME_ORB"
                if not {"POISON", "STEEL"} & set(types):
                    return "TOXIC_ORB"
            for m in known:
                if m in careful.WEATHER_MOVES:
                    return careful.WEATHER_MOVES[m][1]
        if badges >= 8 and hitting and len(hitting) == len(known):
            return "CHOICE_SCARF" if slower else "CHOICE_BAND" if physical else "CHOICE_SPECS"
        if badges >= 4:
            if top in careful.TWO_TURN:
                return "POWER_HERB"
            if "SHELL_SMASH" in known or top in self.SELF_DROP:
                return "WHITE_HERB"
            if set(known) & set(careful.SCREENS):
                return "LIGHT_CLAY"
            if top and mv[top]["accuracy"] and mv[top]["accuracy"] < 90:
                return "ZOOM_LENS" if slower else "WIDE_LENS"
            if ability in ("SUPER_LUCK", "SNIPER") or top and "HIGH_CRIT" in mv[top].get("effect", ""):
                return "SCOPE_LENS"
        if badges >= 6:
            ups = [careful.SETUP[m] for m in known if careful.SETUP.get(m)]
            if ups:
                if any("atk" in u or "spa" in u for u in ups):
                    return "SALAC_BERRY" if slower else "LIECHI_BERRY" if physical else "PETAYA_BERRY"
                phys_foes = sum(any(mv.get(m, {}).get("split") == "PHYSICAL" for m in f["moves"]) for f in foes)
                return "GANLON_BERRY" if phys_foes * 2 >= len(foes) else "APICOT_BERRY"
        if badges >= 5 and set(known) & careful.RECOVER:
            return "BLACK_SLUDGE" if "POISON" in types else "LEFTOVERS"
        return None

    def power_item(self, badges, physical, first):
        """The damage item a player buys for one of the two best against the boss (--tools)."""
        if badges >= 8 and first:
            return "LIFE_ORB"
        if badges >= 6:
            return "EXPERT_BELT"
        if badges >= 3:
            return "MUSCLE_BAND" if physical else "WISE_GLASSES"
        return None

    SLEEP = {"HYPNOSIS", "SLEEP_POWDER", "SPORE", "SING", "LOVELY_KISS", "GRASS_WHISTLE", "DARK_VOID", "YAWN"}
    BURN = {"WILL_O_WISP"}

    def prepare(self, team, fight, spec, level):
        """As a player who has read the boss's team (--player, --careful): the lead is the one that does best
        against the boss's lead, and each holds an item the shops sell by then (Goldenrod Department Store: the
        status berries on 3F once Goldenrod is reached, two badges; Sitrus, Lum and Silk Scarf from four; the
        resist berries from six), the first of these that fits:
        - a resist berry for a type at least two of the boss's Pokemon hit it super effectively with as their
          own type (six badges);
        - against a boss with sleep moves, a Chesto Berry (Lum from four badges) for the three that do best
          against the boss; against Will-O-Wisp, a Rawst Berry (Lum) for a physical attacker;
        - a Silk Scarf for a Normal type whose strongest move is a Normal one (four badges);
        - for the lead from five badges, a Focus Sash;
        - a Sitrus Berry from four badges, an Oran Berry before (from the berry trees on the first routes).
        With --held, before the damage item: the item that fits what it does (fit_item: the Choice items, the
        herbs, the lenses, the pinch berries, Light Clay, the Orbs, the weather rocks, Leftovers for one that
        recovers), a Shell Bell for a fast second-best at four badges, and from five badges Leftovers (Black Sludge
        for a Poison type) in place of the Sitrus Berry.
        With --tools (tools/hack/boss_tools.py) the resist berries found on the way count before six badges, as
        many as there are (FOUND), and the two that do best against the boss hold a damage item from Goldenrod 4F
        where none of the above but the Sitrus Berry fits (power_item)."""
        foes = self.bosses[fight]
        spec = dict(spec, level=level)
        badges = spec["badges"]
        team = sorted(team, key=lambda n: -self.matchup(n, level, spec, foes[0]))
        overall = sorted(team, key=lambda n: -sum(self.matchup(n, level, spec, f) for f in foes))
        sleepers = any(m in self.SLEEP for f in foes for m in f["moves"])
        burners = any(m in self.BURN for f in foes for m in f["moves"])
        items = {}
        found = {b: c for b, (at, c) in self.FOUND.items() if self.tools and badges >= at}
        for n in team:
            count = {}
            for f in foes:
                hits = set()
                for m in f["moves"]:
                    mv = self.bt.MOVES.get(m)
                    if mv and mv["split"] != "STATUS" and mv["power"] > 1 and smart.hit(mv["type"], self.types[n]) >= 2 \
                            and mv["type"] in self.types[f["species"]]:
                        hits.add(mv["type"])
                for t in hits:
                    count[t] = count.get(t, 0) + 1
            # a resist berry only against a type at least two of the boss's Pokemon attack with as their own type
            # (Pryce's Ice, Clair's Dragon); against one Pokemon's coverage move, a Sitrus Berry does more
            worst = max(sorted(count), key=count.get) if count and max(count.values()) >= 2 else None
            moves = [m for m in self.data.moves(n, spec) if self.bt.MOVES.get(m)]
            hitting = [m for m in moves if self.bt.MOVES[m]["split"] != "STATUS" and self.bt.MOVES[m]["power"] > 1]
            physical = sum(self.bt.MOVES[m]["split"] == "PHYSICAL" for m in hitting) > len(hitting) / 2
            top = max(hitting, key=lambda m: self.bt.MOVES[m]["power"] * (1.5 if self.bt.MOVES[m]["type"] in self.types[n] else 1),
                      default=None)
            power = self.power_item(badges, physical, n == overall[0]) if self.tools and n in overall[:2] else None
            fit = None
            if self.held:
                plan = self.plan.get(n)
                ability = plan[2] if plan and plan[2] else self.data.species[n]["abilities"][0]
                fit = self.fit_item(n, plan[0] if plan and plan[0] else moves, ability, badges,
                                    spec.get("evo_items") == "all", foes, physical)
                if not fit and power is None and badges == 4 and n == overall[1] and \
                        self.data.species[n]["stats"]["speed"] >= self.data.species[foes[0]["species"]]["stats"]["speed"]:
                    fit = "SHELL_BELL"            # a fast hitter, before Leftovers are sold
            if worst in self.RESIST and (badges >= 6 or found.get(self.RESIST[worst], 0) > 0):
                items[n] = self.RESIST[worst] + "_BERRY"
                if badges < 6:
                    found[self.RESIST[worst]] -= 1
            elif sleepers and badges >= 2 and n in overall[:3]:
                items[n] = "LUM_BERRY" if badges >= 4 else "CHESTO_BERRY"
            elif burners and badges >= 2 and physical:
                items[n] = "LUM_BERRY" if badges >= 4 else "RAWST_BERRY"
            elif badges >= 4 and top and self.bt.MOVES[top]["type"] == "NORMAL" and "NORMAL" in self.types[n]:
                items[n] = "SILK_SCARF"
            elif fit:
                items[n] = fit
            elif power:
                items[n] = power
            elif badges >= 5 and n == team[0]:
                # the lead, against the boss's lead: a Focus Sash (Goldenrod 4F from five badges) makes sure it
                # gets its first hit in (careful.py counts it)
                items[n] = "FOCUS_SASH"
            elif self.held and badges >= 5:
                # Leftovers in place of the Sitrus Berry: a sixteenth back every turn, counted in the race (careful.py)
                items[n] = "BLACK_SLUDGE" if "POISON" in self.types[n] else "LEFTOVERS"
            else:
                items[n] = "SITRUS_BERRY" if badges >= 4 else "ORAN_BERRY"
        return team, items

    def team_score(self, team, fight, spec, level):
        foes = self.bosses[fight]
        spec = dict(spec, level=level)
        table = {n: [self.matchup(n, level, spec, f) for f in foes] for n in team}
        return sum(max(table[n][i] for n in team) for i in range(len(foes))) / len(foes)


def shop_tms(tree):
    """[(badges, move)]: the TMs Goldenrod Department Store 5F sells and from how many badges (src/field/mart.c's
    stock and sBadgeLockedMartItems, data/MachineMoves.c for the moves). TMs are reusable in the hack, so one
    bought teaches the whole team. Goldenrod is reached after Bugsy, so none before two badges."""
    mart = open(os.path.join(tree, "src/field/mart.c"), encoding="utf-8").read()
    stock = re.findall(r"ITEM_(TM\d+)", re.search(r"sGoldenrodDepartment5F\[\] = \{(.*?)\};", mart, re.S).group(1))
    locks = {n: int(b) for n, b in re.findall(r"\{ ITEM_(TM\d+), (\d+) \}", mart)}
    machines = open(os.path.join(tree, "data/MachineMoves.c"), encoding="utf-8").read()
    moves = {tm: m for m, tm in re.findall(r"MOVE_(\w+), // (TM\d+)", machines)}
    out = [(max(2, locks.get(tm, 0)), moves[tm]) for tm in stock if tm in moves]
    # Celadon Department Store 3F, after the Champion (the Kanto sets, badges counted from 8): Dark Pulse, Return...
    celadon = re.findall(r"ITEM_(TM\d+)", re.search(r"sCeladonDepartment3F\[\] = \{(.*?)\};", mart, re.S).group(1))
    out += [(CELADON, moves[tm]) for tm in celadon if tm in moves]
    return out


CELADON = "celadon"     # a shop_tms entry sold in Celadon: only for the sets after the Champion


def buy_tms(nz, box, fight, spec, level, shop):
    """(spec with the TMs bought, [moves bought]): a budget of one TM for each badge from two (the player's prize
    money, roughly: the 5F TMs cost 1,500 to 5,500), spent on the TMs the team drafted with every one on sale
    would use most, the cheaper first on a tie (the stock's order)."""
    import careful
    usable = lambda m: nz.bt.MOVES.get(m) and (nz.bt.MOVES[m]["split"] != "STATUS" and nz.bt.MOVES[m]["power"] > 1
                                                or m in careful.SLEEP_MOVES | careful.PARALYZE_MOVES
                                                or m in careful.SETUP or m in careful.RECOVER)
    # only what the careful player uses: attacks, its sleep and paralysis moves, set-up and recovery
    kanto = spec.get("evo_items") == "all"
    on_sale = [m for b, m in shop if (kanto if b == CELADON else spec["badges"] >= b)
               and m not in spec["tms"] and usable(m)]
    on_sale = list(dict.fromkeys(on_sale))
    budget = max(0, spec["badges"] - 1)
    if not on_sale or not budget:
        return spec, []
    full = dict(spec, tms=list(spec["tms"]) + on_sale)
    team, _ = nz.draft(box, fight, full, level)
    used = {}
    for n in team:
        for m in nz.data.moves(n, dict(full, level=level)):
            if m in on_sale:
                used[m] = used.get(m, 0) + 1
    bought = sorted(used, key=lambda m: (-used[m], on_sale.index(m)))[:budget]
    return dict(spec, tms=list(spec["tms"]) + bought), bought


def tutor_moves(tree):
    """The ROM's tutor moves (src/field/move_tutor.c), which the stat tuner sells from the start (tutor_money.py)."""
    table = open(os.path.join(tree, "src/field/move_tutor.c"), encoding="utf-8").read()
    return [m[5:] for m in re.findall(r"\{ (MOVE_\w+), \d+, MOVE_TUTOR_NPC_\w+ \}", table)]


def buy_tutors(nz, box, fight, spec, level, tutors):
    """Tutor lessons from the stat tuner (--tutors): one move for one Pokemon, P8,000-16,000 each. A budget of one
    lesson for each two badges over the run (the player's prize money: about P195,000 by the Elite Four, which
    the TMs share), kept with the line it is taught to. Draft with every tutor move open, then teach the moves that
    add the most damage against this boss, until the budget is spent. Returns [(Pokemon, move)] taught now."""
    import careful
    bt = nz.bt
    usable = lambda m: bt.MOVES.get(m) and (bt.MOVES[m]["split"] != "STATUS" and bt.MOVES[m]["power"] > 1
                                            or m in careful.SLEEP_MOVES | careful.PARALYZE_MOVES
                                            or m in careful.SETUP or m in careful.RECOVER)
    left = spec["badges"] // 2 - nz.lessons
    if left <= 0:
        return []
    bt.TUTOR_OPEN = {m for m in tutors if usable(m)}
    try:
        team, _ = nz.draft(box, fight, spec, level)
        spec_l = dict(spec, level=level)
        wants = []
        for n in team:
            moves = list(nz.data.moves(n, spec_l))
            first = nz.base(n)
            saved = bt.MACHINES
            bt.MACHINES = set(spec["tms"])
            try:        # what it can know without a lesson: by level, TM or egg (all free or bought already)
                free = bt.legal_moves(n, level, False, tutors=False)
            finally:
                bt.MACHINES = saved
            new = [m for m in moves if m in bt.TUTOR_OPEN and m not in bt.TUTOR_TAUGHT.get(first, set())
                   and m not in free]
            if not new:
                continue
            me = dict(nz.mine(n, level), level=level)
            for m in new:
                without = [x for x in moves if x != m]
                gain = 0.0
                for f in nz.bosses[fight]:
                    them = dict(nz.stats(f["species"], f["level"]), level=f["level"])
                    gain += nz.damage(n, nz.types[n], me, moves, nz.types[f["species"]], them) - \
                        nz.damage(n, nz.types[n], me, without, nz.types[f["species"]], them)
                wants.append((gain, n, m))
    finally:
        bt.TUTOR_OPEN = None
    taught = []
    for gain, n, m in sorted(wants, reverse=True):
        if len(taught) >= left or gain <= 0:
            break
        bt.TUTOR_TAUGHT.setdefault(nz.base(n), set()).add(m)
        taught.append((n, m))
    nz.lessons += len(taught)
    return taught


def pick_gym(nz, alive, gyms, badges, args):
    """Which Kanto leader to take on next: the one the team drafted against each does best against, by the draft's
    score (the team's best answer to each of the leader's Pokemon, damage out over damage in), as a player who has
    read the leaders' teams would go where they have the most answers first."""
    spec = dict(team_sets.SETS["kanto_open"], badges=badges)
    if args.tuner:
        spec = dict(spec, tms=list(spec["tms"]) + ["HIDDEN_POWER"])
    scores = {}
    for g in gyms:
        level = args.cap or level_cap(nz, g)
        team, _ = nz.draft(alive, g, spec, level)
        scores[g] = nz.team_score(team, g, spec, level) if team else 0
    best = max(gyms, key=lambda g: scores[g])
    print("  next Kanto leader: %s (%s)" % (best, ", ".join("%s %.1f" % (g, scores[g]) for g in gyms)), flush=True)
    return best


def level_cap(nz, fight):
    return max(f["level"] for f in nz.bosses[fight])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tree")
    ap.add_argument("dump")
    ap.add_argument("--seeds", type=int, default=50)
    ap.add_argument("--first", type=int, default=1)
    ap.add_argument("--no-gifts", action="store_true")
    ap.add_argument("--no-statics", action="store_true")
    ap.add_argument("--catch-all", action="store_true")
    ap.add_argument("--starter")
    ap.add_argument("--show", type=int)
    ap.add_argument("--fight", nargs=2, metavar=("TEST_ROM", "OUT"))
    ap.add_argument("--no-items", action="store_true")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--from", dest="start", metavar="FIGHT")
    ap.add_argument("--only", metavar="FIGHT,FIGHT")
    ap.add_argument("--dead-from", metavar="NUZLOCKE_JSONL")
    ap.add_argument("--cap", type=int, metavar="LEVEL")
    ap.add_argument("--player", action="store_true")
    ap.add_argument("--careful", action="store_true")
    ap.add_argument("--tuned", action="store_true")
    ap.add_argument("--tools", action="store_true")
    ap.add_argument("--shop", action="store_true")
    ap.add_argument("--tutors", action="store_true")
    ap.add_argument("--tuner", action="store_true")
    ap.add_argument("--postgame", action="store_true")
    ap.add_argument("--swarms", type=float, default=SWARM_ON, metavar="P")
    ap.add_argument("--held", action="store_true")
    ap.add_argument("--report")
    args = ap.parse_args()
    if args.tuned:              # IVs of 31, as the stat tuner in every Pokemon Center sets them for free
        team_sets.IV = 31
    Nuzlocke.tools = args.tools
    Nuzlocke.tuner = args.tuner
    Nuzlocke.held = args.held
    if args.report:
        return report(args.report)
    if args.fight:
        os.environ["STORY_SMART"] = "1"
        if args.no_items:       # the bot stocks no potions, and the game's own rule is on: no items for either side
            os.environ["STORY_SMART_POTIONS"] = "0"
            os.environ["CHALLENGE_RULES"] = "2"
        if args.player or args.careful:
            os.environ["STORY_SMART_PLAYER"] = "1"
        if args.careful:
            os.environ["STORY_CALC"] = "1"
        if args.shop and not args.no_items:     # X items in the bag (Violet City Mart with --tools, else Goldenrod 3F)
            os.environ.setdefault("STORY_CALC_X", "X_ATTACK,X_SP_ATK,X_SPEED")
    nz = Nuzlocke(args.tree, args.dump)
    nz.swarm_on = args.swarms
    if args.fight:
        return fight_runs(nz, args)
    sets = dict((f, s) for f, _, s in FIGHTS)
    reference = {}
    for fight, _, set_name in FIGHTS:
        spec = team_sets.SETS[set_name]
        reference[fight] = nz.team_score(spec["team"], fight, spec, level_cap(nz, fight))
    seeds = [args.show] if args.show is not None else range(args.first, args.first + args.seeds)
    results = {f: [] for f, _, _ in FIGHTS}
    for seed in seeds:
        start, run = nz.roll(seed, gifts=not args.no_gifts, catch_all=args.catch_all, starter=args.starter, statics=not args.no_statics)
        nz.taken = {}
        nz.lessons, nz.bt.TUTOR_TAUGHT = 0, {}      # tutor lessons bought this run (--tutors)
        if args.show is not None:
            print("seed %d, starter %s" % (seed, start.title()))
        logged = 0
        for fight, box, log in run:
            spec = team_sets.SETS[sets[fight]]
            level = level_cap(nz, fight)
            team, _ = nz.draft(box, fight, spec, level)
            for n in team:
                nz.take(n)
            score = nz.team_score(team, fight, spec, level) / reference[fight] if team else 0
            results[fight].append((score, len(box), seed, team))
            if args.show is not None:
                for line in log[logged:]:
                    print("    " + line)
                logged = len(log)
                print("  %-8s Lv. %d, box %d: %s  (%.0f%% of the v2 set)" % (
                    fight, level, len(box), ", ".join(n.title() for n in team), 100 * score))
    if args.show is not None:
        return
    print("| Fight | Cap | Box (median) | Typical | Unlucky (10th pct) | Worst seen | Worst seed's team |")
    print("|---|--:|--:|--:|--:|--:|---|")
    for fight, _, _ in FIGHTS:
        rows = sorted(results[fight])
        scores = [r[0] for r in rows]
        worst = rows[0]
        tenth = scores[max(0, len(scores) // 10 - 1)] if len(scores) >= 10 else scores[0]
        print("| %s | %d | %d | %.0f%% | %.0f%% | %.0f%% | %s (seed %d) |" % (
            fight, level_cap(nz, fight), statistics.median(r[1] for r in rows), 100 * statistics.median(scores),
            100 * tenth, 100 * worst[0], ", ".join(n.title() for n in worst[3]), worst[2]))


# ---------------------------------------------------------------------- fights

def fight_runs(nz, args):
    import json
    import rematch_test
    import story_bot
    rom, out = args.fight
    os.makedirs(out, exist_ok=True)
    state = os.path.join(out, "bedroom.dst")
    if not os.path.exists(state):
        # in a process of its own: a second emulator in this one would not start
        import subprocess
        subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, %r); import battle_test; "
                        "battle_test.Game(%r).make_state(%r)" % (HERE, rom, state)], check=True)
    bot = story_bot.Bot(rom, args.tree, args.dump, out)
    record_path = os.path.join(out, "battles.jsonl")
    sets = dict((f, s) for f, _, s in FIGHTS)
    by_upper = {}
    for key, sp in nz.data.species.items():
        by_upper[key] = key
        by_upper[sp["name"].upper()] = key
    earlier, carried = {}, set()
    if args.dead_from:
        for line in open(args.dead_from):
            if line.strip():
                e = json.loads(line)
                earlier.setdefault(e["seed"], []).append(e)
    shop = shop_tms(args.tree) if args.shop else []
    tutors = tutor_moves(args.tree) if args.tutors else []
    log = open(os.path.join(out, "nuzlocke.jsonl"), "a")
    for seed in range(args.first, args.first + args.seeds):
        start, run = nz.roll(seed, gifts=not args.no_gifts, catch_all=args.catch_all, starter=args.starter, statics=not args.no_statics)
        nz.taken = {}
        nz.lessons, nz.bt.TUTOR_TAUGHT = 0, {}      # tutor lessons bought this run (--tutors)
        dead = set()               # evolution lines lost
        names = [f for f, _, _ in FIGHTS]
        boxes = {f: b for f, b, _ in run}
        pending = [f for f, _, _ in run]
        kanto_badges = 0
        trades = list(nz.trades_made)
        while pending:
            fight = pending.pop(0)
            box = boxes[fight]
            # a trade made by now: none if the Pokemon asked for had died before it (the line given is then lost)
            for tr in [tr for tr in trades if names.index(tr[0]) <= names.index(fight)]:
                trades.remove(tr)
                if nz.base(tr[1]) in dead:
                    dead.add(nz.base(tr[2]))
            if fight in KANTO_GYMS and not args.only:   # the leader the player has the most answers for
                left = [fight] + [f for f in pending if f in KANTO_GYMS]
                alive_now = [n for n in box if nz.base(n) not in dead]
                if args.dead_from and seed not in carried:
                    prev = earlier.get(seed, [])
                    alive_now = [n for n in box if nz.base(n) not in set(nz.base(x) for e in prev for x in e["deaths"])]
                fight = pick_gym(nz, alive_now, left, 8 + kanto_badges, args)
                pending = [f for f in left if f != fight] + [f for f in pending if f not in left]
            if args.start and names.index(fight) < names.index(args.start):
                continue
            if args.only and fight not in args.only.split(","):
                continue
            if args.dead_from:   # the box as that earlier run had it on reaching this boss
                prev = earlier.get(seed, [])
                if any(e["fight"] == fight for e in prev):
                    before = [e for e in prev if names.index(e["fight"]) < names.index(fight)]
                    dead = set(nz.base(n) for e in before for n in e["deaths"])
                elif any(e["fight"] == CHAMPION and e["result"] == "won" for e in prev):
                    # past where that run's log ends (it became Champion): its losses, then this run's own
                    if seed not in carried:
                        dead |= set(nz.base(n) for e in prev for n in e["deaths"])
                        carried.add(seed)
                else:
                    break
            trainer = dict((f, tid) for f, tid, _ in FIGHTS)[fight]
            alive = [n for n in box if nz.base(n) not in dead]
            spec = team_sets.SETS[sets[fight]]
            if sets[fight] == "kanto_open":     # a badge more for each Kanto leader beaten
                spec = dict(spec, badges=8 + kanto_badges)
            level = args.cap or level_cap(nz, fight)
            if args.tuner:      # TM10 Hidden Power from the Violet City Mart (tuner_extras.py), before Falkner
                spec = dict(spec, tms=list(spec["tms"]) + ["HIDDEN_POWER"])
            bought = []
            if args.shop:       # the TMs bought on Goldenrod 5F by then, next to the ones found
                spec, bought = buy_tms(nz, alive, fight, spec, level, shop)
            taught = []
            if tutors:          # tutor lessons from the stat tuner, on a budget (tutor_money.py)
                taught = buy_tutors(nz, alive, fight, spec, level, tutors)
                if taught:
                    print("  tutor lessons: %s" % ", ".join("%s %s" % (n.title(), m) for n, m in taught), flush=True)
            team, _ = nz.draft(alive, fight, spec, level)
            if not team:
                entry = dict(seed=seed, fight=fight, result="no team", team=[], deaths=[], box=len(alive))
                log.write(json.dumps(entry) + "\n")
                log.flush()
                print(entry, flush=True)
                break
            for n in team:      # evolved for this fight: that branch it keeps
                nz.take(n)
            items = {}
            if args.player or args.careful:
                team, items = nz.prepare(team, fight, spec, level)
            plan = {n: nz.plan[n] for n in team if n in nz.plan} if args.tuner else {}
            team_sets.SETS["nuzlocke"] = dict(spec, team=team, items=items, level=level,
                                              moves={n: p[0] for n, p in plan.items() if p[1]},
                                              ivs={n: p[1] for n, p in plan.items() if p[1]},
                                              abilities={n: p[2] for n, p in plan.items() if p[2]},
                                              natures={n: p[3] for n, p in plan.items()})
            bot.rematch_set, bot.rematch_level = "nuzlocke", level
            before = sum(1 for _ in open(record_path)) if os.path.exists(record_path) else 0
            result = rematch_test.fight(bot, state, trainer)
            if result == "stuck":     # once more: a stuck bot is not the boss's doing
                before = sum(1 for _ in open(record_path)) if os.path.exists(record_path) else 0
                result = rematch_test.fight(bot, state, trainer)
            records = [json.loads(line) for line in list(open(record_path))[before:]] if os.path.exists(record_path) else []
            deaths = []
            for r in records:
                for k in r["kos"]:
                    if k["side"] == "player" and isinstance(k["fainted"], str):
                        name = by_upper.get(k["fainted"].upper().replace(" ", "_"), k["fainted"])
                        if name in team and name not in deaths:
                            deaths.append(name)
            killers = [k["by"] for r in records for k in r["kos"] if k["side"] == "player" and isinstance(k.get("by"), str)]
            if not args.fresh:
                dead.update(nz.base(n) for n in deaths)
            entry = dict(seed=seed, fight=fight, result=result, team=team, deaths=deaths, by=killers, box=len(alive),
                         level=level, starter=start, items=not args.no_items, gifts=not args.no_gifts,
                         fresh=args.fresh, player=args.player, careful=args.careful, tuned=args.tuned, tools=args.tools, shop=args.shop, bought=bought, taught=taught, held=items,
                         tuner=args.tuner, hidden_power={n: nz.hp[n] for n in team if n in nz.hp} if args.tuner else None,
                         abilities={n: nz.plan[n][2] for n in team if n in nz.plan} if args.tuner else None,
                         natures={n: team_sets.NATURES[nz.plan[n][3]] for n in team if n in nz.plan} if args.tuner else None)
            log.write(json.dumps(entry) + "\n")
            log.flush()
            print("seed %d %-8s %-5s team %s; lost %s" % (seed, fight, result, ", ".join(n.title() for n in team),
                                                           ", ".join(n.title() for n in deaths) or "none"), flush=True)
            if result == "won" and sets[fight] == "kanto_open":
                kanto_badges += 1
            if result != "won" and not args.fresh:
                break
    log.close()
    report(out)


def report(out):
    import collections
    import json
    rows = [json.loads(line) for line in open(os.path.join(out, "nuzlocke.jsonl")) if line.strip()]
    runs = sorted({r["seed"] for r in rows})
    print("%d runs" % len(runs))
    print("| Fight | Runs reaching it | Ended here | Deaths per run (avg) | Deaths, worst run | Took the most |")
    print("|---|--:|--:|--:|--:|---|")
    for fight, _, _ in FIGHTS:
        here = [r for r in rows if r["fight"] == fight]
        if not here:
            continue
        ended = sum(1 for r in here if r["result"] != "won")
        deaths = [len(r["deaths"]) for r in here]
        took = collections.Counter(b for r in here for b in r.get("by", []))
        print("| %s | %d | %d | %.1f | %d | %s |" % (fight, len(here), ended, sum(deaths) / len(deaths), max(deaths),
              ", ".join("%s %d" % (k.title(), v) for k, v in took.most_common(3))))
    finished = [s for s in runs if any(r["seed"] == s and r["fight"] == FIGHTS[-1][0] and r["result"] == "won" for r in rows)]
    print("\nruns that beat %s: %d of %d" % (FIGHTS[-1][0], len(finished), len(runs)))


if __name__ == "__main__":
    main()
