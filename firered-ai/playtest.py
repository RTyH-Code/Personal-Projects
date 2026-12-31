"""Playtest a FireRed ROM unattended: explore, hunt for bugs, write a report.

    python playtest.py path/to/rom.gba --hours 8

With no start points given, it makes new-game start states itself (for the
QoL + Hard hack: plain, Nuzlocke + level caps, and no items + Set style +
Exp. Share). Add your own to test later parts of the game:

    python playtest.py rom.gba --hours 8 --saves my-saves/*.sav --states states/*.state

.sav files are battery saves from mGBA (or any emulator that writes the raw
128 KiB flash). The playtester boots them and picks CONTINUE.

Results go to runs/playtest-<date>/: report.html (open it in a browser),
summary.json, and findings/ with a save state, inputs, screenshot and clip
for each problem. Stop early with Ctrl+C; the report is written either way.

Each run also keeps a save state of the furthest point each emulator reached
(furthest/ in the run folder). To carry on where the last run got to:

    python playtest.py rom.gba --hours 8 --continue-from latest
"""

from __future__ import annotations

import argparse
import os
import time

from firered_ai.runner import prepare, run


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("rom")
    p.add_argument("--hours", type=float, default=8.0, help="how long to play (default 8)")
    p.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1),
                   help="emulators to run at once (default: all cores but one)")
    p.add_argument("--states", nargs="*", default=[], help="save states to start sessions from")
    p.add_argument("--saves", nargs="*", default=[], help="battery saves (.sav) to start sessions from")
    p.add_argument("--new-games", nargs="*", default=None, metavar="RULES",
                   help="new-game start states to make, one per argument, e.g. plain nuzlocke,level_caps "
                        "(default: three rule sets when no --states/--saves are given)")
    p.add_argument("--session-steps", type=int, default=6000, help="presses per session before a fresh start")
    p.add_argument("--out", default=None, help="results folder (default runs/playtest-<date>)")
    p.add_argument("--continue-from", metavar="RUN",
                   help="carry on where an earlier run got to: a run folder, or 'latest' for the newest in "
                        "the same place as --out")
    p.add_argument("--seed", type=int, default=int(time.time()) % 100000)
    p.add_argument("--addresses", help="JSON file of RAM addresses (see tools/symbols_from_map.py)")
    p.add_argument("--strong-team", metavar="PARTY.bin",
                   help="continuity run: once the starter is received, swap in this party (600 bytes of "
                        "gPlayerParty, six Pokemon) so battles never block the story")
    p.add_argument("--league-assist", metavar="PARTY.bin",
                   help="own-team runs: in the League's rooms, until the Champion is beaten, this party fights "
                        "in place of the player's (the --strong-team file format); the player's own comes back after")
    p.add_argument("--post-game-assist", action="store_true",
                   help="own-team runs: the continuity runs' post-game help, once Champion: the Pokédex marked "
                        "to 60 caught for Oak's National Pokédex, and the Sevii steps the playtester can't do")
    p.add_argument("--area-assist", action="store_true",
                   help="After the Champion, warp into each area no playthrough had entered (Four "
                        "Island, Icefall Cave, Lost Cave, Trainer Tower...) and explore it for a while")
    p.add_argument("--tower-assist", action="store_true",
                   help="After the Champion, climb the Trainer Tower in each challenge: warped beside each "
                        "floor's battle and up its stairs, the battles its own; then the Owner's prize and the elevator")
    p.add_argument("--legend-assist", action="store_true",
                   help="own-team runs: once Champion, warp beside each one-time legendary still to meet (and "
                        "Mewtwo after the round 2 Champion), up to 3 times each; needs sWarpDestination and "
                        "CB2_LoadMap in --addresses")
    p.add_argument("--money-floor", type=int, default=0, metavar="MONEY",
                   help="own-team runs: with all eight badges, money under this is topped back up to it "
                        "(a stand-in for the trainer battles a player earns it from; logged in the stats)")
    args = p.parse_args()
    if args.out is None:
        args.out = os.path.join("runs", time.strftime("playtest-%Y%m%d-%H%M"))

    config = prepare(args)
    print(f"Playing for {args.hours} h with {args.workers} workers. Results: {config['out']}")
    print("Open report.html in that folder at any time; it's refreshed every 5 minutes.")
    report = run(config, args.hours, args.workers)
    print(f"Done. Report: {report}")


if __name__ == "__main__":
    main()
