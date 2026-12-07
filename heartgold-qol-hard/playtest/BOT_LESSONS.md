# Testing-bot lessons (draft)

Lessons from building the balance bots for this hack. This is the working draft; when the ROM is complete it
becomes a standalone handoff for building testing bots for other Pokémon ROM hacks.

## 1. The power-gap audit: what can the player use that the bot isn't using?

A balance bot is only as strong as the tools it's told about. Each gap makes the game look harder than it is,
and leads to softening bosses for the wrong reason. Here, an offhand question about Onix needing a Metal Coat
showed that the bot never used item evolutions, and pulling on that thread found much more. Go through this list
before every big run, and again after any ROM change that adds a tool.

**Evolutions: every method, not just level**
- Level, friendship, held or used items (stones, trade items), knowing a move or a move of some type
  (Piloswine needs Ancient Power), time of day, location, party conditions, gender and branching.
- Where does the player get each item, and from how many badges? Where are trade evolutions turned into
  item or level ones?
- For branched lines (Eevee, Gloom, Poliwhirl, Tyrogue), pick the best branch per fight, then keep it: an
  evolution can't be undone.
- For multi-method evolutions, keep the method the player can actually reach.

**Moves: every source**
- Level-up moves, TMs (which shops, from which badge, and which only post-game), HMs, tutors, egg moves (here
  the Move Reminders teach them for free) and moves the relearner restores.
- Tutors in every currency, not just money: here the Battle Frontier's 52 tutor moves (Knock Off, Sucker Punch,
  Iron Head, the elemental punches, Earth Power...) cost BP, and both the bot and the hack's own docs missed
  them. Read the tutor table from the source (`src/field/move_tutor.c`) and the learnsets' tutor lists.
- A move-picking tool written for bosses may have boss-only caps (a power cap per level, a "never pick" list).
  Lift those for the player.
- Utility slots: give only moves the battle bot actually uses (sleep, paralysis, setup, recovery). Otherwise the
  slot is dead. Here 1235 of 1885 utility slots were wasted on screens and Toxic.

**Encounters: every kind**
- Grass by time of day, surfing, each rod, Headbutt, Rock Smash, swarms and radio-dependent ones. Take the slot
  rules from the game's code (a decompilation, if there is one), not from a wiki or the data's field names: in
  HeartGold a land swarm takes two walking slots (40%), a fishing swarm a different set of slots for each rod, the
  radio four walking slots, night fishing one rod slot. And check which maps can swarm at all: the data has a swarm
  field on every table, but the game only swarms on 20 maps.
- Gifts (eggs, NPC Pokémon), static and one-off encounters (Sudowoodo, Snorlax, legendaries, roamers) and
  in-game trades. And evolutions that give a second Pokémon (Shedinja from Nincada): a Pokémon of its own for the
  dupes clause and for deaths, but lost if its source died first.
- When each opens: story flags and HMs, not just geography. Once a region opens up, the player can catch
  everything before the next fight.

**Stats and builds**
- IVs, EVs, natures, abilities (hidden too) and Hidden Power type, and whatever in the hack changes them
  (here a free tuner NPC).
- Build boxes at the stats the player would have, not at defaults.

**Items**
- In-battle items (Potions, X items, status heals) if the rules allow them, and held items (Leftovers, Choice,
  type-resist berries, Focus Sash).
- Shop stock by badge count. Parse the badge-locked block, not the whole price table (a past bug).
- Items the hack places before bosses on purpose.
- A held item is two pieces of work: choosing who holds it, and the battle bot playing it. Each kind needs its own
  rule. End-of-turn HP (Leftovers, Black Sludge, Shell Bell, Poison Heal, burn and weather chip) belongs in the damage
  race, between hits. A Choice item locks the move: the bot must remember the lock until it switches, and must still
  have a move to pick when the locked one can't hurt the foe. Two-turn moves cost two turns unless a Power Herb or
  the sun says otherwise. Lenses change accuracy. Orbs mean a status the ability wants must not be cured. Screens and
  weather are set-up moves with a time limit, and their items stretch it.

**Battle play**
- Setup moves, recovery, priority, switching, weather and sleep or paralysis first.
- Each needs a rule that says when it's safe (don't heal into a bigger hit, don't set up against priority).

**Route choices**
- Free gym orders (here, the Kanto leaders in any order). Let the bot pick the fight it has the most answers
  for, as a player would.

How to run it: for each item above, ask "does the bot know about this?" and find the line of code that proves
it. If there's no line, it's a gap. Here `playtest/power_gap.py` does the part that can be read from data: every
hack tool must be in its ledger with what the bot does about it (so a new patch is a gap until someone looks), and
every shop item, TM shop, tutor move, evolution method and encounter kind must be one the bot uses or one noted
with a reason. Choices to leave a tool out (no in-battle items under the hardest rules, Leftovers the battle bot
can't count) are written down there, not remembered. Its first run found a real bug: Gallade and Froslass name
their Dawn Stone by number in the data, so the bot never evolved Kirlia or Snorunt in Johto.

Close gaps with checks, not runs: each new rule gets a check on a hand-made position (here `careful_test.py` for
the battle bot, `gaps_test.py` for encounters, evolutions and who holds what), then one real fight in the emulator
to see it go through the game's menus. A full balance run is only needed when the numbers are wanted. Hide each new
tool behind a flag so earlier runs can be made again.

## 2. Harness and bot design

- **Use two layers.** A fast draft model (roll encounters, draft teams, score match-ups from data) for broad
  sweeps over many seeds, and a real emulator run with a damage-calc battle bot to confirm. The draft finds
  candidates; the emulator settles it.
- **Read data from the hack's own source tree** (species, learnsets, evolutions, encounters, trainers, marts),
  never from memory of the original game. Hacks change these.
- **Make every run reproducible by seed.** Give one-off rolls (statics) their own RNG stream, so adding them
  doesn't reshuffle every other roll and comparisons with earlier runs stay valid.
- **Keep a story timeline.** Each fight has a set listing what's reachable by then: places, ways to meet
  Pokémon, TMs, badges, items and the level cap. Every tool checks against it.
- **Check legality.** A checker that says whether a team could exist by a given point catches bugs in the
  model itself.
- **Use a battle bot that races damage.** Will I KO it before it KOs me? Who moves first? Add careful rules for
  healing, setup and switching. Unit-test those rules on hand-made positions before full runs (Scizor sets up on
  Snorlax; Skarmory doesn't Roost into a 4x hit).
- **Watch how a safety margin interacts with each new rule.** This bot counts every foe hit as a critical hit, to
  play safe. Critical hits ignore screens, so under that rule Reflect never helped and the bot never set one; the
  hand-made check caught it. Behind a screen the bot now counts the top roll without a critical hit, the risk a
  player who sets screens accepts.
- **Keep test harness code out of the shipped build**, as uncommitted changes or a separate build.

## 3. Running long experiments

- Run seeds in parallel workers, one seed per process, with a done file so a restart resumes and doesn't
  replay finished seeds.
- Background jobs hit time limits. Make restarting safe and quiet.
- Restart runs after changing the code. A long-lived process picks up edits partway through, which mixes code
  versions in one result set.
- Delete emulator battery saves between seeds; a stale save next to a fresh state crashed the emulator.
- Make sure kill commands actually kill the workers (`pkill -9 -f`): the worker loops as well as the game
  processes. Killing only the launcher left its loops starting new seeds with newer code, and a killed seed was
  marked done. Count a seed only if its record ends in a finished run.
- Check the UI limits of anything the hack adds: a touch-screen menu holds eight buttons, and a ninth crashed
  the game. Prices and labels need a look in a screenshot, not just a passing test.
- Keep results as JSONL per fight (seed, fight, result, team, deaths) and summarize with small scripts. Compare
  runs with matched seeds.

## 4. Reading results and making balance calls

- Look at the player's tools before the bosses. Here, giving the player free stat tuning and a better bot
  roughly halved deaths, and the bosses went back to full strength.
- Report medians and bad-luck percentiles, not just win rates. Name the walls: which boss ends most runs, and
  why. For example, an all-special Psychic team with Calm Mind ×3, against a region with few Dark or Steel
  answers.
- Fix the bot first, then tune the ROM. Leave the design call to the human.

## 5. Pitfalls we hit

- Trusting the hack's own docs as the audit. "Nothing here you can't get elsewhere" was checked for items and
  TMs, not for tutors. Audit against the data, not the README.
- Regenerating docs against a stale tree, missing the latest patches.
- Data that names the same thing two ways: an evolution item given by number (`109`) where every other one is
  `ITEM_...`. A string match on the name skipped it without an error.
- Defaults that keep the first match (`setdefault`) and pick an unreachable evolution method.
- Constants with a wrong name that only fail at runtime (`calc.WEATHER_SUN` vs `calc.SUN`). Run a smoke test
  before launching 80 seeds.
- A fixed gym order that turned one leader into a wall, where real players would choose the order.
