# Halftime Desk scorecard

Written by the nightly export on 2026-11-28 (UTC) from the Supabase results table (1778 games, graded by the worker and the GitHub backup) plus the 0 games only log/results.csv has (graded before the mirror existed). One row a game window; 2044 windows on 1778 games. The repo scorecard (python watch.py --scorecard) sees only what reached the CSV; this one sees everything.

## Lead play per game window

The play the push led with: the first single, or the middle when it led. The end-of-third window (NBA) is its own window.

| week | sport | plays | won | risked | P&L |
|---|---|---|---|---|---|
| Oct 16 to Oct 19 | CFB | 9 | 4 | $593 | $+78 |
| Oct 16 to Oct 19 | NFL | 2 | 2 | $139 | $+467 |
| Oct 20 to Oct 26 | CFB | 3 | 1 | $209 | $-98 |
| Oct 20 to Oct 26 | NBA | 4 | 1 | $486 | $-145 |
| Oct 27 to Nov 2 | CFB | 4 | 1 | $60 | $-23 |
| Oct 27 to Nov 2 | NFL | 1 | 0 | $10 | $-10 |
| Nov 3 to Nov 9 | CBB SHADOW | 5 | 4 | $90 | $+71 |
| Nov 3 to Nov 9 | CFB | 3 | 0 | $50 | $-50 |
| Nov 10 to Nov 16 | CBB | 1 | 1 | $10 | $+6 |
| Nov 10 to Nov 16 | CBB SHADOW | 4 | 4 | $106 | $+41 |
| Nov 10 to Nov 16 | CFB | 2 | 1 | $16 | $+2 |
| Nov 10 to Nov 16 | NFL | 3 | 2 | $11 | $+2 |
| Nov 17 to Nov 23 | CBB | 3 | 1 | $19 | $-6 |
| Nov 17 to Nov 23 | CFB | 2 | 2 | $16 | $+14 |
| all | all | 37 | 16 | $1,619 | $+237 |
| all, without the misreads | all | 31 | 13 | $954 | $-133 |

Misreads: 6 plays ($+370) from windows whose fair line sat 10+ points from the market, the quarter-break bug's signature (a quarter's score priced as a break; fixed Oct 25, claude/breaks-oct25.md): CFB WMU @ CMU Oct 17 $+106, NFL ARI @ LAR Oct 18 $+408, NBA DEN @ OKC Oct 22 (end of 3rd) $+251, NBA GS @ PHX Oct 24 (end of 3rd) $-132, NBA MIA @ CHA Oct 24 $-132, NBA LAC @ OKC Oct 25 (end of 3rd) $-132.

End of 3rd (NBA): 266 windows graded, 3 with a play, $-13 on $354.

## The tiers (live Nov 12)

What each live play was made on: the price (the desk number against the ask) or a spot lane. Misreads and shadow plays are left out. Plays on price run at half stake and the live lane at a quarter of full size until the rules below say otherwise.

| tier | when | plays | won | risked | P&L | return |
|---|---|---|---|---|---|---|
| plays on price | before Nov 12 | 20 | 6 | $881 | $-150 | -17.0% |
| plays on price | Nov 12 on | 8 | 5 | $62 | $+15 | +23.3% |
| spot lane: home_fav_trailing | before Nov 12 | 0 | 0 | $0 | $+0 |  |
| spot lane: home_fav_trailing | Nov 12 on | 3 | 2 | $11 | $+2 | +19.4% |

## Spot cells at the Kalshi line

Every graded half that sat in a configured cell, live or shadow, counted on the side the cell leans: the final against the Kalshi 50-50 line at the break. A cell earns a lane here, at the market number, not against the model.

| sport | cell | mode | lane side | halves | on the lane side of the line | finals past the line, lane side |
|---|---|---|---|---|---|---|
| CBB | 15+ point favorite not up by 15 | shadow | under | 169 | 89 of 164 (54%) | +1.2 |
| CFB | favorite leading by 1-7 | shadow | over | 102 | 46 of 98 (47%) | +0.5 |
| CFB | first half 10+ over the pace | shadow | over | 58 | 29 of 57 (51%) | +1.1 |
| NFL | home favorite trailing | live | over | 13 | 8 of 13 (62%) | +1.7 |

## The go-live rules, and where each stands

Set on Nov 12, before the plays they judge (the Playbook has them in full).

- Plays on price: 8 of 50 graded since Nov 12, 5 won, $+15 on $62. Half stake stays (42 more to the review).
- Spot lane home_fav_trailing: 3 of 30 graded plays since Nov 12, 2 won, $+2 on $11. The lane stays at its stake (27 more to the review).
- Shadow cell CBB 15+ point favorite not up by 15 (under): 89 of 164 on its side of Kalshi's line (54%). Stays in shadow.
- Shadow cell CFB favorite leading by 1-7 (over): 46 of 98 on its side of Kalshi's line (47%). Stays in shadow (52 more to the first review).
- Shadow cell CFB first half 10+ over the pace (over): 29 of 57 on its side of Kalshi's line (51%). Stays in shadow (93 more to the first review).
- Resting orders, filled at the break (shadow fill model): 260 of 300 since Nov 12, $-349 on $3,054 (-11.4%). The resting block stays on the push (40 more to the review).

## Model against the market

Miss is the distance from the final total. Finals vs a line is the final minus that line (plus means the overs hit); the pregame total is the closing line the game was priced off.

| sport | games | model closer | ties | miss: model | miss: market | finals vs the market at the break | finals vs the pregame total |
|---|---|---|---|---|---|---|---|
| CBB | 1018 | 386 | 231 | 9.4 | 9.4 | +0.6 on 1018 (+1.6 SE), over 50% | +0.3 on 1018 (+0.6 SE), over 49% |
| CFB | 375 | 136 | 83 | 8.6 | 8.5 | +0.6 on 375 (+1.2 SE), over 46% | +0.3 on 375 (+0.3 SE), over 47% |
| NBA | 279 | 118 | 59 | 10.8 | 10.7 | -0.0 on 279 (-0.1 SE), over 44% | -1.5 on 279 (-1.3 SE), over 46% |
| NFL | 88 | 33 | 16 | 8.0 | 8.0 | +0.5 on 88 (+0.5 SE), over 50% | +0.7 on 88 (+0.5 SE), over 53% |

## Drift (this season against the model)

- CBB: finals vs the model -0.3 on 1020 games (-0.8 SE)
- CFB: finals vs the fair line +0.4 on 58 games (+0.2 SE)
- CFB: finals vs the model +0.2 on 319 games (+0.4 SE)
- NBA: finals vs the fair line -0.5 on 3 games (-0.0 SE)
- NBA: finals vs the model -0.1 on 276 games (-0.1 SE)
- NFL: finals vs the fair line +3.6 on 13 games (+1.4 SE)
- NFL: finals vs the model +0.0 on 75 games (+0.0 SE)

## Resting middles, what-if (assumes both legs filled)

| sport | window | games | hits | P&L |
|---|---|---|---|---|
| CBB | half | 1009 | 175 | $+2,239 |
| CBB SHADOW | half | 7 | 3 | $+69 |
| CFB | half | 316 | 43 | $+1,327 |
| NBA | half | 275 | 35 | $+1,376 |
| NBA | end of 3rd | 261 | 40 | $+627 |
| NFL | half | 74 | 12 | $+310 |

## Mismatch lane (college 28+), shadow shots

| slate | shots | won | risked | P&L |
|---|---|---|---|---|
| Nov 14 | 1 | 1 | $21 | $+4 |
| Nov 21 | 1 | 1 | $21 | $+4 |
| all | 2 | 2 | $43 | $+7 |

## Came and went (cleared between pushes, not played)

- nothing came and went yet

## Auto orders (shadow fill model: the ask touched the resting bid)

Per slate in data/desk/shadow/. A fill at the break is the market handing the middle over; a fill in play is the game moving against the leg. P&L at the break is what the night would have made with every resting order pulled when the break ended.

| sport | mode | nights | games | resting orders | would fill | at the break | middles both legs | both at the break | one leg | P&L all | P&L at the break | P&L in play | P&L (both) | P&L (lone) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CBB | shadow | 22 | 589 | 1168 | 860 | 244 | 273 of 590 | 9 | 314 | $-679 | $-211 | $-468 | $+645 | $-1,324 |
| CFB | shadow | 12 | 86 | 174 | 131 | 73 | 45 of 87 | 8 | 41 | $-328 | $-180 | $-148 | $+38 | $-366 |
| NBA | shadow | 30 | 190 | 1148 | 854 | 242 | 217 of 704 | 5 | 420 | $-600 | $+513 | $-1,113 | $+808 | $-1,408 |
| NFL | shadow | 7 | 36 | 72 | 54 | 41 | 18 of 36 | 6 | 18 | $-47 | $-36 | $-10 | $+67 | $-113 |

The same fills as a return on the money behind them (the dollars above ride on the size the shadow ran that week):

| sport | filled at the break | risked | P&L | return | filled in play | risked | P&L | return |
|---|---|---|---|---|---|---|---|---|
| CBB | 244 | $2,892 | $-211 | -7.3% | 616 | $7,320 | $-468 | -6.4% |
| CFB | 73 | $1,084 | $-180 | -16.6% | 58 | $829 | $-148 | -17.8% |
| NBA | 242 | $3,707 | $+513 | +13.8% | 612 | $9,184 | $-1,113 | -12.1% |
| NFL | 41 | $566 | $-36 | -6.4% | 13 | $178 | $-10 | -5.8% |
| ALL | 600 | $8,249 | $+86 | +1.0% | 1299 | $17,511 | $-1,739 | -9.9% |
