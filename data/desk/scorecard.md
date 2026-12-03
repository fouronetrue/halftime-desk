# Halftime Desk scorecard

Written by the nightly export on 2026-12-03 (UTC) from the Supabase results table (2114 games, graded by the worker and the GitHub backup) plus the 0 games only log/results.csv has (graded before the mirror existed). One row a game window; 2421 windows on 2114 games. The repo scorecard (python watch.py --scorecard) sees only what reached the CSV; this one sees everything.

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
| all | all | 41 | 19 | $1,653 | $+251 |
| all, without the misreads | all | 35 | 16 | $988 | $-119 |

Misreads: 6 plays ($+370) from windows whose fair line sat 10+ points from the market, the quarter-break bug's signature (a quarter's score priced as a break; fixed Oct 25, claude/breaks-oct25.md): CFB WMU @ CMU Oct 17 $+106, NFL ARI @ LAR Oct 18 $+408, NBA DEN @ OKC Oct 22 (end of 3rd) $+251, NBA GS @ PHX Oct 24 (end of 3rd) $-132, NBA MIA @ CHA Oct 24 $-132, NBA LAC @ OKC Oct 25 (end of 3rd) $-132.

End of 3rd (NBA): 307 windows graded, 3 with a play, $-13 on $354.

## The tiers (live Nov 12)

What each live play was made on: the price (the desk number against the ask) or a spot lane. Misreads and shadow plays are left out. Plays on price run at half stake and the live lane at a quarter of full size until the rules below say otherwise.

| tier | when | plays | won | risked | P&L | return |
|---|---|---|---|---|---|---|
| plays on price | before Nov 12 | 20 | 6 | $881 | $-150 | -17.0% |
| plays on price | Nov 12 on | 11 | 7 | $93 | $+25 | +26.7% |
| spot lane: home_fav_trailing | before Nov 12 | 0 | 0 | $0 | $+0 |  |
| spot lane: home_fav_trailing | Nov 12 on | 4 | 3 | $15 | $+5 | +37.7% |

## Spot cells at the Kalshi line

Every graded half that sat in a configured cell, live or shadow, counted on the side the cell leans: the final against the Kalshi 50-50 line at the break. A cell earns a lane here, at the market number, not against the model.

| sport | cell | mode | lane side | halves | on the lane side of the line | finals past the line, lane side |
|---|---|---|---|---|---|---|
| CBB | 15+ point favorite not up by 15 | shadow | under | 200 | 103 of 194 (53%) | +0.7 |
| CFB | favorite leading by 1-7 | shadow | over | 115 | 55 of 110 (50%) | +0.9 |
| CFB | first half 10+ over the pace | shadow | over | 66 | 33 of 65 (51%) | +0.9 |
| NFL | home favorite trailing | live | over | 15 | 10 of 15 (67%) | +2.5 |

## The go-live rules, and where each stands

Set on Nov 12, before the plays they judge (the Playbook has them in full).

- Plays on price: 11 of 50 graded since Nov 12, 7 won, $+25 on $93. Half stake stays (39 more to the review).
- Spot lane home_fav_trailing: 4 of 30 graded plays since Nov 12, 3 won, $+5 on $15. The lane stays at its stake (26 more to the review).
- Shadow cell CBB 15+ point favorite not up by 15 (under): 103 of 194 on its side of Kalshi's line (53%). Stays in shadow.
- Shadow cell CFB favorite leading by 1-7 (over): 55 of 110 on its side of Kalshi's line (50%). Stays in shadow (40 more to the first review).
- Shadow cell CFB first half 10+ over the pace (over): 33 of 65 on its side of Kalshi's line (51%). Stays in shadow (85 more to the first review).
- Resting orders, filled at the break (shadow fill model): 402 of 300 since Nov 12, $-233 on $4,588 (-5.1%). REVIEW: the break fills are losing more than 5 percent, the resting block comes off the push.

## Model against the market

Miss is the distance from the final total. Finals vs a line is the final minus that line (plus means the overs hit); the pregame total is the closing line the game was priced off.

| sport | games | model closer | ties | miss: model | miss: market | finals vs the market at the break | finals vs the pregame total |
|---|---|---|---|---|---|---|---|
| CBB | 1246 | 479 | 287 | 9.5 | 9.5 | +0.7 on 1246 (+2.1 SE), over 51% (past 2 SE, watch) | +0.4 on 1246 (+0.9 SE), over 50% |
| CFB | 428 | 156 | 93 | 8.6 | 8.5 | +0.8 on 428 (+1.5 SE), over 47% | +0.5 on 428 (+0.7 SE), over 48% |
| NBA | 320 | 132 | 68 | 10.4 | 10.4 | -0.1 on 320 (-0.1 SE), over 46% | -1.4 on 320 (-1.4 SE), over 46% |
| NFL | 99 | 39 | 19 | 7.5 | 7.6 | +0.6 on 99 (+0.6 SE), over 48% | +0.9 on 99 (+0.7 SE), over 55% |

## Drift (this season against the model)

- CBB: finals vs the model -0.1 on 1248 games (-0.4 SE)
- CFB: finals vs the fair line +0.4 on 58 games (+0.2 SE)
- CFB: finals vs the model +0.4 on 372 games (+0.7 SE)
- NBA: finals vs the fair line -0.5 on 3 games (-0.0 SE)
- NBA: finals vs the model -0.1 on 317 games (-0.2 SE)
- NFL: finals vs the fair line +3.6 on 13 games (+1.4 SE)
- NFL: finals vs the model +0.1 on 86 games (+0.1 SE)

## Resting middles, what-if (assumes both legs filled)

| sport | window | games | hits | P&L |
|---|---|---|---|---|
| CBB | half | 1237 | 215 | $+2,679 |
| CBB SHADOW | half | 7 | 3 | $+69 |
| CFB | half | 369 | 51 | $+1,482 |
| NBA | half | 316 | 40 | $+1,447 |
| NBA | end of 3rd | 300 | 45 | $+666 |
| NFL | half | 85 | 16 | $+400 |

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
| CBB | shadow | 26 | 774 | 1538 | 1123 | 312 | 351 of 776 | 9 | 421 | $-780 | $-125 | $-655 | $+892 | $-1,672 |
| CFB | shadow | 12 | 119 | 240 | 188 | 103 | 69 of 120 | 8 | 50 | $-376 | $-227 | $-148 | $+57 | $-432 |
| NBA | shadow | 34 | 224 | 1366 | 1018 | 274 | 262 of 834 | 5 | 494 | $-703 | $+579 | $-1,282 | $+793 | $-1,495 |
| NFL | shadow | 9 | 47 | 94 | 72 | 53 | 25 of 47 | 9 | 22 | $+8 | $-25 | $+33 | $+120 | $-112 |

The same fills as a return on the money behind them (the dollars above ride on the size the shadow ran that week):

| sport | filled at the break | risked | P&L | return | filled in play | risked | P&L | return |
|---|---|---|---|---|---|---|---|---|
| CBB | 312 | $3,610 | $-125 | -3.5% | 811 | $9,414 | $-655 | -7.0% |
| CFB | 103 | $1,527 | $-227 | -14.9% | 85 | $1,219 | $-148 | -12.2% |
| NBA | 274 | $3,891 | $+579 | +14.9% | 744 | $10,088 | $-1,282 | -12.7% |
| NFL | 53 | $755 | $-25 | -3.4% | 19 | $242 | $+33 | +13.6% |
| ALL | 742 | $9,783 | $+201 | +2.1% | 1659 | $20,964 | $-2,052 | -9.8% |
