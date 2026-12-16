# Balance bot

A model of a careful Nuzlocke player going through FireRed QoL + Hard's
bosses, built from the hack's own source data, following the lessons from
the HeartGold hack's testing bots (`playtest/BOT_LESSONS.md` there).

The results, what they're aimed at and what each release changed are in
[BALANCE.md](BALANCE.md). This page is how the bot works.

| File | What it is |
|---|---|
| `data.py` | The hack's data, read from this source tree: species, moves, learnsets, evolutions, encounters, trainers, items, level caps |
| `timeline.py` | What's reachable before each boss: map sections (so wild tables, item balls, gifts and shops), rods and Surf, badges, the level cap, TMs and items |
| `calc.py` | Stats and damage as the hack computes them, in the game's order: Gen 3 formula, modern move data, Fairy, badge boosts, held items, abilities, weather, screens, crits, accuracy, Hidden Power and the variable-power moves |
| `battle.py` | Whole battles: status, set-up, field and hazard moves, Protect, Substitute, Baton Pass, Encore, Roar, Trick Room, weather and screens, held items and berries, the bag, Gen 3 switching for the bosses |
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

`answers.py` checks that the player can reach an answer to each boss before the fight: a
Pokémon that takes its main attacks well and hits its team super effectively, a held berry or
blocker for each status it inflicts, and something against its set-up moves. It works out how
often a Nuzlocke's first encounters give one, and with `--runs` it splits the tuned bot's runs
by how many answers they arrived with, to show what bad luck costs. The report is in
[ANSWERS.md](ANSWERS.md).

```bash
python3 tools/hack/balance/answers.py --runs 100 --jobs 4 --out tools/hack/balance/ANSWERS.md
```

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
    its badge tiers); held items reachable by then; every Pokémon at the
    level cap. It plays by the **no items in battle** rule.
  - `casual` uses none of the tuner or tutors: average IVs, a neutral nature,
    half the EVs, the first ability, level-up and TM moves only, two levels
    under the cap, and friendship 140 for Return. It **does** use the bag in
    battle (Potions, status heals, X items), a few of each per stop.
  - `--items on|off` overrides the bag rule; `--give ITEM@BOSS` adds an item
    from that boss on, for what-ifs (`--give ITEM_TM10@BROCK`: Hidden Power is
    placed nowhere in the game, so it's otherwise Unown's only).
- **Catches:** besides the first encounter per area, the static Pokémon
  (Snorlax once the Poké Flute is in hand, Electrode, Hypno) and the in-game
  trades, taken only when the received Pokémon scores better. Catching is
  thrown ball by ball, with the best ball on sale.
- **Choosing moves:** each Pokémon's four moves are picked against the boss's
  whole team (simulated), including Hidden Power's type from its IVs and up
  to two utility moves (status, set-up, screens, hazards, Protect and so on)
  when they win more often than another attack.
- **Battles:** each turn the player picks the move with the best value
  (a knockout, a set-up it can use safely, a status move on a healthy foe, a
  heal when it's needed), an item from the bag, or a switch when the boss
  sends in something it matches badly against. The bosses use their status,
  set-up, screen, weather and hazard moves, Recover, their bag's healing
  items and held berries, and switch by Gen 3's own rules (to an absorbing
  ability, or to a Pokémon that is immune to or resists the last move and
  hits back super effectively), sending in their most suitable Pokémon after
  a faint. Abilities and held items work on both sides.

## Checked against the real game

- **Damage:** `validate_damage.py` lands one hit on each of the 13 bosses'
  leads, plus three more cases (Hidden Power, and the badge boosts), in the
  emulator and reads the HP lost from `gBattleMons`. All 16 match the bot's damage rolls, computed from the battle's own stats, and
  every lead's stats and ability match the bot's own copy of it (bosses'
  natures and abilities come from a hash of the trainer's and species'
  names, which `data.trainer_personalities()` repeats):
  physical and special moves (the split, Dark as physical), STAB, 4×, 2× and
  resisted hits, Charcoal and Thick Club, Thick Fat, Intimidate's −1 and
  Fairy. Hidden Power with IVs of 30 does 19 (Fighting, 70). The badge
  cases are weaker evidence: a ×1.1 boost moves the 16 rolls less than they
  spread, so one hit can't separate them (Bone Club did 86 and Water Gun 83;
  the bot says 81–96 with the badges, 73–86 without).
- **Whole fights:** `validate_fights.py` plays the same one-Pokémon fight
  20 times in the emulator (a different frame each time, so different random
  numbers) and 400 times in the bot:

  | Fight | Game | Bot |
  |---|---|---|
  | Lv. 14 Charmander (Ember) vs Brock | 0 of 20 | 0% |
  | Lv. 18 Bulbasaur (Vine Whip) vs Brock | 12 of 20 (60%) | 49% |
  | Lv. 22 Bulbasaur (Vine Whip) vs Brock | 20 of 20 | 100% |
  | Lv. 34 Pikachu (Thunder Shock) vs Misty (R29) | 14 of 40 (35%) | 44% |

  All four are within the emulator's sampling error. The Misty fight found a
  real gap first (game 25%, bot 74%): the bosses' natures. Her Starmie's
  +Speed nature lets it move first, and the bot had every boss neutral.

## Results

100 runs each (R30). The tuned player plays by the no-items rule; the casual
player uses the bag. Each stop now includes its rival and Team Rocket fights
(the rival's team matched to the player's starter), healed between fights.

| Boss | Tuned: win % | Tuned: deaths | Casual: reached | Casual: win % | Casual: deaths |
|---|---|---|---|---|---|
| Brock (and Route 22 rival) | 100% | 0.12 | 100 | 84% | 1.23 |
| Misty (and Cerulean rival) | 99% | 0.20 | 83 | 95% | 0.72 |
| Lt. Surge (and S.S. Anne rival) | 100% | 0.05 | 79 | 97% | 0.47 |
| Erika | 100% | 0.02 | 77 | 100% | 0.57 |
| Koga (and Rocket Hideout, Pokémon Tower) | 100% | 0.35 | 77 | 100% | 0.53 |
| Sabrina (and Silph Co.: rival, Giovanni) | 100% | 0.25 | 77 | 96% | 1.08 |
| Blaine | 100% | 0.08 | 74 | 100% | 0.34 |
| Giovanni | 100% | 0.00 | 74 | 100% | 0.23 |
| League (and Route 22 rival) | 100% | 0.19 | 74 | 86% | 2.43 |
| **Champion** | **99 of 100** | | | **64 of 100** | |

How hard each fight pushes the team (`pressure()` in `nuzlocke.py`): the share
of the team's HP lost by the end, a faint counting as all of it; a
*walkover* loses under 15% with nobody fainting, a *scare* loses over 60% or
a Pokémon. R29 → R30 (the boss moveset pass, `tools/hack/boss_movesets.py`):

| Fight | Tuned: walkover | Casual: walkover | Casual: scare |
|---|---|---|---|
| Rival, Route 22 | 100% → 100% | 95% → 79% | 0% → 3% |
| Brock | 87% → 84% | 35% → 41% | 38% → 35% |
| Rival, Cerulean | 84% → 88% | 95% → 84% | 1% → 1% |
| Misty | 73% → 35% | 48% → 24% | 6% → 33% |
| Rival, S.S. Anne | 93% → 97% | 85% → 81% | 1% → 5% |
| Lt. Surge | 98% → 87% | 89% → 58% | 6% → 19% |
| Erika | 93% → 73% | 54% → 5% | 31% → 51% |
| Giovanni, Rocket Hideout | 100% → 100% | 98% → 95% | 0% → 0% |
| Rival, Pokémon Tower | 100% → 100% | 98% → 91% | 2% → 5% |
| Koga | 62% → 15% | 23% → 29% | 53% → 45% |
| Rival, Silph Co. | 65% → 33% | 5% → 1% | 15% → 22% |
| Giovanni, Silph Co. | 95% → 77% | 46% → 16% | 5% → 12% |
| Sabrina | 86% → 87% | 19% → 8% | 22% → 39% |
| Blaine | 83% → 86% | 9% → 15% | 26% → 27% |
| Giovanni | 95% → 93% | 47% → 34% | 20% → 22% |
| Rival, Route 22 (late) | 99% → 98% | 75% → 51% | 4% → 9% |
| Lorelei | 73% → 79% | 25% → 47% | 31% → 27% |
| Bruno | 90% → 96% | 53% → 43% | 15% → 22% |
| Agatha | 99% → 96% | 38% → 31% | 28% → 23% |
| Lance | 76% → 87% | 65% → 45% | 21% → 27% |
| Champion | 23% → 33% | 1% → 1% | 64% → 65% |

What it says:

- **A player who uses the tuner still almost never loses a run** (99 of 100).
  New movesets made Misty, Erika, Koga and the Silph fights work, but they
  can't stop a counter that is faster and stronger: Lt. Surge, Agatha,
  Giovanni and Bruno stay walkovers for the tuned team, because its counter
  knocks each Pokémon out before the coverage move is used.
- **For a casual player the curve is fuller:** Brock is still the main wall,
  Misty now ends a few runs (her Starmie's Psybeam: with Swift she's back to
  100% and 0.26 deaths), and the gyms after her each take a Pokémon now and
  then. 64 of 100 casual runs become Champion (71 with R29's movesets).
- **The emulator agrees on Misty's new moves only being a little harder** for
  a lone Pokémon: Pikachu won 14 of 40 against the old sets, 11 of 40 against
  the new; the bot gives 44% for both, so it runs about 10 points generous on
  that fight.

The model still leans the player's way (perfect damage knowledge, every
Pokémon at the right level, no misplays). `power_gap.py` lists no open gaps;
Baton Pass and U-turn are partial.

## R31 and R32: no trainer items under the rule, double Exp., the League closer

R31 stops trainers using bag items when the "No items in battle" rule is on (the
tuned player's default). R32 doubles Exp., lowers Koga by 4 levels, and brings the
League closer to Giovanni (Elite Four aces 60–63, the Champion's 64, which is also
the League's cap). 100 runs each:

| Player | R30 | R31 | R32 |
|---|--:|--:|--:|
| Tuned, at the cap | 99 | 99 | 99 |
| Casual, 2 under the cap, items on | 64 | 64 | 51 |
| Curve (new): tuned, at the level a team reaches without grinding | — | — | 35 |

**The curve player.** `level_curve.py` works out what level an even team of six
(medium slow) reaches by each boss without grinding. Its Exp. numbers match the
game exactly (the playtest's `exp_trainer` and `exp_brock` checks). `--player
curve` is the tuned player at that level, never above the cap. This is the
equivalent of HeartGold QoL+Hard's "bosses at a player's levels". In R32 it
arrives 2 to 9 levels under each cap:

| Stop | Cap | Curve level | Win % | Runs ended |
|---|--:|--:|--:|--:|
| Brock | 16 | 10 | 62% | 38 |
| Misty | 23 | 19 | 76% | 15 |
| Lt. Surge to Giovanni | 28–54 | 26–51 | 100% | 0 |
| League | 64 | 55 | 74% | 12 |

What it says:

- **Brock and Misty are an artefact of the model.** The curve assumes six
  Pokémon from the first step, so the Exp. is spread thin. A real early team
  has two or three and is a few levels higher. The rest of the curve is
  reliable.
- **From Lt. Surge to Giovanni, a team that doesn't grind still wins every
  run.** Erika, Koga and the Silph rival are the fights that take a Pokémon
  (53%, 55% and 30% "scares").
- **The League is where a team at its natural level struggles.** Lance (76%
  scares, 1.17 deaths) and the Champion (51% scares) end 12 runs. That's the
  part of the game the rebuilt League teams need to be judged against.
- **Casual players lost ground in the League only** (86% → 69% of those who
  reach it). Everything up to Giovanni is identical. Pulling the Elite Four
  closer to the Champion means a player at the League's cap is now about 3
  levels above the Elite Four's averages, not about 9.
- **Removing the bosses' Full Restores (R31) changed nothing for the tuned
  player.** Its fights are decided by Speed and knock-outs, not by healing.

## R33: the first rebuilt boss teams, tutor moves in the tuner

| Player | R32 | R33 |
|---|--:|--:|
| Tuned, at the cap | 99 | 99 |
| Casual, 2 under the cap, items on | 51 | 54 |
| Curve: tuned, at the level a team reaches without grinding | 35 | 52 |

- **Brock, Misty and Lt. Surge are rebuilt** (`boss_teams.py`). The tuned
  player still loses only 1 run, at Brock. The curve and casual players lose
  39 and 26 there. That's mostly the even-team artefact above, and partly
  Brock's Rock Tomb and Bulldoze against a starter-only team. Bosses aren't
  softened for players who don't use the tuner: a softer Brock (no Hard
  Stone, no Curse, no Bulldoze) moved the casual figure from 26 to 27, so it
  was put back.
- **The tuner teaches tutor moves by badge tier**, so `learnable()` gives the
  tuned and curve players every FireRed tutor move their badges allow
  (`Data.tuner_tutor_badges`, read from `sHackClassicTutorBadges`), not only
  the tutors on maps they've reached. The curve player's League losses fell
  from 12 runs to 6.

## R34: natures, EVs and abilities from Koga on

| Player | R33 | R34 |
|---|--:|--:|
| Tuned, at the cap | 99 | 90 |
| Casual, 2 under the cap, items on | 54 | 12 |
| Curve: tuned, at the level a team reaches without grinding | 52 | 20 |

- **Boss natures, EVs and chosen abilities are read** from the parties (`.nature`,
  `.evs`, `.abilityNum`), and the personality is stepped by 256 to the chosen nature
  as `CreateNPCTrainerParty` does. The playtest's `boss_build` check builds Koga's
  party in the game and matches the bot's stats for it exactly.
- **Ability slots follow `GetAbilityBySpecies`:** an empty second slot falls back to
  the first. The bot used to give such a Pokemon its hidden ability instead.
- **Sabrina's stretch is the new wall.** Six tuned Pokemon at first ended 24 tuned
  runs there (Sabrina 64% HP lost, harder than the Champion's 22%). Four trims, 40
  runs each:

  | Variant | Champion | Ended in Sabrina's stretch | Sabrina HP lost |
  |---|--:|--:|--:|
  | First build | 75% | 24% | 64% |
  | A: Sabrina's other five 1-2 levels lower, Jynx Fake Out for Nasty Plot | 85% | 15% | 55% |
  | B: A, and the Silph rival's Gyarados Aqua Tail for Dragon Dance | 88% | 13% | 56% |
  | C: B, and Alakazam Focus Blast for Calm Mind | 80% | 20% | 53% |

  B shipped (9 of 100 runs end there). Calm Mind isn't what makes her hard.
- **The players who don't use the tuner** lose most runs at Sabrina (casual 48 of
  71). That's the baseline working as intended: the tuned player is the target, and
  the curve player shows what a no-grind team at its natural level meets.

## R35: Blaine, Giovanni and the rival before the League

Champion in 100 runs: tuned 90, curve 23, casual 11 (R34: 90, 20, 12). No new wall: tuned,
Blaine takes 33% of the team's HP (0.39 deaths), Giovanni 8%, the Route 22 rival 14%.
Sabrina (51%) is still the peak until the League is rebuilt.

## R36: the Elite Four and the Champion

Champion in 100 runs: tuned 70, curve 0, casual 0 (R35: 90, 23, 11). The League is now
the hardest stretch. Tuned, it takes 3.08 deaths on average and ends 20 runs, while
Sabrina takes 1.98 and ends 9. No single fight ends more than 8 runs. Share of the
team's HP each fight takes (tuned): Lorelei 48%, Bruno 25%, Agatha 18%, Lance 37%,
Champion 56%. Lorelei and the Champion are the peaks; Agatha and Bruno are the
softest and are the place to push if the League needs more. The curve and casual
players now stop in the League. That is intended: the tuner is free from the start,
and the tuned player is the baseline.

## R37: Agatha and Bruno hit harder

Champion in 100 runs: tuned 63, curve 0, casual 0 (R36: 70, 0, 0). Share of the
team's HP each fight takes (tuned): Lorelei 48%, Bruno 26%, Agatha 45% (R36: 18%),
Lance 45%, Champion 60%. The League ends 27 runs, and no single fight more than 9.
Agatha was losing to Earthquake users. Arbok's Ice Fang and the Energy Balls on
Mismagius and Gengar answer them, and her deaths dealt rose from 0.16 to 0.69.
Bruno's deaths dealt rose from 0.30 to 0.34, but his HP share barely moved. His six
are all weak to the Psychic, Flying and Water Pokémon the tuned player brings, and
each lasts about 1.3 turns, so new moves can't change it. A tested roster change
(Annihilape for Kabutops) put the Champion at 55%, below the 60–75% target, so it
wasn't shipped.

## R38: the post-game, and the round 2 League

The bot now plays on past the first Champion. A last stop opens the Sevii Islands 4–7 (Cerulean
Cave and the legendaries' islands are left out) and then the round 2 League: Lorelei, Bruno,
Agatha and Lance, then the Champion's rematch. There's no level cap after the first Champion,
so every player is at the round 2 Champion's ace level (86), as the tuned player sits at the cap
(64) for the first League.

Tuned, 100 runs: 63 reach round 2 and 37 of them win (59%; target 50–60%). The first League is
unchanged (63 of 100). Before R38 the old round 2 teams were a walkover: every run that reached
them won, and the first three of the Elite Four took 5–8% of the team's HP.

| Fight | HP lost | deaths | runs ended |
|---|--:|--:|--:|
| Lorelei 2 | 40% | 0.63 | 2 |
| Bruno 2 | 47% | 1.20 | 1 |
| Agatha 2 | 58% | 0.80 | 8 |
| Lance 2 | 50% | 0.58 | 5 |
| Champion 2 | 73% | 1.62 | 10 |

What the tuning showed:
- Round 2 is very level-sensitive. With the player at 86, the final teams at Lv. 71–83 let 89% of
  runs through, and at the shipped levels 59%. (An early draft at Lv. 79–85, with Crobat and
  Flygon, let 15% through.) The shipped levels are Lorelei 81–83, Bruno 82–84, Agatha 75–84,
  Lance 77–85 and the Champion 78–86.
- Losses carry over through five fights in a row, so the round as a whole is what to tune. Making
  one fight harder mostly moves the deaths earlier.
- Agatha was the outlier. Crobat's Brave Bird and Cross Poison (on the player's Fairy-types) were
  half her damage. Giving it HP and Speed EVs instead of Attack made things worse, since Taunt and
  Roost kept it out longer, so Arbok took its place. Her levels sit lowest: at the same
  levels as the others she ended the most runs.
- Mismagius's Thunderbolt knocked out the player's Water-types, so it has Mystical Fire instead.

## R39: Cheri Berries before Brock, and a Machop for him

The boss answers check (`answers.py`, [ANSWERS.md](ANSWERS.md)) found two gaps early on. Nothing
before Lt. Surge answered paralysis (Brock's Onix, the Cerulean rival's Abra, Misty's Staryu and
Starmie), and a Nuzlocke without Mankey, Nuzleaf or Shroomish had no good answer to Brock. A
quarter of the tuned runs arrived that way; they still won 24 of 25, but lost 0.7 Pokémon each.
Viridian Forest now has 3 Cheri Berries, and the old man in Pewter City gives a Lv. 10 Machop.
The check now finds an answer to Brock in every run: the unluckiest quarter wins 25 of 25 and
loses no Pokémon there.

| Player | Champion | Ended at Brock | Round 2 |
|---|--:|--:|--:|
| Tuned | 59 (R38: 63) | 0 (0) | 35 of 59 (R38: 37 of 63) |
| Curve | 0 | 24 (39) | — |
| Casual | 0 | 3 (26) | — |

- The berries change nothing in the bot: with the gift left out of its list, R39 gives R38's
  numbers exactly.
- The Machop is a big help to the weaker players at Brock: casual runs ended there drop from 26
  to 3 and curve runs from 39 to 24.
- Tuned, Sabrina's stop ended 16 runs (R38: 9) and the Champion count fell from 63 to 59. Teams
  with a Machop line won 44 of 52 Sabrina fights and those without 40 of 48, so the Machop isn't
  what loses them: a new gift changes every run after Brock, and this is that reshuffle.

