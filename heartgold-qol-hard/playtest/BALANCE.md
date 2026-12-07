# Boss balance: what the story bot found

The story bot has played the whole story, from the bedroom to the Hall of
Fame, using boss team sets: a team built for each boss from what a player can
catch and teach by then (`team_sets.py`). This page brings its boss results
together and lists ways to fix the fights that came out too hard. The fixes
picked are in source patch 0022; the next section shows how they played.

The tables come from `python3 balance.py`, run over `results/battles.jsonl`.

## How to read the numbers

- **The bot plays worse than a player.** The game's own trainer AI picks its
  moves. It never switches out of a bad matchup, never uses items in battle,
  and lets a Swords Dance or Dragon Dance user set up freely. Setup sweepers
  and sleep look stronger here than they will against a person.
- **The bot also gets help a player wouldn't.** Before Clair, the rival on
  Victory Road and every League room, the harness heals the party where it
  stands, standing in for potions. Between League rooms it also gives back
  used berries. From the Kanto runs on, it heals before every Gym Leader and
  Rocket executive too (see the playtest README), so later records start
  boss fights at full health where earlier ones may not have.
- **The bot's teams are not a player's.** The Johto and League sets only
  used Pokémon caught and evolved by level, and a short list of TMs (not the
  Goldenrod Department Store's Fire Blast, Thunder, Blizzard or Focus Blast,
  nor Victory Road's Earthquake). They leaned on type matchups, such as Bugs
  against Psychic types that are also weak to them through their second type
  (Heracross, Ariados). A player would more likely bring bulky Pokémon that
  take hits and hit back hard for neutral damage: Snorlax, Blissey,
  Tyranitar, Umbreon, Scizor, all of which the hack makes available by the
  League. So a hard result here can be the set's fault as much as the
  boss's. The Kanto sets are built the player's way.
- **The samples are small and mixed.** Most fights were played a handful of
  times. The records span several team versions and bot fixes. A low rate
  across many battles, with the same Pokémon doing the damage each time, is
  the signal to trust.

## What patch 0022 changed, and how it played

The aim: story bosses are a challenge, not a headache. Each keeps its
threats but loses the combo that turned the fight on one setup turn. The
post-game second rounds and rematches keep the hard combos.

Each stage was played four times on the new teams, from the same save as
before, with one retry after a loss. Pryce, Proton and Petrel were also
played with `STORY_JITTER=600`, a random wait after the save loads. Without
it, those tries replayed the same battle move for move.

| Boss | What changed | Before | After | Ours fainted per win |
|---|---|---|---|---|
| Lance | Aerodactyl leads (Crunch for Curse); Gyarados fourth with a Sitrus Berry | 6 of 30 | 3 of 6 | 4.0 |
| Karen | Tyranitar: Ice Punch for Dragon Dance. Weavile: Razor Claw for Focus Sash | 3 of 26 | 2 of 6 | 5.0 |
| Clair | Gyarados and Kingdra get their own sets; Gabite loses Swords Dance | 2 of 11 | 2 of 6 | 3.5 |
| Koga | Ariados: Black Sludge for Focus Sash | 7 of 13 | 4 of 4 | 2.0 |
| Ariana, Radio Tower | Honchkrow: Sharp Beak for Scope Lens | 1 of 5 | 4 of 6 | 3.5 |
| Pryce | Jynx: Fake Out for Lovely Kiss | 1 of 3 | 8 of 8 | 3.2 |
| Proton, Slowpoke Well | A level higher; a Rattata added | 0 fainted | 4 of 4 | 1.2 |
| Petrel, Radio Tower | A level higher; Weezing leads; a Koffing with a Focus Sash | 0 fainted | 4 of 4 | 0.2 |

The before column counts every battle recorded before; the samples after
are small. Run `python3 balance.py --run rebalance` for the after table, or
`--exclude rebalance` for before. The records labelled `rebalance-0022-rocket`
are the final Proton and Petrel teams. The other `rebalance-0022` records for
those two come from a first draft that only raised levels.

What it shows:

- **Lance, Ariana, Pryce and Koga** now turn on the whole team, not on one
  Pokémon's first turn.
- **Karen and Clair** are still the hardest story fights, and still lose
  more than they win against the bot. Neither has one Pokémon sweeping any
  more: Tyranitar takes two of ours per battle, Gengar two or three. Clair's
  Gyarados and Altaria (Outrage, Sing) share the damage. The bot never
  switches or uses items, so a player should find both fair. If they need
  one more step: Gengar's Wise Glasses for a Black Sludge, and Altaria's
  Sing for Dragon Breath.
- **Proton in the Slowpoke Well** now takes one or two of ours.
- **Petrel** is still easy for a team with a Psychic type. The bot's
  Alakazam, or its Claydol, outspeeds every Koffing and knocks each out in
  one hit. Only a Pokémon that isn't Poison type would change that, at the
  cost of his all-Koffing gimmick.
- **The Kimono Girls** are left as they are, story flavour, not bosses.

## Results

These are the records from before patch 0022. Each row is one boss fight. "Ours fainted per win" counts how many of our
Pokémon fainted in the battles the bot won. The last column counts which of
the boss's Pokémon knocked ours out, over every battle of that fight.

| Boss | Where | Won | Ours fainted per win | Knocked ours out |
|---|---|---|---|---|
| Falkner | Violet Gym | 2 of 2 | 1.0 | Natu 2 |
| Silver | Azalea | 2 of 4 | 4.0 | Bayleef 15, Flaaffy 3 |
| Proton | Slowpoke Well | 1 of 1 | 0.0 | — |
| Bugsy | Azalea Gym | 1 of 1 | 4.0 | one each |
| Whitney | Goldenrod Gym | 4 of 7 | 3.0 | Dunsparce 11, Stantler 8, Miltank 6 |
| Silver | Burned Tower | 3 of 4 | 2.0 | Misdreavus 4, Sneasel 3 |
| Morty | Ecruteak Gym | 1 of 1 | 5.0 | Drifblim 3 |
| Chuck | Cianwood Gym | 1 of 1 | 4.0 | Heracross 2 |
| Jasmine | Olivine Gym | 1 of 1 | 3.0 | one each |
| Petrel | Rocket Hideout | 1 of 1 | 5.0 | Raticate 2 |
| Ariana | Rocket Hideout | 2 of 6 * | 1.5 | Ariados 4, Arbok 2 |
| Pryce | Mahogany Gym | 1 of 3 | 5.0 | Jynx 9, Mamoswine 4, Dewgong 3 |
| Proton | Radio Tower | 4 of 4 | 3.5 | Houndoom 5, Weezing 4 |
| Petrel | Radio Tower | 1 of 1 | 0.0 | — |
| Ariana | Radio Tower | 1 of 5 | 2.0 | Honchkrow 11 |
| Archer | Radio Tower | 2 of 4 | 2.5 | Crobat 5, Houndoom 4, Sneasel 4 |
| Silver | Goldenrod Underground | 1 of 1 | 2.0 | — |
| Clair | Blackthorn Gym | 2 of 11 | 3.5 | Gyarados 16, Gabite 8, Dragonair 8, Flygon 7 |
| Kimono Girls | Ecruteak dance theatre | 10 of 10 | 0.4 | Jolteon 2, Vaporeon 2 |
| Silver | Victory Road | 1 of 3 | 3.0 | Ampharos 3, Crobat 3 |
| Will | League | 15 of 19 | 2.7 | Espeon 15, Wobbuffet 12, Slowking 12 |
| Koga | League | 7 of 13 | 2.3 | Ariados 14, Crobat 14, Qwilfish 8 |
| Bruno | League | 6 of 8 | 3.3 | Annihilape 14 |
| Karen | League | 3 of 26 | 3.7 | Tyranitar 55, Gengar 35, Weavile 24, Houndoom 15 |
| Lance | League | 6 of 30 | 3.8 | Gyarados 49, Aerodactyl 41, Charizard 34, Dragonite 26 |

\* Four of the six Hideout Ariana battles are recorded as losses with only one
of ours fainted. That is the double battle beside Lance, from before the bot's
loss check was fixed. Read it as about even.

Some fights don't point at the boss:

- **The two Victory Road losses** came after the whole cave with no heal.
- **The Azalea rival's Bayleef** swept a party of Rock and Ground types. That
  says more about the party the bot had caught than about the rival.

## The fights to look at

Five fights stand out, ordered by how sure the data is. Two patterns explain
most of it:

- **A guaranteed setup turn.** A Focus Sash on a Swords Dance user, or
  Intimidate on a Dragon Dance user, lets it boost before anything can stop
  it.
- **The same set appearing twice.** Clair's Gyarados and Kingdra are Lance's,
  move for move, ten levels sooner.

### Lance: 6 of 30

**What happens:** Gyarados (Intimidate, Dragon Dance, Wacan Berry) leads. In
most losses it Dragon Danced and knocked out three or four of ours before
anything else of his moved. After that come:

- Aerodactyl, with Focus Sash and Curse, which is a second setup user.
- Charizard.
- The two Dragonites.

**Options, mildest first:**

1. Move Gyarados out of the lead, for example to fourth. He then can't set up
   on whatever leads against him, and the player has seen part of his team
   before it comes out.
2. Give Gyarados a Sitrus Berry in place of the Wacan Berry. Electric moves,
   the plain answer to it, then knock it out in one hit again.
3. Replace Dragon Dance with Thunder Wave or Ice Fang. Gyarados stays
   dangerous but stops snowballing.
4. Replace Aerodactyl's Curse with Rock Slide or Ice Fang. Keep the Sash or
   the setup move, not both.

My pick is 1 + 2. Lance keeps his signature Gyarados, and the fight no longer
turns on its first turn.

### Karen: 3 of 26

**What happens:** Tyranitar (Dragon Dance, Stone Edge, Crunch, Earthquake,
Chople Berry) did the most damage of any single Pokémon in the data: 55 of
ours. The Chople Berry takes the edge off a Fighting move, which is the usual
answer to it. After a Dragon Dance it outspeeds and knocks out everything.
Karen's other threats are:

- Gengar (Wise Glasses, Hypnosis).
- Weavile (Focus Sash, Swords Dance), another guaranteed setup.

**Options:**

1. Tyranitar: replace Dragon Dance with Pursuit or Ice Punch, and keep the
   Chople Berry. It is then a strong wall, not a sweeper.
2. Or keep Dragon Dance and swap the Chople Berry for Leftovers. A Fighting
   or Water move then knocks it out.
3. Weavile: replace the Focus Sash with Life Orb or Razor Claw, so a fast hit
   stops it before it sets up.
4. Gengar: Hypnosis to Destiny Bond or Thunderbolt, or keep Hypnosis and drop
   the Wise Glasses for a Black Sludge or Spell Tag.

My pick is 1 + 3.

### Clair: 2 of 11, before the heal

**What happens:** Clair's Gyarados and Kingdra are exactly Lance's sets.
Gyarados (Intimidate, Dragon Dance, Wacan Berry) did most of the damage: 16
of ours. Flygon and Gabite also carry setup moves (Dragon Dance and Swords
Dance). The bot lost all nine battles until the harness healed the party
before her, standing in for the potions a player would use after her gym
trainers. With the heal both teams won.

**Options:**

1. Give her Gyarados its own set, so the Champion's signature isn't seen ten
   levels early: Waterfall, Crunch, Ice Fang, Thunder Wave, and a Sitrus
   Berry. Do the same for Kingdra: drop Rain Dance for Dragon Pulse or Surf.
2. Keep one setup user in the team (Flygon's Dragon Dance), not three: Gabite
   loses Swords Dance for Fire Fang or Dragon Claw.

My pick is both: 1 and 2.

### Ariana in the Radio Tower: 1 of 5

**What happens:** Honchkrow (Super Luck, Scope Lens, Foul Play, Brave Bird)
knocked out 11 of ours. Super Luck and Scope Lens together add two critical
hit stages, so about half its hits are critical. That ignores our defence
boosts and its own attack drops, so the fight comes down to luck. The same
Pokémon at Lv. 40 (a Murkrow, Hideout) was fine.

**Options:**

1. Swap the Scope Lens for a Sitrus Berry or Sharp Beak. Its critical rate
   drops back to one stage.
2. Or change its ability from Super Luck to Insomnia.

My pick is 1.

### Pryce: 1 of 3

**What happens:** Jynx (Lovely Kiss, Wise Glasses, Ice Beam, Psychic) knocked
out 9 of ours. In one loss it took out all five of ours that were left. It
outspeeds most of a Lv. 42 party and puts the one that can hurt it to sleep.
Mamoswine (Curse) finishes the rest.

**Options:**

1. Replace Lovely Kiss with Fake Out or Ice Shard. Sleep then stays with
   Lapras's Sing, which is less accurate.
2. Or keep Lovely Kiss and swap the Wise Glasses for a Sitrus Berry.

My pick is 1. Three battles is a thin sample, though, so this is a lighter
call than the ones above.

## Worth watching

- **Koga, 7 of 13.** Ariados (Focus Sash, Swords Dance) and Crobat (Hypnosis)
  did most of it. It got much better once the team had held items and
  Bronzong. If Karen's Weavile loses its Sash, Ariados could lose its Sash
  too, to Black Sludge, for the same reason.
- **Whitney, 4 of 7.** Dunsparce (Serene Grace with Rock Slide and Glare)
  flinches or paralyses most of the time: 11 of ours. It is meant to be the
  gym's hard Pokémon, and 4 of 7 is a fair fight for the third gym. If it
  should be softer, swap Rock Slide for Ancient Power or Shock Wave.
- **Archer, 2 of 4.** Within range.

## Maybe too easy

- **The Kimono Girls** were all won at the first try, and three of them
  without one of ours fainting. They are story flavour for the Eeveelution
  theme, not serious bosses, so they stay as they are.
- **Petrel in the Radio Tower** fainted none of ours.
- **Proton in the Slowpoke Well** also fainted none of ours.

The rest of the gyms each have one win in one battle, with three to five of
ours fainted. That is about the hard-mode feel wanted, but one battle each is
a small sample.

## Post-game: Kanto, the second round, and Red

The bot healed before each of these fights and used the Kanto sets
(`team_sets.py`). These are one run each (`postgame-kanto` and `postgame-red`
in `results/battles.jsonl`).

| Fight | Tries | Ours fainted in the win | Note |
|---|---|---|---|
| Lt. Surge | 1 | 2 | |
| Sabrina | 1 | 4 | |
| Erika | 1 | 3 | |
| Misty | 1 | 4 | |
| Janine | 1 | 1 | |
| Brock | 1 | 1 | |
| Blaine | 1 | 2 | |
| Blue | 3 | | Softened after 8 losses: Gyarados has a Sitrus Berry and Ice Fang, not Mystic Water and Dragon Dance (patch 0023) |
| Will, Koga, Bruno, Karen (second round) | 1 each | | |
| Lance (second round) | lost 4 of 4 | | A peak fight: his combos stay on purpose |
| Red | 1 | 5 | Blissey was the last one standing |

Red's team, for the record of who fainted what: Lucario took Lapras, Tyranitar
took Charizard, Electivire took Blastoise, Salamence took Snorlax and Pikachu,
and Blissey took Venusaur after Gliscor fell.

## Johto and the League again, with teams built the player's way

The Johto and League sets were rebuilt the way the Kanto ones were: bulky
Pokémon that hit hard for neutral damage (Snorlax, Tyranitar, Gyarados,
Lanturn, Bronzong, Gardevoir) in place of the type-matchup picks
(`*_v2` in `team_sets.py`, chosen with `STORY_TEAM_<BOSS>=<boss>_v2`). The
checker now also makes sure a set's evolved Pokémon could have learned its
moves before evolving. Each stretch was run from the same saves as before,
healing before each boss, with up to five tries per stage and
`STORY_JITTER=600`. The records are `johto-v2` (the sets as they stand) and
`johto-v2-first` (the versions they replaced) in `results/battles.jsonl`.

| Boss | Before (the earlier sets, after patch 0022 where it changed them) | Player's-way sets | Changed on the way |
|---|---|---|---|
| Falkner, Bugsy, Whitney, Morty, Chuck, Jasmine | first try each | first try each | |
| Pryce | 8 of 8 | first try | Gyarados for Muk: with Muk, won on try 3, Mamoswine finishing both losses |
| Clair | 2 of 6 | first try | |
| Radio Tower and the Underground | Ariana 4 of 6 | every stage first try | Snorlax for Muk: the Underground rival's Mismagius beat the Muk set 4 of 5 |
| Will | 15 of 19 | first try in all 4 runs | |
| Koga | 4 of 4 | first try in all 4 runs | |
| Bruno | 6 of 8 | 1 of 5 | 0 of 5, 0 of 5 and 1 of 3 with the earlier versions |
| Karen | 2 of 6 | 1 of 3 | 1 of 2 with the version before |
| Lance | 3 of 6 | 0 of 5 | 0 of 5 with the version before |

The League set is now Snorlax, Tyranitar, Gardevoir, Lanturn, Azumarill and
Slowbro. It got there one swap at a time:

1. **Slowbro for Lanturn.** Bruno's Hitmonlee and Annihilape swept everyone
   but Gardevoir, and Bruno won 5 of 5.
2. **Azumarill for Walrein.** Annihilape, Ghost and Fighting with a Spell Tag,
   still won 5 of 5, since Slowbro doesn't resist its Ghost moves. With
   Azumarill Bruno fell on try 3, but with no Ice or Electric left Lance won 5
   of 5.
3. **Lanturn back, for Bronzong.** Lance still won 5 of 5, and Bruno fell
   only on try 5.

**Through Clair, the player's-way sets do as well as the type-matchup ones or
better.** The bosses that had needed several tries went down on the first.

**The League is the other way round.** Over Lance's ten losses, Dragonite took
22 of ours, Gyarados 19, Aerodactyl 11 and Kingdra 7. One bulky team can't
cover all five members the way a type-matchup team does: Bruno wants Fairy and
Psychic, and Lance wants Electric and Ice. As before, the bot never switches out
of a bad matchup and never uses items in battle, so a player would do better
here than these League numbers suggest.

### Lance softened (patch 0024)

As with Blue, Lance's Gyarados lost Dragon Dance for Ice Fang. His last
Dragonite lost it for Thunder Punch, and holds a Sitrus Berry in place of
Leftovers. His second round is unchanged. The League was played again on the
new build from the Victory Road save (`lance-0024` in `results/battles.jsonl`):

| Set | Lance before | Lance after |
|---|---|---|
| The earlier League set (Ampharos, Gardevoir, Bronzong, Jynx, Machamp, Gyarados) | 3 of 6 | 3 of 8 |
| The player's-way set | 0 of 10 | 0 of 7 |

The change made little difference. With no Dragon Dance, the rebuilt team
still lost each battle in 12 to 16 of Lance's moves. That is about one and a
half moves per KO, and Gyarados and the Dragonites took 2 or 3 of ours each. The earlier
set, built around type matchups, still wins about one in three. So the
rebuilt set lacks the damage and the Electric and Ice coverage this fight
needs. Dragon Dance was not the cause. Lance stays as he is now: winning about one in three
with a type-matchup team seems fair for the last story boss, and a player who
switches and uses items should do better than the bot.

## The bosses at a player's levels

Every run above swapped in a team at the boss's top level. `LEVEL_CURVE.md`
shows that a player who beats every trainer on the way, but doesn't grind,
arrives lower, even with double experience. So each Johto boss and Will were
played again with the team set to the even team's level (medium fast, the
low end) from that table. The bot's `STORY_LEVEL_<SET>=<level>` setting
devolves anything that evolves above that level, and drops moves it couldn't
know yet. These are the earlier type-matchup sets, from the same saves as
before, healing before each boss, with up to five tries and
`STORY_JITTER=600`. The records are `player-levels` in
`results/battles.jsonl`, with the team's level as `team_level`.

| Boss | Set's level before | Player's level | Before | At the player's level | Took the most of ours |
|---|---|---|---|---|---|
| Falkner | 14 | 8 | 2 of 2 | 0 of 5 | Natu 16, Murkrow 9 |
| Bugsy | 19 | 14 | first try | 1 of 3 | Scyther 7, Pineco 6 |
| Whitney | 24 | 18 | 4 of 7 | 0 of 5 | Miltank 13, Stantler 6, Dunsparce 6 |
| Morty | 29 | 25 | first try | first try | |
| Chuck | 34 | 31 | first try | 0 of 5 | Heracross 12, Hitmontop 7 |
| Jasmine | 38 | 32 | first try | 1 of 3 | Scizor 6 |
| Pryce | 42 | 37 | 8 of 8 | 0 of 5 | Mamoswine 13, Dewgong 8 |
| Radio Tower | 46 | 42 | Ariana 4 of 6 | stuck before Archer | a Koffing grunt in the Underground warehouse, 5 times |
| Clair | 47 | 45 | 2 of 6 | 0 of 5 | Altaria 11, Gyarados 9 |
| Will | 58 | 51 | 15 of 19 | 0 of 5 | Farigiraf 10, Espeon 9 |

**At the levels a player gets to, the bot loses almost every boss.** Only
Morty fell on the first try. Bugsy and Jasmine took three tries, and the rest
won five of five. The gap matters more than its size suggests. Chuck at 3
levels down and Clair at 2 went from wins to 0 of 5, because their teams'
aces (Heracross, Altaria and Gyarados) now outspeed and take two or three of
ours each. Before Falkner the gap is 6 levels, which no team of starters and
early catches makes up.

Some of this is the bot. It never switches out of a bad matchup and never
uses items in battle, and these sets were picked for the top level, not
for 3 to 7 levels under. But the same bot with the same sets won all but
Pryce, Clair and the League's harder fights at the top level, so what
changed is the level. A player who doesn't grind will find most Johto
bosses a wall, and needs the 600 to 1,000 wild KOs `LEVEL_CURVE.md` counts
to get past them.

### The bulky sets at a player's levels

The same runs with the sets built the player's way (`*_v2`), at the same
levels (`player-levels-v2`). Most taught moves drop out at these levels, so
the sets fight with their level-up moves, and the League's Tyranitar is a
Pupitar.

| Boss | Player's level | Type-matchup sets | Bulky sets | Took the most of ours |
|---|---|---|---|---|
| Falkner | 8 | 0 of 5 | first try | |
| Bugsy | 14 | 1 of 3 | first try | |
| Whitney | 18 | 0 of 5 | 0 of 5 | Miltank 17, Dunsparce 8 |
| Morty | 25 | first try | first try | |
| Chuck | 31 | 0 of 5 | 0 of 5 | Heracross 16, Poliwrath 8 |
| Jasmine | 32 | 1 of 3 | 0 of 5 | Skarmory 9, Steelix 8, Scizor 6 |
| Pryce | 37 | 0 of 5 | 0 of 5 | Mamoswine 15, Dewgong 5 |
| Radio Tower | 42 | stuck before Archer | every boss first try | |
| Clair | 45 | 0 of 5 | 1 of 5 | Flygon 11, Gyarados 4 |
| Will | 51 | 0 of 5 | 0 of 5 | Exeggutor 9, Espeon 7 |

**Bulk carried Falkner, Bugsy, the Radio Tower and (just) Clair.** Whitney,
Chuck, Jasmine, Pryce and Will still won every time. Their aces hit hard
enough to sweep a team a few levels down, however it's built.

### How far up the bulky sets need to be

Those five, and Clair, were played again with the bulky sets a level or two
higher (`player-levels-ladder`). The wild KOs are what `level_curve.py`'s
model says an even team of six (medium fast; medium slow in brackets) needs
on top of every trainer on the way, grinding in the stretch's grass.

| Boss | Their average | Lowest level won | Tries there | Wild KOs to get there |
|---|---|---|---|---|
| Whitney | 22 | 21 | first try | 95 (10) |
| Chuck | 32 | 32 | 1 of 5; first try at 33 | 54 (15) to 33 |
| Jasmine | 36 | 35 | 1 of 2 | 77 (67) |
| Pryce | 40 | 39 | 1 of 3 | 1 (0) |
| Clair | 45 | 46 | 1 of 4; first try at 47 | 0 |
| Will | 50 | 55 | first try; 0 of 5 at 53 | 439 (440) |
| Koga | 51 | 55 | 1 of 5 | |
| Bruno | 52 | not at 55 | 0 of 5 | |

**Through Clair the grind is fair.** The bot wins at or a level under each
boss's average, which costs at most about 100 wild KOs before a gym, and
none for Pryce and Clair.

**The League is the exception.** The bot needed 55, five over Will's average,
and still lost to Bruno there, as it did with this set at 58. Getting from
50 to 55 takes about 440 wild KOs. Most of that is because the
grass before the League is low: Routes 26 and 27 have Pokémon at 32 to 37,
which give a team at 50 little under the scaled formula. Some of it is the
bot: the League is where not switching costs it most.

**So the wild Pokémon before the League were raised (patch 0026).** Routes 26
and 27, Tohjo Falls and Victory Road go from Lv. 17-41 to 45-50, keeping
their order, with Pokémon past a level-up evolution appearing evolved. By
the same model, bringing a team from 50 to 55 there now takes about 145
wild KOs in place of about 490, and to Lance's average about 45 in place of
160. The Elite Four are unchanged.

**Checked in the game on v0.5.** From a fresh boot of the v0.5 build with the
test harness, `walk_test.py`'s wild and surf checks were run on the six
areas, ten wild Pokémon each:

| Area | Met | Matches the table |
|---|---|---|
| Route 26, walking | Sandslash 48, Raticate 48, Rapidash 49, Infernape 49 (8 met) | yes |
| Route 26, surfing | Tentacruel 48-49 | yes |
| Route 27, surfing | Tentacruel 46 | yes |
| Tohjo Falls, walking | Golbat 47, Raticate 47, Swampert 47 | yes |
| Victory Road 1F and 2F | Golbat 49, Graveler 49, Donphan 49, Metang 50, Onix 50 | yes |

On Route 27's grass and Victory Road 3F a trainer saw the player where the
test landed, and Tohjo Falls' water couldn't be reached from the bank it
tried; 3F has the same levels as 1F and 2F in the ROM's data. A party at
Lv. 50 on Route 27's grass, away from its trainers, beat a Lv. 48 Raticate
for 2,680 experience, exactly what `level_curve.py`'s formula gives, so the
grind numbers above hold in the game. A longer grind there wasn't
measured: the harness's party fainted to a Lv. 48 Quagsire, and it can't
send in the next Pokémon.

## Does the bot switch or use items?

The bot gives the player's side the game's own trainer AI, with the expert
flags. That AI can switch, and it uses items from its trainer's four item
slots. The player's slots are empty, so `STORY_BATTLE_ITEMS` now fills them
before each trainer battle. Each battle's record also lists the player's
switches and the items used.

Bruno was played with the bulky League set at Lv. 55, from the save after
Koga: ten battles carrying nothing, and seven carrying three Hyper Potions
and a Full Heal. **The AI never switched and never used an item.** All 17
were lost. Its switching is the original game's, which acts only in
corner cases. Its items, by the Gen 4 rules, are only used at a quarter of
the Pokémon's HP or less, a window our Pokémon at these levels mostly skip
from one hit to the next. So the bot still plays like a player who never
switches or heals, and the League numbers above are harsher than a
player's would be. To change that, the bot has to make those choices
itself, through the battle menus.

## The bot playing its own turns

So now the bot does. With `STORY_SMART=1` it keeps the player's own command
menu, party screen and bag instead of handing them to the AI. Each turn it
reads both Pokémon from the battle's data, and `smart.py` chooses one of
three things:

- **Heal:** at 40% HP or under it uses a potion from the bag, at most twice
  on each Pokémon. The bag's potion is stocked to six of what a player would
  have by then: Potions under Lv. 15, Super Potions under 35, Hyper Potions
  after. This is test harness only, like the heal before a boss.
- **Switch:** it switches when the foe's types hit its Pokémon super
  effectively, none of its moves hit back super effectively, and a teammate
  takes the foe's types for half or less. That teammate comes in; it never
  switches two turns running, and at most three times a battle.
- **Fight:** otherwise it picks Fight, and the trainer AI picks the move as
  before.

After a faint it sends in the teammate the foe hurts least. Everything else
is as before: the same saves, the bulky sets at a player's levels, a heal
before each boss, up to five tries, and `STORY_JITTER=600`. The records are
`player-levels-smart` in `results/battles.jsonl`.

| Boss | Team's level | Plain turns (the AI's) | Smart turns | Took the most of ours |
|---|---|---|---|---|
| Whitney | 18 | 0 of 5 | 0 of 5 | Miltank 21, Furret 6 |
| Chuck | 31 | 0 of 5 | 1 of 4 | Heracross 10, Poliwrath 7 |
| Jasmine | 32 | 0 of 5 | first try | |
| Pryce | 37 | 0 of 5 | first try | |
| Clair | 45 | 1 of 5 | first try | |
| Will | 51 | 0 of 5 | 0 of 5 | Espeon 11, Exeggutor 6 |
| Bruno | 55 | 0 of 15 | first try | |

**Playing its own turns, the bot beats five of the seven.** Pryce, Clair and
Bruno fell on the first try, and Chuck on the fourth. Jasmine fell on the
first try after one fix: in an earlier run the bot's own switch pressed just
above the Shift button and stalled after three losses. Almost all of the
gain is from potions, which the bot used two to four times in each win. It
switched once in all these battles, Gyarados out for Quagsire against
Jasmine's Magneton. With these teams a teammate that resists the foe's types
is rarely left.

**Two still win every time.**
- **Whitney:** at Lv. 18 the team is six under her top level. The heals
  bought little: her Miltank took 21 of ours over five battles, and the team
  knocked out at most two of hers. At Lv. 21 the plain bot already beat her
  on the first try (above). Patch 0027 makes those levels about 22 wild
  battles away, so the fair test is the level after a short grind.
- **Will:** at Lv. 51 his Espeon and Exeggutor still swept the team. The plain
  bot needed Lv. 55 for him, and patch 0026 puts that about 145 wild battles
  from where the team arrives.

So the losses at a player's levels were mostly the bot's, not the bosses'. A
player who heals beats most bosses at the level they arrive at, and needs a
short grind for Whitney and the League.

### Whitney and the League after a short grind

Both again with smart turns: Whitney at Lv. 21, about 22 wild battles away
since patch 0027, and the League at Lv. 53, about 75 wild battles away
since patch 0026.

| Boss | Team's level | Smart turns | Took the most of ours |
|---|---|---|---|
| Whitney | 21 | 1 of 5 | Stantler 11, Miltank 7 |
| Will | 53 | 1 of 2 | Exeggutor 4 |
| Koga | 53 | 1 of 3 | Muk 5, Qwilfish 4 |
| Bruno | 53 | first try | |
| Karen | 53 | first try | |
| Lance | 53 | 0 of 5 | Gyarados 14, Dragonite 10, Aerodactyl 4 |

**After a short grind the Elite Four fall, and Whitney does on the last of
five tries.** Lance doesn't. The first run reached him, but a switch that
didn't go through left the bot's party order wrong, and it stalled there.
After that fix, Lance was played five times from the save after Karen and
won every one.

That matches the bulky League set's record against him: 0 of 10 at Lv. 58
(above), against 3 of 8 for the type-matchup set. The set lacks the Electric
and Ice coverage his Gyarados and Dragonites call for, and Lv. 53 is two
under his lowest (55). A player picking a team for Lance would bring that
coverage, so this is a test of the set more than of Lance.

**With the type-matchup League set (Ampharos, Gardevoir, Bronzong, Jynx,
Machamp, Gyarados), Lance still wins.** The same League at Lv. 53, smart
turns:

| Boss | Type-matchup set | Bulky set (above) | Took the most of ours (type-matchup) |
|---|---|---|---|
| Will | first try | 1 of 2 | |
| Koga | first try | 1 of 3 | |
| Bruno | first try | first try | |
| Karen | 1 of 4 | first try | Gengar 15 |
| Lance | 0 of 5 | 0 of 5 | Gyarados 11, Aerodactyl 7, Dragonite 7 |

Against Lance the type-matchup set knocked out two or three of his six each
time, though it used 23 potions over the five battles. (Its first run
stalled at Karen on a move to learn after a level-up, a bot gap since
fixed, and Karen and Lance were played again from the save after Bruno.)
The plain bot with this set at Lv. 58, his top level, won 3 of 8. So at the
level a short grind brings, both sets lose every time to Lance, and he is
the one boss the numbers still put out of line. Getting to Lv. 58 before
him is about 170 wild battles on top of the trainers, by `level_curve.py`'s
model with patch 0026. Lance stays as he is: he is meant to be the hardest story boss,
and he is beatable after that longer grind.

Whitney at 1 of 5 is harder than the plain bot's first-try win at the same
level. That was one run, with `STORY_JITTER` changing every battle, so
neither result says much alone; Stantler and Miltank remain her threats.

## The whole story with smart turns

On the v0.9 build with the test harness, from a fresh boot, the bot played the story with smart turns and
the bulky sets at the levels a short grind brings each boss to (falkner_v2 8, bugsy_v2 14, whitney_v2 21,
morty_v2 25, chuck_v2 34, jasmine_v2 32, pryce_v2 37, radio_tower_v2 42, clair_v2 45, elite_four_v2 53). Its potions are six of
what a player would have by then, kept in the bag. The sets change only at the heals before bosses, so two
story fights in between met the last boss's set at that boss's level; for those the run re-levelled the
party first (`STORY_SWAP_<STAGE>=set:level`): the Azalea rival met the Bugsy set at 18 and Petrel in the
Rocket Hideout the Pryce set at 36, each one under the opponent's average. It played through to Lance,
346 battles and 324 won. Records: run label `full-story-smart` (League fights carry the team's `level`).

| Fight | Team's level | Result | Took the most of ours |
|---|---|---|---|
| Falkner, Proton (Slowpoke Well), Bugsy | 8, 14, 14 | each first try | |
| Rival, Azalea | 18 | first try | |
| Whitney | 21 | first try | |
| Rival, Burned Tower | 25 | second try | Sneasel, Golbat, Misdreavus |
| Morty | 25 | second try | Gengar |
| Chuck | 32 | 0 of 5 | Heracross, Poliwrath |
| Chuck | 34 | first try | |
| Jasmine | 32 | first try | |
| Petrel, Rocket Hideout | 32 (the Jasmine set) | 0 of 5 | Raticate 11, Weezing 9, Golbat 7 |
| Petrel, Rocket Hideout | 36 | first try | |
| Pryce | 37 | third try | Mamoswine, Jynx |
| Radio Tower: rival, Petrel, Proton, Ariana, Archer | 42 | each first try | |
| Clair | 45 | first try | |
| Rival, Victory Road | 53 | first try | |
| Will | 53 | first try | |
| Koga | 53 | second try | Muk, Crobat |
| Bruno | 53 | 0 of 5 | Hitmonlee, Annihilape |
| Bruno | 55 | second try | Annihilape, Machamp |
| Karen | 55 | second try | Houndoom |
| Lance | 55 | 0 of 5 | Dragonite 13, Gyarados 10, Aerodactyl 4 |

**A player who heals and grinds a little should get through Johto.** Every gym fell at the levels the model
gives after a short grind, Chuck at 34, his top level, rather than 32. Two places stand out:

- **Chuck** beat the bot all five times at 32 and lost on the first try at 34. His Heracross and Poliwrath are the hardest pair in mid-Johto
  for these sets; a player wants Flying or Psychic for them, or two more levels.
- **Petrel in the Rocket Hideout** won every time against a team at the last gym's level: his team (36-39) is
  four to seven over Jasmine's set at 32. A player coming from Jasmine meets him well under, with only the
  Lake of Rage and Route 43 to grind on. One under his average, he fell first try.

Both stay as they are: a little levelling gets past each, and that is what a player would do.

**The League goes as it did when played on its own, except Bruno.** Will and Koga fell at 53, as before.
Bruno, a first-try win at 53 when the League was played alone, won all five here: his Hitmonlee and
Annihilape swept the set each time, and the bot spent 15 potions over the five. That earlier win came before
the bot's potion stocking was fixed (see below), which may have affected it, so this result is the one to
go by. His team is Lv. 51-53, so the set lost five times at his top level. Two levels over it, at 55
(Pupitar has evolved into Tyranitar there), he fell on the second try. Karen then fell on the second, and
Lance won all five at 55, as he did at 53, with Dragonite and Gyarados taking most of the team.

So Bruno is the hardest of the four for this set, harder than Chuck: Chuck fell at his own top level,
Bruno only two over his. Hitmonlee (Focus Sash, Swords Dance) and Annihilape (Fighting and Ghost, so Slowbro
resists only half of it) are why; a player would bring Psychic or Flying for them. Bruno stays as he is: two
levels gets past him, as a little levelling does for Chuck and Petrel. Lance is still the one
boss well out of reach after a short grind; that was decided earlier, and he stays as he is.

The first try at the League stopped before Victory Road: a current at Tohjo Falls pushed the player back,
and the bot tried the same move forever. The bot now walls off a move that keeps putting it back where it
was, and slides down waterfalls by surfing into them.

Bot gaps found and fixed on the way: room for the Mystery Egg with a party of six; party writes that came out
scrambled (a Bad Egg in battle); potions stocked only in the game's own bag (an earlier search through memory
was writing to anything shaped like a bag slot, and corrupted memory); Cianwood's sand read as a message box;
a screen fading to white during a scene; KOs logged from a battle's memory after it was let go.

## The post-game at a player's levels, with smart turns

The post-game, played on from the save before Lance in the run above, with smart turns and the Kanto sets
(`team_sets.py`) at the levels `level_curve.py` gives (LEVEL_CURVE.md, "The post-game"): the gyms after
the short grind before Lt. Surge, and the second round and Red at each one's average, the levels the long
grind on Mt. Silver brings. Where a fight was lost five times, it was played again a step higher, as for
Chuck and Bruno. 199 battles, 161 won. Records: run label `kanto-smart`, each fight with the team's
`level`.

| Fight | Team's level | Result | Took the most of ours |
|---|---|---|---|
| Lance (to get into the post-game), type-matchup League set | 58 | 0 of 5 | Gyarados 11, Dragonite 6, Charizard 5 |
| Lt. Surge, Sabrina, Erika | 62, 64, 65 | each first try | |
| Misty, Janine, Brock, Blaine | 68, 71, 72, 73 | each first try | |
| Blue | 74 | second try | |
| Will, second round | 78 | fifth try | Xatu 18 |
| Koga, second round | 79 | second try | |
| Bruno, second round | 80 | 0 of 5 | Machamp 16, Hitmonlee 7, Annihilape 6 |
| Bruno, second round | 82 | first try | |
| Karen, second round | 82 | 0 of 5 | Umbreon 11, Tyranitar 7, Spiritomb 5 |
| Karen, second round | 84 | second try | |
| Lance, second round | 88 | 0 of 5 | Garchomp 18, Dragonite 5 |
| Lance, second round | 95 | 0 of 5 | Garchomp 10, Dragonite 7, Salamence 7 |
| Lance, second round, with the Red set | 95 | 0 of 5 | Garchomp 19, Aerodactyl 5 |
| Red | 93 | second try | |

**Kanto's gyms are where they should be.** All eight fell at the levels Kanto's own trainers bring a team
to, seven on the first try and Blue on the second.

**The second round is a step up, as meant.** At each member's average Will fell on the fifth try and Koga on
the second, and Bruno and Karen won every time; at their top levels (82, 84) both fell, Bruno first try.
That is the same pattern as Chuck and Johto's Bruno: a little more levelling gets past them.

**Lance's second round is out of line.** He won all fifteen: at his top level (88), and at 95 with both the
second-round set and the Red set, seven levels over him. His Garchomp (Swords Dance, Outrage with a Dragon
Fang, Jolly) took three or four of ours in most of them. To go on to Red, the bot was let past him at 100.
His team is meant as a peak fight, but Red, played at his average (93), fell on the second try,
so the second-round Lance is now harder than Red.

### Lance's second-round Garchomp without Swords Dance (patch 0031)

Garchomp has Crunch in its place. Played again from the save after Karen, with the second-round set and smart
turns (records: `lance2-garchomp`):

| Team's level | Before | After |
|---|---|---|
| 88 (his top) | 0 of 5, Garchomp taking 18 of ours | 0 of 5, Garchomp 9, Kingdra 8, Charizard 7 |
| 95 | 0 of 5 | first try |

At his own top level he still wins, now with his whole team rather than one Pokémon; a few levels over him,
which the long grind on Mt. Silver brings on the way to Red (93), he falls. That puts him back under Red,
as the peak before the last fight.

**Lance in the first round, at his top level (58), won all five against the type-matchup set too**, where
the plain bot had won three of eight. Lance stays as he is (above); at 62 the set beat him first try.

Bot gaps found and fixed on the way: off the S.S. Aqua the player can land across the port building from its
door; a party list that reads as the command menu (its red cursor sits where the Fight button's red is
read); a Pokemon an Explosion knocked out read as healthy; the offer to switch as the opponent sends in its
next; Route 2's eastern strip, which has no way south; Elm's and Oak's scenes now and then not starting with
the menu left open; and the bot going back and forth on Route 27's water.

## The Gym Leader rematches

The sixteen rematch teams (Lv. 75-86) had never been played. The game holds them at the Fighting Dojo on
given days once each leader's number is in the Pokégear, which the story bot has no stages for, so
`rematch_test.py` starts each battle from the harness instead, with the second-round set (`elite_four_2`:
Tyranitar, Scizor, Togekiss, Lapras, Alakazam, Snorlax) written over the party as before a boss, smart turns,
and up to five tries. First at each team's average level, then, for those that won all five, at its top
level. 80 battles, 13 won. Records: run label `rematches-smart`, each with the team's `level`.

| Leader | Their levels | At their average | At their top | Took the most of ours |
|---|---|---|---|---|
| Whitney, Erika, Janine, Blaine | 76-83 | first try each | | |
| Jasmine, Brock | 77-83 | second try | | |
| Bugsy | 75-78 | fourth try | | Kleavor 15 |
| Falkner | 75-78 | 0 of 5 | first try | Staraptor, Gliscor, Togekiss |
| Pryce, Chuck, Lt. Surge, Blue | 77-86 | 0 of 5 | first try each | Walrein; Poliwrath, Lucario; Electivire; Rhyperior, Tyranitar |
| Morty | 76-79 | 0 of 5 | third try | Gengar, Mismagius |
| Clair | 79-82 | 0 of 5 | 0 of 5 | Garchomp 26, Kingdra 24 |
| Sabrina | 79-82 | 0 of 5 | 0 of 5 | Gallade 29, Gardevoir, Slowking |
| Misty | 80-83 | 0 of 5 | 0 of 5 | Milotic 19, Gyarados 14, Politoed 13 |

**Thirteen of the sixteen fall to the one set by their top level**, as the second round's members do. A
player picks a team for each leader, and this set is the same against all sixteen, so it is a hard test.

**Clair, Sabrina and Misty beat it at their top level too.** Clair's Garchomp has the set Lance's second-round
Garchomp had before patch 0031 (Swords Dance, Outrage with a Dragon Fang), and with Kingdra it took most of
the team. Sabrina's Gallade (Sacred Sword through Tyranitar and Snorlax) and Hypnosis on three of her six
did the same, and Misty's Milotic, Gyarados and Politoed took most of it in her fights.

### The three without the piece that carried them (patch 0034)

Clair's Garchomp has Crunch in place of Swords Dance; Sabrina's Gardevoir has Calm Mind and her Gallade Night
Slash in place of Hypnosis; Misty's Milotic has Recover in place of Hypnosis and her Gyarados Ice Fang in
place of Dragon Dance. Played again the same way (records: `rematches-0034`):

| Leader | Team's level | Before | After |
|---|---|---|---|
| Sabrina | 82 (her top) | 0 of 5 | second try |
| Misty | 83 (her top) | 0 of 5 | first try |
| Clair | 82 (her top) | 0 of 5 | 0 of 5, Garchomp 9, Kingdra 7, Salamence 5 |
| Clair | 84 | | 0 of 5, Garchomp 11, Kingdra 9, Salamence 5 |

Sabrina and Misty are now in line with the rest. Clair still beat the set two levels over her: her team is
all Dragons, two of them (Flygon, Dragonite) with Dragon Dance and Kingdra with Rain Dance and Swift Swim.

So her Flygon has Stone Edge and her Dragonite Fire Punch in place of Dragon Dance too (also patch 0034).
At her top level (82) she still won all five (records: `rematches-0034-clair`), and the set got no
further into her team: two to four of her six down a battle, against three to five before. Kingdra (Rain
Dance, Swift Swim, Leftovers, her ace) took the most, 10, then Dragonite 7 and Garchomp 6.

Clair stays as she is now, the hardest of the rematches: the one set here has no answer to Dragons, a player
can bring Ice moves for her, and the rematches are optional.

## The rival in the post-game

His Mt. Moon fight (Lv. 63-66) and his Indigo Plateau rematch (73-76), each in three versions by the
player's starter, and the tag battle in Dragon's Den, where he and the player take on Lance and Clair, had
never been played. `rematch_test.py` played them with smart turns, up to five tries: Mt. Moon with the Brock
set at his average (64), Indigo Plateau with the Blue set at his average (74), and the tag battle with the
second-round set at 81, the average of Lance's tag team (the harness's new tag-battle mode starts it). 24
battles. Records: run label `rival-postgame-smart`.

| Fight | His ace (your starter) | Team's level | Result | Took the most of ours |
|---|---|---|---|---|
| Mt. Moon | Meganium (Totodile) | 64 | first try | |
| Mt. Moon | Typhlosion (Chikorita) | 64 | second try | |
| Mt. Moon | Feraligatr (Cyndaquil) | 64 | second try | |
| Indigo Plateau | Meganium (Totodile) | 74 | second try | |
| Indigo Plateau | Typhlosion (Chikorita) | 74 | fourth try | Tyranitar, Crobat |
| Indigo Plateau | Feraligatr (Cyndaquil) | 74 | 0 of 5 | Ampharos 10, Mismagius 7 |
| Indigo Plateau | Feraligatr (Cyndaquil) | 76 (his top) | 0 of 5 | Feraligatr 13 |
| Dragon's Den, with each of his three teams | | 81 | first try each | |

**All but one fall where they should.** The exception is the Indigo Plateau rival for a player who chose
Cyndaquil: his Feraligatr (Swords Dance, Aqua Tail with Mystic Water) beat the Blue set at his top level too,
where the other two versions, with Meganium and Typhlosion, fell.

So his Feraligatr, at Mt. Moon and Indigo Plateau, has Ice Punch in place of Swords Dance (patch 0036), as the
other bosses' set-up moves came off. Played again with the Blue set (records: `rival-0036`), he fell on the
first try at his average (74) and on the third at his top (76).

## Something else found

In `guide/BOSSES.md`, a few rows were broken: the item, moves and nature ran
together. The guide's report writer gave the item 14 characters, and Never
Melt Ice has 15. That is fixed, and the tables regenerated.

## Bruno and Karen made gentler (patch 0051)

The full story regression for v1.13 ran with smart turns and the sets built the player's way
(`STORY_TEAM_*=*_v2`). At Lv. 55, Bruno beat the Elite Four set five times out of five, and Karen five out of
five once Bruno was passed at Lv. 58. Over every earlier run the record was about 1 of 11 at Bruno and 1 of 7
at Karen, against players who arrive at 51-53.

- **Bruno:** Annihilape (Ghost and Fighting, Spell Tag) took the Psychic answers out every time, and the rest
  of his Fighting types finished the team.
- **Karen:** her Tyranitar beat our Tyranitar and Snorlax, and Gengar our Lanturn and Slowbro, in every loss.

So Annihilape became Poliwrath (Waterfall, Brick Break, Earthquake, Hypnosis), Gengar became Spiritomb
(Shadow Ball, Dark Pulse, Psychic, Confuse Ray) and Tyranitar became Absol (Night Slash, Megahorn, Stone Edge,
Sucker Punch; no Swords Dance). The second round keeps the originals.

| Fight | Before (Lv. 55) | After (Lv. 55) |
|---|---|---|
| Bruno | 0 of 5 (won at 58, first try) | second try |
| Karen | 0 of 5 | first try |

Lance, kept as he is, beat the set five times at Lv. 55, as before: his Gyarados took five of ours in the
first loss. The guide's "over 58" still stands for him.

## Nuzlocke runs, and Falkner's Noctowl (patch 0052)

`nuzlocke.py --fight` played 20 seeded Nuzlocke runs through the bosses: each area's first encounter rolled
and caught (or missed), a team drafted from what was alive for each boss at its top level, smart turns, and
every Pokemon that fainted gone for good. Route trainers, rivals and executives are not played, so these
deaths are a floor.

| Boss | Runs reaching it | Ended there | Deaths per run | Took the most |
|---|--:|--:|--:|---|
| Falkner | 20 | 5 | 3.5 | Noctowl 51, Murkrow 19 |
| Bugsy | 15 | 1 | 1.3 | Scyther 14 |
| Whitney | 14 | 1 | 1.9 | Stantler 14, Miltank 10 |
| Morty | 13 | 3 | 3.2 | Mismagius 15, Gengar 12 |
| Chuck | 10 | 2 | 3.3 | Heracross 13, Hitmontop 9 |
| Jasmine | 8 | 4 | 4.9 | Scizor 14, Magneton 12 |
| Pryce | 4 | 3 | 5.5 | Lapras 8, Jynx 6 |
| Clair | 1 | 1 | 6.0 | Flygon 5 |

No run beat Lance. Noctowl's Roost, Reflect and Sitrus Berry outlasted what a first-badge box holds, so two
changes were played on the same 20 seeds:

| Falkner's last Pokemon | Runs ended at Falkner | Deaths there per run | Its KOs |
|---|--:|--:|--:|
| Noctowl: Confusion, Peck, Roost, Reflect, Sitrus Berry (before) | 5 | 3.5 | 51 |
| Noctowl: Confusion, Peck, Growl, Tackle, Oran Berry (kept) | 4 | 2.4 | 28 |
| Staravia Lv. 14: Wing Attack, Quick Attack, Growl, Tackle, Intimidate, Sitrus Berry | 6 | 2.6 | 30 |

The Staravia, frailer but harder hitting, took as many lives. The runs that still end at Falkner are boxes
with nothing for Flying types; past him, both runs reached Pryce at best, the deaths mounting from Morty on.
The story bot's own team set (falkner_v2 at Lv. 8) beat the new Falkner on its first try, two of ours fainting
to Noctowl.


## Nuzlocke, the late bosses each on their own (`--fresh`)

The permadeath runs never got past Clair, so `nuzlocke.py --fight --fresh --from Jasmine` fought each boss from
Jasmine to Lance with a team drafted from the whole box caught by then, as if no one had died before it; a loss
did not end the run. Twenty seeds, 160 fights, on the v1.14 test build.

| Boss | Wins | Deaths per fight | Deaths in a win | Top killer's share | Took the most |
|---|--:|--:|--:|--:|---|
| Jasmine | 14 of 20 | 3.5 | 2.5 | 37% | Magneton 26, Scizor 23, Steelix 18 |
| Pryce | 6 of 20 | 5.4 | 4.0 | 43% | Lapras 46, Mamoswine 25, Jynx 20 |
| Clair | 14 of 20 | 4.5 | 3.8 | 27% | Gabite 24, Gyarados 21, Flygon 18 |
| Will | 12 of 20 | 3.9 | 2.4 | 29% | Xatu 22, Espeon 14, Slowking 12 |
| Koga | 17 of 20 | 3.8 | 3.4 | 29% | Weezing 22, Muk 20, Crobat 16 |
| Bruno | 16 of 20 | 3.6 | 3.0 | 32% | Steelix 23, Hitmonchan 19, Hitmonlee 13 |
| Karen | 11 of 20 | 4.8 | 3.9 | 36% | Weavile 35, Absol 19, Honchkrow 17 |
| Lance | 7 of 20 | 5.5 | 4.6 | 40% | Dragonite 44, Kingdra 30, Charizard 18 |

Where one Pokemon takes 40% or more of the lives (Pryce's Lapras, Lance's Dragonites) the boss is the likelier
cause; where the deaths spread over three or four (Clair, Will, Koga) the bot's play is. The Lapras's Thunderbolt
and Sing beat the Gyarados, Kingler and Ampharos most drafts bring to Pryce.

## Pryce's Lapras and Karen's Weavile made gentler (patch 0053)

Pryce's Lapras loses Thunderbolt and Sing for Body Slam and Mist; Karen's Weavile, which had picked its own moves
with Swords Dance among them, gets Knock Off, Ice Punch, Poison Jab and Quick Attack. Their second rounds keep the
full sets. The same twenty seeds as above, `--fresh --only Pryce,Karen,Lance`:

| Boss | Wins before | Wins after | Deaths per fight | Took the most, after |
|---|--:|--:|--:|---|
| Pryce | 6 of 20 | 11 of 20 | 5.4 → 4.5 | Mamoswine 32, Jynx 22, Lapras 16 |
| Karen | 11 of 20 | 12 of 20 | 4.8 → 4.8 | Weavile 26, Absol 21, Spiritomb 17 |

Lapras went from 46 lives to 16, and no one of Pryce's now takes more than a third. Karen wins about as often,
but her deaths spread over three Pokemon instead of falling on Weavile. The story bot beat Pryce and Karen on its
first try with both changes.

Lance's first Dragonite without Roost and the second with Dragon Claw in place of Outrage was tried in the same
runs and made him harder: 2 wins of 20, Dragonite 48 lives. Outrage locks the Dragonite in and confuses it, which
the drafts could play around; Dragon Claw has no such cost. Lance is not changed by this patch.

## Lance, five ways (v1.15 leaves him as he is)

The same twenty seeds, `--fresh --only Lance`, against five versions of his team:

| Lance | Wins | Deaths per fight | Took the most |
|---|--:|--:|---|
| As he is | 7 of 20 | 5.5 | Dragonite 44, Kingdra 30, Charizard 18 |
| First Dragonite without Roost (Wing Attack) | 5 of 20 | 5.5 | Dragonite 42, Gyarados 26, Kingdra 25 |
| That, and Dragon Claw for the second's Outrage | 2 of 20 | 5.8 | Dragonite 48, Kingdra 30, Charizard 17 |
| Both Dragonites two levels lower (55, 56) | 5 of 20 | 5.5 | Dragonite 42, Kingdra 23, Gyarados 21 |
| Both Dragonites with an Oran Berry | 4 of 20 | 5.7 | Dragonite 54, Gyarados 22, Kingdra 22 |
| A Flygon (Lv. 57) for the first Dragonite | 5 of 20 | 5.4 | Dragonite 31, Flygon 25, Kingdra 21 |

Over the 120 fights a seed won against one version and lost to the next with no pattern, so twenty fights cannot
tell two or three wins apart. Only Dragon Claw stood out, the wrong way: Outrage's lock and confusion are what
the drafts play around. Taking a Dragonite out moved its share to the Flygon. The deaths fall on the whole team
against what a Nuzlocke draft has by then, and the story bot beats him at its first try, so he stays the hardest
fight of the League.

## A full Nuzlocke on v1.15

`nuzlocke.py --fight` from the bedroom, permadeath across the run, the same twenty seeds as before, on a v1.15
build with the test harness (its trainer data is v1.15's).

| Run ended at | Before the Noctowl change | Patch 0052 | v1.15 |
|---|--:|--:|--:|
| Falkner | 5 | 4 | 0 |
| Bugsy | 1 | 4 | 2 |
| Whitney | 1 | 1 | 2 |
| Morty | 3 | 3 | 2 |
| Chuck | 2 | 3 | 2 |
| Jasmine | 4 | 1 | 4 |
| Pryce | 3 | 4 | 6 |
| Clair | 1 | 0 | 2 |
| Runs reaching Pryce | 4 | 4 | 8 |

| Boss | Runs reaching it | Deaths per run | Took the most |
|---|--:|--:|---|
| Falkner | 20 | 2.0 | Noctowl 25, Murkrow 15 |
| Bugsy | 20 | 1.6 | Scyther 27, Yanma 4 |
| Whitney | 18 | 2.1 | Stantler 18, Miltank 12 |
| Morty | 16 | 2.8 | Mismagius 23, Drifblim 10 |
| Chuck | 14 | 2.9 | Heracross 18, Hitmontop 11 |
| Jasmine | 12 | 3.8 | Scizor 22, Steelix 11 |
| Pryce | 8 | 5.6 | Jynx 14, Mamoswine 12, Sneasel 8 |
| Clair | 2 | 6.0 | Gyarados 6, Altaria 3 |

No boss before Jasmine ends more than two runs in twenty. No run got past Clair.

### Jasmine to Pryce

The runs that reach Pryce still have about 18 Pokemon alive (14 to 20), so it is not the box's size. It is what
is left in it: by the draft's own score, the team drafted against Pryce in a full run is about 85% of the one the
same seed drafts with nobody dead (`--fresh`), and the fresh drafts beat this Pryce 11 times in 20. The Pokemon
the draft leans on early are the ones lost: the Gyarados line died in 16 of the 20 runs, 13 of them to Whitney,
and Weezing, Crobat, Espeon and the starter seldom reach Pryce.

Between the two gyms the rules give five new encounters, and one of them is nearly always spent:

| Area | Before | What it gives (first met, share) |
|---|---|---|
| Whirl Islands | Jasmine | Krabby 51%, Zubat 30%, Seel 14%, Golbat 5% (often a dupe) |
| Route 42 | Pryce | Mankey 31%, Mareep 30%, Spearow 10%, Numel 10%, Flaaffy, Seviper, Bulbasaur |
| Mt. Mortar | Pryce | Zubat 61%, Machop 20%, Rattata 13%, Geodude 5% (the entrance; Rhyhorn, Makuhita, Larvitar, Riolu, Aron and Croagunk are deeper in) |
| Route 43 | Pryce | Flaaffy 32%, Girafarig 30%, Pidgeotto 13%, Noctowl, Castform, Mime Jr., Charmander |
| Lake of Rage | Pryce | surfing only: Magikarp 90%, Gyarados 10%, a dupe in all 8 runs that got there |

Those catches count: without the three from Route 42, Mt. Mortar and Route 43, the Pryce drafts score about 3.8
instead of 4.9. Machop, Mankey, Numel and Geodude are what Pryce's Ice types fear.

## Full Nuzlocke runs with patch 0054, and with the bot's new items

Two more full runs on the same twenty seeds, on a v1.15 build with patch 0054 (more to meet at Mt. Mortar's
entrance and on Lake of Rage):

- **0054, old bot**: the bot as for v1.15 (potions by level, no cures; a dupe rolled again up to ten times, then
  the area given up).
- **0054, new bot**: the potions the marts sell by the badges (Super from one, Hyper from four, Max from six), the
  status cures (one-status heals, then Full Heals from four badges), and the dupes clause to the end: a dupe is
  met again, by any way and part of the area, until one is new.

| Run ended at | v1.15 | 0054, old bot | 0054, new bot |
|---|--:|--:|--:|
| Falkner | 0 | 4 | 4 |
| Bugsy | 2 | 1 | 4 |
| Whitney | 2 | 0 | 0 |
| Morty | 2 | 3 | 5 |
| Chuck | 2 | 4 | 2 |
| Jasmine | 4 | 4 | 2 |
| Pryce | 6 | 1 | 3 |
| Clair | 2 | 3 | 0 |
| Runs reaching Pryce | 8 | 4 | 3 |
| Runs reaching Clair | 2 | 3 | 0 |

| Boss | Took the most, 0054 old bot | Took the most, 0054 new bot |
|---|---|---|
| Falkner | Noctowl 30, Murkrow 18 | Noctowl 36, Murkrow 16 |
| Bugsy | Scyther 21 | Scyther 33 |
| Whitney | Miltank 20, Stantler 10 | Stantler 14, Miltank 9 |
| Morty | Drifblim 21, Mismagius 19, Gengar 12 | Mismagius 22, Gengar 15, Haunter 8 |
| Chuck | Heracross 20, Poliwrath 15 | Heracross 11, Poliwrath 9 |
| Jasmine | Scizor 12, Steelix 10 | Scizor 7, Steelix 6 |
| Pryce | Jynx 6, Dewgong 4, Mamoswine 4 | Jynx 7, Mamoswine 5, Lapras 5 |

With the old bot, three of the four runs that reached Pryce beat him (v1.15: two of eight), his deaths spread over
his team; Clair then ended all three. Before Pryce nothing had changed from v1.15, yet Falkner ended four runs
where he had ended none: the same teams, only the battles' luck.

The new bot used 2 to 4 potions a fight as before, and its cures where the bosses give status: about 1.6 a fight
against Whitney and 2 against Morty. Its run can't be set against the others seed for seed: the dupes clause
changes what each seed catches from the first routes on, so its teams differ even at Falkner. The four runs it
lost to Bugsy drafted no Rock or Fire type against Scyther, where three of those seeds had Geodude, Onix, Solrock
or Quilava before.

What holds across the three runs is who takes the lives: Falkner's Noctowl, Bugsy's Scyther, Morty's Mismagius
and Jasmine's Scizor every time. Where runs end swings by two to four a boss on luck alone, so twenty full runs
can't measure a change of one or two runs at a boss; a boss fought on its own (`--fresh`) with the same boxes can.

## Late bosses fought fresh: the new bot's items against the old

Pryce, Clair, Karen and Lance each fought on their own (`--fresh`) on v1.15 with patch 0054, twenty seeds each,
the same box for both arms. **New**: the potions the marts sell by the badges and the status cures. **Old**:
potions by level (`STORY_SMART_BY_LEVEL=1`) and no cures (`STORY_SMART_CURES=0`).

| Boss | New: won | New: deaths a fight | Old: won | Old: deaths a fight | Won only with new | Won only with old |
|---|--:|--:|--:|--:|--:|--:|
| Pryce | 15/20 | 3.2 | 14/20 | 4.2 | 4 | 3 |
| Clair | 12/20 | 4.7 | 10/20 | 4.8 | 3 | 1 |
| Karen | 12/20 | 4.0 | 13/20 | 4.1 | 3 | 4 |
| Lance | 2/20 | 5.8 | 4/20 | 5.8 | 1 | 3 |

| Boss | Took the most, new | Took the most, old |
|---|---|---|
| Pryce | Mamoswine 25, Dewgong 14, Lapras 10 | Mamoswine 30, Jynx 20, Lapras 20 |
| Clair | Flygon 28, Gabite 26, Kingdra 19 | Flygon 27, Gyarados 22, Gabite 21 |
| Karen | Weavile 26, Absol 22, Spiritomb 12 | Absol 23, Weavile 23, Spiritomb 10 |
| Lance | Dragonite 55, Kingdra 27, Gyarados 19 | Dragonite 55, Kingdra 23, Charizard 15 |

Both arms used about 2.5 potions a battle; the new one also about 0.6 cures. The one clear change is Pryce: a
Pokémon fewer lost a fight, because Jynx's sleep and his freezes are cured. Jynx took 20 with no cures and fell
out of his top three with them. Wins hardly move at any boss: the seeds won by one arm only nearly cancel out,
which is luck at twenty fights. Lance stays the wall either way, Dragonite taking over half the lives.

## A full Nuzlocke on v1.16

Twenty more runs from the bedroom, seeds 21 to 40, on v1.16 (patch 0054) with the new bot: the potions and cures
the marts sell by the badges, and the dupes clause. Seeds 1 to 20 were the "0054, new bot" run above, on the same
game files, so these are twenty new runs to set beside it.

| Run ended at | 0054, new bot (seeds 1-20) | v1.16 (seeds 21-40) |
|---|--:|--:|
| Falkner | 4 | 1 |
| Bugsy | 4 | 3 |
| Whitney | 0 | 0 |
| Morty | 5 | 2 |
| Chuck | 2 | 1 |
| Jasmine | 2 | 4 |
| Pryce | 3 | 1 |
| Clair | 0 | 8 |
| Runs reaching Pryce | 3 | 9 |
| Runs reaching Clair | 0 | 8 |

| Boss | Won, v1.16 | Took the most, v1.16 |
|---|--:|---|
| Falkner | 19/20 | Noctowl 29, Murkrow 18 |
| Bugsy | 16/19 | Scyther 33 |
| Whitney | 16/16 | Miltank 13, Stantler 8 |
| Morty | 14/16 | Mismagius 24, Gengar 12, Drifblim 9 |
| Chuck | 13/14 | Heracross 14, Poliwrath 10, Hitmontop 9 |
| Jasmine | 9/13 | Magneton 29, Scizor 15, Steelix 9 |
| Pryce | 8/9 | Mamoswine 16, Lapras 8, Jynx 7 |
| Clair | 0/8 | Gyarados 15, Flygon 15, Altaria 6 |

These seeds went much further: nine reached Pryce and eight beat him, where the twenty before had three reach him
and none win. Nothing changed but the seeds, so this is mostly the luck of the early bosses (Falkner ended one run
here and four there). Pryce, fought in a run and not fresh, was beaten eight times of nine.

Clair ended every run that reached her, losing all six each time. Fought fresh she wins 12 of 20, but those boxes
hold about 33 Pokémon; the runs reached her with 10 to 18 left, at Lv. 47, after Pryce and the Radio Tower.
In all four full runs (v1.15, patch 0054 with the old bot and the new, v1.16), Clair has been reached thirteen times and never beaten.

## Clair, three gentler versions

Three versions of Clair's first battle (trainer 35), each built as a test ROM that differs from v1.16 in her
team only:

- **Moves**: Flygon has Earthquake, Dragon Claw, Crunch and Steel Wing (no Dragon Dance or Outrage); Gyarados
  Twister in place of Thunder Wave; Kingdra Bubble Beam in place of Smokescreen.
- **Swap**: Gyarados gives way to a second Dragonair, Lv. 45, with Dragon Pulse, Thunderbolt, Ice Beam and
  Thunder Wave (Marvel Scale), nearer her original team of Dragonairs.
- **Both**: the moves and the swap.

Her levels were left alone: the level cap follows her top level, so lower levels lower the player's too.

Each was fought two ways, with the teams drafted against today's Clair so that every version meets the same
six. **Replay** (`nuzlocke.py --dead-from`) gives Clair the boxes the eight v1.16 runs above had left on
reaching her (10 to 18 Pokémon); **fresh** gives her the whole box, seeds 1 to 20.

| Version | Replay: won | Replay: deaths a fight | Fresh: won | Fresh: deaths a fight |
|---|--:|--:|--:|--:|
| Today's | 0/8 | 6.0 | 12/20 | 4.7 |
| Moves | 1/8 | 5.9 | 12/20 | 4.5 |
| Swap | 2/8 | 5.5 | 13/20 | 4.2 |
| Both | 1/8 | 5.8 | 13/20 | 4.4 |

| Version | Took the most, replay | Took the most, fresh |
|---|---|---|
| Today's | Gyarados 13, Flygon 11, Kingdra 9 | Flygon 28, Gabite 26, Kingdra 19 |
| Moves | Gyarados 14, Altaria 9, Flygon 9 | Kingdra 35, Gyarados 22, Gabite 18 |
| Swap | Kingdra 16, Flygon 9, Gabite 9 | Kingdra 30, Flygon 20, Gabite 17 |
| Both | Kingdra 19, Gabite 12, Dragonair 7 | Kingdra 31, Gabite 21, Flygon 14 |

None of the three moves her much: one or two fights in eight or twenty, which is luck. What each change takes
away, Kingdra takes up: Lv. 47 with Sniper and a Haban Berry, she becomes the top killer in every version.
The replays show the runs' real trouble: with ten to eighteen left after Pryce and the Radio Tower, the bot's
six lose to any of these Clairs.

### With the swap, a gentler Kingdra

Three more, each with the swap (the second Dragonair for Gyarados) and Kingdra's moves unchanged:

- **K1**: Kingdra Lv. 47 with Swift Swim (nothing sets rain in her gym) and an Oran Berry, in place of Sniper
  and the Haban Berry.
- **K2**: Kingdra Lv. 45, Sniper and Haban Berry kept. Flygon (46) is then her top, so the level cap is 46, and
  the bot fought at 46 (`nuzlocke.py --cap`).
- **K3**: both, at cap 46.

| Version | Replay: won | Replay: deaths a fight | Fresh: won | Fresh: deaths a fight |
|---|--:|--:|--:|--:|
| Today's | 0/8 | 6.0 | 12/20 | 4.7 |
| Swap | 2/8 | 5.5 | 13/20 | 4.2 |
| K1 | 0/8 | 6.0 | 11/20 | 4.7 |
| K2 | 0/8 | 6.0 | 12/20 | 4.2 |
| K3 | 0/8 | 6.0 | 14/20 | 3.9 |

| Version | Took the most, replay | Took the most, fresh |
|---|---|---|
| K1 | Kingdra 17, Flygon 10, Gabite 10 | Kingdra 27, Dragonair 27, Flygon 20 |
| K2 | Gabite 15, Kingdra 14, Flygon 9 | Kingdra 22, Flygon 20, Gabite 19 |
| K3 | Gabite 15, Kingdra 14, Dragonair 10 | Kingdra 19, Dragonair 18, Flygon 16 |

K3 is the gentlest fresh (14 of 20, under four lives a fight), but in the replays every version lost all six,
every time; Swap's two wins there were luck. Across seven Clairs the replayed boxes never did better than 2 of
8. Those six came from what the runs had left, such as Dewgong, Espeon, Seaking, Farfetch'd, Weepinbell and
Ledian; even the teams with Mamoswine or Glalie lost all six. What wears the runs down before her matters more
than Clair herself.

## The bot as a player, 80 full runs (`--player`)

The replays above lost almost every time, so before blaming the boxes the bot's play was checked. In the
replay losses it traded about one for one and almost never switched: 13 switches in 255 battles, because its
rule switched only to a Pokémon that resisted both of the foe's types. A player who has read the boss's team
does more than that, so `nuzlocke.py --player` (with `smart.py`) now plays that way:

- the lead is whichever of the six does best against the boss's first Pokémon;
- from six badges each holds the resist berry (Goldenrod 3F) for the type in the boss's damaging moves that
  hits it super effectively most often, a Sitrus Berry before that (from four badges);
- switches and replacements weigh the foe's real moves, read from the battle: a safe switch-in has over half
  its HP and takes no more than neutral damage from them, up to five switches a battle.

It still fights no route trainers and does no grinding (its team is always at the level cap), and the game's AI
picks its moves.

Eighty full runs on v1.16, seeds 21 to 100, against the forty with the old bot (seeds 1 to 40). Seed 43 got
stuck walking before Falkner and counts as neither.

| Boss | Old bot: won | Player: won | Old: deaths a fight | Player: deaths a fight |
|---|--:|--:|--:|--:|
| Falkner | 35/40 (88%) | 68/80 (85%) | 2.8 | 2.8 |
| Bugsy | 28/35 (80%) | 62/68 (91%) | 2.0 | 1.7 |
| Whitney | 28/28 (100%) | 60/62 (97%) | 1.6 | 1.6 |
| Morty | 21/28 (75%) | 45/60 (75%) | 3.7 | 3.9 |
| Chuck | 18/21 (86%) | 40/45 (89%) | 2.9 | 2.9 |
| Jasmine | 12/18 (67%) | 29/40 (72%) | 4.1 | 4.0 |
| Pryce | 8/12 (67%) | 13/29 (45%) | 4.5 | 5.2 |
| Clair | 0/8 | 3/13 (23%) | 6.0 | 5.6 |

The player bot beat Clair for the first time in any v1.16 run (seeds 41, 47 and 81; Will and Bruno then
ended two of them). Elsewhere it plays much like the old bot: on seeds 21 to 35, which roll the same
encounters for both, it went further in 4, less far in 3 and as far in 8, and each reached Clair 4 times.

Pryce is the one boss it does worse at, and its berries are the likely reason: Pryce is the first fight
with resist berries, and the rule picked them for his coverage moves (Rindo 57, Shuca 34, Tanga 26, Coba 23)
over Ice (Yache 11), where the old bot held Sitrus. That is the bot's fault, not Pryce's; it was not rerun.

### The drain before Clair

Runs that reached Clair had lost about 17 to 18 Pokémon on the way with either bot (17.8 old, 17.3 player),
leaving 10 to 22 in the box (16 on average). The losses climb from Morty: about four lives a fight at Morty,
Jasmine and Pryce, three at Chuck, against one or two at the first three gyms. Gyarados, Crobat and Kingler
died before Clair in every one of the eleven player runs that beat Pryce; the bot drafts them almost every
run, and they die at the same places (Gyarados at Whitney, Crobat at Chuck, Kingler at Jasmine or Pryce).

### Today's Clair against K3, on the player's boxes

The thirteen boxes the player runs had on reaching Clair, replayed (`--player --dead-from`) against today's
Clair and K3 (cap 46), twice each:

| Version | Pass a | Pass b | Both | Deaths a fight | Took the most |
|---|--:|--:|--:|--:|---|
| Today's | 0/13 | 3/13 | 3/26 | 5.8 | Gyarados 62, Flygon 30, Altaria 21 |
| K3 | 3/13 | 3/13 | 6/26 | 5.6 | Kingdra 43, Flygon 30, Altaria 27 |

With the original runs (3 of 13) today's Clair is 6 of 39 (15%) against K3's 6 of 26 (23%). Paired by box,
K3 won where today's never did on five (24, 45, 50, 79, 81), today's where K3 never did on two (33, 72), and
both on one (41). The same box wins one pass and loses the next (only seed 41 won twice in four), so each
fight is close to a coin weighted one in five; five against two is not enough to call. Either way Clair
takes five or six a fight: K3 may be a little gentler, but what decides her is what the runs have left.

## Five gyms made gentler (patch 0055)

Losses compound: in the 80 player runs above, Falkner, Morty, Jasmine and Pryce each ended 11 to 16 runs, so
only 13 reached Clair and 3 got past her. Each fight is close to a weighted coin, so a change is judged on the
same boxes: every boss below was replayed (`--player --dead-from`) on the boxes those runs had on reaching it,
the old team against the new.

| Boss | Change | Fights | Won, old | Won, new | Deaths a fight |
|---|---|--:|--:|--:|---|
| Falkner | Noctowl without Confusion (Peck, Tackle, Growl) | 80 | 68 | 74 | 2.8 → 1.9 |
| Morty | No Hypnosis on Haunter or Drifblim; Gengar holds a Spell Tag, not a Wide Lens | 60 | 45 | 49 | 3.9 → 3.2 |
| Jasmine | Magneton: Shock Wave in place of Thunderbolt | 40 | 29 | 30 | 4.0 → 3.7 |
| Pryce | Piloswine Lv. 42 in place of Mamoswine | 29 | 12 | 19 | 5.1 → 4.1 |
| Clair | Dragonair for Gyarados; Flygon 45 with a Sitrus Berry; Kingdra 44 with an Oran Berry | 13 | 3 | 5 | 5.5 → 5.3 |

Pryce and Clair's old columns are replays on v1.16 with the bot's corrected berry rule (a change to the bot, not
the game: it holds a resist berry only against a type two or more of the boss's Pokémon attack with). On its own
that rule changed nothing at Pryce (12 against 13). The full runs below use it too.

What did not work, on the same boxes:

- Jasmine's Magneton with a Sitrus Berry in place of its Magnet: 26 of 40, worse, as Magneton lasted longer
  and took the most lives. With Magnet Pull in place of Sturdy and Scizor without Swords Dance (X-Scissor, Iron
  Head, Brick Break, Aerial Ace) it was 25 of 40. Swords Dance costs Scizor a turn; the coverage it was swapped
  for hit what players bring against Steel.
- Pryce's Mamoswine with Rock Slide in place of Curse, and Sneasel without Swords Dance: 14 of 29 against 12.
  Mamoswine still took 62 lives, a third of them. As Piloswine it took 31.
- Clair with only the Dragonair-for-Gyarados swap and Kingdra's level and berry changed (the "K3" version
  above): 3 of 13, as before. Flygon a level lower without its Expert Belt made it 5.

### Eighty full runs on the new teams

The same 80 seeds as the player runs above (21 to 100), from the bedroom, on a build with patch 0055:

| Boss | Reached, old | Reached, new | Won, old | Won, new | Deaths a fight, new | Took the most, new |
|---|--:|--:|--:|--:|--:|---|
| Falkner | 80 | 80 | 68 | 75 | 1.9 | Noctowl 77, Murkrow 76 |
| Bugsy | 68 | 75 | 62 | 73 | 1.5 | Scyther 65, Yanma 39 |
| Whitney | 62 | 73 | 60 | 72 | 1.7 | Miltank 72, Stantler 54 |
| Morty | 60 | 72 | 45 | 53 | 3.6 | Gengar 82, Drifblim 81, Mismagius 79 |
| Chuck | 45 | 53 | 40 | 45 | 3.1 | Poliwrath 60, Heracross 56 |
| Jasmine | 40 | 45 | 29 | 33 | 3.9 | Scizor 60, Magneton 50, Steelix 41 |
| Pryce | 29 | 33 | 13 | 21 | 4.4 | Jynx 44, Piloswine 33, Dewgong 25 |
| Clair | 13 | 21 | 3 | 9 | 4.8 | Kingdra 29, Dragonair 23, Flygon 22 |
| Will | 3 | 9 | 1 | 4 | 5.1 | Exeggutor 15, Farigiraf 8 |
| Koga | 1 | 4 | 1 | 1 | 4.8 | Crobat 6, Weezing 5 |
| Bruno | 1 | 1 | 0 | 1 | 2.0 | |
| Karen | 0 | 1 | 0 | 0 | | |

Nine runs beat Clair and reached the Elite Four, against three; one got past Bruno to Karen and lost there.
By seed, 38 runs went further than before, 22 as far and 20 less far. Reaching a boss is the measure that
carries through: 7 more runs got past Falkner, 12 more reached Morty, and each gym's win rate is a few points up,
which compounds to 21 runs at Clair against 13.

What is left: Morty still ends a quarter of the runs that reach him (19 of 72) and Jasmine a quarter (12 of
45). Clair takes five lives a fight, and Will five more from the runs that beat her; four of the nine got past him.
Getting further into the Elite Four now depends on what the runs have left after Clair as much as on the Elite
Four's teams.

### Morty and Jasmine once more (not in a patch)

Each replayed on the boxes the 80 runs above had on reaching it, against patch 0055's team:

| Boss | Change | Fights | Won, 0055 | Won, changed | Deaths a fight | Took the most |
|---|---|--:|--:|--:|---|---|
| Morty | Gengar Night Shade in place of Hypnosis; Drifblim an Oran Berry for its Sitrus | 72 | 53 | 58 | 3.6 → 3.1 | Mismagius 93 |
| Jasmine | Scizor Lv. 35 with a Sitrus Berry, not 37 with a Metal Coat | 45 | 33 | 32 | 3.9 → 3.9 | Scizor 53, Steelix 51, Magneton 50 |

Morty's helps a little (11 boxes won only with it, 6 only without); Jasmine's does nothing, Steelix and Magneton
taking what Scizor gave up. Neither is committed: patch 0055 is held until a stronger bot, one that calculates
damage as a careful player does, has checked it.

## The careful player and the power gap

`careful.py` plays by damage races worked out with `calc.py` (which matches the game's own damage on every
logged hit it has the inputs for). On the same 117 patch-0055 boxes it did about as well as `--player`:
Morty 55 of 72 won (player 53), 274 deaths (261); Jasmine 31 of 45 (33), 182 deaths (174). Better damage
arithmetic alone isn't better play; status moves, held items picked for the fight and expecting the bosses'
heals are what's missing.

The boxes have IVs of 15 and EVs that grow with the badges; the bosses have 31 and 252/252. The same boxes
(seeds 21-40), played by `careful.py`, with IVs of 31 (`TEAM_SETS_IVS=31`, what the stat tuner (now patch 0055)
gives for free) and with IVs of 31 and the bosses' EVs too (`TEAM_SETS_EVS=max`); 231 of 242 fights ran
before the job's time limit, so a few boxes are missing:

| Boss | Boxes | As now: won, deaths | IVs 31 | IVs 31, 252/252 EVs |
|---|---|---|---|---|
| Falkner | 19 | 17, 41 | 19, 22 | 19, 11 |
| Bugsy | 19 | 18, 30 | 18, 26 | 19, 21 |
| Whitney | 18 | 18, 35 | 18, 22 | 18, 14 |
| Morty | 18 | 12, 67 | 17, 54 | 18, 35 |
| Jasmine | 11 | 8, 46 | 9, 29 | 10, 26 |

The IV and EV edge is worth about half the deaths at every boss, Falkner's most of all (41 to 11). IVs of 31
alone, which any player now has for the asking, take a third to a half off.

## What came of it: patch 0055 dropped, the bosses back as built

The softenings were answering the wrong gap. Patches 0051-0053 (Bruno, Karen, Falkner's Noctowl, Pryce's
Lapras) are undone by patch 0056, and the unreleased gentler-gyms patch (Falkner, Morty, Jasmine, Pryce, Clair)
is dropped from the series. The stat tuner is now patch 0055, and patch 0057 removes the hyper trainer and the
Bottle Caps it replaces. The next full run plays this series with boxes tuned the way a player would (IVs of 31),
held items picked for each boss from what the shops sell at that point, and the bot using its own sleep and
paralysis moves.

How balance passes go from here: when a boss looks too hard, first look at what the player has by then (items
found in the world, what the shops sell and from how many badges, which TMs can be had) and whether better use
of it closes the gap, before touching the boss. Held items now sold only in Celadon after the Champion are the
first candidates to move earlier.

## The full test of the v1.17 candidate: 80 runs, careful bot, tuned stats

The candidate build (patches 0055 tuner, 0056 bosses at full strength, 0057 tuner in place of the hyper trainer)
played 80 Nuzlocke runs (seeds 21-100) with `nuzlocke.py --careful --tuned`: the careful player with status moves,
one held item per Pokémon chosen for the boss, and every IV at 31 as the tuner allows. The columns to the right are
the same seeds played by the older `--player` bot on the softened build (old 0055) and on v1.16 (0054). Each cell is
wins/fights, with Pokémon lost in brackets.

| Boss | v1.17 candidate | Softened, old bot | v1.16, old bot |
|---|---|---|---|
| Falkner | 61/80 (246) | 75/80 (154) | 68/80 (226) |
| Bugsy | 58/61 (83) | 73/75 (116) | 62/68 (114) |
| Whitney | 58/58 (77) | 72/73 (126) | 60/62 (100) |
| Morty | 56/58 (164) | 53/72 (261) | 45/60 (233) |
| Chuck | 55/56 (92) | 45/53 (164) | 40/45 (129) |
| Jasmine | 50/55 (139) | 33/45 (174) | 29/40 (159) |
| Pryce | 38/50 (211) | 21/33 (144) | 13/29 (151) |
| Clair | 25/38 (161) | 9/21 (101) | 3/13 (73) |
| Will | 19/25 (104) | 4/9 (46) | 1/3 (16) |
| Koga | 14/19 (73) | 1/4 (19) | 1/1 (5) |
| Bruno | 5/14 (78) | 1/1 (2) | 0/1 (6) |
| Karen | 0/5 (30) | 0/1 (6) | — |

No run beat the Champion. Where the 80 runs ended: Falkner 19, Clair 13, Pryce 12, Bruno 9, Will 6, Jasmine 5,
Koga 5, Karen 5, Bugsy 3, Morty 2, Chuck 1. 25 runs reached the Elite Four, against 9 and 3 before.

- Falkner: Noctowl took 89 of the Pokémon lost to him, Murkrow 19. The starter decides it: with Cyndaquil the bot
  won 27 of 28, with Chikorita 19 of 29, with Totodile 15 of 23. Before him the bot has only Oran Berries to hold.
- Pryce: Mamoswine 22, Jynx 17, Lapras 15, Sneasel 11. Clair: Kingdra 24, Flygon 20, Gyarados 16, Altaria 10.
- Bruno: Annihilape 14, Hitmonlee 11, Hitmonchan 10, Steelix 9, Machamp 7.
- Karen: Weavile 11, Tyranitar 9, Gengar 4, Umbreon 4; all five losses were full wipes.

Read with the bot's limits in mind (no grinding past the level cap, no shopping for TMs, one item each), the
full-strength bosses are beatable through the gyms and the first half of the League once the player uses what the
game gives. The walls left are Falkner for grass and water starters, and Bruno and Karen, which is where the tools
pass starts: what can be had before Falkner, Fighting and Dark answers before the League, and the held items now
sold only in Celadon after the Champion.

## Boss tools (patch 0058): 80 runs with the found berries and the Goldenrod 4F held items

Patch 0058 (`tools/hack/boss_tools.py`) puts an answer on the way to each boss: resist berries in item balls (Coba
before Falkner, Tanga before Bugsy, Kasib before Morty, Chople, Babiri and Shuca in the Lighthouse, Yache before
Pryce, Haban before Clair), a Persim Berry and a Mental Herb, TM29 Psychic on Victory Road, X items in the Violet
Mart, and the Celadon held items on Goldenrod 4F from a badge count (Muscle Band and Wise Glasses from three up to
Life Orb and the Choice items from eight). The same 80 seeds were played with `nuzlocke.py --careful --tuned
--tools`: the bot holds a found resist berry when one is left, and the two best Pokémon hold a damage item from 4F.
Shop checks (`walk_test.py features`): 16 of 16 pass, the 4F stock at 2, 3, 5 and 8 badges and the Violet X items
among them.

| Boss | v1.18 tools | v1.17 candidate |
|---|---|---|
| Falkner | 62/80 (242) | 61/80 (246) |
| Bugsy | 61/62 (69) | 58/61 (83) |
| Whitney | 61/61 (76) | 58/58 (77) |
| Morty | 59/61 (140) | 56/58 (164) |
| Chuck | 58/59 (132) | 55/56 (92) |
| Jasmine | 57/58 (120) | 50/55 (139) |
| Pryce | 44/57 (237) | 38/50 (211) |
| Clair | 27/44 (199) | 25/38 (161) |
| Will | 19/27 (117) | 19/25 (104) |
| Koga | 17/19 (57) | 14/19 (73) |
| Bruno | 9/17 (76) | 5/14 (78) |
| Karen | 2/9 (49) | 0/5 (30) |
| Lance | 0/2 (12) | — |

No run beat the Champion; two reached Lance for the first time. Where the runs ended: Falkner 18, Clair 17,
Pryce 13, Will 8, Bruno 8, Karen 7, Morty 2, Koga 2, Lance 2, Bugsy 1, Chuck 1, Jasmine 1.

- The middle got smoother: Jasmine lost 1 run instead of 5, Bugsy 1 instead of 3, Koga 2 instead of 5, and 9 runs
  reached Karen instead of 5. Held most often of the new items: Coba 127 times, Wise Glasses 96, Tanga 64, Kasib 60,
  Shuca 41, Babiri 22, Life Orb 18, Expert Belt 15, Muscle Band 14.
- Falkner did not move: 62/80 against 61/80. Noctowl still takes most of the Pokémon lost there (205 of 242, all
  fights counted), and by starter it is Cyndaquil 24/28, Totodile 20/23, Chikorita 18/29. A Coba Berry halves one
  Flying hit; Noctowl's damage is Confusion, Hypnosis and a long fight, which one berry doesn't answer. (The bot
  doesn't use the Persim Berry, the X items or the Mental Herb, so a player gets more here than it does.)
- Pryce (44/57, 77%) and Clair (27/44, 61%) are where they were (76%, 66%). At six badges Goldenrod 3F already sells
  every resist berry, so the found Yache and Haban add nothing for the bot; and Haban only halves Dragon hits, which
  are super effective only on Dragons, while Clair's losses come from Kingdra, Gyarados, Flygon and Altaria. Pryce's
  come from Mamoswine (80), Jynx, Sneasel and Lapras.
- Karen: Weavile took 22 of 49.

What's left is Falkner for Chikorita, and Pryce and Clair. The next tools to try would be ones that answer the threat
itself rather than a type: something for Noctowl (a Flying or Rock answer catchable before him, or Rock Smash/Rock
Tomb earlier), and for Clair's Gyarados and Kingdra (an Electric or Ice option before Blackthorn), which is where an
encounter-table change would come in.

## The hardest rules: no items in battle, with and without the tuner (v1.20 candidate, patches to 0060)

Two 80-run tests on the same ROM (patches up to 0060, tuner natures in), both under the in-game no-items rule
(var 0x416F = 2): neither side uses items in trainer battles, so no potions or X items for the player and none of
the bosses' Full Restores either. The bot plays careful, Set style, with tuned boxes, the boss tools (berries and the
Goldenrod 4F held items) and shop TMs.

- **n120, with the tuner**: per fight it sets each Pokémon's Hidden Power type, ability and nature (`--tuner`).
- **n121, without the tuner**: every Pokémon keeps its rolled ability, its own Hidden Power and a neutral nature
  (the bot's IV/EV tuning stays, as in v1.18).

Won/reached (Pokémon lost). v1.18 (items allowed, no tuner choices, before natures) for reference:

| Boss | n120: tuner | n121: no tuner | v1.18 |
|---|---|---|---|
| Falkner | 80/80 (36) | 55/80 (273) | 62/80 (242) |
| Bugsy | 80/80 (73) | 54/55 (63) | — |
| Whitney | 80/80 (107) | 54/54 (68) | — |
| Morty | 79/80 (143) | 53/54 (113) | — |
| Chuck | 79/79 (99) | 51/53 (102) | 58/59 (132) |
| Jasmine | 79/79 (90) | 50/51 (96) | 57/58 (120) |
| Pryce | 76/79 (260) | 40/50 (184) | 44/57 (237) |
| Clair | 76/76 (149) | 38/40 (129) | 27/44 (199) |
| Will | 70/76 (259) | 32/38 (150) | 19/27 (117) |
| Koga | 68/70 (139) | 29/32 (88) | 17/19 (57) |
| Bruno | 60/68 (244) | 20/29 (125) | 9/17 (76) |
| Karen | 38/60 (237) | 8/20 (95) | 2/9 (49) |
| Lance | 31/38 (161) | 4/8 (39) | 0/2 (12) |
| **Champions** | **31/80 (39%)** | **4/80 (5%)** | 0/80 |

Where the runs ended:
- n120: Karen 22, Bruno 8, Lance 7, Will 6, Pryce 3, Koga 2, Morty 1.
- n121: Falkner 25, Karen 12, Pryce 10, Bruno 9, Will 6, Lance 4, Koga 3, Chuck 2, Clair 2, Bugsy 1, Morty 1,
  Jasmine 1.

What it shows:

- **The tuner is what makes the hardest rules winnable.** Without it 4 runs in 80 become Champion; with it 31, and
  that's with no healing in battle at all. Even counting only the runs that got past Falkner, n121 makes 4 Champions
  out of 55 (7%) against 31 of 80.
- **Falkner is solved by Hidden Power.** Without the tuner he ends 25 runs and Noctowl takes 226 of the 273 Pokémon
  lost there (Murkrow 47); Chikorita (16 won/29) and Totodile (13/23) suffer most, Cyndaquil (26/28) least. With the
  tuner every run wins and only 36 Pokémon die: a Rock or Electric Hidden Power on an early catch answers the birds.
- **Pryce and Clair, the old walls, are mostly answered too**: Pryce 76/79 (96%) and Clair 76/76 with the tuner,
  against 80% and 95% without it and 77% and 61% on v1.18. Fire Hidden Power (735 fights) is the Pryce answer.
- **The Elite Four is now the wall.** With the tuner the runs end at Karen (22), Bruno (8), Lance (7) and Will (6).
  Karen wins 38 of 60 (63%): Gengar (62 lost), Tyranitar (57), Houndoom (56) and Weavile (33). Bruno's Annihilape
  (75), Hitmonlee (55) and Hitmonchan (45); Will's Xatu (68), Wobbuffet (62) and Espeon (54); Lance's Dragonite (48)
  and Kingdra (45). Pryce's Mamoswine (77), Jynx (73) and Lapras (63) still take the most Pokémon of any gym, but
  runs survive it.
- **What the bot chose.** Hidden Power types, fights used: Rock 779, Fire 735, Flying 552, Fighting 545, Ghost 308,
  Ice 300, Electric 222. Natures: Rash 1311, Modest 1271, Adamant 887, Lax 684, Naughty 411, Mild 410, Lonely 236,
  Bold 183. It raises the attacking stat its moves use and lowers a defence or the attack it doesn't use, never Speed.
  Shop TMs bought most: Brick Break, Ice Beam, Thunder Wave, Stone Edge, Focus Blast, Fire Blast.

Caveats:
- Both sides lose items under this rule, so the bosses here are weaker than with items allowed; v1.18's column had
  items allowed for both sides (but the bot didn't use potions then).
- A run on items allowed with the tuner (n119) was stopped after 16 seeds and isn't counted.
- The bot is not a perfect player: it doesn't switch to scout, doesn't use status beyond its own few moves, and
  picks natures and Hidden Power by a damage model. A person should do at least as well.

On the user's test ("if the player can get by on just the tuning changes on the hardest rules, the Nuzlocke is in a
good spot"): it can. 39% of bot runs finish with no items in battle, and nearly every loss is in the Elite Four,
where a Nuzlocke ought to be hardest. Without the tuner's choices, the same rules are close to impossible (5%).
If anything is tuned next it would be Karen's Gengar/Tyranitar/Houndoom and Bruno's Annihilape, not the gyms.

## The whole game under the hardest rules, with the player's full toolkit (n122)

80 runs, Falkner to Red, on the same ROM and rules as n120 (no items in battle for either side, careful Set-style
play, tuned boxes, boss tools, shop TMs, the tuner's choices), with the bot given more of what a player has:
evolution items from Goldenrod 4F and the best branch of a branched line, set-up and recovery moves in its own turns,
the player's moves without the bosses' move rules, egg moves from the Move Reminders (patch 0061), the legendaries and
other one-off Pokémon at one try each (Sudowoodo, Lapras, the red Gyarados, Raikou, Entei, Ho-Oh, and Mewtwo, Kyogre,
Groudon, Dialga, Palkia and Giratina after the Champion), the Tyrogue gift, and the Kanto leaders taken in the order
the team has the most answers for. With `--postgame` each run that becomes Champion goes on through Kanto, the second
Elite Four round and Red.

Won/reached (Pokémon lost), against n120:

| Boss | n122 | n120 |
|---|---|---|
| Falkner | 80/80 (39) | 80/80 (36) |
| Bugsy | 80/80 (119) | 80/80 (73) |
| Whitney | 80/80 (71) | 80/80 (107) |
| Morty | 80/80 (86) | 79/80 (143) |
| Chuck | 80/80 (147) | 79/79 (99) |
| Jasmine | 80/80 (96) | 79/79 (90) |
| Pryce | 78/80 (255) | 76/79 (260) |
| Clair | 78/78 (165) | 76/76 (149) |
| Will | 65/78 (221) | 70/76 (259) |
| Koga | 65/65 (91) | 68/70 (139) |
| Bruno | 57/65 (225) | 60/68 (244) |
| Karen | 45/57 (227) | 38/60 (237) |
| Lance | 33/45 (190) | 31/38 (161) |
| **Champions** | **33/80 (41%)** | **31/80 (39%)** |

After the Champion (Kanto leaders in the order the bot picked; the rows are the leaders, not the order):

| Boss | Won/reached (lost) |
|---|---|
| Erika, Brock, Misty, Janine | 33/33 (27), 33/33 (28), 29/29 (25), 32/32 (42) |
| Lt. Surge | 32/32 (68) |
| Blaine | 31/33 (47) |
| Sabrina | 28/32 (94) |
| Blue | 27/27 (70) |
| Will, Koga, Bruno (second round) | 27/27 (36), 27/27 (35), 27/27 (20) |
| Karen (second round) | 25/27 (85) |
| Lance (second round) | 23/25 (63) |
| **Red** | **20/23: 20 of 80 runs (25%) finish the whole game** |

Where the runs ended: Will 13, Karen 12, Lance 12, Bruno 8, Sabrina 4, Red 3, Blaine 2, Karen 2 2, Lance 2 2,
Pryce 2. By starter, Champions: Cyndaquil 13/28, Totodile 11/23, Chikorita 9/29. A Champion run loses a median of 24
Pokémon by Lance (worst 32).

What it shows:

- **The gyms are solved, the Elite Four is the wall, and the post-game is fair.** Every gym but Pryce (2 runs) is won
  in every run; 46 of the 60 runs that end, end in the first Elite Four round. Once a run is Champion it rarely dies:
  20 of 33 finish Red, and no Kanto leader ends more than 4.
- **Karen is no longer the worst** (79%, from 63%): Gengar 59, Houndoom 47, Weavile 42, Tyranitar 37. **Will is now
  the first wall** (83%, ending 13 runs): Espeon took 78, Xatu 44, Wobbuffet 43, Slowking 39. Many of the runs he
  ended had leaned on Bug types for him (Butterfree, Ariados, Beedrill in 10 of 13 lost teams), which hit Psychic
  super effectively but fold to Xatu and Espeon. That's the bot's draft scoring type advantage over bulk, more than
  a Will problem; worth checking before tuning him.
- **The one-off Pokémon get used**: Sudowoodo (162 fights), Lapras (160), Raikou (143), Hitmontop (139), Entei
  (110), and post-game Mewtwo, Giratina and Ho-Oh about 75 each. They didn't change the Champion rate much (41% vs
  39%): a Nuzlocke gets each one try, and the walls are bulky special attackers that one legendary doesn't answer.
- **Sabrina**: 28/32 (88%), 94 Pokémon lost (about 3 a fight), ending 4 runs. With a free order the bot leaves her
  for last or next to last in 30 of 32 runs, as a player would, and by then the team usually has an answer. Espeon
  (31), Alakazam (24) and Slowbro (19) do the damage. She is the hardest Kanto leader but not a run-ender; the
  choice between softening her Calm Mind users and adding Kanto Dark or Steel answers is still open, and on these
  numbers leaving her as she is is reasonable.

Not yet in this run (next, n123): the in-game trades (Onix, Machop, Voltorb, Magneton, Rhyhorn, Beldum), Rock
Smash encounters from three badges, Headbutt trees, and a Focus Sash on the lead from five badges.

## Tutor moves for money from the start (patch 0063): 80 runs (n124)

The same 80 seeds and rules as n122, with the stat tuner selling the Frontier's tutor moves (₽8,000-16,000) from the
start (`--tutors`). The bot's budget is one lesson for each two badges, so nothing before Whitney; it teaches the move
that adds the most damage against the next boss, skipping moves the Pokémon gets free. The bot also has the in-game
trades, Headbutt and Rock Smash encounters and the Focus Sash (n123's changes), so not all of the difference is the
tutors. The question was whether strong moves this early make the early game trivial.

Won/reached (Pokémon lost):

| Boss | n124 (tutors) | n122 |
|---|---|---|
| Falkner | 80/80 (43) | 80/80 (39) |
| Bugsy | 80/80 (121) | 80/80 (119) |
| Whitney | 80/80 (73) | 80/80 (71) |
| Morty | 80/80 (105) | 80/80 (86) |
| Chuck | 79/80 (143) | 80/80 (147) |
| Jasmine | 79/79 (69) | 80/80 (96) |
| Pryce | 74/79 (265) | 78/80 (255) |
| Clair | 74/74 (147) | 78/78 (165) |
| Will | 61/74 (243) | 65/78 (221) |
| Koga | 61/61 (100) | 65/65 (91) |
| Bruno | 51/61 (213) | 57/65 (225) |
| Karen | 45/51 (183) | 45/57 (227) |
| Lance | 40/45 (167) | 33/45 (190) |
| **Champions** | **40/80 (50%)** | **33/80 (41%)** |
| Sabrina | 32/39 (137) | 28/32 (94) |
| Red | 20/24 (62) | 20/23 (56) |

- **The early game is no easier.** Falkner to Pryce lost 819 Pokémon against n122's 813, and no gym came near zero.
  The first lesson, at Whitney, was nearly always Superpower (on Geodude, Krabby and the like), and Whitney's losses
  didn't move (73 and 71). The bot's budget (nothing before Whitney) is its own limit, not the game's: a player
  has trainer prize money and items to sell from the start, and can buy sooner. What the runs show is that one
  strong move doesn't flatten a gym built with held items, natures and coverage.
- **The gain is at the end of the Elite Four**: 40 Champions against 33, Karen and Lance both easier. The lessons
  bought for Will (Signal Beam, Outrage, Knock Off) and for Pryce (Superpower, Iron Head) are the Dark, Steel and
  Fighting answers the boxes lacked; Will still ended 13 runs.
- **Lessons:** 451 in the 80 runs. By boss: Whitney 80, Pryce 69, Will 66, Chuck 46, Will 2 38, Sabrina 30, the rest
  fewer. By move: Superpower 149, Signal Beam 73, Outrage 72, Air Cutter 38, Iron Head 24, Earth Power 21, Fire Punch
  19, Heat Wave 14, Knock Off and Aqua Tail 10.
- Red is unchanged (20 wins either way); Sabrina ended 7 of 39 runs that reached her.

No badge tiers needed on this evidence: the tutors fill late-game type gaps rather than flattening the early gyms. Superpower leads the lessons because it filled the biggest gap (Fighting
against Normal, Rock, Steel, Ice and Dark bosses), not because it is underpriced; its price stays. A Champion in half
the runs, and Red beaten in a quarter, is where the difficulty should sit.
