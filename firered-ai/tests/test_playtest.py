import dataclasses
import json
import os
import random
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fake_emulator import SB1, FakeEmulator, encode_mon  # noqa: E402

from firered_ai import explorer, ram  # noqa: E402
from firered_ai.detectors import FROZEN_STEPS, HANG_STEPS, STUCK_STEPS, Detectors  # noqa: E402
from firered_ai.explorer import Explorer  # noqa: E402
from firered_ai.game import Game  # noqa: E402
from firered_ai.report import write_report  # noqa: E402
from firered_ai.runner import pick_start  # noqa: E402
from firered_ai.tester import Start, Tester  # noqa: E402

VANILLA = Game.load("firered")
HACK = Game.load("firered_qol_hard")


def state(emu, game=VANILLA):
    return ram.read_state(emu.read, layout=game.layout)


def run_checks(det, emu, n, buttons=("A",), game=VANILLA, screen=None, ui=None, **kw):
    out = []
    for i in range(n):
        emu.press(buttons, 8)
        s = state(emu, game)
        if ui is not None:
            s = dataclasses.replace(s, ui_screen=ui)
        out += det.check(s, buttons, screen if screen is not None else i, step=i, **kw)
    return out


def kinds(findings):
    return [(f.kind, f.check, f.title) for f in findings]


# --- detectors -------------------------------------------------------------------------

def test_healthy_play_finds_nothing():
    emu = FakeEmulator()
    emu.set_party([(10, 30, 30), (12, 0, 33)])
    emu.set_money(5000)
    assert run_checks(Detectors(VANILLA), emu, 200) == []


def test_hang_when_buttons_stop_registering():
    emu = FakeEmulator()
    det = Detectors(VANILLA)
    assert run_checks(det, emu, 10) == []
    emu.crashed = True  # heldKeysRaw is stuck on A, the last button pressed
    found = []
    for i in range(HANG_STEPS * 2):
        b = (["A", "B", "UP", "A"][i % 4],)
        emu.press(b, 8)
        found += det.check(state(emu), b, i, step=i)
    assert found and set(kinds(found)) == {("crash", "hang", "The game stopped responding to buttons")}
    assert found[0].fatal and found[0].step < HANG_STEPS + 5
    # Pressing the same button the whole time is normal: held always matches.
    emu.crashed = False
    assert run_checks(Detectors(VANILLA), emu, HANG_STEPS * 2, buttons=("A",)) == []


def test_frozen_screen_and_stuck_player():
    emu = FakeEmulator()
    found = run_checks(Detectors(VANILLA), emu, FROZEN_STEPS + 1, screen=123)
    assert ("softlock", "frozen", "The screen stopped changing") in kinds(found)
    det = Detectors(VANILLA)
    found = []
    for i in range(STUCK_STEPS + 1):
        found += det.check(state(emu), ("A",), i, emu.read(ram.DEFAULT_ADDRESSES["gMain"] + ram.MAIN_HELD_KEYS_RAW, 2)[0] or 1)
    assert ("softlock", "stuck", "The player couldn't move for a long time") in kinds(found)


def test_corrupt_party_needs_two_steps():
    emu = FakeEmulator()
    emu.set_party([dict(level=9, bad_checksum=True)])
    det = Detectors(VANILLA)
    emu.press(("A",), 8)
    assert det.check(state(emu), ("A",), 1) == []  # once could be a mid-update read
    emu.press(("A",), 8)
    found = det.check(state(emu), ("A",), 2)
    assert kinds(found) == [("corrupt", "party", "Bad Egg / corrupt Pokémon data")]
    assert "Party slot 1" in found[0].detail


@pytest.mark.parametrize("mon,title", [
    (dict(hp=50, max_hp=40), "HP above max"),
    (dict(exp=0xFFFFFF00), "Exp. overflow"),
    (dict(level=0), "Level out of range"),
    (dict(species=1000), "Invalid species"),
    (dict(stats=(10, 0, 10, 10, 10)), "Zero stat"),
])
def test_impossible_pokemon(mon, title):
    emu = FakeEmulator()
    emu.set_party([mon])
    assert ("corrupt", "party", title) in kinds(run_checks(Detectors(VANILLA), emu, 3))


def test_eggs_are_not_checked_like_pokemon():
    emu = FakeEmulator()
    emu.set_party([dict(is_egg=True, level=0, max_hp=0, hp=0)])
    assert run_checks(Detectors(VANILLA), emu, 3) == []


def test_money_bag_and_map():
    emu = FakeEmulator()
    emu.set_money(1_200_000)
    key = ram.read_state(emu.read).raw_money ^ 1_200_000  # unused, just to read once
    pocket = VANILLA.layout["sb1_bag_pockets"]["items"][0]
    enc = struct.unpack("<I", emu.read(0x02024588 + ram.SB2_ENCRYPTION_KEY, 4))[0] & 0xFFFF
    emu.write(SB1 + pocket, struct.pack("<HH", 9999, 3 ^ enc))
    emu.set_map(40, 99)
    found = kinds(run_checks(Detectors(VANILLA), emu, 3, ui="overworld"))
    assert ("corrupt", "money", "Money over the limit") in found
    assert ("corrupt", "bag", "Bad bag slot") in found
    # Not while a battle starts (the screen isn't the field): the bag reads as nonsense for a frame
    assert ("corrupt", "bag", "Bad bag slot") not in kinds(run_checks(Detectors(VANILLA), emu, 3))
    assert ("corrupt", "map", "Unknown map") in found
    del key


def test_wrong_save_layout_is_reported_once_not_flooded():
    emu = FakeEmulator()
    emu.w32(0x02024588 + ram.SB2_ENCRYPTION_KEY, 0)  # the key isn't where the profile says
    emu.w32(0x02024588 + ram.SB2_ENCRYPTION_KEY + 4, 0)
    pocket = VANILLA.layout["sb1_bag_pockets"]["items"][0]
    emu.write(SB1 + pocket, struct.pack("<HH", 13, 0x5678 ^ 3))  # 3 Potions, encrypted with the real key
    found = kinds(run_checks(Detectors(VANILLA), emu, 5))
    assert found == [("setup", "layout", "The save layout doesn't match this ROM")]


def test_level_and_exp_never_go_down():
    emu = FakeEmulator()
    emu.set_party([dict(level=20, exp=8000)])
    det = Detectors(VANILLA)
    assert run_checks(det, emu, 2) == []
    emu.set_party([dict(level=20, exp=7000)])
    assert ("corrupt", "progress", "Level or Exp. went down") in kinds(run_checks(det, emu, 2))


def test_level_cap():
    emu = FakeEmulator()
    emu.set_flag(HACK.flags["HACK_LEVEL_CAP"])
    emu.set_party([dict(level=15)])
    det = Detectors(HACK)
    assert HACK.level_cap(state(emu, HACK)) == 16
    run_checks(det, emu, 2, game=HACK)
    emu.set_party([dict(level=16)])
    assert run_checks(det, emu, 2, game=HACK) == []  # up to the cap is fine
    emu.set_party([dict(level=17)])
    found = run_checks(det, emu, 2, game=HACK)
    assert kinds(found) == [("rule", "level_cap", "Leveled past the level cap")]
    emu.set_flag(HACK.flags["BADGE01_GET"])  # Brock beaten: the cap is Misty's
    assert HACK.level_cap(state(emu, HACK)) == 23


def test_nuzlocke_fainted_pokemon_stays_fainted():
    emu = FakeEmulator()
    emu.set_flag(HACK.flags["HACK_NUZLOCKE"])
    emu.set_flag(ram.FLAG_SYS_POKEDEX_GET)
    emu.set_party([dict(nuzlocke_dead=True, hp=0)])
    det = Detectors(HACK)
    assert run_checks(det, emu, 3, game=HACK) == []
    emu.set_party([dict(nuzlocke_dead=True, hp=12)])
    assert ("rule", "nuzlocke", "A fainted Nuzlocke Pokémon has HP again") in kinds(run_checks(det, emu, 3, game=HACK))
    emu.clear_flags = True


def battle(emu, det, game, during=lambda: None, trainer=False, move=True):
    """Run a battle: start, something during, end."""
    out = []
    emu.set_in_battle(True)
    emu.w32(ram.DEFAULT_ADDRESSES["gBattleTypeFlags"], 8 if trainer else 0)
    out += det.check(state(emu, game), ("UP",), 1, last_was_move=move)
    during()
    out += det.check(state(emu, game), ("A",), 2)
    emu.set_in_battle(False)
    out += det.check(state(emu, game), ("A",), 3)
    return out


def test_no_items_in_battle():
    emu = FakeEmulator()
    emu.set_flag(HACK.flags["HACK_NO_BATTLE_ITEMS"])
    emu.set_party([dict(level=10)])
    off = HACK.layout["sb1_bag_pockets"]["items"][0]
    enc = struct.unpack("<I", emu.read(0x02024588 + HACK.layout["sb2_encryption_key"], 4))[0] & 0xFFFF
    emu.write(SB1 + off, struct.pack("<HH", 13, 3 ^ enc))  # 3 Potions
    det = Detectors(HACK)
    det.check(state(emu, HACK), ("A",), 0)
    assert battle(emu, det, HACK) == []
    found = battle(emu, det, HACK, during=lambda: emu.write(SB1 + off, struct.pack("<HH", 13, 2 ^ enc)))
    assert kinds(found) == [("rule", "no_items", "A bag item was used in battle with NO ITEMS IN BATTLE on")]


def test_nuzlocke_second_catch_in_an_area():
    emu = FakeEmulator()
    emu.set_flag(HACK.flags["HACK_NUZLOCKE"])
    emu.set_flag(ram.FLAG_SYS_POKEDEX_GET)
    emu.set_map(3, 19)  # Route 1
    emu.set_party([dict(level=10)])
    area = HACK.maps[(3, 19)]["section_index"] - HACK.p["kanto_mapsec_start"]
    off = HACK.layout["sb1_nuzlocke_areas"][0]
    det = Detectors(HACK)
    det.check(state(emu, HACK), ("A",), 0)

    def use_area():
        emu.write(SB1 + off + area // 8, bytes([1 << (area % 8)]))

    def catch():
        emu.set_party([dict(level=10), dict(level=3, species=16)])

    # The first encounter uses the area (the game sets its bit): no problem,
    # and it confirms where the bits are.
    assert battle(emu, det, HACK, during=lambda: (use_area(), catch())) == []
    assert det.areas_confirmed
    # A second catch there breaks the rule.
    found = battle(emu, det, HACK, during=lambda: emu.set_party([dict(level=10), dict(level=3, species=16),
                                                                 dict(level=4)]))
    assert kinds(found) == [("rule", "nuzlocke", "Caught a second Pokémon in a used Nuzlocke area")]
    # Trainer battles and scripted (non-walking) encounters don't count.
    more = [dict(level=10), dict(level=3, species=16), dict(level=4)]
    assert battle(emu, det, HACK, trainer=True, during=lambda: emu.set_party(more + [dict(level=5)])) == []
    assert battle(emu, det, HACK, move=False, during=lambda: emu.set_party(more + [dict(level=5)] * 2)) == []


# --- explorer ----------------------------------------------------------------------------

def world():
    """A 7x5 room (map 4,1) with a pillar, and a door at (3,0) to a 3x3 room (map 4,0) and back."""
    emu = FakeEmulator()
    emu.set_map(4, 1)
    emu.set_pos(1, 1)
    emu.walls = {(4, 1, 3, 2), (4, 1, 3, 3)}
    emu.bounds = (7, 5)
    emu.warps = {(4, 1, 3, -1): (4, 0, 1, 2), (4, 0, 1, 3): (4, 1, 3, 0)}
    return emu


def test_explorer_covers_a_room_and_finds_the_door():
    emu = world()
    ex = Explorer(random.Random(1), interact_prob=0, menu_prob=0)
    for _ in range(800):
        a = ex.next(state(emu))
        emu.press(a.buttons, a.hold)
    room = ex.maps[(4, 1)]
    assert ex.maps[(4, 0)].visited >= {(1, 2)}
    assert room.visited == {(x, y) for x in range(7) for y in range(5)} - {(3, 2), (3, 3)}
    assert (3, 0, "UP") in room.exits and room.exits[(3, 0, "UP")] == (4, 0)
    assert (4, 0) in ex.maps
    assert (1, 1, "UP") not in room.exits and (1, 0, "UP") in room.blocked


def test_explorer_presses_a_at_obstacles_and_b_for_text():
    emu = world()
    ex = Explorer(random.Random(2), interact_prob=0, menu_prob=0)
    pressed = []
    for _ in range(120):
        a = ex.next(state(emu))
        pressed.append(a.tag)
        emu.press(a.buttons, a.hold)
    assert "interact" in pressed and "text" in pressed


# --- a whole session ------------------------------------------------------------------------

class BuggyEmulator(FakeEmulator):
    """Corrupts the party once the game has run a while: a reproducible bug."""

    def press(self, buttons, frames):
        super().press(buttons, frames)
        if self.frame > 4000 and not self.done:
            self.done = True
            raw = bytearray(self.read(self.party_slot(0), 100))
            raw[0x30] ^= 0xFF  # flip a byte of encrypted data
            self.write(self.party_slot(0), bytes(raw))

    done = False

    def save_state(self):
        import pickle
        return pickle.dumps((self.mem, self.frame, self.done))

    def load_state(self, s):
        import pickle
        self.mem, self.frame, self.done = pickle.loads(s)


def test_session_captures_and_reproduces_a_bug(tmp_path):
    emu = BuggyEmulator()
    emu.bounds = (12, 12)
    emu.set_party([dict(level=10)])
    start = Start("state", "test", emu.save_state())
    t = Tester(emu, VANILLA, tmp_path, worker=0, seed=3, log=None)
    found = t.session(start, 400)
    assert ("corrupt", "party", "Bad Egg / corrupt Pokémon data") in kinds(found)
    folders = list((tmp_path / "findings").iterdir())
    assert len(folders) == 1
    d = folders[0]
    for f in ["before.state", "inputs.json", "screenshot.png", "clip.gif", "finding.json"]:
        assert (d / f).exists(), f
    info = json.loads((d / "finding.json").read_text())
    assert info["extra"]["reproduced"] is True
    assert info["extra"]["start"] == "test"
    assert t.stats.steps == 400 and t.stats.maps


def test_hang_ends_the_session(tmp_path):
    emu = FakeEmulator()
    emu.bounds = (8, 8)
    start = Start("state", "s", emu.save_state())
    emu.crashed = True
    t = Tester(emu, VANILLA, tmp_path, seed=1, log=None)
    emu.load_state = lambda s: None  # keep it crashed
    found = t.session(start, 1000)
    assert found[-1].check == "hang" and t.stats.steps < 1000


def test_pool_and_pick_start(tmp_path):
    out = tmp_path
    rng = random.Random(0)
    starts = [Start("state", "mine", b"x")]
    assert pick_start(rng, starts, out, VANILLA).label == "mine"  # empty pool
    for i, (g, n) in enumerate([(3, 0), (3, 19), (3, 20), (3, 21), (3, 22), (3, 23), (3, 24), (3, 25)]):
        d = out / "pool" / f"{g}_{n}"
        d.mkdir(parents=True)
        rank = "0103020000" if i == 0 else f"00000{i:02d}000"  # Pallet Town's is the most advanced
        (d / f"{rank}_a.state").write_bytes(b"state")
    (out / "stats-w0.json").write_text(json.dumps({"maps": {"PalletTown": 10000}}))
    labels = [pick_start(rng, starts, out, VANILLA).label for _ in range(600)]
    # The most advanced state is a favourite even on a much-visited map...
    assert labels.count("pool:PalletTown") > 40
    # ...and the least advanced are only picked for variety, by how little their maps were visited.
    assert 0 < labels.count("pool:Route1") < labels.count("pool:PalletTown")
    assert labels.count("mine") > 100


def test_report(tmp_path):
    emu = BuggyEmulator()
    emu.bounds = (12, 12)
    emu.set_party([dict(level=10)])
    t = Tester(emu, VANILLA, tmp_path, seed=3, log=None)
    t.session(Start("state", "test", emu.save_state()), 300)
    (tmp_path / "stats-w0.json").write_text(json.dumps(t.stats.to_json()))
    (tmp_path / "config.json").write_text(json.dumps({"game": "firered", "rom_note": "test ROM", "started": 0}))
    page = write_report(tmp_path).read_text()
    assert "Bad Egg / corrupt Pokémon data" in page and "maps visited" in page
    summary = json.loads((tmp_path / "summary.json").read_text())
    assert summary["findings"][0]["reproduced"] is True and summary["presses"] == 300


# --- how far it got, and carrying on --------------------------------------------------------

def test_furthest_point_is_kept(tmp_path):
    emu = FakeEmulator()
    emu.bounds = (8, 8)
    emu.set_party([dict(level=12, species=4)])
    t = Tester(emu, VANILLA, tmp_path, worker=2, seed=1, log=None)
    t.session(Start("state", "new-game-plain.state", emu.save_state()), 30)
    info = json.loads((tmp_path / "furthest" / "w2.json").read_text())
    assert info["badges"] == 0 and info["top_level"] == 12 and info["party"] == ["Charmander Lv12"]
    assert (tmp_path / "furthest" / "w2.state").read_bytes()[:1]  # a raw state, loadable as is
    # A badge beats any level.
    emu.set_flag(ram.FLAG_BADGE01)
    emu.set_party([dict(level=9, species=4)])
    t.session(Start("state", "later", emu.save_state()), 30)
    info = json.loads((tmp_path / "furthest" / "w2.json").read_text())
    assert info["badges"] == 1 and info["start"] == "later"
    assert [e["badges"] for e in t.stats.session_ends] == [0, 1]


def test_carry_on_from_the_latest_run(tmp_path):
    from firered_ai.runner import carry_on, latest_run

    runs = tmp_path / "runs"
    old = runs / "playtest-1"
    for d in [old, runs / "playtest-2"]:
        (d / "furthest").mkdir(parents=True)
        (d / "config.json").write_text("{}")
    (runs / "playtest-2" / "furthest" / "w0.state").write_bytes(b"newer")
    (runs / "playtest-2" / "furthest" / "w0.json").write_text(json.dumps({"badges": 3, "map": "CeruleanCity"}))
    (runs / "playtest-2" / "pool" / "3_3").mkdir(parents=True)
    (runs / "playtest-2" / "pool" / "3_3" / "a.state").write_bytes(b"pool")
    os.utime(old / "config.json", (1, 1))  # older
    new = runs / "playtest-3"
    new.mkdir()
    assert latest_run(runs, exclude=new) == runs / "playtest-2"
    starts, name = carry_on("latest", new, log=lambda *_: None)
    assert name == "playtest-2"
    assert [Path(p).name for p in starts] == ["carry-on-3badges-CeruleanCity-w0.state"]
    assert Path(starts[0]).read_bytes() == b"newer"
    assert (new / "pool" / "3_3" / "a.state").read_bytes() == b"pool"
    with pytest.raises(SystemExit):
        carry_on(str(tmp_path / "nothing-here"), new, log=lambda *_: None)


def test_report_shows_how_far_it_got(tmp_path):
    emu = FakeEmulator()
    emu.bounds = (8, 8)
    emu.set_flag(ram.FLAG_BADGE01)
    emu.set_party([dict(level=15, species=7)])
    t = Tester(emu, VANILLA, tmp_path, seed=1, log=None)
    t.session(Start("state", "my-save.sav", emu.save_state()), 40)
    (tmp_path / "stats-w0.json").write_text(json.dumps(t.stats.to_json()))
    (tmp_path / "config.json").write_text(json.dumps({"game": "firered", "rom_note": "test", "started": 0,
                                                      "continued_from": "playtest-2"}))
    page = write_report(tmp_path).read_text()
    assert "How far it got" in page and "1 badge, 1 of " in page and "story objectives, on PalletTown PlayersHouse 2F" in page
    assert "Squirtle Lv15" in page and "furthest/w0.state" in page and "carried on from playtest-2" in page
    s = json.loads((tmp_path / "summary.json").read_text())
    assert s["session_ends"]["average_badges"] == 1 and s["furthest"][0]["top_level"] == 15


# --- lessons from the first real run: stuck in Pallet Town ---------------------------------------

def pallet_town():
    """Map 3,0 (5x4). Walking off the top at x=2 leads to Route 1 (3,19), but 'Oak' blocks it at first."""
    emu = FakeEmulator()
    emu.set_map(3, 0)
    emu.set_pos(2, 3)
    emu.bounds = (5, 4)
    emu.warps = {(3, 0, 2, -1): (3, 19, 2, 9)}
    emu.walls = {(3, 0, 2, -1)}  # Oak stops you leaving without a Pokémon
    return emu


def walk(ex, emu, steps):
    for _ in range(steps):
        a = ex.next(state(emu))
        emu.press(a.buttons, a.hold)
        if emu.location() == (3, 19):
            return True
    return False


def test_temporary_walls_are_forgotten_between_sessions():
    emu = pallet_town()
    ex = Explorer(random.Random(4), interact_prob=0, menu_prob=0)
    assert not walk(ex, emu, 300)  # Oak's in the way
    assert (2, 0, "UP") in ex.maps[(3, 0)].blocked
    emu.walls = set()  # got a Pokémon: Oak lets you go
    ex.new_session()
    emu.set_pos(2, 3)
    assert walk(ex, emu, 300)


def test_temporary_walls_are_forgotten_when_the_story_moves_on():
    emu = pallet_town()
    ex = Explorer(random.Random(5), interact_prob=0, menu_prob=0)
    assert not walk(ex, emu, 300)
    emu.walls = set()
    emu.set_flag(ram.FLAG_SYS_POKEMON_GET)  # the same session: the starter arrives
    assert walk(ex, emu, 600)


def test_pool_keeps_the_most_advanced_states(tmp_path):
    emu = FakeEmulator()
    t = Tester(emu, VANILLA, tmp_path, log=None)
    t.rng = random.Random(0)
    t.rng.random = lambda: 0.0  # always save
    pool = tmp_path / "pool" / "4_1"
    pool.mkdir(parents=True)
    (pool / "0123abcdef.state").write_bytes(b"old, unranked")  # from an older version
    for level in [5, 6, 7]:
        emu.set_party([dict(level=level)])
        s = state(emu); t._maybe_pool(s, s)
    names = sorted(p.name.split("_")[0] for p in pool.glob("*.state"))
    assert names == ["0000005000", "0000006000", "0000007000"]  # the unranked one went first
    emu.set_party([dict(level=3)])
    s = state(emu); t._maybe_pool(s, s)  # less advanced: not kept
    assert len(list(pool.glob("0000003000_*"))) == 0
    emu.set_flag(ram.FLAG_SYS_POKEMON_GET)
    s = state(emu); t._maybe_pool(s, s)  # having a Pokémon beats any level without one
    names = sorted(p.name.split("_")[0] for p in pool.glob("*.state"))
    assert names == ["0000006000", "0000007000", "0001003000"]


def test_a_garbled_read_ranks_no_save_state(tmp_path):
    """R47 own-team stretch 2: a read garbled by the battle start's save-block copy (Battle
    Colosseum, 6 badges where there were 5) became worker 1's furthest point and pinned it there."""
    emu = FakeEmulator()
    emu.set_map(3, 19)
    emu.set_party([dict(level=20)])
    t = Tester(emu, VANILLA, tmp_path, worker=0, log=None)
    t.rng = random.Random(0)
    t.rng.random = lambda: 0.0  # the pool always saves
    start = Start(kind="state", label="test", data=b"")
    a = state(emu); b = state(emu)
    t._maybe_furthest(b, start, 0, a)
    assert json.loads((tmp_path / "furthest" / "w0.json").read_text())["badges"] == 0
    emu.set_flag(ram.FLAG_BADGE01); emu.set_map(0, 117)
    garbled = state(emu)
    t._maybe_furthest(garbled, start, 1, b)
    t._maybe_pool(garbled, b)
    assert json.loads((tmp_path / "furthest" / "w0.json").read_text())["badges"] == 0
    assert not (tmp_path / "pool" / "0_117").exists()
    emu.set_map(3, 19)
    c = state(emu); d = state(emu)  # a real badge: two reads agree
    t._maybe_furthest(d, start, 2, c)
    assert json.loads((tmp_path / "furthest" / "w0.json").read_text())["badges"] == 1


def test_the_title_screen_keeps_no_save_state_and_is_no_start(tmp_path):
    """R48 own-team stretch 2: the title screen loads the save into RAM, so its reads were steady
    and showed the saved map (8 badges, Route 23). Stretch 1 kept states there; stretch 2 started
    from them at the intro, pressed into a new game and read its half-made save blocks as a corrupt
    party, bag, money and map."""
    from dataclasses import replace
    emu = FakeEmulator()
    emu.set_map(3, 19)
    emu.set_party([dict(level=20)])
    t = Tester(emu, VANILLA, tmp_path, worker=0, log=None)
    t.rng = random.Random(0)
    t.rng.random = lambda: 0.0  # the pool always saves
    start = Start(kind="state", label="test", data=b"")
    a, b = (replace(state(emu), in_field=False) for _ in range(2))
    t._maybe_furthest(b, start, 0, a)
    t._maybe_pool(b, a)
    assert not (tmp_path / "furthest").exists() and not (tmp_path / "pool").exists()
    assert not Tester.playable(b)
    c, d = state(emu), state(emu)
    t._maybe_furthest(d, start, 1, c)
    assert (tmp_path / "furthest" / "w0.state").exists()
    assert Tester.playable(d) and Tester.playable(replace(b, ui_screen="bag"))


def test_blackout_needs_a_whiteout(tmp_path):
    emu = FakeEmulator()
    emu.set_map(3, 19)
    emu.set_party([dict(level=5, hp=20, max_hp=20)])
    t = Tester(emu, VANILLA, tmp_path, log=None)
    t._battle = t._lost = None

    def fight_and_lose(then):
        before = state(emu)
        emu.set_in_battle(True)
        emu.w32(ram.DEFAULT_ADDRESSES["gBattleTypeFlags"], 8)
        s = state(emu); t._account(before, s); before = s
        emu.set_party([dict(level=5, hp=0, max_hp=20)])
        s = state(emu); t._account(before, s); before = s
        emu.set_in_battle(False)
        s = state(emu); t._account(before, s); before = s
        then()
        for _ in range(70):
            s = state(emu); t._account(before, s); before = s

    def whiteout():  # warped to the Pokémon Center and healed
        emu.set_map(3, 1)
        emu.set_party([dict(level=5, hp=20, max_hp=20)])

    fight_and_lose(whiteout)
    assert t.stats.battles["Route1"]["blackouts"] == 1 and len(t.stats.blackouts) == 1
    emu.set_map(4, 3)  # Oak's lab: losing to the rival here carries on
    emu.set_party([dict(level=5, hp=20, max_hp=20)])
    fight_and_lose(lambda: emu.set_party([dict(level=5, hp=20, max_hp=20)]))
    lab = t.stats.battles["PalletTown_ProfessorOaksLab"]
    assert lab["blackouts"] == 0 and lab["lost_no_blackout"] == 1 and len(t.stats.blackouts) == 1

    def healed_then_walk_out():  # the game heals you after the lab battle; you walk to the door
        emu.set_party([dict(level=5, hp=20, max_hp=20)])
        s = state(emu); t._account(state(emu), s)
        emu.set_pos(6, 11)
        s2 = state(emu); t._account(s, s2)
        emu.set_map(3, 0)  # out into Pallet Town
    emu.set_map(4, 3)
    emu.set_pos(6, 6)
    fight_and_lose(healed_then_walk_out)
    assert lab["blackouts"] == 0 and lab["lost_no_blackout"] == 2 and len(t.stats.blackouts) == 1


# --- healing and running away -------------------------------------------------------------------

class HealWorld(FakeEmulator):
    """A 3x3 house (map 4,0) with Mom at (1,0): pressing A at her, from (1,1) facing up, heals.
    Its door at (1,2) leads down to a 6x6 town (map 3,0); the town's (2,0) leads back up."""

    def __init__(self):
        super().__init__()
        self.set_map(4, 0)
        self.set_pos(0, 2)
        self.walls = {(4, 0, 1, 0)}
        self.warps = {(4, 0, 1, 3): (3, 0, 2, 1), (3, 0, 2, 0): (4, 0, 1, 2)}
        self.facing = "UP"
        self.heals = 0

    def press(self, buttons, frames):
        for b in buttons:
            if b in ("UP", "DOWN", "LEFT", "RIGHT"):
                self.facing = b
        g, n = self.location()
        if (g, n) == (4, 0):
            self.bounds = (3, 3)
        else:
            self.bounds = (6, 6)
        super().press(buttons, frames)
        if "A" in buttons and self.location() == (4, 0) and self.pos() == (1, 1) and self.facing == "UP":
            self.set_party([dict(level=8, hp=30, max_hp=30)])
            self.heals += 1


def test_learns_where_mom_heals_and_goes_back_when_hurt():
    emu = HealWorld()
    emu.set_party([dict(level=8, hp=10, max_hp=30)])
    ex = Explorer(random.Random(7), interact_prob=0, menu_prob=0)
    for _ in range(300):
        a = ex.next(state(emu))
        emu.press(a.buttons, a.hold)
        if (4, 0) in ex.heal_spots:
            break
    assert ex.heal_spots.get((4, 0)) == (1, 1, "UP")
    # Out in the town, badly hurt: it should walk home and talk to Mom.
    emu.set_map(3, 0)
    emu.set_pos(4, 4)
    for _ in range(100):
        a = ex.next(state(emu))
        emu.press(a.buttons, a.hold)
    emu.set_party([dict(level=8, hp=5, max_hp=30)])
    healed_before = emu.heals
    for _ in range(150):
        a = ex.next(state(emu))
        emu.press(a.buttons, a.hold)
        if emu.heals > healed_before:
            break
    assert emu.heals > healed_before


def test_runs_from_wild_battles_when_weak():
    emu = FakeEmulator()
    emu.set_party([dict(level=8, hp=6, max_hp=30)])
    emu.set_in_battle(True)
    ex = Explorer(random.Random(1), catch_prob=0)
    pressed = [ex.next(state(emu)) for _ in range(6)]
    assert [a.buttons[0] for a in pressed] == ["B", "B", "DOWN", "RIGHT", "A", "A"]
    assert {a.tag for a in pressed} == {"run"}
    # Never in trainer battles (you can't run from those).
    emu.w32(ram.DEFAULT_ADDRESSES["gBattleTypeFlags"], 8)
    ex = Explorer(random.Random(1), catch_prob=0)
    assert all(ex.next(state(emu)).tag != "run" for _ in range(30))


# --- smarter play -------------------------------------------------------------------------------

def ids(game):
    moves = {v["name"]: int(k) for k, v in game.p["moves"].items()}
    species = {v: int(k) for k, v in game.p["species"].items()}
    return moves, species


def battle_menu(emu, game, kind, cursor=0, screen=True, battler=0):
    """The battle as the game shows it: `kind` ("action", "move", "target" or None) waiting on
    our `battler` with `cursor` there; `screen` False for the bag or party screen over it."""
    lay = game.layout
    func = {"action": lay["input_choose_action"], "move": lay["input_choose_move"],
            "target": lay["input_choose_target"], None: 0}[kind]
    funcs = [0, 0, 0, 0]
    funcs[battler] = func | 1 if func else 0
    emu.write(lay["g_battler_controller_funcs"], struct.pack("<4I", *funcs))
    emu.write((lay["g_move_selection_cursor"] if kind == "move" else lay["g_action_selection_cursor"]) + battler,
              bytes([cursor]))
    emu.w32(ram.DEFAULT_ADDRESSES["gMain"] + 4, lay["battle_main_cb2"] | 1 if screen else 0x08000001)


def test_picks_the_best_move():
    """One press at a time off the battle menus: to FIGHT, then to the best move, then A."""
    mv, sp = ids(HACK)
    emu = FakeEmulator()
    emu.set_party([dict(level=8, species=sp["CHARMANDER"], moves=(mv["SCRATCH"], mv["GROWL"], mv["EMBER"], 0),
                        pp=(35, 40, 25, 0))])
    emu.set_enemy_party([dict(level=5, species=sp["BULBASAUR"])])
    emu.set_in_battle(True)
    emu.w32(ram.DEFAULT_ADDRESSES["gBattleTypeFlags"], 8)  # a trainer: no random presses
    ex = Explorer(random.Random(0), catch_prob=0, game=HACK)

    def press(kind, cursor=0, screen=True):
        battle_menu(emu, HACK, kind, cursor, screen)
        return ex.next(ram.read_state(emu.read, layout=HACK.layout)).buttons[0]

    assert press("action", 1) == "LEFT"  # BAG -> FIGHT
    assert press("action", 2) == "UP"  # POKéMON -> FIGHT
    assert press("action", 0) == "A"
    assert press("move", 0) == "DOWN"  # Ember, bottom left
    assert press("move", 3) == "LEFT"
    assert press("move", 2) == "A"
    assert press(None, screen=False) == "B"  # in the bag by mistake: back out
    assert press(None) == "A"  # text: move it along
    # Against Squirtle, Ember is resisted: Scratch (the top-left move) is better.
    emu.set_enemy_party([dict(level=5, species=sp["SQUIRTLE"])])
    assert press("move", 2) == "UP"
    assert press("move", 0) == "A"
    # No PP left for Ember or Scratch: Growl is the only move it can use, so that.
    emu.set_party([dict(level=8, species=sp["CHARMANDER"], moves=(mv["SCRATCH"], mv["GROWL"], mv["EMBER"], 0),
                        pp=(0, 40, 0, 0))])
    mon = ram.read_state(emu.read, layout=HACK.layout).party[0]
    assert HACK.best_move(mon, None) == 1 and not HACK.has_damaging_pp(mon)


def test_sends_in_the_next_pokemon_when_one_faints():
    emu = FakeEmulator()
    emu.set_party([dict(level=8, hp=20, max_hp=20), dict(level=6, hp=15, max_hp=15)])
    emu.set_in_battle(True)
    ex = Explorer(random.Random(0), catch_prob=0)
    ex.next(state(emu))
    emu.set_party([dict(level=8, hp=0, max_hp=20), dict(level=6, hp=15, max_hp=15)])
    assert ex.next(state(emu)).buttons == ("A",)  # past the faint text: the menu opens
    first = ex.next(state(emu))
    pressed = [first] + [ex.queue.popleft() for _ in range(len(ex.queue))]
    assert [a.buttons[0] for a in pressed] == ["B", "DOWN", "A", "A"]


def test_send_in_follows_the_party_menu_cursor_once_the_menu_is_up():
    # With the menu up the game holds the party in battle order (here the second one
    # out first); the cursor sits on a fainted slot, so it walks up to the healthy one.
    emu = FakeEmulator()
    emu.set_party([dict(level=8, hp=20, max_hp=20), dict(level=6, hp=15, max_hp=15),
                   dict(level=5, hp=10, max_hp=10)])
    emu.set_in_battle(True)
    ex = Explorer(random.Random(0), catch_prob=0)
    ex.next(state(emu))
    ex.field_order = [1, 2, 3]  # a field order the battle order doesn't match
    s = state(emu)
    s.party[2].hp = 0
    s.party[0].hp = 0
    s.party_cursor = 2
    first = ex.next(s)
    pressed = [first] + [ex.queue.popleft() for _ in range(len(ex.queue))]
    assert [a.buttons[0] for a in pressed] == ["B", "UP", "A", "A"]


def test_send_in_never_takes_a_reading_with_nobody_on_the_bench():
    # The last healthy one sits in the slot the menu would list first. The send-in was
    # decided with the menu down (the fainted one out, the healthy one on the bench); the
    # second try's other reading (menu up: the healthy one is "out") has nobody to send in,
    # so it keeps the first reading instead of crashing.
    emu = FakeEmulator()
    emu.set_party([dict(level=8, hp=20, max_hp=20), dict(level=6, hp=15, max_hp=15)])
    emu.set_in_battle(True)
    ex = Explorer(random.Random(0), catch_prob=0)
    ex.next(state(emu))
    for want in (["A"], ["B", "DOWN", "A", "A"], ["A"], ["B", "DOWN", "A", "A"]):
        s = state(emu)
        s.party[0].hp = 15
        s.party[1].hp = 0
        s.out_slots = (1,)
        s.out_personality = s.party[1].personality
        a = ex.next(s)
        pressed = [a] + [ex.queue.popleft() for _ in range(len(ex.queue))]
        assert [p.buttons[0] for p in pressed] == want


def test_the_foe_is_the_one_the_battle_has_out_not_the_next_in_party_order():
    """R47 own-team stretch 2: the Silph Co. rival sent Charizard (last) after Exeggutor, and
    Machamp picked its move against Gyarados, the next in party order."""
    emu = FakeEmulator()
    emu.set_in_battle(True)
    emu.set_enemy_party([dict(level=40, hp=0, max_hp=125), dict(level=37, hp=125, max_hp=125),
                         dict(level=46, hp=138, max_hp=138)])
    s = state(emu)
    assert s.active_enemy.level == 37  # nothing better to go on
    s.enemy_slots = (2,)
    assert s.active_enemy.level == 46
    s.enemy_party[2].hp = 0  # fainted, the next not out yet
    assert s.active_enemy.level == 37


def test_a_fifth_move_replaces_the_weakest():
    """R47 own-team stretch 2: A at the move picker dropped the first move every time, so a
    Lv72 Venusaur still had Growl, Take Down and Growth. Drop the weakest of the five."""
    emu = FakeEmulator()
    ex = Explorer(random.Random(0), catch_prob=0, game=HACK)
    s = state(emu, HACK)
    s.forget_species = 3  # Venusaur
    s.forget_moves = (76, 45, 36, 74, 406)  # SolarBeam, Growl, Take Down, Growth; Power Whip
    presses = []
    for cursor in (0, 1, 2, 3):
        s.forget_cursor = cursor
        presses.append(ex.next(s).buttons[0])
        if presses[-1] == "A":
            break
    assert presses == ["DOWN", "DOWN", "DOWN", "A"]  # Growth, the last of the two status moves
    s.forget_moves = (76, 406, 36, 75, 150)  # a new Splash: keep the old four
    s.forget_cursor = 0
    assert ex.next(s).buttons == ("DOWN",)
    s.forget_cursor = 4
    assert ex.next(s).buttons == ("A",)


def test_send_in_reads_the_cursor_once_the_menu_is_up():
    """R47 own-team stretch 2, Silph Co. rival: the lead fainted with the cursor left at 3 from
    the last party menu. Planned from that, UP, UP went round from the real 0 to the Lv23 at
    the bottom instead of the Lv61 Machamp. Open the menu first, then read the cursor."""
    emu = FakeEmulator()
    emu.set_party([dict(level=72, hp=0, max_hp=200), dict(level=48, hp=130, max_hp=130),
                   dict(level=61, hp=180, max_hp=180), dict(level=23, hp=66, max_hp=66)])
    emu.set_in_battle(True)
    ex = Explorer(random.Random(0), catch_prob=0)
    s = state(emu); s.party[0].hp = 200
    ex.next(s)
    presses = []
    for cursor in (3, 0):  # stale, then the open menu's own
        s = state(emu)
        s.out_slots = (0,)
        s.out_personality = s.party[0].personality
        s.party_cursor = cursor
        a = ex.next(s)
        presses.append([p.buttons[0] for p in [a] + [ex.queue.popleft() for _ in range(len(ex.queue))]])
    assert presses == [["A"], ["B", "DOWN", "A", "A"]]  # to slot 1, the first healthy one below


def test_trains_in_known_grass_until_strong_enough():
    emu = FakeEmulator()
    emu.set_map(3, 19)
    emu.bounds = (8, 8)
    emu.set_pos(0, 0)
    emu.set_party([dict(level=8, hp=30, max_hp=30)])
    ex = Explorer(random.Random(3), interact_prob=0, menu_prob=0, game=HACK)
    grass = {(5, 5), (5, 6), (6, 5), (6, 6)}
    ex.grass[(3, 19)] = set(grass)
    ex.mem((3, 19)).visited |= {(x, y) for x in range(8) for y in range(8)}
    import firered_ai.explorer as explorer_module
    explorer_module_share = explorer_module.TRAIN_SHARE
    explorer_module.TRAIN_SHARE = 1.0
    try:
        positions = []
        for _ in range(60):
            a = ex.next(state(emu, HACK))
            emu.press(a.buttons, a.hold)
            positions.append(emu.pos())
        assert sum(p in grass for p in positions[-30:]) >= 25  # got there and stayed
        emu.set_party([dict(level=15, hp=30, max_hp=30)])  # Brock's top level is 16: close enough
        assert not ex._wants_training(state(emu, HACK))
        emu.set_party([dict(level=8, hp=10, max_hp=30)])  # too hurt to train
        assert not ex._wants_training(state(emu, HACK))
    finally:
        explorer_module.TRAIN_SHARE = explorer_module_share


def test_takes_oaks_parcel_to_oak():
    emu = FakeEmulator()
    emu.set_map(3, 0)  # Pallet Town; the lab door at (2,0) leads to Oak's lab (4,3)
    emu.bounds = (6, 6)
    emu.set_pos(5, 5)
    emu.warps = {(3, 0, 2, -1): (4, 3, 2, 2)}
    ex = Explorer(random.Random(2), interact_prob=0, menu_prob=0, game=HACK)
    ex.mem((3, 0)).visited |= {(x, y) for x in range(6) for y in range(6)}
    ex.mem((3, 0)).exits[(2, 0, "UP")] = (4, 3)
    emu.set_bag_item("key_items", HACK.item("OAKS_PARCEL"), 1, HACK.layout)
    for _ in range(80):
        a = ex.next(state(emu, HACK))
        emu.press(a.buttons, a.hold)
        if emu.location() == (4, 3):
            break
    assert emu.location() == (4, 3)


def test_escapes_screens_that_swallow_the_dpad():
    emu = FakeEmulator()
    emu.walls = {(4, 1, 5, 4), (4, 1, 5, 6), (4, 1, 4, 5), (4, 1, 6, 5)}  # nothing moves: a naming screen
    ex = Explorer(random.Random(0), interact_prob=0, menu_prob=0)
    tags = []
    for _ in range(40):
        a = ex.next(state(emu))
        tags.append((a.tag, a.buttons))
        emu.press(a.buttons, a.hold)
    assert ("escape", ("START",)) in tags


def test_heals_when_out_of_pp():
    mv, sp = ids(HACK)
    emu = FakeEmulator()
    emu.set_party([dict(level=8, species=sp["CHARMANDER"], moves=(mv["SCRATCH"], mv["GROWL"], 0, 0), pp=(0, 30, 0, 0))])
    ex = Explorer(random.Random(0), game=HACK)
    ex.heal_spots[(4, 0)] = (1, 1, "UP")
    assert ex._needs_healing(state(emu, HACK))  # full HP, but only Growl left


def test_no_b_right_after_a_level_up():
    emu = FakeEmulator()
    emu.set_party([dict(level=8)])
    emu.set_in_battle(True)
    ex = Explorer(random.Random(0), catch_prob=0)
    ex.next(state(emu))
    emu.set_party([dict(level=9)])
    emu.set_in_battle(False)
    ex.next(state(emu))
    assert ex._close_button() == "A"  # B would cancel an evolution
    ex.t += 200
    assert ex._close_button() == "B"


def test_walkers_are_not_walls_but_people_standing_still_are():
    """A press into a walker pacing across a gap (Kindle Road's black belts) isn't a wall: it
    once walled off the only way back to One Island. A press into someone standing on their
    own tile is: else the explorer pressed LEFT into the Ember Spa's old woman for 1000 presses."""
    from types import SimpleNamespace
    ex = Explorer(random.Random(5), interact_prob=0, menu_prob=0)
    at = lambda objs: SimpleNamespace(valid=True, in_battle=False, map_id=(5, 4), x=6, y=4, party=[],
                                      hp_fraction=1.0, objects=objs)
    for objs in ([(1, 9, 5, 6, 5)], [(1, 9, 5, 7, 5)]):  # the walker in the way, then just past it
        for _ in range(3):
            ex.last_move = ((5, 4), 6, 4, "DOWN")
            ex._observe(at(objs))
            ex.queue.clear()
    assert (6, 4, "DOWN") not in ex.maps[(5, 4)].blocked
    for _ in range(2):  # the old woman, at home
        ex.last_move = ((5, 4), 6, 4, "LEFT")
        ex._observe(at([(1, 5, 4, 5, 4)]))
        ex.queue.clear()
    assert (6, 4, "LEFT") in ex.maps[(5, 4)].blocked
    # A walker the player stands in the way of can't move on either (Shea on Kindle Road, stuck
    # beside the player on his own path for 4000 presses): after a few presses it's a wall.
    for _ in range(10):
        ex.last_move = ((5, 4), 6, 4, "UP")
        ex._observe(at([(1, 6, 1, 6, 3)]))
        ex.queue.clear()
    assert (6, 4, "UP") in ex.maps[(5, 4)].blocked


def test_turning_in_place_does_not_wall_in_open_ground():
    """A short tap towards a new direction only turns the player: a miss. Those misses
    mustn't add up over many visits until open ground looks walled in (it once left the
    tester turning in place in a Pokemon Center for 4000 presses)."""
    from types import SimpleNamespace
    ex = Explorer(random.Random(5), interact_prob=0, menu_prob=0)
    at = lambda x, y: SimpleNamespace(valid=True, in_battle=False, map_id=(5, 4), x=x, y=y, party=[], hp_fraction=1.0)
    for _ in range(5):  # visit after visit: turn (a miss), then walk right and come back
        ex.last_move = ((5, 4), 6, 4, "RIGHT")
        ex._observe(at(6, 4))
        ex.last_move = ((5, 4), 6, 4, "RIGHT")
        ex._observe(at(7, 4))
        ex.queue.clear()
    assert (6, 4, "RIGHT") not in ex.maps[(5, 4)].blocked
    # Walled in on all sides (a menu swallowing the d-pad): unblocked, and the misses go too.
    for d in ("UP", "DOWN", "LEFT", "RIGHT"):
        for _ in range(2):
            ex.last_move = ((5, 4), 6, 4, d)
            ex._observe(at(6, 4))
    ex.queue.clear()
    ex.last_move = ((5, 4), 6, 4, "RIGHT")
    ex._observe(at(6, 4))  # one more turn-only tap: a retry, not blocked again at once
    assert (6, 4, "RIGHT") not in ex.maps[(5, 4)].blocked


def test_tries_at_a_tree_count_per_visit():
    """Trees grow back when a map loads: a tree cut on five trips mustn't read as one that won't go."""
    from types import SimpleNamespace
    ex = Explorer(random.Random(5), interact_prob=0, menu_prob=0)
    ex.field_map = "Route2"
    ex.field_tries = {("Route2", 15, 69): ("EventScript_CutTree", 4), ("Route8", 3, 3): ("EventScript_CutTree", 1)}
    names = {(3, 20): "Route2", (3, 1): "ViridianCity"}
    ex.nav = SimpleNamespace(name=lambda m: names[m], step=lambda *a, **k: None, avoid_from=lambda m: set())
    at = lambda m: SimpleNamespace(valid=True, in_battle=False, map_id=m, x=1, y=1, party=[], hp_fraction=1.0)
    ex._nav_to(at((3, 1)), "k", lambda *a: False)  # off to Viridian...
    assert ("Route2", 15, 69) in ex.field_tries
    ex._nav_to(at((3, 20)), "k", lambda *a: False)  # ...and back: the tree is back, the tries start again
    assert ("Route2", 15, 69) not in ex.field_tries and ("Route8", 3, 3) in ex.field_tries


def test_round_2_is_never_dropped_as_out_of_reach():
    """Round 2 is Victory Road and five battles from One Island: a hack check's 1500 presses
    (dropped after two goes) once left the workers with nothing to do after the Sapphire."""
    from firered_ai import checklist
    c = next(c for c in checklist.CHECKS if c.key == "round2")
    assert c.journey and c.part == "hack"


def test_round_2_passes_when_the_champion_falls():
    """Round 2 is walked as story steps, never tried and watched: so it passes on the flag, and the
    furthest save counts it (stretch 10 beat the round 2 Champion nine times, and recorded none)."""
    from types import SimpleNamespace
    from firered_ai import story
    flags = {n for name, n in HACK.flags.items() if name in ("HACK_TRUE_ENDGAME", "SYS_CAN_LINK_WITH_RS")}
    s = SimpleNamespace(valid=True, in_battle=False, map_id=(1, 1), x=1, y=1, flags=True,
                        flag=lambda n: n in flags, var=lambda n: 0, item_count=lambda n: 0,
                        party=[], badge_count=8, owned=frozenset(), dex_owned=0)
    endgame = HACK.flags["HACK_TRUE_ENDGAME"]
    before = story.progress(SimpleNamespace(**{**vars(s), "flag": lambda n: n in flags - {endgame}}), HACK)[0]
    assert story.progress(s, HACK)[0] == before + 1 and "round2" in story.progress(s, HACK)[1]
    ex = Explorer(random.Random(0), catch_prob=0, game=HACK)
    ex.nav = SimpleNamespace(name=lambda m: "PokemonLeague_ChampionsRoom")
    ex.t = 10
    ex._follow_up(s)
    assert {"key": "round2", "result": "pass", "detail": ""} in ex.events and "round2" in ex.checked


def test_a_ledge_landing_does_not_wall_the_way_on():
    """Landing from a ledge swallows the next press and the player faces down, so the next tap
    only turns them: two misses that once walled Route 4's way back to Mt. Moon (and Jirachi)."""
    from types import SimpleNamespace
    ex = Explorer(random.Random(5), interact_prob=0, menu_prob=0)
    at = lambda x, y: SimpleNamespace(valid=True, in_battle=False, map_id=(3, 4), x=x, y=y, party=[],
                                      hp_fraction=1.0, objects=[])
    ex.last_move = ((3, 4), 96, 6, "DOWN")
    ex._observe(at(96, 8))  # jumped the ledge
    for _ in range(2):  # lost in the landing, then only turned
        ex.last_move = ((3, 4), 96, 8, "LEFT")
        ex._observe(at(96, 8))
        ex.queue.clear()
    assert (96, 8, "LEFT") not in ex.maps[(3, 4)].blocked


def test_seafoam_currents_are_walls_to_the_world_map():
    """A current carries the player wherever it flows: routes through Seafoam's water swept the
    explorer down to B4F, when a dry way runs to Kyogre (B2F, the far west ladder, row 11)."""
    from firered_ai.world import World
    w = World.load("firered_qol_hard")
    r = w.route(("SeafoamIslands_B2F", 7, 16), lambda m, x, y: m == "SeafoamIslands_B3F" and (x, y) == (19, 14))
    assert r is not None and all(m != "SeafoamIslands_B4F" for m, *_ in r)
    m = w.maps["SeafoamIslands_B3F"]
    assert m.cells[12 * m.w + 20] & 1  # a southward current on row 12


def test_presses_on_a_map_preview_are_not_walls():
    """Pattern Bush opens on a full-screen preview that swallows presses for seconds: they once
    walled the way in, and with it the only way to Outcast Island (Latias)."""
    from types import SimpleNamespace
    ex = Explorer(random.Random(5), interact_prob=0, menu_prob=0)
    at = lambda m, x, y: SimpleNamespace(valid=True, in_battle=False, map_id=m, x=x, y=y, party=[],
                                         hp_fraction=1.0, objects=[])
    ex.last_move = ((3, 1), 64, 11, "UP")
    ex._observe(at((3, 2), 55, 26))  # through the door
    for _ in range(4):
        ex.t += 1
        ex.last_move = ((3, 2), 55, 26, "UP")
        ex._observe(at((3, 2), 55, 26))
        ex.queue.clear()
    assert (55, 26, "UP") not in ex.maps[(3, 2)].blocked
    ex.t += 20  # long after: a wall is a wall
    for _ in range(2):
        ex.last_move = ((3, 2), 55, 26, "LEFT")
        ex._observe(at((3, 2), 55, 26))
        ex.queue.clear()
    assert (55, 26, "LEFT") in ex.maps[(3, 2)].blocked


def test_an_arrival_lost_in_the_fade_still_counts():
    """The step through a door often ends in the fade, with no valid state to check it against:
    the arrival must still be noticed, or the preview's swallowed presses wall the way on."""
    from types import SimpleNamespace
    ex = Explorer(random.Random(5), interact_prob=0, menu_prob=0)
    at = lambda m, x, y: SimpleNamespace(valid=True, in_battle=False, map_id=m, x=x, y=y, party=[],
                                         hp_fraction=1.0, objects=[])
    ex._observe(at((3, 1), 64, 11))
    ex.t += 30
    ex.last_move = ((3, 1), 64, 11, "UP")
    ex._observe(SimpleNamespace(valid=False))  # the fade
    for _ in range(4):
        ex.t += 1
        ex.last_move = ((3, 2), 55, 26, "UP")
        ex._observe(at((3, 2), 55, 26))
        ex.queue.clear()
    assert (55, 26, "UP") not in ex.maps[(3, 2)].blocked


def test_a_garbled_read_at_a_battle_start_passes_nothing():
    """The battle start copies the save blocks in one long run that can outlast a frame: a read
    in the middle comes back garbled, the round 2 Champion's flag among hundreds flipped
    (R47 own-team stretch 1: round 2 "passed" and the Special Candy "failed" in Viridian Forest).
    One read alone is never acted on; two in a row are."""
    from firered_ai.world import World
    emu = FakeEmulator()
    emu.set_map(1, 0)
    ex = Explorer(random.Random(0), catch_prob=0, game=HACK, world=World.load(HACK.name))
    ex.checked |= {c.key for c in __import__("firered_ai.checklist", fromlist=["x"]).CHECKS if c.key != "round2"}
    for _ in range(10):
        ex.next(state(emu, HACK))
    endgame = HACK.flags["HACK_TRUE_ENDGAME"]
    emu.set_flag(endgame)
    ex.t = 9  # the next read is a watch-and-journey one (every fifth press)
    ex.next(state(emu, HACK))  # the garbled read
    emu.set_flag(endgame, False)
    for _ in range(10):
        ex.next(state(emu, HACK))
    assert "round2" not in ex.checked
    emu.set_flag(endgame)
    for _ in range(10):
        ex.next(state(emu, HACK))
    assert "round2" in ex.checked


def test_a_garbled_read_beats_no_trainers(tmp_path):
    emu = FakeEmulator()
    emu.set_map(1, 0)
    t = Tester(emu, HACK, tmp_path, worker=0, log=None)
    t.steady_flags, t._lost, t._battle = None, None, None
    flag = HACK.trainer_flags_start + next(iter(HACK.fightable_trainers))
    a = t.read(); t._account(a, t.read())
    emu.set_flag(flag); b = t.read()
    emu.set_flag(flag, False); c = t.read()
    t._account(a, b); t._account(b, c); t._account(c, t.read())
    assert t.stats.trainers_beaten == {}
    emu.set_flag(flag); d = t.read(); e = t.read()
    t._account(c, d); t._account(d, e)
    assert t.stats.trainers_beaten == {str(next(iter(HACK.fightable_trainers))): 1}


def test_sends_in_the_one_that_hits_hardest_not_the_next_on_the_list():
    """R47 own-team stretch 4, Route 22 rival: the Venusaur lead fainted to Pidgeot and the Lv30
    Raticate went in, being next on the list, ahead of the Lv64 one."""
    mv, sp = ids(HACK)
    emu = FakeEmulator()
    fang = (mv["HYPER_FANG"], mv["CRUNCH"], 0, 0)
    emu.set_party([dict(level=64, hp=0, max_hp=230, species=sp["VENUSAUR"], moves=(mv["RAZOR_LEAF"], 0, 0, 0)),
                   dict(level=30, hp=80, max_hp=80, species=sp["RATICATE"], moves=fang, pp=(15, 15, 0, 0)),
                   dict(level=64, hp=162, max_hp=162, species=sp["RATICATE"], moves=fang, pp=(15, 15, 0, 0))])
    emu.set_enemy_party([dict(level=50, hp=154, max_hp=154, species=sp["PIDGEOT"])])
    emu.set_in_battle(True)
    ex = Explorer(random.Random(0), catch_prob=0, game=HACK)
    s = state(emu, HACK); s.party[0].hp = 230
    ex.next(s)
    presses = []
    for _ in range(2):  # open the menu, then go to the pick
        s = state(emu, HACK)
        s.out_slots, s.out_personality, s.party_cursor = (0,), s.party[0].personality, 0
        a = ex.next(s)
        presses.append([p.buttons[0] for p in [a] + [ex.queue.popleft() for _ in range(len(ex.queue))]])
    assert presses == [["A"], ["B", "DOWN", "DOWN", "A", "A"]]


def test_tops_up_in_a_town_with_a_pokemon_center_not_out_on_a_route():
    """At 70% HP it's no emergency, but in Viridian, next door to the nurse, a person heals before
    the Route 22 rival. Out on the route it keeps going."""
    from firered_ai.world import World
    emu = FakeEmulator()
    emu.set_party([dict(level=60, hp=140, max_hp=200)])
    ex = Explorer(random.Random(0), game=HACK, world=World.load(HACK.name))
    ids_by_name = {m["name"]: k for k, m in HACK.maps.items()}
    emu.set_map(*ids_by_name["ViridianCity"])
    assert ex._needs_healing(state(emu, HACK))
    emu.set_map(*ids_by_name["Route22"])
    assert not ex._needs_healing(state(emu, HACK))
    emu.set_party([dict(level=60, hp=200, max_hp=200)])
    emu.set_map(*ids_by_name["ViridianCity"])
    assert not ex._needs_healing(state(emu, HACK))  # all well: no need


def test_no_save_state_while_a_setting_is_switched(tmp_path):
    """R47 own-team stretch 5: a pool state taken between switching level caps off and putting
    them back started the next session with caps off; its check then switched them on and "put
    them back" off, and the run went on at Lv67 to 70 against a Lv64 cap."""
    emu = FakeEmulator()
    emu.set_map(3, 19)
    emu.set_party([dict(level=20)])
    t = Tester(emu, VANILLA, tmp_path, worker=0, log=None)
    t.rng = random.Random(0)
    t.rng.random = lambda: 0.0  # the pool always saves
    start = Start(kind="state", label="test", data=b"")
    t.explorer.pending = {"key": "level_cap_toggle", "verify": "toggle"}
    a = state(emu); b = state(emu)
    t._maybe_furthest(b, start, 0, a)
    t._maybe_pool(b, a)
    assert not (tmp_path / "furthest").exists() and not (tmp_path / "pool").exists()
    t.explorer.pending = None  # put back
    t._maybe_furthest(b, start, 1, a)
    t._maybe_pool(b, a)
    assert (tmp_path / "furthest" / "w0.state").exists() and (tmp_path / "pool" / "3_19").exists()


def tm_team(emu):
    """R47 own-team stretch 5's Machamp (Fighting moves only) with TM26 Earthquake and TM38
    Fire Blast in the TM Case, the case third in the Key Items pocket."""
    emu.set_party([dict(level=64, hp=220, max_hp=220, species=68, moves=(238, 233, 370, 279), pp=(5, 10, 20, 15))])
    lay = HACK.layout
    for k, item in enumerate((365, 366, HACK.item("TM_CASE"))):
        emu.set_bag_item("key_items", item, 1, lay, slot=k)
    for k, item in enumerate((314, 326, 339)):  # TM26, TM38, HM01
        emu.set_bag_item("tm_hm", item, 1, lay, slot=k)


def test_teaches_a_tm_for_coverage_through_the_menus():
    """R47 own-team stretch 5 took Earthquake, Fire Blast and Rock Tomb to the League untaught, a
    Fighting-only Machamp beside a Grass-only Venusaur. It teaches the TM that widens a Pokémon's
    reach the most, off each screen's own cursor: START, BAG, the Key Items pocket, TM CASE, the
    TM (HMs listed first), USE, the Pokémon, YES, and B back out once it knows the move."""
    emu = FakeEmulator()
    emu.set_map(3, 19)
    tm_team(emu)
    ex = Explorer(random.Random(0), catch_prob=0, interact_prob=0, menu_prob=0, game=HACK)
    s = state(emu, HACK)
    assert {k: s.bag[k] for k in ("key_items", "tm_hm")}["tm_hm"][0][0] == 314

    def at(screen, **kw):
        st = state(emu, HACK)
        st.ui_screen = screen
        for k, v in kw.items():
            setattr(st, k, v)
        return ex.next(st).buttons

    assert at("overworld") == ("START",)
    lesson = ex.lesson
    assert lesson["move"] == HACK.tm_move(314)  # Earthquake: Ground hits what Fighting can't
    assert at("start", start_items=(0, 1, 2, 3, 4), start_cursor=0) == ("DOWN",)
    assert at("start", start_items=(0, 1, 2, 3, 4), start_cursor=2) == ("A",)  # BAG
    assert at("bag", bag_pocket=0, bag_row=0) == ("RIGHT",)  # to Key Items
    assert at("bag", bag_pocket=2, bag_row=0) == ("LEFT",)
    assert at("bag", bag_pocket=1, bag_row=0) == ("DOWN",)
    assert at("bag", bag_pocket=1, bag_row=2) == ("A",)  # TM CASE
    assert at("bag_context") == ("A",)
    assert at("tm_list", tm_row=0) == ("DOWN",)  # HM01 comes first
    assert at("tm_list", tm_row=1) == ("A",)  # TM26
    assert at("tm_context") == ("A",)  # USE
    assert at("party_choose", party_cursor=0) == ("A",)
    assert at("replace_yes_no") == ("A",)
    assert at(None) == ("A",)  # its messages
    # Learned it: B back out to the field, and that lesson's over.
    emu.set_party([dict(level=64, hp=220, max_hp=220, species=68, moves=(238, 233, 370, 89), pp=(5, 10, 20, 10))])
    assert at("tm_list", tm_row=1) == ("B",)
    assert at("bag", bag_pocket=1, bag_row=2) == ("B",)
    at("overworld")
    assert ex.lesson is None or ex.lesson["move"] != HACK.tm_move(314)


def test_a_lesson_that_never_takes_is_given_up():
    emu = FakeEmulator()
    emu.set_map(3, 19)
    tm_team(emu)
    ex = Explorer(random.Random(0), catch_prob=0, interact_prob=0, menu_prob=0, game=HACK)
    s = state(emu, HACK)
    s.ui_screen = "overworld"
    ex.next(s)
    first = (ex.lesson["personality"], ex.lesson["item"])
    s.ui_screen = None
    for _ in range(explorer.TEACH_PRESSES + 5):
        ex.next(s)
    assert first in ex.lessons_given_up
    s.ui_screen = "overworld"
    ex.next(s)  # back in the field: the next best TM, not that one again
    assert ex.lesson is None or (ex.lesson["personality"], ex.lesson["item"]) != first


def test_evolution_after_a_battle_gets_only_a():
    """After a battle the evolution scene runs with the battle still on and the battle screen
    gone: the battle's B (for a bag or party screen over it) cancelled a Magikarp's evolution,
    and it rode to Lv37 unevolved."""
    emu = FakeEmulator()
    emu.set_party([dict(level=20, hp=40, max_hp=40, species=129, moves=(150, 0, 0, 0))])
    emu.set_in_battle(True)
    ex = Explorer(random.Random(0), catch_prob=0, game=HACK)
    s = state(emu, HACK)
    s.evolving, s.battle_screen = True, False
    ex.queue.append(explorer.tap(("B",), 30, "fight"))
    assert all(ex.next(s).buttons == ("A",) for _ in range(20))


def test_buys_poke_balls_off_the_shop_menus():
    """Out of Poké Balls with room on the team: BUY, the best ball this mart sells that it can buy
    ten of, how many read off the box, then B out once they're in the bag."""
    emu = FakeEmulator()
    emu.set_map(3, 19)
    emu.set_party([dict(level=64, hp=200, max_hp=200, species=3)])
    emu.set_money(3000)
    ex = Explorer(random.Random(0), catch_prob=0, interact_prob=0, menu_prob=0, game=HACK)
    from firered_ai.navigate import Navigator
    from firered_ai.world import World
    ex.nav = Navigator(World.load(HACK.name), HACK)
    s = state(emu, HACK)
    s.ui_screen = "overworld"
    assert ex._plan_shopping(s)
    great, poke = HACK.item("GREAT_BALL"), HACK.item("POKE_BALL")
    assert ex.shopping["item"] == poke  # 3000: not ten Great Balls (6000)
    ex.shopping["item"], ex.shopping["count"] = great, 5  # say it could

    def at(screen, where="VermilionCity_Mart", **kw):
        st = state(emu, HACK)
        st.ui_screen = screen
        st.map_group, st.map_num = ex.nav.id_by_name[where]
        for k, v in kw.items():
            setattr(st, k, v)
        return ex._shop(st).buttons

    assert at("shop_menu", shop_cursor=1) == ("UP",)
    assert at("shop_menu", shop_cursor=0) == ("A",)  # BUY
    # Vermilion's mart has no Great Balls: Poké Balls it is (first on its list).
    assert at("buy_list", buy_row=2) == ("UP",)
    assert ex.shopping["item"] == poke and ex.shopping["count"] == 10
    assert at("buy_list", buy_row=0) == ("A",)
    assert at("buy_how_many", buy_count=1) == ("UP",)
    assert at("buy_how_many", buy_count=10) == ("A",)
    assert at(None) == ("A",)  # "...and you wanted 10?" YES, "Here you are!"
    emu.set_bag_item("poke_balls", poke, 10, HACK.layout)
    assert at("buy_list", buy_row=0) == ("B",)
    assert at("shop_menu", shop_cursor=0) == ("B",)


def test_buys_what_the_money_covers_when_the_count_wraps():
    """Cinnabar sells no Poké Balls and the A that opens the shop can carry straight to the
    how-many box: Ultra Balls, as many as the money covers. The box wraps from the top back
    to 1 (R47 own-team stretch 7 sat there 4,700 presses): it settles for the top."""
    emu = FakeEmulator()
    emu.set_party([dict(level=64, hp=200, max_hp=200, species=3)])
    emu.set_money(4552)
    ex = Explorer(random.Random(0), catch_prob=0, interact_prob=0, menu_prob=0, game=HACK)
    from firered_ai.navigate import Navigator
    from firered_ai.world import World
    ex.nav = Navigator(World.load(HACK.name), HACK)
    s = state(emu, HACK)
    assert ex._plan_shopping(s)
    ultra, great = HACK.item("ULTRA_BALL"), HACK.item("GREAT_BALL")
    ex.shopping["count"] = 10  # say it believed it could buy ten of something

    def at(screen, **kw):
        st = state(emu, HACK)
        st.ui_screen = screen
        st.map_group, st.map_num = ex.nav.id_by_name["CinnabarIsland_Mart"]
        for k, v in kw.items():
            setattr(st, k, v)
        return ex._shop(st).buttons

    assert at("buy_how_many", buy_row=0, buy_count=1) == ("UP",)
    assert ex.shopping["item"] == ultra and ex.shopping["count"] == 3
    assert at("buy_how_many", buy_row=0, buy_count=3) == ("A",)
    # Had it believed more: up past the top wraps to 1, and the top is taken.
    ex.shopping["count"] = 5
    assert at("buy_how_many", buy_row=0, buy_count=3) == ("UP",)
    assert at("buy_how_many", buy_row=0, buy_count=1) == ("UP",)
    assert ex.shopping["count"] == 3
    assert at("buy_how_many", buy_row=0, buy_count=3) == ("A",)
    # The box for a Great Ball when it wants Ultras: back to the list.
    assert at("buy_how_many", buy_row=1, buy_count=1) == ("B",)


def test_throws_the_best_ball_at_a_pokemon_the_team_lacks():
    """A wild Pokémon of a type the team doesn't have, not far behind it: BAG, the Poké Balls
    pocket, the best ball, USE. One the team has a type of already gets fought."""
    emu = FakeEmulator()
    emu.set_party([dict(level=64, hp=200, max_hp=200, species=3, moves=(76, 0, 0, 0), pp=(10, 0, 0, 0))])
    poke, great = HACK.item("POKE_BALL"), HACK.item("GREAT_BALL")
    emu.set_bag_item("poke_balls", poke, 5, HACK.layout, slot=0)
    emu.set_bag_item("poke_balls", great, 2, HACK.layout, slot=1)
    emu.set_in_battle(True)
    emu.set_enemy_party([dict(level=40, hp=100, max_hp=100, species=130)])  # Gyarados: Water/Flying
    ex = Explorer(random.Random(0), catch_prob=0, game=HACK)

    def at(**kw):
        st = state(emu, HACK)
        for k, v in kw.items():
            setattr(st, k, v)
        return ex.next(st).buttons

    if not ex._reads_battle_menus():
        pytest.skip("no battle menus in this profile")
    assert at(battle_menu="action", battle_cursor=0, ui_screen=None) == ("RIGHT",)
    assert at(battle_menu="action", battle_cursor=1, ui_screen=None) == ("A",)  # BAG
    assert at(ui_screen="bag", bag_pocket=0, bag_row=0) == ("RIGHT",)
    assert at(ui_screen="bag", bag_pocket=2, bag_row=0) == ("DOWN",)  # to the Great Ball
    assert at(ui_screen="bag", bag_pocket=2, bag_row=1) == ("A",)
    assert at(ui_screen="bag_context") == ("A",)  # USE
    emu.set_enemy_party([dict(level=40, hp=100, max_hp=100, species=2)])  # Ivysaur: the team's types
    ex.throws = 0
    assert not ex._wants_catch(state(emu, HACK))
    emu.set_enemy_party([dict(level=20, hp=100, max_hp=100, species=130)])  # far behind the team
    assert not ex._wants_catch(state(emu, HACK))
