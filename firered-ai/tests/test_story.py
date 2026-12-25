"""The story guide and world navigation, against the real game data (no ROM needed)."""

import os
import random
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from world_emulator import WorldEmulator  # noqa: E402

from firered_ai import checklist, story  # noqa: E402
from firered_ai.explorer import Explorer  # noqa: E402
from firered_ai.game import Game  # noqa: E402
from firered_ai.navigate import Navigator  # noqa: E402
from firered_ai.ram import GameState  # noqa: E402
from firered_ai.world import World  # noqa: E402

GAMES = ["firered_qol_hard", "firered"]


@pytest.fixture(scope="module", params=GAMES)
def game_world(request):
    return Game.load(request.param), World.load(request.param)


def test_every_name_in_the_story_is_real(game_world):
    """Every map, person, sign, trigger, flag, var and item the story guide names exists."""
    g, w = game_world
    bad = []

    def check(c, where):
        for kind, name in c.names():
            ok = {"flag": name in g.flags, "var": name in g.vars, "item": g.item(name) is not None,
                  "trainer": name in g.trainer_ids}[kind]
            if not ok:
                bad.append((where, kind, name))

    hack = g.name == "firered_qol_hard"
    items = list(story.STORY) + (checklist.CHECKS if hack else [])
    for w_ in checklist.WATCHES if hack else []:
        check(w_.after, w_.key)
        check(w_.expect, w_.key)
    for c in checklist.CHECKS if hack else []:
        if c.verify == "toggle":
            check(story.flag(c.flag), c.key)
    for o in items:
        check(o.done, o.key)
        check(o.needs, o.key)
        for st in o.steps:
            check(st.when, o.key)
            m = w.maps.get(st.map)
            if m is None:
                bad.append((o.key, "map", st.map))
                continue
            scripts = [ob[3] for ob in m.objects] + [sg[3] for sg in m.signs]
            bad += [(o.key, "talk", st.map, t) for t in st.talk if not any(t in sc for sc in scripts)]
            bad += [(o.key, "step", st.map, t) for t in st.step if not any(t in tr[4] for tr in m.triggers)]
    for key, c in story.GATE_PASS.items():
        check(c, key)
        if not any(key in tr[4] for m in w.maps.values() for tr in m.triggers):
            bad.append(("gate", key))
    for (map_name, local_id), places in story.MOVED.items():
        for c, _x, _y in places:
            check(c, local_id)
        if not any(o[0] == local_id for o in w.maps[map_name].objects):
            bad.append(("moved", map_name, local_id))
    assert not bad


def test_every_gate_is_known_or_avoided(game_world):
    """Gate triggers the guide has no pass rule for are ones the planner should keep away from."""
    _g, w = game_world
    unknown = {t[4] for m in w.maps.values() for t in m.triggers
               if t[5] and not any(k in t[4] for k in story.GATE_PASS)}
    assert unknown <= {
        "OneIsland_PokemonCenter_1F_EventScript_LeaveOneIslandTriggerTop",
        "OneIsland_PokemonCenter_1F_EventScript_LeaveOneIslandTriggerMidTop",
        "OneIsland_PokemonCenter_1F_EventScript_LeaveOneIslandTriggerMidBottom",
        "OneIsland_PokemonCenter_1F_EventScript_LeaveOneIslandTriggerBottom",
        "SeafoamIslands_B4F_EventScript_UpwardCurrent",
        "ViridianCity_EventScript_RoadBlocked",  # the old man, until you have the Pokédex
    }


class Save:
    """A game state built up objective by objective, as if each had been done."""

    def __init__(self, g):
        self.g = g
        self.flags = bytearray(0x120)
        self.vars = bytearray(0x200)
        self.items = set()

    def flag(self, name):
        n = self.g.flags[name]
        self.flags[n // 8] |= 1 << (n % 8)

    def var(self, name, v):
        n = self.g.vars[name] - 0x4000
        self.vars[2 * n: 2 * n + 2] = v.to_bytes(2, "little")

    def satisfy(self, c):
        if c.kind == "flag":
            self.flag(c.name)
        elif c.kind == "var":
            self.var(c.name, c.value)
        elif c.kind == "item":
            self.items.add(c.name)
        elif c.kind == "all":
            for p in c.parts:
                self.satisfy(p)
        elif c.kind == "any":
            self.satisfy(c.parts[0])

    def state(self, nav, pos):
        group, num = nav.id_by_name[pos[0]]
        bag = {"key_items": [(self.g.item(i), 1) for i in self.items]}
        return GameState(True, group, num, pos[1], pos[2], flags=bytes(self.flags), vars=bytes(self.vars), bag=bag)


# What finishing an objective does besides its own check: the cutscenes' other
# flags and vars, and the HMs (the guide checks the flag you get them with).
SIDE_EFFECTS = {
    "starter": [("var", "MAP_SCENE_PALLET_TOWN_OAK", 3), ("var", "MAP_SCENE_PALLET_TOWN_PROFESSOR_OAKS_LAB", 4)],
    "pokedex": [("var", "MAP_SCENE_VIRIDIAN_CITY_OLD_MAN", 1)],
    # Taking the Dome Fossil. In vanilla, Miguel takes the other; in the hack it stays for you.
    "mt_moon_fossil": [("flag", "GOT_DOME_FOSSIL"), ("flag", "HIDE_DOME_FOSSIL"), ("vanilla", "HIDE_HELIX_FOSSIL")],
    "ss_anne": [("item", "HM01")],
    "bike_voucher": [("item", "BIKE_VOUCHER")],
    "surf": [("item", "HM03")],
    "strength": [("item", "HM04")],
}
# Reached through a cutscene, not on foot: the Mansion's switches change its walls
# as you play; Bill takes you to One Island on his boat; the Elite Four's doors
# walk you in. (The planner is told only where the objective ends up.)
NOT_ON_FOOT = {"secret_key": ("CinnabarIsland", 14, 11), "elite_four": None, "one_island": ("OneIsland", 12, 10)}


def test_the_whole_story_has_a_way_through(game_world):
    """Walk the main story objective by objective, from the bedroom: each one's place
    must be reachable from where the last one ended, given what's been done so far."""
    g, w = game_world
    nav = Navigator(w, g)
    save = Save(g)
    pos = ("PalletTown_PlayersHouse_2F", 5, 5)
    stuck = []
    hack = g.name == "firered_qol_hard"
    for o in [o for o in (checklist.CHECKS if hack else story.STORY) if not o.post_game]:
        s = save.state(nav, pos)
        if getattr(o, "part", "story") == "hack":
            # A hack check on the way: its place must be reachable from here. (It doesn't move us on.)
            if not o.needs(s, g):
                continue  # e.g. no second Pokémon for a double battle
            st = story.next_step(o, s, g)
            spots = {(st.map, x, y) for sp in nav.talk_spots(s, st.map, st.talk) for x, y, _d in sp}
            nav.plan_key = None
            nav._make_plan(s, o.key, lambda m, x, y: (m, x, y) in spots, set())
            if nav.plan is None:
                stuck.append((o.key, pos[0], st.map))
            continue
        if getattr(o, "optional", False) and not o.needs(s, g):
            continue  # a side trip this walk doesn't take
        if o.key == "reach_league" and hack:
            # Victory Road's boulders on their floor switches (Explorer._boulder_puzzle; the
            # puzzles themselves are checked in test_victory_road_boulders_can_reach_the_switches).
            for v in [v for v in g.vars if v.startswith("MAP_SCENE_VICTORY_ROAD")]:
                save.var(v, 100)
            s = save.state(nav, pos)
        assert o.needs(s, g), f"{o.key}: its needs don't hold after the objectives before it"
        st = story.next_step(o, s, g)
        if st.talk:
            goal_set = {(st.map, x, y) for spots in nav.talk_spots(s, st.map, st.talk) for x, y, _d in spots}
        elif st.step:
            goal_set = {(st.map, x, y) for x, y in nav.trigger_tiles(st.map, st.step)}
        else:
            goal_set = None
        if o.key in NOT_ON_FOOT:
            pos = NOT_ON_FOOT[o.key] or pos
        else:
            goal = (lambda m, x, y: m == st.map) if goal_set is None else (lambda m, x, y: (m, x, y) in goal_set)
            nav.plan_key = None
            nav._make_plan(s, o.key, goal, set())
            if nav.plan is None:
                stuck.append((o.key, pos[0], st.map))
            else:
                for p in nav.plan:  # arriving in a town marks it on the map
                    f = "WORLD_MAP_" + re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Za-z])(?=[0-9])", "_", p[0]).upper()
                    if f in g.flags:
                        save.flag(f)
                last = nav.plan[-1] if nav.plan else None
                if last:
                    m = w.maps[last[0]]
                    pos = w._step(m, *last[1:3], last[3], story.CAN_SURF(s, g)) or \
                        w._exit_from_warp(m, *last[1:3], last[3]) or pos
        save.satisfy(o.done)
        for kind, *args in SIDE_EFFECTS.get(o.key, []):
            if kind == "vanilla":
                if not hack:
                    save.flag(*args)
                continue
            {"flag": save.flag, "var": save.var, "item": save.items.add}[kind](*args)
    assert not stuck


def test_gates_block_until_the_story_opens_them():
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    nav = Navigator(w, g)
    save = Save(g)
    save.var("MAP_SCENE_PALLET_TOWN_OAK", 3)
    save.flag("SYS_POKEMON_GET")
    # Before the Pokédex, the old man lies across the road north of Viridian.
    s = save.state(nav, ("ViridianCity", 20, 20))
    nav._make_plan(s, "north", lambda m, x, y: m == "Route2", set())
    assert nav.plan is None
    save.flag("SYS_POKEDEX_GET")
    save.var("MAP_SCENE_VIRIDIAN_CITY_OLD_MAN", 2)
    nav._make_plan(save.state(nav, ("ViridianCity", 20, 20)), "north", lambda m, x, y: m == "Route2", set())
    assert nav.plan
    # Saffron's gate guards want a drink.
    inside = ("Route5_SouthEntrance", 4, 2)  # just in from Route 5
    nav._make_plan(save.state(nav, inside), "saffron", lambda m, x, y: m == "SaffronCity", set())
    assert nav.plan is None
    save.flag("GOT_TEA")
    nav._make_plan(save.state(nav, inside), "saffron", lambda m, x, y: m == "SaffronCity", set())
    assert nav.plan


def test_cut_trees_are_walls_until_cut_works_then_pressed():
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    save = Save(g)
    trees = [(o[1], o[2]) for o in w.maps["VermilionCity"].objects if o[3] == "EventScript_CutTree"]
    nav = Navigator(w, g)
    blocked, obstacles = nav.obstacles(save.state(nav, ("VermilionCity", 20, 20)))
    assert ("VermilionCity", *trees[0]) in blocked
    assert not [k for k, v in obstacles.items() if not v.split("_EventScript_")[-1].startswith("Item")]
    save.items.add("HM01")
    save.flag("BADGE02_GET")
    nav = Navigator(w, g)
    blocked, obstacles = nav.obstacles(save.state(nav, ("VermilionCity", 20, 20)))
    assert ("VermilionCity", *trees[0]) in obstacles and ("VermilionCity", *trees[0]) not in blocked


def test_a_cut_tree_is_tried_again_on_every_visit():
    """Cut trees grow back whenever their map loads. Erika's gym tree takes a couple of tries
    each visit, and the tries used to add up across visits until it counted as a wall for good:
    no way to Erika, and badge 4 stalled for a whole stretch (R47 Normal playthrough)."""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    save = Save(g)
    save.items.add("HM01")
    save.flag("BADGE02_GET")
    nav = Navigator(w, g)
    erika = lambda m, x, y: m == "CeladonCity_Gym" and (x, y) == (6, 5)
    tree = ("CeladonCity_Gym", 6, 8)
    for _visit in range(4):
        nav.step(save.state(nav, ("CeladonCity", 30, 20)), "badge4", erika, 0)
        pressed = []
        for t in range(3):
            pressed.append(nav.step(save.state(nav, ("CeladonCity_Gym", 6, 9)), "badge4", erika, t))
        assert ("use", "UP") in pressed
    assert nav.obstacle_tries.get(tree, 0) < 5


def test_sideways_stairs_are_taken_sideways():
    """The Game Corner's hidden stairs (and Silph Co.'s, Pokémon Tower's...) work only walking into
    them sideways. Pressing Up on them did nothing, for thousands of presses (R47 Normal playthrough)."""
    w = World.load("firered_qol_hard")
    plan = w.route(("CeladonCity_GameCorner", 15, 2), lambda m, x, y: m == "RocketHideout_B1F")
    assert plan == [("CeladonCity_GameCorner", 15, 2, "RIGHT")]
    plan = w.route(("PokemonTower_2F", 4, 10), lambda m, x, y: m == "PokemonTower_3F")
    assert plan == [("PokemonTower_2F", 4, 10, "LEFT")]


def test_standing_on_a_ladder_it_takes_a_step_off_and_back_on():
    # Mt. Moon B1F's ladder up to 1F: the game warps only when you step onto a ladder
    # (pressing into the wall from on it does nothing), so the way up starts with a step off.
    w = World.load("firered_qol_hard")
    plan = w.route(("MtMoon_B1F", 43, 21), lambda m, x, y: m == "MtMoon_1F")
    assert plan is not None and len(plan) == 2
    off, on = plan
    assert (off[1], off[2]) == (43, 21) and (on[1], on[2]) != (43, 21)
    # A doormat (an arrow warp) still works from on it, pressing the way it points.
    plan = w.route(("PalletTown_PlayersHouse_1F", 4, 8), lambda m, x, y: m == "PalletTown")
    assert plan == [("PalletTown_PlayersHouse_1F", 4, 8, "DOWN")]


def test_the_hideout_stairs_are_there_only_once_the_poster_is_pushed():
    """The Game Corner hides the Rocket Hideout's stairs until the switch behind the poster is
    pushed, and a Rocket stands in front of the poster: beat him first, then the poster."""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    save = Save(g)
    nav = Navigator(w, g)
    hideout = lambda m, x, y: m == "RocketHideout_B1F"
    nav._make_plan(save.state(nav, ("CeladonCity_GameCorner", 15, 2)), "hideout", hideout, set())
    assert nav.plan is None
    spots = nav.talk_spots(save.state(nav, ("CeladonCity_GameCorner", 9, 12)), "CeladonCity_GameCorner",
                           ["RocketGrunt", "Poster"])
    assert (11, 3, "UP") in spots[0]  # the Rocket first
    save.flag("OPENED_ROCKET_HIDEOUT")
    nav = Navigator(w, g)
    nav._make_plan(save.state(nav, ("CeladonCity_GameCorner", 15, 2)), "hideout", hideout, set())
    assert nav.plan == [("CeladonCity_GameCorner", 15, 2, "RIGHT")]


def test_a_trainer_who_walked_up_and_blocks_the_way_is_left_behind():
    """A trainer who spots you walks up and stays put until the map loads again. Viridian Gym's
    Takashi stops in its one corridor up to Giovanni, and was pressed into for thousands of
    presses: the way on is round by the spinners to the tile he left (or, with none, out and
    back in, which puts him back: Navigator.way_out) (R47 Normal playthrough)."""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    nav = Navigator(w, g)
    spots = {(x, y) for x, y, _ in w.adjacent_spots("ViridianCity_Gym", 2, 2)}
    giovanni = lambda m, x, y: m == "ViridianCity_Gym" and (x, y) in spots
    s = Save(g).state(nav, ("ViridianCity_Gym", 10, 5))
    s.objects = ((1, 10, 2, 10, 4),)  # local id 1, Takashi: started at (10, 2), now (10, 4)
    assert nav.strays(s, "ViridianCity_Gym") == {(10, 2): (10, 4)}
    assert ("ViridianCity_Gym", 10, 4) in nav.obstacles(s)[0]
    assert nav.step(s, "badge8", giovanni, 0) == ("move", "DOWN")
    assert ("ViridianCity_Gym", 10, 4) not in {p[:3] for p in nav.plan}  # round by the spinners
    # The game's own record of where he started can move with him (over a save and reload).
    s.objects = ((1, 10, 4, 10, 4),)
    assert nav.strays(s, "ViridianCity_Gym") == {(10, 2): (10, 4)}
    # Back in, he's home: straight up the corridor.
    nav2 = Navigator(w, g)
    s.objects = ((1, 10, 2, 10, 2),)
    assert nav2.step(s, "badge8", giovanni, 0) == ("move", "UP")


def test_a_press_into_a_warp_is_never_given_up():
    """Route 22's gate guard checks the badge on the tile before the exit, and the press after it
    can go nowhere. Twice, and the exit was remembered as a wall: no way to the League."""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    nav = Navigator(w, g)
    s = Save(g).state(nav, ("Route22_NorthEntrance", 7, 2))
    nav._make_plan(s, "league", lambda m, x, y: m == "Route23", {("Route22_NorthEntrance", 7, 2, "UP")})
    assert nav.plan == [("Route22_NorthEntrance", 7, 2, "UP")]


def test_a_tester_walks_from_the_bedroom_to_the_mart_for_oaks_parcel():
    """With a starter and nothing else, the next objective is Oak's Parcel: it should head
    straight for the Viridian Mart and talk to the clerk across the counter."""
    g = Game.load("firered_qol_hard")
    emu = WorldEmulator(g)
    emu.set_party([dict(level=60, hp=200, max_hp=200)])
    emu.set_flag(g.flags["SYS_POKEMON_GET"])
    emu.set_var("MAP_SCENE_PALLET_TOWN_OAK", 3)
    emu.set_var("MAP_SCENE_PALLET_TOWN_PROFESSOR_OAKS_LAB", 4)
    clerk = next(o for o in emu.world.maps["ViridianCity_Mart"].objects if "Clerk" in o[3])
    got = []
    emu.on_talk = lambda e, name, x, y: got.append(1) if (name, x, y) == ("ViridianCity_Mart", clerk[1], clerk[2] + 1) \
        or (name, x, y) == ("ViridianCity_Mart", clerk[1] + 1, clerk[2]) or (name, x, y) == ("ViridianCity_Mart", *clerk[1:3]) else None
    ex = Explorer(random.Random(3), interact_prob=0, menu_prob=0, game=g, world=emu.world)
    from firered_ai.ram import read_state, DEFAULT_ADDRESSES
    maps = []
    for _ in range(1500):
        s = read_state(emu.read, DEFAULT_ADDRESSES, g.layout)
        a = ex.next(s)
        emu.press(a.buttons, a.hold)
        maps.append(emu.where()[0])
        if got:
            break
    assert ex.objective == "parcel"
    assert got, f"never talked to the clerk; ended on {emu.where()}, visited {sorted(set(maps))}"
    assert len(maps) < 600


def run(emu, ex, g, presses, until):
    from firered_ai.ram import DEFAULT_ADDRESSES, read_state
    for i in range(presses):
        s = read_state(emu.read, DEFAULT_ADDRESSES, g.layout)
        a = ex.next(s)
        emu.press(a.buttons, a.hold)
        emu.press((), a.wait)  # the frames after it, as the tester waits
        if until():
            return i + 1
    return None


def test_takes_the_parcel_back_to_oak():
    g = Game.load("firered_qol_hard")
    emu = WorldEmulator(g, start=("ViridianCity_Mart", 4, 6))
    emu.set_party([dict(level=60, hp=200, max_hp=200)])
    emu.set_flag(g.flags["SYS_POKEMON_GET"])
    emu.set_var("MAP_SCENE_PALLET_TOWN_OAK", 3)
    emu.set_var("MAP_SCENE_PALLET_TOWN_PROFESSOR_OAKS_LAB", 4)
    emu.set_bag_item("key_items", g.item("OAKS_PARCEL"), 1, g.layout)
    oak = next(o for o in emu.world.maps["PalletTown_ProfessorOaksLab"].objects if "ProfOak" in o[3])
    talked = []
    emu.on_talk = lambda e, name, x, y: talked.append(1) if (name, x, y) == (
        "PalletTown_ProfessorOaksLab", oak[1], oak[2]) else None
    ex = Explorer(random.Random(5), interact_prob=0, menu_prob=0, game=g, world=emu.world)
    n = run(emu, ex, g, 1500, lambda: bool(talked))
    assert ex.objective == "pokedex"
    assert n is not None and n < 600, f"ended on {emu.where()}"


def test_goes_to_the_nearest_pokemon_center_when_hurt():
    g = Game.load("firered_qol_hard")
    emu = WorldEmulator(g, start=("ViridianCity", 20, 20))
    emu.set_party([dict(level=60, hp=20, max_hp=200)])
    emu.set_flag(g.flags["SYS_POKEMON_GET"])
    nurse = next(o for o in emu.world.maps["ViridianCity_PokemonCenter_1F"].objects if o[3].endswith("Nurse"))
    talked = []
    emu.on_talk = lambda e, name, x, y: talked.append(1) if (name, x, y) == (
        "ViridianCity_PokemonCenter_1F", nurse[1], nurse[2] + 1) else None
    ex = Explorer(random.Random(6), interact_prob=0, menu_prob=0, game=g, world=emu.world)
    n = run(emu, ex, g, 800, lambda: bool(talked))
    assert n is not None and n < 200, f"ended on {emu.where()}"


def test_a_stuck_objective_is_put_aside_for_a_while(monkeypatch):
    import firered_ai.explorer as explorer
    monkeypatch.setattr(explorer, "STORY_BUDGET", 50)
    g = Game.load("firered_qol_hard")
    emu = WorldEmulator(g)
    emu.set_party([dict(level=60, hp=200, max_hp=200)])
    emu.set_flag(g.flags["SYS_POKEMON_GET"])
    emu.set_var("MAP_SCENE_PALLET_TOWN_OAK", 3)
    # A wall where the house's stairs are: there's no way out of the bedroom.
    emu.world.maps["PalletTown_PlayersHouse_2F"].warps.clear()
    emu.world.maps["PalletTown_PlayersHouse_2F"].warp_at.clear()
    ex = Explorer(random.Random(7), interact_prob=0, menu_prob=0, game=g, world=emu.world)
    run(emu, ex, g, 200, lambda: False)
    assert ex.story_stalls.get("parcel")


def test_report_shows_where_the_story_stalls():
    from firered_ai.report import progress_html
    page = progress_html({"furthest": [], "story_stalls": [("parcel", 2)],
                          "session_ends": {"sessions": 1, "badges": {0: 1}, "common_maps": [], "average_badges": 0,
                                           "average_top_level": 5, "objectives": [("parcel", 1)]}})
    assert "Collect Oak&#x27;s Parcel" in page and "(2&times;)" in page and "they were on" in page



def viridian_pc_emulator(g, flips=True, menu_frames=60):
    """In the Viridian Pokémon Center with the Pokédex: the checklist's first hack item is the
    level-cap scientist. With `flips`, talking to him works as in the hack: the first A starts
    the conversation and shows his menu (LEVEL CAPS / EXP. SHARE) `menu_frames` later; a DOWN
    before that is lost. The next A picks the option, and the YES that switches it comes some A
    presses later (more when the setting is on: a longer message). B, or an A after that, ends
    the conversation."""
    emu = WorldEmulator(g, start=("ViridianCity_PokemonCenter_1F", 7, 8))
    emu.set_party([dict(level=60, hp=200, max_hp=200)])
    for f in ("SYS_POKEMON_GET", "SYS_POKEDEX_GET"):
        emu.set_flag(g.flags[f])
    emu.set_var("MAP_SCENE_PALLET_TOWN_OAK", 3)
    sci = next(o for o in emu.world.maps["ViridianCity_PokemonCenter_1F"].objects if o[3].endswith("LevelCap"))
    conv = {"a": 0}  # A presses in the conversation; 0: not talking
    settings = ["HACK_LEVEL_CAP", "HACK_PARTY_EXP_SHARE"]

    def talk(e, name, x, y):
        if conv["a"] == 0:
            if (x, y) != (sci[1], sci[2]):
                return
            conv.update(a=1, start=e.frame, option=0)
            e.talking = True
            return
        conv["a"] += 1
        flag = settings[conv["option"]]
        on = e.flag_on(flag)
        # A presses from the start of the conversation to the YES. Turning level caps on, his
        # offer runs four pages (as the real game's does), each needing an A or two.
        need = 4 if on or flag != "HACK_LEVEL_CAP" else 10
        if flips and conv["a"] == need:
            e.set_flag(g.flags[flag], not on)
        elif conv["a"] > need:
            conv["a"] = 0
            e.talking = False

    def menu_up(e):
        return conv["a"] == 1 and e.frame - conv["start"] >= menu_frames

    def press(e, b):
        if b == "B":
            conv["a"] = 0
            e.talking = False
        elif b in ("DOWN", "UP") and menu_up(e):
            conv["option"] = max(0, min(len(settings) - 1, conv["option"] + (1 if b == "DOWN" else -1)))

    def tick(e):
        if "s_menu" in g.layout:
            e.set_multichoice(conv["option"] if menu_up(e) else None)
    emu.on_talk = talk
    emu.on_press = press
    emu.on_tick = tick
    return emu


@pytest.mark.parametrize("caps_on", [False, True])
def test_switches_level_caps_and_back(caps_on):
    """Off -> on and on -> off take different numbers of A presses; either way it
    switches the setting and puts it back."""
    g = Game.load("firered_qol_hard")
    emu = viridian_pc_emulator(g)
    if caps_on:
        emu.set_flag(g.flags["HACK_LEVEL_CAP"])
    ex = Explorer(random.Random(8), interact_prob=0, menu_prob=0, game=g, world=emu.world)
    run(emu, ex, g, 800, lambda: "level_cap_toggle" in ex.checked)
    assert {"key": "level_cap_toggle", "result": "pass", "detail": ""} in ex.events
    assert emu.flag_on("HACK_LEVEL_CAP") == caps_on  # put back as it was


def test_a_feature_that_does_nothing_is_reported():
    g = Game.load("firered_qol_hard")
    emu = viridian_pc_emulator(g, flips=False)
    ex = Explorer(random.Random(9), interact_prob=0, menu_prob=0, game=g, world=emu.world)
    run(emu, ex, g, 1500, lambda: "level_cap_toggle" in ex.checked)
    fails = [e for e in ex.events if e["result"] == "fail"]
    assert fails and fails[0]["key"] == "level_cap_toggle" and "HACK_LEVEL_CAP didn't change" in fails[0]["detail"]
    # It moves on down the list instead of trying forever.
    from firered_ai.ram import DEFAULT_ADDRESSES, read_state
    s = read_state(emu.read, DEFAULT_ADDRESSES, g.layout)
    assert checklist.current(s, g, checked=ex.checked).key != "level_cap_toggle"


@pytest.mark.parametrize("gets_egg", [True, False])
def test_koga_must_give_the_lucky_egg(gets_egg):
    g = Game.load("firered_qol_hard")
    emu = viridian_pc_emulator(g)
    ex = Explorer(random.Random(10), interact_prob=0, menu_prob=0, game=g, world=emu.world)
    from firered_ai.ram import DEFAULT_ADDRESSES, read_state
    for i in range(700):
        if i == 50:
            emu.set_flag(g.flags["BADGE05_GET"])
            if gets_egg:
                emu.set_bag_item("items", g.item("LUCKY_EGG"), 1, g.layout)
        ex.next(read_state(emu.read, DEFAULT_ADDRESSES, g.layout))
    results = [e["result"] for e in ex.events if e["key"] == "lucky_egg"]
    assert results == (["pass"] if gets_egg else ["fail"])


def test_report_lists_the_checklist():
    from firered_ai.report import checklist_html, checklist_rows
    rows = checklist_rows({"parcel": {"pass": 2, "fail": 0, "unreached": 0},
                           "level_cap_toggle": {"pass": 0, "fail": 1, "unreached": 0}})
    page = checklist_html({"checklist": rows})
    assert "Done (2&times;)" in page and "Didn&#x27;t work" not in page and "Didn't work (1&times;)" in page
    assert "Not reached yet" in page and "Gym double battles" in page


def test_trains_in_the_last_grass_before_the_next_gym():
    """Before Brock: Viridian Forest, not Route 1 next door."""
    g = Game.load("firered_qol_hard")
    emu = WorldEmulator(g, start=("ViridianCity", 20, 20))
    emu.set_party([dict(level=5, hp=20, max_hp=20)])
    for f in ("SYS_POKEMON_GET", "SYS_POKEDEX_GET"):
        emu.set_flag(g.flags[f])
    emu.set_var("MAP_SCENE_PALLET_TOWN_OAK", 3)
    emu.set_var("MAP_SCENE_VIRIDIAN_CITY_OLD_MAN", 2)
    ex = Explorer(random.Random(11), interact_prob=0, menu_prob=0, game=g, world=emu.world)
    ex.checked |= {"level_cap_toggle", "exp_share_toggle", "difficulty_toggle", "team_tuner", "modern_tutor", "pewter_machop", "cheri_berries"}
    from firered_ai.ram import DEFAULT_ADDRESSES, read_state
    assert ex._training_map(read_state(emu.read, DEFAULT_ADDRESSES, g.layout)) == "ViridianForest"
    n = run(emu, ex, g, 2000, lambda: emu.where()[0] == "ViridianForest")
    assert n is not None


def pewter_save(g):
    save = Save(g)
    for f in ("SYS_POKEMON_GET", "SYS_POKEDEX_GET"):
        save.flag(f)
    save.var("MAP_SCENE_PALLET_TOWN_OAK", 3)
    save.var("MAP_SCENE_VIRIDIAN_CITY_OLD_MAN", 2)
    return save


def test_trainers_to_fight_leave_the_story_ones_and_the_too_strong():
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    nav = Navigator(w, g)
    save = pewter_save(g)
    s = save.state(nav, ("PewterCity_Gym", 6, 12))
    spots = nav.trainer_spots(s, lambda m: m == "PewterCity_Gym", 100)
    assert {t for t, _d in spots.values()} == {"CAMPER_LIAM"}  # not Brock
    assert not nav.trainer_spots(s, lambda m: m == "PewterCity_Gym", 1)  # Liam is too strong at Lv. 1
    f = g.trainer_flags_start + g.trainer_ids["CAMPER_LIAM"]  # beaten
    save.flags[f // 8] |= 1 << (f % 8)
    assert not nav.trainer_spots(save.state(nav, ("PewterCity_Gym", 6, 12)), lambda m: m == "PewterCity_Gym", 100)
    # A double battle needs two Pokémon that can fight (the state above has none).
    s = save.state(nav, ("CeruleanCity_Gym", 5, 12))
    assert "SWIMMER_MALE_LUIS" not in {t for t, _d in nav.trainer_spots(s, lambda m: True, 100).values()}


def trainer_emulator(g, start, level):
    """Talking to a trainer beats them (sets their flag); records who, in order."""
    emu = WorldEmulator(g, start=start)
    emu.set_party([dict(level=level, hp=200, max_hp=200)])
    for f in ("SYS_POKEMON_GET", "SYS_POKEDEX_GET"):
        emu.set_flag(g.flags[f])
    emu.set_var("MAP_SCENE_PALLET_TOWN_OAK", 3)
    emu.set_var("MAP_SCENE_VIRIDIAN_CITY_OLD_MAN", 2)
    emu.beaten = []

    def talk(e, name, x, y):
        o = e._person_at(name, x, y)
        if o and o[5] and o[5] not in e.beaten:
            e.beaten.append(o[5])
            e.set_flag(g.trainer_flags_start + g.trainer_ids[o[5]])
    emu.on_talk = talk
    return emu


def test_beats_the_gym_trainers_before_the_leader():
    g = Game.load("firered_qol_hard")
    emu = trainer_emulator(g, ("PewterCity_Gym", 6, 13), 60)
    ex = Explorer(random.Random(12), interact_prob=0, menu_prob=0, game=g, world=emu.world)
    ex.checked |= {"level_cap_toggle", "exp_share_toggle", "difficulty_toggle", "team_tuner", "modern_tutor", "pewter_machop", "cheri_berries"}
    run(emu, ex, g, 600, lambda: "LEADER_BROCK" in emu.beaten)
    assert emu.beaten[:2] == ["CAMPER_LIAM", "LEADER_BROCK"]


def test_trains_on_trainers_first_and_saves_the_gym_for_last():
    """Under-levelled in Pewter: route trainers it can take, then Brock's gym trainer."""
    g = Game.load("firered_qol_hard")
    emu = trainer_emulator(g, ("PewterCity", 15, 17), 12)
    ex = Explorer(random.Random(13), interact_prob=0, menu_prob=0, game=g, world=emu.world)
    ex.checked |= {"level_cap_toggle", "exp_share_toggle", "difficulty_toggle", "team_tuner", "modern_tutor", "pewter_machop", "cheri_berries"}
    import firered_ai.explorer as explorer
    old = explorer.TRAIN_SHARE
    explorer.TRAIN_SHARE = 1.0
    try:
        run(emu, ex, g, 4000, lambda: "CAMPER_LIAM" in emu.beaten)
    finally:
        explorer.TRAIN_SHARE = old
    assert "CAMPER_LIAM" in emu.beaten and "LEADER_BROCK" not in emu.beaten
    gym_at = emu.beaten.index("CAMPER_LIAM")
    assert gym_at > 0  # someone outside the gym first
    outside = emu.beaten[:gym_at]
    assert all(not t.startswith(("LEADER_", "RIVAL_")) for t in outside)


@pytest.mark.parametrize("menu_frames,reads_menu,works", [(150, True, True), (400, True, True),
                                                           (150, False, True), (400, False, False)])
def test_exp_share_switch_and_a_wrong_pick_put_back(menu_frames, reads_menu, works):
    """Exp. Share is the menu's second option. Reading the menu, it waits for it however slow
    it is. Without (a game whose menu it can't read), a DOWN pressed before the menu is up is
    lost and the A presses switch level caps instead: that's put back at once, and the check
    fails with a note that it picked the wrong option."""
    g = Game.load("firered_qol_hard")
    if not reads_menu:
        g.layout = {k: v for k, v in g.layout.items() if k not in ("g_tasks", "multichoice_task", "s_menu")}
    emu = viridian_pc_emulator(g, menu_frames=menu_frames)
    ex = Explorer(random.Random(14), interact_prob=0, menu_prob=0, game=g, world=emu.world)
    ex.checked |= {"level_cap_toggle"}
    run(emu, ex, g, 2500, lambda: "exp_share_toggle" in ex.checked)
    results = {e["key"]: e for e in ex.events}
    assert results["exp_share_toggle"]["result"] == ("pass" if works else "fail")
    if not works:
        assert "wrong option" in results["exp_share_toggle"]["detail"]
    assert not emu.flag_on("HACK_LEVEL_CAP") and not emu.flag_on("HACK_PARTY_EXP_SHARE")  # rules as they were


@pytest.mark.parametrize("bench", [30, 62])
def test_switches_party_exp_share_on_and_leaves_it_to_raise_the_bench(bench):
    """R47 own-team stretch 5: a Lv5 Magikarp and a Lv30 Raticate rode along beside three at the
    Lv64 cap to the Route 22 rival. With a lagging bench it switches Party Exp. Share on (and
    leaves it on), and then trains until the weakest is up to speed; with an even team it
    leaves the setting alone."""
    g = Game.load("firered_qol_hard")
    emu = viridian_pc_emulator(g)
    emu.set_party([dict(level=64, hp=200, max_hp=200), dict(level=bench, hp=90, max_hp=90)])
    for i in range(8):  # the League next: Lv64
        emu.set_flag(g.flags["BADGE01_GET"] + i)
    from firered_ai.checklist import CHECKS
    ex = Explorer(random.Random(3), interact_prob=0, menu_prob=0, game=g, world=emu.world)
    ex.checked |= {c.key for c in CHECKS}
    run(emu, ex, g, 1500, lambda: emu.flag_on("HACK_PARTY_EXP_SHARE") and ex.pending is None and not ex.queue)
    assert emu.flag_on("HACK_PARTY_EXP_SHARE") == (bench == 30)
    assert not emu.flag_on("HACK_LEVEL_CAP")  # the other setting left as it was
    assert not ex.events  # the team's own choice, not a check result
    from firered_ai.ram import DEFAULT_ADDRESSES, read_state
    s = read_state(emu.read, DEFAULT_ADDRESSES, g.layout)
    assert ex._wants_training(s) == (bench == 30)


def test_lt_surges_beams_open_once_both_switches_are_found():
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    nav = Navigator(w, g)
    save = Save(g)
    gym = w.maps["VermilionCity_Gym"]
    surge = next(o for o in gym.objects if "LtSurge" in o[3])
    goal = lambda m, x, y: m == "VermilionCity_Gym" and y == surge[2] + 1  # noqa: E731
    nav.obstacles(save.state(nav, ("VermilionCity_Gym", 5, 16)))
    nav._make_plan(save.state(nav, ("VermilionCity_Gym", 5, 16)), "surge", goal, set())
    assert nav.plan is None
    save.flag("FOUND_BOTH_VERMILION_GYM_SWITCHES")
    nav.obstacles(save.state(nav, ("VermilionCity_Gym", 5, 16)))
    nav._make_plan(save.state(nav, ("VermilionCity_Gym", 5, 16)), "surge", goal, set())
    assert nav.plan


def test_victory_road_boulders_can_reach_the_switches():
    """Each Victory Road floor switch can get a boulder pushed onto it, from the way in, and
    the 3F boulder can drop down its hole (revealing the one 2F's second switch wants)."""
    from firered_ai import boulders
    w = World.load("firered_qol_hard")
    cases = [("VictoryRoad_1F", (16, 18), {(20, 16)}), ("VictoryRoad_2F", (2, 10), {(2, 19)}),
             ("VictoryRoad_2F", (31, 19), {(14, 19)}), ("VictoryRoad_3F", (23, 2), {(7, 7)}),
             ("VictoryRoad_3F", (31, 18), w.maps["VictoryRoad_3F"].holes)]
    for here, start, goal in cases:
        m = w.maps[here]
        stones = [(o[1], o[2]) for o in m.objects if "StrengthBoulder" in o[3]]
        people = {(o[1], o[2]) for o in m.objects if "StrengthBoulder" not in o[3]}
        assert boulders.solve(w, here, start, stones, goal, people), (here, goal)


def test_ruby_path_boulders_need_several_pushed():
    """Mt. Ember's Ruby Path B2F: three boulders, each in the way of the next, between the way
    in from B1F and the stairs down. No single boulder clears it; moving all of them does."""
    from firered_ai import boulders
    w = World.load("firered_qol_hard")
    here = "MtEmber_RubyPath_B2F"
    m = w.maps[here]
    stones = [(o[1], o[2]) for o in m.objects if "StrengthBoulder" in o[3]]
    people = {(o[1], o[2]) for o in m.objects if "StrengthBoulder" not in o[3]}
    moves = boulders.solve(w, here, (1, 7), stones, people=people, reach={(14, 9)})
    assert moves and moves[-1][1][:2] == (14, 9)
    assert len({m2[1][2:] for m2 in moves if m2[1][2:] != (0, 0)}) >= 3  # three pushes at least


def test_an_item_ball_in_the_way_is_picked_up_not_walked_round():
    """Four Island's Stardust lies in the only gap to the water below Icefall Cave: until it's
    picked up it's something to press A at, not a wall."""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    save = Save(g)
    nav = Navigator(w, g)
    blocked, obstacles = nav.obstacles(save.state(nav, ("FourIsland", 10, 27)))
    assert ("FourIsland", 32, 19) in obstacles and ("FourIsland", 32, 19) not in blocked
    save.flag("HIDE_FOUR_ISLAND_STARDUST")
    nav = Navigator(w, g)
    blocked, obstacles = nav.obstacles(save.state(nav, ("FourIsland", 10, 27)))
    assert ("FourIsland", 32, 19) not in obstacles and ("FourIsland", 32, 19) not in blocked


def test_an_edge_can_lead_to_several_maps():
    """Six Island's Water Path has Green Path, Six Island and Ruin Valley all off its west
    edge: walking off it leads to whichever lies alongside, and back to Six Island works."""
    w = World.load("firered_qol_hard")
    m = w.maps["SixIsland_WaterPath"]
    assert {dest for _o, dest in m.links["LEFT"]} >= {"SixIsland", "SixIsland_RuinValley"}
    assert w.route(("SixIsland_RuinValley", 40, 10), lambda mp, x, y: mp == "SixIsland", surf=True)


def test_talk_presses_count_towards_the_story_budget(monkeypatch):
    # Oak won't give the National Pokédex until enough Pokémon are seen: each talk is one story
    # press and four queued A presses. Counting only the first let a worker stand there for 4000
    # presses, reported as a softlock.
    import firered_ai.explorer as explorer
    monkeypatch.setattr(explorer, "STORY_BUDGET", 300)
    monkeypatch.setattr(checklist, "CHECKS", [c for c in checklist.CHECKS if c.key == "national_dex"])
    g = Game.load("firered_qol_hard")
    oak = next(o for o in WorldEmulator(g).world.maps["PalletTown_ProfessorOaksLab"].objects
               if o[3].endswith("ProfOak"))
    emu = WorldEmulator(g, start=("PalletTown_ProfessorOaksLab", oak[1], oak[2] + 1))
    emu.set_party([dict(level=60, hp=200, max_hp=200)])
    emu.set_flag(g.flags["SYS_POKEMON_GET"])
    emu.set_flag(g.flags["SYS_GAME_CLEAR"])
    ex = Explorer(random.Random(8), interact_prob=0, menu_prob=0, game=g, world=emu.world)
    n = run(emu, ex, g, 2000, lambda: bool(ex.story_stalls.get("national_dex")))
    assert n is not None and n < 600, n


def test_the_pewter_machop_check_cannot_say_yes_to_a_nickname():
    # B turns the pages and says NO to "Give a nickname?"; an A that reached the question opened
    # the naming screen, and the check failed there.
    c = next(c for c in checklist.CHECKS if c.key == "pewter_machop")
    assert c.macro[0] == "A" and "A" not in c.macro[1:]


def _sevii_save(g, cinnabar):
    save = Save(g)
    for o in story.STORY:
        if not o.post_game:
            save.satisfy(o.done)  # the main story done (the S.S. Anne gone from Vermilion's pier...)
    save.flag("WORLD_MAP_ONE_ISLAND")
    save.var("MAP_SCENE_ONE_ISLAND_POKEMON_CENTER_1F", 1)
    save.var("MAP_SCENE_CINNABAR_ISLAND", cinnabar)
    return save


def test_the_ferry_menu_leaves_out_vermilion_until_bill_sees_you_home():
    """Before the Rainbow Pass, Two Island's sailor offers One and Three Island, and Vermilion
    first only once Bill has seen you home to Cinnabar. Taking Vermilion as always listed sent
    a worker between One and Two Island for two stretches, never reaching Three Island."""
    from firered_ai.world import World
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    nav = Navigator(w, g)
    bikers = next(o for o in story.STORY if o.key == "detour_bikers")
    for cinnabar, menu in ((2, ["DOWN"]), (4, ["DOWN", "DOWN"])):
        save = _sevii_save(g, cinnabar)
        save.var("MAP_SCENE_THREE_ISLAND", 2)
        ex = Explorer(random.Random(9), game=g, world=w)
        s = save.state(nav, ("TwoIsland_Harbor", 8, 5))
        assert ex._ports(s, 2) == ([1, 3] if cinnabar == 2 else [0, 1, 3])
        assert ex._ferry_menu(s, "TwoIsland_Harbor", bikers) == menu


def test_kanto_checks_are_put_aside_on_the_islands_until_the_ferry_goes_there():
    """Carried on from Two Island before Bill's trip home, the Viridian checks can't be
    reached: they're put aside at once, not walked about for their whole budget."""
    from firered_ai.world import World
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    nav = Navigator(w, g)
    import dataclasses
    tuner = next(c for c in checklist.CHECKS if c.key == "team_tuner")
    # The same check in Vermilion's center: Viridian needs more of the story in this bare save.
    tuner = dataclasses.replace(tuner, steps=tuple(dataclasses.replace(st, map="VermilionCity_PokemonCenter_1F")
                                                   for st in tuner.steps))
    for cinnabar, sailable in ((2, False), (4, True)):
        ex = Explorer(random.Random(9), game=g, world=w)
        s = _sevii_save(g, cinnabar).state(nav, ("TwoIsland", 39, 9))
        assert ex._sailable(s, tuner) is sailable


def test_an_objective_no_harbor_can_see_a_way_to_still_takes_the_ferry():
    """Groudon's chamber deep in Mt. Ember has no way on foot that the map shows from any
    harbor (the explorer finds it as it goes): that's no reason to put it aside."""
    from firered_ai.world import World
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    nav = Navigator(w, g)
    groudon = next(c for c in checklist.CHECKS if c.key == "legend_groudon")
    save = _sevii_save(g, 4)
    save.var("MAP_SCENE_ONE_ISLAND_POKEMON_CENTER_1F", 6)
    ex = Explorer(random.Random(9), game=g, world=w)
    assert ex._sailable(save.state(nav, ("PowerPlant", 10, 10)), groudon)


def test_raising_the_bench_skips_trainers_far_too_weak():
    """With the strongest at the League's level, Viridian Forest's Lv10 bug catchers aren't worth
    crossing Kanto for (the probe after stretch 5 spent 7000 presses getting nothing that way)."""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    save = Save(g)
    nav = Navigator(w, g)
    s = save.state(nav, ("ViridianCity", 20, 20))
    every = nav.trainer_spots(s, lambda m: True, 70)
    worth = nav.trainer_spots(s, lambda m: True, 70, min_level=44)
    assert any(m == "ViridianForest" for m, _, _ in every)
    assert worth and not any(m == "ViridianForest" for m, _, _ in worth)
    assert all(g.trainers[g.trainer_ids[t]]["max_level"] >= 44 for t, _ in worth.values())


def league_save(g, beaten):
    """The story done up to Victory Road, the Route 22 rival beaten or still waiting."""
    save = Save(g)
    for o in story.STORY:
        if o.key == "reach_league":
            break
        save.satisfy(o.done)
        for kind, name, *v in SIDE_EFFECTS.get(o.key, []):
            if kind in ("flag", "var", "item"):
                getattr(save, kind)(name, *v) if kind != "item" else save.items.add(name)
    save.var("MAP_SCENE_ROUTE22", 4 if beaten else 3)
    return save


@pytest.mark.parametrize("beaten", [False, True])
def test_raising_the_bench_leaves_trainers_past_the_waiting_rival(beaten):
    """R47 own-team stretch 7: the Victory Road trainers drew the bench training from Cinnabar
    back up Route 22 into the rival it couldn't yet beat. Past him: only once he's beaten."""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    save = league_save(g, beaten)
    ex = Explorer(random.Random(0), game=g, world=w)
    s = save.state(ex.nav, ("CinnabarIsland", 12, 12))
    assert ex._past_rival(s, "VictoryRoad_1F") == (not beaten)
    assert not ex._past_rival(s, "PokemonMansion_3F")


def test_raising_the_bench_trains_near_a_pokemon_center_not_round_kanto():
    """R47 own-team stretch 9: from Cinnabar the bench walked 1,100 steps round Kanto to
    Seafoam's B4F (Lv37) after every heal; the Mansion's Lv34 is a short walk."""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    ex = Explorer(random.Random(0), game=g, world=w)
    s = league_save(g, False).state(ex.nav, ("CinnabarIsland", 12, 12))
    assert ex._bench_training_map(s, 64) in ("PokemonMansion_1F", "PokemonMansion_2F", "PokemonMansion_3F")


def test_raising_the_bench_keeps_at_it_until_the_bench_stalls():
    """R47 own-team stretch 10: training took 60% of presses and the story the rest, and the
    story's walk to Route 22 won the tug of war. With only the bench lagging it trains every
    press, until the bench goes BENCH_STALL presses without gaining Exp."""
    from firered_ai import explorer as X
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    ex = Explorer(random.Random(0), game=g, world=w)
    s = league_save(g, False).state(ex.nav, ("PokemonMansion_1F", 10, 10))
    s.flags = bytearray(s.flags)
    s.flags[g.flags["HACK_PARTY_EXP_SHARE"] // 8] |= 1 << (g.flags["HACK_PARTY_EXP_SHARE"] % 8)
    s.flags = bytes(s.flags)
    from firered_ai.ram import Mon
    mk = lambda lv: Mon(level=lv, hp=100, max_hp=100, species=3)  # noqa: E731
    s.party = [mk(64), mk(64), mk(38)]
    assert ex._raising_bench(s)
    ex.t += X.BENCH_STALL
    assert not ex._raising_bench(s)  # no level in all that time: the story's turn again
    s.party = [mk(64), mk(64), mk(39)]
    assert ex._raising_bench(s)  # a level: back at it
    ex.t += X.BENCH_STALL - 1
    s.party = [mk(64), mk(64), Mon(level=39, hp=100, max_hp=100, species=3, exp=70_000)]
    assert ex._raising_bench(s)  # Exp. without a level counts too: high levels come slowly
    s.party = [mk(50), mk(50), mk(30)]
    assert not ex._raising_bench(s)  # the strongest still short of the League: ordinary training


def test_tops_up_only_at_a_nurse_in_this_town_that_still_heals():
    """R47 own-team stretch 10: with Viridian's nurse given up on, the top-up headed north for
    Pewter's, a step onto Route 2 (no town) handed back to the story's walk south, and it went
    back and forth across the border for 10,000 presses."""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    ex = Explorer(random.Random(0), game=g, world=w)
    s = league_save(g, False).state(ex.nav, ("ViridianCity", 20, 5))
    from firered_ai.ram import Mon
    s.party = [Mon(level=64, hp=200, max_hp=200, species=3), Mon(level=40, hp=0, max_hp=100, species=3)]
    assert ex._wants_top_up(s)
    ex.heal_fails[ex.nav.id_by_name["ViridianCity_PokemonCenter_1F"]] = 3
    assert not ex._wants_top_up(s)


def test_does_not_chat_with_the_settings_scientist_outside_the_checks():
    """R47 own-team stretch 14: after the setting checks it bumped into the Viridian scientist
    on its way out, and A after A picked LEVEL CAP and YES: the run went on with caps off."""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    save = league_save(g, False)
    ex = Explorer(random.Random(0), game=g, world=w)
    s = save.state(ex.nav, ("ViridianCity_PokemonCenter_1F", 12, 3))
    spots = [sp for ts in ex.nav.talk_spots(s, "ViridianCity_PokemonCenter_1F", ["EventScript_LevelCap"]) for sp in ts]
    assert (12, 3, "RIGHT") in spots
    assert ex._settings_ahead(s, 12, 3, "RIGHT")
    assert not ex._settings_ahead(s, 12, 3, "LEFT")
    nurse = [sp for ts in ex.nav.talk_spots(s, "ViridianCity_PokemonCenter_1F", ["Nurse"]) for sp in ts]
    assert nurse and not any(ex._settings_ahead(s, *sp) for sp in nurse)


def test_training_and_the_story_take_turns_not_alternate_press_by_press(monkeypatch):
    """R47 own-team stretch 14: at Diglett's Cave's stairs the training way (up) and the story's
    way (down) were one step apart, and a coin each press flipped it for 90,000 presses."""
    from firered_ai import explorer as X
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    save = league_save(g, True)
    ex = Explorer(random.Random(3), game=g, world=w)
    s = save.state(ex.nav, ("CinnabarIsland", 12, 12))
    monkeypatch.setattr(ex, "_wants_training", lambda s: True)
    monkeypatch.setattr(ex, "_raising_bench", lambda s: False)
    monkeypatch.setattr(ex, "_train", lambda s: X.Action(("UP",), 1, 1, "train"))
    monkeypatch.setattr(ex, "_story", lambda s: X.Action(("DOWN",), 1, 1, "story"))
    tags = []
    for _ in range(1200):
        ex.queue.clear()
        tags.append(ex.next(s).tag)
    runs, last = [], None
    for tag in tags:
        if tag in ("train", "story"):
            if tag == last:
                runs[-1] += 1
            else:
                runs.append(1)
                last = tag
    assert {"train", "story"} <= set(tags)
    assert min(runs[:-1]) >= X.GOAL_TURN // 2, runs
    # Raising the bench still trains all the time.
    monkeypatch.setattr(ex, "_raising_bench", lambda s: True)
    ex.goal_turn = ("story", ex.t + X.GOAL_TURN)
    ex.queue.clear()
    assert ex.next(s).tag == "train"


def test_walking_again_into_a_known_wall_closes_a_box_first():
    """R47 own-team stretch 16: the Vermilion nurse's YES/NO stayed open, unseen, and the
    bot pressed DOWN into it for 900 presses: the step was counted as a wall, and the way
    out of the Pokémon Center still went through it."""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    ex = Explorer(random.Random(0), game=g, world=w)
    s = league_save(g, True).state(ex.nav, ("VermilionCity_PokemonCenter_1F", 7, 4))
    ex.next(s)
    ex.queue.clear()
    m = ex.mem(s.map_id)
    m.blocked.add((7, 4, "DOWN"))
    m.misses[(7, 4, "DOWN")] = 17
    ex.t += 100  # long after arriving
    ex.last_move = (s.map_id, 7, 4, "DOWN")
    ex._observe(s)
    assert [a.tag for a in ex.queue] == ["text"] and ex.queue[0].buttons in (("B",), ("A",))
    # The box closed, the step works: no wall after all.
    ex.queue.clear()
    ex.last_move = (s.map_id, 7, 4, "DOWN")
    ex._observe(league_save(g, True).state(ex.nav, ("VermilionCity_PokemonCenter_1F", 7, 5)))
    assert (7, 4, "DOWN") not in m.blocked


def test_a_turn_that_starts_with_a_walk_lasts_until_it_is_walked():
    """R47 own-team probe: the story's 60-press turn ran out in the Saffron gate, training walked
    back to Cinnabar, and in 18,000 presses Celadon was never reached."""
    from firered_ai import explorer as X
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    ex = Explorer(random.Random(0), game=g, world=w)
    s = league_save(g, True).state(ex.nav, ("VermilionCity", 20, 20))
    assert ex._turn_length(s) == X.GOAL_TURN  # no walk planned
    plan = [("VermilionCity", 20, 20 - i, "UP") for i in range(400)]
    ex.nav.plan, ex.nav.plan_at = plan, {p[:3]: i for i, p in enumerate(plan)}
    assert ex._turn_length(s) == X.GOAL_TURN + X.GOAL_TURN_PER_STEP * 400
    ex.nav.plan_at[("VermilionCity", 20, 20)] = 390
    assert ex._turn_length(s) == X.GOAL_TURN + X.GOAL_TURN_PER_STEP * 10


def test_training_on_a_walled_door_tile_paces_in_not_out_of_the_door(monkeypatch):
    """R47 own-team probe: on the Mansion's door tile all three ways in were counted as walls
    (presses a text box swallowed), and pacing took the only one left, out of the door, and the
    way back in, for good."""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    ex = Explorer(random.Random(0), game=g, world=w)
    s = league_save(g, True).state(ex.nav, ("PokemonMansion_1F", 8, 33))
    monkeypatch.setattr(ex, "_training_map", lambda s: "PokemonMansion_1F")
    m = ex.mem(s.map_id)
    m.blocked |= {(8, 33, "UP"), (8, 33, "LEFT"), (8, 33, "RIGHT")}
    for _ in range(20):
        a = ex._train_world(s)
        assert a is not None and a.buttons[0] in ("UP", "LEFT", "RIGHT")
    # The fallback pacing (grass learned from battles) doesn't step out of the door either.
    ex.grass[s.map_id] = {(8, 33)}
    monkeypatch.setattr(ex, "_train_world", lambda s: None)
    monkeypatch.setattr(ex, "_fight_trainers", lambda *a, **k: None)
    for _ in range(20):
        a = ex._train(s)
        assert a is None or a.buttons[0] != "DOWN"


def test_rematch_levels_follow_the_story_and_the_catch_up():
    """VS Seeker rematch parties unlock with the story (src/vs_seeker.c), and before the eighth
    badge the hack raises them to 5 under the next Gym Leader's strongest."""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    ex = Explorer(random.Random(0), game=g, world=w)
    colton = next(r for r in g.p["rematches"] if g.trainers[r["parties"][0]]["id"] == "BUG_CATCHER_COLTON")
    vr = next(r for r in g.p["rematches"] if g.trainers[r["parties"][0]]["id"] == "COOLTRAINER_NAOMI")
    save = league_save(g, True)  # 8 badges, Celadon and Fuchsia seen, not the Hall of Fame
    for f in ("GOT_VS_SEEKER", "WORLD_MAP_CELADON_CITY", "WORLD_MAP_FUCHSIA_CITY"):
        save.flag(f)
    s = save.state(ex.nav, ("VictoryRoad_1F", 4, 12))
    assert ex._rematch_level(s, colton["parties"]) == g.trainers[colton["parties"][3]]["max_level"]
    assert ex._rematch_level(s, vr["parties"]) == 56
    early = Save(g)
    early.flag("GOT_VS_SEEKER")
    for i in range(3):
        early.flag(f"BADGE0{i + 1}_GET")
    s = early.state(ex.nav, ("Route3", 10, 10))
    lvl = ex._rematch_level(s, colton["parties"])
    assert lvl == max(g.trainers[colton["parties"][1]]["max_level"], g.next_gym_level(s) - 5)
    s.vs_seeker_charge = 100
    assert not ex._has_vs_seeker(s)  # not in the bag


def test_vs_seeker_spots_are_beside_a_trainer_and_reach_the_most():
    """The VS Seeker is used next to a rematch trainer (whoever answers can be walked to: Victory
    Road 1F's south entrance has one in range across a ledge), where it reaches the most."""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    ex = Explorer(random.Random(0), game=g, world=w)
    ex.nav = Navigator(w, g)
    trainers = [(1, 5, 2, 56), (2, 14, 6, 56)]  # Naomi and Rolando: 9 apart, no tile reaches both
    spots = ex._seek_spots("VictoryRoad_1F", trainers)
    assert spots and all(any(abs(x - t[1]) + abs(y - t[2]) == 1 for t in trainers) for _m, x, y in spots)
    close = [(1, 5, 2, 56), (2, 9, 4, 56)]
    both = ex._seek_spots("VictoryRoad_1F", close)
    assert both
    for mp, x, y in both:
        assert any(abs(x - t[1]) + abs(y - t[2]) == 1 for t in close)
        assert all(abs(x - t[1]) <= 7 and abs(y - t[2]) <= 5 for t in close)
    one = ex._seek_spots("VictoryRoad_1F", trainers[:1])
    assert one and all(abs(x - 5) + abs(y - 2) == 1 for _m, x, y in one)
    assert not ex._seek_spots("VictoryRoad_1F", trainers, skip=spots | one) & spots


def test_evolution_items_pick_the_stone_and_the_form_that_adds_types():
    """A Vulpix gets a Fire Stone; an Eevee the form whose type the team lacks; a Slowpoke none
    (it also evolves by leveling up). The R47 own-team stretches took a Vulpix to Lv. 64."""
    from firered_ai.ram import Mon
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    ex = Explorer(random.Random(0), game=g, world=w)
    ids = {n: int(k) for k, n in g.p["species"].items()}

    def state(*names):
        s = GameState(True, 0, 0, 0, 0)
        s.party = [Mon(level=40, hp=1, max_hp=1, species=ids[n], personality=i + 1) for i, n in enumerate(names)]
        return s

    assert ex._evo_choice(state("VENUSAUR", "VULPIX")) == (2, "FIRE_STONE")
    assert ex._evo_choice(state("SLOWPOKE")) is None
    assert ex._evo_choice(state("VENUSAUR", "BLASTOISE")) is None
    # Grass/Poison and Water on the team: an Eevee shouldn't be a Leafeon or Vaporeon.
    _p, stone = ex._evo_choice(state("VENUSAUR", "BLASTOISE", "EEVEE"))
    assert stone not in ("LEAF_STONE", "WATER_STONE")
    ex.evo_given_up.add((2, "FIRE_STONE"))
    assert ex._evo_choice(state("VENUSAUR", "VULPIX")) is None


def test_the_celadon_store_sells_more_evolution_items_from_the_fifth_badge():
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    ex = Explorer(random.Random(0), game=g, world=w)
    save = Save(g)
    s = save.state(Navigator(w, g), ("CeladonCity", 10, 10))
    before = ex._mart_items(s, "CeladonCity_DepartmentStore_4F")
    assert g.item("FIRE_STONE") in before and g.item("RAZOR_CLAW") not in before
    save.flag("BADGE05_GET")
    s = save.state(Navigator(w, g), ("CeladonCity", 10, 10))
    after = ex._mart_items(s, "CeladonCity_DepartmentStore_4F")
    assert g.item("RAZOR_CLAW") in after and after[:len(before)] == before


def fly_save(g, hm02=True):
    """The story done up to the League and every Kanto town visited (the R48 own-team saves),
    HM02 or not."""
    save = league_save(g, True)
    for town in g.p["fly"]["towns"]:
        save.flag(town["flag"])
    return save, ({"tm_hm": [(g.p["fly"]["item"], 1)]} if hm02 else {"tm_hm": []})


def test_fly_data_lands_on_real_maps_and_flies_from_the_party_menu():
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    f = g.p["fly"]
    assert f["action"] == 20  # CURSOR_OPTION_FIELD_MOVES (18) + FIELD_MOVE_FLY (2)
    towns = {t["mapsec"]: t for t in f["towns"]}
    assert [11, 6] in towns["CELADON_CITY"]["cells"] and towns["INDIGO_PLATEAU"]["map"] == "IndigoPlateau_Exterior"
    for t in f["towns"]:
        assert t["map"] in w.maps and t["flag"] in g.flags
    assert "Route23" in f["maps"] and "VictoryRoad_1F" not in f["maps"]


def test_a_long_trip_flies_once_hm02_and_the_thunder_badge_are_had():
    """Viridian to Celadon's Dept. Store: 526 steps on foot, 67 from where a flight lands. (From
    Route 23 it took about 4000 presses on foot in the R48 own-team run.)"""
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    goal = lambda m, x, y: m == "CeladonCity_DepartmentStore_4F"  # noqa: E731
    for hm02 in (True, False):
        ex = Explorer(random.Random(0), game=g, world=w)
        save, bag = fly_save(g, hm02)
        s = save.state(ex.nav, ("ViridianCity", 26, 27))
        s.bag.update(bag)
        a = ex._nav_to(s, "stone", goal)
        if hm02:
            assert a.tag == "fly" and ex.flying["town"]["mapsec"] == "CELADON_CITY"
        else:
            assert a.tag == "move" and ex.flying is None
    # A short walk doesn't fly: Celadon's own streets to its store.
    ex = Explorer(random.Random(0), game=g, world=w)
    save, bag = fly_save(g)
    s = save.state(ex.nav, ("CeladonCity", 48, 12))
    s.bag.update(bag)
    assert ex._nav_to(s, "stone", goal).tag == "move"


def test_the_fly_map_cursor_steps_to_the_town_and_presses_a():
    g, w = Game.load("firered_qol_hard"), World.load("firered_qol_hard")
    ex = Explorer(random.Random(0), game=g, world=w)
    town = next(t for t in g.p["fly"]["towns"] if t["mapsec"] == "CELADON_CITY")
    ex.flying = {"town": town, "t": 0, "tried": set(), "chosen": False}
    s = GameState(True, 0, 0, 0, 0)
    s.ui_screen, s.fly_cursor = "fly_map", (2, 4)
    a = ex._fly(s)
    assert a.buttons == ("RIGHT",) and a.hold <= 2  # a longer press moves the cursor two squares
    s.fly_cursor = (11, 4)
    assert ex._fly(s).buttons == ("DOWN",)
    s.fly_cursor = (11, 6)
    assert ex._fly(s).buttons == ("A",) and ex.flying["chosen"]
    # The party menu: FLY on this member's list, or B and the next member.
    ex.flying = {"town": town, "t": 0, "tried": set(), "chosen": False, "slot": 0}
    s.ui_screen, s.party_actions, s.party_action_cursor = "party_actions", (0, 20, 1, 3, 2), 0
    assert ex._fly(s).buttons == ("DOWN",)
    s.party_actions = (0, 1, 3, 2)
    assert ex._fly(s).buttons == ("B",) and 0 in ex.flying["tried"]
