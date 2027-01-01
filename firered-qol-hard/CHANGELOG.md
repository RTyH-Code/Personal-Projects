# Changelog

Release numbers belong to the hack. They aren't the FireRed ROM's own
versions (v1.0 and v1.1, "Rev 1"). Each release lists the pull requests that
made it, so you can see exactly what changed.

**Saves:** the "Saves" line under each release says whether a save from the
previous release keeps working. In short, saves made on **release 7 or later**
carry over to the current release. Older saves need a new game.

## Release 53 (2027-01-01)
Pull requests: [#121](https://github.com/RTyH-Code/Personal-Projects/pull/121)

- **Audit of releases 23–52:** a code review of everything since the last
  audit. All the published source patches apply to pret and rebuild the
  published ROMs byte for byte; the data checks, the balance ledger and all
  the playtest checks pass. It found one bug:
  - **Fix: a road Snorlax could vanish for good.** Release 50 stored the
    road Snorlax's flags in the trainer slots that four Victory Road VS
    Seeker rematches use. Beating Cooltrainer Naomi's rematch counted as
    catching Route 12's Snorlax, and Pokémaniac Dawson's as catching Route
    16's, so one you hadn't caught never came back. The flags have moved to
    slots nothing else uses.
  - New playtest checks: with those rematches beaten, both napping Snorlax
    are still there to wake.
  - The continuity check (`tools/continuity.py`, now published) follows
    trainer aliases, so it would have caught this.
- **README:** the current release, the number of playtest checks, and the
  patched ROMs' SHA-1s were out of date, and the two patches don't produce
  the same ROM. Each patch's result is now listed.
- **Saves:** release 52 saves carry over. On a save where you beat Naomi's
  or Dawson's rematch before catching that route's Snorlax, it's napping
  beside the road again. If you already caught a road Snorlax, another one
  naps there now, so you can catch a second.

## Release 52 (2026-12-29)
Pull requests: [#115](https://github.com/RTyH-Code/Personal-Projects/pull/115)

The Trainer Tower on NORMAL, found by the playtester's first full climbs.
- **NORMAL eases the Trainer Tower:** the tower's trainers now follow
  NORMAL's rule for every trainer, with IVs of at most 23 and no EVs (they
  kept perfect IVs and 252/252 EVs on both difficulties). Your party is also
  healed after each floor. HARD is unchanged: perfect builds, and no healing
  until the climb ends.
- **Why:** with no healing between floors, the playtester's own team
  (Lv. 66–70, battling at Lv. 50) lost by floor 5 in every challenge, and
  even its Lv. 100 League team lost by floor 5. On NORMAL now, that own team
  clears all four challenges. On HARD it still loses on floors 1 to 5.
- New playtest checks: on HARD the tower's trainers keep perfect IVs and a
  won floor doesn't heal; on NORMAL their IVs are at most 23 and it does.
- **Spoiler guide:** the Trainer Tower page explains NORMAL.
- **Balance:** the boss balance numbers are unchanged (the tower isn't part
  of them).
- **Saves:** release 51 saves carry over.

## Release 51 (2026-12-28)
Pull requests: [#114](https://github.com/RTyH-Code/Personal-Projects/pull/114)

A Trainer Tower fix, found by the own-team playthrough's first visit to the
tower's floors.
- **A hurt Pokémon keeps its share of HP under the Lv. 50 rule:** when a
  Pokémon above Lv. 50 went into a tower battle hurt, scaling it down took
  the lost max HP straight off its HP, which went below zero and wrapped
  around to about 65,000 HP. It was all but unbeatable in that battle and
  still had far more than its max HP afterwards, until healed. Now it keeps
  the same share of its HP going to Lv. 50 and coming back. A Pokémon
  already carrying wrapped HP from an earlier release is set back to its
  max HP after its next tower battle.
- New playtest checks: the hurt-Pokémon case above; Viridian's and
  Celadon's gym double battles; Strength from the bag (HM04 in the bag, no
  Pokémon knowing it) moves the Warden's house boulder.
- **Balance:** unchanged.
- **Saves:** release 50 saves carry over.

## Release 50 (2026-12-27)
Pull requests: [#113](https://github.com/RTyH-Code/Personal-Projects/pull/113)

No more missing a one-time Pokémon for good.
- **Mewtwo, Articuno, Zapdos and Moltres come back:** in the original,
  knocking one out removed it for good. Now it flies off, as when you run,
  and is back as soon as you leave the area and return, until it's caught.
  Lugia, Ho-Oh and Deoxys already return after each Hall of Fame entry, and
  the hack's own legendaries never leave until caught. Blacking out never
  removed any of them.
- **Snorlax naps beside the road:** the two road-blocking Snorlax are the
  only Snorlax in the game. Knocked out or run from, one now dozes off beside
  the road (the west end of Route 12's pier, and north of Route 16's road by
  Celadon) instead of leaving. Wake it with the Poké Flute and try again
  until it's caught. A save where a road Snorlax was already fought gets its
  napping Snorlax too, even if it was caught then (the old game kept no
  record of the catch).
- New playtest checks: Mewtwo returns after a knockout; a Snorlax naps after
  a knockout, and once caught there it's gone; Route 16's naps where it should.
- **Balance:** unchanged.
- **Saves:** release 49 saves carry over.

## Release 49 (2026-12-26)
Pull requests: [#112](https://github.com/RTyH-Code/Personal-Projects/pull/112)

A bug fix found by the own-team playtest bot.
- **Backing out of BILL's PC can't hang the game:** pressing B on the
  storage system's menu (WITHDRAW, DEPOSIT, ...) cleared its window from
  the screen but never freed it. That's how the original game works too.
  Backing out about 15–20 times in one visit ran out of window memory, and
  the game froze on "Which PC should be accessed?". Leaving the map
  always cleared it, so it only bit if you went in and out of the boxes
  again and again. New playtest check: 20 rounds leave no more windows in
  use than one.
- **Balance:** unchanged.
- **Saves:** release 48 saves carry over.

## Release 48 (2026-12-24)
Pull requests: [#111](https://github.com/RTyH-Code/Personal-Projects/pull/111)

- **The VS Seeker needs no recharge:** use it again right away, instead
  of walking 100 steps after every use. Trainers who answer still wait
  for 100 steps. That makes rematches the quickest way to train. From the
  Cinnabar Mansion with eight badges, the playtest bot gained about four
  times the levels on Route 21's rematches (+10 to +12 in 6,000 presses,
  against +2 to +4 before). A save with the battery mid-charge can use
  it at once.
- **The guide** (rematches, Victory Road) and the item's description say
  so.
- **Balance:** the balance bots don't model rematches (they put the team
  at the level cap or on a level curve), so their numbers stand. The
  level caps, when on, still limit how far ahead a team can get.
- **Saves:** release 47 saves carry over.

## Release 47 (2026-12-21)
Pull requests: [#107](https://github.com/RTyH-Code/Personal-Projects/pull/107)

A NORMAL difficulty fix, found by the playtester's new NORMAL check.
- **NORMAL caps every trainer's IVs at 23:** before, only the rebuilt
  boss teams were capped. The rival's first battle in Oak's Lab still had
  perfect IVs (31) on NORMAL, and thirteen other trainers had 24 to 26 (a
  Team Rocket Admin and twelve VS Seeker rematch teams). HARD is
  unchanged.
- **Balance:** unchanged. The balance bot already capped every trainer
  on NORMAL, so its numbers stand.
- **Saves:** release 46 saves carry over.

## Release 46 (2026-12-21)
Pull requests: [#106](https://github.com/RTyH-Code/Personal-Projects/pull/106)

A small release: the spoiler guide now covers NORMAL difficulty. Gameplay
is the same as release 45.
- **Spoiler guide:** the trainers page explains that on NORMAL every boss
  team is the same (Pokémon, levels, held items and moves), but without
  EVs or chosen natures, and with IVs of at most 23.
- **Balance log:** a player who uses the team tuner but doesn't grind
  reaches the League on HARD about 9 levels under the cap and doesn't win
  it. This is kept on purpose: HARD expects a team at the level caps by
  the League, and NORMAL is there for players who don't grind (that
  player wins 69 of 100 runs on NORMAL).
- **Saves:** release 45 saves carry over.

## Release 45 (2026-12-20)
Pull requests: [#105](https://github.com/RTyH-Code/Personal-Projects/pull/105)

Brock was the first wall for a player who doesn't grind, and almost only
with Charmander. Such a team reaches him at about Lv. 10, and his Lv. 16
Onix's Rock Tomb knocked out more than a Pokémon a fight.
- **Brock's Onix:** Rock Throw instead of Rock Tomb. Its level, Oran
  Berry, Dragon Breath, Curse and Tackle are unchanged, and so is the
  level cap.
- **Effect (balance bot, a player who doesn't grind, 100 runs):** losses
  to Brock fell from 24 to 18 on HARD and from 11 to 4 on NORMAL. Players
  at the level cap were already beating him and still do.
- **Saves:** release 44 saves carry over.

## Release 44 (2026-12-20)
Pull requests: [#104](https://github.com/RTyH-Code/Personal-Projects/pull/104)

A NORMAL difficulty, so the game can be won without the team tuner.
The hack's bosses are balanced for a Nuzlocke player who tunes their
team. A balance bot that plays casually (no team tuner, keeps a little
under each level cap, uses items in battle) never beat the Champion.
- **DIFFICULTY setting:** a new row at the top of the challenge menu
  when you start a new game. HARD is the default and is exactly the game
  as before. On NORMAL, Gym Leaders, the Elite Four, the Champion and
  the other bosses keep the same teams, levels, held items and moves,
  but their Pokémon have no EVs or chosen natures, and IVs of 23 instead
  of 31.
- **Change it any time:** the settings NPC in the Viridian City Pokémon
  Center now looks after DIFFICULTY too, next to level caps and EXP.
  SHARE. Saves from earlier releases are on HARD.
- **Effect (balance bot, 100 runs on NORMAL):** the casual player beats
  the Champion in 53 runs (0 on HARD). A player who levels with the
  curve but doesn't tune wins 68.
- **Team tuner hint:** the boy in the Viridian City Pokémon Center now
  mentions the scientist beside the nurse.
- **Saves:** release 43 saves carry over.

## Release 43 (2026-12-20)
Pull requests: [#102](https://github.com/RTyH-Code/Personal-Projects/pull/102)

Sabrina ended more Nuzlocke runs than any other Gym Leader, but not
because of her own team. The rival at Silph Co. (Lv. 40–46, all tuned)
comes right before her, with no catching or levelling in between, so a
team that lost two or three Pokémon to him usually lost to her. Which
starter you picked decided much of it: his Charizard team cost twice what
his Venusaur team did.
- **Silph Co. rival:** his four backup Pokémon are 3 levels lower (Lv.
  37–41). His starter is still Lv. 46, and Sabrina is unchanged.
- **Effect (balance bot):** runs ending at Sabrina's stop fell from 16 to
  4 of 100 for the tuned player, and the rival now costs about half a
  Pokémon whichever starter you picked. More runs reach the League: 65 of
  100 tuned runs beat the Champion (was 59), and 55% of those also win
  round 2.
- **Saves:** release 42 saves carry over.

## Release 42 (2026-12-20)
Pull requests: [#101](https://github.com/RTyH-Code/Personal-Projects/pull/101)

Round 2 Bruno leaned on Stone Edge: five of his six had it, so most
Pokémon that resist Fighting (Flying- and Bug-types) were hit super
effectively anyway, and a Nuzlocke run without a Fighting-immune Pokémon
like Annihilape lost about twice as many to him.
- **Round 2 Bruno:** Hitmonlee has Poison Jab and Annihilape Bulk Up in
  place of Stone Edge. Steelix, Golem and Machamp keep theirs.
- **Effect (balance bot, 400 runs):** Bruno 2 costs 0.89 Pokémon on
  average (was 1.08), and the unluckiest quarter of runs loses 1.3 against
  0.8 for the rest (was 1.6 against 0.9). Round 2 as a whole is as hard as
  before (37 of 59 tuned runs win it, was 38). The rest of the game is
  unchanged.
- **Saves:** release 41 saves carry over.

## Release 41 (2026-12-19)
Pull requests: [#99](https://github.com/RTyH-Code/Personal-Projects/pull/99)

Text fixes found by start-to-finish playthroughs of release 40. The
playtester played the whole story with a strong team, from a new game
through the Sevii Islands, the round 2 Champion and Mewtwo, and found no
game bugs: every story step, the Hall of Fame save and Mewtwo's wait for
round 2 work. It found three texts that said the wrong thing:
- **Nature and ability coach (Indigo Plateau):** before you're Champion she
  said she only helps "a true CHAMPION", though the team tuner in every
  Pokémon Center already does the same for free. Now she points you to it.
- **Level cap offer (Viridian City):** it only mentioned the next Gym
  Leader. It now says that at the League the cap is the Champion's (Lv. 64).
- **Notes:** said the round 2 Elite Four and Champion keep their levels.
  They're much higher: aces Lv. 83–86.
- **Saves:** release 40 saves carry over.

## Release 40 (2026-12-18)
Pull requests: [#98](https://github.com/RTyH-Code/Personal-Projects/pull/98)

- **Mewtwo waits for the round 2 Champion:** it's still in Cerulean Cave,
  but it won't battle until you've beaten the Champion's rematch. Before
  that, talking to it gives a hint. Some Nuzlocke rulesets let legendaries
  through as free catches. The balance bot tested each post-game legendary
  that way before round 2, on the same 56 runs (31 won with none):
  - Mewtwo alone: 53 won, and the team lost about half as much HP.
  - Latias or Latios: 47 each. Kyogre: 44. Lugia: 43. They help a lot, but
    the fights stay hard.
  - The others made no clear difference.

  So only Mewtwo is held back; the rest are left to the player.
- **Balance tools:** the bot can test worst-luck runs (`--luck worst`), the
  best six in the box (`--team best`) and free-pass legendaries
  (`--legends`), and counts Cerulean Cave before round 2. The boss answers
  check (tools/balance/ANSWERS.md) now weighs every type a boss attacks with.
- **Saves:** release 39 saves carry over. If you've already caught Mewtwo,
  nothing changes.

## Release 39 (2026-12-16)
Pull requests: [#97](https://github.com/RTyH-Code/Personal-Projects/pull/97)

Answers placed before the first bosses, found by a new check of what the
player can reach before each boss (tools/balance/ANSWERS.md).
- **Cheri Berries:** Viridian Forest has 2 in an item ball (it was a Potion)
  and 1 hidden (it was a hidden Potion). Brock's Onix, the rival's Abra and
  Misty's Staryu and Starmie can paralyse, and until now nothing before
  Lt. Surge could cure or block it.
- **A Machop for Brock:** the old man in Pewter City's south-west house gives
  a Lv. 10 Machop (Low Kick, Low Sweep at Lv. 12), once. A Nuzlocke without
  Mankey, Nuzleaf or Shroomish had nothing that handled Brock's Rock types.
- **Saves:** release 38 saves carry over. If you already took the forest's
  Potions, the berries won't appear; the Machop can be collected any time.

## Release 38 (2026-12-15)
Pull requests: [#95](https://github.com/RTyH-Code/Personal-Projects/pull/95)

The round 2 League, after the Sevii Islands, rebuilt like the first: six
Pokémon each, every one with an item, a nature and EVs, and only the ace
sets up. Later Pokémon join, since it's the post-game.
- **Lorelei:** Cloyster, Walrein, Slowking, Mamoswine, Jynx and Lapras (Lv. 83).
- **Bruno:** Steelix, Golem, Hitmonchan, Hitmonlee, Annihilape and Machamp
  (Lv. 84, Bulk Up).
- **Agatha:** Arbok, Weezing (Levitate), Mismagius, Dusknoir, Banette and
  Gengar (Lv. 84, Nasty Plot).
- **Lance:** Gyarados, Kingdra, Aerodactyl, Salamence and two Dragonite (the
  ace Lv. 85, Dragon Dance).
- **The Champion:** Heracross, Alakazam, Tyranitar and the rest of his
  rematch team, tuned, with his starter at Lv. 86. Tyranitar's Dragon Dance,
  Alakazam's Calm Mind and Blastoise's Shell Smash are gone.
- Levels run from 75 to 86, set so that about half of strong teams make it
  through.
- **Saves:** release 37 saves carry over.

## Release 37 (2026-12-11)
Pull requests: [#94](https://github.com/RTyH-Code/Personal-Projects/pull/94)

Agatha and Bruno, the softest of the Elite Four, hit harder.
- **Agatha:** each non-ace is a level higher (58–60; Gengar stays at 62).
  Arbok trades Glare for Ice Fang and has Intimidate. Crobat has Cross Poison,
  and Mismagius and the first Gengar have Energy Ball for Ground-types. Muk
  holds a Choice Band (Gunk Shot, Drain Punch, Payback, Shadow Sneak).
- **Bruno:** each non-ace is two levels higher (59–60; Machamp stays at 61).
  Kabutops and Hitmonlee hold Choice Bands. Kabutops has Knock Off,
  Hitmonchan and Hitmonlee have Bullet Punch for Fairy-types, and Poliwrath
  has Payback for Psychic-types.
- **Saves:** release 36 saves carry over.

## Release 36 (2026-12-11)
Pull requests: [#93](https://github.com/RTyH-Code/Personal-Projects/pull/93)

The fourth batch of rebuilt boss teams: the Elite Four and the Champion,
six Pokémon each, every one with an item, a nature and EVs. Only each ace
has a set-up move, and there are no one-turn combos.
- **Lorelei:** Dewgong, Cloyster, Slowbro, Starmie, Jynx and Lapras (Lv. 60).
  Cloyster's Shell Smash and Jynx's Lovely Kiss and Nasty Plot are gone.
- **Bruno:** all Kanto now: Golem, Kabutops, Hitmonchan, Hitmonlee,
  Poliwrath and Machamp (Lv. 61, Bulk Up). His two Steelix left.
- **Agatha:** Crobat, Arbok, Mismagius, Muk and two Gengar (the ace Lv. 62,
  Nasty Plot). Hypnosis is gone.
- **Lance:** Gyarados, Dragonair, Aerodactyl, Kingdra and two Dragonite (the
  ace Lv. 63, Dragon Dance).
- **The Champion:** his Route 22 team, tuned, with his starter at Lv. 64.
  Alakazam's Calm Mind and Gyarados's Dragon Dance are gone, and
  Exeggutor's Sleep Powder, which it can't learn, became Synthesis.
- The second round, after the Sevii Islands, keeps its teams.
- **Saves:** release 35 saves carry over.

## Release 35 (2026-12-09)
Pull requests: [#92](https://github.com/RTyH-Code/Personal-Projects/pull/92)

The third batch of rebuilt boss teams: six Pokémon each, every one with an
item, a nature and EVs.
- **Blaine:** all Kanto: Ninetales, Rapidash (Flash Fire), Flareon, Magmar,
  Charizard and Arcanine (Lv. 51, Intimidate). Houndoom left.
- **Giovanni:** Sandslash, Dugtrio, Nidoqueen, Nidoking and Marowak (Lv.
  48–50) and Rhydon (Lv. 54, Lightning Rod). Rhydon's Megahorn, which it
  can't learn, became Ice Fang.
- **The rival on Route 22, before the League:** same Pokémon and moves, now
  with items, natures and EVs. Rhydon's Megahorn became Drill Run and
  Exeggutor's Hypnosis became Synthesis.
- **Saves:** release 34 saves carry over.

## Release 34 (2026-12-08)
Pull requests: [#91](https://github.com/RTyH-Code/Personal-Projects/pull/91)

The second batch of rebuilt boss teams, and the first with natures and EVs.
- **Natures, EVs and abilities:** from Koga on, every boss Pokémon has a
  chosen nature and a full 510 EVs spread like a player's, and some have a
  chosen ability (Weezing's Levitate, Venomoth's Tinted Lens, Muk's Poison
  Touch, Alakazam's Magic Guard, Nidoking's Sheer Force...).
- **Erika** (5): every Pokémon holds an item. Weepinbell's Razor Leaf,
  Exeggcute's Extrasensory and Victreebel's Leaf Blade, which they couldn't
  learn yet, are gone.
- **Koga** (5): Koffing, Muk, Venomoth, Golbat and Weezing, now tuned.
  Golbat's Confuse Ray (not learnable at Lv. 37) became Taunt.
- **Sabrina** (6): Mr. Mime, Hypno, Jynx, Slowbro and Exeggutor at Lv.
  41–43, and Alakazam at Lv. 47 with Calm Mind. Kadabra and Espeon left
  (Kanto's Jynx in place of Johto's Espeon).
- **Giovanni:** items at the Game Corner. At Silph Co., Nidoking and Rhydon
  in place of Nidorino and Rhyhorn, tuned.
- **The rival:** items and legal moves in the Pokémon Tower (his Kadabra is
  Lv. 25, was 23). At Silph Co. his Growlithe and Exeggcute have evolved,
  and his team is tuned. Gyarados has Aqua Tail, not Dragon Dance.
- **Guide:** [TRAINERS.md](guide/TRAINERS.md) shows each boss Pokémon's
  nature, EVs and chosen ability, and lists every rival battle and both
  Giovanni battles in full, by the starter you chose.
- **Saves:** release 33 saves carry over.

## Release 33 (2026-12-08)
Pull requests: [#90](https://github.com/RTyH-Code/Personal-Projects/pull/90)

The boss teams start being rebuilt the HeartGold QoL+Hard way, and the team
tuner gets the tutor moves, so bosses can stay hard for a player who uses it.
- **Team tuner:** MOVES now teaches every tutor move the Pokémon can learn,
  FireRed's and the modern tutor's, as often as you like, with the modern
  tutor's badge tiers:
  - From the start: Thunder Wave, Counter, Seismic Toss, Mimic, Metronome.
  - 3 badges: Mega Punch, Body Slam, Rock Slide, Swords Dance, Soft-Boiled,
    Substitute.
  - 5 badges: Mega Kick, Double-Edge, Dream Eater, Explosion, Frenzy Plant,
    Blast Burn, Hydro Cannon.
- **Rebuilt teams** for Brock, Misty, Lt. Surge and the rival's first three
  battles (Route 22, Cerulean, S.S. Anne):
  - Teams grow: Brock 3, Misty 4, Lt. Surge 4.
  - Every Pokémon holds an item (Oran or Sitrus Berry, or a type booster:
    Hard Stone, Mystic Water, Magnet, Sharp Beak). No Quick Claw, Bright
    Powder, Focus Band or King's Rock.
  - Every move is one the Pokémon can learn at its level. Misty's Starmie
    trades Psybeam and Recover for Power Gem, Swift and Thunder Wave;
    Voltorb's Sonic Boom and Self-Destruct become Swift and Screech.
  - Brock: Geodude, Rhyhorn (Hard Stone) and Onix (Curse), all with Rock
    Tomb. Misty: Psyduck, Goldeen, Staryu, Starmie. Lt. Surge: Voltorb,
    Magnemite, Pikachu, Raichu.
- **Saves:** release 32 saves carry over.

## Release 32 (2026-12-08)
Pull requests: [#89](https://github.com/RTyH-Code/Personal-Projects/pull/89)

The first step of a rebalance modelled on HeartGold QoL+Hard: get the level
curve right before rebuilding the boss teams.
- **Double Exp.:** every battle gives twice the Exp. A team that doesn't grind
  now stays within about 3 levels of each boss's average from Misty to the
  Champion. Before, it fell 10 levels behind by Koga and 14–20 behind by the
  League. Level caps still apply.
- **Koga:** his team is 4 levels lower (his ace is Lv. 41, was 45), so the
  levels rise evenly from Erika to Sabrina.
- **The League** sits closer to Giovanni (Lv. 54), and the gap from the first
  room to the last is smaller:
  - Elite Four aces: Lv. 60, 61, 62 and 63 (were 62, 64, 67 and 69).
  - Champion's ace: Lv. 64 (was 72). This is also the level cap for the whole
    League.
  - The rival on Route 22 tops out at Lv. 57 (was 61).
  - The Elite Four and Champion rematches keep their levels.
- **Before Brock:** Route 2 and Route 22 wild Pokémon are Lv. 6–9 and
  Viridian Forest's Lv. 8–11 (were Lv. 2–5 and 3–6).
- **Tools:**
  - `balance/level_curve.py` (ported from HeartGold QoL+Hard) works out
    the level a team reaches by each boss without grinding.
  - Two new playtest checks confirm its Exp. numbers in the emulator.
  - The balance bot has a new "curve" player: tuned, but at those levels
    instead of at the cap.
  - Results, 100 runs each:
    - Tuned at the cap: Champion in 99 runs.
    - Curve: 35. It wins every run from Lt. Surge to Giovanni. Lance and the
      Champion end 12 runs; Brock and Misty end more, but the model is
      harsh there (it spreads early Exp. over six Pokémon).
    - Casual: 51 (was 64). The League is harder now that the Elite Four sit
      closer to the Champion's level cap.
- **Saves:** release 31 saves carry over.

## Release 31 (2026-12-08)
Pull requests: [#89](https://github.com/RTyH-Code/Personal-Projects/pull/89)

- **Peak trainers removed** while the base game is rebalanced:
  - The post-game Lv. 100 Gym Leader rematches, Elite Four round 3, their
    rewards and the League official at the Indigo Plateau are gone.
  - Gym Leaders go back to their normal post-game chat.
  - The guide's peak trainer page is gone too.
  - The Special Candy, the Trainer Tower record bonus and the trader are
    unchanged.
- **"No items in battle" covers trainers:** with the rule on, trainers don't
  use items from their bag either, so there are no Full Restores or Hyper
  Potions from bosses. Held items still work.
- **Saves:** release 30 saves carry over. A save with the old peak challenge
  switched on just ignores it.

## Release 30 (2026-12-07)
Pull requests: [#88](https://github.com/RTyH-Code/Personal-Projects/pull/88)

- **Boss movesets:** every rival battle, Giovanni's Team Rocket battles, the
  Gym Leaders (except Brock), the Elite Four and their rematches have
  purposeful sets instead of their Gen 3 level-up moves:
  - Their own type on the right side of the physical/special split.
  - A move for the Pokémon that counters their team, e.g. Trailblaze and
    Brick Break on Lt. Surge's Raichu, Ice Beam on Giovanni's Nidoqueen,
    Thunder Fang on Bruno's Steelix, Dark Pulse and Giga Drain on Agatha's
    Gengar.
  - Set-up, status or recovery where it fits.
  - No more filler such as Bind, Wrap, Peck, Attract or Hyper Beam.
  - The rival's starter and Giovanni's ace in the Rocket battles now hold a
    berry. Lt. Surge's Raichu holds a Sitrus Berry instead of a Magnet.
  - Levels and team members are unchanged. Brock, the Champion's first
    battle and the peak trainers are unchanged too.
  - **Hardest new spots:** Misty's Starmie now has Psybeam, and Koga's
    Venomoth has Quiver Dance. The guide's Trainers page lists every set.
- **Balance bot (tools):**
  - Each boss now includes the rival and Team Rocket battles before it, and
    the rival's team matches your starter.
  - A per-fight "pressure" report shows how close each fight gets, not just
    who wins.
  - The player can use items, status and set-up moves, Hidden Power, static
    Pokémon and in-game trades.
  - Results with this release: a player who uses the team tuner becomes
    Champion in 99 of 100 runs, and a casual player in 64 of 100.
- **Saves:** release 29 saves carry over.

## Release 29 (2026-12-07)
Pull requests: [#87](https://github.com/RTyH-Code/Personal-Projects/pull/87)

- **Team tuner crash fixed:** switching a Pokémon to its hidden ability
  could freeze the game. It happened when the ability's name plus
  " (hidden)" was more than 19 letters, such as Bulbasaur's Chlorophyll.
  The Indigo Plateau coach had the same bug. Both work now.
- **Balance bot (tools):** `tools/balance/` plays a Nuzlocke-style run
  through every boss many times and reports win rates and deaths per boss.
  It's checked against the real game: 13 out of 13 single hits match, and
  4 out of 4 whole fights win about as often.
- **Saves:** release 28 saves carry over.

## Release 28 (2026-12-05)
Pull requests: [#84](https://github.com/RTyH-Code/Personal-Projects/pull/84)

- **Unown letters evened out:** each Tanoby chamber keeps the same letters,
  but every letter in it is now equally likely. Before, ? and ! were 1%
  finds. Now each is 50% in its chamber (Monean A or ?, Viapois Z or !),
  and the other chambers split 4 or 5 ways. The guide's Encounters page
  lists each chamber's letters.
- **Saves:** release 27 saves carry over.

## Release 27 (2026-12-05)
Pull requests: [#83](https://github.com/RTyH-Code/Personal-Projects/pull/83)

- **Game Corner prizes for money:** the Celadon prize counter sells for
  money, with no Coin Case needed, at 5 times the old coin price:
  - Abra ₽900, Clefairy ₽2,500, Dratini ₽14,000, Scyther ₽27,500,
    Porygon ₽50,000.
  - The TMs ₽17,500–22,500.
  - The items ₽4,000–8,000.
- **Friendship three times as fast:**
  - Every gain is tripled, and the walking gain comes every 128 steps.
  - Losses are unchanged.
  - Friendship evolutions (Golbat, Chansey, Pichu, Cleffa, Igglybuff,
    Togepi, Azurill) come much sooner.
- **Faster breeding:** two Pokémon that can breed always have an egg after
  256 steps, and eggs hatch in about half the steps.
- **Team tuner:**
  - **Hidden Power:** pick any of its 16 types from a list. It moves the
    fewest IVs by one point each, so the power stays the same.
  - **PC Boxes:** opens your PC. A Pokémon's Summary opens on its stats,
    where START edits IVs and EVs, boxed or not. Move a Pokémon to your
    party there to use the other options.
- **Automated playtest:** now 36 checks.
- **Saves:** release 26 saves carry over.

## Release 26 (2026-12-05)
Pull requests: [#82](https://github.com/RTyH-Code/Personal-Projects/pull/82)

- **The Safari Zone is an ordinary area:**
  - Entry is free, and there's no step limit and no Safari Balls.
  - Its Pokémon are ordinary wild battles: use your own Pokémon to weaken
    them and throw your own Poké Balls.
  - The same Pokémon (including the 12 found nowhere else in the wild) and
    the same items as before.
  - In Nuzlocke mode it counts like any other area.
- **Saves:** release 25 saves carry over. A save made inside the Safari Zone
  during the old Safari Game finishes that visit the old way.
- **Automated playtest:** now 31 checks, adding the free entry and walking
  back out.

## Release 25 (2026-12-05)
Pull requests: [#81](https://github.com/RTyH-Code/Personal-Projects/pull/81)

- **Team tuner:** a scientist beside the nurse in every Pokémon Center (all
  19), free from the start and as often as you like. Pick what to tune,
  then the Pokémon:
  - **Nature:** the stat to raise and the stat to lower.
  - **Ability:** any ability its species can have, hidden ones included.
  - **IVs / EVs:** opens its stats page; press START to set IVs and move
    EVs between stats. The memo line shows Hidden Power's type and power.
  - **Moves:** level-up moves up to its level and its egg moves. Once
    you're Champion, everything it can learn.
- **IV/EV editing moves to the tuner:** START on the ordinary summary
  screen no longer opens the editor.
- The Indigo Plateau coach and the Two Island Move Maniac are unchanged.
- **Text fix:** the coach says "X's nature is now Adamant!" instead of
  "a ADAMANT nature".
- **Automated playtest:** now 30 checks, adding a nature, an egg move and
  an IV set at the tuner, and the ordinary summary screen not editing.
- **Saves:** release 24 saves carry over.

## Release 24 (2026-11-09)
Pull requests: [#51](https://github.com/RTyH-Code/Personal-Projects/pull/51)

- **Diglett's Cave:** its Dugtrio are now Lv. 27–28 (they were Lv. 29 and
  31), so nothing you can catch before Lt. Surge is above his level cap
  (28). The Nuzlocke planning table in the guide now shows no area above
  the cap.
- **Automated playtest:** now 26 checks. The new one loses a Trainer Tower
  battle in Nuzlocke mode, then blacks out from field poison, and checks
  that the run ends. It fails without release 23's fix.
- **Saves:** release 23 saves carry over.

## Release 23 (2026-11-09)
Pull requests: [#50](https://github.com/RTyH-Code/Personal-Projects/pull/50)

- **Audit of releases 14–22:** a code and balance review of everything since
  the last audit. That covers the rematch catch-up, the Trainer Tower Lv. 50
  rule and prizes, the shops, the rewards, the trader, the exhibition rules
  and the evolution passes. It found one bug:
  - **Fix (Nuzlocke):** losing in the Trainer Tower sends you back to the
    lobby rather than blacking out. That loss used to stay "remembered", so
    if field poison then made you black out before your next battle, the
    run wrongly carried on. Only peak trainer losses count now.
- **Spoiler guide:** the main page now has:
  - A "where to start" order for new players.
  - A Nuzlocke planning table: how many new encounter areas you can reach
    before each gym (4 before Brock, 9 before Misty, 18 before Lt. Surge,
    48 by Giovanni), each gym's level cap, and any area where wild Pokémon
    can be above it. The only one is Diglett's Cave, whose Lv. 31 Dugtrio is
    above Lt. Surge's cap of 28, as in the original game.
- **Saves:** release 22 saves carry over.

## Release 22 (2026-11-09)
Pull requests: [#49](https://github.com/RTyH-Code/Personal-Projects/pull/49)

- **Toughest teams fully evolved:** the 9 trainer Pokémon of Lv. 75 or
  higher that still had an evolution now have it, including the
  later-generation ones: Rhyperior ×3, Lickilicky ×2, Ursaluna ×2,
  Tangrowth and Mismagius. This is a last difficulty step before the
  round 2 Elite Four. Below Lv. 75, later-generation evolutions stay
  badge-gated.
- **Spoiler guide:** each Trainer Tower challenge now lists the attacking
  types that hit the most of its Pokémon, the ones to avoid, and suggested
  counters, worked out the same way as on the peak trainer page.
- **README:** a "What's new" summary of releases 10–22 near the top.
- **Audit:** the data validator flags Lv. 75+ trainer Pokémon with any
  evolution left undone.
- **Saves:** release 21 saves carry over.

## Release 21 (2026-11-09)
Pull requests: [#48](https://github.com/RTyH-Code/Personal-Projects/pull/48)

- **Late-game stone and item evolutions:** 55 more trainer Pokémon of
  Lv. 50 or higher now have their classic stone, item, trade or friendship
  evolution, e.g. Seadra → Kingdra, Golbat → Crobat, Onix → Steelix,
  Chansey → Blissey, Pikachu → Raichu. Later-generation evolutions
  (Rhyperior, Magnezone, ...) are left alone, since those items are
  badge-gated.
- **Post-game level check:**
  - Release 20's evolutions and this release's together make the Sevii 4–7
    and post-game rematch teams about 8% stronger by base stats.
  - The evolved Pokémon also give a little more Exp., so a team of six
    needs slightly fewer rematches to keep pace than before.
  - No other balance change is needed.
- **Spoiler guide:** each Trainer Tower challenge now lists the types you'll
  face across its eight floors, for planning counters. The trainer and
  rematch pages show the evolved teams.
- **Audit:** the data validator also flags Lv. 50+ trainer Pokémon missing
  a classic stone, item, trade or friendship evolution.
- **Saves:** release 20 saves carry over.

## Release 20 (2026-11-08)
Pull requests: [#47](https://github.com/RTyH-Code/Personal-Projects/pull/47)

- **Late-game evolutions:** 68 trainer Pokémon of Lv. 50 or higher that
  were well past their evolution level now evolve. Examples: a Lv. 72
  Mareep, five Lv. 68 Magikarp, Lv. 70+ Machoke. The post-game level
  scaling had skipped an evolution when the evolved species was already on
  the team. Trainers below Lv. 50 keep their classic unevolved Pokémon.
- **Trainer Tower stand-ins:** hand picks replace the automatic ones that
  broke a trainer's theme:
  - Jen & Kira: Glaceon and Leafeon instead of two Honchkrow.
  - Shania: Kingdra and Dewgong instead of Dodrio and Cloyster, so her
    team is all Water types.
  - Owen: Ampharos instead of Dodrio.
  - Zackery: Dusknoir instead of Venusaur.
- **Spoiler guide:**
  - Shared rewards are listed under every place that gives them, so each
    gym and Elite Four room shows its rematch rewards.
  - The League rooms are spelled with apostrophes (e.g. Lorelei's Room).
  - The Trainer Tower page shows the new stand-ins.
- **Audit:** the data validator now flags any Lv. 50+ trainer Pokémon left
  unevolved.
- **Saves:** release 19 saves carry over.

## Release 19 (2026-11-08)
Pull requests: [#46](https://github.com/RTyH-Code/Personal-Projects/pull/46)

- **Treasure trader:**
  - One Master Ball per Trainer Tower clear, so they can't be farmed
    endlessly. Saves from release 18 need one clear first.
  - 3 PP Ups now trade for a PP Max.
- **Elite Four round 3:** each peak Elite Four member gives the Gym Leader
  rematch reward (a Nugget, PP Up, PP Max or Star Piece).
- **Nuzlocke:** blacking out in an exhibition battle now tells you the run
  goes on.
- **Trainer Tower fix:** trainers whose family ran out (e.g. three Goldeen,
  or Voltorb next to Electrode) had a base form or a repeat on their team.
  They now get another fully evolved Pokémon of the same type instead.
  20 Pokémon changed.
- **Audit:** the data validator now checks every peak team (six Lv. 100
  Pokémon) and every Trainer Tower team (fully evolved, no repeated
  species or item). That's how the Trainer Tower issue was found.
- **Automated playtest:** now 25 checks, adding the trader's Master Ball
  limit and PP Up trade, and the peak Champion's battle.
- **Saves:** release 18 saves carry over.

## Release 18 (2026-11-08)
Pull requests: [#45](https://github.com/RTyH-Code/Personal-Projects/pull/45)

- **Elite Four round 3 reward:** each win against the peak Champion gives a
  Master Ball, 3 PP Max, 3 Star Pieces or 5 Nuggets.
- **Trainer Tower record bonus:** beating your best time (or your first
  clear) adds a PP Max, 2 Star Pieces, 3 Rare Candies or a Master Ball.
- **Treasure trader:** the man in the Trainer Tower lobby swaps:
  - 3 Star Pieces for a Master Ball;
  - 2 Big Pearls for a PP Max;
  - a Nugget for 2 Rare Candies.
- **Nuzlocke exhibition battles:**
  - The Trainer Tower and the Lv. 100 peak trainers no longer count for the
    Nuzlocke rules.
  - Pokémon that faint there are left with 1 HP, and losing doesn't end the
    run.
- **Spoiler guide:** the Trainer Tower and peak trainer pages list the new
  rewards and the exhibition rule.
- **Automated playtest:** now 22 checks. The new ones cover the League
  reward, the record bonus, the trader, Nuzlocke blackouts (ordinary and
  exhibition) and Party Exp. Share.
- **Saves:** release 17 saves carry over.

## Release 17 (2026-11-08)
Pull requests: [#44](https://github.com/RTyH-Code/Personal-Projects/pull/44)

- **Trainer Tower Lv. 50 rule:**
  - Your Pokémon above Lv. 50 battle as Lv. 50, and every opponent is
    Lv. 50.
  - Your team gets its real level back after each battle.
- **Trainer Tower prizes:** you now get a prize every time you reach the
  Owner. It's the usual prize, or PP Up, PP Max, Nugget, Big Pearl or Star
  Piece.
- **Gym rematch rewards:** each win against a Gym Leader's Lv. 100 rematch
  gives a Nugget, PP Up, PP Max or Star Piece.
- **Post-game Exp. check:** the climb from the first Champion to the round 2
  Elite Four needs no change.
  - A team of four reaches about Lv. 78 from the Sevii trainers alone.
  - A team of six reaches about Lv. 76 and needs around 30 post-game
    rematches to reach Lv. 80.
- **Spoiler guide:** the Trainer Tower and peak trainer pages list the new
  rules and prize odds.
- **Automated playtest:** now 16 checks, adding the Trainer Tower prize and a
  Gym Leader rematch reward.
- **Saves:** release 16 saves carry over.

## Release 16 (2026-11-08)
Pull requests: [#43](https://github.com/RTyH-Code/Personal-Projects/pull/43)

- **Post-game difficulty:**
  - Sevii Islands 4–7 trainers and their rematches are 1.3x (about
    Lv. 57–82), and their wild Pokémon are 1.35x.
  - Post-Champion route rematches are 1.25x (about Lv. 66–86).
  - Trainer Pokémon evolve where their new level allows.
  - This closes the gap between the first Champion and the round 2 Elite
    Four.
- **Held items:** the post-game Trainer Tower lobby shop sells Leftovers,
  Choice Band, Shell Bell, Focus Band, Quick Claw, Scope Lens, Bright Powder,
  King's Rock, Lucky Egg, Metal Coat, Silk Scarf and every type booster.
- **Spoiler guide:** a new VS Seeker rematches page (REMATCHES.md) lists every
  route trainer's rematch teams and when each unlocks.
- **Automated playtest:** now 14 checks. They cover the Trainer Tower's
  single, double and knockout floors, Misty's and Lt. Surge's gyms, both new
  shops and a Victory Road rematch.
- **Saves:** release 15 saves carry over.

## Release 15 (2026-11-08)
Pull requests: [#42](https://github.com/RTyH-Code/Personal-Projects/pull/42)

- **Berry stand:** a new clerk at the Celadon Department Store 2F counter
  sells berries. The stock grows as you progress:
  - From the start: the status berries, Oran and Leppa.
  - After Erika: Sitrus, Lum and the confusion-healing berries.
  - After you become Champion: the pinch berries, Lansat, Starf and the
    EV-lowering berries.
- **Berry prices** are raised from ₽20 to ₽100–5,000. Each still sells back
  for half.
- **Herbs at the stand:**
  - From the start: Energy Powder and Heal Powder.
  - After Erika: Energy Root, Revival Herb, White Herb and Mental Herb.
- **Celadon 5F:** the X-item clerk adds Ether and Elixir after Erika, and Max
  Ether, Max Elixir and Max Revive after the Champion.
- **Spoiler guide:** shop lists that change with your progress are now
  labelled.
- **Saves:** release 14 saves carry over.

## Release 14 (2026-11-06)
Pull requests: [#32](https://github.com/RTyH-Code/Personal-Projects/pull/32)

- **Audit fix:** very large Exp. awards can no longer wrap around to a
  negative amount. This could only happen to a very low-level Pokémon beating
  a high-level foe with bonuses stacked and no level cap.
- **Wild levels:** wild Pokémon from the Erika stretch on are 1.15x higher,
  matching the trainers. This covers Routes 7–21, Rock Tunnel, Pokémon
  Tower, the Safari Zone, Power Plant, Seafoam, the Mansion and Sevii 1–3.
  Fishing levels are unchanged.
- **Rematches catch up:**
  - **When:** until you have all eight badges.
  - **What:** VS Seeker rematch Pokémon more than 5 levels under the next
    Gym Leader's strongest are raised to that level, and evolve if they can.
- **Lucky Egg:** Koga gives you one after his gym. If your save already beat
  him, talk to him again.
- **Saves:** release 13 saves carry over.

## Release 13 (2026-11-06)
Pull requests: [#30](https://github.com/RTyH-Code/Personal-Projects/pull/30), [#31](https://github.com/RTyH-Code/Personal-Projects/pull/31)

- **Party Exp. Share:** an option, off by default. Your whole team gets Exp.,
  and Pokémon that didn't battle get half. Switch it on in the challenge menu
  or with the Viridian City scientist, on any save.
- **Gym double battles:** one trainer in each gym from Misty's on (except
  Cinnabar) fights two-on-two, with spread moves, Fake Out, Protect, screens
  and Trick Room.
- **Trainer Tower:** competitive teams. They're fully evolved, with moves
  from Showdown's role-based sets (doubles sets on Double floors), 252/252
  EVs, natures, perfect IVs and role items.
- **Automated playtest:** milestone checks from a new game through Brock
  (tools/hack/playtest/).
- **Spoiler guide:** a new Trainer Tower page (TOWER.md) shows every floor's
  exact opponents and sets. This changes the guide only; the ROM is
  unchanged.
- **Saves:** release 12 saves carry over.

## Release 12 (2026-11-06)
Pull requests: [#29](https://github.com/RTyH-Code/Personal-Projects/pull/29)

- **Battle speed:** a new Options setting, FAST by default. It drains HP and
  fills Exp. bars faster and halves the pauses after battle messages.
- **Release number in-game:** the Options screen shows "QoL+HARD R12".
- **Nuzlocke tracker:** a NUZLOCKE entry in the Start menu lists each used
  area, what you caught there, and whether it's in your party, in the PC,
  fainted or missed.
- **Saves:** release 11 saves carry over.

## Release 11 (2026-11-06)
Pull requests: [#27](https://github.com/RTyH-Code/Personal-Projects/pull/27), [#28](https://github.com/RTyH-Code/Personal-Projects/pull/28)

- **Victory Road rematches:**
  - The VS Seeker now works in Victory Road.
  - All 12 trainers there have rematch teams 8 levels higher (Lv. 54–63).
  - You can re-fight them each time the battery recharges.
- **Spoiler guide:** the rematch teams are listed in TRAINERS.md (guide only;
  the ROM is unchanged).
- **Saves:** release 10 saves carry over.

## Release 10 (2026-11-06)
Pull requests: [#26](https://github.com/RTyH-Code/Personal-Projects/pull/26)

- **Modern Exp. formula (Gen 5+):** Exp. scales with the level gap. Beating
  stronger foes gives more Exp., so an under-levelled team catches up faster.
  A same-level foe gives 1.4x the old Exp.
- **Late-game wild levels:** Route 23, Victory Road and Cerulean Cave are
  1.15x higher, in line with the trainers.
- **Saves:** release 9 saves carry over.

## Release 9 (2026-11-05)
Pull requests: [#25](https://github.com/RTyH-Code/Personal-Projects/pull/25)

- **Challenge settings:** a menu on the first morning in your room lets you
  switch on Nuzlocke mode, level caps, no items in battle, and the Set battle
  style (locked).
- **Nuzlocke mode:**
  - Only the first wild Pokémon in each area can be caught, with the dupes
    and shiny clauses.
  - Fainting is permanent.
  - Blacking out ends the run.
- **Repel prompt:** when a Repel wears off, the game offers to use another.
- **Modern shiny odds:** 1 in 4,096. After you become Champion, Prof. Oak's
  aide gives you the Shiny Charm (about 1 in 1,365).
- Tools: `exp_budget.py` (trainer Exp. against the level caps) and
  `save_check.py` (save compatibility between releases).
- **Saves:** release 8 saves carry over. An existing save can't switch on the
  challenge rules, because the menu only appears at the start of a new game.
  The level caps can still be switched on at Viridian City. With the new
  shiny odds, a handful of Pokémon you already own may now show as shiny.

## Release 8 (2026-11-05)
Pull requests: [#22](https://github.com/RTyH-Code/Personal-Projects/pull/22), [#23](https://github.com/RTyH-Code/Personal-Projects/pull/23), [#24](https://github.com/RTyH-Code/Personal-Projects/pull/24)

- **Audit and balance pass:**
  - Modern boss movesets from Lt. Surge on, peak teams with the later
    evolutions, and AI fixes.
  - The newer held evolution items now need five badges.
- **Leech Life:** low-level trainers and egg moves no longer get it early.
- **Level caps:**
  - Battle Exp. can't overshoot the cap.
  - Both Day Cares respect the cap.
  - Rare and Special Candy now say when a Pokémon is at the cap.
- **Saves:** release 7 saves carry over.

## Release 7 (2026-11-05)
Pull requests: [#19](https://github.com/RTyH-Code/Personal-Projects/pull/19), [#20](https://github.com/RTyH-Code/Personal-Projects/pull/20), [#21](https://github.com/RTyH-Code/Personal-Projects/pull/21)

- **Later evolutions:**
  - 29 Pokémon, including Weavile, Magnezone, Togekiss, the
    Eeveelutions, Gallade and Froslass.
  - New evolution items, held-item and move-based evolution methods, and a
    raised species limit.
- **Saves:** older saves don't carry over. The higher species limit made
  the Pokédex records in the save one byte bigger.

## Release 6 (2026-11-04)
Pull requests: [#16](https://github.com/RTyH-Code/Personal-Projects/pull/16), [#17](https://github.com/RTyH-Code/Personal-Projects/pull/17), [#18](https://github.com/RTyH-Code/Personal-Projects/pull/18)

- **Later moves:**
  - 143 moves from later generations in three batches, including new battle
    systems (switching moves, field effects and entry hazards).
  - A badge-gated modern move tutor.

## Release 5 (2026-11-04)
Pull requests: [#12](https://github.com/RTyH-Code/Personal-Projects/pull/12), [#13](https://github.com/RTyH-Code/Personal-Projects/pull/13), [#14](https://github.com/RTyH-Code/Personal-Projects/pull/14), [#15](https://github.com/RTyH-Code/Personal-Projects/pull/15)

- **Modern abilities:**
  - Three ability slots, including hidden abilities.
  - New abilities, and modern behaviour for the Gen 3 ones.

## Release 4 (2026-11-04)
Pull requests: [#11](https://github.com/RTyH-Code/Personal-Projects/pull/11)

- **Fairy type:** the modern type chart, retyped Pokémon and six Fairy moves.

## Release 3 (2026-11-04)
Pull requests: [#10](https://github.com/RTyH-Code/Personal-Projects/pull/10)

- HM field moves without teaching them.
- Hidden Power's type and power shown in the IV/EV editor.
- Optional level caps.

## Release 2 (2026-11-02)
Pull requests: [#9](https://github.com/RTyH-Code/Personal-Projects/pull/9)

- **Post-game nature and ability coach.**
- **Guide pages:** peak trainer prep, the type chart and the move list.

## Release 1 (2026-11-01)
Pull requests: [#1](https://github.com/RTyH-Code/Personal-Projects/pull/1), [#3](https://github.com/RTyH-Code/Personal-Projects/pull/3), [#5](https://github.com/RTyH-Code/Personal-Projects/pull/5), [#7](https://github.com/RTyH-Code/Personal-Projects/pull/7), [#8](https://github.com/RTyH-Code/Personal-Projects/pull/8)

- **First release:**
  - Quality-of-life changes and the physical/special split.
  - Modern stats, moves and learnsets.
  - The IV/EV editor.
  - Every Pokémon obtainable, with post-game legendaries.
  - The move relearner, Deoxys formes, peak trainers and the true endgame.
- A patch for FireRed v1.1 (Rev 1), plus the spoiler guide and Pokédex
  compendium.
