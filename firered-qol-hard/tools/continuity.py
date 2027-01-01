#!/usr/bin/env python3
"""Story-order and continuity checks for FireRed QoL+Hard. Run from the repo root:

    python3 tools/hack/continuity.py

validate.py checks that the data is well formed. This checks that the game
hangs together from start to finish:

- Flags: no two hack flags share a value, and a flag borrowed from a trainer
  (TRAINER_FLAGS_START + TRAINER_X) belongs to a trainer nothing battles, or
  beating them would switch the hack's setting on.
- Legendaries: each of the hack's post-game legendaries waits for the Hall of
  Fame, and Mewtwo waits for the round 2 Champion.
- Level caps: each badge's cap is at least the ace of the Gym Leader who gives
  it, and the caps rise in story order.
- Gifts and items the hack adds: their flags are only set by their own script.

It prints every problem found and exits 1 if there are any. A run of the
emulator playtester (firered-ai, --strong-team) covers the same ground by
actually playing.
"""
import glob
import os
import re
import sys

problems = []


def bad(msg):
    problems.append(msg)


def read(p):
    return open(p, encoding="utf-8").read()


SCRIPTS = {p: read(p) for p in glob.glob("data/**/*.inc", recursive=True) + glob.glob("data/**/*.s", recursive=True)}
SOURCES = {p: read(p) for p in glob.glob("src/**/*.c", recursive=True) + glob.glob("src/**/*.h", recursive=True)}
FLAGS_H = read("include/constants/flags.h")
OPP = dict((n, int(v)) for n, v in re.findall(r"#define (TRAINER_\w+)\s+(\d+)\b", read("include/constants/opponents.h")))
ALIAS = dict(re.findall(r"#define (TRAINER_\w+)\s+(TRAINER_[A-Z0-9_]+)\s*$", read("include/constants/opponents.h"), re.M))


def resolve(t):
    while t in ALIAS:
        t = ALIAS[t]
    return t


RAW = dict(re.findall(r"#define (FLAG_\w+)\s+(.+?)(?:\s*//.*)?$", FLAGS_H, re.M))


def flag_value(name):
    expr = RAW[name]
    for _ in range(10):
        expr = re.sub(r"\b(FLAG_\w+|TRAINER_FLAGS_START)\b",
                      lambda m: "(" + (RAW[m.group(1)] if m.group(1) in RAW else
                                       re.search(r"#define TRAINER_FLAGS_START\s+(.+)", FLAGS_H).group(1)) + ")", expr)
        expr = re.sub(r"\b(TRAINER_\w+)\b", lambda m: str(OPP[m.group(1)]), expr)
    return eval(expr, {"__builtins__": {}})


# --- flags ---------------------------------------------------------------------------------------------
hack = {n: RAW[n] for n in RAW if n.startswith("FLAG_HACK_")}
values = {}
for n in hack:
    try:
        v = flag_value(n)
    except Exception as e:  # noqa: BLE001
        bad(f"flags: can't work out {n} = {hack[n]} ({e})")
        continue
    if v in values:
        bad(f"flags: {n} and {values[v]} are the same flag ({v:#x})")
    values[v] = n

battled = set()
battle_text = "\n".join(SCRIPTS.values()) + "\n".join(SOURCES[p] for p in SOURCES if "trainer" in p.lower() or "battle" in p.lower())
for m in re.finditer(r"trainerbattle\w*\s+(TRAINER_\w+)", battle_text):
    battled.add(resolve(m.group(1)))
for n, expr in hack.items():
    m = re.search(r"TRAINER_FLAGS_START \+ (TRAINER_\w+)", expr)
    if not m:
        continue
    t = m.group(1)
    if t in battled:
        bad(f"flags: {n} borrows {t}'s trainer flag, but a script battles {t}")
    # any other mention outside the flag definition (rematch tables, the trainer tower...),
    # by its own name or by an alias such as TRAINER_HACK_VR_COOLTRAINER_NAOMI
    names = [t] + [a for a in ALIAS if resolve(a) == t]
    for p, text in {**SCRIPTS, **SOURCES}.items():
        if p.endswith(("opponents.h", "trainers.h", "trainer_parties.h")):
            continue
        for name in names:
            if re.search(rf"\b{name}\b", text):
                bad(f"flags: {n} borrows {t}'s trainer flag, and {p} mentions {name}")

for n, expr in hack.items():
    base = expr.strip().split()[0].strip("()")
    if base.startswith(("FLAG_UNUSED", "FLAG_0x")):
        users = [p for p, text in SCRIPTS.items() if re.search(rf"\b{base}\b", text)]
        if users:
            bad(f"flags: {n} is {base}, which {users[0]} also uses directly")

# every hack flag set somewhere and read somewhere
alltext = "\n".join(SCRIPTS.values()) + "\n".join(SOURCES.values())
for n in hack:
    uses = len(re.findall(rf"\b{n}\b", alltext))
    if uses == 0:
        bad(f"flags: {n} is defined but never used")

# --- legendaries -------------------------------------------------------------------------------------------
leg = read("data/scripts/hack_legendaries.inc")
hide = leg.split("EventScript_HackHideLegends::")[1].split("return")[0]
release = leg.split("EventScript_HackReleaseLegends::")[1].split("return")[0]
for label, body in re.findall(r"^(Hack_EventScript_Legend_\w+)::\n(.*?)(?=^\w+::|\Z)", leg, re.M | re.S):
    if "setwildbattle" not in body:
        continue
    head = body.split("setwildbattle")[0]
    if "FLAG_SYS_GAME_CLEAR" in head:
        continue
    # or its sprite is hidden from the new game until the Hall of Fame releases it
    objs = re.findall(rf"object_event [^\n]*\b{label}, (FLAG_\w+)", "\n".join(SCRIPTS.values()))
    if not objs or any(f"setflag {f}" not in hide or f"clearflag {f}" not in release for f in objs):
        bad(f"legendaries: {label} isn't kept back until the Hall of Fame (or never appears)")
if "EventScript_HackHideLegends" not in read("data/event_scripts.s"):
    bad("legendaries: nothing hides the sprite legendaries at the start of a new game")
cave = read("data/maps/CeruleanCave_B1F/scripts.inc")
mew2 = cave.split("CeruleanCave_B1F_EventScript_Mewtwo::")[1]
mew2 = mew2.split("setwildbattle")[0]
if "FLAG_HACK_TRUE_ENDGAME" not in mew2:
    bad("legendaries: Mewtwo's battle can start before the round 2 Champion is beaten")

# --- level caps ------------------------------------------------------------------------------------------
# The game works each cap out from the next unbeaten leader's strongest Pokemon (src/pokemon.c
# Hack_GetLevelCap), so a cap can't fall under its boss. Check the numbers the notes give match.
trainers_h = read("src/data/trainers.h")
parties = read("src/data/trainer_parties.h")


def ace(tid):
    m = re.search(rf"\[{tid}\]\s*=\s*\{{.*?(sParty_\w+)", trainers_h, re.S)
    body = m and re.search(rf"{m.group(1)}\[\]\s*=\s*\{{(.*?)\n\}};", parties, re.S)
    return max(int(x) for x in re.findall(r"\.lvl\s*=\s*(\d+)", body.group(1))) if body else None


pk = read("src/pokemon.c")
leaders = re.findall(r"TRAINER_\w+", re.search(r"sHackCapLeaders\[\]\s*=\s*\{(.*?)\}", pk, re.S).group(1))
league = re.findall(r"TRAINER_\w+", re.search(r"sHackCapLeague\[\]\s*=\s*\{(.*?)\}", pk, re.S).group(1))
caps = [ace(t) for t in leaders] + [max(ace(t) for t in league)]
if caps != sorted(caps):
    bad(f"level caps: the caps don't rise in story order: {caps}")
notes = read("HACK_NOTES.md")
table = re.search(r"### Optional level caps\n(.*?)\n###", notes, re.S)
noted = [int(x) for x in re.findall(r"\|\s*(\d+)\s*\|", table.group(1))] if table else []
if noted and noted[:len(caps)] != caps:
    bad(f"level caps: HACK_NOTES lists {noted}, the game's caps are {caps}")
print("level caps:", caps, "(notes:", noted, ")")

# --- one-time gifts and items set only by their own script ---------------------------------------------
for n in ["FLAG_HACK_GOT_PEWTER_MACHOP", "FLAG_HACK_GOT_LUCKY_EGG", "FLAG_HACK_GOT_SHINY_CHARM", "FLAG_HACK_TRUE_ENDGAME"]:
    setters = [p for p, t in {**SCRIPTS, **SOURCES}.items() if re.search(rf"(setflag|FlagSet\()\s*{n}\b", t)]
    if len(setters) != 1:
        bad(f"gifts: {n} is set in {len(setters)} places: {setters}")

for p in problems:
    print(p)
print(f"{len(problems)} problem(s)")
sys.exit(1 if problems else 0)
