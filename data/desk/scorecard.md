# Halftime Desk scorecard

Written by the nightly export on 2026-12-24 (UTC) from the Supabase results table (3079 games, graded by the worker and the GitHub backup) plus the 0 games only log/results.csv has (graded before the mirror existed). One row a game window; 3497 windows on 3079 games. The repo scorecard (python watch.py --scorecard) sees only what reached the CSV; this one sees everything.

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
| Nov 24 to Nov 30 | CFB | 2 | 1 | $21 | $-2 |
| Nov 24 to Nov 30 | NFL | 2 | 2 | $13 | $+16 |
| Dec 1 to Dec 7 | NFL | 1 | 0 | $2 | $-2 |
| Dec 8 to Dec 14 | CBB | 3 | 3 | $112 | $+14 |
| Dec 15 to Dec 21 | CFB | 1 | 0 | $8 | $-8 |
| Dec 15 to Dec 21 | NFL | 2 | 1 | $6 | $+1 |
| all | all | 48 | 23 | $1,782 | $+255 |
| all, without the misreads | all | 42 | 20 | $1,117 | $-115 |

Misreads: 6 plays ($+370) from windows whose fair line sat 10+ points from the market, the quarter-break bug's signature (a quarter's score priced as a break; fixed Oct 25, claude/breaks-oct25.md): CFB WMU @ CMU Oct 17 $+106, NFL ARI @ LAR Oct 18 $+408, NBA DEN @ OKC Oct 22 (end of 3rd) $+251, NBA GS @ PHX Oct 24 (end of 3rd) $-132, NBA MIA @ CHA Oct 24 $-132, NBA LAC @ OKC Oct 25 (end of 3rd) $-132.

End of 3rd (NBA): 418 windows graded, 3 with a play, $-13 on $354.

## The tiers (live Nov 12)

What each live play was made on: the price (the desk number against the ask) or a spot lane. Misreads and shadow plays are left out. Plays on price run at half stake and the live lane at a quarter of full size until the rules below say otherwise.

| tier | when | plays | won | risked | P&L | return |
|---|---|---|---|---|---|---|
| plays on price | before Nov 12 | 20 | 6 | $881 | $-150 | -17.0% |
| plays on price | Nov 12 on | 15 | 10 | $213 | $+31 | +14.3% |
| spot lane: home_fav_trailing | before Nov 12 | 0 | 0 | $0 | $+0 |  |
| spot lane: home_fav_trailing | Nov 12 on | 7 | 4 | $23 | $+4 | +18.8% |

## Spot cells at the Kalshi line

Every graded half that sat in a configured cell, live or shadow, counted on the side the cell leans: the final against the Kalshi 50-50 line at the break. A cell earns a lane here, at the market number, not against the model.

| sport | cell | mode | lane side | halves | on the lane side of the line | finals past the line, lane side |
|---|---|---|---|---|---|---|
| CBB | 15+ point favorite not up by 15 | shadow | under | 323 | 155 of 317 (49%) | +0.0 |
| CFB | favorite leading by 1-7 | shadow | over | 121 | 58 of 115 (50%) | +1.0 |
| CFB | first half 10+ over the pace | shadow | over | 74 | 35 of 72 (49%) | +0.5 |
| NFL | home favorite trailing | live | over | 20 | 13 of 20 (65%) | +1.9 |

## The go-live rules, and where each stands

Set on Nov 12, before the plays they judge (the Playbook has them in full).

- Plays on price: 15 of 50 graded since Nov 12, 10 won, $+31 on $213. Half stake stays (35 more to the review).
- Spot lane home_fav_trailing: 7 of 30 graded plays since Nov 12, 4 won, $+4 on $23. The lane stays at its stake (23 more to the review).
- Shadow cell CBB 15+ point favorite not up by 15 (under): 155 of 317 on its side of Kalshi's line (49%). REVIEW: under half on 300, the cell is dropped.
- Shadow cell CFB favorite leading by 1-7 (over): 58 of 115 on its side of Kalshi's line (50%). Stays in shadow (35 more to the first review).
- Shadow cell CFB first half 10+ over the pace (over): 35 of 72 on its side of Kalshi's line (49%). Stays in shadow (78 more to the first review).
- Resting orders, filled at the break (shadow fill model): 594 of 300 since Nov 12, $-347 on $7,184 (-4.8%). The resting block stays on the push.

## Model against the market

Miss is the distance from the final total. Finals vs a line is the final minus that line (plus means the overs hit); the pregame total is the closing line the game was priced off.

| sport | games | model closer | ties | miss: model | miss: market | finals vs the market at the break | finals vs the pregame total |
|---|---|---|---|---|---|---|---|
| CBB | 2019 | 748 | 477 | 9.5 | 9.5 | +0.7 on 2019 (+2.6 SE), over 50% (past 2 SE, watch) | +0.3 on 2019 (+0.9 SE), over 50% |
| CFB | 457 | 167 | 97 | 8.5 | 8.5 | +0.9 on 457 (+1.8 SE), over 48% | +0.7 on 457 (+1.0 SE), over 49% |
| NBA | 432 | 172 | 99 | 10.5 | 10.4 | +0.1 on 432 (+0.1 SE), over 47% | -1.0 on 432 (-1.2 SE), over 47% |
| NFL | 131 | 52 | 28 | 7.6 | 7.7 | +0.5 on 131 (+0.6 SE), over 48% | +0.5 on 131 (+0.5 SE), over 54% |

## Drift (this season against the model)

- CBB: finals vs the model -0.1 on 2023 games (-0.5 SE)
- CFB: finals vs the fair line +0.4 on 58 games (+0.2 SE)
- CFB: finals vs the model +0.5 on 401 games (+0.9 SE)
- NBA: finals vs the fair line -0.5 on 3 games (-0.0 SE)
- NBA: finals vs the model +0.0 on 429 games (+0.0 SE)
- NFL: finals vs the fair line +3.6 on 13 games (+1.4 SE)
- NFL: finals vs the model +0.0 on 118 games (+0.0 SE)

## Resting middles, what-if (assumes both legs filled)

| sport | window | games | hits | P&L |
|---|---|---|---|---|
| CBB | half | 2010 | 348 | $+4,305 |
| CBB SHADOW | half | 7 | 3 | $+69 |
| CFB | half | 398 | 57 | $+1,640 |
| NBA | half | 428 | 51 | $+1,615 |
| NBA | end of 3rd | 410 | 69 | $+1,067 |
| NFL | half | 117 | 18 | $+397 |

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
| CBB | shadow | 46 | 1294 | 2597 | 1866 | 442 | 575 of 1304 | 14 | 716 | $-1,408 | $-183 | $-1,225 | $+1,399 | $-2,807 |
| CFB | shadow | 21 | 140 | 282 | 223 | 116 | 83 of 141 | 8 | 57 | $-318 | $-209 | $-109 | $+113 | $-432 |
| NBA | shadow | 50 | 285 | 1705 | 1247 | 304 | 314 of 1039 | 5 | 619 | $-1,109 | $+514 | $-1,623 | $+889 | $-1,998 |
| NFL | shadow | 15 | 69 | 138 | 107 | 72 | 38 of 69 | 10 | 31 | $-73 | $-34 | $-39 | $+101 | $-173 |

The same fills as a return on the money behind them (the dollars above ride on the size the shadow ran that week):

| sport | filled at the break | risked | P&L | return | filled in play | risked | P&L | return |
|---|---|---|---|---|---|---|---|---|
| CBB | 442 | $5,552 | $-183 | -3.3% | 1424 | $17,188 | $-1,225 | -7.1% |
| CFB | 116 | $1,716 | $-209 | -12.2% | 107 | $1,512 | $-109 | -7.2% |
| NBA | 304 | $4,145 | $+514 | +12.4% | 943 | $11,768 | $-1,623 | -13.8% |
| NFL | 72 | $966 | $-34 | -3.5% | 35 | $423 | $-39 | -9.1% |
| ALL | 934 | $12,378 | $+88 | +0.7% | 2509 | $30,891 | $-2,996 | -9.7% |
