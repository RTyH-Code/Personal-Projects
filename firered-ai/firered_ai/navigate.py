"""Walking anywhere in the game: the world map plus what the game state says.

World (world.py) knows the tiles. This adds what changes as you play:
- people standing in the way (each object, unless its hide flag is set:
  Snorlax after the Poké Flute, the Saffron Rockets after Silph Co....);
- Cut trees, Strength boulders and Rock Smash rocks: walls until the field
  move works (FireRed QoL + Hard: the HM in the bag and its badge), then
  obstacles to press A at;
- water: a wall until Surf works, then press A at it to start surfing;
- story gates (trigger tiles that turn you back) while their var says
  they're on, unless story.GATE_PASS says the script will let you through;
- the explorer's own memory of presses that didn't move it.

Plans are kept and followed while the player stays on them; leaving the
plan (a person in the way, a battle warp, a cutscene) makes a new one.
"""

from __future__ import annotations

import operator
import re

from . import story
from .world import DIRS, WALL, WATER, World

HM_OBSTACLES = {
    "EventScript_CutTree": story.CAN_CUT,
    "EventScript_RockSmash": story.CAN_ROCK_SMASH,
    "EventScript_StrengthBoulder": story.CAN_STRENGTH,
}
STORY_TRAINERS = ("LEADER_", "ELITE_FOUR_", "CHAMPION_", "RIVAL_", "BOSS_")
OBSTACLE_TRIES = 5  # tries (A, then A through the YES/NO) at one obstacle before it counts as a wall
FAIL_REST = 300  # after finding no way to a goal, wait this many presses before looking again

VAR_CMP = re.compile(r"(VAR_\w+?)(!=|==|>=|<=|>|<)(\d+)")
VAR_TESTS = {"!=": operator.ne, "==": operator.eq, ">=": operator.ge, "<=": operator.le,
             ">": operator.gt, "<": operator.lt}


def boulder_puzzle(m) -> bool:
    """A map where the way on means pushing boulders about: floor switches (Victory Road), or
    any Strength boulders (Mt. Ember's Ruby Path, Seafoam), which a plain push may jam."""
    return (any("FloorSwitch" in t[4] for t in m.triggers) or m.name.startswith("VictoryRoad")
            or any("StrengthBoulder" in o[3] for o in m.objects))


class Navigator:
    def __init__(self, world: World, game):
        self.world = world
        self.game = game
        self.id_by_name = {m["name"]: k for k, m in game.maps.items()}
        self.plan: list | None = None
        self.plan_key = None
        self.plan_at: dict = {}
        self.fail_until: dict = {}  # (goal key, map) -> press until which not to look again from that map
        self.obstacle_tries: dict = {}  # (map, x, y) -> times it pressed A at that obstacle
        self._tries_map = None  # the map the tries above were last counted on
        self._cache_key = None
        self.flag_override: dict = {}  # flag name -> pretend set/clear (what if a switch flipped)
        self._blocked = frozenset()
        self._obstacles: dict = {}

    def name(self, map_id) -> str:
        return self.game.map_name(*map_id)

    def knows(self, map_id) -> bool:
        return self.name(map_id) in self.world.maps

    # --- what's in the way now -------------------------------------------------

    def _flag_set(self, flag_name: str, s, here: str, on: str) -> bool:
        """Whether an object's hide flag is set. Temporary flags clear when a map loads,
        so off the map they're clear."""
        if not flag_name or flag_name == "0":
            return False
        cmp = VAR_CMP.fullmatch(flag_name)
        if cmp:  # "VAR_NAME!=N", "VAR_NAME>=N"...: from a map's on-load script
            var_name, op, value = cmp.groups()
            n = self.game.vars.get(var_name.removeprefix("VAR_"))
            return n is not None and VAR_TESTS[op](s.var(n), int(value))
        if flag_name.startswith("FLAG_TEMP_") and on != here:
            return False
        try:
            n = int(flag_name, 0)
        except ValueError:
            n = self.game.flags.get(flag_name.removeprefix("FLAG_"))
        return n is not None and bool(s.flag(n))

    def gate_active(self, trig, s, here: str, on: str) -> bool:
        x, y, var_name, value, script, gate = trig
        if not gate or not var_name or story.gate_passable(script, s, self.game):
            return False
        try:
            want = int(value, 0)
        except ValueError:
            return False
        if not story.gate_var_is_live(var_name) and on != here:
            return want == 0  # reset when the map loads: on, if it waits for 0
        n = self.game.vars.get(var_name.removeprefix("VAR_"))
        return n is not None and s.var(n) == want

    def _sync_opens(self, s, here: str) -> None:
        """Tiles scripts open when a flag is set (setmetatile on map load): walkable or not."""
        for name, m in self.world.maps.items():
            for flag_name, opened, closed in m.opens:
                hides = flag_name.startswith("!")  # the changes hold until the flag is set
                flag_name = flag_name.lstrip("!")
                on = self.flag_override.get(flag_name)
                if on is None:
                    on = self._flag_set(flag_name, s, here, name)
                if hides:
                    on = not on
                for tiles, change in ((opened, lambda c: c & ~WALL), (closed, lambda c: c | WALL)):
                    for x, y in tiles:
                        i = y * m.w + x
                        if 0 <= i < len(m.cells):
                            m.cells[i] = change(m.base_cells[i]) if on else m.base_cells[i]
                for x, y in opened + closed:
                    # An opened door's warp works while it's open (the closed tile isn't a warp);
                    # so does one a script swaps for a door you walk into (the Rocket Warehouse's,
                    # unlocked by the password: still solid, but a door).
                    w = next((w for w in m.warps if (w[0], w[1]) == (x, y)), None)
                    if w is not None:
                        if hides:  # hidden stairs: a warp only once they're shown
                            if on:
                                m.warp_at.pop((x, y), None)
                            else:
                                m.warp_at[(x, y)] = w
                        elif on:
                            m.warp_at[(x, y)] = w
                        elif len(w) > 4 and w[4]:
                            m.warp_at.pop((x, y), None)

    def strays(self, s, here: str) -> dict:
        """This map's people who aren't where they started: {start tile: tile now}. A trainer who
        spots the player walks up and stays there until the map loads again, and can stand in
        the only way on (Viridian Gym's Takashi, in its one corridor up to Giovanni)."""
        m = self.world.maps.get(here)
        if m is None or boulder_puzzle(m):
            return {}
        out = {}
        for o in getattr(s, "objects", ()):
            if not 1 <= o[0] <= len(m.objects):
                continue
            mo = m.objects[o[0] - 1]  # local ids count from 1 in map.json order
            start = story.placed(here, mo[0], mo[1], mo[2], s, self.game) if mo[0] else (mo[1], mo[2])
            # Where it started by the map data: the game's own record can move with it (it
            # keeps the spot over a save and reload).
            if (o[3], o[4]) != start:
                out[start] = (o[3], o[4])
        return out

    def way_out(self, s, goal, surf: bool):
        """No way to the goal with people where they stand, but one with them back where they
        started: the presses out of this map (walking back in puts them back), else None."""
        here = (self.name(s.map_id), s.x, s.y)
        strays = self.strays(s, here[0])
        if not strays:
            return None
        blocked, _ = self.obstacles(s)
        moved = {(here[0], *t) for t in strays.values()}
        home = (blocked - moved) | {(here[0], *t) for t in strays}
        if self.world.route(here, goal, surf=surf, blocked=home) is None:
            return None
        return self.world.route(here, lambda mp, x, y: mp != here[0], surf=surf, blocked=blocked)

    def boulders_seen(self, s, here: str) -> dict:
        """Local id -> where each of this map's boulders was last seen. The game only keeps
        objects near the screen, so one out of sight is where it was last (a boulder on its
        floor switch stays there for good; others go back when the map loads again)."""
        m = self.world.maps[here]
        ids = {i + 1 for i, o in enumerate(m.objects) if "StrengthBoulder" in o[3]}
        if not hasattr(self, "_seen"):
            self._seen, self._seen_on = {}, None
        if self._seen_on != here:  # walked in: the map's loaded afresh
            self._seen_on = here
            switches = {(t[0], t[1]) for t in m.triggers if "FloorSwitch" in t[4]}
            self._seen = {k: v for k, v in self._seen.items() if k[0] != here or v in switches}
        for o in getattr(s, "objects", ()):
            if o[0] in ids:
                self._seen[(here, o[0])] = (o[3], o[4])
        return {lid: pos for (mp, lid), pos in self._seen.items() if mp == here}

    def obstacles(self, s) -> tuple[frozenset, dict]:
        """(blocked tiles, HM obstacles that can be cleared now: tile -> what)."""
        here = self.name(s.map_id)
        # Boulder puzzles (Victory Road): this map's boulders where they really are, and in
        # the way (Explorer._boulder_puzzle pushes them); elsewhere a boulder is pushed aside.
        hm = self.world.maps.get(here)
        live = {}
        if hm is not None and boulder_puzzle(hm):
            live = self.boulders_seen(s, here)
        strays = self.strays(s, here)
        key = (bytes(s.flags or b""), bytes(getattr(s, "vars", b"") or b""), here, tuple(sorted(live.items())),
               tuple(sorted(strays.items())))
        if key == self._cache_key:
            return self._blocked, self._obstacles
        blocked, obstacles = set(), {}
        self._sync_opens(s, here)
        for name, m in self.world.maps.items():
            puzzle = boulder_puzzle(m)  # boulders there are in the way unless pushed by plan
            for i, o in enumerate(m.objects):
                lid, x, y, script, hide = o[:5]
                if lid:
                    x, y = story.placed(name, lid, x, y, s, self.game)
                if self._flag_set(hide, s, here, name) or (x, y) in m.warp_at:
                    continue  # gone, or a cutscene's actor waiting on a doorway
                if puzzle and "StrengthBoulder" in script:
                    blocked.add((name, *(live.get(i + 1, (x, y)) if name == here else (x, y))))
                    continue
                can = HM_OBSTACLES.get(script)
                if can is not None and can(s, self.game):
                    obstacles[(name, x, y)] = script
                    continue
                if "_EventScript_Item" in script and hide and hide != "0":
                    obstacles[(name, x, y)] = script  # an item ball in the way: pick it up
                    continue
                if name == here and (x, y) in strays:
                    x, y = strays[(x, y)]  # walked up to battle: there until the map loads again
                blocked.add((name, x, y))
            for t in m.triggers:
                if len(t) >= 6 and self.gate_active(t, s, here, name):
                    blocked.add((name, t[0], t[1]))
        self._cache_key = key
        self._blocked, self._obstacles = frozenset(blocked), obstacles
        return self._blocked, self._obstacles

    # --- planning and following -------------------------------------------------

    def step(self, s, key, goal, t: int, avoid=frozenset()) -> tuple[str, str] | None:
        """What to press to get one step nearer a tile where goal(map, x, y) holds:
        ("move", dir), ("use", dir) to press A at an obstacle or water in that
        direction, or None if already there or there's no known way. `key`
        names the goal (plans are kept per goal). `avoid`: presses known not to
        work, (map, x, y, dir), or a function giving them (called only to plan)."""
        if not self.knows(s.map_id):
            return None
        here = (self.name(s.map_id), s.x, s.y)
        if here[0] != self._tries_map:
            self.walked_in(here[0])
        if goal(*here):
            return None
        # A goal with no way from here may have one from the next map (a ferry landing).
        if self.fail_until.get((key, s.map_id), -1) > t:
            return None
        stale = self.plan_key == key and here in self.plan_at and \
            self._next_tile(here, self.plan[self.plan_at[here]][3]) in self.obstacles(s)[0]
        if self.plan_key != key or here not in self.plan_at or stale:  # stale: someone's walked into the way
            self._make_plan(s, key, goal, avoid)
            if self.plan is None:
                out = self.way_out(s, goal, story.CAN_SURF(s, self.game))
                if out:
                    self.plan, self.plan_key = out, key
                    self.plan_at = {p[:3]: i for i, p in enumerate(out)}
            if self.plan is None:
                self.fail_until[(key, s.map_id)] = t + FAIL_REST
                return None
        _m, x, y, d = self.plan[self.plan_at[here]]
        target = self._next_tile(here, d)
        if target is not None and self._needs_use(s, here, target):
            tries = self.obstacle_tries.get(target, 0)
            if tries < OBSTACLE_TRIES:
                self.obstacle_tries[target] = tries + 1
                self.plan_key = None  # look again once it's cleared
                return "use", d
        return "move", d

    def walked_in(self, here: str) -> None:
        """Cut trees and Rock Smash rocks come back whenever a map loads (their hide flags are
        temporary), so the tries at this map's obstacles start again: otherwise one cleared a
        few visits ago counts as a wall for good (Erika's gym tree, cut on every visit)."""
        self._tries_map = here
        if any(k[0] == here for k in self.obstacle_tries):
            self.obstacle_tries = {k: n for k, n in self.obstacle_tries.items() if k[0] != here}
            self.plan_key = None

    def _next_tile(self, here, d):
        dx, dy = DIRS[d]
        return here[0], here[1] + dx, here[2] + dy

    def _needs_use(self, s, here, target) -> bool:
        _blocked, obstacles = self.obstacles(s)
        if target in obstacles:
            return True
        m = self.world.maps.get(here[0])
        c, c0 = m.cell(target[1], target[2]), m.cell(here[1], here[2])
        return c is not None and c0 is not None and bool(c & WATER) and not c0 & WATER

    def _make_plan(self, s, key, goal, avoid) -> None:
        if callable(avoid):
            avoid = avoid()
        blocked, obstacles = self.obstacles(s)
        tried_out = {k for k, n in self.obstacle_tries.items() if n >= OBSTACLE_TRIES}
        here = (self.name(s.map_id), s.x, s.y)
        surf = story.CAN_SURF(s, self.game)
        # Don't avoid the presses into an obstacle we can clear: they failed because it was there.
        avoid = {a for a in avoid if self._next_tile(a[:3], a[3]) not in obstacles
                 or self._next_tile(a[:3], a[3]) in tried_out}
        # Nor the presses that take a warp: stairs take a moment to warp, so the press can look
        # as if it didn't move (Rocket Hideout B3F's stairs, then avoided for good).
        # Likewise presses into a warp: a script on the tile before can eat the press (Route 22's
        # gate guard checks the badge on the last tile, and the next UP goes nowhere).
        avoid = {a for a in avoid if a[0] not in self.world.maps
                 or (self.world._exit_from_warp(self.world.maps[a[0]], a[1], a[2], a[3]) is None
                     and self._next_tile(a[:3], a[3])[1:] not in self.world.maps[a[0]].warp_at)}
        plan = self.world.route(here, goal, surf=surf, avoid=avoid, blocked=blocked | tried_out)
        self.plan, self.plan_key = plan, key
        self.plan_at = {p[:3]: i for i, p in enumerate(plan or [])}

    def avoid_from(self, memories) -> set:
        """The explorer's blocked presses ({map id: MapMemory}) as (map, x, y, dir)."""
        out = set()
        for map_id, mem in memories.items():
            name = self.name(map_id)
            out.update((name, x, y, d) for x, y, d in mem.blocked)
        return out

    # --- goals --------------------------------------------------------------------

    def talk_spots(self, s, map_name: str, parts) -> list[list[tuple[int, int, str]]]:
        """For each person or sign on `map_name` whose script contains one of `parts`
        (people only while they're there): the tiles to stand on to talk to them, facing."""
        m = self.world.maps.get(map_name)
        if m is None:
            return []
        here = self.name(s.map_id)
        out = []
        for part in parts:
            for o in m.objects:
                if part in o[3] and not self._flag_set(o[4], s, here, map_name):
                    out.append(self.world.adjacent_spots(map_name, o[1], o[2]))
            for sign in m.signs:
                if part in sign[3]:
                    out.append(self.world.adjacent_spots(map_name, sign[0], sign[1], counter=False)
                               or self.world.adjacent_spots(map_name, sign[0], sign[1]))
        return [spots for spots in out if spots]

    def trigger_tiles(self, map_name: str, parts) -> set:
        m = self.world.maps.get(map_name)
        if m is None:
            return set()
        return {(t[0], t[1]) for t in m.triggers if any(p in t[4] for p in parts)}

    def trainer_spots(self, s, maps, max_level: int, skip=frozenset(), min_level: int = 0) -> dict:
        """Where to stand to challenge each trainer still to beat on `maps` (a function of the
        map name): {(map, x, y): (trainer, facing)}. Only trainers whose strongest Pokémon is at
        most `max_level`, and double battles only with two Pokémon that can fight. Story
        trainers (Gym Leaders, rivals, Giovanni, the Elite Four) are left to the story."""
        g = self.game
        here = self.name(s.map_id)
        able = sum(1 for m in s.party if not m.is_egg and m.hp > 0)
        out = {}
        for name, m in self.world.maps.items():
            if not maps(name):
                continue
            for o in m.objects:
                tid, double = o[5], o[6]
                if not tid or tid in skip or tid.startswith(STORY_TRAINERS) or (double and able < 2):
                    continue
                n = g.trainer_ids.get(tid)
                if n is None or s.flag(g.trainer_flags_start + n) or self._flag_set(o[4], s, here, name):
                    continue
                if not min_level <= g.trainers[n].get("max_level", 0) <= max_level:
                    continue
                for x, y, d in self.world.adjacent_spots(name, o[1], o[2]):
                    out[(name, x, y)] = (tid, d)
        return out

    def nurse_spots(self) -> dict:
        """Where to stand to talk to each Pokémon Center nurse: {(map, x, y): facing}."""
        out = {}
        for name, m in self.world.maps.items():
            for o in m.objects:
                if o[3].endswith("EventScript_Nurse"):
                    for x, y, d in self.world.adjacent_spots(name, o[1], o[2]):
                        out[(name, x, y)] = d
        return out
