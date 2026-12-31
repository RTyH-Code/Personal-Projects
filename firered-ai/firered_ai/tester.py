"""One playtest worker: plays sessions, watches for bugs, records what it finds.

A session starts from a save state or a battery save and runs for a set
number of button presses. Every press goes through the detectors
(firered_ai/detectors.py). The tester keeps a save state every RING_EVERY
presses, the presses since, and a short video, so each finding comes with:

    findings/<kind>-<check>-<n>/
        finding.json   what happened, where, and whether it reproduced
        before.state   a save state from shortly before (mGBA's own state format)
        inputs.json    the presses from before.state to the problem
        screenshot.png the screen when it was found
        clip.gif       the last ~40 seconds of play
        replay command: python replay.py <rom> findings/<that folder>

Findings that can be re-run from before.state are replayed straight away to
check they really happen.
"""

from __future__ import annotations

import gzip
import json
import random
import time
import traceback
import uuid
from collections import deque
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from . import strong_team
from . import checklist, story
from .bootstrap import continue_from_save
from .detectors import Detectors, Finding
from .explorer import LEAGUE_ROOMS, Action, Explorer
from .game import Game
from .ram import DEFAULT_ADDRESSES, MAIN_HELD_KEYS_RAW, read_state
from .world import World

RING_EVERY = 50  # presses between rolling save states
RING_KEEP = 3
HALL_OF_FAME = "PokemonLeague_HallOfFame"
CREDITS_PRESSES = 800  # A every 66 frames: the Hall of Fame and credits take about 20,000 frames
CLIP_EVERY = 2  # record every Nth press
CLIP_FRAMES = 150
MAX_CAPTURES_PER_SIGNATURE = 2
POOL_PER_MAP = 3
WHITEOUT_STEPS = 60  # presses after a loss to wait for the whiteout warp


def new_battle_counts():
    return {"wild": 0, "trainer": 0, "blackouts": 0, "trainer_losses": 0, "lost_no_blackout": 0}


@dataclass
class Start:
    kind: str  # state, sav, pool
    label: str
    data: bytes


LEGEND_GAP = 1500
TOWER_GAP = 500  # --tower-assist: presses after a climb before the next
TOWER_STEPS = 20000  # ... and the most a climb may take before it's given up
AREA_PRESSES = 3000  # --area-assist: presses of exploring an area before the next warp  # presses after a legend warp before the next (time to meet and battle it)


@dataclass
class Stats:
    """What happened, for coverage and difficulty numbers."""

    steps: int = 0
    sessions: int = 0
    maps: dict = field(default_factory=dict)  # map name -> steps spent there
    trainers_beaten: dict = field(default_factory=dict)  # trainer id -> times
    species_seen: set = field(default_factory=set)
    species_owned: set = field(default_factory=set)
    battles: dict = field(default_factory=dict)  # map name -> {"wild": n, "trainer": n, "blackouts": n, "trainer_losses": n}
    blackouts: list = field(default_factory=list)  # {map, trainer, party levels}
    starts: dict = field(default_factory=dict)  # start label -> sessions
    session_ends: list = field(default_factory=list)  # {badges, map, top_level, champion, objective} as each session ended
    story_stalls: dict = field(default_factory=dict)  # story objective -> times it was put aside, not getting done
    notes: list = field(default_factory=list)  # team changes the explorer made (rebuilds)
    checklist: dict = field(default_factory=dict)  # checklist key -> {"pass": n, "fail": n, "unreached": n}
    strong_team_swaps: int = 0  # times the --strong-team party was swapped in
    money_topped_up: int = 0  # money added by --money-floor, in all
    post_game_assists: int = 0  # times the Pokédex fill or a Sevii step was done for the playtester
    league_assists: int = 0  # times --league-assist swapped its party in for a League room
    legend_warps: dict = field(default_factory=dict)  # --legend-assist: legend -> warps beside it
    legend_catches: dict = field(default_factory=dict)  # legend -> "caught", "gone", "back" or "not caught"
    area_warps: list = field(default_factory=list)  # --area-assist: the areas warped to, in order
    tower_climbs: list = field(default_factory=list)  # --tower-assist: {mode, floors won, result, prize...}

    def to_json(self):
        d = asdict(self)
        d["species_seen"] = sorted(self.species_seen)
        d["species_owned"] = sorted(self.species_owned)
        return d


def progress_rank(s, game=None) -> str:
    """How far into the game a state is, as text that sorts in that order: the Hall of Fame,
    badges, story objectives done, the strongest Pokémon's level, Pokédex size."""
    top = max((m.level for m in s.party if not m.is_egg), default=0)
    done = story.progress(s, game)[0] if game is not None and s.flags else int(s.has_pokemon) + int(s.has_pokedex)
    return (f"{int(s.champion)}{s.badge_count}{min(done, 99):02d}"
            f"{min(top, 100):03d}{min(s.dex_owned, 999):03d}")


def pool_rank(path) -> str:
    """The progress rank in a pool file's name; "" (least advanced) for older unranked files."""
    head = Path(path).name.split("_")[0]
    return head if head.isdigit() and len(head) == 10 else ""


SB2_TEXT_SPEED = 0x14  # SaveBlock2: optionsTextSpeed is the low 3 bits (0 SLOW, 1 MID, 2 FAST)
TEXT_SPEED_FAST = 2


def fast_text(emu, addresses) -> None:
    """Play with FAST text, as a tester would. The presses are timed for it: on SLOW text a
    settings menu or the Cut prompt is still printing when the next press comes, and the check
    reports a feature that works as broken (worker 2 of the R47 Normal playthrough)."""
    if getattr(emu, "env", None) is None:  # the tests' stand-in emulators
        return
    sb2 = int.from_bytes(emu.read(addresses["gSaveBlock2Ptr"], 4), "little")
    if not 0x02000000 <= sb2 < 0x02040000:
        return
    b = emu.read(sb2 + SB2_TEXT_SPEED, 1)[0]
    if b & 7 != TEXT_SPEED_FAST:
        emu.env.data.memory.assign(sb2 + SB2_TEXT_SPEED, "|u1", (b & ~7) | TEXT_SPEED_FAST)
        emu._invalidate()


def screen_hash(screen: np.ndarray) -> int:
    return hash(screen[::4, ::4].tobytes())


class Tester:
    __test__ = False  # not a pytest test class
    def __init__(self, emu, game: Game, out: Path, worker: int = 0, seed: int | None = None,
                 addresses=DEFAULT_ADDRESSES, log=print, stop=None, world=None, strong_team: bytes | None = None,
                 money_floor: int = 0, league_assist: bytes | None = None, post_game_assist: bool = False,
                 legend_assist: bool = False, area_assist: bool = False, tower_assist: bool = False):
        self.emu = emu
        self.league_assist = league_assist  # --league-assist: a party for the League's rooms until Champion
        self.post_game_assist = post_game_assist  # --post-game-assist: continuity runs' post-game steps
        self.legend_assist = legend_assist  # --legend-assist: warp beside each legend still to meet
        self.legend_tries: dict = {}
        self.legend_next = 0  # step count (over sessions) before the next warp
        self.legend_pending = None  # (warp target, Master Balls before, step, phase) while its battle plays out
        self.legend_returned: dict = {}  # birds seen back after a battle without a catch
        self.area_assist = area_assist  # --area-assist: warp into each area no playthrough had entered
        self.area_done: set = set()
        self.tower_assist = tower_assist  # --tower-assist: climb the Trainer Tower in each challenge
        self.tower = None  # the climb under way: mode, floor fought, steps idle, bag before...
        self.tower_modes_done = 0
        self.tower_next = 0
        self.steps_total = 0
        self.money_floor = money_floor  # --money-floor: with eight badges, money under it is topped up
        self.strong_team = strong_team  # a party to swap in once the starter is received (--strong-team)
        self.game = game
        self.out = Path(out)
        self.worker = worker
        self.rng = random.Random(seed)
        self.addresses = dict(addresses or {})
        if "s_lock_field_controls" in (game.layout or {}):  # warp() re-loads a map that comes up locked
            self.addresses.setdefault("s_lock_field_controls", game.layout["s_lock_field_controls"])
        self.log = log or (lambda *_: None)
        self.stop = stop  # a multiprocessing.Event, or None
        self.map_visits: dict = {}
        self.explorer = Explorer(self.rng, self.map_visits, game=game, world=world or World.load(game.name))
        self.stats = Stats()
        self.captures: dict[str, int] = {}
        self.pool = self.out / "pool"
        self.best_progress = None  # how far this worker has got, for "How far it got" in the report

    # --- plumbing ---------------------------------------------------------------

    def _assist(self, s) -> bool:
        """--league-assist: swap the assist party in for the League's rooms (topped up between
        fights) until the Champion is beaten, then put the player's own back. The player's party is
        kept on disk, so a session that starts mid-League can still give it back."""
        if self.tower is not None:
            return False  # a Trainer Tower climb with the assist party (--tower-assist): it's given back after
        here = self.game.map_name(*s.map_id)
        mine = self.out / f"own-party-w{self.worker}.bin"
        assisted = bool(s.party) and min(m.level for m in s.party) >= 100
        if here == HALL_OF_FAME:
            return False
        if here in LEAGUE_ROOMS and not s.champion:
            if not assisted:
                base = self.addresses["gPlayerParty"]
                n = self.emu.read(self.addresses["gPlayerPartyCount"], 1)[0]
                mine.write_bytes(self.emu.read(base, 100 * n))
                strong_team.inject(self.emu, self.addresses, self.league_assist)
                self.stats.league_assists += 1
                return True
            if strong_team.worn(s):
                strong_team.inject(self.emu, self.addresses, self.league_assist)
                return True
            return False
        if assisted and mine.exists():
            strong_team.inject(self.emu, self.addresses, mine.read_bytes())
            return True
        return False

    def _legend_back(self, s, t):
        """A bird's battle ended without a catch: knocked out, run from or a black-out, it must
        be there again on returning (R50; the original removed it for good after a knockout).
        Then the Master Ball battle that catches it."""
        name = t[0]
        if strong_team.legend_gone(self.game, s, name):
            self.stats.legend_catches[name] = "gone after its battle"
            self.explorer._event("legend_returns", "fail", f"{name}'s flag says it's gone for good after a battle without a catch")
            return s
        strong_team.warp(self.emu, self.addresses, *t[1:])
        self.emu.press((), 240)
        master = self.game.item("MASTER_BALL")
        s = self.read()
        strong_team.give_item(self.emu, self.addresses, self.game, "poke_balls", master, s.item_count(master) + 1)
        self.explorer.legend_catch = strong_team.legend_species(self.game, name)
        strong_team.talk_to_legend(self.emu, name, t[3], t[4])
        s = self.read()
        foe = s.enemy.species if s.enemy else None
        if s.in_battle and (s.trainer_battle or (foe is not None and foe != strong_team.legend_species(self.game, name))):
            self.explorer.legend_catch = None  # a trainer or a wild Pokemon on landing: try again later
            self.legend_pending = (t, s.item_count(master), self.steps_total, "ko")
            return s
        if s.in_battle:
            self.legend_returned[name] = True
            self.stats.legend_catches[name] = "back after its battle"
            self.explorer._event("legend_returns", "pass", f"{name} was back after a battle without a catch")
            self.legend_pending = (t, s.item_count(master), self.steps_total, "catch")
        else:
            self.explorer.legend_catch = None
            self.stats.legend_catches[name] = "not back"
            self.explorer._event("legend_returns", "fail", f"{name} wasn't there after a battle without a catch")
        return s

    def _legend_after_battle(self, s):
        """The legend's battle is over: was the Master Ball thrown and did it set the flag that
        keeps the legend away? Then warp back beside it: talking there must start no battle."""
        t, balls, _at, phase = self.legend_pending
        self.legend_pending, self.explorer.legend_catch = None, None
        name = t[0]
        if phase == "ko":
            return self._legend_back(s, t)
        thrown = s.item_count(self.game.item("MASTER_BALL")) < balls
        if not (thrown and strong_team.legend_gone(self.game, s, name)):
            self.stats.legend_catches[name] = "not caught"
            self.explorer._event("legend_catch", "fail", f"{name}: " + (
                "the Master Ball was thrown but the caught flag isn't set" if thrown else
                "the battle ended without the Master Ball thrown"))
            return s
        self.stats.legend_catches[name] = "caught"
        self.explorer._event("legend_catch", "pass", f"{name} caught with a Master Ball")
        strong_team.warp(self.emu, self.addresses, *t[1:])
        self.emu.press((), 240)
        strong_team.talk_to_legend(self.emu, name, t[3], t[4])
        s = self.read()
        if s.in_battle and s.trainer_battle:
            return s  # a trainer saw the landing spot: nothing to tell about the legend
        foe = s.enemy.species if s.enemy else None
        if s.in_battle and foe is not None and foe != strong_team.legend_species(self.game, name):
            return s  # a wild Pokemon's encounter on landing, not the legend
        if s.in_battle:
            self.stats.legend_catches[name] = "back"
            self.explorer._event("legend_caught_gone", "fail", f"{name} battled again after being caught")
        else:
            self.stats.legend_catches[name] = "gone"
            self.explorer._event("legend_caught_gone", "pass", f"{name} wasn't there after being caught")
        return s

    def _bag_total(self, s) -> int:
        return sum(q for pocket in s.bag.values() for _it, q in pocket)

    def _tower_end(self, result: str, **more) -> None:
        t = self.tower
        self.stats.tower_climbs.append({"mode": strong_team.TOWER_MODES[t["mode"]], "floors_won": t["won"],
                                        "result": result, "assist_party": bool(self.league_assist),
                                        "top_ups": t.get("top_ups", 0), **more})
        self.log(f"[{self.worker}] Trainer Tower {strong_team.TOWER_MODES[t['mode']]}: {result} "
                 f"({t['won']} floors won)")
        self.tower = None
        self.tower_next = self.steps_total + TOWER_GAP
        self.explorer.new_session()

    def _tower_step(self, s) -> bool:
        """--tower-assist, called with the field idle. Start a challenge, then on each floor land
        beside its battle trigger (the battle code fights), take the stairs once it's won, and on
        the Roof talk to the Owner and ride the elevator down. Each move is made at once, so the
        explorer never walks in between (it took the stairs back down). True if it moved."""
        if self.tower is None:
            mode = self.tower_modes_done
            self.tower_modes_done += 1
            rec = strong_team.tower_record(self.emu, self.addresses, mode)
            if self.league_assist:
                # The own team, scaled to Lv. 50, lost on floors 3 and 4 to the tower's builds (R51
                # smoke run): the League's assist party climbs instead (logged), and the player's own
                # comes back after through --league-assist's swap back.
                assisted = bool(s.party) and min(m.level for m in s.party) >= 100
                if not assisted:
                    base = self.addresses["gPlayerParty"]
                    n = self.emu.read(self.addresses["gPlayerPartyCount"], 1)[0]
                    (self.out / f"own-party-w{self.worker}.bin").write_bytes(self.emu.read(base, 100 * n))
                strong_team.inject(self.emu, self.addresses, self.league_assist)
                self.stats.league_assists += 1
            strong_team.tower_start(self.emu, self.addresses, self.game, mode)
            self.tower = {"mode": mode, "won": 0, "start": self.steps_total,
                          "best_before": rec["best"], "floors_before": rec["floors"]}
            s = self.read()
            if self.game.map_name(*s.map_id) == "TrainerTower_1F":
                self.explorer._event("tower_start", "pass", f"{strong_team.TOWER_MODES[mode]} challenge started")
                return self._tower_arrive(s) or True
            self.explorer._event("tower_start", "fail", f"the {strong_team.TOWER_MODES[mode]} challenge didn't "
                                 f"start or 1F wasn't reached (at {self.game.map_name(*s.map_id)})")
            self._tower_end("didn't start")
            return True
        name = self.game.map_name(*s.map_id)
        if self.steps_total - self.tower["start"] > TOWER_STEPS:
            self._tower_end("gave up (too long)", map=name)
            return False
        # A floor's battle is over and the field is idle. A knockout floor's next battle, or the
        # walk back to the lobby after a loss, starts within a moment: wait for it.
        for _ in range(3):
            self.emu.press((), 60)
            s = self.read()
            if s.in_battle or getattr(s, "field_locked", False) or s.ui_screen != "overworld":
                return True
        name = self.game.map_name(*s.map_id)
        if name == "TrainerTower_Lobby":
            self._tower_end(f"lost on floor {self.tower['won'] + 1}")
            return False
        if not name.startswith("TrainerTower_") or name in ("TrainerTower_Elevator", "TrainerTower_Roof"):
            self._tower_end(f"left the tower ({name})")
            return False
        self.tower["won"] += 1
        self.explorer._event("tower_floor", "pass", f"{name} won")
        if self.league_assist and strong_team.worn(s):
            # The tower doesn't heal between floors, and even the assist party lost by floor 5 in
            # each challenge (R51 smoke run): topped up (logged) so the Roof is reached and tested.
            strong_team.inject(self.emu, self.addresses, self.league_assist)
            self.tower["top_ups"] = self.tower.get("top_ups", 0) + 1
        strong_team.tower_stairs(self.emu, self.addresses, s.map_id)
        s = self.read()
        if self.game.map_name(*s.map_id) == name:
            self.explorer._event("tower_floor", "fail", f"{name}: its stairs up didn't lead anywhere")
            self._tower_end(f"stuck on {name}")
            return True
        return self._tower_arrive(s) or True

    def _tower_arrive(self, s) -> bool:
        """Just up the stairs: start the floor's battle, or on the Roof finish the climb."""
        t = self.tower
        name = self.game.map_name(*s.map_id)
        if name == "TrainerTower_Roof":
            before = self._bag_total(s)
            strong_team.tower_owner(self.emu, self.addresses, s.map_id)
            s = self.read()
            gained = self._bag_total(s) - before
            rec = strong_team.tower_record(self.emu, self.addresses, t["mode"])
            self.explorer._event("tower_clear", "pass", f"reached the Owner after {t['won']} floors")
            self.explorer._event("tower_prize", "pass" if gained >= 1 else "fail",
                                 f"the Owner's prize: {gained} item(s) added to the bag")
            first = t["best_before"] == 0 or t["floors_before"] == 0
            if gained >= 2:
                self.explorer._event("tower_record", "pass", f"record-time bonus: {gained} items in all")
            elif first:
                self.explorer._event("tower_record", "fail", "a first clear is a record, but no bonus came "
                                     f"({gained} item(s) from the Owner)")
            strong_team.tower_elevator(self.emu, self.addresses, self.game)
            s = self.read()
            down = self.game.map_name(*s.map_id) == "TrainerTower_Lobby"
            self.explorer._event("tower_elevator", "pass" if down else "fail",
                                 "the Roof's elevator took the player to the lobby" if down else
                                 f"the elevator from the Roof ended at {self.game.map_name(*s.map_id)}")
            self._tower_end("cleared", items=gained, best_before=t["best_before"], best_after=rec["best"])
            return True
        strong_team.tower_trigger(self.emu, self.addresses, s.map_id)
        s = self.read()
        if not s.in_battle:
            self.explorer._event("tower_floor", "fail", f"{name}: no battle after walking onto its trigger")
            self._tower_end(f"no battle on {name}")
        return True

    def read(self):
        return read_state(self.emu.read, self.addresses, self.game.layout)

    def do(self, a: Action):
        """Press, and return gMain.heldKeysRaw read while the buttons were down."""
        held = None
        if a.buttons:
            self.emu.press(a.buttons, a.hold)
            held = int.from_bytes(self.emu.read(self.addresses["gMain"] + MAIN_HELD_KEYS_RAW, 2), "little")
        elif a.hold:
            self.emu.press((), a.hold)
        if a.wait:
            self.emu.press((), a.wait)
        return held

    def load(self, start: Start) -> bool:
        if start.kind == "sav":
            self.emu.boot_with_save(start.data)
            ok = continue_from_save(self.emu, self.game, self.addresses, log=None)
            if ok:
                fast_text(self.emu, self.addresses)
            return ok
        self.emu.load_state(start.data)
        fast_text(self.emu, self.addresses)
        return self.playable(self.read())

    @staticmethod
    def playable(s) -> bool:
        """A loaded state is in the game: the overworld, a battle or a menu. One saved on the title
        screen or its intro (by an older session) isn't: pressing on from there starts a new game,
        and the half-set-up save blocks read as a corrupt party, bag and map."""
        return s.in_field or s.in_battle or s.ui_screen is not None

    def _through_credits(self) -> bool:
        """The Hall of Fame saves the game, the credits roll, and the game starts again at the
        title: CONTINUE, as a player would (back in Pallet Town). Done here and now, because the
        save is on the flash chip, which save states don't keep: a state saved in the Hall of
        Fame and loaded by another session has no save to continue (it starts a new game).
        The flash is blanked first: an older session's save with a higher save counter would win
        over the Hall of Fame's, and CONTINUE would load it (a Mt. Ember save after the round 2
        Champion, in stretch 11 of the R47 Normal playthrough, read as bag corruption)."""
        if hasattr(self.emu, "clear_flash"):
            self.emu.clear_flash()
        for _ in range(CREDITS_PRESSES):
            self.emu.press(("A",), 6)
            self.emu.press((), 60)
            s = self.read()
            if not s.valid or s.map_id == (0, 0):  # reset: the save blocks are cleared
                break
        else:
            return False
        # The game reads the save again for the main menu, so the map it names is the Hall of
        # Fame's until CONTINUE takes the player on (or the recap shows somewhere else).
        for i in range(120):
            self.emu.press(("START",) if i % 2 == 0 else ("A",), 6)
            self.emu.press((), 90)
            s = self.read()
            if s.valid and s.map_id not in ((0, 0),) and self.game.map_name(*s.map_id) != HALL_OF_FAME:
                break
        else:
            return False
        for _ in range(25):  # "Previously on your quest...": its scenes name other maps
            self.emu.press(("B",), 6)
            self.emu.press((), 40)
        s = self.read()
        if not s.valid or not s.champion or self.game.map_name(*s.map_id) == HALL_OF_FAME:
            return False
        fast_text(self.emu, self.addresses)
        return True

    # --- a session ----------------------------------------------------------------

    def session(self, start: Start, steps: int) -> list[Finding]:
        if not self.load(start):
            self.log(f"[{self.worker}] couldn't load {start.label}")
            return []
        self.stats.sessions += 1
        self.stats.starts[start.label] = self.stats.starts.get(start.label, 0) + 1
        if self.tower is not None:  # a climb the last session didn't finish: that save is gone
            self._tower_end("session ended mid-climb")
            self.tower_modes_done -= 1  # that challenge gets another climb
        det = Detectors(self.game)
        ring: deque = deque(maxlen=RING_KEEP)  # (step, state, index into actions)
        actions: list = []
        clip: deque = deque(maxlen=CLIP_FRAMES)
        found: list[Finding] = []
        s = self.read()
        prev = s
        self._battle = None
        self._lost = None
        self.steady_flags = None  # a new start: its trainers aren't beaten in this session
        self.explorer.new_session()
        for step in range(steps):
            if self.stop is not None and self.stop.is_set():
                break
            if step % RING_EVERY == 0:
                ring.append((step, self.emu.save_state(), len(actions)))
                if len(ring) == RING_KEEP:  # drop presses older than the oldest kept state
                    cut = ring[0][2]
                    if cut:
                        actions = actions[cut:]
                        ring = deque(((st, data, i - cut) for st, data, i in ring), maxlen=RING_KEEP)
            a = self.explorer.next(s)
            actions.append(a)
            try:
                held = self.do(a)
            except Exception as e:  # the emulator itself failed
                found.append(Finding("crash", "emulator", "The emulator raised an error", repr(e), step=step,
                                     fatal=True, reproducible=False, extra={"traceback": traceback.format_exc()}))
                break
            s = self.read()
            if s.valid and self.game.map_name(*s.map_id) == HALL_OF_FAME:
                if not self._through_credits():
                    self.log(f"[{self.worker}] couldn't continue after the Hall of Fame")
                    break
                s = self.read()
                if self.league_assist and self._assist(s):  # the player's own party back before any save
                    s = self.read()
                det = Detectors(self.game)  # a fresh load: not corruption
                prev = s
                self.explorer.new_session()
            if self.strong_team and (strong_team.wanted(s, self.game)
                                     or (step % 20 == 0 and strong_team.worn(s))):
                strong_team.inject(self.emu, self.addresses, self.strong_team)
                s = self.read()
                det = Detectors(self.game)  # the party changed on purpose: don't call it corruption
                prev = s
                self.stats.strong_team_swaps += 1
            if self.strong_team and step % 20 == 0:
                strong_team.keep_repel(self.emu, self.addresses, self.game, s)
            if self.league_assist and s.valid and not s.in_battle and step % 5 == 0:
                if self._assist(s):
                    s = self.read()
                    det = Detectors(self.game)  # the party changed on purpose
                    prev = s
            if (self.money_floor and step % 50 == 0 and s.valid and not s.in_battle and s.badge_count >= 8
                    and s.money < self.money_floor):
                # A stand-in for trainer money (--money-floor): the League's healing items, restocked
                # after every blackout, were more than an own-team run ever earned.
                strong_team.set_money(self.emu, self.addresses, self.game, self.money_floor)
                self.stats.money_topped_up += self.money_floor - s.money
                s = self.read()
                prev = s
            if (self.strong_team or self.post_game_assist) and step % 20 == 0:
                # Post-game steps the playtester can't do (continuity runs, --post-game-assist):
                # 60 caught for the National Pokédex, and the Sevii steps in assist_story.
                if (strong_team.fill_dex(self.emu, self.addresses, self.game, s)
                        | strong_team.assist_story(self.emu, self.addresses, self.game, s)):
                    self.stats.post_game_assists += 1
                    s = self.read()
                    det = Detectors(self.game)  # the Pokédex changed on purpose
                    prev = s
            self.steps_total += 1
            if (self.legend_pending is not None and not s.in_battle and s.ui_screen == "overworld"
                    and not getattr(s, "field_locked", False)):
                s = self._legend_after_battle(s)
                det = Detectors(self.game)
                prev = s
            if (self.legend_assist and step % 25 == 0 and self.steps_total >= self.legend_next
                    and s.ui_screen == "overworld" and not getattr(s, "field_locked", False)):
                # Legends the bot doesn't route to (--legend-assist): land beside one, then the
                # checklist's own step talks to it and the battle code fights or catches it.
                t = strong_team.legend_target(self.game, self.explorer.nav.world, s, self.legend_tries)
                if t is not None and self.game.map_name(*s.map_id) != self.game.map_name(t[1], t[2]):
                    strong_team.warp(self.emu, self.addresses, *t[1:])
                    self.emu.press((), 240)
                    self.legend_tries[t[0]] = self.legend_tries.get(t[0], 0) + 1
                    self.stats.legend_warps[t[0]] = self.legend_tries[t[0]]
                    self.legend_next = self.steps_total + LEGEND_GAP
                    self.explorer.new_session()
                    # A Master Ball to catch it with (logged): the catch is what's tested, not the throw.
                    master = self.game.item("MASTER_BALL")
                    s = self.read()
                    # A bird is first fought without a catch: it must be back afterwards (R50).
                    phase = "ko" if t[0] in strong_team.BIRDS and not self.legend_returned.get(t[0]) else "catch"
                    if phase == "catch":
                        strong_team.give_item(self.emu, self.addresses, self.game, "poke_balls", master,
                                              s.item_count(master) + 1)
                        self.explorer.legend_catch = strong_team.legend_species(self.game, t[0])
                    strong_team.talk_to_legend(self.emu, t[0], t[3], t[4])
                    s = self.read()
                    key = "mewtwo" if t[0] == "MEWTWO" else f"legend_{t[0].lower()}"
                    if s.in_battle and getattr(s, "trainer_battle", False):
                        # A trainer saw the landing spot (Five Island's Memorial Pillar, R49 own-team
                        # stretch 9): that battle isn't the legend's. The try doesn't count.
                        self.legend_tries[t[0]] -= 1
                        self.legend_next = self.steps_total + LEGEND_GAP // 5
                    elif s.in_battle:
                        self.explorer._event(key, "pass", "talked to after a warp beside it (--legend-assist)")
                        self.legend_pending = (t, s.item_count(master), self.steps_total, phase)
                    elif self.legend_tries[t[0]] >= strong_team.LEGEND_WARP_TRIES:
                        self.explorer._event(key, "fail", f"no battle after {self.legend_tries[t[0]]} warps beside "
                                                          f"it, facing it and pressing A (--legend-assist)")
                    det = Detectors(self.game)  # a map change without a walk
                    prev = s
            if (self.tower_assist and self.legend_pending is None and s.valid and not s.in_battle
                    and s.ui_screen == "overworld" and not getattr(s, "field_locked", False)
                    and (self.tower is not None or (step % 25 == 0 and self.steps_total >= self.tower_next
                                                    and self.tower_modes_done < len(strong_team.TOWER_MODES)
                                                    and s.flag(self.game.flags["SYS_GAME_CLEAR"])
                                                    and not (self.legend_assist and strong_team.legend_target(
                                                        self.game, self.explorer.nav.world, s, self.legend_tries))))):
                moved = self._tower_step(s)
                if moved:
                    s = self.read()
                    det = Detectors(self.game)  # a map change without a walk
                    prev = s
            if (self.area_assist and self.tower is None and step % 25 == 0 and self.steps_total >= self.legend_next
                    and self.legend_pending is None and s.ui_screen == "overworld"
                    and not getattr(s, "field_locked", False)
                    and not (self.legend_assist and strong_team.legend_target(
                        self.game, self.explorer.nav.world, s, self.legend_tries))):
                # Areas no playthrough had entered: land inside and explore for a while.
                area = strong_team.area_target(self.game, s, self.area_done)
                if area is not None:
                    strong_team.warp(self.emu, self.addresses, *area[1:])
                    self.emu.press((), 240)
                    self.area_done.add(area[0])
                    self.stats.area_warps.append(area[0])
                    self.legend_next = self.steps_total + AREA_PRESSES
                    self.explorer.new_session()
                    self.explorer.area_until = self.explorer.t + AREA_PRESSES
                    s = self.read()
                    det = Detectors(self.game)
                    prev = s
            screen = self.emu.screen()
            if step % CLIP_EVERY == 0:
                clip.append(screen[::2, ::2].copy())
            new = det.check(s, a.buttons, screen_hash(screen), held, step, last_was_move=a.tag == "move")
            new += self._checklist_events(s, step)
            self._account(prev, s)
            self._maybe_pool(s, prev)
            self._maybe_furthest(s, start, step, prev)
            prev = s
            for f in new:
                f.extra.setdefault("start", start.label)
                self._capture(f, ring, actions, screen, clip, step)
                found.append(f)
            if any(f.fatal for f in new):
                break
        self.stats.steps += step + 1 if steps else 0
        if s.valid:
            o = self.explorer.current_objective(s)
            self.stats.session_ends.append({
                "badges": s.badge_count, "champion": s.champion, "map": self.game.map_name(*s.map_id),
                "top_level": max((m.level for m in s.party if not m.is_egg), default=0),
                "objective": o.key if o else None,
                "story_done": story.progress(s, self.game)[0] if s.flags else 0})
        self.stats.story_stalls = dict(self.explorer.story_stalls)
        return found

    def _checklist_events(self, s, step) -> list:
        """What the explorer's checklist saw: counts for the report, and a finding for each
        hack feature that didn't work."""
        out = []
        for n in self.explorer.notes:
            self.stats.notes.append(n)
            if self.log:
                self.log(f"[{self.worker}] {n}")
        self.explorer.notes.clear()
        for ev in self.explorer.events:
            c = self.stats.checklist.setdefault(ev["key"], {"pass": 0, "fail": 0, "unreached": 0})
            c[ev["result"]] += 1
            if ev["result"] == "fail":
                title = checklist.ALL_TITLES.get(ev["key"], ev["key"])
                out.append(Finding("feature", "checklist", f"Didn't work: {title}",
                                   ev["detail"] + " It may be a bug in the hack, or presses the playtester got wrong:"
                                   " the clip shows which.",
                                   map=self.game.map_name(*s.map_id) if s.valid else "", step=step,
                                   reproducible=False, extra={"check": ev["key"]}))
        self.explorer.events.clear()
        return out

    # --- coverage, difficulty and the start-point pool ---------------------------------

    def _account(self, p, s) -> None:
        if not s.valid:
            return
        g = self.game
        name = g.map_name(*s.map_id)
        st = self.stats
        st.maps[name] = st.maps.get(name, 0) + 1
        self.map_visits[s.map_id] = self.map_visits.get(s.map_id, 0) + (0 if p.valid and p.map_id == s.map_id else 1)
        st.species_seen |= set(s.seen)
        st.species_owned |= set(s.owned)
        if not p.valid:
            return
        # Trainers beaten: their flags turned on. Compared between steady reads (two in a row
        # that agree), so a read garbled by the battle start's save-block copy doesn't count.
        start = g.trainer_flags_start
        if p.flags and s.flags == p.flags:
            seen = getattr(self, "steady_flags", None)
            if seen is not None and seen != s.flags:
                for t in g.fightable_trainers:
                    f = start + t
                    if s.flag(f) and not (f // 8 < len(seen) and seen[f // 8] >> (f % 8) & 1):
                        st.trainers_beaten[str(t)] = st.trainers_beaten.get(str(t), 0) + 1
            self.steady_flags = s.flags
        b = st.battles.setdefault(name, new_battle_counts())
        self._check_whiteout(s)
        if s.in_battle and not p.in_battle:
            b["trainer" if s.trainer_battle else "wild"] += 1
            self._battle = {"map": name, "trainer": s.trainer_battle,
                            "levels": [m.level for m in s.party if not m.is_egg]}
        if p.in_battle and not s.in_battle and self._battle:
            info, self._battle = self._battle, None
            if p.all_fainted:
                # Lost. It's a blackout only if the game then whites out: it warps the
                # player away and heals the party. Some battles can be lost without that
                # (the first rival battle in Oak's lab).
                self._lost = {**info, "map_id": s.map_id, "steps": 0, "badges": s.badge_count}

    def _check_whiteout(self, s) -> None:
        lost = self._lost
        if lost is None or s.in_battle:
            return
        lost["steps"] += 1
        live = [m for m in s.party if not m.is_egg]
        whited_out = s.map_id != lost["map_id"] and live and all(m.hp == m.max_hp for m in live)
        # A whiteout warps you away before you take a step. Walking off first means the game
        # let you carry on (the first rival battle in Oak's lab heals you and you walk out).
        walked = False
        if s.valid and s.map_id == lost["map_id"]:
            lost.setdefault("pos", (s.x, s.y))
            walked = (s.x, s.y) != lost["pos"]
        if not whited_out and not walked and lost["steps"] < WHITEOUT_STEPS:
            return
        self._lost = None
        b = self.stats.battles.setdefault(lost["map"], new_battle_counts())
        if whited_out and not walked:
            b["blackouts"] += 1
            if lost["trainer"]:
                b["trainer_losses"] += 1
            self.stats.blackouts.append({"map": lost["map"], "trainer_battle": lost["trainer"],
                                         "party_levels": lost["levels"], "badges": lost["badges"]})
        else:
            b["lost_no_blackout"] += 1

    def _keepable(self, s, prev) -> bool:
        """A save state worth keeping: steady reads, in the field, and no setting half switched.

        The title screen loads the save into RAM, so on it (and on the intro it falls back to) the
        reads are steady and show the saved map: a state kept there starts at the intro."""
        mid = getattr(self.explorer, "mid_setting", None)
        return self._steady(s, prev) and s.in_field and not (mid is not None and mid())

    @staticmethod
    def _steady(s, prev) -> bool:
        """Two reads in a row agree on the map and the flags: a read in the middle of the battle
        start's save-block copy comes back garbled (another map, hundreds of flags and badges
        flipped) and is never one to rank a save state by."""
        return (prev is not None and s.valid and prev.valid and s.map_id == prev.map_id
                and bool(s.flags) and s.flags == prev.flags)

    def _maybe_furthest(self, s, start: Start, step: int, prev) -> None:
        """Keep a save state of the furthest point this worker has reached.

        "Furthest" is the Hall of Fame first, then badges, then story objectives, then the strongest
        Pokémon's level, then Pokédex size. Kept in furthest/w<n>.state, so a
        person can load it in mGBA and later runs can carry on from it.
        """
        if not self._keepable(s, prev):
            return
        if not s.valid or s.in_battle or s.all_fainted or not s.party or s.map_id not in self.game.maps:
            return
        if self.game.map_name(*s.map_id) == HALL_OF_FAME:  # no save to continue from: _through_credits
            return
        top = max((m.level for m in s.party if not m.is_egg), default=0)
        done = story.progress(s, self.game)[0] if s.flags else 0
        key = (s.champion, s.badge_count, done, top, s.dex_owned)
        if self.best_progress is not None and key <= self.best_progress:
            return
        self.best_progress = key
        d = self.out / "furthest"
        d.mkdir(parents=True, exist_ok=True)
        info = {
            "worker": self.worker, "champion": s.champion, "badges": s.badge_count, "top_level": top,
            "dex_owned": s.dex_owned, "map": self.game.map_name(*s.map_id), "story_done": done,
            "party": [f"{self.game.species_name(m.species).replace('_', ' ').title()} Lv{m.level}"
                      for m in s.party if not m.is_egg],
            "start": start.label, "presses": self.stats.steps + step, "time": time.time(),
        }
        tmp = d / f"w{self.worker}.tmp"
        tmp.write_bytes(self.emu.save_state())  # raw, so mGBA can load it directly
        tmp.replace(d / f"w{self.worker}.state")
        (d / f"w{self.worker}.json").write_text(json.dumps(info, indent=1))

    def _maybe_pool(self, s, prev) -> None:
        """Keep the most advanced few save states per map, so later sessions start all over the game.

        A state in a map's pool is replaced when a worker is on that map further
        into the game (see progress_rank), so the pool moves forward as the
        playtester progresses instead of keeping the first states it saw.
        """
        if not self._keepable(s, prev):
            return
        if not s.valid or s.in_battle or s.all_fainted or s.map_id not in self.game.maps:
            return
        if self.game.map_name(*s.map_id) == HALL_OF_FAME:  # no save to continue from: _through_credits
            return
        if self.rng.random() > 0.02:  # not on the first step in: let the map settle
            return
        rank = progress_rank(s, self.game)
        d = self.pool / f"{s.map_id[0]}_{s.map_id[1]}"
        kept = sorted(d.glob("*.state"), key=pool_rank) if d.exists() else []
        if len(kept) >= POOL_PER_MAP and pool_rank(kept[0]) >= rank:
            return
        d.mkdir(parents=True, exist_ok=True)
        tmp = d / f"{rank}_{uuid.uuid4().hex[:10]}.tmp"
        tmp.write_bytes(gzip.compress(self.emu.save_state(), 6))  # ~400 KB raw
        tmp.replace(tmp.with_suffix(".state"))
        for old in sorted(d.glob("*.state"), key=pool_rank)[:-POOL_PER_MAP]:
            old.unlink(missing_ok=True)

    # --- findings -------------------------------------------------------------------

    def _capture(self, f: Finding, ring, actions, screen, clip, step) -> None:
        sig = f.signature
        self.captures[sig] = self.captures.get(sig, 0) + 1
        n = self.captures[sig]
        f.extra["occurrence"] = n
        if n > MAX_CAPTURES_PER_SIGNATURE:
            self._note(f, None)
            return
        d = self.out / "findings" / f"{f.kind}-{f.check}-w{self.worker}-{uuid.uuid4().hex[:6]}"
        d.mkdir(parents=True, exist_ok=True)
        base_step, before, idx = ring[0] if ring else (step, None, 0)
        inputs = [a.to_json() for a in actions[idx:]]
        if before is not None:
            (d / "before.state").write_bytes(before)
            (d / "inputs.json").write_text(json.dumps(inputs))
        from PIL import Image

        Image.fromarray(screen).save(d / "screenshot.png")
        if clip:
            frames = [Image.fromarray(fr) for fr in clip]
            frames[0].save(d / "clip.gif", save_all=True, append_images=frames[1:], duration=66, loop=0)
        if f.reproducible and before is not None:
            f.extra["reproduced"] = self._reproduce(f, before, inputs)
        self._note(f, d)

    def _reproduce(self, f: Finding, before: bytes, inputs) -> bool:
        """Replay the presses from the earlier state and see if the same thing happens."""
        now = self.emu.save_state()
        try:
            self.emu.load_state(before)
            return any(x.check == f.check and x.title == f.title for x in replay(self, inputs))
        except Exception:
            return False
        finally:
            self.emu.load_state(now)

    def _note(self, f: Finding, d: Path | None) -> None:
        rec = {**asdict(f), "signature": f.signature, "folder": str(d.relative_to(self.out)) if d else None,
               "worker": self.worker, "time": time.time(), "game": self.game.name, "release": self.game.release}
        with open(self.out / f"findings-w{self.worker}.jsonl", "a") as fh:
            fh.write(json.dumps(rec) + "\n")
        if d is not None:
            (d / "finding.json").write_text(json.dumps(rec, indent=1))
        self.log(f"[{self.worker}] {f.kind}: {f.title} ({f.map})"
                 + (f" reproduced={f.extra.get('reproduced')}" if "reproduced" in f.extra else ""))


def replay(tester: Tester, inputs) -> list[Finding]:
    """Run the given presses from the emulator's current state through fresh detectors."""
    det = Detectors(tester.game)
    out = []
    for step, raw in enumerate(inputs):
        a = Action.from_json(raw)
        held = tester.do(a)
        s = tester.read()
        out += det.check(s, a.buttons, screen_hash(tester.emu.screen()), held, step, last_was_move=a.tag == "move")
    return out
