# Boss balance: what the bot found

The balance bot plays FireRed QoL + Hard as a careful Nuzlocke player, from
the starter to the round 2 Champion, using the hack's own source data. This
page brings its results together: where each fight stands now, what the
numbers are aimed at, and what each release changed and showed. How the bot
works is in [README.md](README.md).

Every number here comes from `nuzlocke.py`, 100 runs per player:

```bash
python3 tools/hack/balance/nuzlocke.py --seeds 100 --player tuned
```

## How to read the numbers

**The three players:**

- **Tuned** is the baseline, the player the bosses are balanced against.
  It uses everything the hack gives for free from the start: the team
  tuner (31 IVs, any nature, any ability, EVs), level-up, egg, TM and tutor
  moves (tutor moves by badge tier), and held items found by then. It
  plays at the level cap and by the "no items in battle" rule.
- **Curve** is the tuned player at the level an even team of six reaches
  without grinding (`level_curve.py`), 2 to 9 levels under each cap.
- **Casual** uses none of the tuner or tutors: average IVs, a neutral
  nature, half the EVs, two levels under the cap. It does use the bag in
  battle.

Curve and casual show what a player who skips the tools meets. Bosses
aren't softened for them: the tools are free from the start, so the fix
for a wall is the tuner, not a weaker boss.

**The columns:**

- **Win %, deaths, runs ended:** per stop. A stop is a boss and the
  rival or Team Rocket fights before it, healed between fights. Deaths are
  the player's Pokémon lost, which a Nuzlocke keeps losing. Runs ended
  counts the runs that lost there.
- **HP lost:** per fight, the share of the team's HP gone by the end, a
  faint counting as all of it.
- **Walkover:** a fight that cost under 15% HP with nobody fainting.
- **Scare:** a fight that cost over 60% HP, or a Pokémon.

**What the bot gets right, and what it doesn't:**

- **The damage is the game's.** `validate_damage.py` lands one real hit
  per boss in the emulator, and all 16 match the bot's rolls. The
  playtest's `boss_build` check builds Koga's party in the game, and its
  stats match the bot's exactly. Whole one-Pokémon fights in the emulator
  land within sampling error of the bot (`validate_fights.py`).
- **It leans the player's way.** It knows every damage roll and never
  misplays. Every Pokémon sits at exactly the right level.
- **It catches only what a Nuzlocke allows:** the first Pokémon in each
  area, plus gifts, the static Pokémon and in-game trades. Legendaries and
  Cerulean Cave are left out.
- **After the first Champion there's no level cap,** so in the post-game
  every player sits at the round 2 Champion's ace level (86). This mirrors
  the main game's rule, where the tuned player sits at the cap (64) and
  the Champion's ace is 64.
- **Small differences are noise.** The seeds are fixed, so the same tree
  gives the same numbers. But any change reshuffles every run after it, so
  even a change that does nothing moves a win rate by a few points. In one
  40-run test, Agatha 2's HP lost went from 60% to 73% with her team
  untouched. Trust a difference of 10 points, or one that repeats.

## What the numbers are aimed at

The design follows the HeartGold QoL + Hard rebalance: a challenge, not a
headache.

- **The teams:**
  - Teams grow through the game: three Pokémon, then four, four, five, five,
    and six from Sabrina on.
  - Every boss Pokémon holds an item, and never a luck item (Quick Claw,
    Bright Powder, Focus Band, King's Rock, Lax Incense).
  - Every move is one the Pokémon can learn by its level.
  - From Koga on, boss Pokémon have natures, EVs and chosen abilities.
- **No one-turn combos.** Only a team's ace has a set-up move, and nothing
  wins on a single set-up turn (Shell Smash, Lovely Kiss with Nasty Plot,
  Dragon Dance behind Intimidate).
- **The targets** (tuned player, 100 runs):

| Target | Aim | Now (R38) |
|---|---|---|
| Tuned player becomes Champion | 60–75 of 100 | 63 |
| The first League is the hardest stretch | most deaths and runs ended | 3.66 deaths, 27 runs ended (Sabrina 1.98, 9) |
| No single fight ends too many runs | about 10 at most | 10 (Champion 2) |
| Round 2: tuned runs that reach it and win | 50–60% | 59% (37 of 63) |
| Round 2's fights are even | none far above the rest | 40–58%, Champion 73% |

## Where it stands (R38)

R39 added an early gift, which reshuffles every run after Brock; its numbers are in the
[release log](#release-log).

| Player | Becomes Champion | Beats round 2 |
|---|--:|--:|
| Tuned | 63 of 100 | 37 of 100 (37 of the 63 who got there) |
| Curve | 0 of 100 | — |
| Casual | 0 of 100 | — |

**Tuned, by stop:**

| Stop | Reached | Win % | Deaths | Runs ended |
|---|--:|--:|--:|--:|
| Brock | 100 | 99% | 0.18 | 1 |
| Misty | 99 | 100% | 0.13 | 0 |
| Lt. Surge | 99 | 100% | 0.00 | 0 |
| Erika | 99 | 100% | 0.03 | 0 |
| Koga | 99 | 100% | 0.43 | 0 |
| Sabrina | 99 | 91% | 1.98 | 9 |
| Blaine | 90 | 100% | 0.39 | 0 |
| Giovanni | 90 | 100% | 0.03 | 0 |
| League | 90 | 70% | 3.66 | 27 |
| Round 2 League | 63 | 59% | 4.24 | 26 |

**Tuned, by fight:**

| Fight | HP lost | Deaths | Walkover | Scare |
|---|--:|--:|--:|--:|
| Rival, Route 22 | 2% | 0.00 | 100% | 0% |
| Brock | 10% | 0.18 | 87% | 6% |
| Rival, Cerulean | 7% | 0.02 | 92% | 2% |
| Misty | 14% | 0.11 | 66% | 10% |
| Rival, S.S. Anne | 7% | 0.00 | 97% | 0% |
| Lt. Surge | 2% | 0.00 | 96% | 0% |
| Erika | 15% | 0.03 | 30% | 3% |
| Giovanni, Rocket Hideout | 4% | 0.00 | 99% | 0% |
| Rival, Pokémon Tower | 4% | 0.01 | 98% | 1% |
| Koga | 39% | 0.42 | 19% | 42% |
| Rival, Silph Co. | 48% | 0.86 | 0% | 58% |
| Giovanni, Silph Co. | 17% | 0.23 | 59% | 21% |
| Sabrina | 51% | 0.91 | 3% | 55% |
| Blaine | 33% | 0.39 | 18% | 32% |
| Giovanni | 8% | 0.03 | 89% | 3% |
| Rival, Route 22 (late) | 14% | 0.10 | 62% | 10% |
| Lorelei | 48% | 1.00 | 6% | 60% |
| Bruno | 26% | 0.34 | 26% | 28% |
| Agatha | 45% | 0.69 | 15% | 44% |
| Lance | 45% | 0.91 | 11% | 59% |
| Champion | 60% | 0.94 | 3% | 61% |
| Lorelei 2 | 40% | 0.63 | 2% | 37% |
| Bruno 2 | 47% | 1.20 | 0% | 57% |
| Agatha 2 | 58% | 0.80 | 2% | 62% |
| Lance 2 | 50% | 0.58 | 4% | 56% |
| Champion 2 | 73% | 1.62 | 0% | 87% |

**Where the curve and casual players stop:**

| Stop | Curve: runs ended | Casual: runs ended |
|---|--:|--:|
| Brock | 39 | 26 |
| Misty | 2 | 2 |
| Koga | 12 | 1 |
| Sabrina | 17 | 48 |
| Blaine and Giovanni | 0 | 4 |
| League | 29 (all that reach it) | 19 (all that reach it) |

## Fights to watch

- **Sabrina's stretch is the hardest before the League.** She takes 51% of
  the team's HP and ends 9 runs, with the Silph rival just before her at
  48%. This is by design (the first six-Pokémon team), but it's one more
  step from "too much".
- **Champion 2 sits at the limit.** He ends 10 of the 47 runs that reach
  him and takes 73% of the team's HP. That's right for the last fight of
  the game. If a later change makes round 2 harder, he's the one to ease.
- **Round 1 Bruno is soft (26%).** All six of his Pokémon are weak to the
  Psychic, Flying and Water Pokémon the tuned player brings, and each lasts
  about 1.3 turns. Moves and levels didn't change that. Swapping in
  Annihilape made him deadlier, but it put the Champion at 55%, below
  target, so it went to round 2 instead.
- **Agatha 2 sits lowest in round 2 (Lv. 75–77, the ace 84).** At the same
  levels as the others she ended the most runs, even after Crobat and
  Mismagius's Thunderbolt were taken out.
- **Brock ends a third of the curve and casual runs.** Much of that is the
  model: the curve assumes six Pokémon from the first step, which spreads
  the Exp. thin, while a real early team has two or three and is a few
  levels higher. The tuned player loses 1 run there.
- **Neither curve nor casual players beat the League.** That's the
  baseline working as intended: the tuner is free from the start. If
  players report the League as a wall without the tuner, this is the
  number to revisit.

## Release log

Newest first. Champion counts are out of 100 runs.

| Release | Tuned | Curve | Casual | Round 2 (tuned) |
|---|--:|--:|--:|--:|
| R30 | 99 | — | 64 | — |
| R31 | 99 | — | 64 | — |
| R32 | 99 | 35 | 51 | — |
| R33 | 99 | 52 | 54 | — |
| R34 | 90 | 20 | 12 | — |
| R35 | 90 | 23 | 11 | — |
| R36 | 70 | 0 | 0 | — |
| R37 | 63 | 0 | 0 | — |
| R38 | 63 | 0 | 0 | 37 (59% of 63) |
| R39 | 59 | 0 | 0 | 35 (59% of 59) |
| R40 | 59 | 0 | 0 | 38 (64% of 59) |
| R41 | 59 | 0 | 0 | 38 (64% of 59) |
| R42 | 59 | 0 | 0 | 37 (63% of 59) |
| R43 | 65 | 0 | 0 | 36 (55% of 65) |
| R44 | 65 | 0 | 0 | 36 (55% of 65) |
| R45 | 64 | 0 | 0 | 39 (61% of 64) |
| R46 | 64 | 0 | 0 | 39 (61% of 64) |
| R47 | 64 | 0 | 0 | 39 (61% of 64) |
| R48 | 64 | 0 | 0 | 39 (61% of 64) |

### R48: the VS Seeker needs no recharge

- **What:** using the VS Seeker no longer empties its battery (100 steps to recharge). Trainers
  who answer still wait 100 steps.
- **Why:** rematches were meant to be the way to train, but the emulator playtester found them
  slower than wild Pokémon. From a Mansion-training save with eight badges (6000 presses, training
  only), Route 21's rematches gained +4/+4/+3 levels against the Mansion's +5/+6/+5: about one
  rematch battle per 100-step charge. With no recharge: +10/+12/+12 and 33 rematch battles, where
  R47 gained +2/+4/+3 from the same save.
- **Bot numbers:** unchanged (tuned HARD 64 Champions, round 2 39). The balance bot puts teams at
  the level cap or on a level curve and doesn't model rematches; the level caps still bound how far
  ahead rematch grinding gets a team.

### R47: NORMAL caps every trainer's IVs

- **Found by** the playtester's new NORMAL check (an opponent in a trainer battle with an IV above
  23 or any EVs): the rival's Charmander in Oak's Lab had IVs of 31 on NORMAL.
- **Why:** R44 capped IVs only for parties with held items and custom moves (the rebuilt boss
  teams). Sixteen other parties went over 23: the rival's three Oak's Lab teams (31) and thirteen
  trainers at 24-26 (a Rocket admin and twelve VS Seeker rematch teams). The cap now applies
  to every party format.
- **Bot numbers:** unchanged. `boss_team` already capped every trainer on NORMAL, so the bot had
  been modelling the intended game; HARD is untouched. The playtest's `difficulty_normal_rival`
  check confirms the game now builds the lab rival with the bot's NORMAL stats.

### R46: the curve player's HARD League (findings, no change)

- **What happens:** the curve player reaches the League on HARD in 48 runs and wins none. Lorelei
  and Bruno end most of them.
- **Why:** the no-grind level curve reaches the League at Lv. 55, 9 under the cap of 64 (it's 3 to 6
  under before every other boss). Victory Road and Route 23 add only 4 levels after Giovanni.
- **Level alone decides it (curve, HARD, 100 runs, only the League level changed):** Lv. 55 → 0
  Champions, 58 → 0, 61 → 11 (of 48 that reach the League); tuned at 64 → 64 of 94.
- **Decision:** kept. HARD expects a team at each level cap by the League (about 75 wild KOs before
  Lorelei gets a no-grind team to the Elite Four's average level); NORMAL covers players who don't
  grind (curve 69 Champions). Softening the League for Lv. 55 would make it a walkover at the cap.
- **R46 itself** changes only the spoiler guide (NORMAL explained in TRAINERS.md) and the version.

### R45: Brock's Onix trades Rock Tomb for Rock Throw

- **Why:** the curve player (tuned, but at the no-grind level, Lv. 10 at Brock) lost to Brock in
  24 runs on HARD and 11 on NORMAL, nearly all with Charmander (22 of 35 and 11 of 35 runs).
  Onix's Rock Tomb did most of it (1.18 KOs a fight). Tuned and casual players arrive near the
  cap and barely lose (0 and 3).
- **Tried (curve, 100 runs, Charmander runs lost):** Rock Throw 18/35 HARD, 4/35 NORMAL; Onix
  Lv. 14 18 and 5 (needs Curse dropped, and moves the cap question); both 13 and 4. Metal Claw for
  Charmander changes nothing: the bot can already teach it with the team tuner and prefers others.
- **What:** Onix keeps Lv. 16, its Oran Berry, Dragon Breath, Curse and Tackle; Rock Tomb becomes
  Rock Throw.
- **Effect:** curve loses to Brock 18 times on HARD (was 24) and 4 on NORMAL (was 11); its
  NORMAL Champion count is 69 (was 68). Tuned and casual Brock fights are unchanged. Other stops
  move by a few runs because each run's random draws shift after Brock: tuned HARD Champion 64
  (was 65), round 2 39; casual NORMAL Champion 58 (was 53).

### R44: a NORMAL difficulty for casual players

- **Why:** the casual player (no team tuner, IVs 15, half the EVs, 2 levels under each cap,
  items in battle) hadn't beaten the Champion since R36; on HARD 48 of its runs end at
  Sabrina's stop and the rest at the League. Softening HARD for it would break the tuned
  Nuzlocke balance, so it gets its own setting.
- **What:** a DIFFICULTY option (new-game challenge menu, and the Viridian City settings NPC at
  any time). NORMAL keeps every boss's team, levels, items and moves, but drops their EVs and
  chosen natures and caps their IVs at 23. HARD, the default, is unchanged.
- **Tuning (casual, 100 runs on NORMAL):** IV cap 15 → Champion 77; 31 (only EVs and natures
  gone) → 16; 23 → 53, inside the 50–60% aim. The bot runs NORMAL with `--difficulty normal`.
- **Effect on NORMAL:** casual 53 Champions (Sabrina's stop ends 4, the League 42; 39 also win
  round 2); curve 68; tuned 100, a walkover, which is expected.
- **HARD:** tuned, curve and casual are R43's numbers line for line. The release log above is
  HARD; NORMAL's casual count is the one to watch.

### R43: the Silph Co. rival steps back from Sabrina

- **Why:** Sabrina's stop ended 16 tuned runs since R39, but her own fight cost about one
  Pokémon. The losses came from what came before her: runs that lost 0 Pokémon to the Silph Co.
  rival and Giovanni then lost to her 2% of the time, 3 lost 44%, 4+ lost 75%. The rival (Lv.
  40–46, all tuned) was nearly a second gym leader, and his Charizard team cost 1.26 against
  0.57 for his Venusaur team, so the starter pick decided too much.
- **What:** his four non-aces are 3 levels lower (Lv. 37–41; the Blastoise team's Exeggutor
  stays Lv. 40 to keep Extrasensory); his starter is still Lv. 46. Sabrina is unchanged.
- **Effect (answers check, 400 runs):** runs ending at Sabrina's stop 13% → 7%; the rival costs
  0.47–0.53 Pokémon for every team; Sabrina's own fight 1.06 → 1.07.
- **Bots (100 runs):** tuned: Sabrina's stop ends 16 → 4 runs, the League 25 → 31, Champion
  59 → 65, round 2 37 of 59 → 36 of 65 (55%, inside the 50–60% aim). Curve: Sabrina 17 → 11
  ended. Casual: Sabrina 62 → 48 ended. Neither reaches the Champion.
- **Trade-off:** the tuned Champion count is about 5 over 60; most of the runs saved now end
  at the League instead, so the walls are the League and round 2.

### R42: round 2 Bruno trims Stone Edge

- **Why:** the boss answers check found Bruno 2 the biggest luck cost left: the unluckiest
  quarter lost 1.6 Pokémon to him against 0.9 for the rest. Five of his six had Stone Edge, so
  the Flying- and Bug-types that resist Fighting were hit super effectively anyway; runs with an
  Annihilape (immune to Fighting) lost 0.72, those without 1.34.
- **What:** Hitmonlee has Poison Jab and Annihilape Bulk Up in place of Stone Edge.
- **Effect (answers check, 400 runs):** Bruno 2 deaths 1.08 → 0.89, wins 208 → 211 of 212;
  unluckiest quarter 1.3 lost against 0.8 (was 1.6 against 0.9). Round 2 won by 55% of the runs
  that entered it (was 56%). With and without Annihilape: 0.54 against 1.15, so his immunity
  still matters, but everyone loses fewer.
- **Bots (100 runs):** tuned, curve and casual match R40 up to the League; round 2 37 of 59 (38
  before), within noise.

### R41: text fixes from the start-to-finish playthroughs

- **What:** three texts only: the Indigo Plateau coach points to the team tuner before you're
  Champion, the level cap offer says the League's cap is the Champion's, and the notes give the
  round 2 levels.
- **Effect:** none on battles, so the bots weren't rerun; the numbers are R40's.

### R40: Mewtwo waits for the round 2 Champion

- **Why:** some Nuzlocke rulesets let legendaries through as free catches. Tested one at a time
  before round 2 on the same 56 runs (31 won with none), Mewtwo alone won 53 and halved the HP
  the team lost. Latias and Latios (47 each), Kyogre (44) and Lugia (43) help, but the fights
  stay hard; the rest made no clear difference.
- **What:** Cerulean Cave's Mewtwo won't battle until the round 2 Champion is beaten; before
  then, talking to it gives a hint.
- **Effect:** none in a normal bot run, which never counted Mewtwo. The round 2 count (35 → 38)
  is from counting Cerulean Cave's encounter before round 2 since R39, not from this release.

### R39: Cheri Berries before Brock, and a Machop for him

- **Why:** the boss answers check ([ANSWERS.md](ANSWERS.md)) found nothing against paralysis
  before Lt. Surge, and no guaranteed answer to Brock.
- **What:** 3 Cheri Berries in Viridian Forest; a Lv. 10 Machop from the old man in Pewter City.
- **Effect:** at Brock, casual runs ended 26 → 3 and curve 39 → 24. Tuned: Champion 63 → 59,
  Sabrina's stop ended 9 → 16. That's the reshuffle a new gift causes: teams with a Machop line
  won Sabrina as often as those without (44 of 52 against 40 of 48).

### R38: the round 2 League, and the bot plays the post-game

**What changed:**

- **The bot plays past the first Champion,** through the Sevii Islands 4–7
  to the round 2 League. There's no cap, so the player sits at the round 2
  Champion's ace level (86).
- **The round 2 League is rebuilt** like round 1, with later Pokémon since
  it's the post-game:
  - Lorelei: Mamoswine, Walrein, Slowking.
  - Bruno: Steelix, Annihilape.
  - Agatha: Weezing, Dusknoir, Banette.
  - Lance: Salamence.
  - The Champion: his rematch team (Heracross, Tyranitar), tuned.

**What it showed:**

- **The old round 2 teams were a walkover.** Every tuned run that reached
  them won, and the first three of the Elite Four took 5–8% HP.
- **Round 2 is very sensitive to levels.** The first draft (Lv. 79–85,
  with Crobat and Flygon) let 15% through. The final teams at Lv. 71–83
  let 89% through, and at the shipped levels (75–86) 59%.
- **Tune the round, not one fight.** Losses carry over through five fights
  in a row, so making one fight harder mostly moves the deaths earlier.
- **Agatha's Crobat was half her damage** (Brave Bird, and Cross Poison
  against the player's Fairy-types). HP and Speed EVs in place of Attack
  made it worse, since Taunt and Roost kept it in longer, so Arbok took
  its place. Her Mismagius's Thunderbolt was knocking out the player's
  Water-types, so it has Mystical Fire instead.
- **A mistake to avoid:** a level shift lowered the Champion's ace by
  accident. Since the post-game player's level is that ace, every later
  test ran with the player too low. Change the round 2 Champion's ace only
  on purpose.

### R37: Agatha and Bruno hit harder

**What changed:**

- Agatha got Ice Fang on Arbok and Energy Ball on Mismagius and Gengar,
  against the Earthquake users that swept her.
- Bruno's non-aces went up two levels, Kabutops and Hitmonlee got Choice
  Bands, and Hitmonchan and Hitmonlee got Bullet Punch.

**What it showed:**

- Agatha went from 18% to 45% HP lost.
- Bruno barely moved (25% to 26%). His whole team shares the weaknesses
  the tuned player brings, so the fix needs a different roster.
- Annihilape in Kabutops's place put the Champion at 55%, below target,
  so it wasn't shipped in round 1.

### R36: the Elite Four and the Champion

**What changed:** the first League was rebuilt, six each, all tuned. Only
each ace sets up. Shell Smash, Lovely Kiss with Nasty Plot, and Dragon
Dance on non-aces were all removed.

**What it showed:**

- The tuned player became Champion 70 times, down from 90.
- The League became the hardest stretch: 3.08 deaths and 20 runs ended,
  against Sabrina's 1.98 and 9.
- The curve and casual players now stop in the League.

### R35: Blaine, Giovanni and the rival before the League

**What changed:** six Pokémon each, all tuned.

**What it showed:** no new wall. Blaine took 33% HP, Giovanni 8% and the
Route 22 rival 14%. Sabrina (51%) stayed the peak until the League was
rebuilt.

### R34: natures, EVs and abilities from Koga on

**What changed:**

- Erika, Koga, Sabrina, the Rocket Giovannis and the mid-game rivals were
  rebuilt.
- From Koga on, bosses have natures, EVs and chosen abilities.
- The bot learned to read them, and to treat an empty ability slot as the
  game does.

**What it showed:**

- Sabrina's first six-Pokémon team ended 24 tuned runs (64% HP lost).
  Four trims were tested at 40 runs each:

  | Variant | Champion | Ended at Sabrina's stop | Sabrina HP lost |
  |---|--:|--:|--:|
  | First build | 75% | 24% | 64% |
  | A: her other five 1–2 levels lower, Jynx Fake Out for Nasty Plot | 85% | 15% | 55% |
  | B: A, and the Silph rival's Gyarados Aqua Tail for Dragon Dance | 88% | 13% | 56% |
  | C: B, and Alakazam Focus Blast for Calm Mind | 80% | 20% | 53% |

  B shipped. Calm Mind isn't what makes her hard.
- The tuned player became Champion 90 times, down from 99. The casual
  player dropped to 12, mostly at Sabrina.

### R33: the first rebuilt teams, tutor moves in the tuner

**What changed:**

- Brock, Misty, Lt. Surge and the rival's first three battles were
  rebuilt.
- The tuner teaches every tutor move by badge tier, and the bot's tuned
  and curve players learn them too.

**What it showed:**

- The tuned player still lost only 1 run, at Brock.
- A softer Brock (no Hard Stone, Curse or Bulldoze) moved the casual
  figure from 26 runs ended to 27, so it was put back. Bosses aren't
  softened for players who skip the tools.
- Tutor moves cut the curve player's League losses from 12 runs to 6.

### R31 and R32: no trainer items under the rule, double Exp., the League closer

**What changed:**

- R31 stops trainers using bag items under the "no items in battle" rule.
- R32 doubles Exp., lowers Koga by 4 levels and pulls the Elite Four up
  toward the Champion (aces 60–63, the Champion's 64, which is also the
  League's cap).
- The curve player was added.

**What it showed:**

- Removing the bosses' Full Restores changed nothing for the tuned player,
  whose fights are decided by Speed and knockouts.
- A team that doesn't grind still won every run from Lt. Surge to
  Giovanni.
- The League is where a team at its natural level struggles.

### R30: purposeful boss movesets

**What changed:** every rival, Giovanni, the Gym Leaders (Brock aside) and
the Elite Four got movesets with an answer to their team's counter.

**What it showed:**

- The tuned player still almost never lost (99 of 100). New moves can't
  stop a counter that is faster and stronger, which is what led to the
  rebuilt teams from R33 on.
- Misty's new Psybeam on Starmie made her a real fight for casual players.
- The emulator agreed that her new moves were only a little harder for a
  lone Pokémon.
