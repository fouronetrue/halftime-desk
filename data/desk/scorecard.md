# Halftime Desk scorecard

Written by the nightly export on 2026-12-17 (UTC) from the Supabase results table (2679 games, graded by the worker and the GitHub backup) plus the 0 games only log/results.csv has (graded before the mirror existed). One row a game window; 3040 windows on 2679 games. The repo scorecard (python watch.py --scorecard) sees only what reached the CSV; this one sees everything.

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
| all | all | 45 | 22 | $1,768 | $+262 |
| all, without the misreads | all | 39 | 19 | $1,103 | $-108 |

Misreads: 6 plays ($+370) from windows whose fair line sat 10+ points from the market, the quarter-break bug's signature (a quarter's score priced as a break; fixed Oct 25, claude/breaks-oct25.md): CFB WMU @ CMU Oct 17 $+106, NFL ARI @ LAR Oct 18 $+408, NBA DEN @ OKC Oct 22 (end of 3rd) $+251, NBA GS @ PHX Oct 24 (end of 3rd) $-132, NBA MIA @ CHA Oct 24 $-132, NBA LAC @ OKC Oct 25 (end of 3rd) $-132.

End of 3rd (NBA): 361 windows graded, 3 with a play, $-13 on $354.

## The tiers (live Nov 12)

What each live play was made on: the price (the desk number against the ask) or a spot lane. Misreads and shadow plays are left out. Plays on price run at half stake and the live lane at a quarter of full size until the rules below say otherwise.

| tier | when | plays | won | risked | P&L | return |
|---|---|---|---|---|---|---|
| plays on price | before Nov 12 | 20 | 6 | $881 | $-150 | -17.0% |
| plays on price | Nov 12 on | 14 | 10 | $206 | $+38 | +18.7% |
| spot lane: home_fav_trailing | before Nov 12 | 0 | 0 | $0 | $+0 |  |
| spot lane: home_fav_trailing | Nov 12 on | 5 | 3 | $16 | $+4 | +21.7% |

## Spot cells at the Kalshi line

Every graded half that sat in a configured cell, live or shadow, counted on the side the cell leans: the final against the Kalshi 50-50 line at the break. A cell earns a lane here, at the market number, not against the model.

| sport | cell | mode | lane side | halves | on the lane side of the line | finals past the line, lane side |
|---|---|---|---|---|---|---|
| CBB | 15+ point favorite not up by 15 | shadow | under | 272 | 133 of 266 (50%) | +0.2 |
| CFB | favorite leading by 1-7 | shadow | over | 121 | 58 of 115 (50%) | +1.0 |
| CFB | first half 10+ over the pace | shadow | over | 69 | 34 of 68 (50%) | +0.8 |
| NFL | home favorite trailing | live | over | 16 | 10 of 16 (62%) | +1.7 |

## The go-live rules, and where each stands

Set on Nov 12, before the plays they judge (the Playbook has them in full).

- Plays on price: 14 of 50 graded since Nov 12, 10 won, $+38 on $206. Half stake stays (36 more to the review).
- Spot lane home_fav_trailing: 5 of 30 graded plays since Nov 12, 3 won, $+4 on $16. The lane stays at its stake (25 more to the review).
- Shadow cell CBB 15+ point favorite not up by 15 (under): 133 of 266 on its side of Kalshi's line (50%). Stays in shadow.
- Shadow cell CFB favorite leading by 1-7 (over): 58 of 115 on its side of Kalshi's line (50%). Stays in shadow (35 more to the first review).
- Shadow cell CFB first half 10+ over the pace (over): 34 of 68 on its side of Kalshi's line (50%). Stays in shadow (82 more to the first review).
- Resting orders, filled at the break (shadow fill model): 522 of 300 since Nov 12, $-342 on $6,225 (-5.5%). REVIEW: the break fills are losing more than 5 percent, the resting block comes off the push.

## Model against the market

Miss is the distance from the final total. Finals vs a line is the final minus that line (plus means the overs hit); the pregame total is the closing line the game was priced off.

| sport | games | model closer | ties | miss: model | miss: market | finals vs the market at the break | finals vs the pregame total |
|---|---|---|---|---|---|---|---|
| CBB | 1711 | 640 | 394 | 9.5 | 9.5 | +0.7 on 1711 (+2.2 SE), over 50% (past 2 SE, watch) | +0.2 on 1711 (+0.6 SE), over 50% |
| CFB | 442 | 162 | 95 | 8.5 | 8.4 | +0.8 on 442 (+1.6 SE), over 48% | +0.6 on 442 (+0.8 SE), over 49% |
| NBA | 375 | 151 | 87 | 10.5 | 10.4 | +0.2 on 375 (+0.2 SE), over 47% | -1.1 on 375 (-1.2 SE), over 48% |
| NFL | 115 | 46 | 23 | 7.5 | 7.6 | +0.4 on 115 (+0.4 SE), over 46% | +0.6 on 115 (+0.5 SE), over 53% |

## Drift (this season against the model)

- CBB: finals vs the model -0.2 on 1715 games (-0.7 SE)
- CFB: finals vs the fair line +0.4 on 58 games (+0.2 SE)
- CFB: finals vs the model +0.4 on 386 games (+0.8 SE)
- NBA: finals vs the fair line -0.5 on 3 games (-0.0 SE)
- NBA: finals vs the model +0.1 on 372 games (+0.1 SE)
- NFL: finals vs the fair line +3.6 on 13 games (+1.4 SE)
- NFL: finals vs the model -0.1 on 102 games (-0.2 SE)

## Resting middles, what-if (assumes both legs filled)

| sport | window | games | hits | P&L |
|---|---|---|---|---|
| CBB | half | 1702 | 299 | $+3,780 |
| CBB SHADOW | half | 7 | 3 | $+69 |
| CFB | half | 383 | 54 | $+1,529 |
| NBA | half | 371 | 44 | $+1,515 |
| NBA | end of 3rd | 354 | 56 | $+819 |
| NFL | half | 101 | 16 | $+376 |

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
| CBB | shadow | 39 | 1078 | 2162 | 1558 | 396 | 481 of 1087 | 13 | 596 | $-1,200 | $-188 | $-1,012 | $+1,210 | $-2,409 |
| CFB | shadow | 16 | 129 | 260 | 204 | 109 | 75 of 130 | 8 | 54 | $-381 | $-227 | $-154 | $+51 | $-432 |
| NBA | shadow | 43 | 261 | 1572 | 1161 | 296 | 296 of 961 | 5 | 569 | $-804 | $+538 | $-1,342 | $+870 | $-1,674 |
| NFL | shadow | 12 | 56 | 112 | 86 | 61 | 30 of 56 | 9 | 26 | $-42 | $-30 | $-12 | $+112 | $-154 |

The same fills as a return on the money behind them (the dollars above ride on the size the shadow ran that week):

| sport | filled at the break | risked | P&L | return | filled in play | risked | P&L | return |
|---|---|---|---|---|---|---|---|---|
| CBB | 396 | $4,910 | $-188 | -3.8% | 1162 | $13,923 | $-1,012 | -7.3% |
| CFB | 109 | $1,591 | $-227 | -14.3% | 95 | $1,331 | $-154 | -11.6% |
| NBA | 296 | $4,076 | $+538 | +13.2% | 865 | $11,012 | $-1,342 | -12.2% |
| NFL | 61 | $843 | $-30 | -3.5% | 25 | $314 | $-12 | -3.9% |
| ALL | 862 | $11,419 | $+93 | +0.8% | 2147 | $26,580 | $-2,520 | -9.5% |
