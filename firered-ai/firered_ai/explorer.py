"""How the playtester decides what to press. No learning: rules plus randomness.

Overworld:
- Head for ground it hasn't stood on, preferring to keep going straight.
- When nothing new is next to it, walk (by the shortest known path) back
  to the nearest tile with an untried direction.
- When a map is used up, leave through a known exit, preferring the exits
  to maps it has seen least.
- When a step doesn't move it, press B once (to close any text) and try
  again; if it still doesn't move, the way is blocked. Walls are forgotten
  at the start of each session and when the story moves on, because some
  are scripts (Oak stopping you leaving Pallet Town) that go away later. The first time it
  bumps into something, it presses A at it (people, signs, items, doors,
  HM obstacles).
- Now and then it opens the START menu and pokes around.

Healing: when the party is healed right after it talks to someone (Mom, a
Pokémon Center nurse), it remembers that spot. When the party's HP drops
below 40%, or its attacks are out of PP, it walks back there through the
maps it knows and talks again.

Battle (with a game profile): FIGHT and the move that does the most damage
against the opponent (power, same-type bonus, type chart, accuracy). When
one of ours faints, send in the next that can fight. Run from wild battles
below half HP; sometimes throw a Poké Ball; now and then a random press so
other battle menus get used. After a level-up, no B for a while (it would
cancel an evolution).

Training: when the strongest Pokémon is more than TRAIN_MARGIN levels under
the next Gym Leader's strongest, and healthy: with the world map, challenge
the nearest trainer still to beat (not far stronger than the team), outside
gyms first, then the next gym's; when none are left, walk in the last grass
on the way to the next checklist item (wild Pokémon are stronger there).
Without the world map, walk in grass where wild battles have started before.
At a gym, its trainers come before the leader. The bench is raised too, until the
weakest is BENCH_MARGIN levels under that leader: in the hack that's with Party
Exp. Share, which the playtester switches on at the Viridian City scientist (the
level caps still hold the team back, so the bosses aren't any easier for it).

The checklist (with the world map): nearly all the time, work on the first
checklist item not yet done (checklist.py: the story's objectives, with the
hack's features to try slotted in): walk there by the shortest way the world
map knows (navigate.py), talk to the people or step on the tiles it names,
and press A at Cut trees, rocks and water on the way. After trying a hack
feature it waits to see it work (a flag, an item, a battle starting); one
that doesn't after a few tries is reported. An item not done after
STORY_BUDGET presses (CHECK_BUDGET for hack checks) is put aside for a while,
so a stuck tester looks around instead of walking into the same wall.
Exploring on its own is only for when nothing on the list can be reached.
With the world map, healing goes to the nearest Pokémon Center and training
to the nearest grass.

Errands (without the world map): holding a story item (Oak's Parcel, the
S.S. Ticket...), head for the map that needs it (ERRANDS), through exits it
knows.

Outside the overworld (title screen, text, menus): A and B.
"""

from __future__ import annotations

import random
from collections import deque
from types import SimpleNamespace
from dataclasses import dataclass, field

from . import boulders as boulders_mod, checklist, story, team
from .navigate import OBSTACLE_TRIES, Navigator, boulder_puzzle
from . import ram
from .ram import GameState
from .world import DIRS, LAND_ENCOUNTERS, WALL, WATER_ENCOUNTERS

DIRS = {"UP": (0, -1), "DOWN": (0, 1), "LEFT": (-1, 0), "RIGHT": (1, 0)}
FORGET_EVERY = 200  # at most this often, forget walls when the story flags change
HEAL_BELOW = 0.4  # go back to a known healing spot when the party's HP is below this
TOP_UP_BELOW = 0.85  # in a town with a Pokémon Center: heal below this (or anyone fainted or out of a move)
RUN_BELOW = 0.5  # run from wild battles when the party's HP is below this
HEAL_SEEN_WITHIN = 15  # a full heal this many presses after talking to someone: they heal
TRAIN_MARGIN = 2  # train until the strongest Pokémon is this close to the next Gym Leader's level
TRAIN_HP = 0.6  # only go training with at least this much HP
# The whole team, not just the strongest: train until the weakest is this close to the next Gym
# Leader's (the League's) level. A person doesn't take a Lv5 Magikarp and a Lv30 Raticate beside
# three at the cap to the Route 22 rival (R47 own-team stretch 5: 2 wins in 72 tries).
BENCH_MARGIN = 5
EXP_SHARE_FLAG = "HACK_PARTY_EXP_SHARE"
BENCH_WILD_UNDER = 6  # raise the bench on wild Pokémon at least this far under the strongest
BENCH_TRAINER_UNDER = 20  # raising the bench, skip trainers this far under the strongest
BENCH_MAP_TRIES = 200  # the strongest maps tried for a way there (all of them, once per badge and 5 levels)
BENCH_STALL = 3000  # presses without the weakest gaining Exp. before it stops raising the bench
BENCH_STALL_LEAGUE = 8000  # ...with all eight badges: the League isn't worth a try with a bench 20 under
BENCH_STEPS_PER_LEVEL = 100  # steps to a training map worth a level of its wild Pokémon
EXP_SHARE_PRESSES = 4000  # presses spent trying to switch Party Exp. Share on before giving up
# Teaching TMs (reusable in the hack): one that makes a Pokémon's moves hit the types this much
# better, through START, the Bag and the TM Case. R47 own-team stretch 5 carried Earthquake, Fire
# Blast and Rock Tomb to the League untaught, with a Grass-only Venusaur and a Fighting-only Machamp.
TEACH_GAIN = 1.10
TEACH_PRESSES = 400  # presses for one lesson before giving it up
STARTMENU_POKEMON, STARTMENU_BAG = 1, 2  # src/start_menu.c
ITEMS_POCKET, KEY_ITEMS_POCKET = 0, 1
POKE_BALLS_POCKET = 2
HM_FIRST_ITEM = 339  # ITEM_HM01: the TM Case lists HMs first, then TMs, each by number
# A sixth team member: buy Poké Balls at a mart when out of them, and throw them (off the battle
# menus) at wild Pokémon that bring a type the team doesn't have. R47 own-team stretch 5 went
# to the League with five, two of them Raticate, and no Poké Balls at all.
BALLS = (("ULTRA_BALL", 1200), ("GREAT_BALL", 600), ("POKE_BALL", 200))  # best first, with prices
BUY_BALLS = 10
SHOP_CLOSES = 4  # overworld reads in a row that end a shopping trip
FLY_COST = 80  # a flight (START, the party, FLY, the map, the flight) against tiles walked
FLY_PRESSES = 150  # presses a flight may take before giving it up
FLY_CACHE = 5000
LEAGUE_ROOMS = ("PokemonLeague_LoreleisRoom", "PokemonLeague_BrunosRoom", "PokemonLeague_AgathasRoom",
                "PokemonLeague_LancesRoom", "PokemonLeague_ChampionsRoom")  # presses a flight-or-walk choice for one map and goal is kept
FLY_REST = 3000  # presses without flying after one that didn't work
EVO_PRESSES = 200  # presses using an evolution item may take before giving it up
# Healing items: stocked for the League (Indigo Plateau's clerk sells Full Restores, Max Potions
# and Revives), used between its rooms and on a strong member low in a trainer battle. The R48
# own-team League probe walked into Bruno's room with one of five standing.
HEALS = (("FULL_RESTORE", 3000, None), ("MAX_POTION", 2500, None), ("HYPER_POTION", 1200, 200),
         ("SUPER_POTION", 700, 50))  # name, price, HP it restores (None: all)
REVIVES = (("MAX_REVIVE", 4000), ("REVIVE", 1500))
STOCK = (("REVIVE", 1500, 5), ("FULL_RESTORE", 3000, 4), ("MAX_POTION", 2500, 4))  # all at Indigo Plateau
HEAL_SHOP_REST = 6000  # presses between stocking trips
HEAL_USE_PRESSES = 200  # presses one use of a healing item may take
BATTLE_HEALS = 3  # healing items used in one battle at most
BATTLE_HEAL_BELOW = 0.35  # a strong member under this share of its HP gets one
LEAGUE_HEAL_BELOW = 0.7  # between League rooms, members under this share of their HP get one
MATCHUP_SWITCH_BELOW = 0.6  # a damage race this badly lost: switch to one that wins it
EVO_TRIPS = 2  # shopping trips for one evolution item before giving it up
EVO_MONEY_LEFT = 0  # money kept back when buying an evolution item: none (blackouts halve it; R48 own1 never had 4100)
SHOP_PRESSES = 1500  # presses for one shopping trip before giving it up
EVO_SHOP_PRESSES = 6000  # an evolution item's trip: Celadon from Indigo on foot took ~4000 (R48 own1)
# Rebuilding the team (team.py): after losses to one League room (or with two of one family on a
# full team), send the member that does worst against it to the PC and catch one that does better.
REBUILD_LOSSES = 2  # losses to one League room before rethinking the team
REBUILD_CATCH_PRESSES = 12_000  # presses looking for the newcomer before settling for any catch
REBUILD_PC_PRESSES = 1500  # presses for the PC: walking there, the menus, depositing
REBUILD_REST = 20_000  # presses after a rebuild (done or given up) before planning another
REBUILD_REACH_PRESSES = 4000  # presses to reach the catch's map before trying another map
REFILL_REST = 2000  # presses between plans to fill an empty place on the team
BAD_MAP_REST = 60_000  # presses a catch map that couldn't be reached is left out of plans
# Leading with the weakest: with Party Exp. Share on, a Pokémon that battles gets full Exp. and the
# rest half (the hack's getexp), so raising the bench goes twice as fast with the one raised in front.
PARTY_SWITCH = 1  # CURSOR_OPTION_SWITCH: the party menu's SWITCH
PARTY_SHIFT = 10  # CURSOR_OPTION_SHIFT: the battle's party menu's SHIFT
BATTLE_POKEMON = 2  # the action menu: FIGHT, BAG / POKéMON, RUN
SWITCH_TRAIN_PRESSES = 30  # presses a first-turn switch may take before fighting on
LEAD_PRESSES = 300  # presses one change of lead may take before giving it up
LEAD_REST = 3000  # presses between changes of lead (or after one that didn't work)
PC_DEPOSIT = 1  # the PC's menu: WITHDRAW, DEPOSIT, MOVE, MOVE ITEMS, SEE YA
STORAGE_PARTY, STORAGE_CLOSE = 1, 6  # the boxes' cursor: the party's area, and its CLOSE BOX
CATCH_TRIES = 12  # balls thrown at one wild Pokémon before fighting it instead
CATCH_UNDER = 30  # catch only wild Pokémon at most this far under the strongest
TRAINER_LEVEL_MARGIN = 3  # challenge trainers whose strongest is at most this many levels above ours
TRAINER_LOSSES = 2  # losses to one trainer before leaving them alone for a while
TRAIN_SHARE = 0.6  # share of overworld presses spent training (the rest keep exploring)
MANSION_DEPTH = 6  # most statue presses the Mansion planner tries in a row
# Seagallop ports in the ferry menu's order (SEAGALLOP_VERMILION_CITY ... SEAGALLOP_SEVEN_ISLAND).
HARBORS = ("VermilionCity", "OneIsland_Harbor", "TwoIsland_Harbor", "ThreeIsland_Harbor", "FourIsland_Harbor",
           "FiveIsland_Harbor", "SixIsland_Harbor", "SevenIsland_Harbor")
ERRAND_SHARE = 0.6  # share of overworld presses spent heading for an errand's destination
ERRAND_STEPS = 400  # presses to spend at an errand's destination before it counts as tried
NO_B_AFTER_LEVEL_UP = 80  # presses without B after a battle with a level-up (B cancels evolution)
# Training and the story take the overworld in turns of this many presses, not press by press:
# R47 own-team stretch 14 stood at Diglett's Cave's stairs for 90,000 presses, the training way
# to the Mansion one step up them and the story's way to Celadon one step back down.
GOAL_TURN = 60
# VS Seeker rematches (src/vs_seeker.c): the hack's way to grind. A rematch party unlocks with each
# of these (its index in the rematch table); the game brings the last one unlocked.
REMATCH_GATES = ("GOT_VS_SEEKER", "WORLD_MAP_CELADON_CITY", "WORLD_MAP_FUCHSIA_CITY", "SYS_GAME_CLEAR",
                 "SYS_CAN_LINK_WITH_RS")
SEEK_RANGE = (7, 5)  # trainers this far across and up or down hear it (IsTrainerVisibleOnScreen)
SEEK_PRESSES = 150  # a use of the VS Seeker through the Bag, given up after this many presses
SEEK_CLOSES = 8  # B presses after a use: its messages and the trainers' answers
CHARGE_BATTLES = 6  # wild battles in a VS Seeker charge's 100 steps of grass, about
# Rematch battles per trainer in range per use: 70% want one (src/vs_seeker.c), and some are
# lost (gone off the map, or swum away). The A/B probe from the Mansion save had 7 battles from
# 13 uses on Route 21 North, which still trained slower than the Mansion's wild Pokémon.
REMATCH_ANSWER = 0.56
REMATCH_PARTY = 2  # Pokémon in a rematch party, about
STEPS_PER_WILD = 15  # steps in grass per wild battle, about
REMATCH_COST = 1.5  # wild battles' time a rematch takes with no recharge (the use, the walk), about
REMATCH_CHARGES = 10  # charges a trip to a rematch map is spread over
REMATCH_TRIP = 40  # with no recharge (R48), rematches a trip to a rematch map is spread over
TRAINER_EXP = 1.5  # a trainer's Pokémon give half again as much Exp. as a wild one
CHARGE_RANGE = 15  # tiles from a rematch trainer that charging the VS Seeker paces in
REMATCH_REST = 3000  # presses a rematch map is passed over after none of its trainers was in reach
REACH_LIMIT = 40_000  # tiles searched for a way to a rematch trainer before calling it out of reach
SEEK_QUIET = 3  # uses from one spot with nobody answering before trying another
# ...and a turn that starts with a walk lasts until it's walked: a 60-press story turn ran out at
# the Saffron gate, training walked back to Cinnabar, and Celadon was never reached in 18,000.
GOAL_TURN_PER_STEP = 2  # presses per step of the way there (wild battles, turns, doors)
GOAL_TURN_MAX = 3000
STORY_SHARE = 0.95  # share of overworld presses spent on the checklist (the rest: a look around)
STORY_BUDGET = 3000  # presses on one story objective before putting it aside for a while
CHECK_BUDGET = 1500  # the same for a hack feature check
CHECK_GIVE_UP = 2  # a hack check put aside this many times is dropped as out of reach
WALKER_WAITS = 6  # presses into a walker not counted as misses, before they are
ARRIVAL_PRESSES = 10  # presses after arriving on a map that can't be misses (a map's preview screen)
STORY_REST = 1500  # presses an objective stays put aside

# FireRed's item-gated story: holding the item, go to one of these maps.
ERRANDS = [
    ("OAKS_PARCEL", ["PalletTown_ProfessorOaksLab"]),
    ("SS_TICKET", ["VermilionCity", "SSAnne_Exterior"]),
    ("BIKE_VOUCHER", ["CeruleanCity_BikeShop"]),
    ("TEA", ["Route5_SouthEntrance", "Route6_NorthEntrance", "Route7_EastEntrance", "Route8_WestEntrance"]),
    ("SILPH_SCOPE", ["PokemonTower_6F", "PokemonTower_7F"]),
    ("POKE_FLUTE", ["Route12", "Route16"]),
    ("GOLD_TEETH", ["FuchsiaCity_WardensHouse"]),
    ("LIFT_KEY", ["RocketHideout_Elevator", "RocketHideout_B4F"]),
    ("CARD_KEY", ["SilphCo_5F", "SilphCo_7F", "SilphCo_9F", "SilphCo_11F"]),
    ("SECRET_KEY", ["CinnabarIsland_Gym"]),
]
REVERSE = {"UP": "DOWN", "DOWN": "UP", "LEFT": "RIGHT", "RIGHT": "LEFT"}


@dataclass
class Action:
    buttons: tuple[str, ...]
    hold: int = 8
    wait: int = 16
    tag: str = ""  # what it was for: move, interact, battle, menu, text, catch

    def to_json(self):
        return [list(self.buttons), self.hold, self.wait, self.tag]

    @classmethod
    def from_json(cls, a):
        return cls(tuple(a[0]), a[1], a[2], a[3])


@dataclass
class MapMemory:
    visited: set = field(default_factory=set)  # (x, y)
    blocked: set = field(default_factory=set)  # (x, y, dir)
    misses: dict = field(default_factory=dict)  # (x, y, dir) -> failed tries
    waits: dict = field(default_factory=dict)  # (x, y, dir) -> presses into a walker
    interacted: set = field(default_factory=set)  # (x, y, dir)
    exits: dict = field(default_factory=dict)  # (x, y, dir) -> map id it leads to

    def untried(self, x, y):
        out = []
        for d, (dx, dy) in DIRS.items():
            if (x, y, d) in self.blocked or (x, y, d) in self.exits:
                continue
            if (x + dx, y + dy) not in self.visited:
                out.append(d)
        return out


# Rocket Hideout lift: VAR_ELEVATOR_FLOOR (3 B1F, 2 B2F, 0 B4F) -> where its floor menu's
# cursor starts (B1F, B2F, B4F, EXIT).
LIFT_MENU_POS = {3: 0, 2: 1, 0: 2}


def tap(buttons, wait=20, tag=""):
    return Action(tuple(buttons), 6, wait, tag)


class MansionOnly:
    """An `avoid` set for World.route that holds every press leaving the Pokémon Mansion's
    floors for anywhere else (it's asked "(map, x, y, direction) in avoid?")."""

    def __init__(self, world):
        self.world = world

    def __contains__(self, press) -> bool:
        m, x, y, d = press
        r = self.world._step(self.world.maps[m], x, y, d, True)
        return r is not None and not r[0].startswith("PokemonMansion")


def here_on_plan(nav, s) -> bool:
    """Standing on the navigator's plan: off it, the walk left reads as the whole plan, and a
    flight looks shorter than the few steps it really is."""
    return (nav.name(s.map_id), s.x, s.y) in nav.plan_at


class Explorer:
    def __init__(self, rng: random.Random | None = None, map_visits=None, interact_prob=0.02, menu_prob=0.003,
                 catch_prob=0.35, game=None, world=None):
        self.rng = rng or random.Random()
        self.game = game  # the game profile: moves, types, gym levels, items (optional)
        self.maps: dict[tuple[int, int], MapMemory] = {}
        self.map_visits = map_visits if map_visits is not None else {}  # map id -> visits (all workers)
        self.interact_prob = interact_prob
        self.menu_prob = menu_prob
        self.catch_prob = catch_prob
        self.queue: deque[Action] = deque()
        self.ferry_from = None
        self.last_move = None  # (map, x, y, dir)
        self.retrying = False
        self.heading = self.rng.choice(list(DIRS))
        self.was_in_battle = False
        self.flags_seen = None
        self.flags_last = None  # the flags the last read had (see _observe)
        self.steps_since_forget = 0
        self.t = 0  # presses so far
        # Healing: where talking to someone healed the party (Mom, a Pokémon Center
        # nurse), per map: (x, y, facing). Learned by noticing it happen.
        self.heal_spots: dict[tuple[int, int], tuple[int, int, str]] = {}
        self.heal_fails: dict[tuple[int, int], int] = {}
        self.last_talk = None  # (map, x, y, facing, press)
        self.prev_hp = None
        self.prev_party = 0
        self.heal_attempt = None  # press when it last talked at a healing spot
        self.run_cooldown = 0
        self.grass: dict[tuple[int, int], set] = {}  # map -> tiles where wild battles started
        self.errand_steps: dict[str, int] = {}
        self.no_b_until = 0
        self.battle_levels = None  # party levels when the current battle started
        self.fainted_seen = 0
        # Story: the world map and a navigator over it (when the game has one).
        self.nav = Navigator(world, game) if world is not None and game is not None else None
        self.objective: str | None = None  # the story objective being worked on
        self.story_presses: dict[str, int] = {}
        self.story_due: dict[str, int] = {}  # objective -> presses at which it's next put aside
        # Presses the last story decision queued (a talk's four A presses), for that objective's
        # budget: counting only the decisions let Oak's Lab take 4000 presses of talk, a softlock.
        self.story_queued: tuple[str | None, int] = (None, 0)
        self.story_rest: dict[str, int] = {}  # objective -> press until which it's put aside
        self.story_target: dict[str, int] = {}  # objective -> which of its people to talk to next
        self.story_stalls: dict[str, int] = {}  # objective -> times it was put aside
        self._nurses = None
        self.train_maps: dict = {}  # (checklist item, its map) -> where to train for it
        self.trainer_target = None  # (trainer, press) when it last challenged one
        self.trainer_losses: dict[str, int] = {}
        self.trainer_rest: dict[str, int] = {}  # trainer -> press until which it's left alone
        # The checklist: hack checks this worker has settled (passed, failed, or out of reach),
        # the try being verified now, watches in progress, and what happened, for the tester.
        self.checked: set[str] = set()
        self.check_tries: dict[str, int] = {}
        self.wrong_switches: dict[str, int] = {}  # toggle check -> tries that switched another setting
        self.pending: dict | None = None
        self.exp_share_presses = 0  # presses spent going to switch Party Exp. Share on
        self.lesson: dict | None = None  # the TM being taught: slot, item, move, personality, started
        self.lessons_given_up: set = set()  # (personality, item) that didn't take
        self.lesson_plan_key = None  # what the last plan was worked out from (party moves, TMs)
        self.shopping: dict | None = None  # the ball being bought: item, how many, started
        self.shop_trips = 0
        self.throws = 0  # balls thrown this battle
        self.legend_catch = None  # --legend-assist: the legend's species, to catch with a Master Ball
        self.area_until = 0  # --area-assist: until this press, explore where it was put (no training or story)
        self.bench_progress = None  # (bench Exp., press it last grew) while raising the bench
        self.goal_turn = None  # ("train" or "story", until press): whose turn the overworld is
        self.seeking: dict | None = None  # a use of the VS Seeker under way
        self.leading: dict | None = None  # a change of lead under way: who, and how far it's got
        self.lead_rest = 0  # press before which the lead isn't changed again
        self.rebuild: dict | None = None  # a team change under way: who goes, what to catch, where
        self.rebuild_rest = 0  # press before which no rebuild is planned
        self.rebuilt: set[int] = set()  # personalities a rebuild brought in: not sent away again
        self.bad_catch_maps: dict[str, int] = {}  # catch map -> press until which it's left out
        self.league_room: str | None = None  # the League room of the battle under way
        self.league_losses: dict[str, int] = {}  # League room -> losses there since the last rebuild
        self.flying = None  # flying to a town: {"town", "t", "slot", "tried", "chosen"}
        self.fly_cache: dict = {}  # (map, goal key) -> (town or None, press it's good until)
        self.fly_checked = None  # (map, goal key) the last flight-or-walk choice was made for
        self.fly_rest_until = -1
        self.flights = 0
        self.evo_use = None  # using an evolution item from the Bag: {"item", "personality", "t", ...}
        self.heal_use = None  # using a healing item from the Bag, out of battle: {"item", "personality", ...}
        self.battle_heal = None  # using one in battle: {"item", "personality", "count", "t"}
        self.battle_heals = 0  # healing items used this battle
        self.switched_vs: set[int] = set()  # foes (personality) switched away from this battle
        self.heal_shop_rest = 0
        self.evo_trips: dict = {}  # evolution item -> shopping trips for it
        self.evo_given_up: set = set()  # (personality, item) the game wouldn't use
        self.seek_quiet: dict = {}  # (map, x, y) -> uses there in a row nobody answered
        self.rematch_rest: dict = {}  # rematch map -> press until which it's passed over
        self.watching: dict[str, int] = {}  # watch key -> press its `after` became true
        self.watch_prev: dict[str, bool] = {}
        self.story_prev: dict[str, bool] = {}
        self.field_tries: dict = {}  # obstacle tile -> (kind, tries), this visit to its map
        self.field_map = None
        self.landed = False  # the last step jumped a ledge
        self.arrived_t = -ARRIVAL_PRESSES - 1  # when the player last arrived on a new map
        self.seen_map = None
        self.notes: list[str] = []  # team changes and such, for the log and the stats
        self.events: list[dict] = []  # {"key", "result": pass/fail/unreached, "detail"}

    def new_session(self) -> None:
        """Forget walls (keep layouts and exits): the next start may be further into the game."""
        self.lesson = None
        self.shopping = None
        self.seeking = None
        self.rebuild = None
        self.leading = None
        self.league_room = None
        self.fly_cache.clear()
        self.forget_walls()
        self.queue.clear()
        self.last_move = None
        self.retrying = False
        self.was_in_battle = False
        self.errand_steps.clear()
        if self.nav is not None:  # a fresh load: cleared obstacles are back
            self.nav.obstacle_tries.clear()
            self.nav.plan_key = None

    def forget_walls(self) -> None:
        """Some walls are scripts that stop the player (Oak at the edge of Pallet Town)
        and go away as the story moves on, so they shouldn't be remembered forever."""
        for m in self.maps.values():
            m.blocked.clear()
            m.misses.clear()
            m.interacted.clear()
        self.steps_since_forget = 0

    def mem(self, map_id) -> MapMemory:
        return self.maps.setdefault(map_id, MapMemory())

    # --- learning from the last step -----------------------------------------

    def _close_button(self) -> str:
        """B closes text and menus, but cancels an evolution: right after a level-up, use A."""
        return "A" if self.t < self.no_b_until else "B"

    def _talk(self, map_id, x, y, facing, presses: int = 3) -> None:
        """Press A at what's in front, then A a few more times: that reads the text and
        answers YES (a nurse asks "Shall I heal?"; B would mean no)."""
        self.last_talk = (map_id, x, y, facing, self.t)
        self.queue.append(tap(("A",), 30, "interact"))
        for _ in range(presses):
            self.queue.append(tap(("A",), 40, "talk"))

    def _learn_healing(self, s: GameState) -> None:
        """Notice the party being healed right after talking to someone, and remember where."""
        live = [mon for mon in s.party if not mon.is_egg]
        hp = s.hp_fraction if live else None
        talk = self.last_talk
        if (hp is not None and self.prev_hp is not None and not s.in_battle and talk is not None
                and self.prev_hp < 0.95 and hp >= 0.999 and len(s.party) == self.prev_party
                and talk[0] == s.map_id and self.t - talk[4] <= HEAL_SEEN_WITHIN):
            self.heal_spots[s.map_id] = talk[1:4]
            self.heal_fails.pop(s.map_id, None)
        self.prev_hp = hp
        self.prev_party = len(s.party)

    def _observe(self, s: GameState) -> None:
        if not s.valid:
            self.last_move = None
            return
        self._learn_healing(s)
        if s.map_id != self.seen_map:
            # Arrived, however: the step into a door is often lost in the fade (no valid state),
            # so the step itself can't be relied on to say so. Pattern Bush's preview then walled
            # the way to Outcast Island, and the worker sailed from harbor to harbor.
            if self.seen_map is not None:  # not where a session starts: no preview there
                self.arrived_t = self.t
            self.seen_map = s.map_id
        m = self.mem(s.map_id)
        m.visited.add((s.x, s.y))
        if self.last_move is None:
            return
        map_id, x, y, d = self.last_move
        self.last_move = None
        if s.in_battle:
            if not s.trainer_battle and s.map_id == map_id:
                self.grass.setdefault(s.map_id, set()).add((s.x, s.y))  # a wild battle: grass (or water, a cave)
            return
        if s.map_id != map_id or (s.x, s.y) != (x, y):
            # A step that worked wipes that tile's misses for the direction. A tap that only
            # turned the player (a short press towards a new direction) counts as a miss, and
            # those would otherwise add up over many visits until open ground looks walled in.
            self.mem(map_id).misses.pop((x, y, d), None)
            self.mem(map_id).waits.pop((x, y, d), None)
            self.mem(map_id).blocked.discard((x, y, d))
            self.retrying = False
            # Landing from a ledge (two tiles in one step) swallows the next press, and the player
            # faces down: Route 4's ledges back towards Mt. Moon once read as a wall that way.
            self.landed = s.map_id == map_id and abs(s.x - x) + abs(s.y - y) == 2
            if s.map_id != map_id:
                self.arrived_t = self.t
                self.mem(map_id).exits[(x, y, d)] = s.map_id
                self.map_visits[s.map_id] = self.map_visits.get(s.map_id, 0) + 1
            return
        if self.landed:
            self.landed = False
            return
        if self.t - self.arrived_t <= ARRIVAL_PRESSES:
            # Just arrived: some maps open on a full-screen preview (Pattern Bush, Viridian Forest)
            # that swallows presses for seconds. They once walled the only way to Outcast Island.
            return
        key = (x, y, d)
        dx, dy = DIRS[d]
        tx, ty = x + dx, y + dy
        if any((o[1], o[2]) != (o[3], o[4]) and abs(o[3] - tx) + abs(o[4] - ty) <= 1
               for o in getattr(s, "objects", ())):
            # Someone away from their own tile, there or next to it: a walker pacing through
            # (Kindle Road's black belts), or a trainer who walked up (there only until the map
            # loads again). Not a wall, for a few presses: a walker the player stands in the way
            # of can't move on either, so after that it counts like anyone else.
            waits = m.waits[key] = m.waits.get(key, 0) + 1
            if waits <= WALKER_WAITS:
                return
        if key in m.blocked:
            # Walked into a step already counted as a wall: whatever chose it thinks there's a
            # way through. A box the state can't see (the Vermilion nurse's YES/NO after "We hope
            # you excel!") swallows the d-pad: R47 own-team stretch 16 pressed DOWN into it for
            # 900 presses. Close it: if the step then works, it's no wall after all.
            m.misses[key] = m.misses.get(key, 0) + 1
            self.queue.append(tap((self._close_button(),), 20, "text"))
            return
        m.misses[key] = m.misses.get(key, 0) + 1
        if m.misses[key] >= 2:
            m.blocked.add(key)
            self.retrying = False
            if self.nav is not None:
                self.nav.plan_key = None  # find a way around it
            if all((x, y, dd) in m.blocked for dd in DIRS):
                # Walled in on all sides: really a screen that swallows the d-pad (the
                # nickname screen, a menu). START jumps to OK on the naming screen.
                for dd in DIRS:
                    m.blocked.discard((x, y, dd))
                    m.misses.pop((x, y, dd), None)  # or the next turn-only tap blocks it again at once
                self.queue.extend([tap(("START",), 40, "escape"), tap(("A",), 60, "escape")])
                self.queue.extend([tap((self._close_button(),), 30, "escape") for _ in range(4)])
            elif key not in m.interacted:
                m.interacted.add(key)
                if not self._settings_ahead(s, x, y, d):
                    self._talk(s.map_id, x, y, d)
        else:
            # Maybe a text box was open: close it and try the same step again.
            self.retrying = True
            self.queue.append(tap((self._close_button(),), 20, "text"))
            self.queue.append(Action((d,), tag="move"))

    # --- choosing -------------------------------------------------------------

    def next(self, s: GameState) -> Action:
        self.t += 1
        self._observe(s)
        if s.valid and not s.in_battle:
            self.field_order = [mon.personality for mon in s.party]
        self.steps_since_forget += 1
        if s.valid and s.flags:
            # The story moved on (an event, a badge, a gift...): paths may have opened.
            if self.flags_seen is not None and s.flags != self.flags_seen and self.steps_since_forget >= FORGET_EVERY:
                self.forget_walls()
            self.flags_seen = s.flags
        # A read in the middle of the battle start's save-block copy (it runs past the end of a
        # frame) comes back garbled for that one read: a map like Battle Colosseum and hundreds
        # of flags flipped, the round 2 Champion's among them. Act on flags only once two reads
        # in a row agree.
        steady = s.valid and s.flags and s.flags == self.flags_last
        self.flags_last = s.flags if s.valid else None
        if steady and self.nav is not None:
            self._follow_up(s)
        if s.valid and s.forget_moves and self.game is not None:
            self.queue.clear()  # fight presses left over would pick for it
            return self._forget_move(s)
        if s.naming:
            # START jumps to OK, A takes the name as it is. The battle's B presses only deleted
            # letters: a caught Rattata's nickname held the R48 lead probe for 1,800 presses.
            self.queue.clear()
            return tap(("START",) if self.t % 2 else ("A",), 30, "name")
        if s.evolving:
            # A only: B cancels it. A Magikarp rode to Lv37 unevolved, the battle's B (meant for a
            # bag or party screen over the battle) landing on its evolution (R47 own-team stretch 6 probe).
            self.queue.clear()
            return tap(("A",), 30, "evolve")
        if self.queue and self.queue[0].tag == "ferry" and s.valid and s.map_id != self.ferry_from:
            # Landed: the rest of the ferry presses would talk to this harbor's sailor and sail again.
            self.queue = deque(a for a in self.queue if a.tag != "ferry")
        if self.queue:
            a = self.queue.popleft()
            if a.tag == "move" and s.valid:
                self.last_move = (s.map_id, s.x, s.y, a.buttons[0])
            return a
        if not s.valid:
            return tap(("A",) if self.rng.random() < 0.8 else ("START",), 30, "text")
        self._watch_league(s)
        if s.in_battle:
            return self._battle(s)
        self._after_trainer(s)
        if self.was_in_battle and self.battle_levels is not None:
            if [m.level for m in s.party] > self.battle_levels:  # leveled up: an evolution may follow
                self.no_b_until = self.t + NO_B_AFTER_LEVEL_UP
        self.was_in_battle = False
        self.battle_levels = None
        if self.lesson is not None:
            a = self._teach(s)
            if a is not None:
                return a
        if self.flying is not None:
            a = self._fly(s)
            if a is not None:
                return a
        if self.shopping is not None:
            a = self._shop(s)
            if a is not None:
                return a
        if self.evo_use is not None:
            a = self._use_evo_item(s)
            if a is not None:
                return a
        if self.seeking is not None:
            a = self._seek(s)
            if a is not None:
                return a
        if self.rng.random() < self.menu_prob and self.t >= self.no_b_until:
            self._menu_excursion()
            return self.queue.popleft()
        if self.heal_use is not None or (self.pending is None and s.ui_screen == "overworld"
                                         and self._plan_league_heal(s)):
            a = self._use_heal(s)
            if a is not None:
                return a
        if self._needs_healing(s):
            a = self._go_heal(s)
            if a is not None:
                return a
        # A team change under way has the PC: a shopping trip planned in its messages pressed B
        # on the storage menu every fourth press, and the game ran out of windows (R48 own-team
        # stretch 7, a vanilla leak: that menu's window isn't freed on B).
        free = (self.pending is None and s.ui_screen == "overworld" and self.t >= self.area_until
                and (self.rebuild or {}).get("stage") not in ("deposit", "leave_pc"))
        if free and self._plan_heal_shopping(s):
            a = self._shop(s)
            if a is not None:
                return a
        if free and self._plan_lesson(s):
            a = self._teach(s)
            if a is not None:
                return a
        if free and self._plan_evolution(s):
            a = self._use_evo_item(s) if self.evo_use is not None else self._shop(s)
            if a is not None:
                return a
        if free and self._plan_shopping(s):
            a = self._shop(s)
            if a is not None:
                return a
        if self.rebuild is not None or (self.pending is None and s.ui_screen == "overworld"
                                        and self._plan_rebuild(s)):
            a = self._rebuild_step(s)
            if a is not None:
                return a
        if self.leading is not None or (self.pending is None and s.ui_screen == "overworld"
                                        and self._plan_lead(s)):
            a = self._lead(s)
            if a is not None:
                return a
        if self.pending is None and self._wants_exp_share(s):
            a = self._switch_exp_share_on(s)
            if a is not None:
                return a
        turn = self.goal_turn[0] if self.goal_turn is not None and self.t < self.goal_turn[1] else None
        exploring = self.t < self.area_until
        if not exploring and self._wants_training(s) and (self._raising_bench(s) or turn == "train"
                                        or (turn is None and self.rng.random() < TRAIN_SHARE)):
            a = self._train(s)
            if a is not None:
                if turn is None:
                    self.goal_turn = ("train", self.t + self._turn_length(s))
                return a
        story_turn = turn is None and self._wants_training(s)  # the coin said story: the story's turn
        if self.nav is not None:
            if self.pending is not None:
                return Action((), 0, 30, "wait")  # let the last try show what it did
            if not exploring and self.rng.random() < STORY_SHARE:
                queued = len(self.queue)
                a = self._story(s)
                if story_turn:
                    self.goal_turn = ("story", self.t + (self._turn_length(s) if a is not None else GOAL_TURN))
                if a is not None:
                    self.story_queued = (self.objective, max(0, len(self.queue) - queued))
                    return a
        else:
            a = self._errand(s)
            if a is not None:
                return a
        if (self.rng.random() < self.interact_prob * (3 if exploring else 1)
                and not self._settings_ahead(s, s.x, s.y, self.heading)):
            self.last_talk = (s.map_id, s.x, s.y, self.heading, self.t)
            return tap(("A",), 30, "interact")
        d = self._direction(s)
        if d is None:
            return tap((self.rng.choice(["A", "B"]),), 20, "text")
        self.heading = d
        self.last_move = (s.map_id, s.x, s.y, d)
        return Action((d,), tag="move")

    def _direction(self, s: GameState) -> str | None:
        m = self.mem(s.map_id)
        here = (s.x, s.y)
        options = m.untried(*here)
        if options:
            return self.heading if self.heading in options else self.rng.choice(options)
        path = self._path_to(m, here, lambda t: bool(m.untried(*t)))
        if path:
            return path[0]
        # This map looks explored. Now and then, try a wall again (it may have
        # been a person, or a script that has since gone) rather than an exit.
        if m.blocked and self.rng.random() < 0.25:
            m.blocked.discard(self.rng.choice(sorted(m.blocked)))
            path = self._path_to(m, here, lambda t: bool(m.untried(*t)))
            if path is not None:
                return path[0] if path else self._direction(s)
        # Head for an exit, least-visited destination first.
        exits = sorted(m.exits.items(), key=lambda e: (self.map_visits.get(e[1], 0), self.rng.random()))
        for (x, y, d), _dest in exits:
            if (x, y) == here:
                return d
            path = self._path_to(m, here, lambda t, x=x, y=y: t == (x, y))
            if path:
                return path[0]
        # Nothing known: forget a few walls (people move) and wander.
        if m.blocked and self.rng.random() < 0.2:
            m.blocked.discard(self.rng.choice(sorted(m.blocked)))
        return self.rng.choice(list(DIRS))

    # --- healing ----------------------------------------------------------------

    def _needs_healing(self, s: GameState) -> bool:
        live = [mon for mon in s.party if not mon.is_egg and mon.hp > 0]
        if not live or not (self.heal_spots or self.nav is not None):
            return False
        out_of_pp = self.game is not None and not any(self.game.has_damaging_pp(mon) for mon in live)
        return s.hp_fraction < HEAL_BELOW or out_of_pp or self._wants_top_up(s) or self._trainee_down(s)

    def _trainee_down(self, s: GameState) -> bool:
        """The one the bench is being raised for is fainted or nearly: it gets nothing like that
        (a fainted lead is passed over), and the rest of the team's HP hides it. A Mankey caught
        at low HP fainted in its first battle and gained nothing for 3,000 presses on Victory
        Road, until a blackout took it to a nurse (R48 own-team rebuild probe)."""
        if self.game is None or not self._flag(s, EXP_SHARE_FLAG) or not self._bench_lags(s):
            return False
        team = [m for m in s.party if not m.is_egg]
        weakest = min(team, key=lambda m: m.level)
        return weakest.hp * 3 < weakest.max_hp

    def _wants_top_up(self, s: GameState) -> bool:
        """Passing through a town with a Pokémon Center, a person heals anyone hurt, fainted or out
        of a move, not only a party nearly down. A Venusaur took on the Route 22 rival at 88 HP
        with SolarBeam out of PP, next door to the Viridian nurse (R47 own-team stretch 4)."""
        if self.nav is None or self.game is None or not self.nav.knows(s.map_id):
            return False
        team = [m for m in s.party if not m.is_egg]
        hurt = (s.hp_fraction < TOP_UP_BELOW or any(m.hp == 0 for m in team)
                or any(self.game.move_score(m, k, None) == -1.0 and k < len(m.moves) and m.moves[k]
                       and self.game.moves.get(m.moves[k], {}).get("power", 0) > 0
                       for m in team for k in range(4)))
        if not hurt:
            return False
        if self._nurses is None:
            self._nurses = self.nav.nurse_spots()
        here = self.nav.name(s.map_id)
        # Only a nurse in this town that still heals: with Viridian's given up on, the top-up
        # walked on north to Pewter's, and a step onto Route 2 (no town) handed back to the
        # story, which walked back south: 10,000 presses on the border (R47 own-team stretch 10).
        usable = {k[0] for k in self._nurses
                  if self.heal_fails.get(self.nav.id_by_name.get(k[0]), 0) < 3}
        return any(m == here or m.split("_PokemonCenter")[0] == here for m in usable)

    def _map_route(self, start, goals) -> list | None:
        """Maps to walk through (by known exits) to reach one of `goals`."""
        prev = {start: None}
        q = deque([start])
        while q:
            cur = q.popleft()
            if cur in goals:
                route = []
                while cur is not None:
                    route.append(cur)
                    cur = prev[cur]
                return route[::-1]
            for dest in set(self.mem(cur).exits.values()):
                if dest not in prev:
                    prev[dest] = cur
                    q.append(dest)
        return None

    def _travel(self, s: GameState, goal_maps: set) -> Action | None:
        """One step towards the nearest of `goal_maps`, through exits it knows. None if there's
        no known way, or it's already there."""
        route = self._map_route(s.map_id, goal_maps)
        if route is None or len(route) == 1:
            return None
        m = self.mem(s.map_id)
        here = (s.x, s.y)
        doors = [(ex, ey, d) for (ex, ey, d), dest in m.exits.items() if dest == route[1]]
        for ex, ey, d in doors:
            if (ex, ey) == here:
                self.last_move = (s.map_id, s.x, s.y, d)
                return Action((d,), tag="move")
        for ex, ey, _d in doors:
            path = self._path_to(m, here, lambda t, ex=ex, ey=ey: t == (ex, ey))
            if path:
                self.last_move = (s.map_id, s.x, s.y, path[0])
                return Action((path[0],), tag="move")
        return None

    # --- the story ------------------------------------------------------------------

    def _nav_to(self, s: GameState, key, goal) -> Action | None:  # noqa: C901
        """One press along the world map's way to a tile where goal(map, x, y) holds."""
        here = self.nav.name(s.map_id)
        if self.field_map != here:
            # Trees and rocks grow back whenever a map loads: count the tries at them per
            # visit, or a tree cut on five trips (and walked round) reads as one that won't go.
            self.field_map = here
            self.field_tries = {k: v for k, v in self.field_tries.items() if k[0] != here}
        r = self.nav.step(s, key, goal, self.t, avoid=lambda: self.nav.avoid_from(self.maps))
        if r is None:
            if self.fly_checked != (here, key, None) and not getattr(s, "field_locked", False):
                self.fly_checked = (here, key, None)
                cached = self.fly_cache.get((here, key, None))
                if cached is not None and self.t < cached[1]:
                    town = cached[0]
                else:
                    town = self._fly_choice(s, goal, no_walk=True)
                    self.fly_cache[(here, key, None)] = (town, self.t + FLY_CACHE)
                if town is not None:
                    self.flying = {"town": town, "t": self.t, "tried": set(), "chosen": False, "from": here}
                    return self._fly(s)
            return None
        if self.fly_checked != (here, key) and not getattr(s, "field_locked", False) and here_on_plan(self.nav, s):
            self.fly_checked = (here, key)
            # Worked out once per map and goal for a while: each try routes from every town, and
            # goals that take turns (pacing for a catch, the nurse between) asked again and again.
            cached = self.fly_cache.get((here, key))
            if cached is not None and self.t < cached[1]:
                town = cached[0]
            else:
                town = self._fly_choice(s, goal)
                self.fly_cache[(here, key)] = (town, self.t + FLY_CACHE)
            if town is not None:
                self.flying = {"town": town, "t": self.t, "tried": set(), "chosen": False, "from": here}
                a = self._fly(s)
                if a is not None:
                    return a
        kind, d = r
        if kind == "use":  # a Cut tree, a rock, a boulder, water: face it and press A (YES)
            dx, dy = DIRS[d]
            target = (self.nav.name(s.map_id), s.x + dx, s.y + dy)
            what = self.nav.obstacles(s)[1].get(target, "water")
            _k, tries = self.field_tries.get(target, (what, 0))
            self.field_tries[target] = (what, tries + 1)
            if (tries + 1 >= OBSTACLE_TRIES and what in checklist.FIELD_MOVES and what != "EventScript_StrengthBoulder"
                    and checklist.is_hack(self.game)):
                key, title = checklist.FIELD_MOVES[what]
                if key not in self.checked:
                    self._event(key, "fail", f"Pressed A at it {tries + 1} times at {target[0]} ({target[1]}, "
                                             f"{target[2]}) with the HM in the bag and the badge, and it stayed.")
            # Two pages of text, then YES: a press can land while text prints and only
            # finish it, so allow spares (spare A's after the tree falls do nothing).
            self._talk(s.map_id, s.x, s.y, d, presses=6)
            return tap((d,), 10, "use")
        self.last_move = (s.map_id, s.x, s.y, d)
        return Action((d,), tag="move")

    def current_objective(self, s: GameState):
        if self.nav is None or not s.valid or not s.flags:
            return None
        return checklist.current(s, self.game, checked=self.checked)

    # --- the checklist: trying things and checking they worked ------------------------

    def _event(self, key: str, result: str, detail: str = "") -> None:
        self.checked.add(key)
        self.events.append({"key": key, "result": result, "detail": detail})

    def _follow_up(self, s: GameState) -> None:
        """Every press: see whether the last try worked, keep an eye on the watches,
        notice field moves working and story objectives getting done."""
        g = self.game
        p = self.pending
        if p is not None and p["verify"] == "toggle" and not s.in_battle:
            self._follow_up_toggle(s, p)
        elif p is not None and (not s.in_battle or p["verify"] in ("battle", "double")):
            c = checklist.BY_KEY[p["key"]]
            worked = {"done": lambda: c.done(s, g), "battle": lambda: s.in_battle,
                      "double": lambda: s.in_battle and bool(s.battle_type & 1),
                      "visit": lambda: not self.queue,
                      "toggle": lambda: not self.queue and self._flag(s, c.flag) != p["before"]}[c.verify]()
            if worked:
                self.pending = None
                if c.verify == "toggle" and not p.get("restoring"):
                    # It flipped: talk again to put it back as the run's rules had it.
                    self.check_tries[c.key] = 0
                    self._try_check(s, c, p["facing"], restoring=True)
                else:
                    self._event(c.key, "pass")
            elif self.t - p["t"] > checklist.VERIFY_WITHIN and not self.queue:
                self.pending = None
                tries = self.check_tries[c.key] = self.check_tries.get(c.key, 0) + 1
                if tries >= checklist.TRIES:
                    what = {"done": "it didn't happen", "battle": "no battle started",
                            "double": "no double battle started",
                            "toggle": f"{c.flag} didn't change", "visit": "it didn't finish"}[c.verify]
                    self._event(c.key, "fail", f"Tried {tries} times ({c.why}): {what}.")
        if self.t % 5:
            return
        hack = checklist.is_hack(g)
        for w in checklist.WATCHES if hack else ():
            now = w.after(s, g)
            if now and self.watch_prev.get(w.key) is False and w.key not in self.checked:
                self.watching[w.key] = self.t
            self.watch_prev[w.key] = now
            start = self.watching.get(w.key)
            if start is None:
                continue
            if w.expect(s, g):
                del self.watching[w.key]
                self._event(w.key, "pass")
            elif self.t - start > w.within:
                del self.watching[w.key]
                self._event(w.key, "fail", f"{w.within} presses after it, still nothing ({w.why}).")
        here = (self.nav.name(s.map_id), s.x, s.y)
        tried = self.field_tries.pop(here, None)
        if hack and tried is not None and tried[0] in checklist.FIELD_MOVES:
            key = checklist.FIELD_MOVES[tried[0]][0]
            if key not in self.checked:
                self._event(key, "pass")
        for c in checklist.CHECKS if hack else ():
            # A journey (round 2) is walked as story steps, not tried and watched: it passes when it's done.
            if c.journey and c.key not in self.checked and c.done(s, g):
                self._event(c.key, "pass")
        for o in story.STORY:
            now = o.done(s, g)
            if now and self.story_prev.get(o.key) is False:
                self.events.append({"key": o.key, "result": "pass", "detail": ""})
            self.story_prev[o.key] = now

    def _follow_up_toggle(self, s: GameState, p: dict) -> None:
        """A setting switch: after the presses that reach its YES/NO, press A one at a time
        until the flag flips (messages can run a page longer or shorter), then close the
        rest of the conversation with B (which can only answer NO from there on)."""
        c = checklist.BY_KEY[p["key"]]
        tidy = [tap(("B",), 40, "check") for _ in range(3)]
        others = [o for o in checklist.CHECKS if o.verify == "toggle" and o.flag != c.flag]
        wrong = next((o for o in others if self._flag(s, o.flag) != p["others"].get(o.flag)), None)
        if wrong is not None and not p.get("fixing"):
            # The wrong option got picked and switched another setting: put that one back
            # first (without counting it as that check's result), then try this one again.
            self.queue.clear()
            self.queue.extend(tidy)
            self.check_tries[c.key] = self.check_tries.get(c.key, 0) + 1
            self.wrong_switches[c.key] = self.wrong_switches.get(c.key, 0) + 1
            self._try_check(s, wrong, p["facing"], restoring=True)
            self.pending["fixing"] = c.key  # the check it interrupted
            return
        if self._flag(s, c.flag) != p["before"]:
            self.queue.clear()  # that A answered YES: no more
            self.queue.extend(tidy)
            self.pending = None
            if p.get("fixing"):
                # Put back. The check it interrupted gets tried again, unless that was its last try.
                was = p["fixing"]
                if self.check_tries.get(was, 0) >= checklist.TRIES:
                    self._fail_toggle(checklist.BY_KEY[was], self.check_tries[was])
                return
            if p.get("keep"):
                return  # switched on for good: the team's own choice, not a check
            if p["restoring"]:
                self._event(c.key, "pass")
            else:
                # It flipped: talk again to put it back as the run's rules had it.
                self.check_tries[c.key] = 0
                self._try_check(s, c, p["facing"], restoring=True)
            return
        if self.queue:
            return
        if "option" in p and not p.get("picked"):
            # Pick the row from the menu itself: wait for it to open, then move the cursor
            # there by reading it. (Downs pressed before it opens are lost, and an A meant for
            # the third row then picks the first.) Until it opens, no A: talking to nobody
            # shouldn't turn into A presses that start another conversation.
            if s.multichoice_open and 0 <= s.menu_cursor < 8:
                if s.menu_cursor != p["option"]:
                    self.queue.append(tap(("DOWN" if p["option"] > s.menu_cursor else "UP",), 20, "check"))
                else:
                    p["picked"] = True
                    self.queue.append(tap(("A",), 40, "check"))
                return
            if self.t - p["t"] <= checklist.VERIFY_WITHIN:
                return
        elif p["a_left"] > 0:
            p["a_left"] -= 1
            self.queue.append(tap(("A",), 40, "check"))
            return
        if self.t - p["t"] <= checklist.VERIFY_WITHIN:
            return
        self.pending = None
        self.queue.extend(tidy)
        if p.get("keep"):
            return  # not switched this time: _switch_exp_share_on comes back to it
        tries = self.check_tries[c.key] = self.check_tries.get(c.key, 0) + 1
        if tries < checklist.TRIES:
            if p["restoring"]:  # keep trying to put it back, not to switch it again
                self._try_check(s, c, p["facing"], restoring=True)
            return
        if p.get("fixing"):
            self._event(c.key, "fail", f"Another check switched {c.flag} by mistake, and switching it back didn't "
                                       f"work. This run's rules are now different.")
        elif p["restoring"]:
            self._event(c.key, "fail", f"It switched {c.flag}, but switching it back didn't work after {tries} "
                                       f"tries ({c.why}). This run's rules are now different.")
        else:
            self._fail_toggle(c, tries)

    def _fail_toggle(self, c, tries) -> None:
        wrong = self.wrong_switches.get(c.key, 0)
        note = (f" {wrong} of the tries switched a different setting instead (put back each time): the "
                "playtester probably picked the wrong option in the menu.") if wrong else ""
        self._event(c.key, "fail", f"Tried {tries} times ({c.why}): {c.flag} didn't change.{note}")

    def mid_setting(self) -> bool:
        """A setting is switched and not yet put back (or being put back). A save state taken now
        holds the wrong rules, and the next session's check flips them the other way and "restores"
        that: R47 own-team stretch 5 went on with level caps off, Lv67 to 70 against a Lv64 cap."""
        p = self.pending
        return p is not None and p["verify"] == "toggle"

    def _on_map(self, s, d) -> bool:
        """A step in direction d stays on this map's walkable ground (not out of a door)."""
        if self.nav is None or not self.nav.knows(s.map_id):
            return True
        dx, dy = DIRS[d]
        m = self.nav.world.maps[self.nav.name(s.map_id)]
        c = m.cell(s.x + dx, s.y + dy)
        return c is not None and not c & WALL and self.nav.world._exit_from_warp(m, s.x, s.y, d) is None

    def _turn_length(self, s) -> int:
        """A turn of the overworld: GOAL_TURN presses, plus the walk the plan just made."""
        nav = self.nav
        here = (nav.name(s.map_id), s.x, s.y) if nav is not None else None
        if nav is None or nav.plan is None or here not in nav.plan_at:
            return GOAL_TURN
        left = len(nav.plan) - nav.plan_at[here]
        return min(GOAL_TURN_MAX, GOAL_TURN + GOAL_TURN_PER_STEP * left)

    def _settings_ahead(self, s, x, y, facing) -> bool:
        """Standing at (x, y) facing the person who switches a game setting (the Viridian
        scientist: LEVEL CAP, EXP. SHARE, DIFFICULTY). Talking to him with A after A picks the
        first row and answers YES: R47 own-team stretch 14 bumped into him on its way out after
        the setting checks, and went on with level caps off. Only the checks talk to him."""
        if self.nav is None or facing is None:
            return False
        parts = {part for c in checklist.CHECKS if c.verify == "toggle" for st in c.steps for part in st.talk}
        here = self.nav.name(s.map_id)
        return any((x, y, facing) in spots for spots in self.nav.talk_spots(s, here, sorted(parts)))

    def _reads_menus(self) -> bool:
        lay = self.game.layout if self.game is not None else {}
        return all(k in lay for k in ("g_tasks", "multichoice_task", "s_menu"))

    def _flag(self, s, name) -> bool:
        n = self.game.flags.get(name)
        return n is not None and bool(s.flag(n))

    def _try_check(self, s, c, facing, restoring=False) -> Action:
        """Face them and do the check's presses; then wait and see whether it worked."""
        self.pending = {"key": c.key, "verify": c.verify, "t": self.t, "facing": facing, "restoring": restoring,
                        "before": self._flag(s, c.flag) if c.flag else None, "a_left": checklist.TOGGLE_A_PRESSES,
                        "others": {o.flag: self._flag(s, o.flag) for o in checklist.CHECKS if o.verify == "toggle"}}
        self.last_talk = (s.map_id, s.x, s.y, facing, self.t)
        if restoring:  # straight after the first conversation, from the queue
            self.queue.append(tap((facing,), 10, "check"))
        # The first A starts the conversation: give its message and menu time to appear. A settings
        # menu (toggle) comes after a two-line question ("I look after the LEVEL CAP, EXP. SHARE and
        # DIFFICULTY. Which one?" since R44), so it gets longer: Down pressed while the text is still
        # printing is lost, and the A meant for the third option picks the first.
        first = 320 if c.verify == "toggle" else 180
        if c.verify == "toggle" and self._reads_menus():
            # Only the A that starts the conversation: the row is picked off the menu's own cursor.
            self.pending["option"] = c.macro.count("DOWN")
            self.queue.append(tap(("A",), 60, "check"))
            return tap((facing,), 10, "check")
        self.queue.extend(tap((b,), first if i == 0 else 40, "check") for i, b in enumerate(c.macro))
        return tap((facing,), 10, "check")

    def _story(self, s: GameState) -> Action | None:
        """One press towards the current checklist item, or None to look around."""
        if not self.nav.knows(s.map_id):
            return None
        resting = {k for k, until in self.story_rest.items() if until > self.t}
        o = checklist.current(s, self.game, skip=resting, checked=self.checked)
        self.objective = o.key if o else None
        if o is None:
            return None
        key, queued = self.story_queued
        self.story_queued = (None, 0)
        n = self.story_presses[o.key] = self.story_presses.get(o.key, 0) + 1 + (queued if key == o.key else 0)
        long = o.part == "story" or getattr(o, "journey", False)  # round 2: Victory Road and five battles
        # The post-game's checks are trips (One Island to Mt. Ember's depths took 1600 presses, to
        # Outcast Island a ferry and a long surf): the story's budget, though still dropped in the end.
        far = long or getattr(o, "post_game", False)
        budget = STORY_BUDGET if far else CHECK_BUDGET
        if n >= self.story_due.setdefault(o.key, budget):
            self.story_due[o.key] = n + budget
            # Not getting anywhere: put it aside, look around, and come back to it later.
            self.story_rest[o.key] = self.t + STORY_REST
            self.story_stalls[o.key] = self.story_stalls.get(o.key, 0) + 1
            if not long and self.story_stalls[o.key] >= CHECK_GIVE_UP:
                self._event(o.key, "unreached", f"Couldn't get it done in {n} presses.")
            return None
        here = self.nav.name(s.map_id)
        steps = [st for st in o.steps if st.when(s, self.game)]
        if here.startswith("PokemonMansion"):
            inside = o.key == "secret_key" or any(st.map.startswith("PokemonMansion") for st in steps)
            a = self._mansion_switch(s, here, steps if inside else None)
            if a is not None:
                return a
        if boulder_puzzle(self.nav.world.maps[here]):
            a = self._boulder_puzzle(s, here, steps)
            if a is not None:
                return a
        if here.startswith("RocketHideout"):
            a = self._hideout_lift(s, here, o.key)
            if a is not None:
                return a
        if o.key == "badge3" and here == "VermilionCity_Gym":
            a = self._trash_cans(s, here)
            if a is not None:
                return a
        if o.key.startswith("badge") and steps and steps[0].map.endswith("_Gym"):
            gym = steps[0].map  # the gym's trainers first, then the leader
            a = self._fight_trainers(s, lambda m: m == gym, gym)
            if a is not None:
                return a
        for st in steps:
            a = self._story_step(s, o, st, here)
            if a == "explore":
                return None
            if a is not None:
                return a
        a = self._via_puzzle(s, here, steps)
        if a is not None:
            return a
        if not here.startswith("PokemonMansion") and any(st.map.startswith("PokemonMansion") for st in steps):
            # No way on foot because the statues' doors are shut as things stand: go in,
            # and _mansion_switch works out which statues to press.
            a = self._nav_to(s, ("enter", "PokemonMansion_1F"), lambda m, x, y: m == "PokemonMansion_1F")
            if a is not None:
                return a
        sevii = self.game.flags.get("WORLD_MAP_ONE_ISLAND")
        if ((o.post_game or getattr(o, "optional", False) or (sevii is not None and s.flag(sevii)))
                and here not in {st.map for st in steps}):
            # Islands, or Kanto from the islands (the Viridian checks, carried on from Two Island).
            return self._ferry(s, o)
        return None

    def _via_puzzle(self, s: GameState, here: str, steps) -> Action | None:
        """No way on foot because a boulder puzzle's barriers are up (Victory Road resets
        whenever you walk in from Route 23): head for the puzzle, where _boulder_puzzle
        takes over. Checked now and then, since it's a search over the whole world."""
        w, nav = self.nav.world, self.nav
        maps = {st.map for st in steps}
        key = (tuple(sorted(maps)), here)
        cached = getattr(self, "via_puzzle", None)
        if cached is None or cached[0] != key or self.t - cached[1] > 300:
            # Barriers only: an open that makes a way (Mt. Ember's cave) stays as it is.
            names = {e[0] for m in w.maps.values() if boulder_puzzle(m) for e in m.opens if e[2] and not e[1]}
            for n in names:
                nav.flag_override[n] = False  # every barrier down
            nav._cache_key = None
            try:
                blocked, _ = nav.obstacles(s)
                # Boulders too: they move (Mt. Ember's Ruby Path has no barriers, only boulders).
                blocked = {b for b in blocked if not boulder_puzzle(w.maps[b[0]])}
                way = w.route((here, s.x, s.y), lambda mp, x, y: mp in maps, surf=True, blocked=blocked)
            finally:
                for n in names:
                    nav.flag_override.pop(n, None)
                nav._cache_key = None
                nav.obstacles(s)
            target = next((st[0] for st in way or () if boulder_puzzle(w.maps[st[0]])), None)
            cached = self.via_puzzle = (key, self.t, target)
        target = cached[2]
        if target is None or target == here:
            return None
        return self._nav_to(s, ("enter", target), lambda mp, x, y: mp == target)

    @staticmethod
    def _after(w, last):
        """Where the last press of a route lands: (x, y)."""
        m, x, y, d = last
        r = w._step(w.maps[m], x, y, d, True)
        return (r[1], r[2]) if r else (x, y)

    def _mansion_switch(self, s: GameState, here: str, steps) -> Action | None:
        """The Pokémon Mansion's statues flip FLAG_POKEMON_MANSION_SWITCH_STATE, which opens
        some doors and shuts others. Can't reach the Secret Key as things stand, but could
        with the switch flipped: go and press the nearest statue (A, then YES)."""
        flag_name = "FLAG_POKEMON_MANSION_SWITCH_STATE"
        n = self.game.flags.get(flag_name.removeprefix("FLAG_"))
        if n is None:
            return None
        w, nav = self.nav.world, self.nav
        goal = set()
        if steps is None:  # going somewhere else: the way out (next to a door to Cinnabar)
            for name, m in w.maps.items():
                if name.startswith("PokemonMansion"):
                    for x, y, dest, *_ in m.warps:
                        if not dest.startswith("PokemonMansion"):
                            goal |= {(name, x + dx, y + dy) for dx, dy in DIRS.values()
                                     if (c := m.cell(x + dx, y + dy)) is not None and not c & WALL}
        else:
            for st in steps:
                for spots in nav.talk_spots(s, st.map, [p for p in st.talk if "Statue" not in p]):
                    goal |= {(st.map, x, y) for x, y, _d in spots}
        if not goal:
            return None
        if not here.startswith("PokemonMansion"):
            return None  # the story step heads for the Mansion; this takes over inside
        start = (here, s.x, s.y)
        # Plan inside the Mansion only: a search that floods out over Kanto takes seconds.
        outside = MansionOnly(w)
        statues = {}  # statue -> {spot: facing}
        for name, m in w.maps.items():
            if name.startswith("PokemonMansion"):
                for sx, sy, _t, sc in m.signs:
                    if "Statue" in sc:
                        statues[(name, sx, sy)] = {(name, x, y): d for x, y, d in
                                                   w.adjacent_spots(name, sx, sy, counter=False)}

        def with_switch(on, fn):
            nav.flag_override[flag_name] = on
            nav._cache_key = None
            nav.obstacles(s)
            try:
                return fn()
            finally:
                nav.flag_override.pop(flag_name, None)
                nav._cache_key = None
                nav.obstacles(s)

        def plan(frm, on, depth, last=None):
            """Statue spots to press in turn (at most `depth`) so the Secret Key can be
            reached, or None."""
            route = lambda target: w.route(frm, lambda m, x, y: (m, x, y) in target, surf=True,  # noqa: E731
                                           avoid=outside, limit=20_000)
            if with_switch(on, lambda: route(goal)) is not None:
                return []
            if depth == 0:
                return None
            for statue, spots in statues.items():
                if statue == last:
                    continue  # pressing it twice running just puts things back
                r = with_switch(on, lambda: route(spots))
                if r is None:
                    continue
                spot = (r[-1][0], *self._after(w, r[-1])) if r else frm
                if spot not in spots:
                    continue
                rest = plan(spot, not on, depth - 1, statue)
                if rest is not None:
                    return [spot] + rest
            return None

        # Worked out again every 500 presses or when the switch changes (routes across Kanto
        # aren't cheap).
        key = (bool(s.flag(n)), self.t // 500, steps is None)
        if getattr(self, "mansion_key", None) != key:
            self.mansion_key = key
            self.mansion_plan = None
            for depth in range(MANSION_DEPTH):  # fewest presses first
                self.mansion_plan = plan(start, bool(s.flag(n)), depth)
                if self.mansion_plan is not None:
                    break
        if not self.mansion_plan:
            return None
        target = self.mansion_plan[0]
        facings = {sp: d for spots in statues.values() for sp, d in spots.items()}
        statues = {target: facings[target]}
        facing = statues.get(start)
        if facing is not None:
            # "A secret switch!" / "Press it?" YES / "Who wouldn't?": one A per page, each
            # given time to finish printing, and the switch flips once the last closes. No B
            # (it would answer NO) and no fifth A (it would ask again and flip it back).
            self.queue.extend([tap(("A",), 120, "switch") for _ in range(4)])
            return tap((facing,), 10, "switch")
        return self._nav_to(s, ("statue", here), lambda m, x, y: (m, x, y) in statues)

    def _boulder_puzzle(self, s: GameState, here: str, steps) -> Action | None:
        """Victory Road: rock barriers stay up until a boulder sits on their floor switch, and
        2F's second switch wants a boulder dropped down 3F's hole. With no way on foot to the
        objective: push a boulder aside, onto a switch or down the hole (boulders.solve), or
        head for the floor where there's one of those to do."""
        w = self.nav.world
        m = w.maps.get(here)
        if m is None or not steps:
            return None
        family = here.split("_")[0]
        maps = [n for n in w.maps if n.startswith(family + "_")]

        def hidden(o):
            return self.nav._flag_set(o[4], s, here, here)

        def switches(name):
            out = set()
            for t in w.maps[name].triggers:
                n = self.game.vars.get(t[2].removeprefix("VAR_")) if "FloorSwitch" in t[4] else None
                if n is not None and s.var(n) != 100:
                    out.add((t[0], t[1]))
            return out

        # Boulders still hidden on a floor whose switch wants one: their flag is cleared when
        # the boulder above that reveals them drops down a hole.
        wanted = {o[4] for n in maps if switches(n) for o in w.maps[n].objects
                  if "StrengthBoulder" in o[3] and self.nav._flag_set(o[4], s, here, n)}

        def jobs(name):
            mm = w.maps[name]
            stones = [o for o in mm.objects if "StrengthBoulder" in o[3] and not self.nav._flag_set(o[4], s, here, name)]
            sw = switches(name) if stones else set()
            drop = {i for i, o in enumerate(stones) if o[7] and o[7] in wanted} if mm.holes else set()
            return sw, drop

        live = {o[0]: (o[3], o[4]) for o in s.objects}
        live.update(self.nav.boulders_seen(s, here))
        boulders, people = [], set()
        for i, o in enumerate(m.objects):
            if hidden(o):
                continue
            pos = live.get(i + 1, (o[1], o[2]))
            if "StrengthBoulder" in o[3]:
                boulders.append(pos)
            else:
                people.add(pos)
        now = (s.x, s.y, tuple(boulders))
        plan = getattr(self, "boulder_plan", None)
        if plan is not None and plan["at"] != now:
            plan = None if plan.get("next") != now else {**plan, "at": now, "i": plan["i"] + 1}
        if plan is not None and plan.get("map") == here and plan["i"] < len(plan["moves"]):
            return self._boulder_press(s, m, boulders, plan)  # on with the plan
        blocked, _ = self.nav.obstacles(s)  # the barriers as they stand now, boulders in the way
        goal_maps = {st.map for st in steps}
        if w.route((here, s.x, s.y), lambda mp, x, y: mp in goal_maps, surf=True, blocked=blocked) is not None:
            self.boulder_plan = None
            return None  # a way round the boulders: the usual steps walk it
        here_switches, here_drop = jobs(here)
        if here_switches and (plan is None or plan["i"] >= len(plan["moves"])):
            # A switch here wants a boulder: do that first (else the way round, through the
            # floor above, comes straight back here, and back again).
            skey = ("switch", here, tuple(boulders), tuple(sorted(here_switches)))
            if getattr(self, "boulder_stuck", None) != skey:
                moves = boulders_mod.solve(w, here, (s.x, s.y), boulders, here_switches, people)
                if moves:
                    plan = {"at": now, "moves": moves, "i": 0, "map": here}
                    return self._boulder_press(s, m, boulders, plan)
                self.boulder_stuck = skey
        way = w.route((here, s.x, s.y), lambda mp, x, y: mp in goal_maps, surf=True)
        reach = set()
        if way is not None:
            # A way if the boulders weren't there. Find the first stretch of it (on one map)
            # a boulder blocks: here, push it aside; further on, go to where that stretch starts.
            stretches, i = [], 0
            while i < len(way):
                j = i
                while j + 1 < len(way) and way[j + 1][0] == way[i][0]:
                    j += 1
                stretches.append((way[i][0], way[i][1:3], way[j][1:3]))
                i = j + 1
            for k, (mp, a, b) in enumerate(stretches):
                mm = w.maps[mp]
                if not boulder_puzzle(mm):
                    continue
                if mp == here:
                    seen = self.nav.boulders_seen(s, here)
                    live_here = {o[0]: (o[3], o[4]) for o in s.objects}
                    live_here.update(seen)
                else:
                    live_here = {lid: pos for (m2, lid), pos in getattr(self.nav, "_seen", {}).items() if m2 == mp}
                walls = set()
                for n, o in enumerate(mm.objects):
                    if not self.nav._flag_set(o[4], s, here, mp):
                        walls.add(live_here.get(n + 1, (o[1], o[2])))
                if boulders_mod.walk_to(w, mp, a, walls - {a}, {b}):
                    continue
                if k == 0 and mp == here:
                    reach = {b}  # push one aside on the way out of here
                    break
                return self._nav_to(s, ("boulders", mp, a), lambda m2, x, y, t=(mp, *a): (m2, x, y) == t)
        key = (here, tuple(boulders), tuple(reach))
        if plan is None or plan["i"] >= len(plan["moves"]):
            moves = None
            if reach:
                if boulders_mod.walk_to(w, here, (s.x, s.y), set(boulders) | people, reach):
                    pass  # no boulder in the way of leaving here: the trouble is further on
                elif getattr(self, "boulder_stuck", None) != key:
                    moves = boulders_mod.solve(w, here, (s.x, s.y), boulders, people=people, reach=reach)
                    if moves is None:
                        self.boulder_stuck = key  # no way past by pushing one aside
            if moves is None and here_switches:
                moves = boulders_mod.solve(w, here, (s.x, s.y), boulders, here_switches, people)
            if moves is None and here_drop:
                moves = boulders_mod.solve(w, here, (s.x, s.y), boulders, m.holes, people, only=here_drop)
            if moves is None:
                self.boulder_plan = None
                # Nothing to push here: the floor where there is.
                for n in maps:
                    if n != here and any(jobs(n)):
                        a = self._nav_to(s, ("enter", n), lambda mp, x, y, n=n: mp == n)
                        if a is not None:
                            return a
                return None
            if not moves:
                self.boulder_plan = None
                return None
            plan = {"at": now, "moves": moves, "i": 0, "map": here}
        return self._boulder_press(s, m, boulders, plan)

    def _boulder_press(self, s: GameState, m, boulders, plan) -> Action:
        """The plan's next press (and Strength first, before the first push)."""
        d, (px, py, bx, by) = plan["moves"][plan["i"]]
        # Which boulder moves (if any): the one the push lands next to.
        dx, dy = DIRS[d]
        pushed = (s.x + dx, s.y + dy) in boulders
        nxt = list(boulders)
        if pushed:
            j = nxt.index((s.x + dx, s.y + dy))
            if (bx, by) in m.holes:
                del nxt[j]  # down the hole
            else:
                nxt[j] = (bx, by)
        plan["next"] = (px, py, tuple(nxt))
        self.boulder_plan = plan
        strength = self.game.flags.get("SYS_USE_STRENGTH")
        if pushed and strength is not None and not s.flag(strength):
            # Face it, A: "use Strength?" YES, and the message after.
            self.queue.extend([tap(("A",), 90, "boulder") for _ in range(4)])
            return tap((d,), 20, "boulder")
        return Action((d,), 8, 40 if pushed else 16, "boulder")

    def _hideout_lift(self, s: GameState, here: str, objective: str) -> Action | None:
        """The Rocket Hideout lift's door leads wherever its floor menu last sent it (a
        dynamic warp the world map can't follow). Ride it down to Giovanni (B4F) with the
        Lift Key, and back up to B1F when there's no way out on foot."""
        key = self.game.item("LIFT_KEY")
        gio = self.game.flag("HIDE_HIDEOUT_GIOVANNI")
        floor = self.game.vars.get("ELEVATOR_FLOOR")
        if key is None or not s.item_count(key) or gio is None or floor is None:
            return None
        w = self.nav.world
        if objective == "silph_scope":
            want, choice = 0, 2  # B4F: VAR_ELEVATOR_FLOOR 0, third of B1F/B2F/B4F/EXIT
            # Giovanni, then the Silph Scope he leaves behind (heading back up once he was
            # beaten left the scope on the floor, for a whole stretch).
            who = "SilphScope" if s.flag(gio) else "Giovanni"
            gm = w.maps["RocketHideout_B4F"]
            goal = {("RocketHideout_B4F", x, y) for o in gm.objects if who in o[3]
                    for x, y, _d in w.adjacent_spots("RocketHideout_B4F", o[1], o[2])}
        else:
            want, choice = 3, 0  # B1F, and from there out through the Game Corner
            goal = None
        if here != "RocketHideout_Elevator":
            self.lift_set = False
            reach = (lambda m, x, y: (m, x, y) in goal) if goal else (lambda m, x, y: m == "CeladonCity_GameCorner")
            if w.route((here, s.x, s.y), reach, limit=40_000) is not None:
                return None  # there's a way on foot: the usual steps walk it
            if goal is None and here != "RocketHideout_B4F":
                return None
            return self._nav_to(s, ("enter", "RocketHideout_Elevator"), lambda m, x, y: m == "RocketHideout_Elevator")
        if getattr(self, "lift_set", None) != choice or s.var(floor) != want:
            # The panel, then the floor. The floor var starts at 0, which is also B4F's, so
            # remember choosing it this ride.
            m = w.maps[here]
            spots = {(here, x, y): d for sx, sy, _t, sc in m.signs if "FloorSelect" in sc
                     for x, y, d in w.adjacent_spots(here, sx, sy, counter=False)}
            facing = spots.get((here, s.x, s.y))
            if facing is None:
                return self._nav_to(s, ("lift", "panel"), lambda mp, x, y: (mp, x, y) in spots)
            self.queue.append(tap(("A",), 90, "lift"))  # the floor menu opens at once: no second A
            # The cursor starts on the lift's floor (B1F, B2F, B4F) and wraps round past the
            # ends, so move from there: Up three times from B1F landed on EXIT.
            start = LIFT_MENU_POS.get(s.var(floor), 0)
            d = "DOWN" if choice >= start else "UP"
            self.queue.extend([tap((d,), 15, "lift") for _ in range(abs(choice - start))])
            self.queue.extend([tap(("A",), 200, "lift")] + [tap(("B",), 40, "lift") for _ in range(2)])
            self.lift_set = choice
            return tap((facing,), 10, "lift")
        # Step out through the door. Not every door tile works (the lift's left one doesn't):
        # after a few presses on one, try the next.
        doors = sorted((x, y) for x, y, *_ in w.maps[here].warps)
        self.lift_presses = getattr(self, "lift_presses", 0)
        door = doors[(self.lift_presses // 4) % len(doors)]
        if (s.x, s.y) == door:
            self.lift_presses += 1
            return tap(("DOWN",), 10, "lift")
        return self._nav_to(s, ("lift", "door", door), lambda mp, x, y: (mp, x, y) == (here, *door))

    def _trash_cans(self, s: GameState, here: str) -> Action | None:
        """Lt. Surge's switches: the game keeps the two cans in VAR_TEMP_0/1 (the first
        found sets FLAG_TEMP_1). The puzzle isn't under test, so go straight to them."""
        both = self.game.flag("FOUND_BOTH_VERMILION_GYM_SWITCHES")
        if both is None or s.flag(both):
            return None
        can = s.var(0x4001 if s.flag(0x1) else 0x4000)
        m = self.nav.world.maps[here]
        spots = {}
        for x, y, _t, script in m.signs:
            if script.endswith(f"TrashCan{can}"):
                spots = {(here, sx, sy): d for sx, sy, d in self.nav.world.adjacent_spots(here, x, y, counter=False)}
        if not spots:
            return None
        facing = spots.get((here, s.x, s.y))
        if facing is not None:
            self._talk(s.map_id, s.x, s.y, facing)
            return tap((facing,), 10, "story")
        return self._nav_to(s, ("trash", can), lambda mp, x, y: (mp, x, y) in spots)

    def _story_step(self, s: GameState, o, st, here):
        """An Action for this step, "explore" (it's on the step's map with nothing better
        to do), or None (no way there: try the next step)."""
        nav = self.nav
        if st.talk:
            targets = nav.talk_spots(s, st.map, st.talk)
            for _ in range(len(targets)):
                i = self.story_target.get(o.key, 0) % len(targets)
                spots = {(st.map, x, y): d for x, y, d in targets[i]}
                facing = spots.get((here, s.x, s.y))
                if facing is not None:
                    self.story_target[o.key] = i + 1  # someone else next time
                    if getattr(o, "part", "story") == "hack" and not getattr(o, "journey", False):
                        return self._try_check(s, o, facing)  # round 2 is a journey: each talk is a step
                    self._talk(s.map_id, s.x, s.y, facing)
                    return tap((facing,), 10, "story")
                a = self._nav_to(s, ("talk", o.key, i), lambda m, x, y, sp=spots: (m, x, y) in sp)
                if a is not None:
                    return a
                self.story_target[o.key] = i + 1  # no way to them: try the next
        if st.step:
            tiles = {(st.map, x, y) for x, y in nav.trigger_tiles(st.map, st.step)}
            if (here, s.x, s.y) in tiles:
                return "explore"  # on it: its script runs (or not); step about
            a = self._nav_to(s, ("step", o.key), lambda m, x, y: (m, x, y) in tiles)
            if a is not None:
                return a
        if here == st.map:
            return "explore"
        return self._nav_to(s, ("enter", st.map), lambda m, x, y: m == st.map)

    def _ferry(self, s: GameState, o) -> Action | None:
        """No way on foot to an island objective: find a Seagallop sailor and take the ferry
        (A to talk and say YES, a random island from the list, A)."""
        here = self.nav.name(s.map_id)
        m = self.nav.world.maps[here]
        for obj in m.objects:
            if any(p in obj[3] for p in story.FERRY_SAILORS):
                spots = {(here, x, y): d for x, y, d in self.nav.world.adjacent_spots(here, obj[1], obj[2])}
                facing = spots.get((here, s.x, s.y))
                if facing is not None:
                    self.ferry_from = s.map_id
                    # One A: "Ahoy, there! Where do you want to sail?" and the island list once
                    # it's printed (a press before then is lost).
                    self.queue.append(tap(("A",), 200, "ferry"))
                    presses = self._ferry_menu(s, here, o)
                    if presses is None:  # no harbor known to lead there: any island will do
                        presses = ["DOWN"] * self.rng.randint(0, 2)
                    for b in presses:
                        self.queue.append(tap((b,), 20 if b == "DOWN" else 80, "ferry"))
                    self.queue.extend([tap(("A",), 60, "ferry") for _ in range(4)])
                    return tap((facing,), 10, "ferry")
                return self._nav_to(s, ("ferry", here), lambda mp, x, y: (mp, x, y) in spots)
        sailors = {}
        for name, mm in self.nav.world.maps.items():
            for obj in mm.objects:
                if any(p in obj[3] for p in story.FERRY_SAILORS):
                    sailors.update({(name, x, y): d for x, y, d in self.nav.world.adjacent_spots(name, obj[1], obj[2])})
        if not self._sailable(s, o):
            # No harbor the ferry goes to yet leads there (Kanto before Bill's trip home to
            # Cinnabar): put it aside now, not after its whole budget at sea.
            self.story_rest[o.key] = self.t + STORY_REST
            self.story_stalls[o.key] = self.story_stalls.get(o.key, 0) + 1
            return None
        return self._nav_to(s, "ferry", lambda mp, x, y: (mp, x, y) in sailors)

    def _ports(self, s: GameState, start: int | None) -> list[int] | None:
        """The harbors (indices into HARBORS) the ferry sails to from `start`, in its menu's
        order, or None before the Tri-Pass. Before the Rainbow Pass it's One to Three Island
        less where you are, with Vermilion first only once Bill has seen you home to Cinnabar
        (VAR_MAP_SCENE_CINNABAR_ISLAND 4; seagallop.inc's ChooseDestFrom... menus)."""
        n = self.game.vars.get("MAP_SCENE_ONE_ISLAND_POKEMON_CENTER_1F")
        if n is None or s.var(n) < 1:
            return None
        if s.var(n) >= 5:
            return [d for d in range(len(HARBORS)) if d != start]
        c = self.game.vars.get("MAP_SCENE_CINNABAR_ISLAND")
        home = c is None or s.var(c) >= 4 or start == 0
        return [d for d in range(4) if d != start and (d != 0 or home)]

    def _sailable(self, s: GameState, o) -> bool:
        """False when only a harbor the ferry doesn't go to yet has a way on foot to the
        objective (Kanto before Bill's trip home); True otherwise, the ferry being worth a try."""
        here = self.nav.name(s.map_id)
        ports = self._ports(s, HARBORS.index(here) if here in HARBORS else None)
        if ports is None:
            return True
        if here.startswith(("OneIsland", "TwoIsland", "ThreeIsland")) or here in HARBORS:
            reach = set(ports) | ({HARBORS.index(here)} if here in HARBORS else set())
            if here not in HARBORS:  # any of One to Three Island's harbors is a walk or a sail away
                reach |= {d for d in (1, 2, 3)} | set(self._ports(s, 1))
        else:
            reach = set(self._ports(s, 0)) | {0}  # Kanto: the Vermilion sailor
        if self._ferry_dest(s, o, sorted(reach)) is not None:
            return True
        # Only the ferry's fault when a harbor it doesn't go to yet would do: with no way from
        # any harbor that the map can see (Mt. Ember's depths, a puzzle on the way), sail anyway.
        return self._ferry_dest(s, o, list(range(len(HARBORS)))) is None

    def _ferry_menu(self, s: GameState, here: str, o) -> list[str] | None:
        """The Seagallop menu presses (before the last A) for a harbor with a way on foot to the
        objective, or None. Before the Rainbow Pass the list is Vermilion and One to Three
        Island; after it, page one is Vermilion and One to Four Island, then "Other" for Five
        to Seven, each list leaving out where you are (DrawSeagallopDestinationMenu)."""
        start = HARBORS.index(here) if here in HARBORS else None
        ports = self._ports(s, start)
        if start is None or ports is None:
            return None
        rainbow = self.game.vars.get("MAP_SCENE_ONE_ISLAND_POKEMON_CENTER_1F") is not None and \
            s.var(self.game.vars["MAP_SCENE_ONE_ISLAND_POKEMON_CENTER_1F"]) >= 5
        dest = self._ferry_dest(s, o, ports)
        if dest is None or dest == start:
            return None
        presses = []
        if rainbow and start == 0:
            # Vermilion with an event ticket: Sevii Islands / Navel Rock / Birth Island first
            # (A for Sevii), after "Oh, that ticket..." the first time it's seen.
            for ship, ticket, shown in (("ENABLE_SHIP_NAVEL_ROCK", "MYSTIC_TICKET", "SHOWN_MYSTIC_TICKET"),
                                        ("ENABLE_SHIP_BIRTH_ISLAND", "AURORA_TICKET", "SHOWN_AURORA_TICKET")):
                f, i, sh = self.game.flags.get(ship), self.game.item(ticket), self.game.flags.get(shown)
                if f is not None and i is not None and s.flag(f) and s.item_count(i):
                    presses = presses or ["A"]
                    if sh is not None and not s.flag(sh):
                        presses.insert(0, "A")
        if not rainbow:
            return presses + ["DOWN"] * ports.index(dest)
        page1 = [d for d in range(5) if d != start][:4]
        if dest in page1:
            return presses + ["DOWN"] * page1.index(dest)
        page2, d = [], 5 if start < 5 else 4
        while len(page2) < 3:
            if d != start:
                page2.append(d)
            d = 0 if d == 7 else d + 1
        return presses + ["DOWN"] * 4 + ["A"] + ["DOWN"] * page2.index(dest)

    def _ferry_dest(self, s: GameState, o, ports) -> int | None:
        """Which of the harbors `ports` (indices into HARBORS) has a way on foot to the
        objective's maps."""
        w = self.nav.world
        goals = {st.map for st in o.steps if st.when(s, self.game)}
        key = (o.key, tuple(sorted(goals)), tuple(ports), self.t // 1000)
        cached = getattr(self, "ferry_dest", None)
        if cached is not None and cached[0] == key:
            return cached[1]
        blocked, _ = self.nav.obstacles(s)
        best = None
        for i in ports:
            name = HARBORS[i]
            m = w.maps.get(name)
            if m is None:
                continue
            spots = [(name, x, y) for obj in m.objects if any(p in obj[3] for p in story.FERRY_SAILORS)
                     for x, y, _d in w.adjacent_spots(name, obj[1], obj[2])]
            for sp in spots[:1]:
                r = w.route(sp, lambda mp, x, y: mp in goals, surf=True, blocked=blocked, limit=150_000)
                if r is not None and (best is None or len(r) < best[1]):
                    best = (i, len(r))
        self.ferry_dest = (key, best[0] if best else None)
        return self.ferry_dest[1]

    # --- errands and training ----------------------------------------------------

    def _errand(self, s: GameState) -> Action | None:
        """Holding a story item (Oak's Parcel, the S.S. Ticket...): head for where it's needed."""
        if self.game is None:
            return None
        for item, places in ERRANDS:
            num = self.game.item(item)
            if num is None or s.item_count(num) == 0 or self.errand_steps.get(item, 0) >= ERRAND_STEPS:
                continue
            goals = {k for k, m in self.game.maps.items() if m["name"] in places}
            if s.map_id in goals:
                self.errand_steps[item] = self.errand_steps.get(item, 0) + 1
                return None  # there: explore and talk as usual
            if self.rng.random() < ERRAND_SHARE:
                return self._travel(s, goals)
            return None
        return None

    def _wants_training(self, s: GameState) -> bool:
        if self.game is None or not (self.grass or self.nav is not None):
            return False
        live = [mon for mon in s.party if not mon.is_egg]
        if not live or s.hp_fraction < TRAIN_HP:
            return False
        top = max(mon.level for mon in live)
        target = self.game.next_gym_level(s)
        if top < target - TRAIN_MARGIN:
            return True
        # With Party Exp. Share the bench gains as the strongest fights (at the level cap, only
        # the bench does): train until the weakest is up to speed too.
        return self._flag(s, EXP_SHARE_FLAG) and self._bench_lags(s)

    def _raising_bench(self, s: GameState) -> bool:
        """The strongest are up to the next leader and only the bench lags: it keeps at it. With
        the story's share of presses walking off towards Route 22 and the hack's checks, the
        pacing in the Mansion's halls lost the tug of war, and R47 own-team stretch 10 spent
        two hours on Route 2 and in Diglett's Cave."""
        live = [m.level for m in s.party if not m.is_egg]
        if not (live and max(live) >= self.game.next_gym_level(s) - TRAIN_MARGIN and self._bench_lags(s)):
            return False
        # Not for ever: once the weakest has gone BENCH_STALL presses without a level (the wild
        # Pokémon it can reach give too little now), the story gets its share again.
        # Progress is Exp., not levels: a Lv. 53 newcomer raised on Victory Road's Lv. 47s gets a
        # level every 4,000 presses or so, and counting levels gave up on it (R48 rebuild probe).
        top = max(live)
        bench = [m for m in s.party if not m.is_egg and m.level < top]
        gained = (sum(m.level for m in bench), sum(getattr(m, "exp", 0) for m in bench))
        if self.bench_progress is None or gained > self.bench_progress[0]:
            self.bench_progress = (gained, self.t)
        # A Lv. 40 Dewgong was taken to Bruno eight times (R48 own-team stretch 4).
        return self.t - self.bench_progress[1] < (BENCH_STALL_LEAGUE if s.badge_count >= 8 else BENCH_STALL)

    def _bench_lags(self, s: GameState) -> bool:
        """The weakest is behind the strongest and BENCH_MARGIN or more under the next leader."""
        levels = [m.level for m in s.party if not m.is_egg]
        return bool(levels) and min(levels) < min(max(levels), self.game.next_gym_level(s) - BENCH_MARGIN)

    def _wants_exp_share(self, s: GameState) -> bool:
        """Party Exp. Share is off, the bench lags, and the scientist who switches it can be reached:
        a person raising a whole team turns it on (it's only off by default)."""
        g = self.game
        if g is None or self.nav is None or EXP_SHARE_FLAG not in g.flags or not checklist.is_hack(g):
            return False
        if self._flag(s, EXP_SHARE_FLAG) or self.exp_share_presses >= EXP_SHARE_PRESSES:
            return False
        dex = g.flags.get("SYS_POKEDEX_GET")
        return dex is not None and bool(s.flag(dex)) and s.hp_fraction >= TRAIN_HP and self._bench_lags(s)

    def _switch_exp_share_on(self, s: GameState) -> Action | None:
        """Walk to the Viridian City Pokémon Center scientist and switch Party Exp. Share on,
        picking the row off the menu like the setting checks do, but leaving it on."""
        self.exp_share_presses += 1
        c = checklist.BY_KEY["exp_share_toggle"]
        st = c.steps[0]
        here = self.nav.name(s.map_id)
        for i, targets in enumerate(self.nav.talk_spots(s, st.map, st.talk)):
            spots = {(st.map, x, y): d for x, y, d in targets}
            facing = spots.get((here, s.x, s.y))
            if facing is not None:
                a = self._try_check(s, c, facing)
                self.pending["keep"] = True
                return a
            a = self._nav_to(s, ("exp_share", i), lambda m, x, y, sp=spots: (m, x, y) in sp)
            if a is not None:
                return a
        return None

    def _training_map(self, s: GameState) -> str | None:
        """Where to train: the last map with grass (or a cave) on the way to the current checklist
        item. Wild Pokémon get stronger along the story, so that's where Exp. comes fastest.
        Raising the bench (the strongest is up to speed already), the map with the strongest wild
        Pokémon it can reach that the strongest still beats easily: with the League next, the way
        there is all early routes (R47 own-team stretch 6 probe: Route 2 and Viridian Forest)."""
        live = [m.level for m in s.party if not m.is_egg]
        if live and max(live) >= self.game.next_gym_level(s) - TRAIN_MARGIN:
            where = self._bench_training_map(s, max(live))
            if where is not None:
                return where
        o = self.current_objective(s)
        st = story.next_step(o, s, self.game) if o is not None else None
        if st is None:
            return None
        key = (o.key, st.map)
        if key not in self.train_maps:
            nav, world = self.nav, self.nav.world
            here = (nav.name(s.map_id), s.x, s.y)
            plan = world.route(here, lambda m, x, y: m == st.map, surf=story.CAN_SURF(s, self.game),
                               blocked=nav.obstacles(s)[0]) or []
            maps = list(dict.fromkeys([p[0] for p in plan] + [st.map]))
            with_grass = [m for m in maps if world.maps[m].grass()]
            self.train_maps[key] = with_grass[-1] if with_grass else None
        return self.train_maps[key]

    def _bench_training_map(self, s: GameState, top: int) -> str | None:
        levels = self.game.p.get("wild_levels") or {}
        key = ("bench", s.badge_count, top // 5)
        if key not in self.train_maps:
            nav, world = self.nav, self.nav.world
            here = (nav.name(s.map_id), s.x, s.y)
            options = sorted((lvl, m) for m, lvl in levels.items()
                             if lvl <= top - BENCH_WILD_UNDER and m in world.maps and world.maps[m].grass()
                             and "LostCave" not in m)  # a maze of identical rooms: no place to pace about
            # The strongest wild Pokémon, less a level for each BENCH_STEPS_PER_LEVEL steps away:
            # Seafoam's B4F (Lv37) is 1,100 steps round Kanto from Cinnabar's Pokémon Center, and
            # every heal sent stretches 8-9 back round the loop, while B3F (Lv35) and the Mansion
            # (Lv34) are a short walk.
            found, best = None, None
            for lvl, m in reversed(options[-BENCH_MAP_TRIES:]):
                if best is not None and lvl <= best:
                    break  # nothing further down can score better
                path = world.route(here, lambda mp, x, y, m=m: mp == m, surf=story.CAN_SURF(s, self.game),
                                   blocked=nav.obstacles(s)[0])
                if path is not None and not self._crosses_rival(s, path):
                    score = lvl - len(path) / BENCH_STEPS_PER_LEVEL
                    if best is None or score > best:
                        found, best = m, score
            self.train_maps[key] = found
        return self.train_maps[key]

    def _past_rival(self, s: GameState, mp: str) -> bool:
        """The way from here to map `mp` steps on a rival's trigger still waiting."""
        key = ("past_rival", s.badge_count, mp)
        if key not in self.train_maps:
            nav = self.nav
            path = nav.world.route((nav.name(s.map_id), s.x, s.y), lambda m, x, y: m == mp,
                                   surf=story.CAN_SURF(s, self.game), blocked=nav.obstacles(s)[0])
            self.train_maps[key] = path is not None and self._crosses_rival(s, path)
        return self.train_maps[key]

    def _crosses_rival(self, s: GameState, path) -> bool:
        """The way steps on a rival's battle trigger still waiting (Route 22's before Victory Road):
        going there to train would only be fighting him again."""
        world, g = self.nav.world, self.game
        for mp, x, y, _ in path:
            for t in world.maps[mp].triggers:
                var = g.vars.get(str(t[2]).removeprefix("VAR_"))
                if (t[0], t[1]) == (x, y) and "Rival" in t[4] and var is not None and str(s.var(var)) == str(t[3]):
                    return True
        return False

    def _train_world(self, s: GameState) -> Action | None:
        """Walk to grass (or cave floor) on the training map, or the nearest if there's none,
        then pace about in it."""
        world = self.nav.world
        here = self.nav.name(s.map_id)
        m = world.maps[here]
        where = self._training_map(s)

        def grass(x, y, mm=m):
            c = mm.cell(x, y)
            return c is not None and bool(c & LAND_ENCOUNTERS) and not c & WALL

        if grass(s.x, s.y) and where in (None, here):
            mem = self.mem(s.map_id)
            near = [d for d, (dx, dy) in DIRS.items() if grass(s.x + dx, s.y + dy) and self._on_map(s, d)]
            # Every way into the grass counted as a wall (presses a text box swallowed): try them
            # anyway, a known wall gets a B first. The Mansion's door tile once had all three
            # ways in walled, and pacing went out of the door and back for good.
            options = [d for d in near if (s.x, s.y, d) not in mem.blocked] or near
            if not options:
                return None
            d = self.rng.choice(options)
            self.last_move = (s.map_id, s.x, s.y, d)
            return Action((d,), tag="move")
        if where is not None:
            a = self._nav_to(s, ("train", where), lambda mp, x, y: mp == where and grass(x, y, world.maps[mp]))
            if a is not None:
                return a
        return self._nav_to(s, "train", lambda mp, x, y: grass(x, y, world.maps[mp]))

    # --- trainer battles -----------------------------------------------------------

    def _next_gym(self, s: GameState) -> str | None:
        for o in story.STORY:
            if o.key.startswith("badge") and not o.done(s, self.game):
                return o.steps[0].map
        return None

    def _fight_trainers(self, s: GameState, maps, key, training: bool = False) -> Action | None:
        """Walk to the nearest trainer still to beat on `maps` and challenge them."""
        top = max((m.level for m in s.party if not m.is_egg), default=0)
        resting = {t for t, until in self.trainer_rest.items() if until > self.t}
        # Raising the bench (the strongest is up to speed), only trainers worth the walk: the probe
        # after stretch 5 crossed Kanto to Viridian Forest and Mt. Moon for Lv10 bug catchers and
        # gained nothing in 7000 presses.
        low = top - BENCH_TRAINER_UNDER if training and top >= self.game.next_gym_level(s) - TRAIN_MARGIN else 0
        spots = self.nav.trainer_spots(s, maps, top + TRAINER_LEVEL_MARGIN, resting, min_level=low)
        if training:
            # Not the ones past a rival still waiting: the Victory Road trainers drew it back up
            # Route 22 to lose to him again (R47 own-team stretch 7, after the shop fix).
            spots = {k: v for k, v in spots.items() if not self._past_rival(s, k[0])}
        if not spots:
            return None
        here = (self.nav.name(s.map_id), s.x, s.y)
        if here in spots:
            tid, facing = spots[here]
            self.trainer_target = (tid, self.t)
            self._talk(s.map_id, s.x, s.y, facing)
            return tap((facing,), 10, "trainer")
        return self._nav_to(s, ("trainers", key, len(spots)), lambda m, x, y: (m, x, y) in spots)

    def _after_trainer(self, s: GameState) -> None:
        """After challenging a trainer: count a loss, or leave alone one that wouldn't battle."""
        target = self.trainer_target
        if target is None or s.in_battle or not s.valid:
            return
        tid, t = target
        n = self.game.trainer_ids.get(tid)
        if n is not None and s.flag(self.game.trainer_flags_start + n):
            self.trainer_target = None  # beaten
        elif self.was_in_battle:
            self.trainer_target = None  # lost
            self.trainer_losses[tid] = self.trainer_losses.get(tid, 0) + 1
            if self.trainer_losses[tid] >= TRAINER_LOSSES:
                self.trainer_losses[tid] = 0
                self.trainer_rest[tid] = self.t + STORY_REST
        elif self.t - t > 40:
            self.trainer_target = None  # no battle: someone moved, or it's not their turn yet
            self.trainer_rest[tid] = self.t + STORY_REST

    def _train(self, s: GameState) -> Action | None:
        """Trainers first (outside gyms, then the next gym's), then wild Pokémon in grass."""
        if self.nav is not None and self.nav.knows(s.map_id):
            a = self._fight_trainers(s, lambda m: not m.endswith("_Gym"), "outside", training=True)
            gym = self._next_gym(s)
            if a is None and gym is not None:
                a = self._fight_trainers(s, lambda m: m == gym, gym, training=True)
            if a is None:
                a = self._rematch(s)
            if a is None:
                a = self._train_world(s)
            if a is not None:
                return a
        grass = self.grass.get(s.map_id)
        if not grass:
            return self._travel(s, set(self.grass))
        m = self.mem(s.map_id)
        here = (s.x, s.y)
        if here in grass:
            # Pace about in the grass.
            options = [d for d, (dx, dy) in DIRS.items()
                       if (here[0] + dx, here[1] + dy) in grass and (here[0], here[1], d) not in m.blocked]
            if not options:
                options = [d for d in DIRS if (here[0], here[1], d) not in m.blocked and self._on_map(s, d)]
            if not options:
                return None
            d = self.rng.choice(options)
        else:
            path = self._path_to(m, here, lambda t: t in grass)
            if not path:
                return None
            d = path[0]
        self.last_move = (s.map_id, s.x, s.y, d)
        return Action((d,), tag="move")

    # --- VS Seeker rematches ---------------------------------------------------------

    def _has_vs_seeker(self, s: GameState) -> bool:
        g = self.game
        vs = g.item("VS_SEEKER") if g is not None else None
        return (vs is not None and s.vs_seeker_charge is not None and bool(g.p.get("rematches"))
                and any(i == vs and n for i, n in s.bag.get("key_items", [])))

    def _rematch_level(self, s: GameState, parties) -> int:
        """The strongest level of the party a beaten trainer brings to a rematch now: the last
        one the story has unlocked, raised to 5 under the next Gym Leader's strongest before the
        eighth badge (the hack's catch-up)."""
        g = self.game
        level = 0
        for j, party in enumerate(parties[1:], start=1):
            gate = g.flags.get(REMATCH_GATES[j - 1])
            if gate is not None and not s.flag(gate):
                break
            if party is not None:
                level = g.trainers.get(party, {}).get("max_level", 0)
        badges = sum(1 for i in range(8) if s.flag(g.flags["BADGE01_GET"] + i))
        if level and badges < 8:
            level = max(level, g.next_gym_level(s) - 5)
        return level

    def _rematches(self, s: GameState) -> dict:
        """Beaten trainers with a rematch, by map: [(local id, x, y, level)]."""
        g, world = self.game, self.nav.world
        key = ("rematches", s.badge_count, s.flag(g.flags["SYS_GAME_CLEAR"]), s.flag(g.flags["GOT_VS_SEEKER"]))
        if key not in self.train_maps:
            table = {}
            for r in g.p.get("rematches", []):
                table.setdefault((r["map"], r["parties"][0]), r["parties"])
            here = self.nav.name(s.map_id)
            out = {}
            for name, m in world.maps.items():
                for i, o in enumerate(m.objects):
                    n = g.trainer_ids.get(o[5]) if o[5] else None
                    parties = table.get((name, n))
                    if parties is None or not s.flag(g.trainer_flags_start + n) or self.nav._flag_set(o[4], s, here, name):
                        continue
                    level = self._rematch_level(s, parties)
                    if level:
                        out.setdefault(name, []).append((i + 1, o[1], o[2], level))
            self.train_maps[key] = out
        return self.train_maps[key]

    def _rematch_map(self, s: GameState) -> str | None:
        """Where to grind rematches, if anywhere beats wild training. Per VS Seeker charge (100
        steps) a map is worth its wild battles in those steps (CHARGE_BATTLES at its wild level)
        plus the rematches one use reaches (REMATCH_ANSWER of them answer, REMATCH_PARTY Pokémon
        at their level); the training map, its wild battles alone. The way there counts against
        a map over REMATCH_CHARGES charges. Rematches have to be beatable (TRAINER_LEVEL_MARGIN
        over the strongest), and stronger than the training map's wild ones."""
        if not self._has_vs_seeker(s) or self.nav is None:
            return None
        live = [m.level for m in s.party if not m.is_egg]
        top = max(live, default=0)
        rested = frozenset(m for m, until in self.rematch_rest.items() if until > self.t)
        key = ("rematch_map", s.badge_count, top // 3, rested)
        if key not in self.train_maps:
            nav, world = self.nav, self.nav.world
            here = (nav.name(s.map_id), s.x, s.y)
            levels = self.game.p.get("wild_levels") or {}
            wild = levels.get(self._training_map(s) or "", 0)
            recharge = self.game.p.get("vs_seeker_recharge", True)
            # Without a recharge (R48) it's a rematch battle against a wild one, the rematch
            # costing a use of the VS Seeker and the walk to the trainer as well.
            train_value = CHARGE_BATTLES * wild if recharge else wild
            options = []
            for m, ts in self._rematches(s).items():
                if m not in world.maps or m in rested:
                    continue
                ts = [t for t in ts if wild < t[3] <= top + TRAINER_LEVEL_MARGIN]
                if not ts:
                    continue
                best_spot = max((sum(t[3] for t in ts if abs(t[1] - u[1]) <= SEEK_RANGE[0]
                                     and abs(t[2] - u[2]) <= SEEK_RANGE[1]) for u in ts), default=0)
                if recharge:
                    value = CHARGE_BATTLES * levels.get(m, 0) + REMATCH_ANSWER * REMATCH_PARTY * best_spot
                else:
                    value = REMATCH_PARTY * TRAINER_EXP * max(t[3] for t in ts) / REMATCH_COST
                if value > train_value:
                    options.append((value, m))
            found, best = None, None
            for value, m in sorted(options, reverse=True):
                if best is not None and value - train_value <= best:
                    break
                path = world.route(here, lambda mp, x, y, m=m: mp == m, surf=story.CAN_SURF(s, self.game),
                                   blocked=nav.obstacles(s)[0])
                if path is not None and not self._crosses_rival(s, path):
                    unit = 100 if recharge else STEPS_PER_WILD  # steps a train_value stands for
                    # With no recharge a trip is many rematches, not REMATCH_CHARGES charges: spread
                    # over 10 rematches, any walk past 100 steps ruled out Victory Road's Lv54-60s
                    # for its Lv47 wild ones, from Route 22 on (R48 own-team stretch 4).
                    trip = REMATCH_CHARGES if recharge else REMATCH_TRIP
                    score = value - train_value - train_value * len(path) / (trip * unit)
                    if score > 0 and (best is None or score > best):
                        found, best = m, score
            self.train_maps[key] = found
        return self.train_maps[key]

    def _reachable(self, s: GameState, mp: str, trainers) -> list:
        """The trainers there's a way to talk to from here. Victory Road's boulders and ledges cut
        its floors in parts: a VS Seeker used where it reaches one out of reach found a rematch
        and never fought it."""
        nav = self.nav
        here = (nav.name(s.map_id), s.x, s.y)
        key = ("reach", here[0], s.x // 4, s.y // 4, mp, tuple(t[0] for t in trainers))  # on mp itself
        if key not in self.train_maps:
            blocked = nav.obstacles(s)[0]
            out = []
            for t in trainers:
                spots = {(mp, x, y) for x, y, _d in nav.world.adjacent_spots(mp, t[1], t[2])}
                path = nav.world.route(here, lambda m, x, y, sp=spots: (m, x, y) in sp,
                                       surf=story.CAN_SURF(s, self.game), blocked=blocked, limit=REACH_LIMIT)
                if path is not None:
                    out.append(t)
            if len(self.train_maps) > 5000:
                self.train_maps = {k: v for k, v in self.train_maps.items() if k[0] != "reach"}
            self.train_maps[key] = out
        return self.train_maps[key]

    def _seek_spots(self, mp: str, trainers, skip=frozenset(), want: int = 2) -> set:
        """Where to use the VS Seeker on `mp`: beside one of these trainers (so whoever answers can
        be reached: from Victory Road 1F's south entrance one is in range across a ledge), where
        the most of them are in its range (`want` will do)."""
        world = self.nav.world
        counts = {}
        for t in trainers:
            for x, y, _d in world.adjacent_spots(mp, t[1], t[2]):
                if (mp, x, y) in skip:
                    continue
                counts[(mp, x, y)] = sum(1 for u in trainers if abs(u[1] - x) <= SEEK_RANGE[0]
                                         and abs(u[2] - y) <= SEEK_RANGE[1])
        if not counts:
            return set()
        want = min(want, max(counts.values()))
        return {k for k, n in counts.items() if n >= want}

    def _nav_to_seek(self, s: GameState, key, mp: str, trainers, skip=frozenset()) -> Action | None:
        """Walk to where the VS Seeker reaches two of the trainers, or one: Victory Road 1F's two
        are only both in range from the south, past a boulder, and the way in is from 2F's ladder."""
        for want in (2, 1):
            spots = self._seek_spots(mp, trainers, skip, want)
            a = self._nav_to(s, key + (want,), lambda m, x, y, sp=spots: (m, x, y) in sp)
            if a is not None:
                return a
        return None

    def _rematch(self, s: GameState) -> Action | None:
        """Grind VS Seeker rematches: walk to the rematch map, use the VS Seeker in range of the
        trainers, challenge the ones who want a rematch, and walk about while it charges (100
        steps). Victory Road's are Lv54-63 once the Route 22 rival is beaten."""
        target = self._rematch_map(s)
        if target is None:
            return None
        trainers = self._rematches(s).get(target, [])
        here = self.nav.name(s.map_id)
        if here != target:
            a = self._nav_to_seek(s, ("rematch", target), target, trainers)
            if a is None:  # no way to them from here (Victory Road's boulders back after a faint)
                self.rematch_rest[target] = self.t + REMATCH_REST
            return a
        trainers = self._reachable(s, target, trainers)
        if not trainers:
            # Here and none of them in reach from this part of the map: another map for a while
            # (or leaving and coming straight back, at a gate, for good).
            self.rematch_rest[target] = self.t + REMATCH_REST
            return None
        waiting = [t for t in trainers if t[0] < len(s.rematches) and s.rematches[t[0]]]
        if waiting:
            spots = {}
            for _loc, x, y, _lvl in waiting:
                for sx, sy, d in self.nav.world.adjacent_spots(target, x, y):
                    spots[(target, sx, sy)] = d
            facing = spots.get((target, s.x, s.y))
            if facing is not None:
                self._talk(s.map_id, s.x, s.y, facing)
                return tap((facing,), 10, "rematch")
            a = self._nav_to(s, ("rematch_talk", target, len(waiting)), lambda m, x, y: (m, x, y) in spots)
            if a is not None:
                return a
        # R48's VS Seeker needs no recharge and its step count never fills: it paced the whole
        # time "charging" one that was ready (R48 own-team rematch probe).
        if s.vs_seeker_charge >= 100 or not self.game.p.get("vs_seeker_recharge", True):
            where = (target, s.x, s.y)
            near = [t for t in trainers if abs(t[1] - s.x) <= SEEK_RANGE[0] and abs(t[2] - s.y) <= SEEK_RANGE[1]]
            if near and self.seek_quiet.get(where, 0) < SEEK_QUIET:
                self.seeking = {"t": self.t, "used": False, "closes": 0, "where": where}
                return self._seek(s)
            quiet = {k for k, n in self.seek_quiet.items() if n >= SEEK_QUIET}
            a = self._nav_to_seek(s, ("rematch_seek", target, len(quiet)), target, trainers, quiet)
            if a is not None:
                return a
            if not self.game.p.get("vs_seeker_recharge", True):
                # Ready and no spot to use it from that can be walked to: nothing to charge,
                # so another map (or wild training) for a while.
                self.rematch_rest[target] = self.t + REMATCH_REST
                return None
        return self._charge(s, target, trainers)

    def _charge(self, s: GameState, target: str, trainers) -> Action | None:
        """Charging the VS Seeker (100 steps): pace in this map's grass, cave floor or water,
        where the steps find wild battles too, near the trainers. Pacing bare ground there, the
        A/B probe from the Mansion gained half the levels of wild training in 6000 presses."""
        world = self.nav.world
        m = world.maps[target]
        surf = story.CAN_SURF(s, self.game)
        mask = LAND_ENCOUNTERS | (WATER_ENCOUNTERS if surf else 0)

        def wild(x, y):
            c = m.cell(x, y)
            return c is not None and bool(c & mask) and not c & WALL

        mem = self.mem(s.map_id)
        if wild(s.x, s.y):
            near = [d for d, (dx, dy) in DIRS.items() if wild(s.x + dx, s.y + dy) and self._on_map(s, d)]
            options = [d for d in near if (s.x, s.y, d) not in mem.blocked] or near
        else:
            # The nearest wild tiles within reach of the seek spots' trainers.
            close = {(target, x, y) for y in range(m.h) for x in range(m.w) if wild(x, y)
                     and any(abs(x - t[1]) <= CHARGE_RANGE and abs(y - t[2]) <= CHARGE_RANGE for t in trainers)}
            if close:
                a = self._nav_to(s, ("rematch_charge", target), lambda mp, x, y: (mp, x, y) in close)
                if a is not None:
                    return a
            options = [d for d in DIRS if (s.x, s.y, d) not in mem.blocked and self._on_map(s, d)]
        if not options:
            return None
        d = self.rng.choice(options)
        self.last_move = (s.map_id, s.x, s.y, d)
        return Action((d,), tag="rematch")

    def _seek(self, s: GameState) -> Action | None:
        """One press of using the VS Seeker, off each screen's own cursor: START, BAG, the Key
        Items pocket's VS SEEKER, USE; then B through its messages and the trainers' answers."""
        p = self.seeking
        if self.t - p["t"] > SEEK_PRESSES:
            self.seeking = None
            return None
        screen = s.ui_screen
        if not p["used"]:
            if screen == "overworld" and getattr(s, "field_locked", False):
                # A message still up ("The other TRAINERS don't appear to be ready"): START does
                # nothing under it, and pressing it went on for 4,000 presses (R48 own-team stretch 6).
                return tap(("B",), 40, "seek")
            if screen == "overworld":
                return tap(("START",), 40, "seek")
            if screen == "start":
                target = s.start_items.index(STARTMENU_BAG) if STARTMENU_BAG in s.start_items else 0
                return self._cursor_to(s.start_cursor, target)
            if screen == "bag":
                if s.bag_pocket != KEY_ITEMS_POCKET:
                    return tap(("RIGHT" if s.bag_pocket < KEY_ITEMS_POCKET else "LEFT",), 40, "seek")
                keys = [i for i, n in s.bag.get("key_items", []) if n]
                vs = self.game.item("VS_SEEKER")
                if vs not in keys:
                    self.seeking = None
                    return tap(("B",), 40, "seek")
                return self._cursor_to(s.bag_row, keys.index(vs))
            if screen == "bag_context":
                p["used"] = True
                return tap(("A",), 60, "seek")  # USE, the first of its menu
            return tap(("B",), 40, "seek")
        if screen == "overworld":
            p["closes"] += 1
            if p["closes"] > SEEK_CLOSES:
                # The battery (the low byte) empties on every use, answered or not: a trainer
                # who wants a rematch has a slot set by local id.
                answered = any(s.rematches)
                if answered:
                    self.seek_quiet.pop(p["where"], None)
                else:
                    self.seek_quiet[p["where"]] = self.seek_quiet.get(p["where"], 0) + 1
                self.seeking = None
                return None
        return tap(("B",), 40, "seek")

    def _heal_here(self, s: GameState, x, y, facing) -> Action | None:
        """At a healing spot: face them and talk, or give up on the spot after a few tries."""
        if self.heal_attempt is not None and self.t - self.heal_attempt < 40:
            return None  # just tried: let the result show before trying again
        if self.heal_attempt is not None:
            # Talked here before and still hurt: after a few tries, forget the spot.
            self.heal_fails[s.map_id] = self.heal_fails.get(s.map_id, 0) + 1
            if self.heal_fails[s.map_id] >= 3:
                self.heal_spots.pop(s.map_id, None)
                self.heal_attempt = None
                return None
        self.heal_attempt = self.t
        self._talk(s.map_id, x, y, facing)
        return tap((facing,), 10, "heal")  # face them first

    def _go_heal_world(self, s: GameState) -> Action | None:
        """The nearest Pokémon Center nurse (or other spot that healed before), by the world map."""
        nav = self.nav
        if self._nurses is None:
            self._nurses = nav.nurse_spots()
        spots = {k: d for k, d in self._nurses.items()
                 if self.heal_fails.get(nav.id_by_name.get(k[0]), 0) < 3}
        for map_id, (x, y, facing) in self.heal_spots.items():
            spots[(nav.name(map_id), x, y)] = facing
        here = (nav.name(s.map_id), s.x, s.y)
        if here in spots:
            return self._heal_here(s, s.x, s.y, spots[here])
        return self._nav_to(s, "heal", lambda m, x, y: (m, x, y) in spots)

    def _go_heal(self, s: GameState) -> Action | None:
        """One step towards the nearest known healing spot, or talk to it once there."""
        if self.nav is not None and self.nav.knows(s.map_id):
            a = self._go_heal_world(s)
            if a is not None or self.heal_attempt is not None and self.t - self.heal_attempt < 40:
                return a
        if not self.heal_spots:
            return None
        route = self._map_route(s.map_id, set(self.heal_spots))
        if route is None:
            return None
        m = self.mem(s.map_id)
        here = (s.x, s.y)
        if len(route) == 1:
            x, y, facing = self.heal_spots[s.map_id]
            if here == (x, y):
                return self._heal_here(s, x, y, facing)
            path = self._path_to(m, here, lambda t: t == (x, y))
        else:
            return self._travel(s, set(self.heal_spots))
        if not path:
            return None
        self.last_move = (s.map_id, s.x, s.y, path[0])
        return Action((path[0],), tag="move")

    def _path_to(self, m: MapMemory, start, goal) -> list[str] | None:
        """Shortest walk over known tiles to one matching `goal`, as directions."""
        if goal(start):
            return []
        prev = {start: None}
        q = deque([start])
        while q:
            t = q.popleft()
            for d, (dx, dy) in DIRS.items():
                n = (t[0] + dx, t[1] + dy)
                if n in prev or n not in m.visited or (t[0], t[1], d) in m.blocked:
                    continue
                prev[n] = (t, d)
                if goal(n):
                    path = []
                    while prev[n] is not None:
                        n, d2 = prev[n]
                        path.append(d2)
                    return path[::-1]
                q.append(n)
        return None

    @staticmethod
    def _needs_send_in(s: GameState, alive: list[int]) -> bool:
        """Whether a Pokémon of ours in battle is down with a healthy one to replace it."""
        out = 2 if s.battle_type & 1 else 1
        if s.party_menu_open:
            # The menu lists (and RAM holds) the party in battle order: ours out first.
            return any(i >= out for i in alive)
        slots = s.out_slots or tuple(range(out))
        down = [i for i in slots if i < len(s.party) and s.party[i].hp == 0]
        return bool(down) and any(i not in slots for i in alive)

    def _battle(self, s: GameState) -> Action:
        wild = not s.trainer_battle
        live = [mon for mon in s.party if not mon.is_egg]
        fainted = sum(1 for mon in live if mon.hp == 0)
        alive = [i for i, mon in enumerate(s.party) if not mon.is_egg and mon.hp > 0]
        first_step = not self.was_in_battle
        self.was_in_battle = True
        if self.flying is not None and not self.flying["chosen"]:
            # A trainer who saw it, or a wild one, came first: the way is worked out again after
            # (a flight picked in Pokémaniac Mark's intro by the Power Plant took it to Viridian
            # after the battle, again and again: R48 own-team probe).
            self.flying = None
        # The game puts the party in battle order (ours out first) only while its party
        # menu is up. The battle keeps its own copy of the one out: if the party slot it
        # came from holds someone else, the party isn't in field order, so the menu is up.
        k = s.out_slots[0] if s.out_slots else len(s.party)
        if s.out_personality is not None and k < len(s.party):
            s.party_menu_open = s.party[k].personality != s.out_personality
        else:
            if getattr(self, "field_order", None) is None:
                self.field_order = [mon.personality for mon in s.party]  # began mid-battle: a guess
            s.party_menu_open = [mon.personality for mon in s.party] != self.field_order
        if first_step:
            self.fainted_seen = fainted
            self.battle_levels = [mon.level for mon in s.party]
        elif not (alive and self._needs_send_in(s, alive)):
            self.send_tries = 0
            self.send_opened = False
        elif not self.queue:
            # One of ours is down and the game wants the next one: B shuts any SEND OUT
            # box left open and the cursor (read from the menu itself) goes to the
            # first on the bench that can fight. Retried every step until someone healthy is out, so a missed press
            # can't leave it stuck on a fainted slot.
            self.fainted_seen = fainted
            out = 2 if s.battle_type & 1 else 1
            # Whether the menu is up is a guess when the orders match (or the battle was
            # loaded with it up): every other try, take the other reading.
            self.send_tries = getattr(self, "send_tries", 0) + 1

            def menu_order(up: bool) -> list[int]:
                if up:
                    return list(range(len(s.party)))  # RAM already holds the menu's order
                # The menu will list ours out first, then the rest.
                slots = s.out_slots or tuple(range(out))
                return list(slots) + [i for i in range(len(s.party)) if i not in slots]

            foe = s.active_enemy

            def worth(i: int) -> float:
                # The one a person would pick: hits this foe hardest, strongest, healthiest.
                mon = s.party[i]
                if self.game is None:
                    return 0.0
                if foe is not None and self.game.p.get("base_stats") and mon.stats and foe.stats:
                    # The damage race against the foe out, from both sides' moves and stats.
                    return self._race(mon, foe) * (1 + mon.level / 100)
                hit = max(0.0, max(self.game.move_score(mon, j, foe) for j in range(4)))
                return hit * mon.level * (0.5 + 0.5 * mon.hp / max(1, mon.max_hp))

            def bench(order: list[int]) -> int | None:
                # In a double battle the first two slots are both out: send in one from the bench.
                # The Lv30 Raticate went in ahead of the Lv64 one and Machamp, being first on the
                # list (R47 own-team stretch 4, Route 22 rival).
                picks = [(k, i) for k, i in enumerate(order) if k >= out and i in alive]
                if not picks:
                    return None
                return max(picks, key=lambda p: (worth(p[1]), -p[0]))[0]

            if self.send_tries % 2 == 0 and bench(menu_order(not s.party_menu_open)) is not None:
                # Only take the other reading where it has someone healthy on the bench:
                # the one the send-in was decided on always has.
                s.party_menu_open = not s.party_menu_open
            order = menu_order(s.party_menu_open)
            target = bench(order)
            if target is None:
                return tap(("B",), 30, "switch")
            if not s.party_menu_open and not getattr(self, "send_opened", False):
                # A gets past the faint text (or YES); if the menu is already up (the orders
                # can't tell), the A just opens a box the B shuts. Nothing more this step: the
                # cursor read now is the last menu's, left over (R47 own-team stretch 2: UP, UP
                # from a stale 3 went from the real 0 round to the Lv23 at the bottom, not the
                # Lv61 below the fainted lead). It's read again with the menu up.
                self.send_opened = True
                return tap(("A",), 60, "switch")
            self.send_opened = False
            cur = s.party_cursor if 0 <= s.party_cursor < 6 else 0
            self.queue.append(tap(("B",), 30, "switch"))  # shut a SEND OUT box left open
            step = "DOWN" if target >= cur else "UP"
            self.queue.extend(tap((step,), 20, "switch") for _ in range(abs(target - cur)))
            self.queue.extend([tap(("A",), 40, "switch"), tap(("A",), 90, "switch")])
            return self.queue.popleft()
        self.run_cooldown -= 1
        if wild and live and s.hp_fraction < RUN_BELOW and self.run_cooldown <= 0:
            # RUN: back out to the action menu (FIGHT BAG / POKéMON RUN), then down, right, A.
            self.run_cooldown = 12
            self.queue.extend([tap(("B",), 30, "run"), tap(("B",), 30, "run"), tap(("DOWN",), 20, "run"),
                               tap(("RIGHT",), 20, "run"), tap(("A",), 90, "run"), tap(("A",), 60, "run")])
            return self.queue.popleft()
        if first_step:
            self.throws = 0
            self.switch_train = {"done": False, "t": self.t}
            self.battle_heal, self.battle_heals, self.switched_vs = None, 0, set()
        if not first_step and self._wants_switch_train(s) and (wild or self._raising_bench(s)):
            a = self._switch_train(s)
            if a is not None:
                return a
        if not first_step and not wild and self._reads_battle_menus():
            a = self._battle_heal(s)
            if a is None and self._wants_matchup_switch(s):
                a = self._switch_train(s)
            if a is not None:
                return a
        if wild and self._reads_battle_menus() and (s.ui_screen is not None or self._wants_catch(s)):
            a = self._catch(s)
            if a is not None:
                return a
        elif (first_step and wild and s.bag.get("poke_balls") and self._blind_catch_ok(s)
              and self.rng.random() < self.catch_prob):
            # From the opening message: BAG (right of FIGHT), the Poké Balls
            # pocket (two pockets right of Items), the first ball, USE.
            self.queue.extend([Action((), 0, 240, "catch"), tap(("A",), 200, "catch"), tap(("RIGHT",), 30, "catch"),
                               tap(("A",), 150, "catch"), tap(("RIGHT",), 40, "catch"),
                               tap(("RIGHT",), 40, "catch"), tap(("A",), 40, "catch"),
                               tap(("A",), 400, "catch")])
            return self.queue.popleft()
        # Against trainers, no random presses: a person fighting a rival doesn't wander the bag.
        if self.game is not None and (self.rng.random() < 0.85 or (s.trainer_battle and self._reads_battle_menus())):
            return self._fight(s)
        # Some random presses, so the bag, party and summary screens get used too. B among them
        # backs out of a screen the move sequence can't leave (in a double battle the second
        # Pokémon's cursor can rest on POKéMON, and the sequence then loops in the party screen).
        r = self.rng.random()
        b = "A" if r < 0.6 else "B" if r < 0.8 else self.rng.choice(["UP", "DOWN", "LEFT", "RIGHT"])
        return tap((b,), 40, "battle")

    def _forget_move(self, s: GameState) -> Action:
        """A fifth move wants in: let go of the weakest of the five, as a person would. Pressing
        A drops the first every time, and a Venusaur kept its Lv1 Growl and Growth to Lv72
        while Petal Blizzard, Seed Bomb and Power Whip came and went (R47 own-team stretch 2).
        Status moves count for nothing: the playtester only ever picks damaging ones."""
        # The one whose loss costs the least coverage of the types (a TM just taught for
        # coverage isn't the first to go just because a STAB move hits harder in general).
        _, drop = self.game.best_four(s.forget_species, s.forget_moves)
        cur = s.forget_cursor if 0 <= s.forget_cursor <= 4 else 0
        if cur != drop:
            return tap(("DOWN" if drop > cur else "UP",), 20, "forget")
        return tap(("A",), 60, "forget")

    # --- teaching TMs ---------------------------------------------------------------------

    def _plan_lesson(self, s: GameState) -> bool:
        """Pick the TM that would help the team most (the biggest gain in how well one Pokémon's
        moves hit the types) and start teaching it, if one helps enough."""
        g = self.game
        if g is None or not g.p.get("tm_moves") or not all(k in g.layout for k in ram.TEACH_KEYS):
            return False
        case = g.item("TM_CASE")
        tms = tuple(i for i, n in s.bag.get("tm_hm", []) if n and i < HM_FIRST_ITEM)
        if case is None or not tms or not any(i == case for i, _ in s.bag.get("key_items", [])):
            return False
        key = (tuple((m.personality, tuple(m.moves)) for m in s.party), tms, len(self.lessons_given_up))
        if key == self.lesson_plan_key:
            return False  # nothing changed since the last look
        self.lesson_plan_key = key
        best = None
        for slot, mon in enumerate(s.party):
            if mon.is_egg or not mon.species:
                continue
            known = [m for m in mon.moves if m]
            now = g.coverage(mon.species, known)
            for item in tms:
                move = g.tm_move(item)
                if (move is None or move in known or not g.can_learn_tm(mon.species, item)
                        or (mon.personality, item) in self.lessons_given_up):
                    continue
                after = (g.coverage(mon.species, known + [move]) if len(known) < 4
                         else g.best_four(mon.species, known + [move])[0])
                gain = after / now if now else (2.0 if after else 0.0)
                if gain >= TEACH_GAIN and (best is None or gain > best[0]):
                    best = (gain, slot, item, move, mon.personality)
        if best is None:
            return False
        _, slot, item, move, pid = best
        self.lesson = {"slot": slot, "item": item, "move": move, "personality": pid, "t": self.t, "done": False}
        return True

    def _teach(self, s: GameState) -> Action | None:
        """One press of teaching the planned TM, off each screen's own cursor: START, BAG, the
        Key Items pocket's TM CASE, the TM, USE, the Pokémon, and YES to forget a move (the move
        picker is _forget_move's). Then B back out to the field."""
        L = self.lesson
        mon = next((m for m in s.party if m.personality == L["personality"]), None)
        if mon is None or L["move"] in mon.moves:
            L["done"] = True
        elif self.t - L["t"] > TEACH_PRESSES and not L["done"]:
            L["done"] = True
            self.lessons_given_up.add((L["personality"], L["item"]))
        screen = s.ui_screen
        if screen == "overworld":
            if L["done"]:
                self.lesson = None
                return None
            return tap(("START",), 40, "teach")
        if L["done"]:
            if self.t - L["t"] > TEACH_PRESSES + 200:
                self.lesson = None  # can't tell where it is: let the usual presses take over
                return None
            if screen is None:
                return tap(("A",), 40, "teach")  # the last of the messages
            return tap(("B",), 40, "teach")
        if screen == "start":
            target = s.start_items.index(STARTMENU_BAG) if STARTMENU_BAG in s.start_items else 0
            return self._cursor_to(s.start_cursor, target)
        if screen == "bag":
            if s.bag_pocket != KEY_ITEMS_POCKET:
                return tap(("RIGHT" if s.bag_pocket < KEY_ITEMS_POCKET else "LEFT",), 40, "teach")
            keys = [i for i, n in s.bag.get("key_items", []) if n]
            case = self.game.item("TM_CASE")
            return self._cursor_to(s.bag_row, keys.index(case) if case in keys else 0)
        if screen == "tm_list":
            held = [i for i, n in s.bag.get("tm_hm", []) if n]
            order = sorted(i for i in held if i >= HM_FIRST_ITEM) + sorted(i for i in held if i < HM_FIRST_ITEM)
            if L["item"] not in order:
                L["done"] = True
                return tap(("B",), 40, "teach")
            return self._cursor_to(s.tm_row, order.index(L["item"]))
        if screen == "party_choose":
            slot = next((k for k, m in enumerate(s.party) if m.personality == L["personality"]), 0)
            return self._cursor_to(s.party_cursor, slot)
        # The Bag's and TM Case's menus (USE first), YES to forget a move, and messages.
        return tap(("A",), 40, "teach")

    # --- a sixth team member: Poké Balls and catching ------------------------------------------

    def _balls(self, s: GameState) -> list[int]:
        """The Poké Balls in the bag worth throwing (not a Master Ball), in the pocket's order."""
        master = self.game.item("MASTER_BALL")
        foe = s.active_enemy
        if self.legend_catch is not None and foe is not None and foe.species == self.legend_catch:
            master = None  # the legend the Master Ball is for
        return [i for i, n in s.bag.get("poke_balls", []) if n and i != master]

    def _team_types(self, s: GameState) -> set:
        return {t for m in s.party if not m.is_egg for t in self.game.species_types.get(m.species, [])}

    def _blind_catch_ok(self, s: GameState) -> bool:
        """The odd ball thrown for the Pokédex's sake: only when it can't change the team. With a
        place free a catch joins the party: a Lv. 30s Psyduck took the place a rebuild had freed
        for a Seel, and three workers trained a Golduck instead (R48 own-team stretch 4)."""
        if self.game is None:
            return True
        live = [m for m in s.party if not m.is_egg]
        out = s.party[s.out_slots[0]] if s.out_slots and s.out_slots[0] < len(s.party) else None
        if out is not None and live and out.level < max(m.level for m in live) - BENCH_MARGIN:
            return False  # a weak lead shifts out first: a throw is a hit or two on it
        return self.rebuild is None and len(live) >= 6

    def _wants_catch(self, s: GameState) -> bool:
        """A wild Pokémon worth a place on the team: there's room, it brings a type the team
        doesn't have, it isn't one the team has, and it's not far behind the team."""
        g, foe = self.game, s.active_enemy
        if self.legend_catch is not None and foe is not None and foe.species == self.legend_catch:
            return bool(self._balls(s)) and self.throws < CATCH_TRIES  # a legend: the PC takes it
        if g is None or foe is None or len(s.party) >= 6 or not self._balls(s) or self.throws >= CATCH_TRIES:
            return False
        names = g.p["species"]
        fam = team.family(g, names.get(str(foe.species), ""))
        if any(team.family(g, names.get(str(m.species), "")) == fam for m in s.party if not m.is_egg):
            return False  # one of a family: a Rattata beside a Raticate is no new team member
        live = [m.level for m in s.party if not m.is_egg]
        r = self.rebuild
        if r is not None and r["stage"] == "catch" and self.t - r["t"] < REBUILD_CATCH_PRESSES:
            # The newcomer the rebuild came for, and nothing else while it's looking.
            return foe.species in r["want"] and foe.level >= max(live, default=0) - CATCH_UNDER
        # Not far behind the strongest (a Lv19 Diglett beside three at Lv64 isn't a team member).
        return (bool(set(g.species_types.get(foe.species, [])) - self._team_types(s))
                and foe.level >= max(live, default=0) - CATCH_UNDER)

    def _catch(self, s: GameState) -> Action | None:
        """One press of throwing the best ball: BAG on the action menu, the Poké Balls pocket, the
        ball, USE. None when nothing here is the catch's to press."""
        balls = self._balls(s)
        screen = s.ui_screen
        if screen == "bag":
            if not balls or not self._wants_catch(s) and self.throws == 0:
                return tap(("B",), 30, "catch")
            if s.bag_pocket != POKE_BALLS_POCKET:
                return tap(("RIGHT" if s.bag_pocket < POKE_BALLS_POCKET else "LEFT",), 30, "catch")
            prefer = [g for g, _ in (("MASTER_BALL", 0),) + BALLS if self.game.item(g) in balls]
            ball = self.game.item(prefer[0]) if prefer else balls[0]
            return self._cursor_to(s.bag_row, balls.index(ball), "catch")
        if screen == "bag_context":
            self.throws += 1
            return tap(("A",), 60, "catch")  # USE
        if screen is not None:
            return None
        if s.battle_menu == "action" and self._wants_catch(s):
            cur = s.battle_cursor
            if cur == 1:
                return tap(("A",), 40, "catch")  # BAG
            return tap(({0: "RIGHT"}.get(cur, "UP"),), 20, "catch")  # FIGHT BAG / POKéMON RUN
        if s.battle_menu == "move" and self._wants_catch(s):
            return tap(("B",), 30, "catch")
        return None

    # --- rebuilding the team: the PC, and a better catch --------------------------------------

    def _watch_league(self, s: GameState) -> None:
        """Count losses in each League room: a battle there that ends anywhere else (the
        Pokémon Center after a blackout) was lost."""
        if not s.valid or self.nav is None:
            return
        here = self.nav.name(s.map_id)
        if s.in_battle:
            if here.startswith("PokemonLeague_") and here.endswith("Room"):
                self.league_room = here
            return
        room = self.league_room
        if room is None or here == room:
            # Still in the room: a battle ends on its own map (the blackout's warp comes after),
            # and clearing the room there counted no loss at all. Bruno's eight blackouts never
            # made his room the wall (R48 own-team stretch 4).
            return
        self.league_room = None
        if not here.startswith("PokemonLeague_"):
            self.league_losses[room] = self.league_losses.get(room, 0) + 1

    def _team_foes(self, s: GameState):
        """Who the team is up against. With all eight badges, the whole League, the room it keeps
        losing in (else the one its team does worst against) counted twice: a player plans for
        the fight they fear and doesn't give up the others for it. Before, the next gym leader's
        team. Planning against the whole League alone chose Seel for a team that lost to Bruno
        (R48 own-team stretch 4)."""
        g = self.game
        ids = team.species_ids(g)
        if s.badge_count < 8:
            gym = self._next_gym(s)
            if gym is None:
                return None, []
            return None, [(ids[sp], lvl, mv) for t in g.trainers.values() if gym in t.get("maps", ())
                          and t.get("party") and t["class"] == "LEADER" for sp, lvl, mv in t["party"] if sp in ids]
        rooms = {r: team.league_foes(g, r, s.champion) for r in LEAGUE_ROOMS}
        rooms = {r: f for r, f in rooms.items() if f}
        if not rooms:
            return None, []
        walls = [r for r, n in self.league_losses.items() if n >= REBUILD_LOSSES and r in rooms]
        live = [m for m in s.party if not m.is_egg]
        if walls:
            room = max(walls, key=lambda r: self.league_losses[r])
        else:
            key = ("worst_room", tuple(sorted((m.species, tuple(m.moves)) for m in live)), s.champion)
            if key not in self.fly_cache:
                self.fly_cache[key] = min(rooms, key=lambda r: sum(team.member_score(g, m, rooms[r]) for m in live))
            room = self.fly_cache[key]
        return room, [f for fs in rooms.values() for f in fs] + rooms[room]

    def _plan_rebuild(self, s: GameState) -> bool:
        """A full team with a weak link against what it's up against, and a better Pokémon to catch
        within reach: plan to swap them (team.plan)."""
        g = self.game
        refill = len(s.party) < 6 and s.badge_count >= 8 and self._balls(s)
        if (g is None or self.nav is None or self.t < self.rebuild_rest
                or len(s.party) < 6 and not refill
                or not g.p.get("wild_species") or "s_storage_cursor_pos" not in g.layout
                or not self.nav.knows(s.map_id)):
            return False
        room, foes = self._team_foes(s)
        if not foes:
            return False
        self.rebuild_rest = self.t + (REFILL_REST if refill else REBUILD_REST)  # not again for a while
        live = [m.level for m in s.party if not m.is_egg]
        wild = [m for m, mons in g.p["wild_species"].items()
                if m in self.nav.world.maps and any(hi >= max(live) - CATCH_UNDER for _sp, _lo, hi, _p in mons)
                and "LostCave" not in m and self.bad_catch_maps.get(m, 0) <= self.t]
        maps = self.nav.world.distances((self.nav.name(s.map_id), s.x, s.y), wild,
                                        surf=story.CAN_SURF(s, g), blocked=self.nav.obstacles(s)[0])
        cap = g.p.get("level_caps", {}).get("league", 100)
        if refill:
            # A place empty since a catch that never came (w0 surfed past the Power Plant for 45
            # minutes with five, and five never planned again: R48 own-team stretch 4).
            p = team.refill(g, s.party, foes, maps, max(live), cap, CATCH_UNDER)
            if p is None:
                return False
            self.rebuild = {**p, "stage": "catch", "t": self.t, "room": None,
                            "before": {m.personality for m in s.party}}
            self.notes.append(f"team: a place to fill, {'/'.join(g.species_name(x) for x in sorted(p['want']))}"
                              f" from {p['map']} ({p['score'][1]})")
            return True
        p = team.plan(g, s.party, foes, maps, max(live), cap, CATCH_UNDER, keep=self.rebuilt)
        if p is None:
            return False
        self.rebuild = {**p, "stage": "deposit", "t": self.t, "room": room,
                        "before": {m.personality for m in s.party}}
        self.notes.append(f"team: {g.species_name(next(m.species for m in s.party if m.personality == p['drop']))}"
                            f" to the PC for {'/'.join(g.species_name(x) for x in sorted(p['want']))}"
                            f" from {p['map']} ({room or 'the next gym'}{', a second of one family' if p['dupe'] else ''}, {p['score'][0]} -> {p['score'][1]})")
        return True

    def _rebuild_done(self, s: GameState, ok: bool) -> None:
        r = self.rebuild
        self.rebuild = None
        self.rebuild_rest = self.t + (REBUILD_REST if len(s.party) >= 6 else REFILL_REST)
        if r is not None and r.get("room"):
            self.league_losses.pop(r["room"], None)
        if ok:
            self.rebuilt |= {m.personality for m in s.party} - r["before"]
        new = [m for m in s.party if m.personality not in r["before"]]
        self.notes.append(f"team: {'caught ' + self.game.species_name(new[0].species) if new else 'no catch'}"
                          f" after {r['stage']}")

    def _rebuild_step(self, s: GameState) -> Action | None:
        """One press of the team change: the PC first, then the catch, which the battle's catching
        does once a wanted Pokémon is met (_wants_catch); training it up is the bench's."""
        r = self.rebuild
        if r["stage"] == "deposit":
            if all(m.personality != r["drop"] for m in s.party):
                r["stage"], r["t"] = "leave_pc", self.t
            elif self.t - r["t"] > REBUILD_PC_PRESSES:
                self._rebuild_done(s, False)
                return None
            else:
                return self._deposit(s, r["drop"])
        if r["stage"] == "leave_pc":
            # The field shows for a moment between the boxes and the PC's menu: out once it stays.
            r["field"] = r.get("field", 0) + 1 if s.ui_screen == "overworld" else 0
            if r["field"] >= SHOP_CLOSES:
                r["stage"], r["t"] = "catch", self.t
            else:
                return self._leave_pc(s)  # whatever it takes: presses in the boxes store the team
        if r["stage"] == "catch":
            if s.ui_screen in ("storage", "pc_menu"):
                return self._leave_pc(s)
            if len(s.party) >= 6 or self.t - r["t"] > REBUILD_CATCH_PRESSES:
                self._rebuild_done(s, len(s.party) >= 6)
                return None
            here = self.nav.name(s.map_id)
            if here == r["map"]:
                r["reached"] = True
            elif not r.get("reached") and self.t - r["t"] > REBUILD_REACH_PRESSES:
                # No way there that works (Route 10's river past the Power Plant): another map.
                self.bad_catch_maps[r["map"]] = self.t + BAD_MAP_REST
                self._rebuild_done(s, False)
                self.rebuild_rest = self.t  # the place to fill is planned again straight away
                return None
            if s.ui_screen != "overworld" or self._needs_healing(s):
                return None
            return self._pace_on(s, r["map"])
        return None

    def _wanted_lead(self, s: GameState) -> int | None:
        """The slot that should lead: the weakest while raising the bench (if it can stand up to
        the training map's wild Pokémon), else the strongest. None if the lead is fine as it is."""
        live = [(k, m) for k, m in enumerate(s.party) if not m.is_egg and m.hp > 0]
        if len(live) < 2 or s.party[0].is_egg:
            return None
        top = max(m.level for _k, m in live)
        if self._flag(s, EXP_SHARE_FLAG) and self._raising_bench(s):
            # It shifts out for the strongest on its first turn (_switch_train), so it takes no
            # hits whatever its level: a Lv. 44 Walrein waited at the back for Victory Road's
            # Lv. 47s and got half shares (R48 own-team stretch 4).
            k, weakest = min(live, key=lambda km: (km[1].level, km[0]))
            return k if s.party[0].level > weakest.level else None
        if s.party[0].level < top - BENCH_MARGIN:
            # Back to a strong lead once the bench is raised (or put aside): the League, gyms and
            # trainers on the way see the first in the party first.
            return min(k for k, m in live if m.level == top)
        return None

    def _wants_switch_train(self, s: GameState) -> bool:
        """Leading a wild battle with the bench's weakest: switch to the strongest on the first
        turn. The weakest has battled, so Party Exp. Share gives it the full share, and it takes
        no hits. A Lv. 53 Meditite with Psych Up, Reversal, Rock Tomb and Counter fainted to a
        Lv. 51 Marowak on Victory Road, and fainted ones get nothing (R48 lead probe)."""
        st = getattr(self, "switch_train", None)
        if (st is None or st["done"] or self.t - st["t"] > SWITCH_TRAIN_PRESSES or self.game is None
                or not self._reads_battle_menus() or not s.out_slots
                or (not s.trainer_battle and self._wants_catch(s))):
            return False
        live = [m for m in s.party if not m.is_egg]
        out = s.party[s.out_slots[0]] if s.out_slots[0] < len(s.party) else None
        if out is None or not live or s.battle_type & 1:
            return False
        top = max(m.level for m in live)
        return out.level < top - BENCH_MARGIN and any(m.level == top and m.hp > m.max_hp // 2 for m in live)

    def _switch_train(self, s: GameState) -> Action | None:
        st = self.switch_train
        screen = s.ui_screen
        if screen == "party_choose":
            want = st.get("target")
            k = next((k for k, m in enumerate(s.party) if m.personality == want and m.hp > 0), None)
            if k is not None:
                return self._cursor_to(s.party_cursor, k, "switch_train")
            live = [(k, m) for k, m in enumerate(s.party) if not m.is_egg and m.hp > m.max_hp // 2]
            if not live:
                st["done"] = True
                return tap(("B",), 30, "switch_train")
            top = max(m.level for _k, m in live)
            target = min(k for k, m in live if m.level == top)
            return self._cursor_to(s.party_cursor, target, "switch_train")
        if screen == "party_actions":
            if PARTY_SHIFT not in s.party_actions:
                st["done"] = True
                return tap(("B",), 30, "switch_train")
            a = self._cursor_to(s.party_action_cursor, s.party_actions.index(PARTY_SHIFT), "switch_train")
            if a.buttons == ("A",):
                st["done"] = True  # shifted: the strongest fights from here
            return a
        if s.battle_menu == "action":
            cur = s.battle_cursor
            if cur == BATTLE_POKEMON:
                return tap(("A",), 40, "switch_train")
            return tap(({0: "DOWN", 1: "LEFT", 3: "LEFT"}.get(cur, "DOWN"),), 20, "switch_train")
        if s.battle_menu == "move":
            return tap(("B",), 30, "switch_train")
        return None  # messages: the battle's own presses

    def _plan_lead(self, s: GameState) -> bool:
        g = self.game
        if (g is None or self.nav is None or self.t < self.lead_rest or self.rebuild is not None
                or not all(k in g.layout for k in ram.TEACH_KEYS)):
            return False
        k = self._wanted_lead(s)
        if k is None or k == 0:
            return False
        self.lead_rest = self.t + LEAD_REST
        self.leading = {"personality": s.party[k].personality, "t": self.t, "stage": "pick", "field": 0}
        return True

    def _lead(self, s: GameState) -> Action | None:
        """One press of changing the lead: START, POKéMON, the new lead, SWITCH, the first slot,
        then out of the menus."""
        L = self.leading
        screen = s.ui_screen
        if s.party and s.party[0].personality == L["personality"]:
            L["stage"] = "close"
        if self.t - L["t"] > LEAD_PRESSES:
            L["stage"] = "close"
            if self.t - L["t"] > LEAD_PRESSES + 100:
                self.leading = None
                return None
        if L["stage"] == "close":
            L["field"] = L["field"] + 1 if screen == "overworld" else 0
            if L["field"] >= SHOP_CLOSES:
                self.leading = None
                return None
            return tap(("B",), 30, "lead")
        if screen == "overworld":
            return tap(("B",) if s.field_locked else ("START",), 40, "lead")
        if screen == "start":
            target = s.start_items.index(STARTMENU_POKEMON) if STARTMENU_POKEMON in s.start_items else 1
            return self._cursor_to(s.start_cursor, target, "lead")
        if screen == "party_choose":
            if L["stage"] == "place":  # "Move to where?": the first slot, by the second cursor
                return self._cursor_to(s.party_cursor2, 0, "lead")
            slot = next((k for k, m in enumerate(s.party) if m.personality == L["personality"]), None)
            if slot is None:
                L["stage"] = "close"
                return tap(("B",), 30, "lead")
            return self._cursor_to(s.party_cursor, slot, "lead")
        if screen == "party_actions":
            if PARTY_SWITCH not in s.party_actions:
                L["stage"] = "close"
                return tap(("B",), 30, "lead")
            a = self._cursor_to(s.party_action_cursor, s.party_actions.index(PARTY_SWITCH), "lead")
            if a.buttons == ("A",):
                L["stage"] = "place"
            return a
        return tap(("B",), 30, "lead")

    def _pc_spots(self) -> dict:
        """Where to stand to use each Pokémon Center's PC: {(map, x, y): facing}."""
        if getattr(self, "_pcs", None) is None:
            self._pcs = {}
            for name, m in self.nav.world.maps.items():
                if name.endswith("PokemonCenter_1F"):
                    for sx, sy, kind, _script in m.signs:
                        if kind == "pc":
                            for x, y, d in self.nav.world.adjacent_spots(name, sx, sy, counter=False):
                                self._pcs[(name, x, y)] = d
        return self._pcs

    def _deposit(self, s: GameState, personality: int) -> Action | None:
        """One press of putting a team member in the PC: to the nearest Pokémon Center's PC, A,
        SOMEONE'S PC, DEPOSIT POKéMON, the member, STORE, the box."""
        screen = s.ui_screen
        if screen == "storage":
            slot = next((i for i, m in enumerate(s.party) if m.personality == personality), None)
            area, pos = s.storage_cursor or (-1, -1)
            if slot is None or area != STORAGE_PARTY:
                return tap(("A",), 30, "pc")  # messages ("Which one will you take?")
            if pos != slot:
                return tap(("DOWN" if pos < slot else "UP",), 20, "pc")
            return tap(("A",), 40, "pc")  # the member, STORE, the box
        if screen == "pc_menu":
            if s.pc_cursor != PC_DEPOSIT:
                return tap(("DOWN" if s.pc_cursor < PC_DEPOSIT else "UP",), 20, "pc")
            return tap(("A",), 60, "pc")
        if s.multichoice_open:
            if s.menu_cursor > 0:
                return tap(("UP",), 20, "pc")  # SOMEONE'S (BILL'S) PC is first
            return tap(("A",), 40, "pc")
        if screen != "overworld":
            return tap(("B",), 30, "pc")  # some other menu
        if s.field_locked:
            return tap(("A",), 30, "pc")  # "booted up the PC", "accessed someone's PC"
        spots = self._pc_spots()
        here = (self.nav.name(s.map_id), s.x, s.y)
        if here in spots:
            self._talk(s.map_id, s.x, s.y, spots[here])
            return tap((spots[here],), 10, "pc")
        return self._nav_to(s, "pc", lambda m, x, y: (m, x, y) in spots)

    def _leave_pc(self, s: GameState) -> Action | None:
        """Out of the boxes (CLOSE BOX, YES) and the PC's menus (SEE YA, then its messages)."""
        screen = s.ui_screen
        if screen == "storage":
            area, pos = s.storage_cursor or (-1, -1)
            if area == STORAGE_PARTY and pos != STORAGE_CLOSE:
                return tap(("DOWN" if pos < STORAGE_CLOSE else "UP",), 20, "pc")
            # CLOSE BOX asks "Exit from the BOX?" with NO highlighted: UP to YES, then A. (A alone
            # said NO, again and again, and the presses after that stored two more of the team.)
            self.queue.extend([tap(("UP",), 20, "pc"), tap(("A",), 60, "pc")])
            return tap(("A",), 40, "pc")
        if screen == "pc_menu" or s.multichoice_open:
            return tap(("B",), 40, "pc")
        return tap(("B",), 30, "pc")

    def _pace_on(self, s: GameState, where: str) -> Action | None:
        """Walk to the grass (or cave floor) of `where` and pace about in it: wild Pokémon to meet."""
        world = self.nav.world
        here = self.nav.name(s.map_id)

        def grass(mp, x, y):
            c = world.maps[mp].cell(x, y) if mp in world.maps else None
            return c is not None and bool(c & LAND_ENCOUNTERS) and not c & WALL

        if here == where and grass(here, s.x, s.y):
            mem = self.mem(s.map_id)
            near = [d for d, (dx, dy) in DIRS.items() if grass(here, s.x + dx, s.y + dy) and self._on_map(s, d)]
            options = [d for d in near if (s.x, s.y, d) not in mem.blocked] or near
            if options:
                d = self.rng.choice(options)
                self.last_move = (s.map_id, s.x, s.y, d)
                return Action((d,), tag="move")
        return self._nav_to(s, ("rebuild", where), lambda mp, x, y: mp == where and grass(mp, x, y))

    def _plan_shopping(self, s: GameState) -> bool:
        """Out of Poké Balls with room on the team and money for some: go buy the best ball it can
        afford ten of (or as many as it can)."""
        g = self.game
        if (g is None or self.nav is None or len(s.party) >= 6 or self._balls(s)
                or self.shop_trips >= 3 or not all(k in g.layout for k in ram.SHOP_KEYS)):
            return False
        for name, price in BALLS:
            item = g.item(name)
            if item is not None and s.money >= price * BUY_BALLS or name == "POKE_BALL" and s.money >= price * 3:
                self.shopping = {"item": item, "price": price, "count": min(BUY_BALLS, s.money // price),
                                 "t": self.t, "done": False, "names": BALLS}
                self.shop_trips += 1
                return True
        return False

    def _shop(self, s: GameState) -> Action | None:
        """One press of a shopping trip: to the nearest mart clerk, BUY, the ball, how many, YES,
        then B back out. Balls the mart doesn't sell: the next best it does."""
        p = self.shopping
        if self.t - p["t"] > 2 * p.get("limit", SHOP_PRESSES):
            # Well past its time and still going: it pressed A on the Fly map for 4,000 presses,
            # reading it as the shop's (R48 own-team stretch 5). Drop the trip; B gets out.
            self.shopping = None
            self.heal_shop_rest = self.t + HEAL_SHOP_REST
            return Action(("B",), tag="shop_quit")
        if self._shop_got(s, p) or self.t - p["t"] > p.get("limit", SHOP_PRESSES):
            p["done"] = True
        screen = s.ui_screen
        if screen == "overworld" and p["done"]:
            # The field shows for a press between the shop's menus (after a purchase, back to
            # the list): a few in a row, or a stone's use after it pressed A in the buy list and
            # bought nine more (R48 own-team evolution test).
            p["closes"] = p.get("closes", 0) + 1
            if p["closes"] >= SHOP_CLOSES:
                self.shopping = None
                return None
            return tap(("B",), 30, "shop")
        p["closes"] = 0
        if p["done"] and screen not in (None, "shop_menu", "buy_list", "buy_how_many"):
            # Done, and a screen that isn't the shop's: someone else's (the VS Seeker's START menu,
            # which this B closed and it opened again, for 3,000 presses: R48 own-team item probe).
            self.shopping = None
            return None
        if p["done"]:
            if self.t - p["t"] > p.get("limit", SHOP_PRESSES) + 200:
                self.shopping = None
                return None
            return tap(("A",) if screen is None else ("B",), 40, "shop")
        if screen == "shop_menu":
            return self._cursor_to(s.shop_cursor, 0, "shop")  # BUY
        if screen in ("buy_list", "buy_how_many") and not self._pick_ball(s, p):
            p["done"] = True
            return tap(("B",), 40, "shop")
        if screen == "buy_list":
            items = self._mart_items(s, self.nav.name(s.map_id))
            return self._cursor_to(s.buy_row, items.index(p["item"]), "shop")
        if screen == "buy_how_many":
            items = self._mart_items(s, self.nav.name(s.map_id))
            if 0 <= s.buy_row < len(items) and items[s.buy_row] != p["item"]:
                return tap(("B",), 40, "shop")  # how many of the wrong thing: back to the list
            # The box wraps past what the money covers (top to 1): settle for the top.
            if s.buy_count < p.get("last_count", 0) and p.get("last_press") == "UP":
                p["count"] = p["last_count"]
            p["last_count"] = s.buy_count
            press = "UP" if s.buy_count < p["count"] else "DOWN" if s.buy_count > p["count"] else "A"
            p["last_press"] = press
            return tap((press,), 40 if press == "A" else 20, "shop")
        if screen is not None and screen != "overworld":
            return tap(("B",), 40, "shop")  # some other screen: out of it
        if screen is None:
            return tap(("A",), 40, "shop")  # the clerk's words, YES to the price, "Here you are!"
        # In the field: to the nearest mart clerk, and talk.
        nav = self.nav
        if not nav.knows(s.map_id):
            return None
        spots = {}
        names = p.get("names", BALLS)
        marts = {**(self.game.p.get("store_marts") or {}), **(self.game.p.get("marts") or {})}
        sells = {n for n in marts if any(self.game.item(b) in self._mart_items(s, n) for b, _ in names)}
        for name, m in nav.world.maps.items():
            if name in sells:
                for x, y, d in [sp for ts in nav.talk_spots(s, name, ["Clerk"]) for sp in ts]:
                    spots[(name, x, y)] = d
        here = (nav.name(s.map_id), s.x, s.y)
        if here in spots:
            self._talk(s.map_id, s.x, s.y, spots[here])
            self.queue.append(tap(("A",), 60, "shop"))
            return tap((spots[here],), 10, "shop")
        return self._nav_to(s, "shop", lambda m, x, y: (m, x, y) in spots)

    # --- Fly: from the party menu, to a town on the Fly map ---------------------------------------

    def _can_fly(self, s: GameState) -> bool:
        """HM02 and the Thunder Badge (the hack: no Pokémon need know Fly), on a map Fly works on."""
        g = self.game
        f = (g.p.get("fly") if g else None) or {}
        if not f or not all(k in g.layout for k in ("task_party_actions", "task_fly_map", "s_map_cursor")):
            return False
        if self.t < self.fly_rest_until or f["badge"] not in g.flags or not s.flag(g.flags[f["badge"]]):
            return False
        if not any(i == f["item"] and n for i, n in s.bag.get("tm_hm", [])):
            return False
        return self.nav.name(s.map_id) in f["maps"]

    def _fly_choice(self, s: GameState, goal, no_walk: bool = False):
        """A town to fly to when landing there and walking is shorter than walking from here
        (by FLY_COST tiles for the menus and the flight): the town's entry, or None."""
        if not self._can_fly(s):
            return None
        here = (self.nav.name(s.map_id), s.x, s.y)
        # No way on foot (Victory Road's boulders, back after every load): any town with a way
        # from its landing will do. Indigo Plateau's flight was never taken, and the walk back
        # pushed boulders for 10,000 presses (R48 own-team League probe 5).
        if no_walk:
            walk = 10 ** 6
        elif self.nav.plan is None:
            return None
        else:
            walk = len(self.nav.plan) - self.nav.plan_at.get(here, 0)
        if walk <= FLY_COST:
            return None
        g = self.game
        blocked, _obstacles = self.nav.obstacles(s)
        surf = story.CAN_SURF(s, g)
        best, best_len = None, walk - FLY_COST
        for town in g.p["fly"]["towns"]:
            if town["map"] == here[0] or town["flag"] not in g.flags or not s.flag(g.flags[town["flag"]]):
                continue
            if town["map"] not in self.nav.world.maps:
                continue
            start = (town["map"], town["x"], town["y"])
            if goal(*start):
                n = 0
            else:
                route = self.nav.world.route(start, goal, surf=surf, blocked=blocked)
                if route is None:
                    continue
                n = len(route)
            if n < best_len:
                best, best_len = town, n
        return best

    def _fly_slot(self, s: GameState, tried) -> int:
        """The team member whose menu shows FLY: one that knows it, else the first that could
        learn HM02, else the first (Hack_HmFieldMoveMon); then the others in turn."""
        g = self.game
        bit = g.p["fly"]["item"] - g.p["tm_first_item"]
        learn = g.p.get("tmhm_learnsets", {})
        order = [k for k, m in enumerate(s.party) if not m.is_egg]
        able = [k for k in order if (int(learn.get(str(s.party[k].species), 0)) >> bit) & 1]
        for k in able[:1] + order:
            if k not in tried:
                return k
        return order[0] if order else 0

    def _fly(self, s: GameState) -> Action | None:
        """One press of a flight: START, POKéMON, the team member, FLY, the town's square, A."""
        F = self.flying
        town = F["town"]
        here = self.nav.name(s.map_id) if self.nav and self.nav.knows(s.map_id) else None
        if here == town["map"] and s.ui_screen == "overworld":
            self.flying = None
            self.flights += 1
            return None
        if self.t - F["t"] > FLY_PRESSES:
            self.flying = None
            self.fly_rest_until = self.t + FLY_REST
            return None
        screen = s.ui_screen
        if screen == "overworld":
            if F["chosen"]:
                return tap((), 30, "fly")  # the flight's fade
            if s.field_locked:
                return tap(("B",), 30, "fly")  # a message first
            return tap(("START",), 40, "fly")
        if screen == "start":
            target = s.start_items.index(STARTMENU_POKEMON) if STARTMENU_POKEMON in s.start_items else 1
            return self._cursor_to(s.start_cursor, target, "fly")
        if screen == "party_choose":
            slot = self._fly_slot(s, F["tried"])
            F["slot"] = slot
            return self._cursor_to(s.party_cursor, slot, "fly")
        if screen == "party_actions":
            action = self.game.p["fly"]["action"]
            if action not in s.party_actions:
                F["tried"].add(F.get("slot", 0))
                if len(F["tried"]) >= len(s.party):
                    F["t"] = -FLY_PRESSES  # no one shows FLY: give it up
                return tap(("B",), 30, "fly")
            return self._cursor_to(s.party_action_cursor, s.party_actions.index(action), "fly")
        if screen == "fly_map":
            if s.fly_cursor is None:
                return tap((), 10, "fly")  # the cursor is moving
            x, y = s.fly_cursor
            cells = [tuple(c) for c in town.get("cells", [town["cursor"]])]
            if (x, y) in cells:
                F["chosen"] = True
                return tap(("A",), 60, "fly")
            # Short presses: the cursor keeps moving while a direction is held, and a 6-frame
            # press took it two squares, back and forth past Celadon's.
            tx, ty = min(cells, key=lambda c: abs(c[0] - x) + abs(c[1] - y))
            if x != tx:
                return Action(("RIGHT" if tx > x else "LEFT",), 2, 14, "fly")
            return Action(("DOWN" if ty > y else "UP",), 2, 14, "fly")
        if F["chosen"]:
            return tap((), 30, "fly")  # the flight
        return tap(("B",), 30, "fly")  # a message (and out of any other screen)

    def _mart_items(self, s: GameState, mp: str) -> list:
        """What the clerk on `mp` sells now: a mart's list, or a store floor's (Celadon 4F sells
        more evolution items from the fifth badge on)."""
        g = self.game
        if mp in (g.p.get("marts") or {}):
            return g.p["marts"][mp]
        out = []
        for L in (g.p.get("store_marts") or {}).get(mp, []):
            if L["flag"] is None or (L["flag"] in g.flags and s.flag(g.flags[L["flag"]])):
                out = L["items"]
        return out

    def _shop_got(self, s: GameState, p: dict) -> bool:
        if p.get("kind") == "heal":
            return self._count(s, p["item"]) >= p["want"]
        if p.get("kind") == "evo":
            return any(i == p["item"] and n for i, n in s.bag.get("items", []))
        return bool(self._balls(s))

    def _evo_choice(self, s: GameState):
        """A team member that evolves by an item, and the item: (personality, item name). Not
        species that also evolve by leveling up (Slowpoke, Kirlia). With a
        choice (Eevee, Gloom, Poliwhirl), the evolution that brings the team the most types it
        doesn't have. The R47 own-team stretches took a Vulpix to Lv. 64 and the Elite Four."""
        g = self.game
        evos, items = g.p.get("evolutions"), g.p.get("evo_items")
        if not evos or not items:
            return None
        ids = {name: int(k) for k, name in g.p["species"].items()}
        for k, mon in enumerate(s.party):
            if mon.is_egg:
                continue
            options = evos.get(g.p["species"].get(str(mon.species), ""), [])
            if not options or any(o[0].startswith("LEVEL") for o in options):
                continue  # leveling up does it (Slowpoke, Kirlia, Snorunt)
            options = [o for o in options if o[0] == "ITEM" and o[1] in items
                       and (mon.personality, o[1]) not in self.evo_given_up]
            if not options:
                continue
            others = {ty for j, m in enumerate(s.party) if j != k and not m.is_egg
                      for ty in g.species_types.get(m.species, [])}
            best = max(options, key=lambda o: len(set(g.species_types.get(ids.get(o[2], 0), [])) - others))
            return mon.personality, best[1]
        return None

    def _plan_evolution(self, s: GameState) -> bool:
        """An evolution item for the team: use it if it's in the Bag, else go buy it where a clerk
        sells it, with money to spare."""
        g = self.game
        if g is None or self.nav is None or not all(k in g.layout for k in ram.TEACH_KEYS):
            return False
        choice = self._evo_choice(s)
        if choice is None:
            return False
        personality, name = choice
        info = g.p["evo_items"][name]
        if any(i == info["id"] and n for i, n in s.bag.get("items", [])):
            self.evo_use = {"item": info["id"], "name": name, "personality": personality, "t": self.t,
                            "used": False, "species": next(m.species for m in s.party if m.personality == personality)}
            return True
        if (not all(k in g.layout for k in ram.SHOP_KEYS) or self.evo_trips.get(name, 0) >= EVO_TRIPS
                or s.money < info["price"] + EVO_MONEY_LEFT):
            return False
        marts = {**(g.p.get("store_marts") or {}), **(g.p.get("marts") or {})}
        if not any(info["id"] in self._mart_items(s, n) for n in marts):
            return False
        self.evo_trips[name] = self.evo_trips.get(name, 0) + 1
        self.shopping = {"item": info["id"], "price": info["price"], "count": 1, "max": 1, "kind": "evo", "limit": EVO_SHOP_PRESSES,
                         "t": self.t, "done": False, "names": ((name, info["price"]),)}
        return True

    def _use_evo_item(self, s: GameState) -> Action | None:
        """One press of using an evolution item: START, BAG, the Items pocket's item, USE, the
        team member; the evolution scene takes it from there."""
        p = self.evo_use
        mon = next((m for m in s.party if m.personality == p["personality"]), None)
        if mon is None or mon.species != p["species"] or s.evolving:
            self.evo_use = None  # evolved (or gone): the scene is the evolving handler's
            return None
        if self.t - p["t"] > EVO_PRESSES:
            self.evo_given_up.add((p["personality"], p["name"]))
            self.evo_use = None
            return None
        screen = s.ui_screen
        if screen == "overworld" and s.field_locked:
            return tap(("B",), 30, "evolve")  # a message first (the nurse's, the clerk's)
        if screen == "overworld":
            if p["used"]:
                p["closes"] = p.get("closes", 0) + 1
                if p["closes"] > 6:  # used and nothing happened: the game won't
                    self.evo_given_up.add((p["personality"], p["name"]))
                    self.evo_use = None
                    return None
            return tap(("START",), 40, "evolve")
        if screen == "start":
            target = s.start_items.index(STARTMENU_BAG) if STARTMENU_BAG in s.start_items else 0
            return self._cursor_to(s.start_cursor, target, "evolve")
        if screen == "bag":
            if s.bag_pocket != ITEMS_POCKET:
                return tap(("LEFT",), 40, "evolve")
            held = [i for i, n in s.bag.get("items", []) if n]
            if p["item"] not in held:
                self.evo_use = None
                return tap(("B",), 40, "evolve")
            return self._cursor_to(s.bag_row, held.index(p["item"]), "evolve")
        if screen == "bag_context":
            return tap(("A",), 60, "evolve")  # USE, the first of its menu
        if screen == "party_choose":
            slot = next(k for k, m in enumerate(s.party) if m.personality == p["personality"])
            if s.party_cursor == slot:
                p["used"] = True
            return self._cursor_to(s.party_cursor, slot, "evolve")
        if screen in ("shop_menu", "buy_list", "buy_how_many") or not p["used"]:
            return tap(("B",), 40, "evolve")  # out of another screen (an A in a buy list buys)
        return tap(("A",), 40, "evolve")  # its messages

    # --- healing items: stocking, between League rooms, in battle ---------------------------------

    def _count(self, s: GameState, item) -> int:
        return sum(n for i, n in s.bag.get("items", []) if i == item)

    def _first_held(self, s: GameState, names) -> tuple | None:
        """The first of `names` (name, ...) in the Bag: (item id, the entry)."""
        g = self.game
        for entry in names:
            item = g.item(entry[0])
            if item is not None and self._count(s, item):
                return item, entry
        return None

    def _plan_heal_shopping(self, s: GameState) -> bool:
        """With all eight badges, stock healing items for the League: the first of STOCK short of
        its number that the money covers, as many as it covers. Not from inside the League."""
        g = self.game
        if (g is None or self.nav is None or s.badge_count < 8 or self.t < self.heal_shop_rest
                or not all(k in g.layout for k in ram.SHOP_KEYS) or self.shopping is not None
                or self.nav.name(s.map_id) in LEAGUE_ROOMS):
            return False
        # The next item straight after the last (a player buys the whole list at the counter: one
        # a trip, then a rest, took Revives alone into the League, R48 own-team League probe 4),
        # unless the last trip came back without it.
        last, self.heal_last = getattr(self, "heal_last", None), None
        if last is not None and self._count(s, last[0]) <= last[1]:
            self.heal_shop_rest = self.t + HEAL_SHOP_REST
            return False
        marts = {**(g.p.get("store_marts") or {}), **(g.p.get("marts") or {})}
        for name, price, want in STOCK:
            item = g.item(name)
            have = self._count(s, item) if item is not None else want
            if have >= want or s.money < price or not any(item in self._mart_items(s, n) for n in marts):
                continue
            self.shopping = {"item": item, "price": price, "count": min(want - have, s.money // price),
                             "max": want - have, "want": want, "kind": "heal", "limit": EVO_SHOP_PRESSES,
                             "t": self.t, "done": False, "names": ((name, price),)}
            self.heal_last = (item, have)
            return True
        self.heal_shop_rest = self.t + HEAL_SHOP_REST
        return False

    def _plan_league_heal(self, s: GameState) -> bool:
        """Between League rooms (no nurse until it's over): a Revive for a fainted member, then a
        healing item for one under LEAGUE_HEAL_BELOW of its HP, the smallest that does."""
        g = self.game
        if (g is None or self.nav is None or s.field_locked or s.in_battle
                or self.nav.name(s.map_id) not in LEAGUE_ROOMS or not all(k in g.layout for k in ram.TEACH_KEYS)):
            return False
        live = [m for m in s.party if not m.is_egg]
        down = [m for m in live if m.hp == 0]
        rev = self._first_held(s, REVIVES)
        if down and rev:
            m = max(down, key=lambda m: m.level)
            self.heal_use = {"item": rev[0], "personality": m.personality, "t": self.t, "used": False,
                             "count": self._count(s, rev[0])}
            return True
        low = [m for m in live if 0 < m.hp < m.max_hp * LEAGUE_HEAL_BELOW]
        if not low:
            return False
        m = min(low, key=lambda m: m.hp / max(1, m.max_hp))
        missing = m.max_hp - m.hp
        held = [(g.item(n), amt) for n, _p, amt in HEALS if g.item(n) is not None and self._count(s, g.item(n))]
        if not held:
            return False
        enough = [h for h in held if h[1] is None or h[1] >= missing * 0.8]
        item = (enough[-1] if enough else held[0])[0]  # the smallest that does (HEALS is biggest first)
        self.heal_use = {"item": item, "personality": m.personality, "t": self.t, "used": False,
                         "count": self._count(s, item)}
        return True

    def _use_heal(self, s: GameState) -> Action | None:
        """One press of using a healing item out of battle: START, BAG, the item, USE, the member,
        its message, then out of the Bag."""
        p = self.heal_use
        if p is None:
            return None
        if self._count(s, p["item"]) < p["count"]:
            p["used"] = True
        if self.t - p["t"] > HEAL_USE_PRESSES:
            p["used"] = True
            p["closes"] = 99
        screen = s.ui_screen
        if p["used"]:
            if screen == "overworld" and not s.field_locked:
                p["closes"] = p.get("closes", 0) + 1
                if p["closes"] >= SHOP_CLOSES:
                    self.heal_use = None
                    return None
                return tap((), 10, "heal_item")
            if self.t - p["t"] > HEAL_USE_PRESSES + 100:
                self.heal_use = None
                return None
            return tap(("B",) if screen not in (None,) else ("A",), 30, "heal_item")
        if screen == "overworld" and s.field_locked:
            return tap(("B",), 30, "heal_item")
        if screen == "overworld":
            return tap(("START",), 40, "heal_item")
        if screen == "start":
            target = s.start_items.index(STARTMENU_BAG) if STARTMENU_BAG in s.start_items else 0
            return self._cursor_to(s.start_cursor, target, "heal_item")
        if screen == "bag":
            if s.bag_pocket != ITEMS_POCKET:
                return tap(("LEFT",), 40, "heal_item")
            held = [i for i, n in s.bag.get("items", []) if n]
            if p["item"] not in held:
                p["used"] = True
                return tap(("B",), 40, "heal_item")
            return self._cursor_to(s.bag_row, held.index(p["item"]), "heal_item")
        if screen == "bag_context":
            return tap(("A",), 60, "heal_item")  # USE
        if screen == "party_choose":
            slot = next((k for k, m in enumerate(s.party) if m.personality == p["personality"]), None)
            if slot is None:
                p["used"] = True
                return tap(("B",), 30, "heal_item")
            return self._cursor_to(s.party_cursor, slot, "heal_item")
        return tap(("A",), 40, "heal_item")  # its messages

    def _race(self, mon, foe) -> float:
        """Our damage race against the foe out: hits it takes to bring us down over hits we take to
        bring it down, from both sides' moves and stats, a little better for the faster."""
        g = self.game
        ours = max((team.move_damage(g, mon, k, foe) for k in range(4)), default=0.0)
        theirs = max((team.move_damage(g, foe, k, mon) for k in range(4)), default=0.0)
        if ours <= 0:
            return 0.0
        if theirs <= 0:
            return team.RACE_CAP
        r = (mon.hp / max(1, mon.max_hp) / theirs) / (max(1, foe.hp) / max(1, foe.max_hp) / ours)
        if len(mon.stats or ()) == 5 and len(foe.stats or ()) == 5:
            r *= team.FASTER if mon.stats[2] > foe.stats[2] else 1 / team.FASTER
        return min(r, team.RACE_CAP)

    def _wants_matchup_switch(self, s: GameState) -> bool:
        """A trainer's Pokémon out that wins the damage race badly against ours, and one on the
        bench that wins it: switch to it, once per foe. Annihilape stayed in against Psychic
        Slowbro and Starmie (R48 own-team League probe)."""
        st = getattr(self, "switch_train", None)
        if st is not None and st.get("target") is not None and not st["done"] and self.t - st["t"] < 80:
            return True  # one under way
        g = self.game
        if (g is None or not g.p.get("base_stats") or s.battle_menu != "action" or not s.trainer_battle
                or s.battle_type & 1 or not s.out_slots or s.out_slots[0] >= len(s.party)):
            return False
        mon, foe = s.party[s.out_slots[0]], s.active_enemy
        if foe is None or mon.hp == 0 or foe.personality in self.switched_vs:
            return False
        now = self._race(mon, foe)
        if now >= MATCHUP_SWITCH_BELOW:
            return False
        bench = [(self._race(m, foe), m) for k, m in enumerate(s.party)
                 if k != s.out_slots[0] and not m.is_egg and m.hp > m.max_hp // 2]
        if not bench:
            return False
        r, best = max(bench, key=lambda b: b[0])
        if r < max(1.0, 2 * now):
            return False
        self.switched_vs.add(foe.personality)
        self.switch_train = {"done": False, "t": self.t, "target": best.personality}
        return True

    def _battle_heal(self, s: GameState) -> Action | None:
        """A strong member low in a trainer battle, a foe it can't knock out this turn and that
        can't knock it out from full: a healing item from the Bag (BAG, the Items pocket, the
        item, USE, the member). At most BATTLE_HEALS a battle."""
        g = self.game
        p = self.battle_heal
        if p is not None:
            if self._count(s, p["item"]) < p["count"] or self.t - p["t"] > HEAL_USE_PRESSES:
                self.battle_heal = None
                self.battle_heals += 1 if self.t - p["t"] <= HEAL_USE_PRESSES else BATTLE_HEALS
                return None
            return self._battle_heal_press(s, p)
        if (g is None or not g.p.get("base_stats") or s.battle_menu != "action" or self.battle_heals >= BATTLE_HEALS
                or s.battle_type & 1 or not s.out_slots or s.out_slots[0] >= len(s.party)):
            return None
        mon, foe = s.party[s.out_slots[0]], s.active_enemy
        live = [m.level for m in s.party if not m.is_egg]
        if (foe is None or mon.hp == 0 or mon.hp >= mon.max_hp * BATTLE_HEAL_BELOW
                or mon.level < max(live) - BENCH_MARGIN):
            return None
        left = foe.hp / max(1, foe.max_hp)
        if max((team.move_damage(g, mon, k, foe) for k in range(4)), default=0.0) * 0.85 >= left:
            return None  # it goes down to this turn's hit
        if max((team.move_damage(g, foe, k, mon) for k in range(4)), default=0.0) * mon.max_hp >= mon.max_hp * 0.9:
            return None  # it would knock ours out healed or not
        held = self._first_held(s, HEALS)
        if held is None:
            return None
        self.battle_heal = {"item": held[0], "personality": mon.personality, "count": self._count(s, held[0]),
                            "t": self.t}
        return self._battle_heal_press(s, self.battle_heal)

    def _battle_heal_press(self, s: GameState, p: dict) -> Action:
        screen = s.ui_screen
        if screen == "bag":
            if s.bag_pocket != ITEMS_POCKET:
                return tap(("LEFT",), 30, "heal_item")
            held = [i for i, n in s.bag.get("items", []) if n]
            if p["item"] not in held:
                p["t"] = -HEAL_USE_PRESSES  # gone: give it up
                return tap(("B",), 30, "heal_item")
            return self._cursor_to(s.bag_row, held.index(p["item"]), "heal_item")
        if screen == "bag_context":
            return tap(("A",), 60, "heal_item")  # USE
        if screen == "party_choose":
            slot = next((k for k, m in enumerate(s.party) if m.personality == p["personality"]), 0)
            return self._cursor_to(s.party_cursor, slot, "heal_item")
        if s.battle_menu == "action":
            cur = s.battle_cursor
            if cur == 1:
                return tap(("A",), 40, "heal_item")  # BAG
            return tap(({0: "RIGHT"}.get(cur, "UP"),), 20, "heal_item")
        if s.battle_menu == "move":
            return tap(("B",), 30, "heal_item")
        return tap(("A",), 30, "heal_item")  # its messages

    def _pick_ball(self, s: GameState, p: dict) -> bool:
        """The ball to buy at this mart, once: the planned one if it sells it, else the best it
        sells that the money covers, as many as it covers up to ten. The how-many box can come
        up without the list ever being read (the clerk's A carries through), so this runs at
        either. False: nothing here it can buy."""
        if p.get("picked") == self.nav.name(s.map_id):
            return True
        items = self._mart_items(s, self.nav.name(s.map_id))
        if p["item"] not in items:
            afford = [(self.game.item(n), pr) for n, pr in p.get("names", BALLS)
                      if self.game.item(n) in items and s.money >= pr]
            if not afford:
                return False
            p["item"], p["price"] = afford[0]
        p["count"] = min(p.get("max", BUY_BALLS), s.money // p["price"])
        if p["count"] < 1:
            # Not one it can pay for (the money went since it was planned): pressing down to zero
            # in the how-many box wrapped round for 4,000 presses (R48 own-team League probe 6).
            return False
        p["picked"] = self.nav.name(s.map_id)
        return p["count"] > 0

    @staticmethod
    def _cursor_to(cursor: int, target: int, tag: str = "teach") -> Action:
        if cursor == target:
            return tap(("A",), 40, tag)
        return tap(("DOWN" if cursor < target or cursor < 0 else "UP",), 20, tag)

    def _reads_battle_menus(self) -> bool:
        lay = self.game.layout if self.game is not None else {}
        return all(k in lay for k in ram.BATTLE_MENU_KEYS)

    def _move_slot(self, mon, foe) -> int:
        """team.battle_move's pick from real stats, else the plain power-and-type one."""
        if mon is None:
            return 0
        slot = team.battle_move(self.game, mon, foe) if self.game.p.get("base_stats") else None
        return slot if slot is not None else self.game.best_move(mon, foe)

    def _fight_by_menu(self, s: GameState) -> Action:
        """FIGHT, then the best move, one press at a time off the menus themselves. A fixed run
        of presses lost its FIGHT to the "Go! RATICATE!" text, and the RIGHT meant for the move
        took the cursor to BAG: whole turns went by in the bag while the rival hit (R47
        own-team stretch 4, Route 22)."""
        self.queue.clear()
        if not s.battle_screen:
            return tap(("B",), 30, "fight")  # the bag or party screen: back to the battle
        if s.battle_menu == "action":
            if s.battle_cursor == 0:
                return tap(("A",), 30, "fight")
            return tap(("LEFT" if s.battle_cursor & 1 else "UP",), 10, "fight")
        if s.battle_menu == "move":
            slot_of = s.out_slots[1 if s.battle_menu_battler == 2 else 0] if len(s.out_slots) > (
                1 if s.battle_menu_battler == 2 else 0) else None
            mon = s.party[slot_of] if slot_of is not None and slot_of < len(s.party) else s.active
            foe = s.active_enemy
            slot = self._move_slot(mon, foe)
            cur = s.battle_cursor if 0 <= s.battle_cursor < 4 else 0
            if cur == slot:
                return tap(("A",), 30, "fight")
            if (cur & 1) != (slot & 1):
                return tap(("RIGHT" if slot & 1 else "LEFT",), 10, "fight")
            return tap(("DOWN" if slot & 2 else "UP",), 10, "fight")
        if s.battle_menu == "target":
            return tap(("A",), 30, "fight")
        return tap(("A",), 30, "fight")  # text and animations: move them along

    def _fight(self, s: GameState) -> Action:
        """FIGHT, then the best move. The cursors remember where they were, so first push
        them to the top left (FIGHT; the first move) and go from there."""
        if self._reads_battle_menus():
            return self._fight_by_menu(s)
        mon, foe = s.active, s.active_enemy
        slot = self._move_slot(mon, foe)
        seq = [tap(("UP",), 15, "fight"), tap(("LEFT",), 15, "fight"), tap(("A",), 40, "fight"),
               tap(("UP",), 15, "fight"), tap(("LEFT",), 15, "fight")]
        # Nothing changing (no HP or PP moved) for several tries: a stray press left it in the
        # bag or a submenu the sequence can't leave, so back out first. Not every time: in a
        # double battle B would cancel the first Pokémon's move.
        mark = (mon.hp if mon else None, foe.hp if foe else None, tuple(mon.pp) if mon else ())
        self.fight_stall = getattr(self, "fight_stall", 0) + 1 if mark == getattr(self, "fight_mark", None) else 0
        self.fight_mark = mark
        if mark != getattr(self, "stall_mark", None):
            self.stall_mark, self.stalls = mark, 0
        if self.fight_stall >= 4:
            self.fight_stall = 0
            self.stalls += 1
            seq = [tap(("B",), 30, "fight") for _ in range(4)] + seq
            if self.stalls % 3 == 0:
                # Still nothing: maybe the party screen that wants someone sent in (B can't
                # leave it). Pick a Pokémon further down the list and SEND OUT.
                down = self.rng.randint(1, 5)
                seq = [tap(("DOWN",), 20, "fight") for _ in range(down)] + \
                      [tap(("A",), 40, "fight"), tap(("A",), 90, "fight")] + seq
        if slot in (1, 3):
            seq.append(tap(("RIGHT",), 15, "fight"))
        if slot in (2, 3):
            seq.append(tap(("DOWN",), 15, "fight"))
        seq += [tap(("A",), 120, "fight"), tap(("A",), 60, "fight"), tap(("A",), 60, "fight")]
        self.queue.extend(seq[1:])
        return seq[0]

    def _menu_excursion(self) -> None:
        """Open START and wander the menus a little, then back out."""
        self.queue.append(tap(("START",), 30, "menu"))
        for _ in range(self.rng.randint(1, 3)):
            self.queue.append(tap((self.rng.choice(["DOWN", "DOWN", "UP"]),), 15, "menu"))
        self.queue.append(tap(("A",), 60, "menu"))
        for _ in range(self.rng.randint(0, 6)):
            self.queue.append(tap((self.rng.choice(["UP", "DOWN", "LEFT", "RIGHT", "A", "B"]),), 25, "menu"))
        for _ in range(5):
            self.queue.append(tap(("B",), 30, "menu"))
