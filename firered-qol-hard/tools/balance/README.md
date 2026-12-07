# Balance bot (first version)

A model of a careful Nuzlocke player going through FireRed QoL + Hard's
bosses, built from the hack's own source data, following the lessons from
the HeartGold hack's testing bots (`playtest/BOT_LESSONS.md` there).

| File | What it is |
|---|---|
| `data.py` | The hack's data, read from this source tree: species, moves, learnsets, evolutions, encounters, trainers, items, level caps |
| `timeline.py` | What's reachable before each boss: map sections (so wild tables, item balls, gifts and shops), rods and Surf, badges, the level cap, TMs and items |
| `calc.py` | Stats and damage as the hack computes them (Gen 3 formula, modern move data, Fairy) |
| `battle.py` | A damage-race battle with careful switching, and the bosses' status, setup and healing moves |
| `nuzlocke.py` | Whole Nuzlocke runs over many seeds: encounters, gifts, evolutions, a tuned core six, every boss in order |
| `power_gap.py` | The power-gap ledger: every player tool and whether the bot uses it; exit code = open gaps |
| `validate_damage.py` | One real hit per boss in the emulator, checked against the bot's 16 damage rolls |
| `validate_fights.py` | Whole fights in the emulator (one Pokémon, one move, many tries) against the bot's win rate |

```bash
python3 tools/hack/balance/nuzlocke.py --seeds 200
```

```bash
python3 tools/hack/balance/nuzlocke.py --seeds 200 --player casual
```

```bash
python3 tools/hack/balance/power_gap.py
```

```bash
python3 tools/hack/balance/validate_damage.py
```

```bash
python3 tools/hack/balance/validate_fights.py
```

The two `validate_` scripts need what `tools/hack/playtest/playtest.py` needs
(a built tree and the harness).

## What a run assumes

- **Encounters:** the first Pokémon met in each area open by then, with the
  dupes clause, caught with the game's catch formula (a Great Ball at 1 HP).
  Gifts as the story gives them.
- **Team:** a core six. Losses are replaced from the box, and one Pokémon may
  be swapped if it's clearly better for the next boss. The League's five
  fights use one team, healed between fights.
- **The player** (`--player`):
  - `tuned` (the default) uses what the hack offers: the team tuner's 31 IVs,
    nature and any of the species' abilities; level-up, egg, TM and tutor
    moves (the original tutors once their maps are open, the modern tutor by
    its badge tiers); one of each held item reachable by then (Leftovers,
    Sitrus Berry, the type boosters from the Game Corner); every Pokémon at
    the level cap.
  - `casual` uses none of that: average IVs, a neutral nature, half the EVs,
    the first ability, level-up and TM moves only, no held items, two levels
    under the cap.
- **Battles:** the player attacks with the move most likely to knock out,
  switches when the boss sends in something it matches badly against, and
  switches out of a knockout. The bosses use their status and setup moves,
  Recover, their bag's healing items, Leftovers and Sitrus Berries, and
  switch by Gen 3's own rules (to an absorbing ability, or to a Pokémon that
  is immune to or resists the last move and hits back super effectively),
  sending in their most suitable Pokémon after a faint. Intimidate works on
  both sides.

## Checked against the real game

- **Damage:** `validate_damage.py` lands one hit on each of the 13 bosses'
  leads in the emulator and reads the HP lost from `gBattleMons`. All 13
  match the bot's damage rolls, computed from the battle's own stats, and
  every lead's stats and ability match the bot's own copy of it (bosses'
  natures and abilities come from a hash of the trainer's and species'
  names, which `data.trainer_personalities()` repeats):
  physical and special moves (the split, Dark as physical), STAB, 4×, 2× and
  resisted hits, Charcoal and Thick Club, Thick Fat, Intimidate's −1 and
  Fairy.
- **Whole fights:** `validate_fights.py` plays the same one-Pokémon fight
  12 times in the emulator (a different frame each time, so different random
  numbers) and 400 times in the bot, 20 tries each:

  | Fight | Game | Bot |
  |---|---|---|
  | Lv. 14 Charmander (Ember) vs Brock | 0 of 20 | 0% |
  | Lv. 18 Bulbasaur (Vine Whip) vs Brock | 12 of 20 (60%) | 46% |
  | Lv. 22 Bulbasaur (Vine Whip) vs Brock | 20 of 20 | 100% |
  | Lv. 34 Pikachu (Thunder Shock) vs Misty | 9 of 20 (45%) | 42% |

  All four are within the emulator's sampling error. The Misty fight found a
  real gap first (game 25%, bot 74%): the bosses' natures. Her Starmie's
  +Speed nature lets it move first, and the bot had every boss neutral.

## Results

100 runs each (R29):

| Boss | Tuned: win % | Tuned: deaths | Casual: reached | Casual: win % | Casual: deaths |
|---|---|---|---|---|---|
| Brock | 99% | 0.20 | 100 | 50% | 2.73 |
| Misty | 100% | 0.01 | 50 | 96% | 0.58 |
| Lt. Surge | 100% | 0.00 | 48 | 100% | 0.00 |
| Erika | 100% | 0.05 | 48 | 100% | 0.17 |
| Koga | 100% | 0.11 | 48 | 100% | 0.52 |
| Sabrina | 100% | 0.24 | 48 | 98% | 0.98 |
| Blaine | 100% | 0.07 | 47 | 94% | 1.74 |
| Giovanni | 100% | 0.01 | 44 | 100% | 1.11 |
| League | 99% | 1.37 | 44 | 45% | 4.66 |
| **Champion** | **98 of 100** | | | **20 of 100** | |

What it says:

- **A player who uses the hack's tools almost never loses a run** (98 of
  100 became Champion). The League takes one or two Pokémon, Brock and
  Sabrina sometimes one. The tuner,
  the tutors and held items are most of the difference: the same model
  without them wins 20 runs in 100.
- **Brock is the wall for a player who doesn't use them,** and it depends on
  the starter: a casual Squirtle beats him almost always, a casual
  Charmander almost never (the emulator agrees: 0 wins in 20 for a Lv. 14
  Charmander alone). The tuner fixes it at once (egg moves, Dragon Pulse for
  Charmander), but only if the player knows to use it before Brock.
- **After Brock, the League** is where casual runs end (24 of the 44 that
  get there), then Blaine.

The model still leans the player's way in places (perfect damage knowledge,
every Pokémon at the right level, no misplays) and the boss's way in others
(the player never uses items, status or setup moves, and has no Hidden Power,
static Pokémon or trades). `power_gap.py` lists 6 open gaps; weather,
screens and entry hazards aren't modelled for either side.
