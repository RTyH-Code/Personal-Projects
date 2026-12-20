# FireRed Playtester

An unattended playtester for [FireRed QoL + Hard](../firered-qol-hard/README.md)
(and vanilla Pokémon FireRed). Leave it running overnight: it plays the real
patched ROM in several emulators at once, goes everywhere it can, and
writes a report of anything that went wrong, with a save state and a video
for each problem.

It's a bug hunter, not a second you. It can't tell you whether something is
fun, read text for typos, or know that a change was intended. It battles
with simple rules, so it wins easy fights and loses hard ones. That makes
its blackout numbers a pointer to difficulty spikes, not a verdict.

There's also an optional [learning agent](LEARNING.md) that teaches itself
to play with reinforcement learning. The playtester doesn't need it.

## What it checks

After every button press it reads the game's memory and checks:

| Kind | What it catches |
|---|---|
| **Crash** | The game stops reading the buttons (its main loop died or hung). |
| **Softlock** | The screen doesn't change at all for ~6 minutes of pressing everything, or the player can't move from one spot for ~25 minutes. |
| **Corrupt data** | Bad Eggs (a Pokémon's encrypted data doesn't match its checksum), impossible species, levels, HP or stats, Exp. overflow, a level or Exp. going down, money over 999,999, broken bag slots, being on a map that doesn't exist, more than 6 in the party. |
| **Rule broken** | A Pokémon levels past the level cap. With Nuzlocke on: a fainted Pokémon gets HP back, or a second catch happens in a used area. With "no items in battle" on: a bag item gets used in battle. |
| **Hack feature** | Something on the checklist (below) that the hack adds didn't work after three tries. |

Data that could be read halfway through the game writing it has to stay
wrong for two presses in a row before it counts.

It also keeps **coverage** (maps visited, trainers beaten, species seen
and caught) and **difficulty** numbers (battles and blackouts per map).

## The checklist

The playtester doesn't wander. It works through a checklist in order: the
first item not yet done that it can do now.

- **Finish the game:** every point where the story stops you until you've
  done something. That covers Oak's Parcel, the old man on Route 2, the
  Mt. Moon fossil, Bill, the S.S. Anne, Cut, the Saffron guards and their Tea,
  the Rocket Hideout and Silph Scope, Mr. Fuji, Snorlax, Surf and Strength,
  Silph Co., the Secret Key, all eight gyms, Victory Road and the Elite Four,
  then the Sevii Islands.
- **Try what the hack changed**, each where it first becomes possible, and
  check that it worked:

| Check | It works if |
|---|---|
| Level caps and Party Exp. Share switches (Viridian Pokémon Center scientist) | The setting flips. It then flips it back, so the run keeps its rules. |
| The team tuner beside the Viridian Pokémon Center nurse | Talking to him opens and closes cleanly |
| The modern move tutor (Viridian Pokémon Center) | Talking to him opens and closes cleanly |
| Both Mt. Moon fossils | It can take the second one too |
| Each gym's double battle trainer (Cerulean to Viridian) | Talking to them starts a double battle |
| Celadon Dept. Store 4F evolution items | The shop opens and closes cleanly |
| The Celadon Game Corner prize counter (prizes for money, no Coin Case) | The prize menu opens and closes cleanly |
| HMs from the overworld (Cut, Surf, Rock Smash, Strength) | The tree, rock or boulder goes, or it starts surfing, with just the HM and badge |
| Koga's Lucky Egg | It's in the bag soon after his badge |
| The Hall of Fame tickets | The Mystic and Aurora Tickets arrive after the credits |
| After the Hall of Fame: the Shiny Charm, the nature coach, the move relearner, Lv. 100 Gym Leader rematches, the 14 legendary spots | The item arrives, the menu opens, or a battle starts |

The report's **Checklist** table shows each item: done (and how often),
didn't work, couldn't get there, or not reached yet. Everything else is
watched along the way: the bug checks above run on every press, and every
battle counts towards the difficulty numbers.

## How it plays

- **Getting there:** it knows the whole map (every room, door, ledge and
  stretch of water) and walks the shortest way to the next checklist item.
  It goes around people and story gates that are still shut, talks to the
  right person or steps on the right tile, and presses A at Cut trees,
  rocks, boulders and water once the hack's HM rules let it use them. An
  item that isn't done after 1,500 presses (3,000 for the story) is put
  aside for a while. A hack check put aside twice is dropped as out of
  reach. The report lists story items it got stuck on, since one may be a
  story bug.
- **When it's stuck:** only then does it explore on its own. It heads for
  ground it hasn't stood on and presses A at whatever stops it (people,
  signs, items). If no direction works at all (the nickname screen), it
  presses START to get out.
- **Healing:** when the party's HP is under 40% or its attacks are out of
  PP, it walks to the nearest Pokémon Center (or anyone else it has seen
  heal the party, like Mom) and talks to the nurse.
- **Battles:** it picks the move that does the most damage against the
  opponent: power, same-type bonus, the type chart (Fairy included) and
  accuracy, skipping status moves, empty PP and moves like Self-Destruct.
  When one of its Pokémon faints, it sends in the next one that can fight,
  reading the party menu's own order and cursor (in battle the menu lists the
  Pokémon out first), and tries again until a healthy one is out.
  It runs from wild battles below half HP, sometimes throws a Poké Ball,
  and now and then presses something random so the bag and party screens
  get used too. Right after a level-up it avoids B, which would cancel an
  evolution.
- **Training:** when its strongest Pokémon is more than 2 levels under the
  next Gym Leader's strongest, and it's healthy, it trains. It challenges
  the nearest trainers it hasn't beaten yet, leaving out any whose strongest
  Pokémon is more than 3 levels above its own. It fights trainers outside
  gyms first, then the next gym's. A trainer it loses to twice is left
  alone for a while. With no trainers left, it walks in the last grass on
  the way to its next checklist item (Viridian Forest before Brock), where
  the wild Pokémon give the most Exp.
- **Gyms:** it beats a gym's trainers before taking on the leader.
- **Menus:** once in a while it opens the START menu and pokes around (bag,
  party, the Nuzlocke tracker, options, saving...).
- **Moving forward:** while it plays it keeps the most advanced few save
  states on every map it reaches. Most later sessions carry on from the
  furthest of those; some start from less-visited maps for variety. Give it
  your own saves to reach later content sooner.

## Install on Windows (one click)

The playtester runs inside WSL, the Linux system built into Windows 10 and
11. The installer sets all of that up for you.

1. **Get the files.** On this repository's GitHub page, click the green
   **Code** button, then **Download ZIP**. Right-click the downloaded file,
   choose **Extract All...**, and extract it somewhere easy, like your
   Documents folder.
2. **Run the installer.** In the extracted folder, open `firered-ai`, then
   `install`, and double-click **`Install.bat`**. Run it from there: don't
   move the `install` folder elsewhere, because it copies the playtester
   from the folder around it.
   - If Windows says "Windows protected your PC", click **More info**, then
     **Run anyway**. It's a script you downloaded yourself, so Windows is
     being careful.
   - **The first time only:** it needs administrator permission (click
     **Yes**) to install WSL and Ubuntu. That downloads about 1 GB. Restart
     if Windows asks. An **Ubuntu** window then asks you to choose a
     username and password. They're only for Ubuntu, so pick anything you'll
     remember. Nothing appears while you type the password; that's normal.
     When it shows a line ending in `$`, close that window and
     **double-click `Install.bat` again**.
   - It then installs Python and the playtester and runs its self-check,
     which takes a few minutes. When it says **All set!**, you're done.
3. **Two shortcuts appear on your desktop:**
   - **FireRed Playtest** starts a run. Double-click it and pick your
     patched ROM, or drag the `.gba` file onto it. It asks how many hours to
     play (just press Enter for 8), then where to start:
     1. **New games**, one for each set of challenge rules (the default).
     2. **Your own saves:** only the points you want checked. Put those
        `.sav` files in one folder and drag it into the window.
     3. **Carry on from the last run:** start from the furthest points the
        last run reached, plus the save states it kept around the map.
   - **FireRed Playtest Reports** opens the folder of past runs. Open
     `report.html` in a run's folder to see the results.

While a run goes on, leave its window open. Closing it stops the run. Your
PC stays awake until the run ends (the screen can still turn off), and the
report opens by itself at the end.

**Updating:** download the ZIP again and double-click `Install.bat`. It
updates the playtester and keeps your past runs.

## Install on Linux or a Mac

On Linux or an Apple Silicon Mac, `bash install/setup.sh` does the same
setup in `~/firered-playtester`. Then start a run with:

```bash
bash ~/firered-playtester/install/run.sh path/to/rom.gba 8
```

Add `saves path/to/saves-folder` or `continue` after the hours to start from
your saves or carry on from the last run.

## Manual setup

If you'd rather set it up by hand: in Ubuntu (WSL) on Windows, or a terminal
on Linux or an Apple Silicon Mac, with Python 3.10 or newer:

```bash
cd ~/Personal-Projects/firered-ai
```

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

That installs only the emulator, numpy and Pillow. PyTorch is only needed
for the learning agent.

## Run it

```bash
python playtest.py ~/roms/FireRed-QoL-Hard.gba --hours 8
```

By default it starts three new games, one per set of challenge rules:
none; Nuzlocke + level caps; and no items + Set style + party Exp. Share.
It gets through the intro and the challenge menu itself. It uses all CPU
cores but one, and writes everything to `runs/playtest-<date>/`.

**Start from your own saves** to test later parts of the game. mGBA keeps a
game's battery save next to the ROM as a `.sav` file:

```bash
python playtest.py ~/roms/FireRed-QoL-Hard.gba --hours 8 --saves ~/saves/*.sav
```

The playtester boots each save and picks CONTINUE. With saves, it makes no
new games: it tests from your points only. Saves from all through the game
work best: one before each gym, the Elite Four, the Sevii Islands and so
on. You can also pass save states with `--states`, or choose the new games
with `--new-games plain nuzlocke,level_caps`. The rules are `nuzlocke`,
`level_caps`, `no_items`, `set_style` and `exp_share`.

**Carry on from an earlier run.** Each run keeps a save state of the
furthest point each emulator reached (`furthest/` in the run folder), plus
the states it saved around the map. To start the next run from those:

```bash
python playtest.py ~/roms/FireRed-QoL-Hard.gba --hours 8 --continue-from latest
```

`latest` means the newest earlier run; you can also give a run folder.

Other options: `--workers N`, `--session-steps` (presses before it jumps to
a new start point, default 6000: a new game needs about 3000 to get its
Pokédex and reach the first hack checks in Viridian), `--out DIR`. Stop early with Ctrl+C; the
report is written either way.

**Continuity runs (story start to finish).** To check that the whole story
plays through in order, without battles getting in the way, give it a strong
party:

```bash
python playtest.py ~/roms/FireRed-QoL-Hard.gba --hours 9 --strong-team party.bin
```

`party.bin` is 600 bytes: the six Pokémon of `gPlayerParty`, saved from a
game with the team you want. Once the starter is received the playtester
swaps that party in, and it then follows the story objectives (each with the
flags that open it) all the way to the round 2 Champion. Its route planning
handles Strength boulder puzzles with several boulders, the Pokémon Mansion
statue switches, Seagallop ferry menus, item balls in the way, and map edges
that lead to more than one map. It also helps with a few things it can't do
itself, by setting the flags the game would set (only in this mode):

- it fills in the Kanto Pokédex owned flags (the National Dex needs 60);
- the Ruin Valley door, which needs Cut used from the party menu;
- the Icefall Cave scene, which needs thin ice and Waterfall: it sets the
  scene's outcome (Lorelei's Rockets gone, the Ruin Valley scientist moved).

## Read the report

Open `report.html` in the run folder. On WSL, `explorer.exe runs` opens the
folder in Windows. It refreshes every 5 minutes while the run goes on.

- **How far it got:** the furthest point any emulator reached (Champion,
  then badges, then story objectives done, then its strongest Pokémon's
  level), with a save state of
  that moment. You can load it in mGBA (*File → Load State File*) to look,
  or to make a real save there for later runs. There's also how many
  badges sessions had when they ended, the maps they usually ended on, the
  story objective they were working on, and the objectives it got stuck on.
- **Problems found:** the worst first, with how often each happened and a
  screenshot. Click it for a clip of the ~40 seconds before.
  "Reproduced: yes" means the playtester re-ran the same presses from a
  save state shortly before, and the problem happened again.
- **Possible difficulty spikes:** maps where it blacked out at least 3 times,
  in a quarter or more of its battles there.
- **Coverage:** the maps it hasn't reached yet, and where sessions started.

Each problem's folder in `findings/` holds:

| File | |
|---|---|
| `finding.json` | What happened, where, and whether it reproduced |
| `before.state` | A save state from 50–150 presses before. It's mGBA's own format, so try mGBA's *File → Load State File* |
| `inputs.json` | Every press from `before.state` to the problem |
| `screenshot.png`, `clip.gif` | What it looked like |

To watch it happen again and get a full-speed GIF:

```bash
python replay.py ~/roms/FireRed-QoL-Hard.gba runs/playtest-.../findings/<folder> --out replay.gif
```

## Speed

Each worker runs one emulator flat out, much faster than real time. The
report's header shows how many presses and hours of play a run managed. On
the small test ROM each worker did about 115 presses a second; FireRed
itself will be slower.

## New hack releases

The playtester recognises the hack by the "QoL+HARD R14" text its Options
screen shows, so new releases still work. Some of what it knows comes from
the hack's source: maps, trainers, level caps, the flags for the challenge
rules, and the save layout. If a release changes those, it warns at the
start. To update it, apply the patches to pret/pokefirered and regenerate:

```bash
git clone https://github.com/pret/pokefirered && cd pokefirered && git checkout ce6406d
```

```bash
git am ../Personal-Projects/firered-qol-hard/source-patches/*.patch && cd -
```

```bash
python tools/game_data.py ../pokefirered firered_qol_hard > firered_ai/data/games/firered_qol_hard.json
```

```bash
python tools/pokedex_targets.py ../pokefirered firered-qol-hard > firered_ai/data/pokedex_firered_qol_hard.json
```

```bash
python tools/world_data.py ../pokefirered | gzip -9 > firered_ai/data/games/firered_qol_hard.world.json.gz
```

If the hack changes the story (a new gate, a moved event), update
`firered_ai/story.py` (and `checklist.py` for new features) too. `tests/test_story.py` checks every name in them
against the game data and walks the whole story through the route planner,
so it points at what no longer fits.

A test, `test_profiles_match_the_hack_in_this_repo`, fails when the hack's
`.bps` patches are a newer release than this data, as a reminder.

## Tests

```bash
pip install pytest
```

```bash
python -m pytest tests
```

The tests need no ROM. They use a fake emulator that models FireRed's
memory (including encrypted Pokémon data and the challenge menu), plus a
tiny hand-assembled GBA ROM run on the real mGBA core.

## Files

| File | What it does |
|---|---|
| `install/Install.bat` | One-click Windows installer (`install.ps1`, which runs `setup.sh` inside Ubuntu) |
| `install/Playtest.bat` | Windows launcher behind the desktop shortcut (`playtest.ps1`, which runs `run.sh`) |
| `playtest.py` | Run the playtester |
| `replay.py` | Replay a finding |
| `make_start_state.py` | Make a new-game save state, with challenge rules |
| `firered_ai/tester.py` | One worker: sessions, captures, replays |
| `firered_ai/detectors.py` | The bug checks |
| `firered_ai/explorer.py` | What to press |
| `firered_ai/checklist.py` | The checklist: the story, plus the hack's features to try |
| `firered_ai/story.py` | The story's objectives and gates, from the game's scripts |
| `firered_ai/world.py` | The whole map, and the shortest way across it |
| `firered_ai/navigate.py` | Walking there: people, HM obstacles and gates as the game stands |
| `firered_ai/runner.py` | Workers, start points, the shared pool |
| `firered_ai/report.py` | `report.html` and `summary.json` |
| `firered_ai/game.py` | Recognising the ROM; what's known about it |
| `firered_ai/ram.py` | Reading the game's memory, including encrypted Pokémon data |
| `firered_ai/bootstrap.py` | Getting through the intro, challenge menu, or a save's title screen |
| `firered_ai/emulator.py` | mGBA via stable-retro, including loading battery saves |
| `firered_ai/data/games/` | Game profiles for FireRed and FireRed QoL + Hard |
| `tools/game_data.py` | Make a game profile from pret source |
| `tools/world_data.py` | Make the world map from pret source |
| `tools/pokedex_targets.py` | Work out which Pokémon a game lets you own |
| `tools/symbols_from_map.py` | RAM addresses for hacks that move things around |
