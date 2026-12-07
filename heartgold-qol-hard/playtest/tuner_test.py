#!/usr/bin/env python3
"""Check the stat tuner (ev_iv_tuner.py) in the emulator: the man by the counter of every Pokemon Center who moves a
Pokemon's earned EVs between its stats and sets its IVs.

    tuner_test.py TEST_ROM TREE DUMP OUT [CHECK ...]

TEST_ROM, TREE and DUMP are as for qol_test.py (a build with the test harness). The EV checks need a lead with
EVs (the harness's Lucario of earlier save states had HP 2, Attack 252, Defense 2, Speed 252, Sp. Atk 2); with a
lead that has none (a fresh save state's Typhlosion) they are skipped. In the Goldenrod City center:

- ev_move: Move EVs, from Attack to Sp. Def, 32: Attack 220, Sp. Def 32, the total the same, the stats follow;
- ev_cap: from Attack to Speed (252 already), 1: nothing moves;
- ev_all: from Speed to Defense, all: Defense 252, Speed 2 (no stat passes 252);
- iv_set: Set IVs, Speed to 0; then every stat to 31; then HP down 5: Speed 0, then all 31, then HP 26;
- ability: Ability, the hidden one (Typhlosion's Flash Fire), then the first (Blaze);
- hidden_power: Hidden Power, Rock (first page), then Ice (third page): the IVs make that type, each IV moved
  by at most one;
- moves: Moves, Remember moves (tuner_moves.py), on a lead that knows only Tackle: it remembers a move;
- teach: Moves, Teach moves (tutor_money.py), on a lead that knows only Tackle: it learns the first tutor move on the list,
  and the money goes down by that move's price (a quarter of its old BP cost, in thousands);
- frontier: the first Battle Frontier tutor (tutor_money.py) takes money too: the lead learns his first move and the
  money goes down by its price;
- centers: in each of the 24 Pokemon Centers, talking to him from in front opens his first message.

CHECK names some of them. Prints PASS or FAIL for each, with screenshots in OUT.
"""
import glob
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qol_test

GOLDENROD = ("T25PC0101", (2, 10), 2, "left")        # map, where to stand, facing (left), the key to face him
FRONTIER_TUTOR = ("D32R0103", (6, 5), 2, "left")      # the first of the Battle Frontier's three tutors
# the menus fill two columns, row by row: the keys from the top left to each button
STAT = {"HP": (), "Attack": ("right",), "Defense": ("down",), "Sp. Atk": ("down", "right"),
        "Sp. Def": ("down", "down"), "Speed": ("down", "down", "right"), "Every stat": ("down", "down", "down")}
AMOUNT = {"1": (), "4": ("right",), "10": ("down",), "32": ("down", "right"), "all": ("down", "down")}
SET = {"31": (), "0": ("right",), "up 1": ("down",), "down 1": ("down", "right"), "up 5": ("down", "down"),
       "down 5": ("down", "down", "right")}
# eight items since tuner_moves.py, in two columns: Move EVs, Set IVs / Ability, Hidden Power / Nature, Moves /
# Another, Done; Moves (tutor_money.py) opens Remember moves, Teach moves, Back (one column)
MAIN = {"evs": (), "ivs": ("right",), "ability": ("down",), "hp": ("down", "right"), "nature": ("down", "down"),
        "moves": ("down", "down", "right")}
MOVES = {"remember": (), "teach": ("down",)}
# the nature menus: the stat to raise (Attack, Defense / Speed, Sp. Atk / Sp. Def, None / Back), then the stat to
# lower (the other four, in the same order, then Back)
NATURE_STATS = ["Attack", "Defense", "Speed", "Sp. Atk", "Sp. Def"]
TYPHLOSION = dict(hp=78, attack=84, defense=78, speed=100, spAttack=109, spDefense=85)
# the harness's lead is a Typhlosion: Blaze and no second ability, so its menu is Blaze, Flash Fire (hidden), Back
ABILITY = {"first": (), "hidden": ("down",)}
# Hidden Power's types, three pages of two columns (eight buttons at most): six types, More, Back; six, More,
# Back; four, Back
HP_TYPES = ["Fighting", "Flying", "Poison", "Ground", "Rock", "Bug", "Ghost", "Steel",
            "Fire", "Water", "Grass", "Electric", "Psychic", "Ice", "Dragon", "Dark"]
HP_PAGES = [HP_TYPES[:6], HP_TYPES[6:12], HP_TYPES[12:]]
MORE = ("down", "down", "down")             # the seventh button
LEAD_ABILITY = {"first": 66, "hidden": 18}             # Blaze, Flash Fire


def evs(mon):
    """HP, Attack, Defense, Speed, Sp. Atk, Sp. Def (block A, 0x10)."""
    return list(mon.blocks[0x10:0x16])


class Tuner(qol_test.Tester):
    def talk(self, place=GOLDENROD, lead_moves=None):
        """Warp in front of him, talk, through his lines to the party, pick the lead: his main menu is up."""
        name, tile, facing, key = place
        self.start(name, tile, facing=facing, lead_moves=lead_moves)
        self.g.key(key, hold=2, after=20)
        before = None
        for i in range(5):                       # his three pages and "Which Pokemon"
            self.g.key("a", after=50)
            self.g.run_every_frame(30)
        self.g.run_every_frame(60)
        before = self.lead()                     # on the party screen, where the party reads reliably
        self.g.key("a", after=60)               # the lead
        self.g.run_every_frame(90)
        return before

    def choose(self, keys, wait=60):
        if os.environ.get("TUNER_SHOTS"):
            self.steps = getattr(self, "steps", 0) + 1
            self.shot("step%02d" % self.steps)
        self.wait_menu()
        for k in tuple(keys) + ("a",):
            self.press(k)
        self.g.run_every_frame(wait)

    def wait_menu(self, frames=600):
        """Until a menu's first button (top left of the touch screen) shows its label: dark text on a light
        button. Keys pressed before that are lost."""
        for _ in range(frames // 10):
            image = self.g.emu.screenshot()
            button = [image.getpixel((x, 192 + y))[:3] for x in range(14, 110, 2) for y in range(10, 26, 2)]
            light = sum(1 for p in button if min(p) > 170)
            dark = sum(1 for p in button if max(p) < 90)
            if light > 150 and dark > 8:
                self.g.run_every_frame(20)
                return True
            self.g.run_every_frame(10)
        return False

    def leave(self):
        for _ in range(4):
            self.press("b")
            self.g.run_every_frame(30)
        for _ in range(4):
            self.g.key("a", after=40)
        self.g.run_every_frame(60)
        return self.lead()

    def move_evs(self, src, dst, amount):
        before = self.talk()
        self.choose(MAIN["evs"])
        self.choose(STAT[src])
        self.choose(STAT[dst])
        self.choose(AMOUNT[amount], wait=90)
        self.shot(("ev_%s_%s_%s" % (src, dst, amount)).replace(" ", ""))
        return before, self.leave()

    def check_ev_move(self):
        before, after = self.move_evs("Attack", "Sp. Def", "32")
        if not before or not after:
            return False, "no party"
        if not sum(evs(before)):
            return None, "the lead has no EVs to move (a save state whose party has none)"
        b, a = evs(before), evs(after)
        want = b[:]
        want[1] -= 32
        want[5] += 32
        ok = a == want and sum(a) == sum(b) and qol_test.stats(after)[5] > qol_test.stats(before)[5] \
            and qol_test.stats(after)[1] < qol_test.stats(before)[1]
        return ok, "EVs %s -> %s; Attack %d -> %d, Sp. Def %d -> %d" % (
            b, a, qol_test.stats(before)[1], qol_test.stats(after)[1], qol_test.stats(before)[5], qol_test.stats(after)[5])

    def check_ev_cap(self):
        before, after = self.move_evs("Attack", "Speed", "1")
        if not before or not after:
            return False, "no party"
        if not sum(evs(before)):
            return None, "the lead has no EVs to move (a save state whose party has none)"
        ok = evs(before)[3] == 252 and evs(after) == evs(before)
        return ok, "Speed at %d; EVs %s -> %s" % (evs(before)[3], evs(before), evs(after))

    def check_ev_all(self):
        before, after = self.move_evs("Speed", "Defense", "all")
        if not before or not after:
            return False, "no party"
        if not sum(evs(before)):
            return None, "the lead has no EVs to move (a save state whose party has none)"
        b, a = evs(before), evs(after)
        n = min(b[3], 252 - b[2])
        want = b[:]
        want[3] -= n
        want[2] += n
        ok = a == want and max(a) <= 252
        return ok, "EVs %s -> %s" % (b, a)

    def check_iv_set(self):
        before = self.talk()
        notes, ok = [], bool(before)
        steps = [("Speed", "0", lambda v: v[3] == 0), ("Every stat", "31", lambda v: v == [31] * 6),
                 ("HP", "down 5", lambda v: v[0] == 26 and v[1:] == [31] * 5)]
        self.choose(MAIN["ivs"])
        for stat, what, test in steps:
            self.choose(STAT[stat])
            self.choose(SET[what], wait=90)
            # the IV menu is back: read the party from memory as it stands (no party screen open, so retry)
            mon = None
            for _ in range(10):
                _, mons = qol_test.grind_test.party(self.g)
                if mons:
                    mon = mons[0]
                    break
                self.g.run(20)
            got = qol_test.ivs(mon) if mon else None
            good = bool(got) and test(got)
            ok = ok and good
            notes.append("%s %s: %s" % (stat, what, got))
            if not good:
                self.shot("iv_%s_%s" % (stat, what.replace(" ", "")))
        after = self.leave()
        if after and before:
            notes.append("Speed stat %d -> %d" % (qol_test.stats(before)[3], qol_test.stats(after)[3]))
        return ok, "; ".join(notes)

    def party_lead(self):
        """The lead as it stands in memory, with no party screen open (so retry)."""
        for _ in range(10):
            _, mons = qol_test.grind_test.party(self.g)
            if mons:
                return mons[0]
            self.g.run(20)
        return None

    def check_ability(self):
        before = self.talk()
        notes, ok = [], bool(before)
        for which in ("hidden", "first"):
            self.choose(MAIN["ability"])
            self.wait_menu()
            self.shot("ability_menu")
            self.choose(ABILITY[which], wait=90)
            self.shot("ability_%s" % which)
            self.press("a")                      # "There! ... is ... now."
            self.g.run_every_frame(60)
            mon = self.party_lead()
            got = mon.blocks[0x0D] if mon else None
            good = got == LEAD_ABILITY[which]
            ok = ok and good
            notes.append("%s: ability %s (want %d)" % (which, got, LEAD_ABILITY[which]))
        self.leave()
        return ok, "; ".join(notes)

    @staticmethod
    def hp_type(ivs):
        bits = sum((v & 1) << i for i, v in enumerate(ivs))
        return HP_TYPES[bits * 15 // 63]

    def check_hidden_power(self):
        before = self.talk()
        notes, ok = [], bool(before)
        last = qol_test.ivs(before) if before else None
        for want in ("Rock", "Ice"):
            self.choose(MAIN["hp"])
            page = next(i for i, p in enumerate(HP_PAGES) if want in p)
            for _ in range(page):
                self.choose(MORE)
            k = HP_PAGES[page].index(want)
            self.choose(("down",) * (k // 2) + ("right",) * (k % 2), wait=90)
            self.shot("hp_%s" % want)
            self.press("a")
            self.g.run_every_frame(60)
            mon = self.party_lead()
            got = qol_test.ivs(mon) if mon else None
            good = bool(got) and self.hp_type(got) == want and bool(last) and \
                all(abs(a - b) <= 1 for a, b in zip(got, last))
            ok = ok and good
            notes.append("%s: IVs %s -> %s (%s)" % (want, last, got, self.hp_type(got) if got else None))
            last = got
        self.leave()
        return ok, "; ".join(notes)

    @staticmethod
    def grid(k):
        return ("down",) * (k // 2) + ("right",) * (k % 2)

    def check_nature(self):
        """Modest, Jolly, then none: the lead's stats against the formula (the harness's lead is a Typhlosion
        with no EVs). Party stats: HP, Attack, Defense, Speed, Sp. Atk, Sp. Def."""
        before = self.talk()
        notes, ok = [], bool(before)
        for up, down in (("Sp. Atk", "Attack"), ("Speed", "Sp. Atk"), (None, None)):
            self.choose(MAIN["nature"])
            self.g.run_every_frame(60)
            self.shot("nature_now")
            self.press("a")                         # "... nature is ...: ... up, ... down."
            k = NATURE_STATS.index(up) if up else 5
            self.choose(self.grid(k))
            if up:
                rest = [s for s in NATURE_STATS if s != up]
                self.choose(self.grid(rest.index(down)), wait=90)
            else:
                self.g.run_every_frame(30)
            self.shot("nature_%s" % (up or "none"))
            self.press("a")                         # the new nature, described
            self.g.run_every_frame(60)
            mon = self.party_lead()
            got = qol_test.stats(mon) if mon else None
            ivs = qol_test.ivs(mon) if mon else None
            level = mon.stats[4] if mon else 0
            want = []
            order = [("hp", None), ("attack", "Attack"), ("defense", "Defense"), ("speed", "Speed"),
                     ("spAttack", "Sp. Atk"), ("spDefense", "Sp. Def")]
            for i, (key, name) in enumerate(order):
                core = (2 * TYPHLOSION[key] + (ivs[i] if ivs else 0)) * level // 100
                if key == "hp":
                    want.append(core + level + 10)
                    continue
                v = core + 5
                want.append(v * 110 // 100 if name == up else v * 90 // 100 if name == down else v)
            good = got is not None and list(got)[:6] == want
            ok = ok and good
            notes.append("%s: %s (want %s)" % ("+%s -%s" % (up, down) if up else "neutral", got, want))
        self.leave()
        return ok, "; ".join(notes)

    def check_moves(self):
        before = [self.tackle, 0, 0, 0]
        if self.talk(lead_moves=before) is None:
            return False, "no lead"
        self.choose(MAIN["moves"])
        self.choose(MOVES["remember"], wait=120)
        self.shot("moves_screen")
        after = None
        for _ in range(30):                 # the reminder's screen: the first move, learn it
            self.g.key("a", after=50)
            self.g.run_every_frame(30)
            mon = self.party_lead()
            if mon and qol_test.moves(mon) != before:
                after = qol_test.moves(mon)
                break
        self.shot("moves_after")
        self.leave()
        return bool(after and any(m and m not in before for m in after)), "moves %s -> %s" % (before, after)

    def tutor_prices(self):
        """{move id: price} from the tree's tutor table (prices in thousands) and its move constants."""
        import re
        ids = {}
        for line in open(os.path.join(self.tree, "include/constants/moves.h"), encoding="utf-8"):
            m = re.match(r"#define (MOVE_\w+)\s+(\d+)", line)
            if m:
                ids[m.group(1)] = int(m.group(2))
        table = open(os.path.join(self.tree, "src/field/move_tutor.c"), encoding="utf-8").read()
        return {ids[m]: int(c) * 1000 for m, c in re.findall(r"\{ (MOVE_\w+), (\d+), MOVE_TUTOR_NPC_\w+ \}", table)}

    def ram_words(self):
        """Main RAM as 32-bit words (the money is somewhere in it; nothing points the harness at it here)."""
        import struct
        m = self.g.emu.memory.unsigned
        data = bytes(m[0x02000000:0x02400000])
        return struct.unpack("<%dI" % (len(data) // 4), data)

    def check_teach(self):
        before = [self.tackle, 0, 0, 0]
        if self.talk(lead_moves=before) is None:
            return False, "no lead"
        ram = self.ram_words()
        self.choose(MAIN["moves"])
        self.choose(MOVES["teach"], wait=120)
        self.shot("teach_list")
        after = None
        for _ in range(30):                 # the tutor's list: the first move, learn it
            self.g.key("a", after=50)
            self.g.run_every_frame(30)
            mon = self.party_lead()
            if mon and qol_test.moves(mon) != before:
                after = qol_test.moves(mon)
                break
        self.shot("teach_after")
        self.g.run_every_frame(240)         # the fanfare, then the payment
        self.shot("teach_paid")
        for _ in range(6):                  # through "learned" and back to his menu
            self.g.key("a", after=40)
            self.g.run_every_frame(20)
        new = [m for m in (after or []) if m and m not in before]
        price = self.tutor_prices().get(new[0]) if new else None
        # the money: a word that went down by exactly the price, from a sum the harness's 500,000 makes plausible
        now = self.ram_words()
        paid = price if price and any(b - a == price and 100000 <= b <= 999999 for b, a in zip(ram, now)) else None
        self.leave()
        ok = bool(new) and price is not None and paid == price
        return ok, "moves %s -> %s; price %s, paid %s" % (before, after, price, paid)

    def check_frontier(self):
        name, tile, facing, key = FRONTIER_TUTOR
        before = [self.tackle, 0, 0, 0]
        self.start(name, tile, facing=facing, lead_moves=before)
        self.g.key(key, hold=2, after=20)
        ram = self.ram_words()
        after = None
        for i in range(40):                 # his lines, yes, the lead, his first move
            self.g.key("a", after=50)
            self.g.run_every_frame(30)
            if i == 6:
                self.shot("frontier_list")
            mon = self.party_lead()
            if mon and qol_test.moves(mon) != before:
                after = qol_test.moves(mon)
                break
        self.g.run_every_frame(240)
        self.shot("frontier_paid")
        new = [m for m in (after or []) if m and m not in before]
        price = self.tutor_prices().get(new[0]) if new else None
        now = self.ram_words()
        paid = price if price and any(b - a == price and 100000 <= b <= 999999 for b, a in zip(ram, now)) else None
        for _ in range(6):
            self.g.key("b", after=30)
        return bool(new) and price is not None and paid == price, \
            "moves %s -> %s; price %s, paid %s" % (before, after, price, paid)

    def check_centers(self):
        """Each center: stand in front of him, face him, A: his first message must open."""
        from PIL import ImageChops
        dump = self.world_dump
        bad, n = [], 0
        for path in sorted(glob.glob(os.path.join(self.tree, "data/eventdata/zone_event/*PC0101.json"))):
            events = json.load(open(path, encoding="utf-8"))
            tuner = [o for o in events["object_events"] if o["script"] == "std_ev_iv_tuner"]
            zone = os.path.basename(path)[:-5].split("_", 1)[1]
            if len(tuner) != 1:
                bad.append(zone + " (no tuner)")
                continue
            o = tuner[0]
            # he faces right (3) from (1, 10), left (2) from (15, 11): stand on the tile he faces, face him
            dx = 1 if o["initial_dir"] == 3 else -1
            tile, facing, key = (o["x"] + dx, o["z"]), (2 if dx == 1 else 3), ("left" if dx == 1 else "right")
            if self.start(zone, tile, facing=facing) is None:
                bad.append(zone + " (no warp)")
                continue
            self.g.key(key, hold=2, after=20)
            self.g.run_every_frame(20)
            quiet = self.g.emu.screenshot().crop((0, 140, 256, 192))
            self.g.key("a", after=60)
            self.g.run_every_frame(30)
            talk = self.g.emu.screenshot()
            box = talk.crop((0, 140, 256, 192))
            changed = sum(1 for p in ImageChops.difference(quiet, box).getdata() if max(p[:3]) > 40)
            # the message box: a white panel across the bottom of the top screen
            white = sum(1 for x in range(20, 236, 8) if min(talk.getpixel((x, 172))[:3]) > 220)
            n += 1
            if changed < 2000 or white < 20:
                bad.append(zone)
                talk.save(os.path.join(self.out, "center_%s.png" % zone))
            for _ in range(4):
                self.g.key("b", after=30)
        return not bad and n == 24, "%d centers; no message in %s" % (n, bad or "none")


CHECKS = ["ev_move", "ev_cap", "ev_all", "iv_set", "ability", "hidden_power", "nature", "moves", "teach",
          "frontier", "centers"]


def main():
    rom, tree, dump, out = sys.argv[1:5]
    only = sys.argv[5:] or CHECKS
    os.makedirs(out, exist_ok=True)
    state = os.path.join(out, "bedroom.dst")
    if not os.path.exists(state):
        subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, %r); import battle_test; "
                        "battle_test.Game(%r).make_state(%r)" % (HERE, rom, state)], check=True)
    t = Tuner(rom, tree, dump, out, state)
    t.tree, t.world_dump = tree, dump
    t.g.run(120)        # a state loaded before the emulator has run a frame can crash it
    results = []
    for name in [c for c in CHECKS if c in only]:
        ok, note = getattr(t, "check_" + name)()
        results.append(ok is not False)
        print("%-10s %s  %s" % (name, "SKIP" if ok is None else "PASS" if ok else "FAIL", note), flush=True)
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
