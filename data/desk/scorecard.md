# Halftime Desk scorecard

Written by the nightly export on 2026-12-23 (UTC) from the Supabase results table (3051 games, graded by the worker and the GitHub backup) plus the 0 games only log/results.csv has (graded before the mirror existed). One row a game window; 3454 windows on 3051 games. The repo scorecard (python watch.py --scorecard) sees only what reached the CSV; this one sees everything.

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

End of 3rd (NBA): 403 windows graded, 3 with a play, $-13 on $354.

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
| CBB | 15+ point favorite not up by 15 | shadow | under | 321 | 154 of 315 (49%) | -0.0 |
| CFB | favorite leading by 1-7 | shadow | over | 121 | 58 of 115 (50%) | +1.0 |
| CFB | first half 10+ over the pace | shadow | over | 73 | 35 of 72 (49%) | +0.5 |
| NFL | home favorite trailing | live | over | 20 | 13 of 20 (65%) | +1.9 |

## The go-live rules, and where each stands

Set on Nov 12, before the plays they judge (the Playbook has them in full).

- Plays on price: 15 of 50 graded since Nov 12, 10 won, $+31 on $213. Half stake stays (35 more to the review).
- Spot lane home_fav_trailing: 7 of 30 graded plays since Nov 12, 4 won, $+4 on $23. The lane stays at its stake (23 more to the review).
- Shadow cell CBB 15+ point favorite not up by 15 (under): 154 of 315 on its side of Kalshi's line (49%). REVIEW: under half on 300, the cell is dropped.
- Shadow cell CFB favorite leading by 1-7 (over): 58 of 115 on its side of Kalshi's line (50%). Stays in shadow (35 more to the first review).
- Shadow cell CFB first half 10+ over the pace (over): 35 of 72 on its side of Kalshi's line (49%). Stays in shadow (78 more to the first review).
- Resting orders, filled at the break (shadow fill model): 584 of 300 since Nov 12, $-338 on $7,022 (-4.8%). The resting block stays on the push.

## Model against the market

Miss is the distance from the final total. Finals vs a line is the final minus that line (plus means the overs hit); the pregame total is the closing line the game was priced off.

| sport | games | model closer | ties | miss: model | miss: market | finals vs the market at the break | finals vs the pregame total |
|---|---|---|---|---|---|---|---|
| CBB | 2010 | 746 | 472 | 9.5 | 9.5 | +0.7 on 2010 (+2.5 SE), over 50% (past 2 SE, watch) | +0.3 on 2010 (+0.9 SE), over 50% |
| CFB | 453 | 165 | 97 | 8.6 | 8.5 | +0.9 on 453 (+1.8 SE), over 48% | +0.7 on 453 (+1.0 SE), over 49% |
| NBA | 417 | 167 | 94 | 10.4 | 10.4 | +0.1 on 417 (+0.2 SE), over 47% | -1.0 on 417 (-1.2 SE), over 47% |
| NFL | 131 | 52 | 28 | 7.6 | 7.7 | +0.5 on 131 (+0.6 SE), over 48% | +0.5 on 131 (+0.5 SE), over 54% |

## Drift (this season against the model)

- CBB: finals vs the model -0.1 on 2014 games (-0.5 SE)
- CFB: finals vs the fair line +0.4 on 58 games (+0.2 SE)
- CFB: finals vs the model +0.5 on 397 games (+1.0 SE)
- NBA: finals vs the fair line -0.5 on 3 games (-0.0 SE)
- NBA: finals vs the model +0.1 on 414 games (+0.1 SE)
- NFL: finals vs the fair line +3.6 on 13 games (+1.4 SE)
- NFL: finals vs the model +0.0 on 118 games (+0.0 SE)

## Resting middles, what-if (assumes both legs filled)

| sport | window | games | hits | P&L |
|---|---|---|---|---|
| CBB | half | 2001 | 348 | $+4,333 |
| CBB SHADOW | half | 7 | 3 | $+69 |
| CFB | half | 394 | 55 | $+1,561 |
| NBA | half | 413 | 50 | $+1,603 |
| NBA | end of 3rd | 395 | 66 | $+995 |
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
| CBB | shadow | 45 | 1285 | 2579 | 1852 | 438 | 570 of 1295 | 14 | 712 | $-1,328 | $-169 | $-1,159 | $+1,412 | $-2,740 |
| CFB | shadow | 20 | 137 | 276 | 218 | 114 | 81 of 138 | 8 | 56 | $-368 | $-243 | $-124 | $+89 | $-457 |
| NBA | shadow | 49 | 274 | 1645 | 1215 | 300 | 308 of 1003 | 5 | 599 | $-901 | $+543 | $-1,444 | $+899 | $-1,799 |
| NFL | shadow | 15 | 69 | 138 | 107 | 72 | 38 of 69 | 10 | 31 | $-73 | $-34 | $-39 | $+101 | $-173 |

The same fills as a return on the money behind them (the dollars above ride on the size the shadow ran that week):

| sport | filled at the break | risked | P&L | return | filled in play | risked | P&L | return |
|---|---|---|---|---|---|---|---|---|
| CBB | 438 | $5,475 | $-169 | -3.1% | 1414 | $16,996 | $-1,159 | -6.8% |
| CFB | 114 | $1,676 | $-243 | -14.5% | 104 | $1,452 | $-124 | -8.6% |
| NBA | 300 | $4,100 | $+543 | +13.3% | 915 | $11,393 | $-1,444 | -12.7% |
| NFL | 72 | $966 | $-34 | -3.5% | 35 | $423 | $-39 | -9.1% |
| ALL | 924 | $12,217 | $+97 | +0.8% | 2468 | $30,263 | $-2,766 | -9.1% |
