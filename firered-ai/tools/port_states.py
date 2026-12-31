"""Move a run's save states to a new build of the same game (a new release).

Save states hold the CPU and RAM, and a new build moves code about, so an old state can
crash on the new ROM. Each state is loaded on the old ROM, saved in-game from the Start
menu, and the save booted on the new ROM; the field after CONTINUE is the new state.
States outside the field (battles, menus, scripts) are left out; a furthest point in a scene
is played on to the game's own save (the Hall of Fame).

usage: port_states.py OLD.gba NEW.gba RUN_DIR OUT_RUN_DIR [--addresses NEW.json]
Writes OUT_RUN_DIR/furthest/*.state (+ .json) and OUT_RUN_DIR/pool/*/*.state, ready for
--continue-from OUT_RUN_DIR."""
import argparse, gzip, json, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from firered_ai.emulator import Emulator, FLASH_BASE, FLASH_SIZE  # noqa: E402
from firered_ai.game import Game  # noqa: E402
from firered_ai.ram import read_state, load_addresses, DEFAULT_ADDRESSES  # noqa: E402
from firered_ai.bootstrap import continue_from_save  # noqa: E402

SAVE_ROW = 4  # POKéDEX, POKéMON, BAG, (player), SAVE


def tap(emu, b, wait=20):
    emu.press((b,), 6)
    emu.press((), wait)


def save_in_game(emu, game, addresses) -> bytes | None:
    emu.clear_flash()
    emu.press((), 60)  # a START pressed right after a load is lost
    for _ in range(6):  # a message or a step under way: B and a moment, until START opens the menu
        s = read_state(emu.read, addresses, game.layout)
        if s.valid and not s.in_battle and s.ui_screen == "overworld":
            tap(emu, "START", 30)
            if read_state(emu.read, addresses, game.layout).ui_screen == "start":
                break
        tap(emu, "B", 40)
    else:
        return None
    for _ in range(10):
        s = read_state(emu.read, addresses, game.layout)
        if s.ui_screen != "start" or s.start_cursor == SAVE_ROW:
            break
        tap(emu, "DOWN" if s.start_cursor < SAVE_ROW else "UP", 16)
    if s.ui_screen != "start" or s.start_cursor != SAVE_ROW:
        return None
    tap(emu, "A", 90)   # "Would you like to save the game?"
    tap(emu, "A", 90)   # YES ("There is already a saved file": the game keeps that in RAM)
    tap(emu, "A", 400)  # YES to overwrite, or past "saved the game"
    tap(emu, "B", 60)
    emu._invalidate()
    data = emu.read(FLASH_BASE, FLASH_SIZE)
    return data if any(b != 0xFF for b in data) else None


def play_to_save(emu, presses: int = 400) -> bytes | None:
    """Past a scene that ends in the game's own save (the Champion's room, then the Hall of
    Fame saves the game): A until the flash holds a save."""
    emu.clear_flash()
    for i in range(presses):
        tap(emu, "A", 26)
        if i % 20 == 0:
            emu._invalidate()
            if any(b != 0xFF for b in emu.read(FLASH_BASE, FLASH_SIZE)):
                emu.press((), 600)  # let the write finish
                emu._invalidate()
                return emu.read(FLASH_BASE, FLASH_SIZE)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old"); ap.add_argument("new"); ap.add_argument("run"); ap.add_argument("out")
    ap.add_argument("--addresses")
    a = ap.parse_args()
    game = Game.load("firered_qol_hard")
    run, out = Path(a.run), Path(a.out)
    jobs = [(f, f.read_bytes(), out / "furthest" / f.name) for f in sorted(run.glob("furthest/w*.state"))]
    jobs += [(f, gzip.decompress(f.read_bytes()), out / "pool" / f.parent.name / f.name)
             for f in sorted(run.glob("pool/*/*.state"))]
    # Pass 1, the old ROM: an in-game save from each state (one emulator per process).
    emu, addr = Emulator(a.old), dict(DEFAULT_ADDRESSES)
    saves = []
    for f, st, dest in jobs:
        emu.load_state(st)
        emu.press((), 2)
        before = read_state(emu.read, addr, game.layout)
        sav = save_in_game(emu, game, addr)
        if sav is None and dest.parent.name == "furthest":
            sav = play_to_save(emu)  # a furthest point is often the League's last scene
        if sav is not None:
            saves.append((f, dest, sav, before.map_id, [m.personality for m in before.party]))
    emu.close()
    # Pass 2 in a process of its own: states saved by a second emulator in one process didn't
    # load anywhere else (they came back on the title screen).
    import pickle, subprocess, tempfile
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".pkl", dir=out, delete=False) as tmp:
        pickle.dump([(str(f), str(dest), sav, map_id, party) for f, dest, sav, map_id, party in saves], tmp)
    subprocess.run([sys.executable, __file__, "--pass2", tmp.name, a.new, "--addresses", a.addresses or "",
                    "--total", str(len(jobs))], check=True)
    Path(tmp.name).unlink()


def pass2(saves_file, new_rom, addresses, total):
    import pickle
    game = Game.load("firered_qol_hard")
    saves = [(Path(f), Path(d), sav, tuple(m), p) for f, d, sav, m, p in pickle.load(open(saves_file, "rb"))]
    emu, addr = Emulator(new_rom), load_addresses(addresses or None)
    ok = 0
    for f, dest, sav, map_id, party in saves:
        emu.boot_with_save(sav)
        if not continue_from_save(emu, game, addr, log=lambda *a: None):
            print(f"{f.name}: CONTINUE failed"); continue
        emu.press((), 30)
        cb2 = game.layout.get("cb2_overworld")
        for _ in range(3):  # the recap's B presses can back out to the title screen: CONTINUE again
            emu._invalidate()
            if cb2 is None or int.from_bytes(emu.read(addr["gMain"] + 4, 4), "little") == cb2 | 1:
                break
            continue_from_save(emu, game, addr, log=lambda *a: None)
            emu.press((), 30)
        else:
            print(f"{f.name}: not in the field after CONTINUE"); continue
        s = read_state(emu.read, addr, game.layout)
        if (s.map_id, [m.personality for m in s.party]) != (map_id, party):
            print(f"{f.name}: not the same after ({game.map_name(*s.map_id)})"); continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        st = emu.save_state()
        dest.write_bytes(gzip.compress(st) if dest.parent.parent.name == "pool" else st)
        if dest.parent.name == "furthest":
            shutil.copyfile(f.with_suffix(".json"), dest.with_suffix(".json"))
            print(f"{f.name}: ok ({game.map_name(*s.map_id)})")
        ok += 1
    print(f"{ok} of {total} states ported ({total - len(saves)} not in the field)")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--pass2":
        ap = argparse.ArgumentParser()
        ap.add_argument("saves"); ap.add_argument("new")
        ap.add_argument("--addresses"); ap.add_argument("--total", type=int)
        b = ap.parse_args(sys.argv[2:])
        pass2(b.saves, b.new, b.addresses, b.total)
    else:
        main()
