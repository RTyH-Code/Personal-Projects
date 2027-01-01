# FireRed QoL + Hard

> **Spoiler guide:** every encounter table, item, trainer team and gift Pokémon is listed in [guide/](guide/README.md), plus a full [Pokédex](guide/POKEDEX.md) for all 386 Pokémon, a [type chart and move list](guide/TYPES.md), the [Trainer Tower teams](guide/TOWER.md) and the [VS Seeker rematch teams](guide/REMATCHES.md).

A quality-of-life, modernization and difficulty hack built on the pret/pokefirered decompilation.

> **Balance:** how hard each boss is for a strong team, measured over 100 simulated Nuzlocke runs, and what each release changed, is in [tools/balance/BALANCE.md](tools/balance/BALANCE.md).

## What's new (releases 10–53)
Coming back after a while? Here's the short version. Every detail is in
[CHANGELOG.md](CHANGELOG.md), and the full feature list follows below.

- **Options and challenge rules:**
  - A NORMAL difficulty for players who don't tune their teams: bosses keep
    their teams but lose their EVs and chosen natures, and have lower IVs.
    Pick it at the start or switch any time in Viridian City (44). Since
    47 it caps every trainer's IVs, not just the bosses', and since 52 it
    eases the Trainer Tower too (NORMAL builds and a heal after each floor).
  - Modern Exp. formula (release 10).
  - A FAST battle speed option (12).
  - A Nuzlocke tracker in the Start menu (12).
  - An optional party-wide Exp. Share (13).
  - Nuzlocke-friendly exhibition battles in the Trainer Tower (18).
  - "No items in battle" covers trainers too: no Full Restores or Hyper
    Potions from bosses (31).
- **Team tuner (25, 27, 29):** a scientist beside the nurse in every Pokémon
  Center, free from the start: nature, ability, IVs and EVs, Hidden Power's
  type, moves (level-up and egg moves), and your PC boxes. Release 29 fixes
  a crash when picking a hidden ability. From release 33 it also teaches
  every tutor move, FireRed's and the modern tutor's, by badge tier.
- **Main game:**
  - Double Exp. and an even level curve: a team that doesn't grind stays
    within about 3 levels of each boss, and the League sits closer to
    Giovanni (Champion's ace Lv. 64, the League's level cap) (32).
  - Rebuilt boss teams, the HeartGold QoL+Hard way: teams that grow, a held
    item on every Pokémon, only moves it can learn at its level. Brock,
    Misty, Lt. Surge and the rival's first three battles (33); Erika, Koga,
    Sabrina, Giovanni and the mid-game rivals, with natures, EVs and chosen
    abilities from Koga on (34); Blaine, Giovanni and the rival before the
    League, six Pokémon each (35); the Elite Four and the Champion, six
    each, only the ace setting up (36), with a harder Agatha and Bruno (37);
    and the round 2 League after the Sevii Islands, rebuilt the same way (38),
    with fewer Stone Edges on round 2 Bruno's team (42). The Silph Co.
    rival's backup Pokémon are 3 levels lower, so he and Sabrina are no
    longer two boss fights back to back (43). Brock's Onix has Rock Throw,
    not Rock Tomb, so a team that hasn't grinded has a fairer shot (45).
  - Answers placed before the first bosses: 3 Cheri Berries in Viridian
    Forest against early paralysis, and a Machop from an old man in Pewter
    City for Brock (39).
  - Mewtwo won't battle until you've beaten the round 2 Champion: on its
    own it made round 2 a walkover (40).
  - Clearer texts: the Indigo Plateau coach points you to the team tuner
    before you're Champion, and the level cap offer says the League's cap
    is the Champion's (41).
  - Purposeful movesets for every rival, Giovanni, the Gym Leaders (Brock
    aside) and the Elite Four, each with an answer to its team's counter
    (30).
  - The Safari Zone is an ordinary area: free, no step limit, normal
    battles and your own Poké Balls (26).
  - Game Corner prizes for money; friendship three times as fast; faster
    breeding and hatching (27).
  - Unown letters evenly split in each Tanoby chamber (28).
  - Victory Road VS Seeker rematches (11).
  - A VS Seeker that needs no recharge, so rematches are the quickest way
    to train (48).
  - One double battle per gym from Misty on (13).
  - Wild levels raised to match the trainers (10, 14).
  - Rematches that catch up to the next Gym Leader, and a Lucky Egg from
    Koga (14).
  - A berry and herb stand at the Celadon Department Store, plus PP
    restorers and Max Revive on 5F (15).
- **Bug fixes:**
  - Backing out of BILL's PC again and again in one visit no longer runs
    out of window memory and freezes the game (49).
  - Beating Naomi's or Dawson's Victory Road rematch no longer makes a road
    Snorlax you haven't caught vanish for good (53).
- **Post-game:**
  - No one-time Pokémon lost for good: Mewtwo and the legendary birds come
    back after a knockout, and a road Snorlax naps beside the road (50).
  - Harder Sevii Islands 4–7 and post-game rematches (16).
  - Late-game trainer Pokémon that are properly evolved (20–22).
  - A held-item shop in the Trainer Tower lobby (16).
- **Trainer Tower:**
  - Competitive teams (13).
  - A Lv. 50 rule and a prize on every clear (17); a hurt Pokémon keeps
    its share of HP under the rule (51).
  - A record-time bonus and a treasure trader (18, 19).
- **Removed in 31:** the post-game Lv. 100 peak trainers (Gym Leader
  rematches and Elite Four round 3) and their rewards, while the base game
  is rebalanced.
- **Spoiler guide:**
  - A where-to-start page with a Nuzlocke planning table (23).
  - Trainer Tower teams with type summaries and suggested counters
    (13, 21, 22).
  - VS Seeker rematch teams (16).
  - Shop stock by progress (15).
  - What NORMAL difficulty changes about every boss team (46).

## Quality of life
- Running Shoes work from the start (hold B).
- **Backing out of BILL's PC can't hang the game** (since Release 49). The
  original never freed the storage menu's window when you pressed B there, so
  backing out about 15–20 times in one visit ran out of windows and froze the
  game on "Which PC should be accessed?". A playtest bot found it.
- **The VS Seeker needs no recharge** (since Release 48): use it again right
  away. It was 100 steps after every use. Trainers who answer still wait for
  100 steps. Rematches are now the quickest way to train: from the Cinnabar
  Mansion with eight badges, a playtest bot gained about four times the levels
  on Route 21's rematches that it did before.
- **The Safari Zone is an ordinary area:** entry is free, there's no step
  limit and no Safari Balls. Its Pokémon are battled and caught like any
  other wild Pokémon, with your own Pokémon and Poké Balls. Its 12
  Pokémon found nowhere else in the wild (Chansey, Kangaskhan, Tauros,
  Scyther, Pinsir, Dratini, Dragonair, Rhyhorn, Nidorina, Nidorino,
  Girafarig and Corphish) and its items are unchanged.
- **The Celadon Game Corner's prizes cost money,** not coins, and no Coin
  Case is needed: 5 times their old coin price. Abra ₽900, Clefairy ₽2,500,
  Dratini ₽14,000, Scyther ₽27,500, Porygon ₽50,000; the TMs ₽17,500–22,500;
  Smoke Ball ₽4,000, Miracle Seed, Charcoal and Mystic Water ₽5,000, Yellow
  Flute ₽8,000. The slot machines still work, for fun.
- **Friendship grows three times as fast:** every gain is tripled (a level-up
  gives +15 instead of +5 at first), and the walking gain comes every 128
  steps instead of half the time. Losses are unchanged. Friendship
  evolutions (Golbat, Chansey, Pichu, Cleffa, Igglybuff, Togepi and
  Azurill) come much sooner.
- **Unown letters are evened out:** each Tanoby chamber keeps its letters,
  but every letter in it is equally likely. The original tied letters to
  grass slots, so ? and ! were 1% finds. Now:

  | Chamber | Letters (each equally likely) |
  |---|---|
  | Monean | A, ? |
  | Liptoo | C, D, H, U, O |
  | Weepth | N, S, I, E |
  | Dilford | P, L, J, R, Q |
  | Scufib | Y, T, G, F, K |
  | Rixy | V, W, X, M, B |
  | Viapois | Z, ! |

- **Faster breeding:** two Pokémon that can breed always have an egg after
  256 steps (it was a 20–70% chance each time), and eggs hatch in about
  half the steps.
- New games default to Fast text and the "Set" battle style.
- TMs are reusable, like in later generations. They can't be sold or tossed.
- HM moves can be forgotten at any time.
- **HMs without teaching them:** with the HM in your bag and the badge that
  allows it, Cut, Surf, Strength, Rock Smash and Waterfall work straight from
  the overworld, even if no Pokémon knows the move. Fly and Flash show up in
  the party menu on a Pokémon that could learn them (or your first Pokémon if
  none can).
- Trade evolutions without trading:
  - Kadabra, Machoke, Graveler and Haunter evolve at Lv. 37.
  - Use King's Rock on Poliwhirl or Slowpoke, Metal Coat on Onix or Scyther,
    Dragon Scale on Seadra, Up-Grade on Porygon, and Deep Sea Tooth or
    Deep Sea Scale on Clamperl, the same way you use an evolution stone.
- Evolutions FireRed can't trigger (it has no clock and no Pokéblocks):
  - Use a Sun Stone on Eevee for Espeon, or a Moon Stone for Umbreon.
  - Use a Deep Sea Scale on Feebas for Milotic.
- Fossils:
  - At Mt. Moon you can take both the Helix and the Dome Fossil.
  - A Root Fossil and a Claw Fossil are in Sevault Canyon (Seven Island).
  - The Cinnabar Lab revives every fossil you bring: Omanyte, Kabuto,
    Aerodactyl, Lileep and Anorith. Lileep and Anorith can also turn up
    by smashing rocks in Sevault Canyon.
- Celadon Department Store 4F sells every evolution item: all stones,
  including the Moon and Sun Stones, plus the trade items above.
- **Berry stand:** a clerk at the Celadon Department Store 2F counter sells
  berries, since FireRed has no berry growing. The stock grows as you
  progress:

  | When | Berries | Price |
  |---|---|---|
  | From the start | Cheri, Chesto, Pecha, Rawst, Aspear, Persim | ₽200 |
  | | Oran | ₽100 |
  | | Leppa | ₽400 |
  | After Erika | Sitrus | ₽1,200 |
  | | Lum | ₽1,500 |
  | | Figy, Wiki, Mago, Aguav, Iapapa | ₽600 |
  | After you become Champion | Liechi, Ganlon, Salac, Petaya, Apicot | ₽3,000 |
  | | Lansat, Starf | ₽5,000 |
  | | The EV-lowering berries (Pomeg, Kelpsy, Qualot, Hondew, Grepa, Tamato) | ₽300 |

  The stand also sells herbs:
  - **From the start:** Energy Powder and Heal Powder.
  - **After Erika:** Energy Root, Revival Herb, White Herb and Mental Herb
    (the two held herbs are ₽2,000 each).
- **More battle consumables:** the X-item clerk on Celadon Department Store 5F
  adds Ether and Elixir after Erika, and Max Ether, Max Elixir and Max Revive
  after you become Champion. In the original game you could only find these.
- Pokémon from Johto and Hoenn can evolve before you have the National Dex.
- Stone evolutions keep learning moves by level-up. Modern games only give
  them level-1 moves, so the 18 affected Pokémon now learn their
  pre-evolution's later moves a few levels later instead, e.g. Ninetales
  learns Flamethrower at 37 (Vulpix: 32) and Fire Blast at 60 (Vulpix: 52).
- **Battle speed:** Options > BATTLE SPEED. FAST, the default, drains HP and
  fills Exp. bars faster and halves the pause after each battle message.
  Choose NORMAL for vanilla speed.
- **Release number:** the Options screen shows which release you're playing
  (for example, "QoL+HARD R12"). It's handy when reporting a bug.
- **Repel prompt:** when a Repel wears off and you have another of the same
  kind, the game asks whether to use it.
- **Modern shiny odds:** shiny Pokémon appear at 1 in 4,096 (up from
  1 in 8,192). After you become Champion, Prof. Oak's aide (by the lab door)
  gives you the **Shiny Charm**. While it's in your bag, each new wild, gift or
  one-time Pokémon gets two extra chances to be shiny (about 1 in 1,365).

## Move relearner
The Move Maniac on Two Island works as usual (for mushrooms) until you
become Champion. After that he's free and can teach any move the Pokémon can
learn: level-up moves at any level, egg moves, every compatible TM/HM, and
move tutor moves (including Frenzy Plant, Blast Burn and Hydro Cannon), and
every move the modern tutor can teach it.

## Deoxys formes
- Deoxys has all four formes: Normal, Attack, Defense and Speed. Each has its
  own sprite, icon and stats.
- The Deoxys you catch on Birth Island starts in its Normal Forme.
- Catching it gives you the **Meteorite**. Use it on Deoxys from the Key
  Items pocket to cycle Normal → Attack → Defense → Speed.
- The Speed Forme sprites come from pret's Pokémon Emerald decompilation.

## Team tuner
A scientist stands beside the nurse in every Pokémon Center (behind the
counter; talk to him across it). The boy in the Viridian City Pokémon Center
points him out. He's free from the first center on, as
often as you like. Pick what to tune, then the Pokémon:

- **Nature:** pick the stat to raise and the stat to lower (or Neutral).
  Stats update at once. Gender, shininess, Unown's letter and Wurmple's
  evolution don't change.
- **Ability:** switches it to another ability its species can have,
  hidden abilities included.
- **IVs / EVs:** opens its summary on the **POKéMON SKILLS** page. Press
  **START** to edit:

  | Button | Action |
  |---|---|
  | Up / Down | Choose a stat |
  | A | Switch between the IV and EV columns |
  | Left / Right (IV column) | Set the IV (0–31) |
  | Left / Right (EV column) | Move 4 EVs out of the stat into the pool / from the pool into the stat |
  | START | Save. Only allowed when the EV pool is 0 |
  | B | Cancel without saving |

  The memo line shows the **Hidden Power** type and power the IVs give, and
  updates as you change them. IVs can be set freely. EVs can only be moved
  between stats, so the total you earned never goes up, and each stat is
  capped at 255. Up and Down on the summary switch to your other party
  Pokémon. The ordinary summary screen (from the party menu or the PC) no
  longer edits; the tuner is the place for it.
- **Hidden Power:** says its type and power, then sets it to any of the 16
  types from a list. It moves the fewest IVs it can, by one point each, so
  the power stays the same.
- **Moves:** teaches, free, level-up moves up to its level, its egg moves
  (no breeding needed), and every tutor move it can learn, FireRed's and the
  modern tutor's, so you don't have to go to each tutor (or teach it only
  once). Stronger tutor moves need badges, with the modern tutor's rule:
  - From the start: Thunder Wave, Counter, Seismic Toss, Mimic, Metronome.
  - 3 badges: Mega Punch, Body Slam, Rock Slide, Swords Dance, Soft-Boiled,
    Substitute.
  - 5 badges: Mega Kick, Double-Edge, Dream Eater, Explosion, and Frenzy
    Plant, Blast Burn and Hydro Cannon.

  TMs are reusable, so TM moves come from the TMs you have. Once you're
  Champion, it's everything it can learn, as at the Move Maniac.
- **PC boxes:** opens your PC from the tuner. A Pokémon's SUMMARY opens on
  its stats page, where START edits its IVs and EVs, boxed or not. For the
  rest, move it into your party there, then pick what to tune.

The nature and ability coach at the Indigo Plateau and the Move Maniac on
Two Island are still there; the tuner does what they do and more.

## Nature and ability coach
Once you're Champion, an old woman in the Indigo Plateau Pokémon Center (next
to the League official) changes a party Pokémon's nature or ability, the same
way the team tuner does. Before then, she points you to the team tuner.

## Modern battle mechanics
- **Physical/special split.** Each move has its own category (from Gen 4
  onward), so Shadow Ball is special and Fire Punch is physical. Thick Fat now
  also halves Attack against Fire/Ice moves.
- **Modern base stats.** For example, Pidgeot has 101 Speed, Dugtrio 100
  Attack and Golem 120 Attack.
- **Modern move power, accuracy and PP.** For example, Flamethrower and
  Thunderbolt are 90 power, Leech Life is 80 and Knock Off is 65. Fury Cutter
  is capped at 160 power, as in modern games. Move *effects* are still Gen 3.
- **Modern Exp. formula (Gen 5+).** Exp. depends on the level gap: beating a
  foe above your Pokémon's level gives more Exp. and beating one below gives
  less, so a team that falls behind catches up faster and over-levelling is
  slower. Compared with Gen 3:
  - A foe at the same level gives 1.4x the Exp.
  - A foe 10 levels higher gives about 1.7x to 2x.
  - A much weaker foe gives less. A Lv. 14 Pokémon gets 23 Exp. for a wild
    Lv. 5 Rattata (it was 40), before the doubling below.
- **Double Exp.** Every battle gives twice the Exp. of the formula above, as
  in HeartGold QoL+Hard. With it, a team that doesn't grind stays within about
  3 levels of each boss's average from Misty to the Champion (see
  `tools/hack/balance/level_curve.py`; checked in the emulator against Bug
  Catcher Rick and Brock). Level caps still apply.
- **Modern level-up learnsets**, taken from the newest generation that has
  each Pokémon (Gen 9, then 8, then 7), limited to moves that exist in Gen 3.
- **Fairy type (Gen 6).** Fairy hits Fighting, Dragon and Dark super
  effectively and is resisted by Fire, Poison and Steel; Dragon moves don't
  affect it, and Poison and Steel moves hit it hard. As in Gen 6, Steel no
  longer resists Ghost or Dark.
  - Clefairy, Jigglypuff, Togepi, Snubbull, Marill and Ralts (and their
    families), Mr. Mime and Mawile have their modern Fairy typing.
  - Charm, Sweet Kiss and Moonlight are Fairy-type.
  - Six new Fairy attacks: Fairy Wind, Disarming Voice, Draining Kiss (heals
    3/4 of the damage), Dazzling Gleam (hits both foes), Play Rough and
    Moonblast. Pokémon learn them by level-up or as egg moves where modern
    games teach them that way.
  - Lance's Dragons carry Iron Tail so they aren't helpless against Fairies.

## Later moves
- 143 moves from Gen 4 onward. 74 of them reuse Gen 3 effects, such as
  Night Slash, Dark Pulse, Drain Punch, Aura Sphere, Focus Blast, Bullet
  Punch, Poison Jab, Gunk Shot, Earth Power, Stone Edge, X-Scissor, Bug Buzz,
  Shadow Claw, Shadow Sneak, Flash Cannon, Iron Head, Zen Headbutt, Psychic
  Fangs, Aqua Jet, Scald, Liquidation, Energy Ball, Leaf Storm, Wood Hammer,
  Discharge, Wild Charge, Ice Shard, Icicle Crash, Dragon Pulse, Draco Meteor,
  Air Slash, Brave Bird, Boomburst, Nasty Plot and Rock Polish.
  - Their power, accuracy, PP, priority and category are modern.
  - Animations are reused from existing moves, tinted in the move's type
    colour.
- 37 more moves with new effects:
  - Set-up: Quiver Dance, Shell Smash, Coil, Hone Claws, Work Up, Cotton Guard.
  - Self stat changes after the hit: Close Combat, Hammer Arm, Flame Charge,
    Charge Beam, Trailblaze.
  - Recoil and extra effects: Head Smash (1/2 recoil), Flare Blitz (recoil
    and 10% burn), Fire/Ice/Thunder Fang (10% status and 10% flinch), Acid
    Spray (sharply lowers Sp. Def).
  - Power that depends on the battle: Hex, Venoshock, Brine, Acrobatics,
    Stored Power, Power Trip, Gyro Ball, Electro Ball, Heavy Slam, Heat
    Crash, Payback.
  - Other stats: Psyshock and Psystrike hit Defense, Foul Play uses the
    target's Attack, Body Press uses the user's Defense.
  - Freeze-Dry is super effective on Water types.
  - Frost Breath and Storm Throw always land a critical hit.
  - Hurricane never misses in rain (50% in sun) and may confuse.
  - Sucker Punch strikes first but fails unless the target is about to
    attack.
- 32 more moves that needed new battle systems or effects:
  - U-turn, Volt Switch and Flip Turn switch the user out after the hit.
  - Tailwind doubles your side's Speed for 4 turns.
  - Trick Room makes slower Pokémon move first for 5 turns (using it again
    ends it).
  - Entry hazards hit Pokémon as they switch in:
    - Stealth Rock does 1/8 HP, scaled by Rock-type effectiveness.
    - Toxic Spikes poisons (two layers: badly poisons); a grounded Poison
      type absorbs them.
    - Sticky Web lowers Speed.
  - Defog clears hazards on both sides and the target's Reflect, Light
    Screen, Safeguard and Mist, and lowers evasion. Rapid Spin clears the
    new hazards too.
  - Dragon Tail and Circle Throw drag out a random foe in trainer battles
    and end wild battles, like Roar.
  - Feint breaks through Protect and Detect.
  - Poltergeist fails if the target holds no item.
  - Fell Stinger drastically raises Attack if it knocks out the target.
  - Dragon Ascent lowers the user's defenses.
  - Wring Out and Hard Press are stronger the more HP the target has.
    Punishment is stronger the more the target has raised its stats.
  - Others: Sludge Wave, Inferno, Incinerate, Triple Axel, Origin Pulse
    (Kyogre), Precipice Blades (Groudon), High Horsepower, Brutal Swing,
    Skitter Smack, Pounce, Chilling Water, Ice Spinner, Supercell Slam.
  - Roost heals half HP. It doesn't remove the Flying type for the turn.
- Knock Off is modern: 65 power, 1.5x if the target holds an item.
- Pokémon learn them by level-up and as egg moves wherever modern games
  teach them that way.
- **Modern tutor:** the old man in the Viridian City Pokémon Center teaches,
  for free, any of these moves (and the Fairy moves) that the Pokémon could
  learn by TM or tutor in Gen 4–9.
  - Moves with 70+ power, and the strongest set-up moves (Nasty Plot, Quiver
    Dance, Shell Smash, Coil, Cotton Guard), need 3 badges.
  - Moves with 90+ power need 5 badges.
- The Pokédex guide lists every Pokémon's modern tutor moves.

## Later evolutions
29 evolutions from Gen 4 onward are real Pokémon. Each has its own sprites,
icon, cry, Pokédex entry, modern stats, abilities and learnsets.

| Pokémon | Evolves from | How |
|---|---|---|
| Roserade | Roselia | Shiny Stone |
| Ambipom | Aipom | level up knowing Double Hit |
| Mismagius | Misdreavus | Dusk Stone |
| Honchkrow | Murkrow | Dusk Stone |
| Weavile | Sneasel | Razor Claw |
| Magnezone | Magneton | Thunder Stone |
| Lickilicky | Lickitung | level up knowing Rollout |
| Rhyperior | Rhydon | Protector |
| Tangrowth | Tangela | level up knowing Ancient Power |
| Electivire | Electabuzz | Electirizer |
| Magmortar | Magmar | Magmarizer |
| Togekiss | Togetic | Shiny Stone |
| Yanmega | Yanma | level up knowing Ancient Power |
| Gliscor | Gligar | Razor Fang |
| Mamoswine | Piloswine | level up knowing Ancient Power |
| Porygon-Z | Porygon2 | Dubious Disc |
| Dusknoir | Dusclops | Reaper Cloth |
| Farigiraf | Girafarig | level 32 |
| Dudunsparce | Dunsparce | level 32 |
| Leafeon | Eevee | Leaf Stone |
| Glaceon | Eevee | Ice Stone |
| Sylveon | Eevee | level up with high friendship knowing a Fairy-type move |
| Gallade | Kirlia (male) | Dawn Stone |
| Froslass | Snorunt (female) | Dawn Stone |
| Probopass | Nosepass | Thunder Stone |
| Wyrdeer | Stantler | level up knowing Zen Headbutt |
| Ursaluna | Ursaring | Peat Block |
| Annihilape | Primeape | level 35 |
| Kleavor | Scyther | Black Augurite |

- **Evolution items** are used like evolution stones, since FireRed has no
  day/night cycle and the hack already replaces trading.
  - All 13 are sold at the Celadon Dept. Store 4F for 2100: Razor Claw,
    Razor Fang, Dusk Stone, Shiny Stone, Dawn Stone, Ice Stone, Protector,
    Electirizer, Magmarizer, Dubious Disc, Reaper Cloth, Peat Block and
    Black Augurite.
  - Held, the Razor Claw raises the critical-hit ratio. The Razor Fang may
    make the target flinch.
- Wyrdeer and Annihilape use stand-ins for moves that aren't in the game
  (Psyshield Bash, Rage Fist): Zen Headbutt, and level 35, where Primeape
  learns Rage Fist.
- Farigiraf and Dudunsparce evolve at level 32. That's where their
  pre-evolutions learn Twin Beam and Hyper Drill, which aren't in the game.
- **Pokédex:**
  - New Pokémon show their real National Dex numbers and are listed in
    order in the National list.
  - Each one is on a habitat page next to its pre-evolution.
  - The game's species limit has been raised: the first 22 new Pokémon fill
    unused placeholder slots and the rest come after Chimecho. Saves from
    older versions of the hack don't carry over (as with every version).
- Sprites, icons and cries are the community-made Gen 3-style graphics from
  [pokeemerald-expansion](https://github.com/rh-hideout/pokeemerald-expansion)
  (see its credits).

## Modern abilities
- Every Pokémon can have up to three abilities, as in modern games: two
  regular ones and a hidden ability. Wild Pokémon get one of the regular ones;
  the coach in the Indigo Plateau Pokémon Center (after you become Champion)
  can switch a Pokémon to any of them, including the hidden one.
- All 74 abilities that later games gave Gen 1–3 Pokémon work, from
  Adaptability to Wonder Skin, including Mold Breaker, Magic Bounce, Imposter,
  Protean (once per switch-in, as in Gen 9), Neutralizing Gas, Prankster
  (Dark types are immune to its boosted moves) and Infiltrator.
- Honey Gather is the one exception (FireRed has no Honey), so Teddiursa keeps
  its other abilities.
- Pickpocket steals for the rest of the battle only; items go back afterwards.
- Two newer abilities for the later evolutions: Motor Drive (Electivire:
  Electric moves raise its Speed instead of hurting it) and Armor Tail
  (Farigiraf: foes' priority moves fail against its side).
- Critical hits still do double damage (Gen 3); Sniper makes them triple.
- Sun, rain and Flash Fire now boost physical Fire and Water moves too (with
  the physical/special split, moves like Fire Punch had been missing out).
- The original Gen 3 abilities now work the modern way:
  - Sturdy: also survives any hit at 1 HP when at full HP.
  - Lightning Rod: makes the holder immune to Electric moves and raises its Sp. Atk.
  - Drizzle, Drought and Sand Stream: weather lasts 5 turns instead of forever.
  - Intimidate: Inner Focus, Own Tempo, Oblivious and Scrappy block it.
  - Oblivious: also blocks Taunt.
  - Keen Eye: ignores the target's evasion boosts.
  - Rough Skin: does 1/8 damage.
  - Effect Spore: Grass types and Overcoat are immune.
  - Plus and Minus: power up with a partner that has either ability.
  - Stench: 10% chance to make the target flinch.
  - Trace: can't copy Trace, Imposter, Neutralizing Gas or Forecast.
  - Trapping: Ghost types can always run or switch out (except when rooted by
    Ingrain). Shadow Tag doesn't trap another Shadow Tag.

## Every Pokémon is obtainable
All 386 Pokémon can be caught, evolved or bred in a single FireRed save:
- About 130 new wild slots in places that fit each Pokémon. New Pokémon only
  take slots from species that are common on that table.
- All nine starters are wild: Bulbasaur (Route 25), Charmander (Route 4),
  Squirtle (Route 24), Cyndaquil (Kindle Road), Totodile (Cape Brink),
  Torchic (Mt. Ember), Chikorita (Five Isle Meadow), Treecko (Pattern Bush)
  and Mudkip (Ruin Valley).
- LeafGreen exclusives, Johto Pokémon and Hoenn Pokémon are spread through
  Kanto and the Sevii Islands.
- Altering Cave holds all of its Mystery Gift species at once.

### Legendaries (after your first Hall of Fame entry)
| Pokémon | Where |
|---|---|
| Mew | Pokémon Mansion B1F, top-left room |
| Celebi | Viridian Forest, north-east clearing |
| Raikou | Power Plant, large middle room |
| Entei | Mt. Ember, path to the summit |
| Suicune | Cape Brink, south shore |
| Regirock / Regice / Registeel | Innermost room of the Tanoby Liptoo / Weepth / Dilford Chamber |
| Kyogre | Seafoam Islands B3F, on the shore of the deep pool |
| Groudon | Mt. Ember Ruby Path B3F, north wall of the first room |
| Rayquaza | The very top of Sevault Canyon |
| Latias | Outcast Island, by the cave wall on the north side |
| Latios | Memorial Pillar, just north of the pillar |
| Jirachi | Mt. Moon B2F, north wall of the large north-west room |
| Lugia / Ho-Oh | Navel Rock: Mystic Ticket (received at the Hall of Fame) |
| Deoxys | Birth Island: Aurora Ticket (received at the Hall of Fame) |

- **Sprites and markers:** Mew, Celebi and the three beasts appear as their
  own overworld sprites. The others have no overworld sprite in FireRed, so a
  dark meteorite rock marks the spot; talk to it.
- **Before the Hall of Fame:** the meteorites are already there and show a
  hint.
- **No roaming beast:** Raikou, Entei and Suicune are all static encounters,
  whichever starter you chose.
- **Retries:** if you run or knock a legendary out, it stays for another try.
  Catching it removes it.
- **Mewtwo, Articuno, Zapdos and Moltres come back** (since Release 50). In
  the original, knocking one out removed it for good. Now it flies off and is
  back as soon as you leave the area and return, until you catch it. Lugia,
  Ho-Oh and Deoxys already return after each Hall of Fame entry.
- **Snorlax naps beside the road** (since Release 50). The two road-blocking
  Snorlax are the only ones in the game. If you knock one out or run, it now
  dozes off beside the road (at the west end of Route 12's pier, and north of
  Route 16's road by Celadon) instead of leaving for good. Wake it with the
  Poké Flute and try again until it's caught. (Before Release 53, beating
  Cooltrainer Naomi's or Pokémaniac Dawson's Victory Road rematch counted as
  catching Route 12's or Route 16's Snorlax, and it didn't come back.)
- **Mewtwo** is in Cerulean Cave, but it won't battle until you beat the
  round 2 Champion (see [True endgame](#true-endgame-after-beating-the-round-2-champion)).

## Difficulty
### Challenge settings and Nuzlocke mode
When you wake up in your room at the start of a new game, a menu lets you
pick the difficulty and switch on any of these rules. Pick a row to change it,
then choose START ADVENTURE:

| Rule | What it does |
|---|---|
| Difficulty | HARD (the default) or NORMAL; see below. |
| Nuzlocke mode | The core Nuzlocke rules below. |
| Level caps | The level caps described in the next section. |
| No items in battle | You can't use items from the Bag in battle, and neither can trainers (no Full Restores or Hyper Potions). Poké Balls and held items still work. |
| Set battle style | No free switch after you knock out a foe. The battle style option is locked to Set. |
| Party Exp. Share | Not a challenge: your whole team gets Exp. (see below). |

The rules are chosen once, for the whole run. The difficulty, level caps and
Party Exp. Share are the exceptions: the scientist in the Viridian City Pokémon
Center can change any of them at any time, including on saves from before these
options existed (those start on HARD).

**Difficulty** (Release 44): HARD is the hack as balanced for a tuned Nuzlocke:
Gym Leaders, the Elite Four, the Champion and the other bosses have trained
Pokémon (EVs, chosen natures, perfect IVs). On NORMAL they keep the same teams,
levels, held items and moves, but without the EVs or chosen natures, and with
IVs of 23 instead of 31. Since Release 47, no other trainer's IVs go above 23
on NORMAL either (the rival's first battle in Oak's Lab had 31). Since Release
52 the Trainer Tower follows the same rule on NORMAL, and your party is healed
after each of its floors. It's for players who don't use the team tuner much: a
balance bot playing that way beats the Champion in about half its runs on
NORMAL, against none on HARD.

**Party Exp. Share** works like the modern Exp. Share:
- Every Pokémon that battled gets the full Exp.
- The rest of the team gets half.
- The Exp. formula still scales with each Pokémon's own level.
- Level caps still apply.

It makes the game much easier, so it's off by default. For example, beating a
wild Lv. 9 Rattata with a Lv. 50 lead gives the lead 11 Exp. and a benched
Lv. 5 Pokémon 75.

**Nuzlocke mode** starts once Prof. Oak gives you your Poké Balls:
- **First encounter only:** you can only catch the first wild Pokémon you meet
  in each area. That includes grass, caves, water, fishing and the Safari Zone.
  Once an area is used, Poké Balls won't work there. The game tells you and
  the ball isn't used up.
- **Dupes clause:** if that first Pokémon is in an evolution family you
  already own, it doesn't count, so the area stays open until you find a
  new one.
- **Shiny clause:** a shiny Pokémon can always be caught.
- **One-time Pokémon** like Snorlax and the legendaries can always be caught
  and don't use up the area.
- **Fainting is permanent:** a Pokémon that faints can't be healed or revived
  by Pokémon Centers, items or anything else, even after a trip to the PC.
- **Tracker:** while Nuzlocke mode is on, the Start menu has a NUZLOCKE entry.
  It lists every area you've used, with what you caught there and whether it's
  in your party, in the PC, fainted or missed (ran away, fainted or failed to
  catch).
- **Blacking out ends the run:** the Nuzlocke rules are lifted and the game
  carries on as a normal playthrough.
- **Exhibition battles don't count:** in the Trainer Tower, Pokémon that
  faint aren't lost (they're left with 1 HP), and losing doesn't end the
  run.

### Optional level caps
Talk to the scientist in the Viridian City Pokémon Center to turn level caps on
or off at any time. While they're on, your Pokémon can't gain Exp. (or Rare
Candy levels) above the highest level on the next Gym Leader's team you
haven't beaten. Like a Lv. 100 Pokémon, a capped Pokémon also gains no EVs from
battle. The caps are lifted once you become Champion.

| Next opponent | Cap |
|---|---|
| Brock | 16 |
| Misty | 23 |
| Lt. Surge | 28 |
| Erika | 35 |
| Koga | 41 |
| Sabrina | 47 |
| Blaine | 51 |
| Giovanni | 54 |
| Elite Four and Champion | 64 |

If you take gyms out of order, the cap is the lowest one among the gyms you
haven't beaten.

How the cap works with each way of gaining levels:
- **Battle Exp.:** a Pokémon below the cap gains only enough Exp. to reach it,
  even from one big award (Exp. Share and Lucky Egg included). It doesn't
  overshoot. A Pokémon already at or above the cap gains nothing.
- **Rare Candy and Special Candy:** these won't work on a Pokémon at the cap.
  The game tells you the current cap, and the candy isn't used up.
- **Day Care:** both Day Cares stop raising a Pokémon at the cap. The fee is
  based on the levels it actually gained.
- **Evolution:** this still happens on any level-up up to the cap. If you
  cancel an evolution at the cap, it's offered again on the Pokémon's next
  level-up once the cap rises.

### Trainers
- Every Gym Leader has a new, larger team with max IVs, better moves and a held item.
- **Boss teams, the HeartGold QoL+Hard way** (`tools/hack/boss_teams.py`, being
  rebuilt batch by batch from release 33):
  - Kanto Pokémon first; another region's only where the type has nothing in
    Kanto.
  - Teams grow: Brock 3, Misty 4, Lt. Surge 4, Erika 5, Koga 5, then six for
    Sabrina, Blaine, Giovanni, the Elite Four and the Champion.
  - Every Pokémon holds a dependable item (berries, type boosters and the
    like, never Quick Claw, Bright Powder, Focus Band or King's Rock).
  - Every move is one the Pokémon can learn at its level: level-up, a TM or
    HM, a tutor or an egg move.
  - From Koga on, every boss Pokémon also has a chosen nature, EVs (a
    full 510, spread like a player's) and sometimes a chosen ability, such
    as Weezing's Levitate, Venomoth's Tinted Lens or Alakazam's Magic Guard.
  - They're built for a player who uses the team tuner (IVs, nature, EVs,
    egg and tutor moves, all from the start), not softened for one who
    doesn't.
  - **Release 33:** Brock, Misty, Lt. Surge and the rival's first three
    battles. Misty's Starmie lost Psybeam and Recover (learned at 28 and 55)
    for Power Gem, Swift and Thunder Wave. Voltorb's Sonic Boom and
    Self-Destruct gave way to Swift and Screech, and Magnemite now sets up
    Reflect alongside Voltorb's Light Screen.
    Since Release 45, Brock's Onix has Rock Throw, not Rock Tomb: a player
    who arrives without grinding (about Lv. 10), above all with Charmander,
    loses far fewer runs to it.
  - **Release 34:** Erika, Koga, Sabrina, Giovanni at the Game Corner and at
    Silph Co., and the rival in the Pokémon Tower and at Silph Co.
    - Sabrina has six: Mr. Mime, Hypno, Jynx, Slowbro, Exeggutor and
      Alakazam (Kadabra and Espeon left; Johto's Espeon gave way to
      Kanto's Jynx). Only Alakazam (Lv. 47, Calm Mind) sets up; the rest
      are Lv. 41–43. Six tuned Pokémon at the cap made her the hardest
      fight in the game, so Jynx has Fake Out, not Nasty Plot, and the
      Silph Co. rival's Gyarados has Aqua Tail, not Dragon Dance.
    - At Silph Co., Giovanni's Nidorino and Rhyhorn have evolved
      (Nidoking, Rhydon), and so have the rival's Growlithe and Exeggcute
      (Arcanine, Exeggutor). Since Release 43, the Silph Co. rival's
      four non-aces are 3 levels lower (Lv. 37–41; his starter is still
      Lv. 46), so he and Sabrina are no longer two boss fights back to back.
    - Moves they couldn't yet learn are gone: Weepinbell's Razor Leaf,
      Exeggcute's Extrasensory, Victreebel's Leaf Blade, Golbat's Confuse
      Ray, Rhyhorn's Megahorn, the rival's Pidgeotto's Wing Attack and
      Kadabra's Recover. The rival's Kadabra is Lv. 25 (was 23).
  - **Release 35:** Blaine, Giovanni's gym and the rival on Route 22 before
    the League, all six Pokémon, all tuned.
    - Blaine is all Kanto: Ninetales, Rapidash, Flareon, Magmar, Charizard and
      Arcanine (Lv. 51). Houndoom left.
    - Giovanni: Sandslash, Dugtrio, Nidoqueen, Nidoking, Marowak (Lv. 48–50)
      and Rhydon (Lv. 54). Rhydon's Megahorn, which it can't learn, became
      Ice Fang.
    - The rival keeps his Pokémon and moves (Rhydon's Megahorn became Drill
      Run, Exeggutor's Hypnosis Synthesis), now with items, natures and EVs.
  - **Release 36:** the Elite Four and the Champion (round 1), six each,
    all tuned. Only each ace sets up, and there are no one-turn combos
    (Cloyster's Shell Smash and Jynx's Lovely Kiss with Nasty Plot are gone).
    - Lorelei: Dewgong, Cloyster, Slowbro, Starmie, Jynx and Lapras (Lv. 60).
    - Bruno, all Kanto now: Golem, Kabutops, Hitmonchan, Hitmonlee, Poliwrath
      and Machamp (Lv. 61, Bulk Up). His two Steelix left.
    - Agatha: Crobat, Arbok, Mismagius, Muk, Gengar and Gengar (Lv. 62,
      Nasty Plot). Hypnosis is gone.
    - Lance: Gyarados, Dragonair, Aerodactyl, Kingdra, Dragonite and
      Dragonite (Lv. 63, Dragon Dance).
    - The Champion: his Route 22 team, tuned, with his starter at Lv. 64.
      Alakazam's Calm Mind and Gyarados's Dragon Dance are gone, and
      Exeggutor's Sleep Powder (not learnable) became Synthesis.
    - The second round, after the Sevii Islands, kept its teams until
      release 38.
  - **Release 37:** Agatha and Bruno, the softest of the four, hit harder.
    - Agatha: each non-ace is a level higher. Arbok trades Glare for Ice
      Fang (Intimidate), Crobat has Cross Poison, Mismagius has Energy Ball,
      the first Gengar has Energy Ball and Will-O-Wisp, and Muk holds a
      Choice Band (Gunk Shot, Drain Punch, Payback, Shadow Sneak).
    - Bruno: each non-ace is two levels higher (59–60). Kabutops holds a
      Choice Band with Knock Off; Hitmonlee holds a Choice Band; Hitmonchan
      and Hitmonlee have Bullet Punch for Fairy-types; Poliwrath has Payback
      for Psychic-types.
  - **Release 38:** the round 2 League (after the Sevii Islands), rebuilt
    the same way: six each, all tuned, only the ace sets up. Later Pokémon
    join, since it's the post-game.
    - Lorelei: Cloyster, Walrein, Slowking, Mamoswine, Jynx and Lapras (Lv. 83).
    - Bruno: Steelix, Golem, Hitmonchan, Hitmonlee, Annihilape and Machamp
      (Lv. 84, Bulk Up). Since Release 42, only Steelix, Golem and Machamp
      have Stone Edge (Hitmonlee has Poison Jab, Annihilape Bulk Up), so
      Flying- and Bug-types that resist Fighting aren't punished as hard.
    - Agatha: Arbok, Weezing (Levitate), Mismagius, Dusknoir, Banette and
      Gengar (Lv. 84, Nasty Plot).
    - Lance: Gyarados, Kingdra, Aerodactyl, Salamence, Dragonite and
      Dragonite (Lv. 85, Dragon Dance).
    - The Champion: Heracross, Alakazam, Tyranitar and the rest of his
      rematch team, tuned, with his starter at Lv. 86. Tyranitar's Dragon
      Dance, Alakazam's Calm Mind and Blastoise's Shell Smash are gone.
- Every other trainer's levels are scaled by 1.15x.
- Wild Pokémon from the Erika stretch on are also 1.15x higher, so training
  on them keeps pace with the trainers. This covers Routes 7–21, Rock Tunnel,
  Pokémon Tower, the Safari Zone, Power Plant, Seafoam Islands, Pokémon
  Mansion, the Sevii Islands 1–3, Route 23, Victory Road (now up to Lv. 55)
  and Cerulean Cave. Fishing levels are unchanged.
- **Before Brock:** Route 2 and Route 22 wild Pokémon are Lv. 6–9 and
  Viridian Forest's Lv. 8–11 (they were Lv. 2–5 and 3–6), so a team that
  falls behind can catch up on the way.
- **Koga and the League:** Koga's team is 4 levels lower (his ace is Lv. 41),
  so the levels rise evenly from Erika (35) to Sabrina (47). The League sits
  closer to Giovanni (54): the Elite Four's aces are Lv. 60, 61, 62 and 63, the
  Champion's Lv. 64 (they were 62, 64, 67, 69 and 72), and the rival on Route
  22 tops out at Lv. 57. The level cap for the whole League is the Champion's
  ace. The round 2 rematches (after the Sevii Islands) are much higher: their
  aces are Lv. 83–86 (see Release 38 above).
- Diglett's Cave's Dugtrio are Lv. 27–28 (they were Lv. 29 and 31), so
  nothing you can catch before Lt. Surge is above his level cap.
- **VS Seeker rematches catch up:**
  - **When:** until you have all eight badges.
  - **What:** any route rematch Pokémon below 5 levels under the next Gym
    Leader's strongest is raised to that level.
  - **Evolution:** it also evolves if its new level allows, so you won't
    meet a Lv. 40 Rattata.
  - **Why:** this keeps rematches worth fighting when you train before
    Koga, Sabrina, Blaine and Giovanni.
- **Lucky Egg from Koga:** after his gym, Koga also gives you a Lucky Egg.
  It's handy for bringing a Pokémon that has fallen behind up to speed.
  Saves that already beat him can talk to him again to get it.
- **An answer to Brock:** the old man in the south-west house of Pewter
  City, near the Pokémon Center, gives you a Lv. 10 Machop (Low Kick, and
  Low Sweep at Lv. 12). Even an unlucky Nuzlocke has something for Brock's
  Rock types.
- **Cheri Berries before Brock:** Brock's Onix, the rival's Abra and Misty's
  Staryu and Starmie can paralyse, and the berry shop is in Celadon. Viridian
  Forest now has 2 Cheri Berries in an item ball (it was a Potion, in the
  south-east near the entrance) and 1 as a hidden item (it was a hidden
  Potion, in the north-west). Held, a Cheri Berry cures paralysis even with
  no items in battle.
- **Gym double battles:** one trainer in each gym from Misty's on (except
  Cinnabar) fights two-on-two, with a team built for doubles:
  - Spread moves that hit both of your Pokémon, such as Twister, Electroweb,
    Razor Leaf, Rock Slide and Dazzling Gleam.
  - Support such as Fake Out, Protect, screens, Trick Room and Helping Hand.
  - They never use moves that would hit their own partner.

  The trainers are Swimmer Luis, Engineer Baily, Beauty Bridget, Tamer Edgar,
  Psychic Johan and Cool Trainer Samuel. You need two Pokémon that can battle
  to take them on.
- **Victory Road rematches:** the VS Seeker now works in Victory Road, and
  all 12 of its trainers have rematch teams 8 levels higher (Lv. 54–63, evolved
  where the level allows). Like other VS Seeker rematches, you can fight them
  again as often as you like: since Release 48 the VS Seeker needs no recharge.
- Regular trainers have at least ~18 IVs. The Elite Four, Champion, Rival and Giovanni have max IVs.
- Every trainer uses the smart battle AI.
- **Boss movesets:** every rival battle, Giovanni's Team Rocket battles, the
  Gym Leaders (except Brock), the Elite Four and their rematches have
  purposeful sets instead of their Gen 3 level-up moves:
  - **Each Pokémon's own type** on the right side of the physical/special
    split, at a power that suits the fight (Water Pulse for
    Misty, Flamethrower and Shadow Ball by Koga, Close Combat in the
    rematches).
  - **An answer to its team's counter,** so one Pokémon can't sweep a whole
    gym: Lt. Surge's Raichu has Trailblaze and Brick Break for Ground and
    Rock types, Giovanni's Nidoqueen Ice Beam and Rhydon Thunder Fang for
    Grass and Water types, Agatha's Gengar Dark Pulse, Giga Drain and
    Thunderbolt, Bruno's Steelix Thunder Fang for Water types.
  - **Set-up, status or recovery** where it fits (Quiver Dance on Koga's
    Venomoth, Swords Dance on Giovanni's Sandslash and Marowak, Recover,
    Will-O-Wisp, screens).
  - **Gone from these teams:** filler such as Bind, Wrap, Peck, Teleport,
    Attract, Double Team and Hyper Beam.
  - **Held items:** the rival's starter and Giovanni's ace in his Team
    Rocket battles now hold an Oran or Sitrus Berry, and Lt. Surge's Raichu
    holds a Sitrus Berry instead of a Magnet.
  - **Unchanged:** levels, team members, Brock and the Champion's first
    battle.
- The AI won't waste turns on later moves that would do nothing, such as
  hazards that are already up, Tailwind or Trick Room while they're active,
  or set-up moves at +2.

### Balance of the newer content
- **Leech Life** is 80 power now (it was 20), so Pokémon learn it as in modern
  games: Absorb early, Leech Life later (e.g. Zubat at 55, Venonat at 35). As
  in Gen 9, it's no longer an egg move. A Team Rocket Grunt's Lv. 20 Zubat
  use Absorb instead. Other moves that got stronger (Fury Cutter, Rapid Spin,
  Knock Off, Thrash, Petal Dance...) are learned at their modern levels.
- **Modern tutor tiers:**
  - Moves whose power depends on the battle are tiered by how hard they
    really hit. Hex, Venoshock, Brine, Acrobatics, Gyro Ball, Electro Ball,
    Heavy Slam, Heat Crash, Grass Knot, Payback, Avalanche, Wring Out, Hard
    Press and Triple Axel need 5 badges.
  - Strong utility moves need 3 badges: Nuzzle, Stealth Rock, Toxic Spikes,
    Sticky Web, Trick Room, Tailwind, Roost, Sucker Punch, Foul Play, Body
    Press, Psyshock, Flame Charge, Trailblaze, Hone Claws, Work Up, Stored
    Power, Power Trip, Punishment and Fell Stinger.
- **Evolution items:**
  - The stones (including Dusk, Shiny, Dawn and Ice) are sold at the
    Celadon Dept. Store 4F from the start.
  - The newer held evolution items (Razor Claw, Razor Fang, Protector,
    Electirizer, Magmarizer, Dubious Disc, Reaper Cloth, Peat Block and
    Black Augurite) appear there once you have 5 badges.

## Trainer Tower (Seven Island)
Every Trainer Tower trainer now uses competitive sets, built the way real
teams are:
- **Fully evolved:** every Pokémon, using the later evolutions where they
  exist (e.g. Magmortar, Togekiss, Scizor, Porygon-Z). There's one of each
  species per team. When a trainer's family runs out (say, three Goldeen),
  another fully evolved Pokémon of the same type stands in.
- **Moves from real roles:** they come from Pokémon Showdown's role-based
  sets (Fast Attacker, Setup Sweeper, Bulky Support and so on), limited to
  moves in this hack that the Pokémon can learn.
  - On Double floors, the sets come from the doubles format, with Protect,
    spread moves, Helping Hand, Follow Me and Trick Room.
- **EVs, nature and IVs:** 252/252 EVs and a nature that suit the role, and
  perfect IVs.
- **Ability and item:** a fitting ability, and a held item for the role
  (Choice Band, Leftovers, Lum or Sitrus Berry, or a type booster), with no
  item repeated on a team.

- **On NORMAL (since Release 52):** the tower follows NORMAL's rule for
  every trainer: IVs of at most 23 and no EVs. Your party is also healed
  after each floor. HARD keeps the perfect builds and, as in the original,
  no healing until the climb ends.
- **Level 50 rule:** your Pokémon above Lv. 50 battle as Lv. 50, with
  their stats recalculated, and the opponents are all Lv. 50. Your team goes
  back to its real level after each battle. A hurt Pokémon keeps the same
  share of its HP both ways (since Release 51; before, scaling a hurt one
  down wrapped its HP to about 65,000).
- **A prize every clear:** you get a prize each time you reach the Owner, not
  just the first time. It's the floor set's usual prize (25%), PP Up (20%),
  PP Max (10%), Nugget (20%), Big Pearl (15%) or Star Piece (10%).
- **Record bonus:** beat your best time for a challenge (your first clear
  counts) and the Owner adds a PP Max (40%), 2 Star Pieces (30%), 3 Rare
  Candies (20%) or a Master Ball (10%).
- **Treasure trader:** the man in the lobby swaps treasures for items you
  can't buy: 3 Star Pieces for a Master Ball, 2 Big Pearls or 3 PP Ups for a
  PP Max, or a Nugget for 2 Rare Candies. He trades one Master Ball per
  Trainer Tower clear.

## Post-game difficulty and held items
- **Sevii Islands 4–7:** these are the islands you reach after becoming
  Champion, and they now bridge the gap between the first Champion
  (Lv. 58–64) and the round 2 League (Lv. 75–86):
  - Their trainers and rematch teams are 1.3x stronger (about Lv. 57–82).
  - Their wild Pokémon are 1.35x stronger.
  - Trainer Pokémon evolve where their new level allows.
- **Post-game route rematches:** VS Seeker rematch teams that unlock after
  the Champion are 1.25x stronger (about Lv. 66–86).
- **Late-game evolutions:** every trainer Pokémon of Lv. 50 or higher has
  evolved where its level allows (5 levels past the evolution), even if the
  team already has one, e.g. no more Lv. 72 Mareep or Lv. 68 Magikarp.
  They also have their classic stone, item, trade and friendship
  evolutions (Kingdra, Crobat, Steelix, Blissey, Raichu and so on). The
  later-generation ones (Rhyperior, Magnezone, ...) are left alone below
  Lv. 75, since those items are badge-gated. The toughest teams (Lv. 75+)
  have them too, as a last step before the round 2 Elite Four. Earlier
  trainers keep their classic unevolved Pokémon.
- **Held items:** the Trainer Tower lobby shop on Seven Island also sells the
  held items competitive teams use: Leftovers, Choice Band, Shell Bell, Focus
  Band, Quick Claw, Scope Lens, Bright Powder, King's Rock, Lucky Egg, Metal
  Coat, Silk Scarf and every type-boosting item (₽3,000–10,000).

## True endgame (after beating the round 2 Champion)
The Champion's rematch (round 2) unlocks once the Sevii Islands story is
done. The first time you beat it, you get:
- **Special Candy:** a key item that works like a Rare Candy but is never
  used up. Use it as often as you like.
- **Free vitamins:** HP Up, Protein, Iron, Calcium, Zinc and Carbos cost
  ₽0 at the Celadon Dept. Store. One use now fills that stat's EVs up to
  the base game's caps: 255 per stat and 510 in total.
  Use the team tuner's IVs / EVs option to spread them exactly how you want.
- **Mewtwo:** it waits in Cerulean Cave as usual, but it won't battle
  until you've beaten the round 2 Champion. Before that, talking to it just
  gives a hint. On its own, Mewtwo made round 2 a walkover in the balance
  bot's tests (95% won, against 55% without it). The other legendaries help
  a run less and are left to the player.

## Playing it

You need your own **Pokémon FireRed (USA)** ROM. No ROM is included here.
There are two patches, one per game revision.

| Your ROM's SHA-1 | Version | Patch to use | Patched ROM's SHA-1 |
|---|---|---|---|
| `41cb23d8dccc8ebd7c649cd8fbb58eeace6e2fdc` | v1.0 | `FireRed-QoL-Hard.bps` | `c59f73fd9b28391ca45fc5073abefc03fe0bdb33` |
| `dd5945db9b930750cb39d00c84da8571feebf417` | v1.1 ("Rev 1") | `FireRed-QoL-Hard-v1.1.bps` | `ff0741d119105e69b380dd9ff66a02eed87d96cd` |

1. Check your ROM's SHA-1. [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/)
   shows it when you load the ROM.
2. Apply the matching patch with Rom Patcher JS or Floating IPS.
3. Play the patched ROM in any GBA emulator, such as mGBA.

The two patched ROMs differ only where the two revisions do; the hack is the same.

Current release: **53**. See [CHANGELOG.md](CHANGELOG.md) for what changed in each release.
Saves made on release 7 or later carry over to this release. Older saves need a new game.

## Building from source

The source changes are git patches on top of
[pret/pokefirered](https://github.com/pret/pokefirered) commit `ce6406d`.

```bash
git clone https://github.com/pret/pokefirered && cd pokefirered
git checkout ce6406d
git am /path/to/firered-qol-hard/source-patches/*.patch
make        # needs agbcc + arm-none-eabi binutils; see pret's INSTALL.md
```

The generator scripts that produced the data changes are in `tools/`. They're
also included in the patches under `tools/hack/`. Each one runs once against
unmodified pret data:
- `difficulty.py`: gym teams, trainer levels and IVs, AI.
- `modernize.py <pokemon-showdown>/data`: split categories, stats, moves and
  learnsets. It reads Pokémon Showdown's data files as text and never runs them.
- `encounters.py`: wild placements. It checks that all 386 Pokémon are obtainable.
- `legendaries.py`: legendary events, flags and the Hall of Fame tickets.
- `fairy.py <pokemon-showdown>/data`: the Fairy type, retyped Pokémon, Fairy moves and their learnsets.
- `abilities.py <pokemon-showdown>/data`: ability slots, new ability names and each Pokémon's modern abilities (`--species` re-assigns them).
- `evo_moves.py`: later level-up moves for stone evolutions (run after `modernize.py`).
- `add_species.py <pokemon-showdown>/data <expansion> NAME`: adds a later Pokémon in an unused species slot, with its graphics, cry, Pokédex entry and evolution item.
- `moves.py <pokemon-showdown>/data <batch>`: the later moves, the modern tutor and its data; `moves_engine_b2.py` and `moves_engine_b3.py` add the battle effects batches 2 and 3 need.
- `balance.py`: modern boss movesets.
- `validate.py`: checks the game data for missing or inconsistent entries.
- `continuity.py`: checks the game hangs together in story order: no two hack flags share a slot or borrow a trainer's flag that the game uses, the legendaries wait for the right milestone, and the level caps rise with the badges.
- `spoiler_guide.py <dir>`: regenerates the spoiler guide from the game data.
- `tower_sets.py <dir>`: the competitive Trainer Tower teams, from Showdown's random-battle set files (read as data).
- `playtest/`: an automated playtest (a headless mGBA harness plus 89 checks, from the first battles to the post-game rewards).
- `balance/`: a balance bot. It plays a Nuzlocke-style run through every boss many times (tuned, casual, and tuned at the levels a team reaches without grinding) and reports win rates and deaths per boss; `level_curve.py` works out those levels; `validate_damage.py` and `validate_fights.py` check its damage and whole fights against the real game. See `tools/balance/README.md`.
- `gym_doubles.py`: the gym double battles and their doubles movesets.
- `learnsets.py`: what each species can learn in this hack (used by the trainer scripts).
- `vr_rematches.py`: the Victory Road VS Seeker rematch teams and scripts.
- `consumables_shop.py`: herbs, PP restorers and Max Revive in the Celadon shops (run after `berry_shop.py`).
- `berry_shop.py`: the Celadon Department Store berry stand and berry prices.
- `held_item_shop.py`: held items in the post-game Trainer Tower lobby shop.
- `postgame_levels.py`: Sevii Islands 4–7 trainers and wild Pokémon, and post-game route rematches.
- `trainer_evolutions.py`: Lv. 50+ trainer Pokémon evolve where their level allows, then by classic stone, item, trade or friendship evolutions, then any evolution at Lv. 75+ (run after `postgame_levels.py`).
- `wild_levels.py`: wild Pokémon levels 1.15x from the Erika stretch on.
- `exp_budget.py`: how much trainer Exp. each stretch of the game gives, against the level caps.
- `save_check.py REF`: checks whether saves from an older release (a git ref) still load.

## Credits
- The later evolutions' sprites, icons, footprints and cries, and the new evolution items' icons, are community-made Gen 3-style graphics from [pokeemerald-expansion](https://github.com/rh-hideout/pokeemerald-expansion); see its [credits](https://github.com/rh-hideout/pokeemerald-expansion/blob/master/CREDITS.md).
- Move, stat and learnset data comes from [Pokémon Showdown](https://github.com/smogon/pokemon-showdown), as do the role-based sets the Trainer Tower teams are built from.
