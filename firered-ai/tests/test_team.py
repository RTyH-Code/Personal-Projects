"""Planning the team (team.py) and the explorer's PC visit."""

import os
import random
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from firered_ai import team  # noqa: E402
from firered_ai.explorer import Explorer  # noqa: E402
from firered_ai.game import Game  # noqa: E402
from firered_ai.ram import GameState  # noqa: E402
from firered_ai.world import World  # noqa: E402

G = Game.load("firered_qol_hard")
IDS = team.species_ids(G)
MOVES = {m["name"]: int(k) for k, m in G.p["moves"].items()}


def mon(species, moves, personality, level=64):
    return SimpleNamespace(species=IDS[species], moves=[MOVES[m] for m in moves], personality=personality,
                           level=level, is_egg=False, hp=100, max_hp=100)


# R48 own-team stretches 1-3: this team, at the League's level cap, lost to Bruno about 60 times.
STUCK = [mon("VENUSAUR", ["GIGA_DRAIN", "SLUDGE_BOMB", "SLEEP_POWDER", "SYNTHESIS"], 1),
         mon("RATICATE", ["HYPER_FANG", "QUICK_ATTACK", "CRUNCH", "SUPER_FANG"], 2),
         mon("RATICATE", ["HYPER_FANG", "QUICK_ATTACK", "CRUNCH", "SUPER_FANG"], 3),
         mon("MACHAMP", ["CROSS_CHOP", "ROCK_SLIDE", "BULK_UP", "EARTHQUAKE"], 4),
         mon("GYARADOS", ["WATERFALL", "DRAGON_DANCE", "EARTHQUAKE", "BITE"], 5),
         mon("NINETALES", ["FLAMETHROWER", "CONFUSE_RAY", "WILL_O_WISP", "EXTRASENSORY"], 6)]
NEAR_LEAGUE = {"VictoryRoad_1F": 140, "VictoryRoad_2F": 70, "Route23": 30, "Route22": 330, "Route2": 430}


def test_families_and_what_they_become_at_the_cap():
    assert team.family(G, "RATICATE") == "RATTATA"
    assert team.family(G, "MEDICHAM") == "MEDITITE"
    assert team.finals(G, "MEDITITE", 64) == ["MEDICHAM"]
    assert team.finals(G, "MEDITITE", 30) == ["MEDITITE"]  # Lv. 37: not under a cap of 30
    assert "VILEPLUME" in team.finals(G, "ODDISH", 64)  # by level, then a Leaf Stone from the store


def test_the_league_rooms_have_their_teams():
    bruno = team.league_foes(G, "PokemonLeague_BrunosRoom", False)
    assert {G.species_name(f[0]) for f in bruno} >= {"MACHAMP", "HITMONLEE", "GOLEM"}
    assert all(f[1] < 70 for f in bruno)
    assert all(f[1] > 70 for f in team.league_foes(G, "PokemonLeague_BrunosRoom", True))  # round 2


def test_a_second_raticate_goes_for_a_fighting_answer_against_bruno():
    foes = team.league_foes(G, "PokemonLeague_BrunosRoom", False)
    assert team.member_score(G, STUCK[1], foes) < team.member_score(G, STUCK[0], foes)  # Normal vs Fighting
    p = team.plan(G, STUCK, foes, NEAR_LEAGUE, 64, 64, 30)
    assert p["drop"] in (2, 3) and p["dupe"]
    # Annihilape (Fighting/Ghost: Bruno's Fighting and Normal moves miss it) or Medicham.
    assert p["want"] & {IDS["MANKEY"], IDS["PRIMEAPE"], IDS["MEDITITE"]}
    assert p["score"][1] > 2 * p["score"][0]


def test_no_change_without_a_better_catch_in_reach():
    foes = team.league_foes(G, "PokemonLeague_BrunosRoom", False)
    unique = [m for m in STUCK if m.personality != 3]
    assert team.plan(G, unique, foes, {"Route2": 430}, 64, 64, 30) is None  # Lv. 5 Rattata are no help
    keep = {m.personality for m in STUCK}
    assert team.plan(G, STUCK, foes, NEAR_LEAGUE, 64, 64, 30, keep=keep) is None


def state(**kw):
    base = dict(valid=True, map_id=(1, 0), x=5, y=5, party=STUCK, badge_count=8, ui_screen="overworld")
    base.update(kw)
    return GameState(**{k: v for k, v in base.items() if k in GameState.__dataclass_fields__})


def test_the_pc_deposit_walks_the_menus_to_the_member():
    ex = Explorer(random.Random(0), game=G, world=World.load(G.name))
    s = state(ui_screen="pc_menu", pc_cursor=0)
    assert ex._deposit(s, 3).buttons == ("DOWN",)  # to DEPOSIT
    assert ex._deposit(state(ui_screen="pc_menu", pc_cursor=1), 3).buttons == ("A",)
    assert ex._deposit(state(ui_screen="storage", storage_cursor=(1, 0)), 3).buttons == ("DOWN",)
    assert ex._deposit(state(ui_screen="storage", storage_cursor=(1, 2)), 3).buttons == ("A",)  # slot 2
    assert ex._deposit(state(multichoice_open=True, menu_cursor=1, ui_screen=None), 3).buttons == ("UP",)


def test_leaving_the_boxes_says_yes_to_exit():
    """CLOSE BOX asks "Exit from the BOX?" with NO highlighted: A alone said NO for 200 presses,
    and the presses after that stored two more of the team (R48 rebuild probe)."""
    ex = Explorer(random.Random(0), game=G, world=World.load(G.name))
    assert ex._leave_pc(state(ui_screen="storage", storage_cursor=(1, 4))).buttons == ("DOWN",)
    a = ex._leave_pc(state(ui_screen="storage", storage_cursor=(1, 6)))
    assert a.buttons == ("A",) and [q.buttons for q in ex.queue] == [("UP",), ("A",)]


def test_pcs_are_in_every_pokemon_center():
    ex = Explorer(random.Random(0), game=G, world=World.load(G.name))
    spots = ex._pc_spots()
    centers = {m for m in ex.nav.world.maps if m.endswith("PokemonCenter_1F")}
    assert {m for m, _x, _y in spots} >= centers - {"IndigoPlateau_PokemonCenter_1F"} or len(spots) > 20
    assert all(d == "UP" for d in spots.values())


def test_one_of_a_family_is_no_new_team_member():
    """R47/R48 own-team runs went to the League with two Raticate: a Rattata beside a Raticate
    looked like a new species to the catch."""
    ex = Explorer(random.Random(0), game=G, world=World.load(G.name))
    five = STUCK[:2] + STUCK[3:]

    def meets(species):
        foe = SimpleNamespace(species=IDS[species], level=60, hp=50, is_egg=False)
        return state(party=five, in_battle=True, bag={"poke_balls": [(4, 10)]}, enemy_party=[foe])

    assert ex._wants_catch(meets("MEDITITE"))
    assert not ex._wants_catch(meets("RATTATA"))
    ex.rebuild = {"stage": "catch", "t": ex.t, "want": {IDS["ODDISH"]}}
    assert not ex._wants_catch(meets("MEDITITE"))  # looking for the rebuild's newcomer only
    assert ex._wants_catch(meets("ODDISH"))


def test_the_lead_changes_through_the_party_menu():
    """START, POKéMON, the new lead, SWITCH, then "Move to where?" by the second cursor
    (slotId2): the first cursor stays on the one moving, and UP on it went on for 200 presses."""
    ex = Explorer(random.Random(0), game=G, world=World.load(G.name))
    ex.leading = {"personality": 3, "t": ex.t, "stage": "pick", "field": 0}
    assert ex._lead(state(ui_screen="party_choose", party_cursor=0)).buttons == ("DOWN",)
    assert ex._lead(state(ui_screen="party_choose", party_cursor=2)).buttons == ("A",)
    s = state(ui_screen="party_actions", party_actions=(0, 1, 3, 2), party_action_cursor=0)
    assert ex._lead(s).buttons == ("DOWN",)
    assert ex._lead(state(ui_screen="party_actions", party_actions=(0, 1, 3, 2),
                          party_action_cursor=1)).buttons == ("A",)
    assert ex.leading["stage"] == "place"
    s = state(ui_screen="party_choose", party_cursor=2, party_cursor2=1)
    assert ex._lead(s).buttons == ("UP",)  # the second cursor, not the first
    swapped = [STUCK[2], STUCK[1], STUCK[0]] + STUCK[3:]
    assert ex._lead(state(ui_screen="party_choose", party=swapped)).buttons == ("B",)  # done: out


def test_a_weak_lead_switches_out_on_the_first_turn():
    """Party Exp. Share gives full Exp. to every Pokémon that battled: the weak lead is in, then
    out for the strongest, and takes no hits (R48 lead probe: Exp. about doubled)."""
    ex = Explorer(random.Random(0), game=G, world=World.load(G.name))
    weak = mon("MEDITITE", ["PSYCH_UP", "REVERSAL", "ROCK_TOMB", "COUNTER"], 9, level=53)
    party = [weak] + STUCK[:1] + STUCK[3:]
    foe = SimpleNamespace(species=IDS["MAROWAK"], level=51, hp=100, is_egg=False)
    s = state(party=party, in_battle=True, out_slots=(0,), enemy_party=[foe], battle_menu="action",
              battle_cursor=0, ui_screen=None)
    ex.switch_train = {"done": False, "t": ex.t}
    if not ex._reads_battle_menus():
        return
    assert ex._wants_switch_train(s)
    assert ex._switch_train(s).buttons == ("DOWN",)  # to POKéMON
    s2 = state(party=party, in_battle=True, out_slots=(0,), enemy_party=[foe], ui_screen="party_choose",
               party_cursor=0)
    assert ex._switch_train(s2).buttons == ("DOWN",)  # to the Lv. 64 Venusaur in slot 1
    s3 = state(party=party, in_battle=True, out_slots=(0,), enemy_party=[foe], ui_screen="party_actions",
               party_actions=(10, 0, 2), party_action_cursor=0)
    assert ex._switch_train(s3).buttons == ("A",) and ex.switch_train["done"]
    assert not ex._wants_switch_train(s)  # once a battle
    strong_first = state(party=STUCK[:1] + [weak], in_battle=True, out_slots=(0,), enemy_party=[foe])
    ex.switch_train = {"done": False, "t": ex.t}
    assert not ex._wants_switch_train(strong_first)


def test_no_blind_catch_while_the_team_has_a_place():
    """A ball thrown at random for the Pokédex joins the party if there's room: only with a full
    party (it goes to the PC), and never while a rebuild looks for its newcomer."""
    ex = Explorer(random.Random(0), game=G, world=World.load(G.name))
    full = state(party=STUCK[:6])
    assert len(STUCK) >= 6 and ex._blind_catch_ok(full)
    assert not ex._blind_catch_ok(state(party=STUCK[:5]))
    ex.rebuild = {"stage": "catch", "t": ex.t, "want": set()}
    assert not ex._blind_catch_ok(full)


def test_stats_abilities_and_moves_count():
    """A player knows Raticate from Tauros and Snorlax: base stats, the physical/special split,
    abilities and what a Pokémon learns all go into the damage race."""
    lance = team.league_foes(G, "PokemonLeague_LorelеisRoom".replace("е", "e"), False)
    assert team.species_score(G, IDS["SNORLAX"], lance, 64) > team.species_score(G, IDS["RATICATE"], lance, 64)
    assert team.species_score(G, IDS["TAUROS"], lance, 64) > team.species_score(G, IDS["RATICATE"], lance, 64)
    bruno = team.league_foes(G, "PokemonLeague_BrunosRoom", False)
    mon = {"type": 1, "power": 80, "accuracy": 100}  # a Fighting move: Pure Power doubles Attack
    assert team.hit(G, IDS["MEDICHAM"], "PURE_POWER", [mon], IDS["GOLEM"], "") > \
        1.8 * team.hit(G, IDS["MEDICHAM"], "TELEPATHY", [mon], IDS["GOLEM"], "")
    fire = {"type": 10, "power": 90, "accuracy": 100}
    assert team.hit(G, IDS["ARCANINE"], "", [fire], IDS["SNORLAX"], "THICK_FAT") < \
        team.hit(G, IDS["ARCANINE"], "", [fire], IDS["SNORLAX"], "IMMUNITY")
    assert team.learnable(G, IDS["ANNIHILAPE"], 64) and bruno


def test_a_fainted_trainee_goes_to_the_nurse():
    """With Party Exp. Share on and the bench behind, the one being raised fainted (or nearly)
    sends the team to heal, though the rest are fine."""
    ex = Explorer(random.Random(0), game=G, world=World.load(G.name))
    ex._flag = lambda s, f: True  # Party Exp. Share on
    ex._bench_lags = lambda s: True  # (badges come from save flags the test state lacks)
    weak = mon("MANKEY", ["LOW_KICK", "KARATE_CHOP"], 9, level=39)
    weak.hp = 0
    s = state(party=STUCK[:1] + STUCK[3:] + [weak])
    assert ex._trainee_down(s)
    weak.hp = weak.max_hp
    assert not ex._trainee_down(s)


def test_a_loss_in_a_league_room_counts_after_the_blackout_warp():
    """The battle ends on the room's own map and the warp to the Pokémon Center comes after:
    Bruno's eight blackouts never counted (R48 own-team stretch 4)."""
    ex = Explorer(random.Random(0), game=G, world=World.load(G.name))
    for _ in range(2):
        ex._watch_league(state(map_group=1, map_num=76, in_battle=True))
        ex._watch_league(state(map_group=1, map_num=76, in_battle=False))  # "whited out", still in the room
        ex._watch_league(state(map_group=13, map_num=0))  # the Indigo Plateau Pokémon Center
    assert ex.league_losses == {"PokemonLeague_BrunosRoom": 2}
    # A win walks on to the next room: no loss.
    ex._watch_league(state(map_group=1, map_num=75, in_battle=True))
    ex._watch_league(state(map_group=1, map_num=75))
    ex._watch_league(state(map_group=1, map_num=76))
    assert "PokemonLeague_LoreleisRoom" not in ex.league_losses
    room, _foes = ex._team_foes(SimpleNamespace(badge_count=8, party=STUCK, champion=False))
    assert room == "PokemonLeague_BrunosRoom"


def test_a_trained_member_needs_a_much_better_newcomer():
    """A Lv64 Machamp went to the PC for a Magneton, 0.99 -> 1.69 (R48 own-team stretch 4)."""
    trained = [mon("MACHAMP", ["CROSS_CHOP", "ROCK_SLIDE", "BULK_UP", "EARTHQUAKE"], 4)]
    fresh = [mon("MACHAMP", ["CROSS_CHOP", "ROCK_SLIDE", "BULK_UP", "EARTHQUAKE"], 4, level=50)]
    foes = team.league_foes(G, "PokemonLeague_LancesRoom", False)
    base = [m for m in STUCK if m.personality not in (3, 4)] + [mon("WALREIN", ["SURF", "ICE_BEAM", "BODY_SLAM", "REST"], 7)]
    old = team.member_score(G, trained[0], foes)
    p = team.plan(G, base + trained, foes, {"PowerPlant": 100}, 64, 64, 30)
    assert p is None or p["drop"] != 4 or p["score"][1] >= team.TRAINED_BETTER_BY * old
    q = team.plan(G, base + fresh, foes, {"PowerPlant": 100}, 64, 64, 30)
    assert q is None or q["drop"] != 4 or q["score"][1] >= team.BETTER_BY * team.member_score(G, fresh[0], foes)


def test_an_empty_place_plans_a_catch():
    """Five after a catch that never came planned nothing again (R48 own-team stretch 4)."""
    five = [m for m in STUCK if m.personality != 3]
    foes = team.league_foes(G, "PokemonLeague_BrunosRoom", False)
    p = team.refill(G, five, foes, NEAR_LEAGUE, 64, 64, 30)
    assert p is not None and p["drop"] is None and p["want"]
    assert not any(team.family(G, G.p["species"][str(sp)]) == team.family(G, "RATICATE") for sp in p["want"])


def test_a_catch_map_out_of_reach_is_given_up():
    ex = Explorer(random.Random(0), game=G, world=World.load(G.name))
    ex.rebuild = {"stage": "catch", "t": 0, "map": "PowerPlant", "want": {IDS["MAGNEMITE"]}, "room": None,
                  "before": {m.personality for m in STUCK[:5]}, "drop": None}
    ex.t = 5000
    s = state(party=STUCK[:5], map_group=3, map_num=19)
    assert ex._rebuild_step(s) is None
    assert ex.rebuild is None and ex.bad_catch_maps["PowerPlant"] > ex.t and ex.rebuild_rest <= ex.t


def test_no_member_goes_for_its_own_family():
    team6 = [m for m in STUCK if m.personality != 3] + [mon("WALREIN", ["AURORA_BEAM", "BODY_SLAM", "REST", "ICE_BALL"], 7, level=44)]
    foes = team.league_foes(G, "PokemonLeague_LancesRoom", False)
    p = team.plan(G, team6, foes, {"SeafoamIslands_B3F": 100, **NEAR_LEAGUE}, 64, 64, 30)
    assert p is None or not p["want"] & {IDS["SPHEAL"], IDS["SEALEO"], IDS["WALREIN"]}


def fighter(species, moves, level=64, hp=None, stats=None):
    m = mon(species, moves, 0, level)
    b = team.base(G, IDS[species])
    m.max_hp = int(team._hp(b[0]))
    m.hp = m.max_hp if hp is None else hp
    m.stats = stats or tuple(int(team._stat(x)) for x in (b[1], b[2], b[3], b[4], b[5]))
    m.pp = (10, 10, 10, 10)
    return m


def test_no_charge_or_recharge_turn_when_another_move_does_the_job():
    """Venusaur's Solar Beam into Jynx, Gyarados's Hyper Beam into Slowbro (R48 League probe)."""
    venusaur = fighter("VENUSAUR", ["SOLAR_BEAM", "SLUDGE_BOMB", "SLEEP_POWDER", "SYNTHESIS"])
    jynx = fighter("JYNX", ["ICE_BEAM", "PSYCHIC", "LOVELY_KISS", "BODY_SLAM"], 58)
    assert venusaur.moves[team.battle_move(G, venusaur, jynx)] == MOVES["SLUDGE_BOMB"]
    gyarados = fighter("GYARADOS", ["HYPER_BEAM", "WATERFALL", "EARTHQUAKE", "BITE"])
    slowbro = fighter("SLOWBRO", ["SURF", "PSYCHIC", "AMNESIA", "SLACK_OFF"], 57)
    assert gyarados.moves[team.battle_move(G, gyarados, slowbro)] != MOVES["HYPER_BEAM"]


def test_a_sure_knockout_beats_a_bigger_hit():
    machamp = fighter("MACHAMP", ["CROSS_CHOP", "ROCK_SLIDE", "BULK_UP", "EARTHQUAKE"])
    golem = fighter("GOLEM", ["EARTHQUAKE", "ROCK_SLIDE", "EXPLOSION", "DEFENSE_CURL"], 59)
    golem.hp = 5  # anything finishes it: the surest move
    pick = machamp.moves[team.battle_move(G, machamp, golem)]
    assert pick == MOVES["EARTHQUAKE"]  # 100% accurate, over Cross Chop's 80%


def test_a_lost_matchup_switches_to_one_that_wins():
    """Annihilape stayed in against Psychic Slowbro and Starmie (R48 League probe): a lost damage
    race switches to the bench's winner, once per foe."""
    ex = Explorer(random.Random(0), game=G, world=World.load(G.name))
    venusaur = fighter("VENUSAUR", ["SOLAR_BEAM", "SLUDGE_BOMB", "SLEEP_POWDER", "SYNTHESIS"])
    venusaur.personality = 1
    gyarados = fighter("GYARADOS", ["WATERFALL", "EARTHQUAKE", "BITE", "DRAGON_DANCE"])
    gyarados.personality = 2
    arcanine = fighter("ARCANINE", ["FLAMETHROWER", "EXTREME_SPEED", "CRUNCH", "BITE"], 60)
    arcanine.personality = 9
    s = SimpleNamespace(battle_menu="action", trainer_battle=True, battle_type=8, out_slots=(0,),
                        party=[venusaur, gyarados], active_enemy=arcanine)
    assert ex._wants_matchup_switch(s) and ex.switch_train["target"] == 2
    ex.switch_train["done"] = True
    assert not ex._wants_matchup_switch(s)  # once per foe


def test_no_shopping_while_a_team_change_has_the_pc():
    """A heal-shopping trip planned in the PC's messages pressed B on the storage menu every
    fourth press while the team change pressed A to open it again; each B leaked the menu's
    window and the game hung (R48 own-team stretch 7)."""
    ex = Explorer(random.Random(0), game=G, world=World.load(G.name))
    ex.menu_prob = 0.0
    planned = []
    for name in ("_plan_heal_shopping", "_plan_lesson", "_plan_evolution", "_plan_shopping"):
        setattr(ex, name, lambda s, n=name: planned.append(n) or False)
    ex._needs_healing = lambda s: False
    ex._rebuild_step = lambda s: "pc press"
    ex.rebuild = {"stage": "deposit", "t": ex.t}
    s = state(party=STUCK, ui_screen="overworld")
    assert ex.next(s) == "pc press" and planned == []
    ex.rebuild = {"stage": "catch", "t": ex.t}  # out in the grass: shopping may come first
    ex.next(s)
    assert "_plan_heal_shopping" in planned


def _flags(*names):
    b = bytearray(0x120)
    for n in names:
        f = G.flags[n]
        b[f // 8] |= 1 << (f % 8)
    return bytes(b)


def test_legend_assist_lands_beside_the_next_legend_to_meet():
    """--legend-assist (R49 own-team stretch 8): once Champion, a tile beside the first legend
    not yet caught, never in a wall; the birds first (R50), Mewtwo only after the round 2
    Champion; three tries each."""
    from firered_ai import strong_team
    w = World.load(G.name)
    assert strong_team.legend_target(G, w, state(flags=_flags()), {}) is None  # not Champion yet
    s = state(flags=_flags("SYS_GAME_CLEAR"))
    name, group, num, x, y = strong_team.legend_target(G, w, s, {})
    assert name == "ARTICUNO" and G.map_name(group, num) == "SeafoamIslands_B4F" and abs(x - 9) + abs(y - 2) == 1
    birds = [f"FOUGHT_{b}" for b in strong_team.BIRDS]
    s = state(flags=_flags("SYS_GAME_CLEAR", *birds))
    name, group, num, x, y = strong_team.legend_target(G, w, s, {})
    assert name == "ENTEI" and G.map_name(group, num) == "MtEmber_Exterior" and abs(x - 34) + abs(y - 21) == 1
    assert not w.maps["MtEmber_Exterior"].cell(x, y) & 3
    assert strong_team.legend_target(G, w, state(flags=_flags("SYS_GAME_CLEAR", "HACK_CAUGHT_ENTEI", *birds)), {})[0] == "SUICUNE"
    assert strong_team.legend_target(G, w, s, {"ENTEI": 3})[0] == "SUICUNE"
    every = ["SYS_GAME_CLEAR"] + [f"HACK_CAUGHT_{sp[0]}" for sp in strong_team.LEGEND_SPOTS] + birds
    assert strong_team.legend_target(G, w, state(flags=_flags(*every)), {}) is None
    assert strong_team.legend_target(G, w, state(flags=_flags(*every, "HACK_TRUE_ENDGAME")), {})[0] == "MEWTWO"
    assert strong_team.legend_target(G, w, state(flags=_flags(*every, "HACK_TRUE_ENDGAME", "FOUGHT_MEWTWO")), {}) is None
    assert strong_team.legend_target(G, w, state(flags=_flags("SYS_GAME_CLEAR"), in_battle=True), {}) is None


def test_warp_writes_the_destination_and_loads_the_map():
    from firered_ai import strong_team
    mem = {}
    emu = SimpleNamespace(env=SimpleNamespace(data=SimpleNamespace(memory=SimpleNamespace(
        assign=lambda a, fmt, v: mem.__setitem__((a, fmt), v)))), _invalidate=lambda: None,
        read=lambda a, n: (0x02025000).to_bytes(4, "little"))
    addrs = {"gSaveBlock1Ptr": 0x03005008, "gMain": 0x030030F0, "sWarpDestination": 0x02031DC8, "CB2_LoadMap": 0x0805D044}
    strong_team.warp(emu, addrs, 1, 97, 33, 21)
    for base in (0x02031DC8, 0x02025004):  # the destination, and the save's location
        assert mem[(base, "|u1")] == 1 and mem[(base + 1, "|u1")] == 97 and mem[(base + 2, "|u1")] == 0xFF
        assert mem[(base + 4, "<i2")] == 33 and mem[(base + 6, "<i2")] == 21
    assert mem[(0x02025000, "<i2")] == 33 and mem[(0x02025002, "<i2")] == 21  # the player's position
    assert mem[(0x030030F4, "<u4")] == 0x0805D045  # gMain.callback2 = CB2_LoadMap (Thumb)


def test_a_legend_is_caught_with_the_master_ball_a_full_team_or_not():
    """--legend-assist catches the legend it warped to (the PC takes it with six in the party),
    throwing the Master Ball it was given; any other wild Pokémon never gets the Master Ball."""
    ex = Explorer(random.Random(0), game=G, world=World.load(G.name))
    master, ultra = G.item("MASTER_BALL"), G.item("ULTRA_BALL")
    mew = fighter("MEW", ["PSYCHIC", "TRANSFORM", "METRONOME", "ANCIENT_POWER"], 30)
    six = [fighter("TAUROS", ["BODY_SLAM", "EARTHQUAKE", "HYPER_BEAM", "REST"]) for _ in range(6)]
    s = SimpleNamespace(party=six, active_enemy=mew, bag={"poke_balls": [(ultra, 5), (master, 1)]})
    assert not ex._wants_catch(s) and ex._balls(s) == [ultra]  # no legend asked for
    from firered_ai import strong_team
    ex.legend_catch = strong_team.legend_species(G, "MEW")
    assert ex._wants_catch(s) and ex._balls(s) == [ultra, master]
    s.ui_screen, s.bag_pocket, s.bag_row = "bag", 2, 0
    assert ex._catch(s).buttons == ("DOWN",)  # to the Master Ball, below the Ultra Balls


def test_a_trainer_battle_after_a_legend_warp_is_not_the_legends():
    """Bird Keeper Milo saw the tile beside Latios and his battle passed as Latios's, and the
    catch then failed (R49 own-team stretch 9): a trainer battle doesn't count as a try."""
    import inspect
    from firered_ai import tester
    src = inspect.getsource(tester.Tester)
    assert 's.in_battle and getattr(s, "trainer_battle", False)' in src
    assert "if s.in_battle and s.trainer_battle:" in src


def test_a_wild_battle_on_landing_is_not_the_legends():
    """A wild Ditto on the tile beside Mew passed as Mew battling again after its catch
    (R50 own-team stretch 10): only a battle with the legend's species counts."""
    import inspect
    from firered_ai import tester
    src = inspect.getsource(tester.Tester)
    assert src.count("foe != strong_team.legend_species(self.game, name)") == 2


def test_trainer_tower_levels_are_not_reported_but_normal_builds_are():
    """The tower's Lv. 50 rule lowers levels on purpose (R50 own-team stretch 10 reported it);
    its trainers follow NORMAL's IV and EV rule since R52, so that check covers the tower."""
    import inspect
    from firered_ai import detectors
    src = inspect.getsource(detectors)
    assert 'startswith("TrainerTower_")' in src and "and not tower" not in src


def test_area_assist_visits_each_unplayed_area_once_after_the_champion():
    from firered_ai import strong_team
    assert strong_team.area_target(G, state(flags=_flags()), set()) is None
    s = state(flags=_flags("SYS_GAME_CLEAR"))
    name, group, num, x, y = strong_team.area_target(G, s, set())
    assert name == "FourIsland" and G.map_name(group, num) == "FourIsland"
    assert strong_team.area_target(G, s, {"FourIsland"})[0] == "FourIsland_IcefallCave_Entrance"
    assert strong_team.area_target(G, s, {a[0] for a in strong_team.AREAS}) is None
    w = World.load(G.name)
    for m, ax, ay in strong_team.AREAS:  # every landing tile is one the player can stand on
        assert not w.maps[m].cell(ax, ay) & 3, m


def test_tower_assist_climbs_each_challenge_after_the_champion():
    """--tower-assist: one climb per challenge in the lobby's menu order, each floor's battle
    started at once on arrival (the explorer took the stairs back down when it moved first)."""
    import inspect
    from firered_ai import strong_team, tester
    assert strong_team.TOWER_MODES == ["SINGLE", "DOUBLE", "KNOCKOUT", "MIXED"]
    w = World.load(G.name)
    for f in ("1F", "2F", "3F", "4F", "5F", "6F", "7F", "8F"):  # landing tiles: left of the trigger, the stairs
        m = w.maps["TrainerTower_" + f]
        assert not m.cell(8, 13) & 3 and not m.cell(15, 6) & 3, f
    assert not w.maps["TrainerTower_Roof"].cell(9, 8) & 3 and not w.maps["TrainerTower_Roof"].cell(13, 6) & 3
    src = inspect.getsource(tester.Tester)
    assert "return self._tower_arrive(s) or True" in src
    assert "session ended mid-climb" in src
    assert "if self.tower is not None:\n            return False" in src  # no League swap back mid-climb


def test_area_assist_boards_the_ss_anne_with_the_ticket_before_cut():
    from firered_ai import strong_team
    tick = {"key_items": [(G.item("SS_TICKET"), 1)]}
    s = state(flags=_flags(), badges=0b1, bag=tick)
    w = World.load(G.name)
    for m, ax, ay in strong_team.SS_ANNE_AREAS:  # every landing tile is one the player can stand on
        assert not w.maps[m].cell(ax, ay) & 3, m
    assert strong_team.area_target(G, s, set())[0] == "SSAnne_1F_Corridor"
    assert strong_team.area_target(G, state(flags=_flags("GOT_HM01"), badges=0b1, bag=tick), set()) is None
    assert strong_team.area_target(G, state(flags=_flags(), badges=0b11), set()) is None  # no ticket
