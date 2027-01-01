#!/usr/bin/env python3
"""Automated playtest: milestone checks from a new game to the post-game.

Each check builds a throwaway ROM that starts a new game at a set point (a
warp plus a party), plays the real game scripts and battles with button
presses, then reads the save block to confirm the milestone happened:

  boot        new game -> challenge menu in your room -> START ADVENTURE
  wild_exp    a wild battle gives Exp. and stops at the level cap (16)
  trainer     a Viridian Forest trainer battle is won and recorded
  exp_trainer, exp_brock  trainer Exp. matches the level-curve model
  nuzlocke    Nuzlocke: the first catch in an area works, the second is refused
  gym_double  a gym double battle (Psychic Johan) is won
  tower_*     Trainer Tower 1F in the Single, Double and Knockout challenges:
              the foes are that floor's Pokemon, everyone battles at Lv. 50, and
              the player's Pokemon are back to their real level afterwards
  tower_hurt  a hurt Lv. 100 Pokemon keeps its share of HP through the Lv. 50
              rule: no HP wrap-around above max HP (R51)
  tower_hard  on HARD, the tower's trainers keep perfect IVs and a won floor
              doesn't heal the party
  tower_normal  on NORMAL, the tower's trainers have IVs of at most 23, and the
              party is healed after each floor (R52)
  difficulty_npc_back  the settings NPC switches NORMAL back to HARD
  trade_*     the nine in-game trades: each takes the Pokemon it asks for and gives
              its own (Mr. Mime, Jynx, Nidoran F, Farfetch'd, Nidorina, Lickitung,
              Electrode, Tangela, Seel)
  name_rater, name_rater_trade  the Name Rater renames your Pokemon, not a traded one
  tutor_metronome  the Cinnabar Lab tutor teaches Metronome
  tm27_return  the girl in the Route 12 gate gives TM27
  mart_three_island  Three Island's Mart sells Ultra Balls
  icefall_rescue, icefall_rescue_normal  Lorelei's scene in Icefall Cave's back, on both difficulties
  ruin_valley_blocked, ruin_valley_open  the Ruin Valley scientist blocks the Dotted Hole until then;
              then Cut on its Braille opens the door
  selphy_found, selphy_reward  Selphy in the Lost Cave, walked home, and her reward
  aide_*      Prof. Oak's aides: each gives its item once the Kanto Pokedex has
              enough caught, and not one short (Route 2 HM05 10, Route 10
              Everstone 20, Route 11 Itemfinder 30, Route 16 Amulet Coin 40,
              Route 15 Exp. Share 50)
  misty, surge  their real gym scripts: battle won, badge awarded
  berry_shop  buy a Cheri Berry at the Celadon 2F berry stand (it lands in the Berry Pouch)
  held_item_shop  buy Leftovers at the post-game Trainer Tower lobby shop
  tower_prize the Trainer Tower prize is given again on a second clear
  tower_record   a new Trainer Tower record time gives the bonus prize
  trader      the Trainer Tower lobby trader swaps 3 Star Pieces for a Master Ball
  trader_limit  ... but only once per Trainer Tower clear
  trader_ppup   ... and 3 PP Ups for a PP Max
  nuzlocke_blackout    Nuzlocke: losing an ordinary trainer battle ends the run
  nuzlocke_poison  Nuzlocke: a field-poison black-out after a Trainer Tower loss still ends the run
  exp_share   Party Exp. Share: the Pokemon that didn't battle levels up too
  tuner_*     the team tuner in the Viridian Pokemon Center: a nature, an egg move, an IV
  summary_no_edit  the ordinary summary screen no longer edits IVs/EVs (the tuner does)
  safari_free the Safari Zone: free entry, no Safari Game, and back out to Fuchsia
  prize_money the Celadon prize counter sells ABRA for money, no COIN CASE
  friendship  friendship gains are tripled (+15 for a level-up at 70)
  daycare_egg, egg_hatch  faster breeding: an egg every 256 steps, hatching in half the steps
  vr_rematch  the VS Seeker in Victory Road: Naomi's rematch team (Lv. 56 Persian)
  brock       Brock's real gym script: battle won, Boulder Badge awarded
  difficulty_hard, difficulty_normal  Koga's lead has the bot's stats on each difficulty (R44)

A check fails if its state isn't reached, which also catches crashes and
softlocks. Screenshots of every check go to the output directory.

usage: python3 tools/hack/playtest/playtest.py [check ...] [--out DIR]
needs: a built tree (make), git, and the harness built from harness.c:
  gcc -O2 -w -o tools/hack/playtest/harness tools/hack/playtest/harness.c -lmgba
The scenario edits to the source are always reverted (git checkout).
"""
import json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
HARNESS = os.path.join(HERE, "harness")


def read(p):
    return open(os.path.join(R, p), encoding="utf-8").read()


# ---------------------------------------------------------------- constants
DEFS = {}
for f in ("include/constants/flags.h", "include/constants/vars.h", "include/constants/opponents.h", "include/constants/map_groups.h"):
    for name, val in re.findall(r"#define (\w+)\s+([^/\n]+)", read(f)):
        DEFS[name] = val.strip()


def const(expr, depth=0):
    """Evaluate a constant name or expression from the headers."""
    if depth > 20:
        raise ValueError(expr)
    expr = DEFS.get(expr, expr)
    expr = re.sub(r"\b[A-Za-z_]\w*\b", lambda m: str(const(m.group(0), depth + 1)) if m.group(0) in DEFS else m.group(0), expr)
    return int(eval(expr, {}))


SB1_FLAGS, SB1_VARS, SB1_ITEMS, SB1_BAG, SB1_BALLS = 0x0EE0, 0x1000, 0x0310, 0x054C, 0x0430  # flags, vars, Items, Berry Pouch, Poke Balls
SYMS = {}
for addr, name in re.findall(r"^\s+0x([0-9a-f]{8})\s+(g\w+)(?:\s*=\s*\.)?$", read("pokefirered.map"), re.M):
    SYMS[name] = int(addr, 16)

# ---------------------------------------------------------------- scenarios
INTRO = "wait 2100\npress S 6\nwait 120\n" + ("press A 4\nwait 20\n" * 5) * 18 + "wait 200\n"
GENTLEMAN = ("data/maps/ViridianCity_PokemonCenter_1F/scripts.inc",
             "\tmsgbox ViridianCity_PokemonCenter_1F_Text_FeelFreeToUsePC, MSGBOX_NPC\n\tend\n\n"
             "ViridianCity_PokemonCenter_1F_EventScript_Youngster")
VIRIDIAN = ["MAP_VIRIDIAN_CITY_POKEMON_CENTER_1F", 13, 5]


def gentleman(script):
    return [GENTLEMAN[0], GENTLEMAN[1], script + "\n\tend\n\nViridianCity_PokemonCenter_1F_EventScript_Youngster"]


# A battle the gentleman starts only once, however often the test presses A afterwards.
ONCE = "\tgoto_if_set FLAG_HIDE_SAFFRON_ROCKETS, ViridianCity_PokemonCenter_1F_EventScript_Youngster\n\tsetflag FLAG_HIDE_SAFFRON_ROCKETS\n"


def mash(n, wait=120):
    return "".join(f"press A 6\nwait {wait}\n" for _ in range(n))


TUNER_TALK = "wait 150\npress U 2\nwait 30\npress A 6\nwait 120\npress A 6\nwait 90\n"  # face the tuner, past his intro
TALK_LEFT = "wait 120\npress L 2\nwait 30\npress A 6\nwait 300\n"


def _dex(n):
    """Scenario code: the first n Kanto Pokemon seen and caught."""
    return ["{ u16 i; for (i = 1; i <= %d; i++) { GetSetPokedexFlag(i, FLAG_SET_SEEN); "
            "GetSetPokedexFlag(i, FLAG_SET_CAUGHT); } }" % n]


# Prof. Oak's aides: name -> map, where to stand, the way to face, Pokemon needed, flag, item (Items pocket)
AIDES = {
    "route2": ("MAP_ROUTE2_EAST_BUILDING", 4, 7, "U", 10, "FLAG_GOT_HM05", None),
    "route10": ("MAP_ROUTE10_POKEMON_CENTER_1F", 11, 5, "R", 20, "FLAG_GOT_EVERSTONE_FROM_OAKS_AIDE", "ITEM_EVERSTONE"),
    "route11": ("MAP_ROUTE11_EAST_ENTRANCE_2F", 2, 7, "U", 30, "FLAG_GOT_ITEMFINDER", None),
    "route16": ("MAP_ROUTE16_NORTH_ENTRANCE_2F", 10, 7, "U", 40, "FLAG_GOT_AMULET_COIN_FROM_OAKS_AIDE", "ITEM_AMULET_COIN"),
    "route15": ("MAP_ROUTE15_WEST_ENTRANCE_2F", 5, 6, "U", 50, "FLAG_GOT_EXP_SHARE_FROM_OAKS_AIDE", "ITEM_EXP_SHARE"),
}


def _aide_checks():
    out = {}
    for name, (m, x, y, face, n, flag, item) in AIDES.items():
        body = f"wait 120\npress {face} 2\nwait 30\npress A 6\nwait 200\n" + mash(12, 90)
        for short in (False, True):
            want = 0 if short else 1
            expect = [("flag", flag, want)] + ([("bag_has", item, want)] if item else [])
            out[f"aide_{name}" + ("_short" if short else "")] = dict(
                scenario={"party": [["BULBASAUR", 10, ["TACKLE"]]], "set": ["FLAG_SYS_POKEDEX_GET"],
                          "code": _dex(n - 1 if short else n), "warp": [m, x, y]},
                body=body, expect=expect)
    return out
CHECKS = {
    "boot": dict(
        scenario=None,
        body="wait 200\n" + mash(2) + "shot challenge_menu\n" + "".join("press D 6\nwait 15\n" for _ in range(6))
             + "shot challenge_done\npress A 6\nwait 60\n" + mash(10),
        expect=[("var", "VAR_MAP_SCENE_PALLET_TOWN_PLAYERS_HOUSE_2F", 2)]),
    "wild_exp": dict(
        scenario={"party": [["RATTATA", 14, ["HYPER_FANG"]]], "set": ["FLAG_HACK_LEVEL_CAP"], "warp": VIRIDIAN,
                  "patch": [gentleman("\tsetwildbattle SPECIES_RATTATA, 5\n\tdowildbattle"),
                            ["src/battle_script_commands.c", "expYield * gBattleMons[gBattlerFainted].level / 5;",
                             "expYield * gBattleMons[gBattlerFainted].level * 30;"]]},
        body=TALK_LEFT + mash(30, 90),
        expect=[("level", 0, 16)]),
    "trainer": dict(
        scenario={"party": [["PIDGEOT", 30, ["WING_ATTACK"]]], "warp": VIRIDIAN,
                  "patch": [gentleman("\ttrainerbattle_no_intro TRAINER_BUG_CATCHER_RICK, ViridianCity_PokemonCenter_1F_Text_FeelFreeToUsePC")]},
        body=TALK_LEFT + mash(40, 90),
        expect=[("flag", "TRAINER_FLAGS_START + TRAINER_BUG_CATCHER_RICK", 1)]),
    "exp_trainer": dict(
        # Exp. from a trainer matches tools/hack/balance/level_curve.py: Bug Catcher Rick's Lv. 7
        # Weedle and Caterpie give a Lv. 30 Mewtwo (slow, 33,750 Exp.) 84 between them (double Exp.).
        scenario={"party": [["MEWTWO", 30, ["CONFUSION"]]], "warp": VIRIDIAN,
                  "patch": [gentleman(ONCE + "\ttrainerbattle_no_intro TRAINER_BUG_CATCHER_RICK, ViridianCity_PokemonCenter_1F_Text_FeelFreeToUsePC")]},
        body=TALK_LEFT + mash(40, 90),
        expect=[("exp", 0, 33834)]),
    "exp_brock": dict(
        # ... and Brock's Geodude 13, Rhyhorn 13 and Onix 16 give it 1,164 (level_curve.py).
        scenario={"party": [["MEWTWO", 30, ["PSYCHIC"]]], "warp": VIRIDIAN,
                  "patch": [gentleman(ONCE + "\ttrainerbattle_no_intro TRAINER_LEADER_BROCK, ViridianCity_PokemonCenter_1F_Text_FeelFreeToUsePC")]},
        body=TALK_LEFT + mash(50, 90),
        expect=[("exp", 0, 34914)]),
    "pewter_machop": dict(
        # The old man in Pewter City's south-west house gives a Lv. 10 Machop that knows Low Kick, once.
        scenario={"party": [["PIDGEY", 5, ["TACKLE"]]], "warp": ["MAP_PEWTER_CITY_HOUSE2", 3, 4]},
        body="wait 150\npress U 2\nwait 30\npress A 6\nwait 120\n" + "press B 6\nwait 90\n" * 14,
        expect=[("flag", "FLAG_HACK_GOT_PEWTER_MACHOP", 1), ("party_count", None, 2), ("level", 1, 10),
                ("knows_move", (1, "MOVE_LOW_KICK"), 1)]),
    # Cerulean Cave's Mewtwo won't battle until the round 2 Champion is beaten (R40): talking to it
    # first gives a hint and no battle, after it's the Lv. 70 battle.
    "mewtwo_locked": dict(
        scenario={"party": [["PIDGEY", 50, ["TACKLE"]]], "warp": ["MAP_CERULEAN_CAVE_B1F", 7, 13]},
        body="wait 150\npress U 2\nwait 30\npress A 6\nwait 200\n" + "press B 6\nwait 120\n" * 8 + "BATTLE_PEEK\n",
        expect=[("foe", "SPECIES_NONE", 0), ("flag", "FLAG_FOUGHT_MEWTWO", 0), ("map", None, "MAP_CERULEAN_CAVE_B1F")]),
    "mewtwo_unlocked": dict(
        scenario={"party": [["PIDGEY", 50, ["TACKLE"]]], "set": ["FLAG_HACK_TRUE_ENDGAME"],
                  "warp": ["MAP_CERULEAN_CAVE_B1F", 7, 13]},
        body="wait 150\npress U 2\nwait 30\npress A 6\nwait 200\n" + "press B 6\nwait 120\n" * 8 + "BATTLE_PEEK\n",
        expect=[("foe", "SPECIES_MEWTWO", 70)]),
    # Knocked out, Mewtwo flies off and is back when the player returns (R50); vanilla set
    # FLAG_FOUGHT_MEWTWO and it was gone for good. Articuno, Zapdos and Moltres share the change.
    "mewtwo_returns": dict(
        scenario={"party": [["MEWTWO", 100, ["SHADOW_BALL"]]], "set": ["FLAG_HACK_TRUE_ENDGAME"],
                  "warp": ["MAP_CERULEAN_CAVE_B1F", 7, 13]},
        body="wait 150\npress U 2\nwait 30\npress A 6\nwait 200\n" + "press B 6\nwait 120\n" * 4
             + "BATTLE_PEEK\n" + mash(40, 90) + "press B 6\nwait 90\n" * 6,
        expect=[("flag", "FLAG_FOUGHT_MEWTWO", 0), ("flag", "FLAG_HIDE_MEWTWO", 1), ("map", None, "MAP_CERULEAN_CAVE_B1F")]),
    # A road Snorlax that isn't caught naps beside the road (R50): beaten on Route 12, it's at
    # 8,64 beside the bridge; there it can be woken again and caught, and then it's gone.
    "snorlax_naps": dict(
        scenario={"party": [["MACHAMP", 100, ["CROSS_CHOP"]]], "set": ["FLAG_GOT_POKE_FLUTE"],
                  "warp": ["MAP_ROUTE12", 14, 71]},
        body="wait 150\npress U 2\nwait 30\npress A 6\nwait 200\npress A 6\nwait 200\n"
             + "press B 6\nwait 150\n" * 6 + "BATTLE_PEEK\n" + mash(30, 90) + "press B 6\nwait 90\n" * 6
             + "press U 16\nwait 10\n" * 6 + "shot snorlax_nap_spot\n",
        expect=[("foe", "SPECIES_SNORLAX", 30), ("flag", "FLAG_HIDE_ROUTE_12_SNORLAX", 1),
                ("flag", "FLAG_HACK_CAUGHT_SNORLAX_12", 0), ("flag", "FLAG_HACK_HIDE_NAP_SNORLAX_12", 0)]),
    "snorlax_nap_caught": dict(
        scenario={"party": [["MACHAMP", 100, ["CROSS_CHOP"]]], "items": [["MASTER_BALL", 1]],
                  "set": ["FLAG_GOT_POKE_FLUTE", "FLAG_HIDE_ROUTE_12_SNORLAX", "FLAG_WOKE_UP_ROUTE_12_SNORLAX"],
                  "warp": ["MAP_ROUTE12", 8, 63]},
        body="wait 150\npress D 2\nwait 30\npress A 6\nwait 200\npress A 6\nwait 200\n"
             + "press B 6\nwait 150\n" * 12 + "BATTLE_PEEK\n"
             + "press R 6\nwait 30\npress A 6\nwait 150\npress R 6\nwait 40\npress R 6\nwait 40\n"
               "press A 6\nwait 40\npress A 6\nwait 400\n" + "press B 6\nwait 120\n" * 10,
        expect=[("foe", "SPECIES_SNORLAX", 30), ("party_count", None, 2),
                ("flag", "FLAG_HACK_CAUGHT_SNORLAX_12", 1), ("flag", "FLAG_HACK_HIDE_NAP_SNORLAX_12", 1)]),
    "snorlax16_nap": dict(
        # Route 16's, already woken and not caught: napping at 27,9, north of the road.
        scenario={"party": [["MACHAMP", 100, ["CROSS_CHOP"]]], "set": ["FLAG_GOT_POKE_FLUTE", "FLAG_HIDE_ROUTE_16_SNORLAX"],
                  "warp": ["MAP_ROUTE16", 28, 9]},
        body="wait 150\nshot snorlax16_nap_spot\npress L 2\nwait 30\npress A 6\nwait 200\npress A 6\nwait 200\n"
             + "press B 6\nwait 150\n" * 12 + "BATTLE_PEEK\n",
        expect=[("foe", "SPECIES_SNORLAX", 30), ("flag", "FLAG_HACK_HIDE_NAP_SNORLAX_16", 0)]),
    # R53: beating a Victory Road rematch no longer counts as catching a road Snorlax. R50 kept
    # the Snorlax flags in the trainer slots Naomi's and Dawson's rematches use, so beating
    # Naomi's rematch made Route 12's napping Snorlax vanish for good, and Dawson's Route 16's.
    "snorlax_after_vr_rematch": dict(
        scenario={"party": [["MACHAMP", 100, ["CROSS_CHOP"]]],
                  "set": ["FLAG_GOT_POKE_FLUTE", "FLAG_HIDE_ROUTE_12_SNORLAX", "FLAG_WOKE_UP_ROUTE_12_SNORLAX",
                          "TRAINER_FLAGS_START + TRAINER_HACK_VR_COOLTRAINER_NAOMI",
                          "TRAINER_FLAGS_START + TRAINER_HACK_VR_COOLTRAINER_ROLANDO"],
                  "warp": ["MAP_ROUTE12", 8, 63]},
        body="wait 150\nshot snorlax_after_vr_rematch\npress D 2\nwait 30\npress A 6\nwait 200\npress A 6\nwait 200\n"
             + "press B 6\nwait 150\n" * 12 + "BATTLE_PEEK\n",
        expect=[("foe", "SPECIES_SNORLAX", 30), ("flag", "FLAG_HACK_CAUGHT_SNORLAX_12", 0),
                ("flag", "TRAINER_FLAGS_START + TRAINER_HACK_VR_COOLTRAINER_NAOMI", 1)]),
    "snorlax16_after_vr_rematch": dict(
        scenario={"party": [["MACHAMP", 100, ["CROSS_CHOP"]]],
                  "set": ["FLAG_GOT_POKE_FLUTE", "FLAG_HIDE_ROUTE_16_SNORLAX",
                          "TRAINER_FLAGS_START + TRAINER_HACK_VR_POKEMANIAC_DAWSON",
                          "TRAINER_FLAGS_START + TRAINER_HACK_VR_BLACK_BELT_DAISUKE"],
                  "warp": ["MAP_ROUTE16", 28, 9]},
        body="wait 150\npress L 2\nwait 30\npress A 6\nwait 200\npress A 6\nwait 200\n"
             + "press B 6\nwait 150\n" * 12 + "BATTLE_PEEK\n",
        expect=[("foe", "SPECIES_SNORLAX", 30), ("flag", "FLAG_HACK_CAUGHT_SNORLAX_16", 0),
                ("flag", "TRAINER_FLAGS_START + TRAINER_HACK_VR_POKEMANIAC_DAWSON", 1)]),
    # The two gym double battles no playthrough ever fought (all runs to R49): talking to the
    # trainer starts the double battle, and two Pokémon win it.
    "doubles_viridian": dict(
        scenario={"party": [["MEWTWO", 100, ["SURF"]], ["GYARADOS", 100, ["SURF"]]],
                  "set": ["FLAG_BADGE07_GET"], "warp": ["MAP_VIRIDIAN_CITY_GYM", 6, 9]},
        body="wait 150\npress U 2\nwait 30\npress A 6\nwait 120\n" + mash(80, 90),
        expect=[("flag", "TRAINER_FLAGS_START + TRAINER_COOLTRAINER_SAMUEL", 1), ("map", None, "MAP_VIRIDIAN_CITY_GYM")]),
    "doubles_celadon": dict(
        scenario={"party": [["CHARIZARD", 100, ["FLAMETHROWER"]], ["MACHAMP", 100, ["CROSS_CHOP"]]],
                  "set": ["FLAG_BADGE03_GET"], "warp": ["MAP_CELADON_CITY_GYM", 8, 10]},
        body="wait 150\npress R 2\nwait 30\npress A 6\nwait 120\n" + mash(80, 90),
        expect=[("flag", "TRAINER_FLAGS_START + TRAINER_BEAUTY_BRIDGET", 1), ("map", None, "MAP_CELADON_CITY_GYM")]),
    # Strength with HM04 in the bag and nobody knowing it (the hack's field moves): push the
    # Warden's house boulder off the Rare Candy and pick it up.
    "strength_boulder": dict(
        scenario={"party": [["MACHAMP", 50, ["CROSS_CHOP"]]], "items": [["HM04", 1]],
                  "set": ["FLAG_BADGE04_GET"], "warp": ["MAP_FUCHSIA_CITY_WARDENS_HOUSE", 10, 6]},
        body="wait 150\npress R 2\nwait 30\npress A 6\nwait 120\n" + "press A 6\nwait 150\n" * 4
             + "shot strength_ready\npress R 16\nwait 60\npress R 16\nwait 60\nshot strength_pushed\n"
               "press U 2\nwait 30\npress A 6\nwait 150\n" + "press B 6\nwait 90\n" * 4,
        expect=[("bag_has", "ITEM_RARE_CANDY", 1)]),
    "nuzlocke": dict(
        scenario={"party": [["MEWTWO", 50, ["CONFUSION"]]], "items": [["MASTER_BALL", 3]],
                  "set": ["FLAG_HACK_NUZLOCKE", "FLAG_SYS_POKEDEX_GET"], "warp": VIRIDIAN,
                  "patch": [gentleman("\tsetwildbattle SPECIES_CATERPIE, 3\n\tdowildbattle"),
                            ["src/scrcmd.c", "    StartScriptedWildBattle();\n    ScriptContext_Stop();",
                             "    { extern bool8 gHackRandomEncounter; gHackRandomEncounter = TRUE; }\n"
                             "    StartScriptedWildBattle();\n    ScriptContext_Stop();"]]},
        # Battle 1: Bag -> Poke Balls -> Master Ball -> Use. Battle 2: the same, refused, then run.
        body=(TALK_LEFT + "press A 6\nwait 200\npress R 6\nwait 30\npress A 6\nwait 150\npress R 6\nwait 40\npress R 6\n"
              "wait 40\npress A 6\nwait 40\npress A 6\nwait 400\n" + "press B 6\nwait 120\n" * 10 +
              TALK_LEFT + "press A 6\nwait 200\npress R 6\nwait 30\npress A 6\nwait 150\npress A 6\nwait 40\n"
              "press A 6\nwait 150\npress A 6\nwait 60\npress B 6\nwait 60\npress B 6\nwait 120\n"
              "press D 6\nwait 20\npress R 6\nwait 20\npress A 6\nwait 300\n" + mash(4)),
        expect=[("party_count", None, 2)]),
    "gym_double": dict(
        scenario={"party": [["MEWTWO", 60, ["SHADOW_BALL"]], ["SNORLAX", 60, ["BODY_SLAM"]]], "warp": VIRIDIAN,
                  "patch": [gentleman("\ttrainerbattle_double TRAINER_PSYCHIC_JOHAN, ViridianCity_PokemonCenter_1F_Text_FeelFreeToUsePC, "
                                      "ViridianCity_PokemonCenter_1F_Text_FeelFreeToUsePC, Hack_Text_GymDoubleNotEnough")]},
        body=TALK_LEFT + mash(80, 90),
        expect=[("flag", "TRAINER_FLAGS_START + TRAINER_PSYCHIC_JOHAN", 1)]),
    # Trainer Tower: the challenge is started in the scenario setup, then the
    # player steps onto the floor's battle trigger on 1F. Mid-battle, the foes
    # must be real species from that floor's data, and every battler (the
    # player's Lv. 100 Mewtwo too) must be Lv. 50 under the tower's Lv. 50 rule.
    # After the battle the player's Pokemon are back to Lv. 100.
    "tower_single": dict(
        scenario={"party": [["MEWTWO", 100, ["PSYCHIC"]]], "tower": 0,
                  "warp": ["MAP_TRAINER_TOWER_1F", 10, 14]},
        body="wait 120\npress U 12\nwait 300\n" + mash(12, 90) + "BATTLE_PEEK\n" + mash(60, 90),
        expect=[("tower_foes", 0, 1), ("level", 0, 100)]),
    "tower_double": dict(
        scenario={"party": [["MEWTWO", 100, ["PSYCHIC"]]] * 2, "tower": 1,
                  "warp": ["MAP_TRAINER_TOWER_1F", 9, 14]},
        body="wait 120\npress U 12\nwait 300\n" + mash(12, 90) + "BATTLE_PEEK\n" + mash(60, 90),
        expect=[("tower_foes", 1, 2), ("level", 0, 100), ("level", 1, 100)]),
    "tower_knockout": dict(
        scenario={"party": [["MEWTWO", 100, ["PSYCHIC"]]], "tower": 2,
                  "warp": ["MAP_TRAINER_TOWER_1F", 10, 14]},
        body="wait 120\npress U 12\nwait 300\n" + mash(12, 90) + "BATTLE_PEEK\n" + mash(60, 90),
        expect=[("tower_foes", 2, 1), ("level", 0, 100)]),
    # A hurt Lv. 100 Mewtwo (100 HP of about 416) is scaled to Lv. 50 for the battle. Its
    # HP must keep its share of max HP, not drop below 0 and wrap to about 65,000 (R51).
    "tower_hurt": dict(
        scenario={"party": [["MEWTWO", 100, ["PSYCHIC"]]], "tower": 0,
                  "code": ["{ u16 hp = 100; SetMonData(&gPlayerParty[0], MON_DATA_HP, &hp); }"],
                  "warp": ["MAP_TRAINER_TOWER_1F", 10, 14]},
        body="wait 120\npress U 12\nwait 300\n" + mash(12, 90) + "BATTLE_PEEK\n" + mash(60, 90),
        expect=[("level", 0, 100), ("hp_le_max", 0, 1), ("battle_hp_le", 0, 120)]),
    # A full-HP Mewtwo wins floor 1 against foes patched down to Lv. 5 (the map is still 1F: a
    # loss goes back to the lobby, which heals). The hurt Pidgeot on the bench shows whether the floor healed the party: on HARD
    # no, on NORMAL yes (R52), where the foes' IVs are also at most 23.
    "tower_hard": dict(
        scenario={"party": [["MEWTWO", 100, ["PSYCHIC"]], ["PIDGEOT", 100, ["FLY"]]], "tower": 0,
                  "code": ["{ u16 hp = 10; SetMonData(&gPlayerParty[1], MON_DATA_HP, &hp); }"],
                  "patch": [("src/trainer_tower.c", "s32 level = TOWER_LEVEL; // FireRed QoL+Hard: was GetPartyMaxLevel()", "s32 level = 5;")],
                  "warp": ["MAP_TRAINER_TOWER_1F", 10, 14]},
        body="wait 120\npress U 12\nwait 300\n" + mash(12, 90) + "BATTLE_PEEK\n" + mash(60, 90),
        expect=[("map", None, "MAP_TRAINER_TOWER_1F"), ("hp_full", 1, 0), ("foe_iv_max", 1, 31)]),
    "tower_normal": dict(
        scenario={"party": [["MEWTWO", 100, ["PSYCHIC"]], ["PIDGEOT", 100, ["FLY"]]], "tower": 0,
                  "set": ["FLAG_HACK_NORMAL_DIFFICULTY"],
                  "code": ["{ u16 hp = 10; SetMonData(&gPlayerParty[1], MON_DATA_HP, &hp); }"],
                  "patch": [("src/trainer_tower.c", "s32 level = TOWER_LEVEL; // FireRed QoL+Hard: was GetPartyMaxLevel()", "s32 level = 5;")],
                  "warp": ["MAP_TRAINER_TOWER_1F", 10, 14]},
        body="wait 120\npress U 12\nwait 300\n" + mash(12, 90) + "BATTLE_PEEK\n" + mash(70, 90),
        expect=[("map", None, "MAP_TRAINER_TOWER_1F"), ("hp_full", 1, 1), ("foe_iv_max", 1, 23)]),
    "misty": dict(
        scenario={"party": [["RAICHU", 45, ["THUNDERBOLT"]]] * 2,
                  "set": ["FLAG_SYS_POKEDEX_GET", "FLAG_BADGE01_GET", "TRAINER_FLAGS_START + TRAINER_SWIMMER_MALE_LUIS",
                          "TRAINER_FLAGS_START + TRAINER_PICNICKER_DIANA"],
                  "warp": ["MAP_CERULEAN_CITY_GYM", 8, 7]},
        body="wait 120\npress U 2\nwait 30\npress A 6\nwait 200\n" + mash(90, 90),
        expect=[("flag", "FLAG_BADGE02_GET", 1)]),
    "surge": dict(
        scenario={"party": [["GOLEM", 45, ["EARTHQUAKE"]]] * 2,
                  "set": ["FLAG_SYS_POKEDEX_GET", "FLAG_BADGE01_GET", "FLAG_BADGE02_GET"],
                  "warp": ["MAP_VERMILION_CITY_GYM", 5, 3]},
        body="wait 120\npress U 2\nwait 30\npress A 6\nwait 200\n" + mash(90, 90),
        expect=[("flag", "FLAG_BADGE03_GET", 1)]),
    "berry_shop": dict(
        # Celadon 2F berry stand: Buy -> Cheri Berry -> x1 -> yes.
        scenario={"party": [["PIDGEY", 10]], "warp": ["MAP_CELADON_CITY_DEPARTMENT_STORE_2F", 3, 7]},
        body=("wait 150\npress L 2\nwait 30\npress A 6\nwait 120\npress A 6\nwait 120\npress A 6\nwait 60\n"
              "press A 6\nwait 60\npress A 6\nwait 90\npress A 6\nwait 90\npress B 6\nwait 60\npress B 6\nwait 90\n" + mash(3)),
        expect=[("bag_has", "ITEM_CHERI_BERRY", 1)]),
    "held_item_shop": dict(
        # Trainer Tower lobby shop (post-game): buy Leftovers, the first held item after the 9 consumables.
        scenario={"party": [["PIDGEY", 10]], "warp": ["MAP_TRAINER_TOWER_LOBBY", 14, 10],
                  "patch": [["src/new_game.c", "(void)slot;", "(void)slot; SetMoney(&gSaveBlock1Ptr->money, 50000);"]]},
        body=("wait 150\npress U 2\nwait 30\npress A 6\nwait 120\npress A 6\nwait 120\n" + "press D 6\nwait 10\n" * 9 +
              "press A 6\nwait 60\npress A 6\nwait 60\npress A 6\nwait 90\npress A 6\nwait 90\npress B 6\nwait 60\npress B 6\nwait 90\n" + mash(3)),
        expect=[("bag_has", "ITEM_LEFTOVERS", 1)]),
    "tower_prize": dict(
        # The Trainer Tower prize, twice: every clear now gives one.
        scenario={"party": [["PIDGEY", 10]], "warp": VIRIDIAN,
                  "patch": [gentleman("\tlock\n\tsetvar VAR_0x8005, 0\n\tttower_startchallenge\n\tttower_giveprize\n"
                                      "\tttower_startchallenge\n\tttower_giveprize\n\tcopyvar VAR_0x402A, VAR_RESULT\n\trelease")]},
        body=TALK_LEFT + mash(4),
        expect=[("bag_any", ["ITEM_UP_GRADE", "ITEM_NUGGET", "ITEM_PP_UP", "ITEM_PP_MAX", "ITEM_BIG_PEARL", "ITEM_STAR_PIECE"], 1),
                ("var", "VAR_0x402A", 0)]),
    "tower_record": dict(
        # A new Trainer Tower record time: the roof script's record check gives the bonus prize.
        scenario={"party": [["PIDGEY", 10]], "warp": VIRIDIAN,
                  "patch": [gentleman("\tlock\n\tsetvar VAR_0x8005, 0\n\tttower_startchallenge\n"
                                      "\tcall TrainerTower_Roof_EventScript_CheckFinalTime")]},
        body=TALK_LEFT + mash(10),
        expect=[("bag_any", ["ITEM_MASTER_BALL", "ITEM_RARE_CANDY", "ITEM_STAR_PIECE", "ITEM_PP_MAX"], 1)]),
    "trader": dict(
        # The Trainer Tower lobby trader: 3 Star Pieces for a Master Ball.
        scenario={"party": [["PIDGEY", 10]], "items": [["STAR_PIECE", 3]], "set": ["FLAG_HACK_TRADER_BALL"],
                  "warp": ["MAP_TRAINER_TOWER_LOBBY", 3, 12]},
        body=TALK_LEFT + mash(10) + "press B 6\nwait 90\npress A 6\nwait 120\n",
        expect=[("bag_has", "ITEM_MASTER_BALL", 1), ("bag_has", "ITEM_STAR_PIECE", 0), ("flag", "FLAG_HACK_TRADER_BALL", 0)]),
    "trader_limit": dict(
        # No Trainer Tower clear since the last Master Ball trade: the trader says no.
        scenario={"party": [["PIDGEY", 10]], "items": [["STAR_PIECE", 3]], "warp": ["MAP_TRAINER_TOWER_LOBBY", 3, 12]},
        body=TALK_LEFT + mash(10) + "press B 6\nwait 90\npress A 6\nwait 120\n",
        expect=[("bag_has", "ITEM_MASTER_BALL", 0), ("bag_has", "ITEM_STAR_PIECE", 1)]),
    "trader_ppup": dict(
        # The trader's third option: 3 PP Ups for a PP Max.
        scenario={"party": [["PIDGEY", 10]], "items": [["PP_UP", 3]], "warp": ["MAP_TRAINER_TOWER_LOBBY", 3, 12]},
        body=TALK_LEFT + mash(5) + "press D 6\nwait 20\npress D 6\nwait 20\n" + mash(5) + "press B 6\nwait 90\npress A 6\nwait 120\n",
        expect=[("bag_has", "ITEM_PP_MAX", 1), ("bag_has", "ITEM_PP_UP", 0)]),
    "nuzlocke_blackout": dict(
        # Nuzlocke: losing an ordinary trainer battle ends the run.
        scenario={"party": [["MAGIKARP", 5, ["SPLASH"]]], "set": ["FLAG_HACK_NUZLOCKE", "FLAG_SYS_POKEDEX_GET"], "warp": VIRIDIAN,
                  "patch": [gentleman("\ttrainerbattle_no_intro TRAINER_LEADER_BROCK, ViridianCity_PokemonCenter_1F_Text_FeelFreeToUsePC")]},
        body=TALK_LEFT + mash(40, 90),
        expect=[("flag", "FLAG_HACK_NUZLOCKE", 0)]),  # the "run over" flag is cleared once its message shows
    "nuzlocke_poison": dict(
        # Nuzlocke: lose in the Trainer Tower (an exhibition battle, no black-out),
        # then black out from field poison. The run must end. (The test makes the
        # Tower loss leave the Pokemon poisoned at 1 HP.)
        scenario={"party": [["MAGIKARP", 5, ["SPLASH"]]], "tower": 0, "set": ["FLAG_HACK_NUZLOCKE", "FLAG_SYS_POKEDEX_GET"],
                  "warp": ["MAP_TRAINER_TOWER_1F", 10, 14],
                  "patch": [["src/trainer_tower.c", "static void TrainerTowerSetPlayerLost(void)\n{\n",
                             "static void TrainerTowerSetPlayerLost(void)\n{\n    { u16 hp = 1; u32 st = 8; SetMonData(&gPlayerParty[0], MON_DATA_HP, &hp);"
                             " SetMonData(&gPlayerParty[0], MON_DATA_STATUS, &st); }\n"]]},
        body=("wait 120\npress U 12\nwait 300\n" + mash(40, 90) + "shot nuzlocke_poison_lobby\n" +
              "".join("press D 16\nwait 20\npress U 16\nwait 20\n" for _ in range(20)) + mash(16, 90)),
        expect=[("flag", "FLAG_HACK_NUZLOCKE", 0)]),
    "exp_share": dict(
        # Party Exp. Share: the Pokemon that didn't battle still levels up.
        scenario={"party": [["PIDGEOT", 40, ["WING_ATTACK"]], ["RATTATA", 5, ["TACKLE"]]],
                  "set": ["FLAG_HACK_PARTY_EXP_SHARE"], "warp": VIRIDIAN,
                  "patch": [gentleman("\tsetwildbattle SPECIES_RATTATA, 20\n\tdowildbattle")]},
        body=TALK_LEFT + mash(30, 90),
        expect=[("level_min", 1, 6), ("level", 0, 40)]),
    "tuner_nature": dict(
        # The team tuner (Viridian Pokemon Center): raise Attack, lower Sp. Atk -> Adamant (nature 3).
        scenario={"party": [["BULBASAUR", 5, ["TACKLE"]]], "warp": ["MAP_VIRIDIAN_CITY_POKEMON_CENTER_1F", 8, 4]},
        body=(TUNER_TALK + "press A 6\nwait 90\npress A 6\nwait 150\npress A 6\nwait 150\n"   # NATURE, which mon, pick it
              + "press A 6\nwait 90\n"                                                          # raise: ATTACK
              + "press D 6\nwait 15\npress D 6\nwait 15\npress D 6\nwait 15\npress A 6\nwait 200\n"  # lower: SP. ATK
              + "press A 6\nwait 90\npress B 6\nwait 90\n" + mash(3)),
        expect=[("nature", 0, 3)]),
    "tuner_moves": dict(
        # The tuner's MOVES: a Lv. 5 Bulbasaur that knows all its level-up moves gets
        # its first egg move, Light Screen.
        scenario={"party": [["BULBASAUR", 5, ["TACKLE", "GROWL", "VINE_WHIP"]]], "warp": ["MAP_VIRIDIAN_CITY_POKEMON_CENTER_1F", 8, 4]},
        body=(TUNER_TALK + "press D 6\nwait 15\n" * 4 + "press A 6\nwait 90\n"                    # MOVES
              + "press A 6\nwait 150\npress A 6\nwait 150\npress A 6\nwait 150\n"   # which mon, pick it, which move
              + "press A 6\nwait 90\npress A 6\nwait 90\n" + mash(4, 90) + "press B 6\nwait 90\n" + mash(3)),
        expect=[("knows_move", (0, "MOVE_LIGHT_SCREEN"), 1)]),
    "tuner_ivs": dict(
        # The tuner's IVs/EVs: the summary opens on the skills page; START, raise the
        # HP IV from 10 by five, START saves.
        scenario={"party": [["BULBASAUR", 5, ["TACKLE"]]], "warp": ["MAP_VIRIDIAN_CITY_POKEMON_CENTER_1F", 8, 4],
                  "code": ["{ u8 iv = 10; SetMonData(&gPlayerParty[0], MON_DATA_HP_IV, &iv); }"]},
        body=(TUNER_TALK + "press D 6\nwait 15\npress D 6\nwait 15\npress A 6\nwait 90\n"
              + "press A 6\nwait 60\npress A 6\nwait 60\npress A 6\nwait 90\npress A 6\nwait 150\npress A 6\nwait 300\n"  # how-to, which mon, pick
              + "press S 6\nwait 60\n" + "press R 6\nwait 20\n" * 5 + "shot tuner_ivs_editing\npress S 6\nwait 60\nshot tuner_ivs_editor\n"
              + "press B 6\nwait 200\npress B 6\nwait 90\n" + mash(3)),
        expect=[("iv", (0, 0), 15)]),
    "tuner_hp": dict(
        # The tuner's HIDDEN POWER: all IVs 10 (Fighting, power 70) -> Fire, by moving
        # the fewest IVs one point: Attack and Sp. Def to 11 (power stays 70).
        scenario={"party": [["BULBASAUR", 5, ["TACKLE"]]], "warp": ["MAP_VIRIDIAN_CITY_POKEMON_CENTER_1F", 8, 4],
                  "code": ["{ u8 iv = 10, i; for (i = 0; i < 6; i++) SetMonData(&gPlayerParty[0], MON_DATA_HP_IV + i, &iv); }"]},
        body=(TUNER_TALK + "press D 6\nwait 15\n" * 3 + "press A 6\nwait 90\n"                    # HIDDEN POWER
              + "press A 6\nwait 150\npress A 6\nwait 150\npress A 6\nwait 90\n"   # which mon, pick it, its type
              + "press D 6\nwait 15\n" * 4 + "press A 6\nwait 200\nshot tuner_hp_done\n"   # FIRE
              + "press A 6\nwait 90\npress B 6\nwait 90\n" + mash(3)),
        expect=[("iv", (0, 0), 10), ("iv", (0, 1), 11), ("iv", (0, 2), 10), ("iv", (0, 3), 10), ("iv", (0, 4), 10), ("iv", (0, 5), 11)]),
    "tuner_hidden_ability": dict(
        # The tuner's ABILITY: Bulbasaur (Overgrow) is offered Chlorophyll, its hidden
        # ability. "CHLOROPHYLL (hidden)" used to overrun its 20-byte string buffer, and
        # expanding the prompt then copied itself over memory (the game went to pieces).
        scenario={"party": [["BULBASAUR", 5, ["TACKLE"]]], "warp": ["MAP_VIRIDIAN_CITY_POKEMON_CENTER_1F", 8, 4]},
        body=(TUNER_TALK + "press D 6\nwait 15\npress A 6\nwait 90\n"          # ABILITY
              + "press A 6\nwait 150\npress A 6\nwait 150\n"                     # which mon, pick it
              + "shot tuner_ability_offer\npress A 6\nwait 90\npress A 6\nwait 400\n"  # next page, YES
              + "shot tuner_ability_done\npress A 6\nwait 90\npress B 6\nwait 90\n" + mash(3)),
        expect=[("ability_slot", 0, 2), ("map", None, "MAP_VIRIDIAN_CITY_POKEMON_CENTER_1F")]),
    "summary_no_edit": dict(
        # Tuner only: START on the ordinary summary's skills page edits nothing.
        scenario={"party": [["BULBASAUR", 5, ["TACKLE"]]], "warp": VIRIDIAN,
                  "code": ["{ u8 iv = 10; SetMonData(&gPlayerParty[0], MON_DATA_HP_IV, &iv); }"]},
        body=("wait 150\npress S 6\nwait 60\npress A 6\nwait 150\npress A 6\nwait 60\npress A 6\nwait 150\n"  # Start, POKeMON, mon, SUMMARY
              + "press R 6\nwait 60\npress S 6\nwait 60\n" + "press R 6\nwait 20\n" * 5 + "press S 6\nwait 60\nshot summary_no_edit_skills\n"
              + "press B 6\nwait 150\npress B 6\nwait 90\npress B 6\nwait 90\n"),
        expect=[("iv", (0, 0), 10)]),
    "safari_free": dict(
        # The Safari Zone is an ordinary area: walk up to the gate counter, accept the
        # free entry, and you're inside without the Safari Game (no Safari mode, so
        # ordinary battles). Then walk back out to Fuchsia without being asked again.
        scenario={"party": [["PIDGEY", 10]], "warp": ["MAP_FUCHSIA_CITY_SAFARI_ZONE_ENTRANCE", 4, 5]},
        body=("wait 150\npress U 16\nwait 30\npress U 16\nwait 60\n" + mash(9, 90) + "wait 300\nshot safari_free_inside\n"
              + "press D 16\nwait 20\n" * 3 + "wait 200\n" + "press D 16\nwait 20\n" * 5 + "wait 200\n"),
        expect=[("flag", "FLAG_SYS_SAFARI_MODE", 0), ("var", "VAR_MAP_SCENE_FUCHSIA_CITY_SAFARI_ZONE_ENTRANCE", 0),
                ("map", None, "MAP_FUCHSIA_CITY")]),
    "prize_money": dict(
        # The Celadon prize counter sells for money, with no COIN CASE: buy ABRA (900).
        scenario={"party": [["PIDGEY", 10]], "warp": ["MAP_CELADON_CITY_GAME_CORNER_PRIZE_ROOM", 4, 4],
                  "patch": [["src/new_game.c", "(void)slot;", "(void)slot; SetMoney(&gSaveBlock1Ptr->money, 1000);"]]},
        body=("wait 150\npress U 2\nwait 30\npress A 6\nwait 120\npress A 6\nwait 120\npress A 6\nwait 120\n"
              + "press A 6\nwait 200\n" + mash(3, 120) + "press B 6\nwait 120\n" + mash(3)),
        expect=[("party_count", None, 2)]),
    "friendship": dict(
        # Friendship gains are tripled: one level-up at friendship 70 gives +15 (it was +5).
        scenario={"party": [["RATTATA", 14, ["HYPER_FANG"]]], "warp": VIRIDIAN,
                  "code": ["{ u8 f = 70; SetMonData(&gPlayerParty[0], MON_DATA_FRIENDSHIP, &f); }"],
                  "patch": [gentleman("\tsetwildbattle SPECIES_RATTATA, 5\n\tdowildbattle"),
                            ["src/battle_script_commands.c", "expYield * gBattleMons[gBattlerFainted].level / 5;",
                             "expYield * gBattleMons[gBattlerFainted].level * 3;"]]},
        body=TALK_LEFT + mash(30, 90),
        expect=[("level", 0, 15), ("friendship", 0, 85)]),
    "daycare_egg": dict(
        # Two Pokemon that can breed always have an egg: a Ditto and a Pidgey (a 20
        # percent chance before) have one waiting after 256 steps.
        scenario={"party": [["PIDGEY", 10], ["DITTO", 10], ["PIDGEY", 10]], "warp": ["MAP_VIRIDIAN_CITY_POKEMON_CENTER_1F", 8, 6],
                  "code": ["gSaveBlock1Ptr->daycare.mons[0].mon = gPlayerParty[1].box;",
                           "gSaveBlock1Ptr->daycare.mons[1].mon = gPlayerParty[2].box;"]},
        body="wait 150\n" + "".join("press L 16\nwait 2\npress R 16\nwait 2\n" for _ in range(140)),
        expect=[("flag", "FLAG_PENDING_DAYCARE_EGG", 1)]),
    "egg_hatch": dict(
        # Eggs hatch in about half the steps: a Magikarp egg (5 cycles, about 1,530
        # steps before) has hatched after 1,060 steps.
        scenario={"party": [["PIDGEY", 10]], "warp": ["MAP_VIRIDIAN_CITY_POKEMON_CENTER_1F", 8, 6],
                  "code": ["ScriptGiveEgg(SPECIES_MAGIKARP);"]},
        body="wait 150\n" + "".join("press L 16\nwait 2\npress R 16\nwait 2\n" for _ in range(530)) + mash(25, 120),
        expect=[("party_count", None, 2), ("is_egg", 1, 0)]),
    "vr_rematch": dict(
        # The real VS Seeker flow in Victory Road: use it, then challenge Naomi.
        scenario={"party": [["MEWTWO", 70, ["PSYCHIC"]]], "items": [["VS_SEEKER", 1]],
                  "set": ["FLAG_GOT_VS_SEEKER", "FLAG_SYS_POKEDEX_GET", "TRAINER_FLAGS_START + TRAINER_COOLTRAINER_NAOMI"],
                  "warp": ["MAP_VICTORY_ROAD_1F", 14, 8],
                  "patch": [["src/new_game.c", "(void)slot;", "(void)slot; gSaveBlock1Ptr->trainerRematchStepCounter = 100;"]]},
        body=("wait 150\npress S 6\nwait 40\npress D 6\nwait 10\npress D 6\nwait 10\npress A 6\nwait 150\n"
              "press R 6\nwait 40\npress A 6\nwait 40\npress A 6\nwait 400\npress A 6\nwait 120\n"
              "press U 6\nwait 30\npress U 12\nwait 60\npress A 6\nwait 150\n" + mash(6, 120) + "BATTLE_PEEK\n" + mash(10)),
        expect=[("foe", "SPECIES_PERSIAN", 56)]),
    "vs_seeker_no_recharge": dict(
        # R48: the VS Seeker needs no recharge. With its battery empty (a save from before R48,
        # mid-charge) the same Victory Road flow still finds Naomi.
        scenario={"party": [["MEWTWO", 70, ["PSYCHIC"]]], "items": [["VS_SEEKER", 1]],
                  "set": ["FLAG_GOT_VS_SEEKER", "FLAG_SYS_POKEDEX_GET", "TRAINER_FLAGS_START + TRAINER_COOLTRAINER_NAOMI"],
                  "warp": ["MAP_VICTORY_ROAD_1F", 14, 8],
                  "patch": [["src/new_game.c", "(void)slot;", "(void)slot; gSaveBlock1Ptr->trainerRematchStepCounter = 0;"]]},
        body=("wait 150\npress S 6\nwait 40\npress D 6\nwait 10\npress D 6\nwait 10\npress A 6\nwait 150\n"
              "press R 6\nwait 40\npress A 6\nwait 40\npress A 6\nwait 400\npress A 6\nwait 120\n"
              "press U 6\nwait 30\npress U 12\nwait 60\npress A 6\nwait 150\n" + mash(6, 120) + "BATTLE_PEEK\n" + mash(10)),
        expect=[("foe", "SPECIES_PERSIAN", 56)]),
    "pc_back_out": dict(
        # R49: backing out of BILL's PC with B frees its menu's window. Vanilla left it allocated,
        # and about 19 rounds in one visit ran out of windows and hung the game (R48 own-team
        # playtest). After 20 rounds no more windows are in use than after the first, and the
        # game still leaves the PC and goes out of the door.
        scenario={"party": [["PIDGEY", 5, ["TACKLE"]], ["RATTATA", 5, ["TACKLE"]]], "set": ["FLAG_SYS_POKEDEX_GET"],
                  "warp": ["MAP_VIRIDIAN_CITY_POKEMON_CENTER_1F", 11, 2]},
        body=("wait 150\npress U 6\nwait 30\npress A 6\nwait 120\npress A 6\nwait 120\nshot pc_back_out_menu\n"
              + "press A 6\nwait 90\npress A 6\nwait 90\npress A 6\nwait 90\nshot pc_back_out_storage\npress B 6\nwait 90\n"
              + "press A 6\nwait 90\npress A 6\nwait 90\npress A 6\nwait 90\npress B 6\nwait 90\n" * 19
              + "WINDOWS_PEEK\npress B 6\nwait 90\n" + mash(4, 60).replace("A", "B")
              + "press D 16\nwait 8\n" * 4 + "press L 16\nwait 8\n" * 4 + "press D 16\nwait 8\n" * 4 + "wait 200\n"),
        expect=[("windows_max", "after 20 rounds", 3), ("map", "location", "MAP_VIRIDIAN_CITY")]),
    # Difficulty (R44): Koga's lead on HARD has its EVs and chosen nature; on NORMAL it has neither and
    # IVs of 23. The stats (max HP, Attack, Defense, Speed, Sp. Atk, Sp. Def) are the balance bot's,
    # so these also check the bot builds bosses as the game does.
    "difficulty_hard": dict(
        scenario={"party": [["MEWTWO", 70, ["PSYCHIC"]]], "warp": VIRIDIAN,
                  "patch": [gentleman(ONCE + "\ttrainerbattle_no_intro TRAINER_LEADER_KOGA, ViridianCity_PokemonCenter_1F_Text_FeelFreeToUsePC")]},
        body=TALK_LEFT + mash(3, 120) + "BATTLE_PEEK\n" + mash(40, 90),
        expect=[("foe_stats", "SPECIES_KOFFING", (108, 55, 117, 41, 59, 48))]),
    "difficulty_normal": dict(
        scenario={"party": [["MEWTWO", 70, ["PSYCHIC"]]], "set": ["FLAG_HACK_NORMAL_DIFFICULTY"], "warp": VIRIDIAN,
                  "patch": [gentleman(ONCE + "\ttrainerbattle_no_intro TRAINER_LEADER_KOGA, ViridianCity_PokemonCenter_1F_Text_FeelFreeToUsePC")]},
        body=TALK_LEFT + mash(3, 120) + "BATTLE_PEEK\n" + mash(40, 90),
        expect=[("foe_stats", "SPECIES_KOFFING", (83, 60, 81, 38, 56, 45))]),
    "difficulty_normal_rival": dict(
        # R47: NORMAL caps the IVs of every trainer, not just the rebuilt boss teams. The rival's
        # first team (Oak's Lab) has IVs of 31 on HARD: Lv. 6 Charmander 22/14/12/12/14/12.
        scenario={"party": [["MEWTWO", 70, ["PSYCHIC"]]], "set": ["FLAG_HACK_NORMAL_DIFFICULTY"], "warp": VIRIDIAN,
                  "patch": [gentleman(ONCE + "\ttrainerbattle_no_intro TRAINER_RIVAL_OAKS_LAB_CHARMANDER, ViridianCity_PokemonCenter_1F_Text_FeelFreeToUsePC")]},
        body=TALK_LEFT + mash(3, 120) + "BATTLE_PEEK\n" + mash(40, 90),
        expect=[("foe_stats", "SPECIES_CHARMANDER", (22, 13, 11, 12, 13, 12))]),
    "difficulty_npc": dict(
        # The settings NPC in the Viridian Pokemon Center switches the difficulty to NORMAL.
        scenario={"party": [["PIDGEY", 5, ["TACKLE"]]], "warp": ["MAP_VIRIDIAN_CITY_POKEMON_CENTER_1F", 13, 4]},
        body=("wait 150\npress U 2\nwait 30\npress A 6\nwait 120\nshot dnpc_menu\npress D 6\nwait 15\npress D 6\nwait 15\nshot dnpc_pick\n"
              "press A 6\nwait 150\nshot dnpc_1\npress A 6\nwait 150\nshot dnpc_2\npress A 6\nwait 150\nshot dnpc_3\n"
              "press A 6\nwait 150\nshot dnpc_4\npress A 6\nwait 150\nshot dnpc_5\npress A 6\nwait 150\nshot dnpc_6\n"
              "press A 6\nwait 150\nshot dnpc_7\n"),
        expect=[("flag", "FLAG_HACK_NORMAL_DIFFICULTY", 1)]),
    "difficulty_npc_back": dict(
        # ... and back to HARD from NORMAL, with the same presses.
        scenario={"party": [["PIDGEY", 5, ["TACKLE"]]], "set": ["FLAG_HACK_NORMAL_DIFFICULTY"],
                  "warp": ["MAP_VIRIDIAN_CITY_POKEMON_CENTER_1F", 13, 4]},
        body=("wait 150\npress U 2\nwait 30\npress A 6\nwait 120\npress D 6\nwait 15\npress D 6\nwait 15\n"
              + mash(7, 150) + "shot dnpc_back\n"),
        expect=[("flag", "FLAG_HACK_NORMAL_DIFFICULTY", 0)]),
    "tuner_hint": dict(
        # The boy in the Viridian Pokemon Center points out the team tuner.
        scenario={"party": [["PIDGEY", 5, ["TACKLE"]]], "warp": ["MAP_VIRIDIAN_CITY_POKEMON_CENTER_1F", 4, 8]},
        body="wait 150\npress U 2\nwait 30\npress A 6\nwait 120\n" + "".join(f"press A 6\nwait 120\nshot hint_{i}\n" for i in range(4)),
        expect=[("map", None, "MAP_VIRIDIAN_CITY_POKEMON_CENTER_1F")]),
    "boss_build": dict(
        # Koga's party as the battle code builds it (R34): each Pokemon's chosen nature, EVs
        # and ability. It's built into the player's party so the usual reads apply; the
        # stats are the balance bot's (calc.stats), so this also checks the bot.
        scenario={"party": [], "warp": ["MAP_PALLET_TOWN_PLAYERS_HOUSE_1F", 4, 4],
                  "patch": [["src/battle_main.c", "static u8 CreateNPCTrainerParty(", "u8 CreateNPCTrainerParty("]],
                  "code": ["{ u8 CreateNPCTrainerParty(struct Pokemon *party, u16 trainerNum); extern u32 gBattleTypeFlags;",
                           "  gBattleTypeFlags = 1 << 3; // BATTLE_TYPE_TRAINER",
                           "  gPlayerPartyCount = CreateNPCTrainerParty(gPlayerParty, TRAINER_LEADER_KOGA);",
                           "  gBattleTypeFlags = 0; }"]},
        body="wait 150\n",
        expect=[("party_count", None, 5),
                ("nature", 0, 5), ("ability_slot", 0, 0), ("stats", 0, (108, 55, 117, 41, 59, 48)),
                ("nature", 1, 3), ("ability_slot", 1, 2), ("stats", 1, (155, 125, 70, 52, 55, 88)),
                ("nature", 2, 15), ("ability_slot", 2, 1), ("stats", 2, (110, 57, 60, 106, 116, 71)),
                ("nature", 4, 15), ("stats", 4, (142, 81, 116, 66, 124, 75)), ("iv", (4, 3), 31)]),
    "brock": dict(
        scenario={"party": [["BLASTOISE", 36, ["SURF"]]], "set": ["FLAG_SYS_POKEDEX_GET"],
                  "warp": ["MAP_PEWTER_CITY_GYM", 6, 6]},
        body="wait 120\npress U 2\nwait 30\npress A 6\nwait 200\n" + mash(70, 90),
        expect=[("flag", "FLAG_BADGE01_GET", 1), ("flag", "FLAG_DEFEATED_BROCK", 1)]),
}
CHECKS.update(_aide_checks())

# In-game trades (FireRed): name -> map, where to stand, face, you give, you get, flag
TRADES = {
    "mr_mime": ("MAP_ROUTE2_HOUSE", 7, 3, "U", "ABRA", "SPECIES_MR_MIME", "FLAG_DID_MIMIEN_TRADE"),
    "jynx": ("MAP_CERULEAN_CITY_HOUSE3", 2, 3, "U", "POLIWHIRL", "SPECIES_JYNX", "FLAG_DID_ZYNX_TRADE"),
    "nidoran": ("MAP_UNDERGROUND_PATH_NORTH_ENTRANCE", 5, 7, "U", "NIDORAN_M", "SPECIES_NIDORAN_F", "FLAG_DID_MS_NIDO_TRADE"),
    "farfetchd": ("MAP_VERMILION_CITY_HOUSE2", 4, 5, "U", "SPEAROW", "SPECIES_FARFETCHD", "FLAG_DID_CH_DING_TRADE"),
    "nidorina": ("MAP_ROUTE11_EAST_ENTRANCE_2F", 7, 4, "U", "NIDORINO", "SPECIES_NIDORINA", "FLAG_DID_NINA_TRADE"),
    "lickitung": ("MAP_ROUTE18_EAST_ENTRANCE_2F", 5, 4, "U", "GOLDUCK", "SPECIES_LICKITUNG", "FLAG_DID_MARC_TRADE"),
    "electrode": ("MAP_CINNABAR_ISLAND_POKEMON_LAB_LOUNGE", 4, 7, "U", "RAICHU", "SPECIES_ELECTRODE", "FLAG_DID_ESPHERE_TRADE"),
    "tangela": ("MAP_CINNABAR_ISLAND_POKEMON_LAB_LOUNGE", 10, 6, "U", "VENONAT", "SPECIES_TANGELA", "FLAG_DID_TANGENY_TRADE"),
    "seel": ("MAP_CINNABAR_ISLAND_POKEMON_LAB_EXPERIMENT_ROOM", 11, 9, "U", "PONYTA", "SPECIES_SEEL", "FLAG_DID_SEELOR_TRADE"),
}
STILL = "MOVEMENT_TYPE_FACE_DOWN"


def _trade_checks():
    out = {}
    for name, (m, x, y, face, give, get, flag) in TRADES.items():
        sc = {"party": [[give, 20, ["TACKLE"]], ["BULBASAUR", 10, ["TACKLE"]]], "warp": [m, x, y]}
        if name == "nidorina":  # he walks left and right
            sc["patch"] = [("data/maps/Route11_EastEntrance_2F/map.json", "MOVEMENT_TYPE_WANDER_LEFT_AND_RIGHT", STILL)]
        out[f"trade_{name}"] = dict(
            scenario=sc, body=f"wait 60\npress {face} 2\nwait 30\npress A 6\nwait 200\n" + mash(30, 120) + f"shot trade_{name}\n",
            expect=[("flag", flag, 1), ("species", (0, get), 1)])
    return out


CHECKS.update(_trade_checks())
STRONG = [["MEWTWO", 70, ["PSYCHIC"]]]
ICEFALL = ["MAP_FOUR_ISLAND_ICEFALL_CAVE_BACK", 12, 19]
CHECKS.update({
    # Icefall Cave's back (Four Island): stepping up starts Lorelei's scene with the Rockets; beating
    # the grunt ends it and moves the Ruin Valley scientist from the Dotted Hole's door.
    "icefall_rescue": dict(
        scenario={"party": STRONG, "warp": ICEFALL},
        body="wait 60\npress U 10\nwait 60\n" + mash(100, 100) + "shot icefall_done\n",
        expect=[("flag", "TRAINER_FLAGS_START + TRAINER_TEAM_ROCKET_GRUNT_45", 1),
                ("flag", "FLAG_HIDE_RUIN_VALLEY_SCIENTIST", 1), ("var", "VAR_MAP_SCENE_ICEFALL_CAVE_BACK", 1)]),
    # ... and on NORMAL.
    "icefall_rescue_normal": dict(
        scenario={"party": STRONG, "warp": ICEFALL, "set": ["FLAG_HACK_NORMAL_DIFFICULTY"]},
        body="wait 60\npress U 10\nwait 60\n" + mash(100, 100),
        expect=[("flag", "TRAINER_FLAGS_START + TRAINER_TEAM_ROCKET_GRUNT_45", 1), ("flag", "FLAG_HIDE_RUIN_VALLEY_SCIENTIST", 1)]),
    # Ruin Valley (Six Island): until then the scientist stands in the Dotted Hole's door ...
    "ruin_valley_blocked": dict(
        scenario={"party": STRONG, "warp": ["MAP_SIX_ISLAND_RUIN_VALLEY", 24, 26]},
        body="wait 60\npress U 40\nwait 30\n" + mash(4, 100) + "press U 40\nwait 120\nshot rv_blocked\n",
        expect=[("map", None, "MAP_SIX_ISLAND_RUIN_VALLEY")]),
    # ... and afterwards Cut on the door's Braille opens it, and the way in is open.
    "ruin_valley_open": dict(
        scenario={"party": [["MEWTWO", 70, ["PSYCHIC", "CUT"]]], "warp": ["MAP_SIX_ISLAND_RUIN_VALLEY", 24, 26],
                  "set": ["FLAG_HIDE_RUIN_VALLEY_SCIENTIST", "FLAG_BADGE02_GET"]},
        body=("wait 60\npress U 40\nwait 60\nshot rv_door\npress S 6\nwait 60\npress A 6\nwait 150\npress A 6\nwait 60\nshot rv_submenu\npress D 6\nwait 20\n"
              "press A 6\nwait 500\nshot rv_cut\n" + mash(4, 100) + "press U 40\nwait 200\nshot rv_open\n"),
        expect=[("flag", "FLAG_USED_CUT_ON_RUIN_VALLEY_BRAILLE", 1), ("map", None, "MAP_SIX_ISLAND_DOTTED_HOLE_1F")]),
    # Lost Cave room 10 (Five Island): Selphy finds you, battles, and is walked home to Resort
    # Gorgeous, where she goes inside.
    "selphy_found": dict(
        scenario={"party": [["MEWTWO", 100, ["PSYCHIC"]]], "warp": ["MAP_FIVE_ISLAND_LOST_CAVE_ROOM10", 5, 7]},  # her Persians are Lv. 73
        body="wait 300\n" + mash(50, 100) + "wait 300\nshot selphy_home\n",
        expect=[("flag", "TRAINER_FLAGS_START + TRAINER_LADY_SELPHY", 1), ("map", None, "MAP_FIVE_ISLAND_RESORT_GORGEOUS"),
                ("var", "VAR_MAP_SCENE_FIVE_ISLAND_RESORT_GORGEOUS", 2), ("flag", "FLAG_HIDE_RESORT_GORGEOUS_INSIDE_SELPHY", 0)]),
    # In her house she asks to see a Pokemon; show it and her butler gives the reward.
    "selphy_reward": dict(
        scenario={"party": [["BULBASAUR", 10, ["TACKLE"]]], "warp": ["MAP_FIVE_ISLAND_RESORT_GORGEOUS_HOUSE", 4, 5],
                  "code": ["FlagClear(FLAG_HIDE_RESORT_GORGEOUS_INSIDE_SELPHY); VarSet(VAR_RESORT_GORGEOUS_REQUESTED_MON, SPECIES_BULBASAUR); "
                           "VarSet(VAR_RESORT_GORGEOUS_REWARD, ITEM_LUXURY_BALL);"]},
        body="wait 60\npress U 2\nwait 30\n" + mash(26, 120) + "shot selphy_reward\n",
        expect=[("bag_has", "ITEM_LUXURY_BALL", 1), ("var", "VAR_RESORT_GORGEOUS_REQUESTED_MON", 0)]),
})
CHECKS.update({
    # The Name Rater (Lavender) renames your own Pokemon (here to one letter) ...
    "name_rater": dict(
        scenario={"party": [["BULBASAUR", 10, ["TACKLE"]]], "warp": ["MAP_LAVENDER_TOWN_HOUSE2", 4, 5]},
        body="wait 60\npress U 2\nwait 30\n" + mash(4, 120) + "wait 60\n" + mash(5, 120) + "wait 120\nshot nr_keyboard\n"
             + "press B 6\nwait 10\n" * 12 + "press A 6\nwait 20\nshot nr_typed\npress S 6\nwait 30\npress A 6\nwait 200\n"
             + mash(4, 120) + "shot nr_done\n",
        expect=[("nick_len", 0, 1)]),
    # ... and won't touch a traded one (another Trainer ID).
    "name_rater_trade": dict(
        scenario={"party": [["BULBASAUR", 10, ["TACKLE"]]], "warp": ["MAP_LAVENDER_TOWN_HOUSE2", 4, 5],
                  "code": ["{ u32 ot = 12345; SetMonData(&gPlayerParty[0], MON_DATA_OT_ID, &ot); }"]},
        body="wait 60\npress U 2\nwait 30\n" + mash(10, 120) + "shot nr_trade\n",
        expect=[("nick_len", 0, 9)]),
    # The Metronome tutor (Cinnabar Lab) teaches it once.
    "tutor_metronome": dict(
        scenario={"party": [["MACHOP", 20, ["KARATE_CHOP"]]], "warp": ["MAP_CINNABAR_ISLAND_POKEMON_LAB_RESEARCH_ROOM", 5, 5],
                  "patch": [("data/maps/CinnabarIsland_PokemonLab_ResearchRoom/map.json", "MOVEMENT_TYPE_WANDER_AROUND", STILL)]},
        body="wait 60\npress U 2\nwait 30\n" + mash(26, 120) + "shot tutor_metronome\n",
        expect=[("flag", "FLAG_TUTOR_METRONOME", 1), ("knows_move", (0, "MOVE_METRONOME"), 1)]),
    # The girl upstairs in the Route 12 gate gives TM27 (Return).
    "tm27_return": dict(
        scenario={"party": [["BULBASAUR", 10, ["TACKLE"]]], "warp": ["MAP_ROUTE12_NORTH_ENTRANCE_2F", 7, 6],
                  "patch": [("data/maps/Route12_NorthEntrance_2F/map.json", "MOVEMENT_TYPE_WANDER_AROUND", STILL)]},
        body="wait 60\npress U 2\nwait 30\n" + mash(8, 120),
        expect=[("flag", "FLAG_GOT_TM27", 1)]),
    # Three Island's Mart sells Ultra Balls: buy one (the first item).
    "mart_three_island": dict(
        scenario={"party": [["BULBASAUR", 10, ["TACKLE"]]], "warp": ["MAP_THREE_ISLAND_MART", 3, 3],
                  "code": ["SetMoney(&gSaveBlock1Ptr->money, 50000);"]},
        body="wait 60\npress L 2\nwait 30\npress A 6\nwait 150\npress A 6\nwait 150\nshot mart_list\npress A 6\nwait 60\n"
             "press A 6\nwait 60\npress A 6\nwait 120\npress A 6\nwait 120\nshot mart_bought\npress B 6\nwait 60\npress B 6\nwait 60\n" + mash(3, 90),
        expect=[("bag_has", "ITEM_ULTRA_BALL", 1)]),
})


def build(name, cfg, workdir):
    """Build a scenario ROM (or the plain ROM) and return its path."""
    rom = os.path.join(workdir, name + ".gba")
    if cfg is None:
        subprocess.run(["make", "-j8"], cwd=R, check=True, capture_output=True)
        shutil.copy(os.path.join(R, "pokefirered.gba"), rom)
        return rom
    code = ["    { // PLAYTEST SCENARIO", "        u16 mv; u8 slot = 0;"]
    for i, p in enumerate(cfg.get("party", [])):
        code.append(f"        ScriptGiveMon(SPECIES_{p[0]}, {p[1]}, 0, 0, 0, 0);")
        for j, m in enumerate(p[2] if len(p) > 2 else []):
            code.append(f"        mv = MOVE_{m}; SetMonData(&gPlayerParty[{i}], MON_DATA_MOVE1 + {j}, &mv); "
                        f"SetMonData(&gPlayerParty[{i}], MON_DATA_PP1 + {j}, &gBattleMoves[mv].pp);")
    for it, n in cfg.get("items", []):
        code.append(f"        AddBagItem(ITEM_{it}, {n});")
    code += ["        " + c for c in cfg.get("code", [])]
    code.append("        FlagSet(FLAG_SYS_POKEMON_GET);")
    code += [f"        FlagSet({f});" for f in cfg.get("set", [])]
    if "tower" in cfg:
        code.append(f"        gSpecialVar_0x8005 = {cfg['tower']}; gSpecialVar_0x8004 = TRAINER_TOWER_FUNC_START_CHALLENGE; "
                    "CallTrainerTowerFunc(); VarSet(VAR_MAP_SCENE_TRAINER_TOWER, 1);")
    m, x, y = cfg["warp"]
    code.append(f"        SetWarpDestination(MAP_GROUP({m}), MAP_NUM({m}), -1, {x}, {y}); WarpIntoMap();")
    code += ["        (void)slot;", "    }"]
    touched = {"src/new_game.c": None}
    for f, _, _ in cfg.get("patch", []):
        touched[f] = None
    dirty = subprocess.run(["git", "status", "--porcelain", "--"] + list(touched), cwd=R, capture_output=True, text=True).stdout
    if dirty.strip():
        sys.exit("Commit or stash your changes to these files first:\n" + dirty)
    try:
        p = os.path.join(R, "src/new_game.c")
        s = open(p).read()
        s = s.replace('#include "overworld.h"', '#include "overworld.h"\n#include "script_pokemon_util.h"\n#include "pokemon.h"\n'
                      '#include "constants/items.h"\n#include "constants/moves.h"\n#include "constants/opponents.h"\n'
                      '#include "constants/flags.h"\n#include "constants/vars.h"\n#include "constants/trainer_tower.h"\n#include "pokedex.h"\n'
                      'void CallTrainerTowerFunc(void);', 1)
        s = s.replace("    ResetTrainerTowerResults();\n}", "    ResetTrainerTowerResults();\n" + "\n".join(code) + "\n}", 1)
        open(p, "w").write(s)
        for f, old, new in cfg.get("patch", []):
            q = os.path.join(R, f)
            t = open(q).read()
            assert old in t, (f, old)
            open(q, "w").write(t.replace(old, new))
        r = subprocess.run(["make", "-j8"], cwd=R, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError("build failed:\n" + "\n".join(l for l in (r.stdout + r.stderr).splitlines() if "error" in l.lower()))
        shutil.copy(os.path.join(R, "pokefirered.gba"), rom)
    finally:
        subprocess.run(["git", "checkout", "--"] + list(touched), cwd=R, capture_output=True)
    return rom


ITEMS = {n: int(v) for n, v in re.findall(r"#define (ITEM_\w+)\s+(\d+)\n", read("include/constants/items.h"))}
for n, v in re.findall(r"#define (ITEM_\w+)\s+(ITEM_\w+)", read("include/constants/items.h")):
    if v in ITEMS:
        ITEMS[n] = ITEMS[v]


MOVES = {n: int(v) for n, v in re.findall(r"#define (MOVE_\w+)\s+(\d+)\n", read("include/constants/moves.h"))}
SUB_ORDER = ["GAEM", "GAME", "GEAM", "GEMA", "GMAE", "GMEA", "AGEM", "AGME", "AEGM", "AEMG", "AMGE", "AMEG",
             "EGAM", "EGMA", "EAGM", "EAMG", "EMGA", "EMAG", "MGAE", "MGEA", "MAGE", "MAEG", "MEGA", "MEAG"]


def mon_substructs(party, slot):
    """Decrypt a party Pokemon's four substructures (Growth, Attacks, EVs, Misc)."""
    base = 100 * slot
    pers = int.from_bytes(party[base:base + 4], "little")
    key = pers ^ int.from_bytes(party[base + 4:base + 8], "little")
    data = b"".join((int.from_bytes(party[base + 0x20 + 4 * i:base + 0x24 + 4 * i], "little") ^ key).to_bytes(4, "little")
                    for i in range(12))
    order = SUB_ORDER[pers % 24]
    return pers, {order[i]: data[12 * i:12 * i + 12] for i in range(4)}


def species_id(name, depth=0):
    v = dict(re.findall(r"#define (SPECIES_\w+)\s+([^/\n]+)", read("include/constants/species.h")))[name].strip()
    return int(v, 0) if re.fullmatch(r"(0x[0-9A-Fa-f]+|\d+)", v) else species_id(v, depth + 1)


def tower_floor1_species(mode):
    """Species in the first floor of a Trainer Tower challenge (all its trainers)."""
    text = read("src/trainer_tower_sets.c")
    table = text[text.rindex("[CHALLENGE_TYPE_SINGLE] = {"):]
    names = re.findall(r"&(\w+)", re.findall(r"\[CHALLENGE_TYPE_\w+\] = \{(.*?)\}", table, re.S)[mode])
    body = re.search(r"static const struct TrainerTowerFloor %s = \{(.*?)\n\};" % names[0], text, re.S).group(1)
    species = read("include/constants/species.h")
    ids = {}
    for n, v in re.findall(r"#define (SPECIES_\w+)\s+([^/\n]+)", species):
        ids[n] = v.strip()

    def num(n, d=0):
        v = ids[n]
        return int(v, 0) if re.fullmatch(r"(0x[0-9A-Fa-f]+|\d+)", v) else num(v, d + 1)
    return {num(sp) for sp in re.findall(r"\.species = (SPECIES_\w+)", body)}


def run(rom, body, outdir, name):
    """Run the scenario. Returns a dict of reads: flags, vars, count, party,
    and battle (gBattleMons, if the body asked for it with BATTLE_PEEK)."""
    ptr = SYMS["gSaveBlock1Ptr"]
    body = body.replace("BATTLE_PEEK", f"peek {SYMS['gBattleMons']:x} {4 * 0x58}")
    body = body.replace("WINDOWS_PEEK", f"peek {SYMS['gWindows']:x} {32 * 12}")
    script = INTRO + body + f"shot {name}_end\n"
    script += f"peekp {ptr:x} {SB1_FLAGS:x} 288\npeekp {ptr:x} {SB1_VARS:x} 512\npeekp {ptr:x} 0 8\n"
    script += f"peek {SYMS['gPlayerPartyCount']:x} 1\npeek {SYMS['gPlayerParty']:x} 600\n"
    script += f"peekp {ptr:x} {SB1_BAG:x} 172\npeekp {ptr:x} {SB1_ITEMS:x} 168\npeekp {ptr:x} {SB1_BALLS:x} 52\n"
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, name + ".txt")
    open(path, "w").write(script)
    out = subprocess.run([HARNESS, rom, path], cwd=outdir, capture_output=True, text=True, timeout=1200).stdout
    reads = {}
    for addr, data in re.findall(r"^PEEKP? (\S+) ([0-9a-f]*)$", out, re.M):
        reads[addr] = bytes.fromhex(data)
    keyed = {"where": reads.get(f"{ptr:08x}+0"), "flags": reads.get(f"{ptr:08x}+{SB1_FLAGS:x}"), "vars": reads.get(f"{ptr:08x}+{SB1_VARS:x}"),
             "count": reads.get(f"{SYMS['gPlayerPartyCount']:08x}"), "party": reads.get(f"{SYMS['gPlayerParty']:08x}"),
             "battle": reads.get(f"{SYMS['gBattleMons']:08x}"), "windows": reads.get(f"{SYMS['gWindows']:08x}"), "bag": (reads.get(f"{ptr:08x}+{SB1_BAG:x}") or b"") + (reads.get(f"{ptr:08x}+{SB1_ITEMS:x}") or b"")
             + (reads.get(f"{ptr:08x}+{SB1_BALLS:x}") or b"")}
    return keyed


SUB_ORDER = ["GAEM", "GAME", "GEAM", "GEMA", "GMAE", "GMEA", "AGEM", "AGME", "AEGM", "AEMG", "AMGE", "AMEG",
             "EGAM", "EGMA", "EAGM", "EAMG", "EMGA", "EMAG", "MGAE", "MGEA", "MAGE", "MAEG", "MEGA", "MEAG"]


def party_exp(party, slot):
    """A party Pokemon's Exp. (in the encrypted growth substructure)."""
    mon = party[100 * slot:100 * slot + 100]
    pid = int.from_bytes(mon[0:4], "little")
    key = pid ^ int.from_bytes(mon[4:8], "little")
    g = SUB_ORDER[pid % 24].index("G")
    word = int.from_bytes(mon[32 + 12 * g + 4:32 + 12 * g + 8], "little")
    return word ^ key


def check(name, spec, workdir, outdir):
    rom = build(name, spec["scenario"], workdir)
    r = run(rom, spec["body"], outdir, name)
    fails = []
    for kind, what, want in spec["expect"]:
        if kind == "flag":
            n = const(what) if not what.isdigit() else int(what)
            got = (r["flags"][n // 8] >> (n % 8)) & 1
        elif kind == "var":
            n = const(what) - 0x4000
            got = r["vars"][2 * n] | (r["vars"][2 * n + 1] << 8)
        elif kind == "level":
            got = r["party"][100 * what + 0x54]  # struct Pokemon is 100 bytes; level at 0x54
        elif kind == "level_min":
            lvl = r["party"][100 * what + 0x54]
            got = want if lvl >= want else lvl
        elif kind == "map":
            got = r["where"][5] | (r["where"][4] << 8) if r["where"] else None  # location: mapGroup, mapNum
            want = const(want)
        elif kind == "knows_move":
            _, sub = mon_substructs(r["party"], what[0])
            got = int(MOVES[what[1]] in [int.from_bytes(sub["A"][2 * i:2 * i + 2], "little") for i in range(4)])
        elif kind == "species":  # what = (slot, "SPECIES_X"): 1 if that slot holds it
            _, sub = mon_substructs(r["party"], what[0])
            got = int(int.from_bytes(sub["G"][0:2], "little") == species_id(what[1]))
        elif kind == "nick_len":  # what = slot: letters in its nickname
            nick = r["party"][100 * what + 8:100 * what + 18]
            got = next((i for i, b in enumerate(nick) if b == 0xFF), 10)
        elif kind == "friendship":
            got = mon_substructs(r["party"], what)[1]["G"][9]
        elif kind == "is_egg":
            _, sub = mon_substructs(r["party"], what)
            got = (int.from_bytes(sub["M"][4:8], "little") >> 30) & 1
        elif kind == "nature":
            got = mon_substructs(r["party"], what)[0] % 25
        elif kind == "iv":
            _, sub = mon_substructs(r["party"], what[0])
            got = (int.from_bytes(sub["M"][4:8], "little") >> (5 * what[1])) & 31
        elif kind == "ability_slot":
            _, sub = mon_substructs(r["party"], what)
            m = int.from_bytes(sub["M"][4:8], "little")
            got = 2 if (int.from_bytes(sub["M"][8:12], "little") >> 30) & 1 else (m >> 31) & 1
        elif kind == "stats":
            m = r["party"][100 * what + 0x58:100 * what + 0x64]  # max HP, Attack, Defense, Speed, Sp. Atk, Sp. Def
            got = tuple(m[2 * i] | (m[2 * i + 1] << 8) for i in range(6))
        elif kind == "hp_le_max":
            hp = r["party"][100 * what + 0x56] | (r["party"][100 * what + 0x57] << 8)
            mx = r["party"][100 * what + 0x58] | (r["party"][100 * what + 0x59] << 8)
            got = int(0 < hp <= mx)
        elif kind == "hp_full":
            hp = r["party"][100 * what + 0x56] | (r["party"][100 * what + 0x57] << 8)
            mx = r["party"][100 * what + 0x58] | (r["party"][100 * what + 0x59] << 8)
            got = int(hp == mx)
        elif kind == "foe_iv_max":
            # what: battler; want: its highest IV mid-battle (struct BattlePokemon IVs at 0x14, 5 bits each)
            b = r["battle"] or bytes(4 * 0x58)
            bits = int.from_bytes(b[0x58 * what + 0x14:0x58 * what + 0x18], "little")
            got = max((bits >> (5 * k)) & 31 for k in range(6))
        elif kind == "battle_hp_le":
            # what: battler; want: most HP it may have mid-battle (struct BattlePokemon hp at 0x28)
            b = r["battle"] or bytes(4 * 0x58)
            hp = b[0x58 * what + 0x28] | (b[0x58 * what + 0x29] << 8)
            got = want if hp <= want else hp
        elif kind == "alive":
            got = int((r["party"][100 * what + 0x56] | (r["party"][100 * what + 0x57] << 8)) > 0)
        elif kind == "windows_max":
            # what: a label; want: the most windows allowed in use (struct Window is 12 bytes, bg 0xFF = free)
            w = r["windows"] or b""
            n = sum(w[12 * i] != 0xFF for i in range(len(w) // 12))
            got = want if n <= want else n
        elif kind == "party_count":
            got = r["count"][0]
        elif kind == "tower_foes":
            # what = challenge type; want = number of opposing battlers. Each must be a
            # species from that challenge's first floor; every battler is Lv. 50.
            b = r["battle"] or bytes(4 * 0x58)
            allowed = tower_floor1_species(what)
            foes = [b[0x58 * i] | (b[0x58 * i + 1] << 8) for i in (1, 3)[:want]]
            levels = [b[0x58 * i + 0x2A] for i in ((0, 1) if want == 1 else (0, 1, 2, 3))]
            got = want if all(f in allowed for f in foes) and all(l == 50 for l in levels) else f"species {foes} levels {levels}"
        elif kind == "bag_has":
            item = const(what) if what in DEFS else ITEMS[what]
            got = int(any(r["bag"][i] | (r["bag"][i + 1] << 8) == item for i in range(0, len(r["bag"]), 4)))
        elif kind == "bag_any":
            ids = {ITEMS[w] for w in what}
            got = int(any(r["bag"][i] | (r["bag"][i + 1] << 8) in ids for i in range(0, len(r["bag"]), 4)))
            what = "/".join(w[5:] for w in what)
        elif kind == "exp":
            got = party_exp(r["party"], what)
        elif kind == "foe_stats":
            b = r["battle"] or bytes(4 * 0x58)
            w = lambda o: b[0x58 + o] | (b[0x58 + o + 1] << 8)
            got = (w(0), (w(0x2C), w(2), w(4), w(6), w(8), w(10)))
            want = (species_id(what), want)
        elif kind == "foe":
            b = r["battle"] or bytes(4 * 0x58)
            got = (b[0x58] | (b[0x59] << 8), b[0x58 + 0x2A])
            want = (species_id(what), want)
        if got != want:
            fails.append(f"{kind} {what}: expected {want}, got {got}")
    return fails


def main():
    args = sys.argv[1:]
    outdir = os.path.join(R, "playtest_out")
    if "--out" in args:
        i = args.index("--out")
        outdir = os.path.abspath(args[i + 1])
        del args[i:i + 2]
    names = args or list(CHECKS)
    if not os.path.exists(HARNESS):
        sys.exit(f"Build the harness first:\n  gcc -O2 -w -o {HARNESS} {HARNESS}.c -lmgba")
    workdir = tempfile.mkdtemp(prefix="playtest_")
    failed = 0
    for name in names:
        try:
            fails = check(name, CHECKS[name], workdir, outdir)
        except Exception as e:  # build or harness trouble counts as a failure
            fails = [str(e)]
        print(f"{'PASS' if not fails else 'FAIL'}  {name}")
        for f in fails:
            print("      " + f)
        failed += bool(fails)
    subprocess.run(["make", "-j8"], cwd=R, capture_output=True)  # leave the normal ROM built
    print(f"\n{len(names) - failed}/{len(names)} checks passed. Screenshots: {outdir}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
