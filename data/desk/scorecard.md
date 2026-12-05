# Halftime Desk scorecard

Written by the nightly export on 2026-12-05 (UTC) from the Supabase results table (2167 games, graded by the worker and the GitHub backup) plus the 0 games only log/results.csv has (graded before the mirror existed). One row a game window; 2479 windows on 2167 games. The repo scorecard (python watch.py --scorecard) sees only what reached the CSV; this one sees everything.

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
| Dec 1 to Dec 4 | NFL | 1 | 0 | $2 | $-2 |
| all | all | 42 | 19 | $1,655 | $+249 |
| all, without the misreads | all | 36 | 16 | $990 | $-121 |

Misreads: 6 plays ($+370) from windows whose fair line sat 10+ points from the market, the quarter-break bug's signature (a quarter's score priced as a break; fixed Oct 25, claude/breaks-oct25.md): CFB WMU @ CMU Oct 17 $+106, NFL ARI @ LAR Oct 18 $+408, NBA DEN @ OKC Oct 22 (end of 3rd) $+251, NBA GS @ PHX Oct 24 (end of 3rd) $-132, NBA MIA @ CHA Oct 24 $-132, NBA LAC @ OKC Oct 25 (end of 3rd) $-132.

End of 3rd (NBA): 312 windows graded, 3 with a play, $-13 on $354.

## The tiers (live Nov 12)

What each live play was made on: the price (the desk number against the ask) or a spot lane. Misreads and shadow plays are left out. Plays on price run at half stake and the live lane at a quarter of full size until the rules below say otherwise.

| tier | when | plays | won | risked | P&L | return |
|---|---|---|---|---|---|---|
| plays on price | before Nov 12 | 20 | 6 | $881 | $-150 | -17.0% |
| plays on price | Nov 12 on | 11 | 7 | $93 | $+25 | +26.7% |
| spot lane: home_fav_trailing | before Nov 12 | 0 | 0 | $0 | $+0 |  |
| spot lane: home_fav_trailing | Nov 12 on | 5 | 3 | $16 | $+4 | +21.7% |

## Spot cells at the Kalshi line

Every graded half that sat in a configured cell, live or shadow, counted on the side the cell leans: the final against the Kalshi 50-50 line at the break. A cell earns a lane here, at the market number, not against the model.

| sport | cell | mode | lane side | halves | on the lane side of the line | finals past the line, lane side |
|---|---|---|---|---|---|---|
| CBB | 15+ point favorite not up by 15 | shadow | under | 201 | 104 of 195 (53%) | +0.8 |
| CFB | favorite leading by 1-7 | shadow | over | 117 | 56 of 112 (50%) | +0.9 |
| CFB | first half 10+ over the pace | shadow | over | 66 | 33 of 65 (51%) | +0.9 |
| NFL | home favorite trailing | live | over | 16 | 10 of 16 (62%) | +1.7 |

## The go-live rules, and where each stands

Set on Nov 12, before the plays they judge (the Playbook has them in full).

- Plays on price: 11 of 50 graded since Nov 12, 7 won, $+25 on $93. Half stake stays (39 more to the review).
- Spot lane home_fav_trailing: 5 of 30 graded plays since Nov 12, 3 won, $+4 on $16. The lane stays at its stake (25 more to the review).
- Shadow cell CBB 15+ point favorite not up by 15 (under): 104 of 195 on its side of Kalshi's line (53%). Stays in shadow.
- Shadow cell CFB favorite leading by 1-7 (over): 56 of 112 on its side of Kalshi's line (50%). Stays in shadow (38 more to the first review).
- Shadow cell CFB first half 10+ over the pace (over): 33 of 65 on its side of Kalshi's line (51%). Stays in shadow (85 more to the first review).
- Resting orders, filled at the break (shadow fill model): 417 of 300 since Nov 12, $-266 on $4,691 (-5.7%). REVIEW: the break fills are losing more than 5 percent, the resting block comes off the push.

## Model against the market

Miss is the distance from the final total. Finals vs a line is the final minus that line (plus means the overs hit); the pregame total is the closing line the game was priced off.

| sport | games | model closer | ties | miss: model | miss: market | finals vs the market at the break | finals vs the pregame total |
|---|---|---|---|---|---|---|---|
| CBB | 1286 | 489 | 300 | 9.5 | 9.5 | +0.7 on 1286 (+2.1 SE), over 50% (past 2 SE, watch) | +0.4 on 1286 (+0.9 SE), over 50% |
| CFB | 433 | 157 | 95 | 8.6 | 8.5 | +0.8 on 433 (+1.6 SE), over 48% | +0.5 on 433 (+0.7 SE), over 48% |
| NBA | 325 | 134 | 69 | 10.5 | 10.5 | +0.0 on 325 (+0.0 SE), over 46% | -1.3 on 325 (-1.3 SE), over 46% |
| NFL | 100 | 39 | 19 | 7.5 | 7.6 | +0.5 on 100 (+0.5 SE), over 48% | +0.7 on 100 (+0.5 SE), over 54% |

## Drift (this season against the model)

- CBB: finals vs the model -0.2 on 1288 games (-0.5 SE)
- CFB: finals vs the fair line +0.4 on 58 games (+0.2 SE)
- CFB: finals vs the model +0.4 on 377 games (+0.7 SE)
- NBA: finals vs the fair line -0.5 on 3 games (-0.0 SE)
- NBA: finals vs the model -0.0 on 322 games (-0.1 SE)
- NFL: finals vs the fair line +3.6 on 13 games (+1.4 SE)
- NFL: finals vs the model -0.0 on 87 games (-0.0 SE)

## Resting middles, what-if (assumes both legs filled)

| sport | window | games | hits | P&L |
|---|---|---|---|---|
| CBB | half | 1277 | 228 | $+2,852 |
| CBB SHADOW | half | 7 | 3 | $+69 |
| CFB | half | 374 | 52 | $+1,498 |
| NBA | half | 321 | 40 | $+1,442 |
| NBA | end of 3rd | 305 | 45 | $+658 |
| NFL | half | 86 | 16 | $+399 |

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
| CBB | shadow | 29 | 832 | 1658 | 1189 | 319 | 367 of 835 | 9 | 455 | $-807 | $-130 | $-678 | $+906 | $-1,713 |
| CFB | shadow | 14 | 126 | 254 | 196 | 107 | 72 of 127 | 8 | 52 | $-380 | $-228 | $-152 | $+54 | $-433 |
| NBA | shadow | 36 | 229 | 1399 | 1040 | 277 | 267 of 854 | 5 | 506 | $-745 | $+562 | $-1,307 | $+788 | $-1,533 |
| NFL | shadow | 10 | 48 | 96 | 73 | 54 | 25 of 48 | 9 | 23 | $-2 | $-35 | $+33 | $+120 | $-122 |

The same fills as a return on the money behind them (the dollars above ride on the size the shadow ran that week):

| sport | filled at the break | risked | P&L | return | filled in play | risked | P&L | return |
|---|---|---|---|---|---|---|---|---|
| CBB | 319 | $3,644 | $-130 | -3.6% | 870 | $9,858 | $-678 | -6.9% |
| CFB | 107 | $1,569 | $-228 | -14.5% | 89 | $1,264 | $-152 | -12.0% |
| NBA | 277 | $3,908 | $+562 | +14.4% | 763 | $10,191 | $-1,307 | -12.8% |
| NFL | 54 | $765 | $-35 | -4.6% | 19 | $242 | $+33 | +13.6% |
| ALL | 757 | $9,885 | $+169 | +1.7% | 1741 | $21,555 | $-2,104 | -9.8% |
