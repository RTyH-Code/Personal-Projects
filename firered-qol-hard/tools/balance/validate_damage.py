"""Check calc.py's damage against the real game, one hit per boss.

For each case, a scenario ROM is built with the playtest harness: one Pokemon
with one move (and maybe a held item) battles the boss for real. gBattleMons is
read every few frames; the first drop in the boss lead's HP is one real hit.
The bot's 16 damage rolls (and the 16 critical-hit rolls) are computed from the
battle's own stats, stat stages, abilities and items as the game had them, so
random IVs don't matter. A case passes when the real hit is one of those rolls.

    python3 tools/hack/balance/validate_damage.py [case ...] [--out DIR]

Needs what tools/hack/playtest/playtest.py needs (a built tree, the harness).
The scenario edits to the source are reverted after each build.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "playtest"))
import calc  # noqa: E402
import playtest as pt  # noqa: E402
from data import Data  # noqa: E402
from nuzlocke import boss_team  # noqa: E402

# name: (boss trainer, player species, move, held item or None, what it tests[, lowest level: to outlast a fast lead])
CASES = {
    "brock": ("TRAINER_LEADER_BROCK", "SQUIRTLE", "WATER_GUN", None, "special STAB, 4x super effective"),
    "misty": ("TRAINER_LEADER_MISTY", "BULBASAUR", "VINE_WHIP", None, "physical Grass (the split), STAB, 2x"),
    "surge": ("TRAINER_LEADER_LT_SURGE", "NIDORINO", "HORN_ATTACK", None, "physical, no STAB, neutral"),
    "erika": ("TRAINER_LEADER_ERIKA", "CHARMANDER", "EMBER", "CHARCOAL", "type-boosting held item"),
    "koga": ("TRAINER_LEADER_KOGA", "KADABRA", "CONFUSION", None, "special STAB, 2x"),
    "sabrina": ("TRAINER_LEADER_SABRINA", "ARCANINE", "BITE", None, "Dark is physical here, 2x"),
    "blaine": ("TRAINER_LEADER_BLAINE", "POLIWHIRL", "BUBBLE_BEAM", None, "special STAB, 2x"),
    "giovanni": ("TRAINER_LEADER_GIOVANNI", "IVYSAUR", "MAGICAL_LEAF", None, "special STAB, 2x"),
    "lorelei": ("TRAINER_ELITE_FOUR_LORELEI", "CHARMELEON", "FLAMETHROWER", None, "Thick Fat (if the lead has it)"),
    "bruno": ("TRAINER_ELITE_FOUR_BRUNO", "MAROWAK", "BONE_CLUB", "THICK_CLUB", "Thick Club, STAB, 2x on Steel"),
    "agatha": ("TRAINER_ELITE_FOUR_AGATHA", "ALAKAZAM", "DISARMING_VOICE", None, "Fairy resisted by Poison", 85),
    "lance": ("TRAINER_ELITE_FOUR_LANCE", "SNORLAX", "TACKLE", None, "Intimidate's -1, physical STAB", 90),
    "champion": ("TRAINER_CHAMPION_FIRST_SQUIRTLE", "CLEFAIRY", "DISARMING_VOICE", None, "Fairy STAB, neutral"),
    "hidden_power": ("TRAINER_LEADER_BROCK", "SQUIRTLE", "HIDDEN_POWER", None, "Hidden Power: IVs of 30 give Fighting, 70"),
    "badges_phys": ("TRAINER_ELITE_FOUR_BRUNO", "MAROWAK", "BONE_CLUB", None, "all eight badges: Boulder's Attack boost"),
    "badges_spec": ("TRAINER_ELITE_FOUR_BRUNO", "WARTORTLE", "WATER_GUN", None, "all eight badges: Volcano's Sp. Atk boost"),
}
_IVS30 = "{ u8 iv = 30, i; for (i = 0; i < 6; i++) SetMonData(&gPlayerParty[0], MON_DATA_HP_IV + i, &iv); }"
_BADGES = "{ u16 f; for (f = FLAG_BADGE01_GET; f <= FLAG_BADGE08_GET; f++) FlagSet(f); }"
# extra scenario code, and what the bot is told about the player's Pokemon (the game doesn't show it in gBattleMons)
EXTRA = {"hidden_power": ([_IVS30], dict(hp_type="FIGHTING", hp_power=70)),
         "badges_phys": ([_BADGES], dict(badges=8)), "badges_spec": ([_BADGES], dict(badges=8))}
SIZE = 0x58
TYPE_NAMES = calc.TYPES[:9] + ["MYSTERY"] + calc.TYPES[9:]  # the type ids, with ??? (9) between Steel and Fire


def _pick_level(d: Data, species: str, move: str, foe: dict, low: int = 5, extra=None) -> int:
    """A level whose best roll is about half the boss lead's HP: no knockout, a clear number."""
    extra = extra or {}
    for lv in range(low, 101):
        st = calc.stats(d, species, lv, 15)
        me = dict(species=species, level=lv, stats=st, types=d.species[species]["types"], hp=st["hp"], max_hp=st["hp"],
                  **extra)
        if max(calc.damage_rolls(d, me, foe, move)) >= foe["max_hp"] // 2:
            return lv
    return 100


def _battler(d: Data, b: bytes, items: dict) -> dict:
    u16 = lambda o: b[o] | (b[o + 1] << 8)
    species = pt.SPECIES_BY_ID[u16(0)]
    abil = d.species[species]["abilities"]
    slot = b[0x23]
    stages = {k: b[0x18 + i] - 6 for i, k in enumerate(("hp", "atk", "defn", "spe", "spa", "spd"))}
    types = [TYPE_NAMES[b[0x21]], TYPE_NAMES[b[0x22]]]
    return dict(species=species, level=b[0x2A], hp=u16(0x28), max_hp=u16(0x2C), item=items.get(u16(0x2E)),
                stats=dict(atk=u16(2), defn=u16(4), spe=u16(6), spa=u16(8), spd=u16(10)), stages=stages,
                types=list(dict.fromkeys(types)), ability=abil[slot] if slot < len(abil) else (abil[0] if abil else ""))


def run_case(d: Data, name: str, workdir: str, outdir: str) -> tuple[str, str]:
    tid, species, move, item, what, *low = CASES[name]
    lead = d.trainers[tid]["party"][0]
    fst = calc.stats(d, lead["species"], lead["lvl"], lead["iv"] * 31 // 255)
    foe = dict(species=lead["species"], level=lead["lvl"], stats=fst, types=d.species[lead["species"]]["types"],
               ability=d.species[lead["species"]]["abilities"][0], hp=fst["hp"], max_hp=fst["hp"])
    extra_code, extra_me = EXTRA.get(name, ([], {}))
    lv = _pick_level(d, "SPECIES_" + species, "MOVE_" + move, foe, *(low or [5]), extra=extra_me)
    code = [f"{{ u16 it = ITEM_{item}; SetMonData(&gPlayerParty[0], MON_DATA_HELD_ITEM, &it); }}"] if item else []
    code += extra_code
    scenario = {"party": [[species, lv, [move]]], "warp": pt.VIRIDIAN, "code": code,
                "patch": [pt.gentleman(f"\ttrainerbattle_no_intro {tid}, ViridianCity_PokemonCenter_1F_Text_FeelFreeToUsePC")]}
    rom = pt.build("dmg_" + name, scenario, workdir)
    peek = f"peek {pt.SYMS['gBattleMons']:x} {2 * SIZE}\n"
    body = pt.TALK_LEFT + "wait 300\n" + peek + ("press A 6\nwait 30\n" + peek) * 45
    script = pt.INTRO + body + f"shot dmg_{name}\n"
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, f"dmg_{name}.txt")
    open(path, "w").write(script)
    out = subprocess.run([pt.HARNESS, rom, path], cwd=outdir, capture_output=True, text=True, timeout=1200).stdout
    addr = f"{pt.SYMS['gBattleMons']:08x}"
    snaps = [bytes.fromhex(line.split()[2]) for line in out.splitlines()
             if line.startswith("PEEK " + addr) and len(line.split()) == 3]
    items = {v: k for k, v in pt.ITEMS.items()}
    seen = [(s[:SIZE], s[SIZE:]) for s in snaps if s[SIZE] | s[SIZE + 1] << 8]  # a foe is out
    if not seen:
        return "NO BATTLE", "the battle never started"
    for (a0, f0), (a1, f1) in zip(seen, seen[1:]):
        hp0, hp1 = f0[0x28] | f0[0x29] << 8, f1[0x28] | f1[0x29] << 8
        if hp1 < hp0 and (f0[0] | f0[1] << 8) == (f1[0] | f1[1] << 8):
            me, them = _battler(d, a0, items), _battler(d, f0, items)
            me.update(extra_me)
            if me["hp"] == 0:
                break
            bot = boss_team(d, tid)[0][0].mon  # the bot's own boss lead: nature and ability from the name hash
            if ({k: v for k, v in bot["stats"].items() if k != "hp"} != them["stats"] or bot["max_hp"] != them["max_hp"]
                    or bot["ability"] != them["ability"]):
                return "FAIL", (f"the bot's {them['species'][8:]} isn't the game's: bot {bot['stats']} "
                                f"{bot['ability'][8:]}, game {them['stats']} {them['ability'][8:]}")
            normal = calc.damage_rolls(d, me, them, "MOVE_" + move)
            crit = calc.damage_rolls(d, me, them, "MOVE_" + move, crit=True)
            got = hp0 - hp1
            if extra_me:  # what the same hit would do without the extra: the case only tells if the two differ
                plain = {k: v for k, v in me.items() if k not in extra_me}
                wo = calc.damage_rolls(d, plain, them, "MOVE_" + move)
                what_if = f"; without {'/'.join(extra_me)}: {wo[0]}-{wo[-1]}"
            else:
                what_if = ""
            note = (f"{species} Lv{me['level']} {move}{' @' + item if item else ''} -> {them['species'][8:]} "
                    f"Lv{them['level']} ({them['ability'][8:].lower()}, stages {me['stages']['atk']}/"
                    f"{me['stages']['spa']}): real {got}, bot {normal[0]}-{normal[-1]} (crit {crit[0]}-{crit[-1]}){what_if}")
            if hp1 == 0 and got <= max(crit):
                return ("PASS" if got <= max(crit) else "FAIL"), note + " [knocked out: an upper bound only]"
            if got in normal or got in crit:
                return "PASS", note
            return "FAIL", note
    return "NO HIT", "no hit on the boss's lead was seen (fainted first, or the turn never came)"


def main():
    args = sys.argv[1:]
    outdir = os.path.join(pt.R, "playtest_out", "damage")
    if "--out" in args:
        i = args.index("--out")
        outdir = os.path.abspath(args[i + 1])
        del args[i:i + 2]
    d = Data(pt.R)
    pt.SPECIES_BY_ID = {}
    import re
    for name, num in re.findall(r"#define (SPECIES_\w+)\s+(\d+)\n", pt.read("include/constants/species.h")):
        pt.SPECIES_BY_ID.setdefault(int(num), name)
    workdir = tempfile.mkdtemp(prefix="dmg_")
    bad = 0
    try:
        for name in args or list(CASES):
            try:
                result, note = run_case(d, name, workdir, outdir)
            except Exception as e:  # build or harness trouble
                result, note = "ERROR", str(e)
            bad += result != "PASS"
            print(f"{result:<9}{name:<10}{CASES[name][4]}\n          {note}", flush=True)
    finally:
        subprocess.run(["make", "-j8"], cwd=pt.R, capture_output=True)  # leave the normal ROM built
    print(f"\n{len(args or CASES) - bad}/{len(args or CASES)} hits matched the bot's damage rolls.")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
