# Plan: release 36, the Elite Four and Champion (boss teams batch 4)

Draft written after R35 (PR #92). To be implemented after the usage reset.
Delete this file in the R36 PR.

## Where things stand
- PRs #88–#92 are open and stacked (R30 → R35), none merged.
- Batches 1–3 are done in `tools/boss_teams.py`: every gym leader, both
  Giovanni battles and every rival battle up to Route 22 (late).
- Bosses get natures and EVs from Koga on. The trainer struct has `.nature`,
  `.evs` and `.abilityNum` (R34). The playtest's `boss_build` check confirms the
  game builds them exactly as the balance bot models them.
- Balance bot at R35, Champion reached in 100 runs: tuned 90, curve 23,
  casual 11. The hardest fight is Sabrina (tuned: 51% HP lost, 0.91 deaths).
  The League is easier than her (Champion 20%), which is the wrong shape.

## Goal
The League becomes the hardest part of the game, as in HeartGold QoL+Hard.
Lance and the Champion are the peak, and no single fight is a wall.

Targets for the tuned player, 100 runs:
- Champion reached in roughly 60–75 runs. HeartGold's tuned bot did 31 of 80
  under harsher rules.
- Each Elite Four member takes more HP than Sabrina's 51%. Lance and the
  Champion take the most.
- No one fight ends more than about 10 runs.

## Scope
Round 1 only: Lorelei, Bruno, Agatha, Lance, and the Champion (three starter
variants). The round 2 rematches (after the Sevii Islands) are post-game and
keep their current teams. They can get a pass later if wanted.

## Rules (same as batches 1–3)
- Six Pokémon each, Kanto first.
  - Another region's Pokémon only where Kanto has nothing for the type.
  - Agatha (Ghost) and Lance (Dragon) are the likely exceptions. Keep the
    current exceptions if they are already there; don't add new ones lightly.
- Every Pokémon holds a dependable item. No Quick Claw, Bright Powder, Focus
  Band, King's Rock or Lax Incense.
- Every Pokémon has a nature and 510 EVs, plus a chosen ability where it
  matters. Use only abilities with battle code: check with
  `grep ABILITY_X src/battle*.c`. Technician and Rock Head have none.
- Every move must be learnable at the Pokémon's level. `boss_teams.py --check`
  enforces this.
- Challenge, not a headache:
  - No one-turn win combos.
  - At most one set-up sweeper per team, on the ace.
  - No Sleep/Hypnosis spam.
- No per-Elite-Four level cap. The League cap is the Champion's ace, Lv. 64.
  The E4 aces are 60, 61, 62 and 63 (R32). Keep that rise and keep the
  non-aces 2–4 levels under each ace.

## Teams to write (in `boss_teams.py`, as `team(...)` with `tuned(...)`)
- **Lorelei** (Ice/Water): Dewgong, Cloyster, Slowbro, Jynx, Lapras (ace).
  Add a sixth from Kanto Ice/Water, e.g. Starmie or Golduck.
- **Bruno** (Fighting/Rock): Onix, Hitmonchan, Hitmonlee, Machamp (ace).
  Fill to six with Kanto picks: Primeape, Poliwrath, Golem, Steelix only if
  Kanto runs out. Give one of them coverage for Psychic types.
- **Agatha** (Ghost/Poison): Gengar (ace), Haunter, Arbok, Golbat. Kanto has
  only the Gastly line for Ghost, so keep current exceptions
  (Misdreavus/Mismagius, if present). Muk and Weezing are Kanto fillers.
- **Lance** (Dragon): Dragonite (ace), Dragonair ×2, Gyarados, Aerodactyl.
  Kanto has few Dragons, so the current non-Kanto picks stay, or use Charizard
  or Kingdra as the existing team allows.
- **Champion** (three variants, by your starter): his Route 22 late team,
  evolved where it can be (Rhydon, Exeggutor and Arcanine as now), plus his
  starter as ace at Lv. 64.
  - Write him by hand, not with `tune_from_party`: he is the final fight.
  - Give his ace one set-up move at most.

Start from each current party (dump with the snippet used for batches 2–3:
read `sParty_X` from `src/data/trainer_parties.h` into `boss_teams.TEAMS` and
run `bt.check(d)`). Fix illegal moves first, then add items, natures and EVs.

## Checks, then publish (same as R33–R35)
1. `python3 tools/hack/boss_teams.py --check`, then write; `make`;
   `validate.py`; bump `include/hack_version.h` to R36; HACK_NOTES under
   "Boss teams" (Release 36 bullet); commit "(R36)".
2. `save_check.py HEAD~1`; full playtest (36 checks). Commit before
   running it: it refuses to run while files it patches are dirty.
3. Bot: extract a clean tree first, then run tuned, curve and casual at 100
   seeds each.
   - Extract with `git archive HEAD | tar -x -C $S/r36_tree`, before starting
     the bots (R33 lost a run to that race).
   - If one fight is a wall, test variants at 40 seeds on copied trees (as
     for Sabrina in R34). Lower the non-aces first, then remove a set-up move.
4. Publishing branch `firered-r36` off `firered-r35`:
   - Copy the README block from HACK_NOTES; update What's new and the
     SHA-1.
   - CHANGELOG entry, linking PR #93 (check the number).
   - Regenerate the guide; copy the tools.
   - Source patches from **0088**: `git format-patch --start-number 88`.
   - BPS patches, then the PR based on `firered-r35`.
5. Also update `tools/hack/balance/README.md` with the R36 results.

**BPS warning:** `bps-apply` takes **SOURCE TARGET PATCH** in that order.
Getting it wrong deletes the vanilla ROM; this happened in R33. The ROMs were
rebuilt from pret's base commit (ce6406d8c) with `make firered firered_rev1`.
Their SHA-1s are 41cb23d8… (v1.0) and dd5945db… (v1.1).

## If the container was reclaimed
The source repo (`/home/user/pokefirered`, branch `qol-hard`) and the tools
outside git won't be there. To rebuild them:
- Clone pret/pokefirered.
- Check out ce6406d8c.
- Apply `firered-qol-hard/source-patches/*.patch` in order with `git am`.
- Rebuild agbcc, the playtest harness and the BPS tools, as in the first
  environment setup (task 1 of the original session).

## Afterwards (not R36)
- A short FireRed BALANCE.md-style log of the bot runs per release.
- A "boss answers" check: for each boss, something found or bought on the
  way that counters its type.
- Optionally, the round 2 League rematches.
