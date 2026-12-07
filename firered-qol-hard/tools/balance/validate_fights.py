"""Check whole fights against the real game: does the bot win as often as the game does?

Each case is one Pokemon with one move against a boss's whole team. In the
emulator (the playtest harness), the fight is played with the A button (that
one move every turn), many times, each after a different number of frames so
the game's random numbers differ; a win is the boss's trainer flag being set.
The bot plays the same fight (the same one move, nobody to switch to, the
boss's AI as battle.py has it) over many seeds. The two win rates should be
close: this checks the battle model and the boss AI, not only the damage.

    python3 tools/hack/balance/validate_fights.py [case ...] [--trials N] [--out DIR]

Needs what tools/hack/playtest/playtest.py needs (a built tree, the harness).
"""
from __future__ import annotations

import math
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "playtest"))
import calc  # noqa: E402
import playtest as pt  # noqa: E402
from battle import Battler, fight  # noqa: E402
from data import Data  # noqa: E402
from nuzlocke import boss_team  # noqa: E402

# name: (boss trainer, species, level, move, what it's about)
CASES = {
    "brock_charmander": ("TRAINER_LEADER_BROCK", "CHARMANDER", 14, "EMBER", "the casual Charmander start: bot 0%"),
    "brock_bulbasaur": ("TRAINER_LEADER_BROCK", "BULBASAUR", 18, "VINE_WHIP", "a close Brock fight: bot ~46%"),
    "brock_bulbasaur_22": ("TRAINER_LEADER_BROCK", "BULBASAUR", 22, "VINE_WHIP", "a sure win: bot ~100%"),
    "misty_pikachu": ("TRAINER_LEADER_MISTY", "PIKACHU", 34, "THUNDER_SHOCK", "a close Misty fight: bot ~43%"),
}


def emulator_wins(name, workdir, outdir, trials):
    tid, species, level, move, _ = CASES[name]
    scenario = {"party": [[species, level, [move]]], "warp": pt.VIRIDIAN,
                # a neutral nature and 15 IVs, as the bot has it (ScriptGiveMon's nature is random)
                "code": [f"CreateMonWithNature(&gPlayerParty[0], SPECIES_{species}, {level}, 15, NATURE_HARDY);",
                         f"{{ u16 m = MOVE_{move}; SetMonData(&gPlayerParty[0], MON_DATA_MOVE1, &m); "
                         "SetMonData(&gPlayerParty[0], MON_DATA_PP1, &gBattleMoves[m].pp); }"],
                "patch": [pt.gentleman(f"\ttrainerbattle_no_intro {tid}, ViridianCity_PokemonCenter_1F_Text_FeelFreeToUsePC")]}
    rom = pt.build("fight_" + name, scenario, workdir)
    flag = pt.const(f"TRAINER_FLAGS_START + {tid}")
    ptr = pt.SYMS["gSaveBlock1Ptr"]
    wins = 0
    for t in range(trials):
        body = f"wait {1 + 37 * t}\n" + pt.TALK_LEFT + pt.mash(150, 60)
        script = pt.INTRO + body + f"shot fight_{name}_{t}\npeekp {ptr:x} {pt.SB1_FLAGS:x} 288\n"
        path = os.path.join(outdir, f"fight_{name}_{t}.txt")
        open(path, "w").write(script)
        out = subprocess.run([pt.HARNESS, rom, path], cwd=outdir, capture_output=True, text=True, timeout=1200).stdout
        flags = next(bytes.fromhex(l.split()[2]) for l in out.splitlines() if l.startswith("PEEKP"))
        wins += (flags[flag // 8] >> (flag % 8)) & 1
    return wins


def bot_wins(d, name, seeds):
    tid, species, level, move, _ = CASES[name]
    sp = "SPECIES_" + species
    st = calc.stats(d, sp, level, 15)
    mon = dict(species=sp, level=level, stats=st, types=d.species[sp]["types"],
               ability=d.species[sp]["abilities"][0], hp=st["hp"], max_hp=st["hp"])
    wins = 0
    for seed in range(seeds):
        foes, items = boss_team(d, tid)
        won, _ = fight(d, [Battler(d, mon, ["MOVE_" + move])], foes, items, random.Random(seed))
        wins += won
    return wins


def main():
    args = sys.argv[1:]
    outdir = os.path.join(pt.R, "playtest_out", "fights")
    trials = 12
    for opt in ("--out", "--trials"):
        if opt in args:
            i = args.index(opt)
            if opt == "--out":
                outdir = os.path.abspath(args[i + 1])
            else:
                trials = int(args[i + 1])
            del args[i:i + 2]
    os.makedirs(outdir, exist_ok=True)
    d = Data(pt.R)
    workdir = tempfile.mkdtemp(prefix="fight_")
    off = 0
    try:
        for name in args or list(CASES):
            real = emulator_wins(name, workdir, outdir, trials)
            bot = bot_wins(d, name, 400)
            p, q = real / trials, bot / 400
            se = math.sqrt(max(p * (1 - p), 0.05) / trials)  # the emulator's sampling error
            ok = abs(p - q) <= 2 * se
            off += not ok
            print(f"{'CLOSE' if ok else 'APART':<7}{name:<20}game {real}/{trials} ({100 * p:.0f}%)  "
                  f"bot {100 * q:.0f}%   {CASES[name][4]}", flush=True)
    finally:
        subprocess.run(["make", "-j8"], cwd=pt.R, capture_output=True)
    print(f"\n{len(args or CASES) - off}/{len(args or CASES)} cases within the emulator's sampling error.")
    sys.exit(1 if off else 0)


if __name__ == "__main__":
    main()
