# Testing-bot lessons: balance bots for Pokémon ROM hacks

A handoff for anyone (person or agent) building a bot that plays a Pokémon ROM hack to judge its balance. It comes
from the bots built for this hack, HeartGold QoL + Hard (hg-engine), across about 125 rounds of runs. The lessons are
general; HeartGold details are given as examples, marked **Example**. The files named here are in this folder and
can be read as worked examples, but they are written for this hack's source tree and won't run on another one as-is.

An editable copy, for lessons from other hacks, is the Claude Doc
[Testing-bot lessons for Pokémon ROM hacks](https://claude.ai/artifact/GxQPoZWuhuv8FXQV4bVzKr). It opens only for
people it has been shared with. Lessons added there may be newer than this file.

The main lesson in one line: **a balance bot is only as strong as the tools it knows about.** Each tool the player has
and the bot doesn't use makes the game look harder than it is, and leads to softening bosses for the wrong reason.

## Quick start

1. **Read the data from the hack's own source tree**, not from memory of the base game (section 1).
2. **Build two layers**: a fast draft model over many seeds, and a real emulator run with a damage-race battle bot
   to confirm (section 1).
3. **Run the power-gap audit** (section 2) before the first big run, and again after any ROM change that adds a tool.
   Automate the parts that can be read from data, and keep a written ledger of the choices to leave a tool out.
4. **Close each gap with a check, not a run** (section 3): a test on a hand-made position, then one real fight in the
   emulator. Hide each new tool behind a flag.
5. **Run seeds in parallel, safely** (section 4), and keep results as JSONL with matched seeds.
6. **Read results player-first** (section 5): fix the bot before tuning the ROM, and leave design calls to the human.

## 1. Harness and bot design

- **Use two layers.** A fast draft model (roll encounters, draft teams, score match-ups from data) for broad sweeps
  over many seeds, and an emulator run with a damage-calc battle bot to confirm. The draft finds candidates; the
  emulator settles it. **Example:** `nuzlocke.py` is the draft model; `careful.py` with `calc.py` is the battle bot.
- **Read data from the hack's own source tree**: species, learnsets, evolutions, encounters, trainers, marts, tutors.
  Hacks change all of these.
- **Take game rules from the game's code**, a decompilation if there is one, not from a wiki or the data's field
  names. **Example:** in HeartGold a land swarm takes two walking slots (40%), a fishing swarm a different set of slots
  for each rod, the radio's Hoenn and Sinnoh sounds four walking slots, and night fishing one rod slot. The encounter
  data has a swarm field on every table, but the game only swarms on the 20 maps listed in `src/swarms.c`.
- **Make every run reproducible by seed.** Give each new kind of roll (statics, swarms, gifts) its own RNG stream, so
  adding it doesn't reshuffle every other roll and comparisons with earlier runs stay valid. Hide each new tool behind
  a flag, so earlier runs can be made again exactly.
- **Keep a story timeline.** Each fight has a set listing what's reachable by then: places, ways to meet Pokémon, TMs,
  badges, items and the level cap. Every tool checks against it. **Example:** `team_sets.py`.
- **Check legality.** A checker that says whether a team could exist by a given point catches bugs in the model
  itself.
- **Use a battle bot that races damage.** Will I KO it before it KOs me? Who moves first? Then add careful rules for
  healing, setup, switching and status, each with a condition for when it's safe (don't heal into a bigger hit, don't
  set up against priority).
- **Watch how a safety margin interacts with each new rule.** **Example:** this bot counts every foe hit as a critical
  hit, to play safe. Critical hits ignore screens, so under that rule Reflect never helped and the bot never set one.
  A hand-made check caught it. Behind a screen the bot now counts the top roll without a critical hit, the risk a
  player who sets screens accepts.
- **Keep test harness code out of the shipped build**, as uncommitted changes or a separate build.

## 2. The power-gap audit: what can the player use that the bot isn't using?

**Example of why:** an offhand question about Onix needing a Metal Coat showed that the bot never used item
evolutions. Pulling on that thread found tutors, held items, swarms and more. Fixing the player's tools and the bot
roughly halved deaths, and the bosses went back to full strength.

For each item below, ask "does the bot know about this?" and find the line of code that proves it. If there's no
line, it's a gap.

**Evolutions: every method, not just level**
- Level, friendship, held or used items (stones, trade items), knowing a move or a move of some type (Piloswine needs
  Ancient Power), time of day, location, party conditions, gender and branching.
- Where does the player get each item, and from how many badges? Where are trade evolutions turned into item or level
  ones?
- For branched lines (Eevee, Gloom, Poliwhirl, Tyrogue), pick the best branch per fight, then keep it: an evolution
  can't be undone.
- For multi-method evolutions, keep the method the player can actually reach.
- Evolutions that give a second Pokémon (Shedinja from Nincada). It's a Pokémon of its own for the dupes clause and
  for deaths, but it's lost if its source died first.

**Moves: every source**
- Level-up moves, TMs (which shops, from which badge, which only post-game), HMs, tutors, egg moves and the move
  relearner.
- Tutors in every currency, not just money. **Example:** the Battle Frontier's 52 tutor moves (Knock Off, Sucker
  Punch, Iron Head, the elemental punches...) cost BP, and both the bot and the hack's own docs missed them. Read the
  tutor table from the source and the learnsets' tutor lists.
- A move-picking tool written for bosses may have boss-only caps (a power cap per level, a "never pick" list). Lift
  those for the player.
- Utility slots: give only moves the battle bot actually plays. Otherwise the slot is dead. **Example:** 1235 of 1885
  utility slots were wasted on screens and Toxic the bot never used.

**Encounters: every kind**
- Grass by time of day, surfing, each rod, Headbutt, Rock Smash, swarms, radio and night-only ones, with slot rules
  from the code (section 1).
- Gifts (eggs, NPC Pokémon), static and one-off encounters (legendaries, roamers, blocking Pokémon) and in-game trades.
- When each opens: story flags, HMs and key items (the Super Rod), not just geography. Once a region opens up, the
  player can catch everything before the next fight.

**Stats and builds**
- IVs, EVs, natures, abilities (hidden ones too) and Hidden Power type, and whatever in the hack changes them.
  **Example:** a free stat-tuner NPC.
- Build teams at the stats the player would have, not at defaults.

**Items**
- In-battle items (Potions, X items, status heals) if the rules allow them.
- Shop stock by badge count. Parse the badge-locked block, not the whole price table (a past bug).
- Items the hack places before bosses on purpose.
- **A held item is two pieces of work: choosing who holds it, and the battle bot playing it.** Each kind needs its own
  rule:
  - End-of-turn HP (Leftovers, Black Sludge, Shell Bell, Poison Heal, burn and weather chip) belongs in the damage
    race, between hits.
  - A Choice item locks the move. The bot must remember the lock until it switches, and must still have a move to
    pick when the locked one can't hurt the foe. Choice holders don't set up, heal or use status moves.
  - Two-turn moves cost two turns unless a Power Herb or the weather says otherwise.
  - Lenses (Wide, Zoom, Scope) change accuracy or the critical-hit rate.
  - Orbs (Flame, Toxic) mean a status the ability wants (Guts, Poison Heal) must not be cured.
  - Screens and weather are setup moves with a time limit, and their items (Light Clay, the weather rocks) stretch it.
  - Pinch berries and White Herb change when setting up pays.
  - Give each item only from the badge where the player can get it.

**Battle play**
- Setup moves, recovery, priority, switching, weather, screens and sleep or paralysis first. Each needs a rule that
  says when it's safe.

**Route choices**
- Free gym orders. **Example:** the Kanto leaders can be fought in any order. Let the bot pick the fight it has the
  most answers for, as a player would. A fixed order turned one leader into a false wall.

**Automate what can be read from data.** **Example:** `power_gap.py TREE DUMP` checks that every hack tool is in its
ledger with what the bot does about it (so a new patch is a gap until someone looks), and that every shop item, TM
shop, tutor move, evolution method and encounter kind is one the bot uses or one noted with a reason. Choices to leave
a tool out (no in-battle items under the hardest rules, for example) are written there, not remembered. Its exit code
is the number of gaps, and it prints the questions that still need a person. Its first run found a real bug: Gallade
and Froslass name their Dawn Stone by number in the data, so the bot never evolved Kirlia or Snorunt.

## 3. Closing gaps: checks, not runs

- Each new rule gets a check on a hand-made position, then one real fight in the emulator to see it go through the
  game's menus. A full balance run is only needed when the numbers are wanted.
- **Example:** `careful_test.py TREE` has 11 checks for the battle bot (Scizor sets up on Snorlax, Skarmory doesn't
  Roost into a 4x hit, the Choice lock holds, Reflect is set when it pays, Guts isn't cured...). `gaps_test.py TREE
  DUMP` has 7 checks for encounters, evolutions and who holds what: swarm and radio slot shares measured over 6000
  rolls against the game's rules, Shedinja, and 14 held-item picks that must also be absent before their badge.
- Write the expected answer from the game's rules first, then run the check. When a check fails, decide whether the
  bot or the expectation is wrong. Several "failures" here were wrong expectations (a speed rule, a high-crit move).
- A smoke fight can miss the thing it's meant to test. **Example:** the first Choice smoke had no Choice holder,
  because another tool changed the draft. Check that the case under test actually happened.

## 4. Running long experiments

- Run seeds in parallel workers, one seed per process, with a done file so a restart resumes and doesn't replay
  finished seeds. Count a seed as done only if its record ends in a finished run.
- Background jobs hit time limits. Make restarting safe and quiet.
- Restart runs after changing the code. A long-lived process picks up edits partway through, which mixes code
  versions in one result set.
- Make sure kill commands kill everything (`pkill -9 -f`): the worker loops as well as the game processes. Killing only
  the launcher left its loops starting new seeds with newer code.
- Delete emulator battery saves between seeds; a stale save next to a fresh save state crashed the emulator.
- Check the UI limits of anything the hack adds. **Example:** a touch-screen menu holds eight buttons, and a ninth
  crashed the game. Prices and labels need a look in a screenshot, not just a passing test.
- Keep results as JSONL per fight (seed, fight, result, team, deaths) and summarize with small scripts. Compare runs
  with matched seeds. **Example:** `BALANCE.md` keeps one section per round with its settings and conclusions.

## 5. Reading results and making balance calls

- Look at the player's tools before the bosses. Most "too hard" results here were bot gaps.
- Report medians and bad-luck percentiles, not just win rates. Name the walls: which boss ends most runs, and why.
  **Example:** an all-special Psychic team with Calm Mind ×3, in a region with few Dark or Steel answers.
- Remember what the bot can't do that a player can: earn and sell for money, grind, scout, adapt between attempts. A
  bot's money shortage early on is a bot limit, not a design problem.
- Fix the bot first, then tune the ROM. Report what the numbers say and leave the design call to the human: the
  designer decides which fights should be hard and how often a run should win. **Example:** this hack's target was
  about half of runs becoming Champion, and fewer beating the final optional boss.

## 6. Pitfalls we hit

- Trusting the hack's own docs as the audit. "Nothing here you can't get elsewhere" was checked for items and TMs,
  not tutors. Audit against the data, not the README.
- Regenerating docs or data against a stale tree, missing the latest patches.
- Data that names the same thing two ways: an evolution item given by number (`109`) where every other one is
  `ITEM_...`. A string match on the name skipped it without an error.
- Defaults that keep the first match (`setdefault`) and pick an unreachable evolution method.
- Constants with a wrong name that only fail at runtime (`calc.WEATHER_SUN` vs `calc.SUN`). Run a smoke test before
  launching 80 seeds.
- A helper that returns part of a record in one branch and the whole record in another (a slot-swap returned just the
  species for slots it didn't change). Unit checks with exact shares catch these.
- A fixed gym order that turned one leader into a wall, where real players would choose the order.

## Files in this folder (worked examples)

| File | What it is |
|---|---|
| `nuzlocke.py` | Draft model: encounters, evolutions, teams, held items, over many seeds |
| `team_sets.py` | Story timeline: what's reachable at each fight |
| `careful.py`, `calc.py` | Damage-race battle bot and damage calculator |
| `power_gap.py` | Data-driven power-gap audit with a ledger of tools |
| `careful_test.py` | Battle-bot checks on hand-made positions |
| `gaps_test.py` | Checks for encounters, evolutions and held items |
| `BALANCE.md` | Results and conclusions, one section per round |
