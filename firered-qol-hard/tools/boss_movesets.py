#!/usr/bin/env python3
"""Boss moveset pass (R30): every rival, Giovanni, Gym Leader and League fight gets a purposeful set.

Each Pokemon gets its STAB on the right side of the physical/special split, a move for the
Pokemon that counters its team, and a set-up, status or recovery move where it fits; filler
(Bind, Wrap, Peck, Smokescreen, Attract, Double Team, Hyper Beam) is gone. Moves come from the
species' own pool in this hack (level-up, TM, tutor, egg), with the strongest moves kept for
later fights. The rivals and Giovanni's Team Rocket fights, which used the Gen 3 default
moves, now have custom moves and held items.

Left as they were: Brock and the Champion's first fight.
From R33, tools/hack/boss_teams.py rebuilds whole boss teams batch by batch and takes precedence:
run it after this script.
Re-running it is harmless (it sets the same moves again).
    python3 tools/hack/boss_movesets.py
"""
import re

D = {}

def P(name, *mons):
    D[name] = list(mons)

S = "SITRUS_BERRY"
O = "ORAN_BERRY"

# ---- rivals ----
for st, ace in (("Squirtle", ["TACKLE", "TAIL_WHIP", "WATER_GUN"]), ("Bulbasaur", ["TACKLE", "GROWL", "VINE_WHIP"]),
                ("Charmander", ["SCRATCH", "GROWL", "EMBER"])):
    P(f"RivalRoute22Early{st}", (["TACKLE", "SAND_ATTACK", "GUST"], None), (ace, None))
P("RivalCeruleanSquirtle", (["WING_ATTACK", "QUICK_ATTACK", "SAND_ATTACK", "FEATHER_DANCE"], None),
  (["PSYSHOCK", "THUNDER_WAVE", "REFLECT"], None), (["HYPER_FANG", "QUICK_ATTACK", "BITE", "TAIL_WHIP"], None),
  (["WATER_PULSE", "BITE", "RAPID_SPIN", "WITHDRAW"], O))
P("RivalCeruleanBulbasaur", (["WING_ATTACK", "QUICK_ATTACK", "SAND_ATTACK", "FEATHER_DANCE"], None),
  (["PSYSHOCK", "THUNDER_WAVE", "REFLECT"], None), (["HYPER_FANG", "QUICK_ATTACK", "BITE", "TAIL_WHIP"], None),
  (["RAZOR_LEAF", "SLEEP_POWDER", "POISON_POWDER", "LEECH_SEED"], O))
P("RivalCeruleanCharmander", (["WING_ATTACK", "QUICK_ATTACK", "SAND_ATTACK", "FEATHER_DANCE"], None),
  (["PSYSHOCK", "THUNDER_WAVE", "REFLECT"], None), (["HYPER_FANG", "QUICK_ATTACK", "BITE", "TAIL_WHIP"], None),
  (["FIRE_FANG", "DRAGON_BREATH", "METAL_CLAW", "SMOKESCREEN"], O))
anne = [(["WING_ATTACK", "QUICK_ATTACK", "SAND_ATTACK", "FEATHER_DANCE"], None),
        (["HYPER_FANG", "BITE", "QUICK_ATTACK", "FLAME_WHEEL"], None),
        (["PSYBEAM", "SHOCK_WAVE", "REFLECT", "THUNDER_WAVE"], None)]
P("RivalSsAnneSquirtle", *anne, (["WATER_PULSE", "BITE", "RAPID_SPIN", "PROTECT"], S))
P("RivalSsAnneBulbasaur", *anne, (["SEED_BOMB", "SLEEP_POWDER", "LEECH_SEED", "POISON_POWDER"], S))
P("RivalSsAnneCharmander", *anne, (["FIRE_FANG", "DRAGON_BREATH", "METAL_CLAW", "SMOKESCREEN"], S))
pidg = (["WING_ATTACK", "QUICK_ATTACK", "STEEL_WING", "ROOST"], None)
growl = (["FIRE_FANG", "BITE", "THUNDER_FANG", "ROAR"], None)
egg = (["GIGA_DRAIN", "CONFUSION", "LEECH_SEED", "HYPNOSIS"], None)
gyara = (["WATERFALL", "BITE", "ICE_FANG", "SCARY_FACE"], None)
kad = (["PSYBEAM", "SHOCK_WAVE", "REFLECT", "RECOVER"], None)
P("RivalPokemonTowerSquirtle", pidg, growl, egg, kad, (["WATER_PULSE", "BITE", "ICE_SPINNER", "PROTECT"], S))
P("RivalPokemonTowerBulbasaur", pidg, gyara, growl, kad, (["SEED_BOMB", "VENOSHOCK", "SLEEP_POWDER", "LEECH_SEED"], S))
P("RivalPokemonTowerCharmander", pidg, egg, gyara, kad, (["FIRE_FANG", "DRAGON_BREATH", "SLASH", "ROCK_SLIDE"], S))
pidg = (["BRAVE_BIRD", "QUICK_ATTACK", "STEEL_WING", "ROOST"], None)
growl = (["FIRE_FANG", "CRUNCH", "WILD_CHARGE", "ROAR"], None)
egg = (["GIGA_DRAIN", "EXTRASENSORY", "HYPNOSIS", "SYNTHESIS"], None)
gyara = (["WATERFALL", "CRUNCH", "DRAGON_DANCE", "EARTHQUAKE"], None)
kaz = (["PSYCHIC", "SHADOW_BALL", "ENERGY_BALL", "RECOVER"], None)
P("RivalSilphSquirtle", pidg, growl, egg, kaz, (["SURF", "ICE_BEAM", "DARK_PULSE", "RAPID_SPIN"], S))
P("RivalSilphBulbasaur", pidg, gyara, growl, kaz, (["ENERGY_BALL", "SLUDGE_BOMB", "SLEEP_POWDER", "SYNTHESIS"], S))
P("RivalSilphCharmander", pidg, egg, gyara, kaz, (["FLAMETHROWER", "AIR_SLASH", "DRAGON_PULSE", "FOCUS_BLAST"], S))
pidg = (["BRAVE_BIRD", "QUICK_ATTACK", "STEEL_WING", "ROOST"], None)
rhy = (["EARTHQUAKE", "STONE_EDGE", "MEGAHORN", "STEALTH_ROCK"], None)
arc = (["FLARE_BLITZ", "EXTREME_SPEED", "CRUNCH", "WILD_CHARGE"], None)
exe = (["ENERGY_BALL", "PSYCHIC", "HYPNOSIS", "LEECH_SEED"], None)
kaz = (["PSYCHIC", "SHADOW_BALL", "CALM_MIND", "RECOVER"], None)
gyara = (["WATERFALL", "CRUNCH", "DRAGON_DANCE", "EARTHQUAKE"], None)
P("RivalRoute22LateSquirtle", pidg, rhy, arc, exe, kaz, (["SURF", "ICE_BEAM", "FLASH_CANNON", "RAPID_SPIN"], S))
P("RivalRoute22LateBulbasaur", pidg, rhy, gyara, arc, kaz, (["GIGA_DRAIN", "SLUDGE_BOMB", "SLEEP_POWDER", "EARTH_POWER"], S))
P("RivalRoute22LateCharmander", pidg, rhy, exe, gyara, kaz, (["FLAMETHROWER", "AIR_SLASH", "DRAGON_PULSE", "FOCUS_BLAST"], S))

# ---- Giovanni (Team Rocket) ----
P("BossGiovanni", (["ROCK_SLIDE", "DIG", "CURSE", "STEALTH_ROCK"], None),
  (["BULLDOZE", "ROCK_SLIDE", "HORN_ATTACK", "SCARY_FACE"], None),
  (["BODY_SLAM", "SUCKER_PUNCH", "BRICK_BREAK", "FAKE_OUT"], S))
P("BossGiovanni2", (["POISON_JAB", "DOUBLE_KICK", "SUCKER_PUNCH", "TOXIC_SPIKES"], None),
  (["BODY_SLAM", "SUCKER_PUNCH", "CRUNCH", "BRICK_BREAK"], None),
  (["EARTHQUAKE", "ROCK_SLIDE", "MEGAHORN", "SCARY_FACE"], None),
  (["EARTHQUAKE", "POISON_JAB", "ICE_BEAM", "TOXIC_SPIKES"], S))

# ---- gym leaders (Brock left as he is) ----
P("LeaderMisty", (["WATER_PULSE", "CONFUSION", "DISABLE", "AERIAL_ACE"], None),
  (["HORN_ATTACK", "WATER_PULSE", "SUPERSONIC", "AGILITY"], None),
  (["WATER_PULSE", "PSYBEAM", "RECOVER", "THUNDER_WAVE"], None),
  (["WATER_PULSE", "PSYBEAM", "RECOVER", "RAPID_SPIN"], None))
P("LeaderLtSurge", (["SHOCK_WAVE", "SONIC_BOOM", "LIGHT_SCREEN", "SELF_DESTRUCT"], None),
  (["SHOCK_WAVE", "FLASH_CANNON", "THUNDER_WAVE", "SONIC_BOOM"], None),
  (["SHOCK_WAVE", "QUICK_ATTACK", "TRAILBLAZE", "NUZZLE"], None),
  (["DISCHARGE", "TRAILBLAZE", "BRICK_BREAK", "THUNDER_WAVE"], S))
P("LeaderErika", (["GIGA_DRAIN", "ANCIENT_POWER", "STUN_SPORE", "LEECH_SEED"], None),
  (["RAZOR_LEAF", "POISON_JAB", "SLEEP_POWDER", "KNOCK_OFF"], None),
  (["EXTRASENSORY", "GIGA_DRAIN", "LEECH_SEED", "REFLECT"], None),
  (["LEAF_BLADE", "POISON_JAB", "SUCKER_PUNCH", "STUN_SPORE"], None),
  (["GIGA_DRAIN", "SLUDGE_BOMB", "SLEEP_POWDER", "DAZZLING_GLEAM"], None))
P("LeaderKoga", (["SLUDGE_BOMB", "DARK_PULSE", "WILL_O_WISP", "TOXIC_SPIKES"], None),
  (["POISON_JAB", "SHADOW_PUNCH", "DRAIN_PUNCH", "CURSE"], None),
  (["BUG_BUZZ", "SLUDGE_BOMB", "QUIVER_DANCE", "STUN_SPORE"], None),
  (["ACROBATICS", "POISON_FANG", "BITE", "CONFUSE_RAY"], None),
  (["SLUDGE_BOMB", "SHADOW_BALL", "FLAMETHROWER", "WILL_O_WISP"], None))
P("LeaderSabrina", (["PSYCHIC", "SHADOW_BALL", "RECOVER", "REFLECT"], None),
  (["PSYSHOCK", "DAZZLING_GLEAM", "LIGHT_SCREEN", "REFLECT"], None),
  (["PSYCHIC", "FIRE_PUNCH", "DRAIN_PUNCH", "HYPNOSIS"], None),
  (["PSYCHIC", "SHADOW_BALL", "DAZZLING_GLEAM", "MORNING_SUN"], None),
  (["PSYCHIC", "RECOVER", "CALM_MIND", "DAZZLING_GLEAM"], None))
P("LeaderBlaine", (["FLAMETHROWER", "EXTRASENSORY", "WILL_O_WISP", "HEX"], None),
  (["FLARE_BLITZ", "WILD_CHARGE", "DRILL_RUN", "AGILITY"], None),
  (["FLAMETHROWER", "THUNDER_PUNCH", "FOCUS_BLAST", "CONFUSE_RAY"], None),
  (["FLAMETHROWER", "DARK_PULSE", "WILL_O_WISP", "SUCKER_PUNCH"], None),
  (["FLAMETHROWER", "EXTREME_SPEED", "CRUNCH", "WILD_CHARGE"], None))
P("LeaderGiovanni", (["EARTHQUAKE", "X_SCISSOR", "ROCK_SLIDE", "SWORDS_DANCE"], None),
  (["EARTHQUAKE", "SUCKER_PUNCH", "STONE_EDGE", "AERIAL_ACE"], None),
  (["EARTHQUAKE", "ICE_BEAM", "POISON_JAB", "SUPERPOWER"], None),
  (["EARTHQUAKE", "MEGAHORN", "ICE_BEAM", "THUNDERBOLT"], None),
  (["BONEMERANG", "ROCK_SLIDE", "AERIAL_ACE", "SWORDS_DANCE"], None),
  (["EARTHQUAKE", "STONE_EDGE", "MEGAHORN", "THUNDER_FANG"], None))

# ---- Elite Four and Champion (first time; the Champion's first fight is left as it is) ----
P("EliteFourLorelei", (["ICE_BEAM", "SURF", "TOXIC", "PROTECT"], None), None, None, None, None)
P("EliteFourBruno", (["EARTHQUAKE", "STONE_EDGE", "THUNDER_FANG", "STEALTH_ROCK"], None),
  (["DRAIN_PUNCH", "MACH_PUNCH", "ICE_PUNCH", "THUNDER_PUNCH"], None),
  (["HI_JUMP_KICK", "ROCK_SLIDE", "BLAZE_KICK", "SUCKER_PUNCH"], None),
  (["ROCK_POLISH", "EARTHQUAKE", "IRON_TAIL", "CRUNCH"], None),
  None)
P("EliteFourAgatha", (["HEX", "WILL_O_WISP", "SLUDGE_BOMB", "THUNDERBOLT"], None),
  (["BRAVE_BIRD", "POISON_FANG", "BITE", "CONFUSE_RAY"], None),
  (["HYPNOSIS", "SHADOW_BALL", "DARK_PULSE", "GIGA_DRAIN"], None),
  (["GUNK_SHOT", "EARTHQUAKE", "SUCKER_PUNCH", "GLARE"], None),
  (["SHADOW_BALL", "SLUDGE_BOMB", "THUNDERBOLT", "NASTY_PLOT"], None))
P("EliteFourLance", (["WATERFALL", "CRUNCH", "DRAGON_DANCE", "EARTHQUAKE"], None),
  (["OUTRAGE", "FIRE_PUNCH", "EARTHQUAKE", "THUNDER_WAVE"], None),
  (["DRAGON_PULSE", "FLAMETHROWER", "THUNDERBOLT", "ROOST"], None),
  (["STONE_EDGE", "AERIAL_ACE", "EARTHQUAKE", "ICE_FANG"], None),
  None)

# ---- rematches (after the Champion) ----
P("EliteFourLorelei2", (["ICE_BEAM", "SURF", "TOXIC", "PROTECT"], None),
  (["SHELL_SMASH", "ICICLE_SPEAR", "LIQUIDATION", "ICE_SHARD"], None),
  (["ICICLE_CRASH", "EARTHQUAKE", "STONE_EDGE", "ICE_SHARD"], None),
  (["ICE_BEAM", "PSYCHIC", "LOVELY_KISS", "NASTY_PLOT"], None),
  (["ICE_BEAM", "SURF", "THUNDERBOLT", "PSYCHIC"], None))
P("EliteFourBruno2", (["EARTHQUAKE", "IRON_HEAD", "STONE_EDGE", "THUNDER_FANG"], None),
  (["DRAIN_PUNCH", "MACH_PUNCH", "ICE_PUNCH", "THUNDER_PUNCH"], None),
  (["HI_JUMP_KICK", "BLAZE_KICK", "STONE_EDGE", "SUCKER_PUNCH"], None),
  (["ROCK_POLISH", "EARTHQUAKE", "IRON_TAIL", "CRUNCH"], None),
  (["CLOSE_COMBAT", "KNOCK_OFF", "STONE_EDGE", "BULK_UP"], None))
P("EliteFourAgatha2", (["SHADOW_BALL", "SLUDGE_BOMB", "HYPNOSIS", "GIGA_DRAIN"], None),
  (["BRAVE_BIRD", "CROSS_POISON", "U_TURN", "ROOST"], None),
  (["SHADOW_BALL", "DAZZLING_GLEAM", "THUNDERBOLT", "NASTY_PLOT"], None),
  (["GUNK_SHOT", "EARTHQUAKE", "SUCKER_PUNCH", "GLARE"], None),
  (["SHADOW_BALL", "SLUDGE_BOMB", "FOCUS_BLAST", "NASTY_PLOT"], None))
P("EliteFourLance2", (["WATERFALL", "DRAGON_DANCE", "EARTHQUAKE", "CRUNCH"], None),
  (["DRAGON_DANCE", "OUTRAGE", "EARTHQUAKE", "FIRE_PUNCH"], None),
  (["SURF", "DRAGON_PULSE", "ICE_BEAM", "RAIN_DANCE"], None),
  (["STONE_EDGE", "EARTHQUAKE", "ICE_FANG", "AERIAL_ACE"], None),
  (["DRAGON_DANCE", "OUTRAGE", "EXTREME_SPEED", "EARTHQUAKE"], None))
her = (["MEGAHORN", "CLOSE_COMBAT", "STONE_EDGE", "EARTHQUAKE"], None)
kaz = (["PSYCHIC", "SHADOW_BALL", "FOCUS_BLAST", "CALM_MIND"], None)
ttar = (["DRAGON_DANCE", "STONE_EDGE", "EARTHQUAKE", "CRUNCH"], None)
arc = (["FLARE_BLITZ", "EXTREME_SPEED", "CRUNCH", "WILD_CHARGE"], None)
exe = (["ENERGY_BALL", "PSYCHIC", "HYPNOSIS", "LEECH_SEED"], None)
gyara = (["WATERFALL", "DRAGON_DANCE", "EARTHQUAKE", "CRUNCH"], None)
P("ChampionRematchSquirtle", her, kaz, ttar, arc, exe, (["SHELL_SMASH", "HYDRO_PUMP", "ICE_BEAM", "DARK_PULSE"], None))
P("ChampionRematchBulbasaur", her, kaz, ttar, gyara, arc, (["GIGA_DRAIN", "SLUDGE_BOMB", "SLEEP_POWDER", "EARTH_POWER"], None))
P("ChampionRematchCharmander", her, kaz, ttar, exe, gyara, (["FLAMETHROWER", "AIR_SLASH", "DRAGON_PULSE", "FOCUS_BLAST"], None))


def main():
    pf, tf = "src/data/trainer_parties.h", "src/data/trainers.h"
    src, tr = open(pf).read(), open(tf).read()
    for name, mons in D.items():
        m = re.search(r"static const struct (\w+) sParty_%s\[\] = \{(.*?)\n\};" % name, src, re.S)
        blocks = re.findall(r"\{(.*?)\n    \}", m.group(2), re.S)
        assert len(blocks) == len(mons), name
        out = []
        for blk, e in zip(blocks, mons):
            iv = re.search(r"\.iv = (\d+)", blk).group(1)
            lv = re.search(r"\.lvl = (\d+)", blk).group(1)
            sp = re.search(r"\.species = (\w+)", blk).group(1)
            it = re.search(r"\.heldItem = (\w+)", blk)
            item = it.group(1) if it else "ITEM_NONE"
            mv = re.search(r"\.moves = \{([^}]*)\}", blk)
            moves = [x.strip() for x in mv.group(1).split(",")] if mv else None
            if e is not None:
                moves = ["MOVE_" + x for x in e[0]]
                if e[1] is not None:
                    item = "ITEM_" + e[1] if e[1] else "ITEM_NONE"
            moves = (moves + ["MOVE_NONE"] * 4)[:4]
            out.append(f"    {{\n        .iv = {iv},\n        .lvl = {lv},\n        .species = {sp},\n"
                       f"        .heldItem = {item},\n        .moves = {{{', '.join(moves)}}},\n    }},")
        src = (src[:m.start()] + f"static const struct TrainerMonItemCustomMoves sParty_{name}[] = {{\n"
               + "\n".join(out) + "\n};" + src[m.end():])
        tr = re.sub(r"\.party = \w+\(sParty_%s\)" % name, f".party = ITEM_CUSTOM_MOVES(sParty_{name})", tr)
    open(pf, "w").write(src)
    open(tf, "w").write(tr)
    print(f"{len(D)} parties set.")


if __name__ == "__main__":
    main()
