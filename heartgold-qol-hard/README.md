# HeartGold QoL + Hard

A quality-of-life, modernization and difficulty hack for Pokémon HeartGold,
following the same recipe as [FireRed QoL + Hard](../firered-qol-hard/README.md).
It is built on [hg-engine](https://github.com/BluRosie/hg-engine).

**Status: v1.17.** Everything described below is in the
patch. The battles, maps, legendaries, wild Pokémon and shops have been
checked by automated playtesters, and a story bot has played from the bedroom
to Red (see [playtest/BALANCE.md](playtest/BALANCE.md)), but no person has
played it from start to finish yet. See the [changelog](CHANGELOG.md).

## Playing it

You need your own US Pokémon HeartGold ROM (game code `IPKE`, SHA-1
`4fcded0e2713dc03929845de631d0932ea2b5a37`). The ROM is not in this
repository and never will be.

1. Download `HeartGold-QoL-Hard-v1.17.xdelta`.
2. Apply it to the ROM with an xdelta patcher such as Delta Patcher or
   xdelta UI, or on a command line:

   ```bash
   xdelta3 -d -s heartgold-usa.nds HeartGold-QoL-Hard-v1.17.xdelta HeartGold-QoL-Hard.nds
   ```

3. The patched ROM is 256 MB, twice the original's size, and its SHA-1 is
   `ed2ebf3855eae067914843026a28b6b00d91ad74`. It has been run in DeSmuME;
   other emulators and flashcarts are untried.

Start a new game: saves from the original game or from other hacks will not
work properly. [Playing HeartGold QoL + Hard](guide/PLAYING.md) is a short
guide for a first run: what plays differently, the shops, and the levels to
be at for each boss. The [spoiler guide](guide/README.md) lists where
everything is.

This hack is free and always will be. hg-engine's terms require that, and
that its credits are reproduced: see [CREDITS-hg-engine.md](CREDITS-hg-engine.md).

## What's changed so far

- Running Shoes work from the start (hold B). The man in Cherrygrove City
  still hands you a pair after his tour.
- New games default to Fast text. You can still change it in Options.
- Every legendary and mythical Pokémon can be caught; see
  [Legendary Pokémon](#legendary-pokémon).
- HM moves can be forgotten at any time.
- TMs are reusable (hg-engine's default).
- New games skip the control and adventure info screens and start at
  Professor Oak.
- Battles run at 60 fps.
- Held items used in battle come back afterwards, except berries.
- Friendship evolutions trigger at 160 friendship instead of 220.
- The Exp. formula scales with level difference, as in recent games, and every
  battle gives double experience, so a team of six rotated through the story keeps
  close to the bosses' levels without grinding (see
  [playtest/LEVEL_CURVE.md](playtest/LEVEL_CURVE.md)).
- Mega Evolution, Primal Reversion and critical captures are switched off.
- **Challenge rules you can turn on and off.** A woman downstairs in your
  house in New Bark Town keeps three optional rules, and you can go back to
  her at any time to change them (patches 0039 and 0044,
  `tools/hack/challenge_rules.py`, `tools/hack/party_exp_share.py`):
  - a **level cap** at the strongest level on the next boss's team: the
    lowest top level of the Johto Gym Leaders you haven't beaten (Falkner's
    14 up to Clair's 47), then Lance's 58 until you are Champion, then the
    lowest of the Kanto Gym Leaders you haven't beaten (Lt. Surge's 64 up to
    Blue's 76), and Red's 95 with all sixteen badges. A Pokémon at the cap
    gains no experience and Rare Candies stop there too;
  - **no items in trainer battles**, for you and for your opponents;
  - **share experience**, a party-wide Exp. Share as in the games since X
    and Y: Pokémon that didn't battle get half the experience they would
    have had for beating the foe alone.

  All three are off in a new game. For Set mode, choose Battle Style: Set in the
  game's own Options. In the emulator, the woman turned the level cap on and
  off again; a Lv. 14 Pokémon with no badges gained no experience from a wild
  battle with the cap on and 6 with it off; and with no items on, a Potion
  chosen from the bag in a trainer battle didn't get as far as choosing a
  Pokémon; and with the party at Lv. 14, the second Pokémon got nothing
  from a wild battle with the shared experience off and 7 (the lead's 14,
  halved) with it on (`playtest/challenge_test.py`).
- **Faster breeding** (patch 0043, `tools/hack/faster_breeding.py`): eggs
  hatch in half the steps (a quarter with a Flame Body or Magma Armor
  Pokémon in the party), and two Pokémon that can breed always have an egg
  at the Day Care's check every 256 steps, where the original game gave a
  20-70% chance. In the emulator a Ditto and a Magikarp left at the Day
  Care had an egg at step 249, and the Magikarp egg hatched after 1,013
  steps (at least 1,276 in the original game) (`playtest/breed_test.py`).
- **National Dex from the start.** The Pokédex has its National mode from
  the first moment, and Professor Oak rates the national count over the
  phone. What HeartGold unlocks along with the National Dex now waits until
  you become Champion instead, which is when the original game gives you
  the dex:
  - the Tuesday, Thursday and Saturday Bug-Catching Contests with Hoenn and
    Sinnoh bugs, their tougher contestants and the wider first-prize pool;
  - Hoenn Sound and Sinnoh Sound on the Pokégear radio;
  - Baoba's later Safari Zone phone calls;
  - the second Pokéathlon prize list and the Supreme Cup;
  - the Rock Smash rocks in Cliff Cave.
- **HMs without teaching them:** with the HM in your bag and the badge that
  allows it, the move works even if no Pokémon knows it.
  - Cut, Surf, Strength, Whirlpool, Rock Smash, Waterfall and Rock Climb
    work straight from the overworld: face the tree, rock or water and
    press A, as usual.
  - Fly and Flash (TM70) show up in the party menu on every Pokémon that
    could learn them, or on your first Pokémon if none can.
  - The game names a Pokémon as the one using the move: one that knows it
    if there is one, otherwise the first that could learn it, otherwise the
    first in the party.
  - Headbutt, Dig, Teleport and Sweet Scent still have to be known.
- **Trade evolutions without trading:**
  - Kadabra, Machoke, Graveler and Haunter evolve at Lv. 37.
  - Use the item on the Pokémon, the same way you use an evolution stone:

    | Item | Evolves |
    |---|---|
    | King's Rock | Poliwhirl → Politoed, Slowpoke → Slowking |
    | Metal Coat | Onix → Steelix, Scyther → Scizor |
    | Dragon Scale | Seadra → Kingdra |
    | Up-Grade | Porygon → Porygon2 |
    | Dubious Disc | Porygon2 → Porygon-Z |
    | Protector | Rhydon → Rhyperior |
    | Electirizer | Electabuzz → Electivire |
    | Magmarizer | Magmar → Magmortar |
    | Reaper Cloth | Dusclops → Dusknoir |
    | Deep Sea Tooth | Clamperl → Huntail |
    | Deep Sea Scale | Clamperl → Gorebyss |
    | Prism Scale | Feebas → Milotic (the Beauty method still works too) |

    The items keep their held effects.
- **Later evolutions of Johto-era Pokémon:**

  | Evolution | How |
  |---|---|
  | Scyther → Kleavor | Use a Black Augurite |
  | Ursaring → Ursaluna | Level up at night holding a Peat Block |
  | Primeape → Annihilape | Lv. 40 |
  | Stantler → Wyrdeer | Level up knowing Psyshield Bash (learned at Lv. 31) |
  | Girafarig → Farigiraf | Level up knowing Twin Beam (learned at Lv. 32) |
  | Dunsparce → Dudunsparce | Level up knowing Hyper Drill (learned at Lv. 32) |
  | Eevee → Sylveon | Level up knowing a Fairy-type move (Baby-Doll Eyes at Lv. 15) |

  Annihilape and Wyrdeer use different methods from the official games,
  where a move has to be used 20 times; hg-engine doesn't support that.
  Rage Fist isn't implemented in hg-engine, so Annihilape can't learn it.
- **Evolution item shop:** the Goldenrod Department Store 4F clerk sells
  every evolution item alongside the vitamins. The original ways of
  getting them are all still there.

  | When | Items | Price |
  |---|---|---|
  | From the start (Goldenrod, two badges) | Moon, Sun and Oval Stones, Deep Sea Tooth, Deep Sea Scale | ₽3,000 |
  | With four badges | Fire, Water, Thunder, Leaf and Ice Stones, King's Rock, Up-Grade, Prism Scale | ₽3,000 |
  | With six badges | Metal Coat, Dragon Scale, Dusk, Dawn and Shiny Stones | ₽3,000 |
  | With six badges | Black Augurite | ₽5,000 |
  | With seven badges | Peat Block, Protector, Electirizer, Magmarizer, Dubious Disc, Reaper Cloth, Razor Claw, Razor Fang | ₽5,000 |

  Each tier comes in at about the point where final evolutions of its kind
  come by level: with all of them on sale at Goldenrod, a team could have
  Steelix from Union Cave's Onix, Exeggutor, Starmie and Bill's Eevee as
  Vaporeon, Jolteon or Flareon before Whitney.

  The Ice Stone is there because hg-engine evolves Eevee into Glaceon with
  it; Leafeon uses the Leaf Stone, and Magneton and Nosepass the
  Thunder Stone.
- **Held items for money:** the Celadon Department Store 4F counter also
  sells seventeen held items from the original games. Leftovers, the three
  Choice items, Life Orb and Focus Sash cost ₽25,000 and the rest ₽10,000.
  Fifteen of them are also on Goldenrod 4F before the Champion, by badges
  (patch 0058, below).
- **Berries and PP restorers:** the Goldenrod Department Store 3F counter
  also sells Oran and the status berries from the start; Sitrus, Lum and
  Ether at 4 badges; the type-resist berries and Elixir at 6; Max Ether, Max
  Elixir and Max Revive at 8.
- **Catching up on levels:** from trainer battles alone a full team of six
  runs about 3 to 5 levels behind the bosses from Jasmine to the first
  Elite Four members, and far behind Red. The Goldenrod 3F counter sells the
  Lucky Egg (₽5,000) from four badges, and the Celadon 4F counter sells Rare
  Candies (₽3,000).
- **Hidden abilities:** some boss Pokémon have one, and nothing in the game
  gave the player any. The Celadon 4F counter sells the Ability Capsule
  (₽10,000) and the Ability Patch (₽25,000).
- **Training items** (patch 0042, `tools/hack/training_items.py`), all in
  the Goldenrod Department Store:
  - 3F: the six EV-lowering berries (Pomeg, Kelpsy, Qualot, Hondew, Grepa,
    Tamato) from the start, ₽500;
  - 4F: the six Power items, for training one stat's EVs, from four badges,
    ₽5,000; PP Up from four badges (₽9,800) and PP Max from eight
    (₽24,800) (patch 0046, `tools/hack/pp_shop.py`);
  - 5F: the 21 nature mints from four badges, ₽5,000 (the Pokémon's stats
    follow the mint's nature; hg-engine already supports them).
- **Stat tuner** (patch 0055, `tools/hack/ev_iv_tuner.py`): a man by the
  counter of every Pokémon Center, free from the first one on. Choose a
  Pokémon, then:
  - **Move EVs**: its six EVs are shown; take from one stat and give to
    another, 1, 4, 10 or 32 at a time or all at once. Its total never
    changes and no stat passes 252, so EVs earned anywhere can be put where
    they're wanted, point by point.
  - **Set IVs**: one stat or all six to 31 or 0, or up or down by 1 or 5.

  EVs are still earned in battle (and faster with the Power items); the
  tuner only takes away the grind of earning them in the right stats. It
  takes the place of the hyper trainer on Goldenrod 5F and the Bottle Caps
  (patch 0045), which are gone (patch 0057, `tools/hack/tuner_only.py`).
  Boss Pokémon have perfect IVs and, from Chuck on, full EV spreads; the
  tuner lets yours match them. He also (patches 0059 and 0060,
  `tools/hack/tuner_extras.py`, `tools/hack/tuner_natures.py`):
  - **Ability**: names its ability and the ones its species could have,
    hidden ones included, and changes it to any of them.
  - **Hidden Power**: says its type (the summary screen always shows
    Normal) and sets it to any type, by changing the fewest IVs by one
    point each, which keeps the move's power. TM10 Hidden Power is sold in
    the Violet City Mart, before Falkner.
  - **Nature**: says its nature and what it does, and sets any nature by
    asking which stat goes up (or none) and which goes down. It uses the
    mints' override, so gender, shininess and the ability stay put.
  - **Moves** (patches 0062 and 0063, `tools/hack/tuner_moves.py`,
    `tools/hack/tutor_money.py`): **Remember moves** opens the Move
    Reminder's screen, level-up and egg moves, so a reminder is in every
    Pokémon Center. **Teach moves** sells every tutor move the Pokémon can
    learn, the 52 the Battle Frontier's tutors taught for BP, for a quarter
    of the BP price in thousands (₽8,000 to ₽16,000), from the start. The
    Frontier's own three tutors take money too.

  All free and as often as you like. The Ability Capsule, Ability Patch and
  mints are still sold, but he does what they do.
- **Boss tools** (patch 0058, `tools/hack/boss_tools.py`): something to
  answer each boss, found or bought on the way.
  - Item balls hold a berry that halves one hit of the boss's type (or
    another answer) in place of a Potion, a status heal or a repel:

    | Boss | Where | Was | Now |
    |---|---|---|---|
    | Falkner | Route 30, Sprout Tower 3F | Potion | Coba Berry |
    | Falkner (Noctowl's Confusion) | Route 31 | Potion | Persim Berry |
    | Bugsy | Union Cave 1F | Potion | Tanga Berry |
    | Whitney (Miltank's Attract) | Goldenrod Dept. Store Basement | Burn Heal | Mental Herb |
    | Morty | Burned Tower 1F | Antidote | Kasib Berry |
    | Chuck | Olivine Lighthouse 3F | Ether | Chople Berry |
    | Jasmine | Olivine Lighthouse 5F | Super Repel | Babiri Berry |
    | Jasmine (Steelix's Earthquake) | Olivine Lighthouse Light Room | Super Potion | Shuca Berry |
    | Pryce | Route 43, Mt. Mortar 1F Entrance | Max Ether, Ether | Yache Berry |
    | Clair | Ice Path B2F, Route 44 | Full Heal, Ultra Ball | Haban Berry |
    | Bruno | Victory Road 1F | Full Heal | TM29 Psychic |

  - The Violet City Mart sells X Attack, X Defense, X Sp. Atk and X Speed.
  - Goldenrod 4F sells held items that were Celadon-only: Muscle Band and
    Wise Glasses from three badges; Scope Lens, Shell Bell, Light Clay,
    Black Sludge, White Herb and Power Herb from four; Leftovers and Focus
    Sash from five; Expert Belt from six; Life Orb and the Choice Band,
    Specs and Scarf from eight. Prices are as in Celadon.
- **Free Move Reminders** (patch 0041, `tools/hack/move_reminder.py`):
  Blackthorn City's Move Maniac no longer asks for a Heart Scale, and a
  second reminder, a woman in Cherrygrove City's Pokémon Center, does the
  same from the first town on. Both also teach egg moves (patch 0061,
  `tools/hack/egg_relearner.py`): after the level-up moves they list every
  move the Pokémon could have known from an Egg, its own and its line's
  first stage's, so a team can be built without breeding.
- **Poké Marts stock up a badge sooner:** Great Ball, Revive and Super
  Repel at 2 badges; Hyper Potion, Ultra Ball, Full Heal and Max Repel at 4;
  Max Potion at 6. Full Restore stays at 8.
- **Prices:** the game has one price per item, so the items above also sell
  for half their new price. Lists and prices are in
  [guide/ITEMS.md](guide/ITEMS.md).

The tutorial skip, the Running Shoes and the Fast text default have been
checked in the emulator. So have the HM changes: Fly and Flash in the party
menu, Fly opening the map, and Fly being refused without the badge; and
Rock Smash, Cut, Strength, Surf, Whirlpool, Waterfall and Rock Climb each
used from the bag by a party that knows only Tackle, and each refused one
badge short of the one it needs or without the HM
(`playtest/hm_test.py`). The other
switches build cleanly but haven't been played through. The National Dex
change was checked by disassembling the built ROM, and two of its checks
in play: Cliff Cave's rocks are moved aside before the Champion and back
after, and the Bug-Catching Contest's own check, run on entering it, says
no before and yes after; the Pokéathlon Dome's prize clerk's two checks
(which prize list she shows and which she sells) do the same, and the
Friendship Room's first-visit scene shows the Supreme Cup's receptionist
only after the Champion (`playtest/champion_test.py`). The Hoenn and Sinnoh
Sound radio shows wait too: the Pokégear radio's Pokémon Music preset runs
the check and gets no before the Champion and yes after (the test registers
the Radio Card in the save in memory). Baoba's calls use the same check but
haven't been tried in play. In play, a King's Rock used on a Slowpoke evolved it into
Slowking and a Rare Candy took a Lv. 36 Kadabra to 37 and Alakazam
(`playtest/qol_test.py`, which also tries both reminders and a mint). The
stat tuner was played in the emulator (`playtest/tuner_test.py`): EVs moved,
the 252 cap, IVs set, an ability changed, Hidden Power set to a type and
read back, natures set (Modest, Jolly, then none) with the stats checked
against the formula, and talking to him in all 24 centers. The shop's stock list and badge check are in the built
ROM, and the overworld playtester has since bought every item on the shop's
list with no badges and with all of them.

## Difficulty

The levels, IVs, AI and every boss team are in.

- **Level curve.** Trainers and wild Pokémon in Johto are unchanged up to
  Lv. 8, then rise to 1.15× by Lv. 18. Each boss's highest level:

  | Boss | Original | Now | Boss | Original | Now |
  |---|---|---|---|---|---|
  | Falkner | 13 | 14 | Pryce | 34 | 39 |
  | Bugsy | 17 | 19 | Clair | 41 | 47 |
  | Whitney | 19 | 22 | Elite Four | 42–47 | 48–54 |
  | Morty | 25 | 29 | Lance | 50 | 58 |
  | Chuck | 31 | 36 | Blue | 60 | 78 |
  | Jasmine | 35 | 40 | Red | 88 | 95 |

  With their hand-built teams (below) Whitney, Chuck, Jasmine and Pryce
  sit at 24, 34, 38 and 42, so the gyms rise in the intended order.
- **Wild Pokémon on the main path** sit a little under the next boss: the
  grass and caves on the way to each Johto boss are at 75-85% of his average
  (55-80% before Falkner, so Route 30 is Lv. 7-9), and Routes 26 and 27,
  Tohjo Falls and Victory Road at Lv. 45-50. A team that falls behind can
  catch up in about 60 wild battles or fewer before any boss
  ([playtest/LEVEL_CURVE.md](playtest/LEVEL_CURVE.md)). Side areas a player
  passes on the way are in line with the route beside them: the Ruins of
  Alph's chambers at Lv. 14, the Bell Tower and Whirl Islands at 34-38, Route
  45 and Dark Cave's Route 45 side at 37-42. Pokémon met surfing follow the
  same bands, from where a player can first surf (Morty gives Surf, so the
  water before him is in Chuck's band, Lv. 26-31). Routes 47 and 48 and Cliff
  Cave, which open off Cianwood, follow Chuck too. The Good Rod (had after
  Surf) meets each water's surfing levels, Rock Smash follows Morty by the
  Ruins of Alph and Dark Cave and Chuck in Cianwood, and Headbutt trees
  follow Whitney up to Ilex Forest, where Headbutt is had, and the walking
  band of their area after it. The Super Rod, a post-game item, meets Lv.
  62 Pokémon in Johto as in Kanto. Route 29, the Old Rod (Lv. 10) and Cliff
  Cave's Rock Smash rocks (there only once the Champion is beaten) keep
  their levels.
- **Boss teams.** Every boss from Falkner to Red has a new team: the Johto
  and Kanto Gym Leaders, your rival, the Team Rocket executives, the Kimono
  Girls, both Elite Four rounds, Lance, Blue, Red and the Gym Leader
  rematches. The full teams, with items and moves, are in
  [guide/BOSSES.md](guide/BOSSES.md) (spoilers).
  - Johto Pokémon come first, the ace included; Kanto Pokémon fill in
    where Johto has nothing for the theme, and Hoenn or Sinnoh ones only
    round a team out (Morty's Duskull and Drifblim, Jasmine's Mawile,
    Clair's Altaria, Gabite and Flygon).
  - Teams grow: Falkner 3, Bugsy 4, Whitney 4, Morty 5, Chuck 5, then six
    for Jasmine, Pryce, Clair, each of the Elite Four and Lance.
  - Every boss Pokémon holds an item and has a chosen moveset. Every move
    is one that Pokémon can learn at its level (level-up, a TM or HM in the
    game, and from Morty on Gen 4 egg and tutor moves), except Whitney's
    Miltank keeping Milk Drink.
  - From Chuck on, boss Pokémon have natures and full EV spreads.

  | Boss | Ace | Team |
  |---|---|---|
  | Falkner | Noctowl 14 | Natu, Murkrow |
  | Bugsy | Scyther 19 | Spinarak, Pineco, Yanma |
  | Whitney | Miltank 24 | Furret, Dunsparce, Stantler |
  | Morty | Mismagius 29 | Duskull, Haunter, Drifblim, Gengar |
  | Chuck | Heracross 34 | Primeape, Hitmontop, Machoke, Poliwrath |
  | Jasmine | Steelix 38 | Mawile, Magneton, Forretress, Skarmory, Scizor |
  | Pryce | Mamoswine 42 | Delibird, Sneasel, Jynx, Dewgong, Lapras |
  | Clair | Kingdra 47 | Dragonair, Altaria, Gabite, Gyarados, Flygon |
  | Will | Xatu 51 | Farigiraf, Wobbuffet, Slowking, Exeggutor, Espeon |
  | Koga | Crobat 52 | Ariados, Qwilfish, Forretress, Weezing, Muk |
  | Bruno | Machamp 53 | Hitmontop, Hitmonlee, Hitmonchan, Steelix, Annihilape |
  | Karen | Houndoom 55 | Honchkrow, Weavile, Gengar, Umbreon, Tyranitar |
  | Lance | Dragonite 58 | Gyarados, Aerodactyl, Charizard, Kingdra, Dragonite |
- **Your rival** uses only Johto Pokémon: Sneasel, the Zubat line, the
  Mareep line, Misdreavus, the Larvitar line (from the Goldenrod Tunnel
  on) and his starter. They grow with him: Crobat, Weavile, Ampharos and
  Mismagius by Victory Road, Tyranitar in the post-game.
- **Post-game bosses** (each highest level):

  | Boss | Lv. | Boss | Lv. |
  |---|---|---|---|
  | Lt. Surge | 64 | Blue | 76 |
  | Sabrina, Erika | 66 | Rival at the Indigo Plateau | 76 |
  | Janine, Misty | 68 | Johto leader rematches | 78–82 |
  | Brock | 70 | Kanto leader rematches | 82–83 |
  | Blaine | 72 | Elite Four, second round | 80–84 |
  | Rival at Mt. Moon | 66 | Blue's rematch, Lance's second round | 86, 88 |
  | | | Red | 95 |

  The Kanto leaders keep their Kanto signatures with Johto Pokémon added
  (Sudowoodo, Politoed, Lanturn, Ampharos, Sunflora, Qwilfish, Espeon,
  Magcargo, Houndoom). The rematch teams use anything that fits the
  leader's type, Hoenn and Sinnoh Pokémon included. Red keeps his team.
- **Other Kanto trainers** are 1.3× their original levels.
- **Kanto wild Pokémon** are post-game strength instead of starting again
  at Lv. 2. The areas keep their original order:

  | Area | Original | Now |
  |---|---|---|
  | Route 1, Viridian Forest | 2–7 | 46–48 |
  | Mt. Moon, Routes 3–4 | 5–12 | 47–50 |
  | Routes 5–11, Diglett's Cave | 12–29 | 50–57 |
  | Routes 13–18 | 22–32 | 54–58 |
  | Seafoam Islands | 26–40 | 56–62 |
  | Cerulean Cave | 37–49 | 61–66 |
  | Route 28, Mt. Silver | 15–51 | 62–70 |

  Surfing, Rock Smash, fishing and Headbutt trees in Kanto follow the same
  scale. A wild
  Pokémon that is past a level-up evolution appears evolved (Pidgeot and
  Raticate on Route 1, not a Lv. 46 Pidgey). Stone, held-item and
  friendship evolutions are left as they were, and Larvitar's line stops
  at Pupitar, so there is no wild Tyranitar.
- The Safari Zone is unchanged. Routes 26 and 27 count as Johto here, as
  they do for the other wild levels.
- **IVs:** every trainer Pokémon has at least about 18 in each stat; Gym
  Leaders, the Elite Four, the Champion, your rival, Red and the Rocket
  bosses have 31.
- **AI:** every trainer uses the smartest move-choice settings.
- **Late-game trainers' Pokémon are evolved:** an ordinary trainer's
  Pokémon of Lv. 50 or more evolves if it is 5 or more levels past a
  level-up evolution, and takes stone, item and friendship evolutions from
  the first three generations; at Lv. 75 or more it takes any evolution.
  148 Pokémon of 108 trainers changed (no more Lv. 78 Metapod). Trainers
  below Lv. 50 keep their unevolved Pokémon, as in the original.
- **Wild held items:** thirteen wild Pokémon no longer hold an item from a
  later game (Air Balloon, Absorb Bulb and the like).

Every boss has been fought in the emulator by the battle playtester; see
[playtest](playtest/README.md) for how the fights ranked. The built trainer
data was also decoded to confirm the teams, items, abilities, natures and
EVs were written as specified.

## Pokémon availability

Every non-legendary Pokémon family can be obtained in Johto, before the
Elite Four, without the Safari Zone, the post-game radio or trading. The
weak ones turn up early and the strongest late. Nothing that was already in
an area was removed; the new Pokémon take slots that repeated a species.

| When | Area | Added |
|---|---|---|
| Before badge 2 | Route 29 | Zigzagoon, Bidoof |
| | Routes 30–31 | Ledyba (morning), Weedle, Kricketot (night), Pachirisu |
| | Route 46, Dark Cave (Route 31 side) | Spinda, Sableye |
| | Sprout Tower | Chingling |
| | Route 32 | Poochyena, Wingull, Ekans, Surskit, Azurill |
| | Union Cave | Mawile, Cubone, Barboach (Old Rod) |
| | Route 33 | Nincada, Meditite |
| | Ilex Forest | Kecleon, Pikachu, Budew, Seedot, Shroomish, Illumise and Volbeat (night) |
| Badges 2–4 | Route 34 | Skitty, Glameow, Shellos, Jigglypuff, Ralts, Corphish (Old Rod) |
| | Route 35, National Park | Stunky, Gulpin, Chatot, Lotad, Buneary, Carnivine |
| | Routes 36–38 | Vulpix, Shinx, Electrike, Ponyta, Voltorb, Bonsly, Plusle, Minun, Houndour (night), Cyndaquil |
| | Burned Tower | Shuppet, Drifloon, Murkrow (night), Slugma, Duskull, Torkoal, Rotom |
| Badges 4–6 | Routes 38–39 | Meowth, Spoink, Zangoose, Kangaskhan, Chikorita, Totodile |
| | Routes 40–41, Cianwood, Whirl Islands | Wailmer, Carvanha (surfing); Finneon, Clamperl, Luvdisc, Relicanth (Good Rod) |
| | Ruins of Alph (outer area), Cliff Cave | Baltoy, Bronzor, Lunatone, Solrock, Nosepass |
| | Routes 47–48 | Skorupi, Trapinch, Tropius, Cacnea |
| Badges 6–7 | Route 42, Mt. Mortar | Numel, Seviper, Bulbasaur, Buizel (surfing), Makuhita, Whismur, Clefairy, Rhyhorn, Croagunk, Grimer, Aron |
| | Route 43, Lake of Rage | Castform, Mime Jr., Charmander, Porygon, Feebas (Good Rod) |
| Badges 7–8 | Route 44 | Elekid, Squirtle, Munchlax, Chansey |
| | Ice Path | Delibird, Snorunt, Snover, Sneasel, Spheal |
| | Route 45, Dark Cave (Blackthorn side) | Skarmory, Absol, Hippopotas, Swablu, Treecko, Torchic, Bagon, Teddiursa, Gible, Beldum |
| | Mt. Mortar (above the waterfall), Tohjo Falls | Riolu, Larvitar, Mudkip |
| | Bell Tower | Spiritomb |
| Before the Elite Four | Routes 26–27, Victory Road | Turtwig, Chimchar, Piplup, Metang |

The starters, Kangaskhan, Munchlax, Trapinch, Riolu, Larvitar and Beldum
are 4% encounters (Victory Road's Beldum appears as Metang, at the League's
levels; Voltorb on Route 37 is 1% at night, and 10% on Route 38 at any time, since patch 0040); Rotom, Porygon, Chansey, Bagon, Gible, Spiritomb,
Skorupi and Absol are 1%. The rest are 4–10%. Eevee, Togepi, Tyrogue, Lapras and Sudowoodo are where
HeartGold already had them. Scyther (5%) and Pinsir (4%), which HeartGold had only in the Bug-Catching
Contest, are in the National Park's own grass at any time since patch 0047 (`tools/hack/park_bugs.py`).

- **Fossils:** a scientist in the Ruins of Alph Research Center revives
  fossils, the same way the Pewter Museum does (hand one over, leave, come
  back). Smashing rocks at the Ruins of Alph can turn up the Helix and Dome
  Fossils and the Old Amber; in Cliff Cave, the Claw, Root, Skull and Armor
  Fossils.
- **The Safari Zone isn't needed for anything.** It is unchanged, but every
  one of the 154 species in its tables is wild elsewhere (Farfetch'd on Routes
  38, 39, 47 and 48 among them; Azurill, Seedot, Shroomish, Ponyta, Voltorb,
  Rhyhorn and Beldum since patch 0038, which put the seven that could only be
  bred into the table above). It has no item balls of its own, and the Safari
  Mart sells what Vermilion's does. A player can skip it.
- **Nor is the Bug-Catching Contest.** Every Pokémon in its tables is wild
  elsewhere (Scyther and Pinsir in the National Park since patch 0047), and
  its prizes (the evolution stones, the Everstone, berries) are sold or found
  elsewhere.
- **Nor the Game Corners.** Their prize Pokémon are all wild or given
  elsewhere, and their coin-only TMs and held items are sold for money since
  patch 0049 (`tools/hack/corner_items.py`): Swords Dance, Double Team and
  Endure (₽10,000) and Substitute (₽20,000) from four badges; Gyro Ball
  (₽20,000), Thunderbolt, Flamethrower and Ice Beam (₽30,000) from six; Giga
  Impact (₽30,000) from eight, all on Goldenrod 5F; and the Silk Scarf, Wide
  Lens, Zoom Lens and Metronome on Goldenrod 4F from four badges (₽10,000).
  (Thunderbolt, Flamethrower and Ice Beam otherwise lie only in post-game
  places.)
- **Nor the Pokéwalker or the Battle Frontier.** Every one of the Pokéwalker's
  118 species has a source in the game, and so do almost all of its items;
  the useful ones it alone gave, and the nine TMs only the Frontier's BP
  bought, are sold for money since patch 0048 (`tools/hack/gap_items.py`):
  - Goldenrod 5F: Toxic, Thunder Wave and Will-O-Wisp (₽10,000), Brick
    Break, Bulk Up and Calm Mind (₽20,000) from four badges; Energy Ball and
    X-Scissor (₽20,000) and Stone Edge (₽30,000) from six;
  - Goldenrod 3F: the Liechi, Ganlon, Salac, Petaya and Apicot Berries from
    six badges, ₽2,000;
  - Goldenrod 2F: Dive, Luxury, Repeat and Timer Balls from two badges,
    ₽1,000;
  - Celadon 4F: the Damp, Heat, Icy and Smooth Rocks, ₽10,000;
  - every Pokémon Center: the Frontier's 52 tutor moves, from the stat
    tuner's Teach moves since patch 0063 (`tools/hack/tutor_money.py`),
    ₽8,000 to ₽16,000.

  The Pokéwalker's course table was read from the game (overlay 112), the
  Frontier's prizes from its exchange script, and each item checked against
  the shops, the field, the gifts and what wild Pokémon hold.
- **The Pokéathlon isn't needed for anything either.** It is unchanged, but
  its prize exchange's goods are all to be had elsewhere: the evolution
  stones, King's Rock, Metal Coat and Dragon Scale on Goldenrod 4F; PP Up
  there too since patch 0046 (the exchange was the only repeatable source of
  it); Rare Candies in the field and on Celadon 4F; Full Restores in the Poké
  Marts; Moomoo Milk at the farm; Apricorns on the trees; and Nuggets, worth
  only money. Its Heart Scales were only ever for the Move Maniac, who no
  longer asks for one. What is left (the Data Cards, the medals, the Supreme
  Cup) changes nothing in play. A player can skip it.
- One Shiny Stone can still be picked up early in the National Park.

The fossil reviver was played through in the emulator (Old Amber to
Aerodactyl). The wild placements were checked against the data, not by
finding each Pokémon in play.

## Legendary Pokémon

Every legendary and mythical Pokémon up to Arceus can be caught, with no
trading and no events. The ones HeartGold already had stay where they
were, at levels that fit the hack's curve. The missing ones stand in the
overworld like Articuno or Mewtwo: talk to one to fight it. If you catch it,
it is gone for good. If it faints or you run, it is back the next time you
enter the area.

Already in the game:

| Pokémon | Where | Level |
|---|---|---|
| Red Gyarados | Lake of Rage | 34 (was 30) |
| Raikou, Entei | Burned Tower B1F, waiting where they slept once the scene has woken them (they roamed Johto; patch 0050) | 46 (was 40) |
| Ho-Oh | Bell Tower | 52 (was 45) |
| Suicune | Route 25 | 60 (was 40) |
| Latias | Roaming Kanto | 60 (was 35) |
| Articuno, Zapdos, Moltres | Seafoam Islands, Route 10, Mt. Silver | 65 (was 50) |
| Lugia | Whirl Islands | 70 |
| Kyogre | Embedded Tower | 70 (was 50) |
| Rayquaza | Embedded Tower, once you own Groudon and Kyogre | 75 (was 50) |
| Mewtwo | Cerulean Cave | 80 (was 70) |

Sudowoodo and the Union Cave Lapras are level 22, and the two Snorlax
level 65.

Added:

| When | Pokémon | Where | Level |
|---|---|---|---|
| After the Champion | Latios | Roams Kanto; Steven releases it with Latias | 60 |
| | Regirock, Regice, Registeel | Ruins of Alph, in the item rooms behind three of the puzzle chambers (north-east, south-east, north-west) | 60 |
| | Regigigas | Ruins of Alph, the item room behind the south-west chamber, with the three Regis in your party | 75 |
| | Uxie | Union Cave B2F, on the water | 60 |
| | Mesprit | Lake of Rage, on the water | 60 |
| | Azelf | Dragon's Den, on the water | 60 |
| | Heatran | Cinnabar Island | 65 |
| | Cresselia | Mt. Moon Square, at the pond | 65 |
| | Celebi | Ilex Forest, beside the shrine | 65 |
| | Shaymin | National Park, below the fountain | 65 |
| | Manaphy | Whirl Islands B2F, on the water | 65 |
| 16 badges | Groudon | Embedded Tower, in Kyogre's room once Kyogre is caught | 70 |
| | Dialga, Palkia, Giratina | Ruins of Alph, the underground hall | 75 |
| After Red | Arceus | Ruins of Alph, the underground hall | 80 |
| | Mew | Mt. Silver summit | 80 |
| | Jirachi | Route 25, at the cape | 80 |
| | Deoxys | Route 3 | 80 |
| | Darkrai | Dark Cave (Route 45 side) | 80 |

"16 badges" means after Professor Oak has seen all sixteen. Phione comes
from breeding Manaphy.

An old man in the Ruins of Alph Research Center collects rumors of these
Pokémon. He says nothing useful before the Champion, and then tells where
each group is as you reach it: after the Champion, with sixteen badges, and
after Red.

The overworld playtester has gone to all of them at their real places: each
is absent until its condition is met and then starts the right battle at the
right level. Catching, running away and coming back were tested by hand on a
test build.

## Design rules

- **Pokémon:** the original 493, plus later-generation evolutions and
  pre-evolutions of those (Sylveon, for example). No other later-generation
  Pokémon.
- **Fairy type:** on.
- **No Mega Evolution or Primal Reversion.**

## Plan

The FireRed recipe, and where each part comes from here:

| Part | Source |
|---|---|
| Physical/special split, abilities, natures | Already in HeartGold |
| Fairy type, hidden abilities, later moves, abilities and Pokémon | hg-engine |
| Reusable TMs, forgettable HMs, modern Exp. formula, EV/IV viewer | Done: hg-engine config switches |
| National Dex from the start, with its unlocks moved to a Champion check | Done |
| Set mode, level cap and no-items rules as player options | Done: `tools/hack/challenge_rules.py`; Set mode is the game's own Battle Style option |
| Trainer levels, IVs and AI | Done: `tools/hack/difficulty.py` |
| Johto and League boss teams | Done: `tools/hack/boss_teams.py` |
| Kanto leaders, Blue, Red, second Elite Four round and rematch teams | Done: `tools/hack/boss_teams.py` |
| Johto wild levels | Done: `tools/hack/wild_levels.py`, `tools/hack/johto_wild.py`, `tools/hack/side_wild.py`, `tools/hack/surf_wild.py`, `tools/hack/cianwood_wild.py`, `tools/hack/extra_wild.py`, `tools/hack/super_rod.py`, `tools/hack/league_wild.py` |
| Kanto wild levels | Done: `tools/hack/kanto_wild.py`, `tools/hack/kanto_headbutt.py` |
| Every non-legendary Pokémon obtainable in Johto | Done: `tools/hack/encounters.py`, `tools/hack/fossil_reviver.py` |
| Legendary encounters | Done: `tools/hack/legendaries.py` |
| Trade evolutions without trading | Done: `tools/hack/trade_evos.py` |
| Evolution item shop | Done |
| Field HMs without teaching them | Done |
| Held-item shop, berry and consumables stand, earlier mart stock | Done: `tools/hack/shops.py` |
| Training items: mints, EV-lowering berries, Power items | Done: `tools/hack/training_items.py` |
| Stat tuner (EVs, IVs, abilities, Hidden Power, natures) in every Pokémon Center | Done: `tools/hack/ev_iv_tuner.py`, `tools/hack/tuner_only.py`, `tools/hack/tuner_extras.py`, `tools/hack/tuner_natures.py` |
| A found or bought answer before each boss | Done: `tools/hack/boss_tools.py` |
| Faster breeding | Done: `tools/hack/faster_breeding.py` |
| Raikou and Entei don't roam | Done: `tools/hack/beasts_stay.py` |
| Safari Zone, Pokéathlon, Bug-Catching Contest, Game Corners, Pokéwalker and Battle Frontier not needed for anything | Done: their Pokémon and goods are elsewhere; `tools/hack/pp_shop.py`, `tools/hack/park_bugs.py`, `tools/hack/gap_items.py`, `tools/hack/corner_items.py`, `tools/hack/tutor_money.py` |
| Party-wide Exp. Share as a player option | Done: `tools/hack/party_exp_share.py` |
| Free Move Reminders, one from the first town | Done: `tools/hack/move_reminder.py` |
| Spoiler guide generated from the data | Done: `tools/spoiler_guide.py` writes [guide/](guide/README.md), and `tools/boss_guide.py` its boss teams page |
| Unattended playtester | Done: battle tester and overworld tester, see [playtest](playtest/README.md). No story playthrough bot. |

## Building from source

The hack is hg-engine at commit `dbb3213` plus the git patches in
`source-patches/`. You need your own US HeartGold ROM
(game code `IPKE`, SHA-1 `4fcded0e2713dc03929845de631d0932ea2b5a37`).
The ROM is never stored in this repository.

Install the build requirements (Ubuntu), plus
[rustup](https://rustup.rs/) for one of hg-engine's helper tools:

```bash
sudo apt-get install build-essential cmake git python3-venv pkg-config libpng-dev gcc-arm-none-eabi libnewlib-arm-none-eabi
```

Then build:

```bash
tools/build.sh /path/to/heartgold-usa.nds
```

The first build takes several minutes. It clones hg-engine into `build/`,
applies the patches and writes `build/hg-engine/test.nds`.

The release patch is made from such a build, in a fresh work directory, with
`tools/make_patch.sh`. v1.17 was built this way from all sixty-three patches.

To confirm the result boots, without opening an emulator window:

```bash
pip install py-desmume
```

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python tools/boot_check.py build/hg-engine/test.nds boot-shots
```
