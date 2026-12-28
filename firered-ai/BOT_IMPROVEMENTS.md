# Playtester improvements, for after the game is tested

Bot limitations found during the R48 own-team playthrough. Each has a workaround or is put up
with for now; none of them is a game bug. Testing the game comes first.

| Limitation | Workaround now | Fix later |
|---|---|---|
| Doesn't earn enough money for League healing items; blackouts drain it | `--money-floor` tops money up with eight badges (counted as `money_topped_up`) | Grind VS Seeker rematches for money, with an Amulet Coin holder in the fight |
| Never gets the Amulet Coin: Oak's aide on Route 16 wants 40 species caught, the bot has about 21 by the League | None | Catch for the Pokédex, then visit the aide and give the coin to a member that fights |
| Victory Road's rematch trainers are behind boulders; pushing them for rematches broke the story's way through | Rematches only on maps it can walk to | Plan boulder pushes for rematches without disturbing the story's |
| Leads into a League room with whoever is first, even at low HP | Heals between rooms | Choose the lead for the room's first Pokémon and current HP |
| Keeps attacking a foe the trainer heals each turn (Walrein's Earthquake on Lorelei's Dewgong) | None | Spot a foe that's being healed and switch to the biggest hit or a KO |
| Still picks rampage moves (Outrage) when nothing else scores higher | Scored down by 25% | Weigh the confusion and lock-in against the next foe |
| Matchup switch (switch to a member that wins the damage race) not yet seen firing in a League log | Unit test only | Confirm in a League trace |
| Team building has no answer for Agatha's Ghost types | League losses steer team changes to the room it loses in | Weigh coverage for the whole League when choosing members |
| A shopping trip read the Fly map as the shop's screen and pressed A for 4,000 presses (stretch 5's one finding) | A trip past twice its time limit is dropped with B | Recognise the Fly map screen, and find how the trip got there |
| Team changes keep cycling (Walrein to the PC for a Magneton, then back) between League attempts | Put up with | Weigh the whole League, not the last room lost in |
| Can't win the League with its own team (no Champion in about 70 attempts, though a damage-race check gives the team 95%) | `--league-assist`: a strong party fights the League's rooms until Champion | Better League play: leads, switching, a Ghost answer for Agatha |
| Catches for its team only, so never has the 60 species Oak wants for the National Pokédex | `--post-game-assist` marks the Pokédex to 60 caught (and does the continuity runs' Sevii steps) | Catch for the Pokédex |
| Pressed START under the VS Seeker's "not ready" message for 4,000 presses | Closes a message before seeking | — (fixed) |
| A shopping trip planned in the PC's messages pressed B on the storage menu while a team change pressed A to reopen it; the loop hit a vanilla window leak and hung the game (stretch 7) | Fixed: no shopping, lessons or evolutions planned while a team change is at the PC | The explorer's tasks could take turns by a single owner of the screen instead of each checking `ui_screen` |
| Rock Smash check pressed A while a Pokémon's summary (KNOWN MOVES) was open, so the rock stayed (stretch 7, Kindle Road) | None: reported as a checklist failure, the clip shows the summary screen | The field checks could close any open menu before pressing A at the rock |
| Never routes to most one-time legendaries (Regis, Kyogre, Groudon, Rayquaza, the Latis, Jirachi) or to Mewtwo | `--legend-assist`: after the Champion, warps beside each one still uncaught (Mewtwo after round 2), faces it and presses A; up to 3 warps each, a battle counts as the check's pass | Route to each one (puzzles, tickets, islands) and choose them as objectives |
| Doesn't weaken a legendary and throw ordinary balls at it | `--legend-assist` gives one Master Ball per legend (logged) and the explorer throws it, full team or not; checks `legend_catch` (its flag is set) and `legend_caught_gone` (warped back, no battle) | Lower its HP, put it to sleep, and throw Ultra Balls |
| Ran from Jirachi once with the cursor on BAG instead of throwing the Master Ball (R49 own-team stretch 9, 1 of about 14 legend battles that worker had) | A later warp caught it | Find which step chose RUN in a wild battle the catch wanted |
| Never goes into Four Island, Icefall Cave, Lost Cave, Trainer Tower's floors, Silph Co. 6F/8F/10F, Route 18 or the Saffron Dojo (all runs to R49) | `--area-assist`: after the Champion, warps inside each and explores for 3,000 presses (no training or story meanwhile) | Route to them as objectives; solve the ice floors |
| Warped beside Zapdos 3 times without a battle (R50 own-team stretch 10, 2 of 3 workers); the same save battles it on the second warp when replayed | None: reported as a checklist failure | Wait for the map to settle after a warp, and retry if the facing or the A press didn't take |
| Kyogre's catch battle ended without the Master Ball thrown (R50 own-team stretch 10, once) | A later warp caught it | Same as the Jirachi RUN above |
| A wild Ditto beside Mew passed as Mew battling again after its catch (stretch 10) | Fixed: a legend check counts only a battle with that species | — (fixed) |
| Reported the Trainer Tower's Lv. 50 rule as levels going down, and its trainers' builds as HARD on NORMAL (stretch 10) | Fixed: neither check runs on the tower's floors | — (fixed) |
| Never climbs the Trainer Tower past 2F (all runs to R50) | `--tower-assist`: after the Champion, one climb per challenge: lands beside each floor's battle trigger and on its stairs, the battles its own; on the Roof talks to the Owner and rides the elevator down. Checks `tower_start`, `tower_floor`, `tower_clear`, `tower_prize`, `tower_record`, `tower_elevator` | Route through the floors itself |
| Own team (Lv. 66–70, at Lv. 50 under the rule) lost on floors 3–4; even the League assist party lost on floors 2–5 with no healing between floors (R51 smoke run) | With `--league-assist`, the assist party climbs and is topped up between floors when worn (logged as `top_ups`) | Use healing items between floors and in battle; switch out of bad matchups |
