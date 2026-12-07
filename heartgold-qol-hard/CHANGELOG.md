# Changelog

## v1.17

- The stat tuner (patch 0055): a man by the counter of every Pokémon Center
  moves a Pokémon's earned EVs between its stats (1, 4, 10, 32 or all at a
  time; the total stays the same and no stat passes 252) and sets its IVs
  (one stat or all six: 31, 0, or up or down by 1 or 5). Free, from the
  first Pokémon Center on. Checked in the emulator by `playtest/tuner_test.py`:
  moving EVs, the 252 cap, setting IVs, and talking to him in all 24 centers.
- The tuner takes the hyper trainer's place (patch 0057): the man on
  Goldenrod Department Store 5F and the Bottle Cap and Gold Bottle Cap sold
  there from eight badges are gone, since the tuner sets any IV for free.
- Boss teams back to full strength (patch 0056). The softenings of v1.13 to
  v1.15 are undone: Falkner's Noctowl has Confusion, Roost, Reflect and its
  Sitrus Berry again; Pryce's Lapras has Thunderbolt and Sing; Bruno has
  Annihilape again, and Karen Gengar, Tyranitar and a Weavile with Swords
  Dance. The playtests showed the gap was the player's stats and planning,
  not the bosses: with boxes at the bosses' IVs and EVs and a player that
  races damage, wins went up at every gym tried and deaths roughly halved
  (`playtest/BALANCE.md`). The tuner closes that gap for free.
- A tool before each boss (patch 0058). Item balls on the way to each boss
  hold an answer to it in place of a Potion, a status heal or a repel: Coba
  Berries on Route 30 and Sprout Tower 3F and a Persim Berry on Route 31 for
  Falkner; a Tanga Berry in Union Cave for Bugsy; a Mental Herb in the
  Goldenrod Department Store Basement for Miltank's Attract; Kasib (Burned
  Tower), Chople, Babiri and Shuca (Olivine Lighthouse), Yache (Route 43,
  Mt. Mortar), Haban (Ice Path, Route 44) and TM29 Psychic on Victory Road
  for Bruno. The Violet City Mart sells X Attack, X Defense, X Sp. Atk and
  X Speed. Goldenrod Department Store 4F sells the held items Celadon sold
  only after the Champion, by badges: Muscle Band and Wise Glasses from
  three; Scope Lens, Shell Bell, Light Clay, Black Sludge, White Herb and
  Power Herb from four; Leftovers and Focus Sash from five; Expert Belt from
  six; Life Orb and the Choice items from eight.
- The stat tuner changes abilities and Hidden Power's type (patch 0059).
  He names a Pokémon's ability and changes it to any its species has, the
  hidden one too; and he says what type its Hidden Power is (the summary
  screen always shows Normal) and sets it to any type, changing the fewest
  IVs by one point each so its power stays the same. TM10 Hidden Power is
  sold in the Violet City Mart, before Falkner. Free, as often as you like.
- The stat tuner sets natures (patch 0060). He says a Pokémon's nature and
  what it does, then asks which stat should go up (or none) and which
  should go down. He uses the same override as the mints, so gender,
  shininess and the ability stay as they are; stats change at once and the
  summary screen shows the new nature. The mints stay on sale.

All three were played in the emulator (`playtest/tuner_test.py`: ability,
Hidden Power and nature checks pass, the stats match the formula). In 80
automated Nuzlocke runs under the hardest rules (no items in trainer
battles, Set mode), a bot that uses the tuner became Champion 31 times; the
same bot without the tuner's choices did 4 times (`playtest/BALANCE.md`).

- The Move Reminders teach egg moves too (patch 0061). Both the woman in
  Cherrygrove City's Pokémon Center and Blackthorn City's Move Maniac list,
  after the moves a Pokémon could have learned by level, every move it could
  have known from an Egg (its own egg moves and its line's first stage's),
  for free, as often as you like. Teams can be built without breeding, as
  the tuner builds stats. Checked in the emulator (`playtest/qol_test.py`):
  a Lv. 1 Bayleef that knows its four Lv. 1 moves remembers Vine Whip, and
  both reminders still teach level-up moves.
- A Move Reminder in every Pokémon Center (patch 0062). The stat tuner's
  menu has a Remember moves choice that opens the same screen, level-up and
  egg moves, free. Checked in the emulator (`playtest/tuner_test.py`): a
  Pokémon that knows only Tackle remembers a move from his menu, and his
  other choices still work.
- Tutor moves for money, in every Pokémon Center (patch 0063). The 52 moves
  the Battle Frontier's tutors taught for BP (Knock Off, Sucker Punch, Iron
  Head, Zen Headbutt, the elemental punches, Earth Power, Gunk Shot,
  Superpower, Outrage, Heat Wave and more) now cost money: a quarter of the
  BP price in thousands, ₽8,000 to ₽16,000. The stat tuner's Remember moves
  is now **Moves**, with Remember moves and **Teach moves**: every tutor
  move the Pokémon can learn, from the start. The Frontier, which opens after
  the Champion, is unchanged except that its three tutors take money too.
  Checked in the emulator (`playtest/tuner_test.py`): from the tuner and
  from a Frontier tutor, a Pokémon learns a move and the money goes down by
  its price.

This release changes the trainers, items, shops and Pokémon Center NPCs; the
wild encounters are as in v1.16. A save made in v1.16 on Route 29 loaded in
v1.17, won two wild battles, and the game saved again
(`playtest/save_carry.py`).

## v1.16

- More to catch between Jasmine and Pryce (patch 0054). Mt. Mortar's
  entrance has Makuhita and Rhyhorn (10% each) and Aron (5%), all three
  already deeper in; Zubat goes from 60% to 40% and Rattata from 14% to 9%.
  Surfing on Lake of Rage meets Psyduck (60%), Barboach (30%), Gyarados (6%)
  and Magikarp (4%) instead of Magikarp 90% and Gyarados 10%; its fishing is
  unchanged. In Nuzlocke runs, Lake of Rage had been a dupe every time.

This changes the wild encounters only. A save made in v1.15 on Route 29
loaded in v1.16, won two wild battles, and the game saved again
(`playtest/save_carry.py`).

## v1.15

- Pryce's Lapras and Karen's Weavile are gentler (patch 0053). Lapras has
  Body Slam and Mist in place of Thunderbolt and Sing; Weavile has Quick
  Attack in place of Swords Dance. In Nuzlocke drafts fought against each boss
  on its own, wins against Pryce went from 6 of 20 to 11, and Lapras's share
  of the deaths from 46 lives to 16; Karen's wins stayed about the same (11 to
  12) with Weavile taking 26 lives instead of 35. Their second rounds are
  unchanged.
- Lance is unchanged. Five versions of his team (without Roost, Dragon Claw
  for Outrage, the Dragonites two levels lower, Oran Berries, a Flygon for one
  Dragonite) all won about 5 of 20 Nuzlocke fights, as the original did
  (`playtest/BALANCE.md`).

This changes Pryce's and Karen's teams only. A save made in v1.14 on Route 29
loaded in v1.15, won two wild battles, and the game saved again
(`playtest/save_carry.py`).

## v1.14

- Falkner's Noctowl is gentler (patch 0052): Confusion, Peck, Growl and
  Tackle with an Oran Berry, in place of Roost, Reflect and a Sitrus Berry.
  In Nuzlocke runs drafted from rolled encounters
  (`playtest/nuzlocke.py`), it had taken 3.5 lives a run at the first gym;
  now it takes 2.4, and it is still the one that takes the most. A Staravia in
  its place was tried and took as many. The story bot still beats Falkner on
  its first try.
- The Nuzlocke balance tool (`playtest/nuzlocke.py`): rolled first
  encounters, a draft for each boss, and permadeath fights in the emulator.

This changes Falkner's team only. A save made in v1.13 on Route 29 loaded in
v1.14, won two wild battles, and the game saved again
(`playtest/save_carry.py`).

## v1.13

- What only the Game Corners' coins bought, for money (patch 0049): Swords
  Dance, Double Team, Endure, Substitute, Gyro Ball, Thunderbolt, Flamethrower,
  Ice Beam and Giga Impact on Goldenrod 5F in badge tiers, and the Silk Scarf,
  Wide Lens, Zoom Lens and Metronome on Goldenrod 4F.
- Raikou and Entei no longer roam (patch 0050): once the Burned Tower scene
  wakes them, each waits in B1F where it slept, at Lv. 46. Caught, it is gone;
  beaten or fled from, it is back after the next Hall of Fame. Saves that
  woke them in an earlier version keep them roaming.
- Bruno and Karen are gentler (patch 0051). Bruno's Annihilape is now a
  Poliwrath; Karen's Gengar is a Spiritomb with no set-up move, and her
  Tyranitar an Absol without Swords Dance. With teams built the player's way
  at Lv. 55, the test bot had beaten Bruno about 1 time in 11 and Karen 1 in
  7; with the new teams it beat Bruno on its second try and Karen on its
  first. Their second-round teams keep the originals.
- Played in the emulator: the shop rows for the new stock, the beasts (hidden
  while asleep and once caught, a Lv. 46 battle, gone after it), and the
  Pokégear radio's Pokémon Music check waiting for the Champion
  (`playtest/champion_test.py`).
- The full story played again, bedroom to Red (`playtest/story_bot.py`):
  to Blackthorn with the bot's plain settings and counter teams, from Clair on
  with smart turns and teams built the player's way. Three fixes to the bot,
  none to the game: the Farfetch'd twigs are stepped on again when a wild
  battle has calmed the bird, the red Gyarados gets ten tries, and Mt.
  Silver's snow under a ledge is no longer taken for a message box.

This changes Bruno's and Karen's teams, the Burned Tower B1F's scripts and
people, the Hall of Fame script, item prices and shop lists. Roamers already
loose in a save keep roaming. A save made in v1.12 on Route 29 loaded in
v1.13, won two wild battles, and the game saved again
(`playtest/save_carry.py`).

## v1.12

- Scyther and Pinsir wild in the National Park (patch 0047): 5% and 4% at any
  time, so the Bug-Catching Contest isn't needed for anything.
- What only the Battle Frontier's BP or the Pokéwalker gave, for money (patch
  0048): nine TMs on Goldenrod 5F, the pinch berries on 3F, Dive, Luxury,
  Repeat and Timer Balls on 2F, and the weather rocks on Celadon 4F.
- Played in the emulator: the shop rows for every changed counter, Scyther
  and Pinsir among 120 National Park encounters, and the party-wide Exp.
  Share over a trainer's two Pokémon (198 to the lead, 98 to the bench).

This changes the National Park's encounter table, item prices and shop lists
only. A save made in v1.11 on Route 29 loaded in v1.12, won two wild battles,
and the game saved again (`playtest/save_carry.py`).

## v1.11

- PP Up and PP Max on Goldenrod Department Store 4F (patch 0046): PP Up from
  four badges at ₽9,800, PP Max from eight at ₽24,800. The Pokéathlon's prize
  exchange was the only repeatable source of PP Ups, and everything else it
  offers is sold or found elsewhere, so, like the Safari Zone, the Pokéathlon
  can be skipped.
- Bottle Caps stay buy-only (Goldenrod 5F from eight badges): nothing else in
  the game hands them out.

This changes two items' prices and a shop list only. A save made in v1.10 on
Route 29 loaded in v1.11, won two wild battles, and the game saved again
(`playtest/save_carry.py`).

## v1.10

- Hyper training (patch 0045): a man by the Goldenrod Department Store 5F
  counter makes the IV you pick 31 for a Bottle Cap, or all six for a Gold
  Bottle Cap, as in the games since Sun and Moon. Bottle Caps no longer work
  from the bag (in v1.9 they raised the lowest IV). His script command takes
  the place of `mon_subtract_friendship`, which no script in the game uses.
- A party-wide Exp. Share as a third challenge rule (patch 0044), off in a new
  game: Pokémon that didn't battle get half the experience.
- Faster breeding (patch 0043): eggs hatch in half the steps, and two
  Pokémon that can breed always have an egg at each Day Care check.
- Played in the emulator: `playtest/breed_test.py` (an egg at step 249, a
  Magikarp egg hatched after 1,013 steps), the Exp. Share rule in
  `playtest/challenge_test.py`, the hyper trainer in `playtest/qol_test.py`,
  and the Pokéathlon prize lists and the Supreme Cup waiting for the Champion
  in `playtest/champion_test.py`.

The Exp. Share rule is kept in a script variable the game never used, so old
saves start with it off. A save made in v1.9 on Route 29 loaded in v1.10, won
two wild battles, and the game saved again (`playtest/save_carry.py`).

## v1.9

- Voltorb on Route 38 too (patch 0040): 10% at every time of day, Lv. 28, in
  one of Raticate's two slots (Raticate 30% -> 20%). On Route 37 it is 1% at
  night. In the emulator 3 of 60 Route 38 encounters were Voltorb.
- Free Move Reminders (patch 0041): Blackthorn City's Move Maniac no longer
  takes a Heart Scale, and a woman in Cherrygrove City's Pokémon Center makes
  Pokémon remember moves too, from the first town on. Both tried in the
  emulator.
- Training items in the Goldenrod Department Store (patch 0042): the six
  EV-lowering berries (3F, from the start, ₽500), the six Power items (4F,
  from four badges, ₽5,000), the 21 nature mints (5F, from four badges,
  ₽5,000) and the Bottle Cap and Gold Bottle Cap (5F, from eight badges,
  ₽20,000 and ₽60,000). Used from the bag, a Bottle Cap makes a Pokémon's
  lowest IV 31 and a Gold Bottle Cap all six. In the emulator the shop lists
  and prices were bought through at each badge tier, and a Bottle Cap, a Gold
  Bottle Cap and an Adamant Mint did what they should.
- New playtests: `playtest/hm_test.py` (every field move from the bag, and
  refused without its badge or the HM: all 21 tries pass),
  `playtest/champion_test.py` (Cliff Cave's rocks and the Bug-Catching
  Contest wait for the Champion) and `playtest/qol_test.py` (the reminders,
  the training items, a King's Rock evolving Slowpoke and Kadabra evolving at
  Lv. 37).

The new Cherrygrove reminder is a new person on the map, and the Bottle Caps
and mints only change items, so old saves carry over: a save made in v1.8 on
Route 29 loaded in v1.9, won two wild battles, and the game saved again
(`playtest/save_carry.py`).

## v1.8

- Challenge rules you can turn on and off (patch 0039): a woman downstairs in
  the player's house in New Bark Town sets a level cap at the strongest level
  on the next boss's team (Rare Candies included) and no items in trainer
  battles, for both sides. Both start off and can be changed at any time. Set
  mode is the game's own Battle Style option. Checked in the emulator with
  `playtest/challenge_test.py`.
- A player's guide, [guide/PLAYING.md](guide/PLAYING.md), and the spoiler
  guide regenerated for v1.7.

The level cap and no-items rule live in a script variable the game never
used, so old saves start with both off. A save made in v1.7 on Route 29
loaded in v1.8, won two wild battles, and the game saved again
(`playtest/save_carry.py`).

## v1.7

- The seven Pokémon that could only be had by breeding are wild in Johto
  (patch 0038), so none needs the Day Care: Azurill on Route 32; Seedot and
  Shroomish in Ilex Forest; Ponyta on Route 36 and Voltorb on Route 37;
  Rhyhorn in Mt. Mortar's central room; and Beldum, very rare, on Dark Cave's
  Route 45 side with Gible (Victory Road's Beldum has appeared as Metang
  since the League's wild levels were raised). Each took a slot whose
  species filled another slot too, so nothing was removed. In the emulator,
  40 encounters on each map met Azurill (13), Seedot and Shroomish (16),
  Ponyta (22), Rhyhorn (31) and Beldum (41). Voltorb didn't turn up in 100 on
  Route 37: its slot there is 4-5% by morning and day but 1% at night, the
  only one free in that table.

This changes encounter data only. A save made in v1.6 on Route 29 loaded in
v1.7, won two wild battles, and the game saved again
(`playtest/save_carry.py`).

## v1.6

- The Super Rod meets Lv. 62 Pokémon in Johto's water, as in Kanto's (patch
  0037; it was 40). It is a post-game item, from Kanto's Route 12, and a team
  is around Lv. 62-70 by then. Checked in the emulator on six Johto maps.
- The Safari Zone stays open and unchanged, but a player can skip it: every
  species in its tables can be had elsewhere (147 wild, 7 by breeding), and
  its items and shop stock are had elsewhere too.

This changes encounter data only. A save made in v1.5 on Route 29 loaded in
v1.6, won two wild battles, and the game saved again
(`playtest/save_carry.py`).

## v1.5

- The rival's Feraligatr at Mt. Moon and Indigo Plateau (for a player who
  chose Cyndaquil) has Ice Punch in place of Swords Dance (patch 0036). Played
  with smart turns, the Indigo Plateau rival with Feraligatr beat the Blue set
  in all ten battles at his average and top levels, where his versions with
  Meganium and Typhlosion fell.

This changes two trainers' teams only. A save made in v1.4 on Route 29
loaded in v1.5, won two wild battles, and the game saved again
(`playtest/save_carry.py`).

## v1.4

- Cliff Cave's Rock Smash Pokémon are back at the levels they had before
  v1.1, Krabby Lv. 23-30 and Kingler 32-36 (patch 0035). v1.1 put them in
  Chuck's band (26-29), but the cave's map script moves its rocks aside
  until the Champion is beaten, so they are post-game, like the Super Rod,
  which kept its levels.

This changes one encounter table only. A save made in v1.3 on Route 29
loaded in v1.4, won two wild battles, and the game saved again
(`playtest/save_carry.py`).

## v1.3

- Three Gym Leader rematches lose the piece that carried them (patch 0034).
  Played with smart turns, every rematch fell to the second-round set by its
  top level but these three:
  - Clair's Garchomp has Crunch in place of Swords Dance, as Lance's did in
    v1.0, and her Flygon Stone Edge and Dragonite Fire Punch, both in place
    of Dragon Dance;
  - Sabrina's Gardevoir has Calm Mind and her Gallade Night Slash, both in
    place of Hypnosis (her lead, Mr. Mime, keeps it);
  - Misty's Milotic has Recover in place of Hypnosis, and her Gyarados Ice
    Fang in place of Dragon Dance, as Blue's and Lance's Gyarados.

  Sabrina now falls on the second try at her top level and Misty on the
  first. Clair still beats the set there and stays the hardest rematch: a
  player can bring Ice moves for her, and the rematches are optional.

This changes three trainers' teams only. A save made in v1.2 on Route 29
loaded in v1.3, won two wild battles, and the game saved again
(`playtest/save_carry.py`, which now counts a battle as won when it ends on
the same map, however many turns it took).

## v1.2

- The Goldenrod Department Store's 4F sells the evolution items in tiers by
  badges, each from about where final evolutions of its kind come by level
  (patch 0033). Before, every stone and older trade item was on sale from
  Goldenrod, at two badges, which put Steelix, Exeggutor, Starmie and the
  Eeveelutions in reach before Whitney:
  - from the start: Moon, Sun and Oval Stones, the Deep Sea Tooth and Scale;
  - with four badges: Fire, Water, Thunder, Leaf and Ice Stones, King's
    Rock, Up-Grade, Prism Scale;
  - with six: Metal Coat, Dragon Scale, Dusk, Dawn and Shiny Stones (the
    Shiny Stone was sold after Chuck's badge), Black Augurite;
  - with seven, as before: the Peat Block, Protector, Electirizer,
    Magmarizer, Dubious Disc, Reaper Cloth, Razor Claw and Razor Fang.
  Prices are even: ₽3,000 for the stones and older items (King's Rock was
  ₽10,000, the Deep Sea items ₽200), ₽5,000 for the newer ones (the Razor
  Claw was ₽15,000). Selling them back gives half, as for any item. The
  original ways of getting each are unchanged.

This changes the shop and item prices only. A save made in v0.9 on Route 29
loaded in v1.2, won two wild battles, and the game saved again
(`playtest/save_carry.py`). As in v1.1, the save the last check left took
over 30 turns on one battle, on v1.1 as on v1.2.

## v1.1

- Fishing, Rock Smash and Headbutt in Johto follow the same bands as the
  walking and surfing levels (patch 0032), each from where a player can first
  use it:
  - the Good Rod, had in Olivine after Surf, meets each water's surfing
    levels (was Lv. 20 everywhere; now 26-29 up to Cianwood, 30-34 for Pryce,
    34-38 for Clair, 37-42 on Route 45, 45-49 before the League);
  - Rock Smash by the Ruins of Alph and Dark Cave follows Morty, Lv. 21-24
    (was 3-15), and Cianwood's and Cliff Cave's follow Chuck, 26-29 (were
    17-32 and 23-36);
  - Headbutt trees up to Ilex Forest, where Headbutt is had, follow Whitney,
    Lv. 16-19 (were 2-12); later ones follow their area's walking band, as
    far as Routes 26 and 27 at 45-50 (were 28-32). The rarer special trees
    are two levels over their area's band.
  The Old Rod (Lv. 10, had before Falkner) and the Super Rod (Lv. 40, a
  post-game item from Kanto) are unchanged.

This changes encounter and Headbutt data only. A save made in v0.9 on Route
29 loaded in v1.1, won two wild battles, and the game saved again
(`playtest/save_carry.py`). The save v1.0's check left lost its second battle's
count there, taking 36 turns, and did the same on v1.0: most likely its Pokemon's
strongest move had run out of PP over the earlier checks.

## v1.0

- Lance's second-round Garchomp has Crunch in place of Swords Dance (patch
  0031). Played with smart turns, his second round beat the bot's sets in all
  fifteen battles, at Lv. 88 and at 95 with two different sets, Garchomp
  taking three or four Pokemon each time, which put him above Red. The rest
  of his team keeps its combos.

This changes trainer data only. A save made in v0.9 on Route 29 loaded in
v1.0, won two wild battles, and the game saved again (`playtest/save_carry.py`).

## v0.9 (playtest build)

- Routes 47 and 48 and Cliff Cave follow Chuck, like the rest of the land
  around Cianwood (patch 0030). v0.7 and v0.8 left them out as post-game
  areas, but Cliff Edge Gate opens off Cianwood, which a player reaches by
  surfing before Chuck, and Route 47's trainers are Lv. 22-29. Route 48 is
  now Lv. 27-29 (was 23-29), Cliff Cave 26-28 (was 21-26), and Route 47's
  water 26-29 (was 10-29). Route 47's grass (36-46) and the Cliff Edge Gate's
  water were already above and stay.

This changes encounter data only. A save made in v0.8 on Route 29 loaded in
v0.9, won two wild battles, and the game saved again (`playtest/save_carry.py`).

## v0.8 (playtest build)

- Pokémon met surfing in Johto are in line with the land beside them (patch
  0029). The water had kept HeartGold's own levels, Lv. 10-29 at most towns
  and routes, 5-23 at the Lake of Rage, 2-23 at Blackthorn. Each water table
  now follows the boss a player faces next when they can first surf there:
  before Morty, who gives Surf, and on to Cianwood it is 26-31 (Chuck's
  band); Route 42, Mt. Mortar, Route 43 and the Lake of Rage 30-36; Route 44,
  Blackthorn, Dragon's Den and the Whirl Islands 34-40; Route 45 and Dark
  Cave's Route 45 side 37-42. Fishing, Rock Smash and the post-game areas are
  unchanged.

This changes encounter data only. A save made in v0.7 on Route 29 loaded in
v0.8, won a wild battle, and the game saved again.

## v0.7 (playtest build)

- Wild Pokémon in Johto's side areas are in line with the main path beside
  them (patch 0028): the Ruins of Alph's chambers at Lv. 14 (were 5), the
  Bell Tower at 34-37 and the Whirl Islands at 35-38 (were 23-29), Route 45
  and Dark Cave's Route 45 side at 37-42 (were 23-31). Each follows the boss
  a player faces next when going there, in the same band as patch 0027.

This changes encounter data only. A save made in v0.6 on Route 29 loaded in
v0.7 and won a wild battle; a save from v0.4 at the same spot loaded, won
two, and the game saved again.

## v0.6 (playtest build)

- Wild Pokémon in the grass and caves on Johto's main path are a little
  under the boss after them (patch 0027): Routes 30 and 31 are Lv. 7-9, up
  from 2-5, Route 34 is 18-19, Routes 42 and 43 are 30-34, Route 44 and the
  Ice Path 34-38. Keeping a team at each boss's average took about 180 wild
  battles before Falkner and 160 before Jasmine; now no stretch needs more
  than about 60 (`playtest/LEVEL_CURVE.md`). Route 29, Route 46, surfing,
  fishing and the optional areas (Bell Tower, Whirl Islands, the lower floors
  of Union Cave and Slowpoke Well) are unchanged.

This changes encounter data only. A save made in v0.5 on Route 29 loaded in
v0.6; two wild battles were won from it, and the game saved again.

## v0.5 (playtest build)

- Wild Pokémon on Routes 26 and 27, at Tohjo Falls and in Victory Road are
  Lv. 45-50, up from 17-41 (patch 0026). A team arrives there at about 50,
  and the old levels gave so little experience that catching up to the
  Elite Four took around 500 wild battles; now it takes about 150
  (`playtest/BALANCE.md`). Pokémon past a level-up evolution appear
  evolved there, as in Kanto: Rapidash, Dodrio, Rhydon, Metang, and the
  Sinnoh and Hoenn starters fully evolved. Fishing is unchanged.

This changes encounter data only. A save made in v0.4 on Route 29 loaded in
v0.5; two wild battles were won from it, and the game saved again.

## v0.4 (playtest build)

- Every battle gives double experience (patch 0025). Beating every trainer on
  the way, a team of six used in turn was 4 to 7 levels under each Johto boss's
  average and 11 to 12 under by the Elite Four; now it is within about 3 levels
  all the way (`playtest/LEVEL_CURVE.md`). This changes game code, not just
  data, so an emulator save state made with an earlier version freezes at the
  next battle. Carry on from the in-game save instead. A save made in v0.3 on
  Route 29 loaded in v0.4 at the same spot; two wild battles were won from it,
  and the game saved again.

## v0.3 (playtest build)

Boss teams only (patches 0022 to 0024). These change trainer data and
nothing kept in a save, so a v0.2 save should carry on, though that has not
been tried.

From the story bot's playthrough (see `playtest/BALANCE.md`). Story bosses
keep their threats but lose the combos that turned a fight on one setup
turn; the post-game teams keep them.

- Lance leads with Aerodactyl (Crunch in place of Curse) and brings Gyarados
  fourth, holding a Sitrus Berry. His Gyarados has Ice Fang and his last
  Dragonite Thunder Punch, both in place of Dragon Dance, and that Dragonite
  holds a Sitrus Berry in place of Leftovers (patch 0024). His second round is
  unchanged.
- Karen's Tyranitar has Ice Punch in place of Dragon Dance; her Weavile
  holds a Razor Claw in place of a Focus Sash.
- Clair's Gyarados and Kingdra have their own sets instead of Lance's, and
  her Gabite loses Swords Dance.
- Koga's Ariados holds Black Sludge in place of a Focus Sash.
- Ariana's Honchkrow in the Radio Tower holds a Sharp Beak in place of a
  Scope Lens.
- Pryce's Jynx has Fake Out in place of Lovely Kiss.
- Blue's Gyarados holds a Sitrus Berry in place of a Mystic Water and has
  Ice Fang in place of Dragon Dance (patch 0023). He is the eighth Kanto
  badge, before the Elite Four's second round and Red; his rematch is
  unchanged.
- Proton in the Slowpoke Well has a Rattata and is a level higher.
- Petrel in the Radio Tower is a level higher, leads with Weezing (Shadow
  Ball), and one Koffing holds a Focus Sash; Protect is gone for Pain Split.
- The boss guide's tables are fixed where an item name ran into the moves.

## v0.2 (playtest build)

Follow-ups from an audit of v0.1. A save made in v0.1 at the start of the game
loads in v0.2.

- Late-game trainers' Pokémon evolve where their level allows.
- Wild Pokémon no longer hold items from later games.
- An old man in the Ruins of Alph Research Center tells where the added
  legendary Pokémon are, a tier at a time.
- The Lucky Egg is sold in Goldenrod from four badges; Rare Candies, the
  Ability Capsule and the Ability Patch are sold in Celadon.

## v0.1 (playtest build)

The first patch. Everything in the README is in; nothing has been played
from start to finish yet, so expect rough edges and tell me about them.

- Quality of life: National Dex from the start, Running Shoes from the
  start, Fast text by default, forgettable HMs, field HMs used from the bag,
  60 fps battles, the tutorial screens skipped.
- Evolutions: trade evolutions by level or by using the item, later-game
  evolutions of Johto and Kanto Pokémon, an evolution item shop.
- Difficulty: raised and smoothed levels, better IVs and AI on every
  trainer, hand-built boss teams from Falkner to Red, a Johto-heavy rival.
- Availability: every non-legendary family in Johto before the Elite Four, a
  fossil reviver at the Ruins of Alph, every legendary and mythical Pokémon
  catchable, Kanto wild Pokémon at post-game levels.
- Shops: held items in Celadon, berries and PP restorers in Goldenrod, Poké
  Marts that stock up a badge sooner.
- A spoiler guide in `guide/`.
