# Halftime Desk scorecard

Written by the nightly export on 2026-12-19 (UTC) from the Supabase results table (2749 games, graded by the worker and the GitHub backup) plus the 0 games only log/results.csv has (graded before the mirror existed). One row a game window; 3125 windows on 2749 games. The repo scorecard (python watch.py --scorecard) sees only what reached the CSV; this one sees everything.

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

End of 3rd (NBA): 376 windows graded, 3 with a play, $-13 on $354.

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
| CBB | 15+ point favorite not up by 15 | shadow | under | 281 | 139 of 275 (51%) | +0.2 |
| CFB | favorite leading by 1-7 | shadow | over | 121 | 58 of 115 (50%) | +1.0 |
| CFB | first half 10+ over the pace | shadow | over | 70 | 34 of 69 (49%) | +0.6 |
| NFL | home favorite trailing | live | over | 16 | 10 of 16 (62%) | +1.7 |

## The go-live rules, and where each stands

Set on Nov 12, before the plays they judge (the Playbook has them in full).

- Plays on price: 14 of 50 graded since Nov 12, 10 won, $+38 on $206. Half stake stays (36 more to the review).
- Spot lane home_fav_trailing: 5 of 30 graded plays since Nov 12, 3 won, $+4 on $16. The lane stays at its stake (25 more to the review).
- Shadow cell CBB 15+ point favorite not up by 15 (under): 139 of 275 on its side of Kalshi's line (51%). Stays in shadow.
- Shadow cell CFB favorite leading by 1-7 (over): 58 of 115 on its side of Kalshi's line (50%). Stays in shadow (35 more to the first review).
- Shadow cell CFB first half 10+ over the pace (over): 34 of 69 on its side of Kalshi's line (49%). Stays in shadow (81 more to the first review).
- Resting orders, filled at the break (shadow fill model): 534 of 300 since Nov 12, $-322 on $6,364 (-5.1%). REVIEW: the break fills are losing more than 5 percent, the resting block comes off the push.

## Model against the market

Miss is the distance from the final total. Finals vs a line is the final minus that line (plus means the overs hit); the pregame total is the closing line the game was priced off.

| sport | games | model closer | ties | miss: model | miss: market | finals vs the market at the break | finals vs the pregame total |
|---|---|---|---|---|---|---|---|
| CBB | 1761 | 654 | 412 | 9.6 | 9.6 | +0.8 on 1761 (+2.7 SE), over 50% (past 2 SE, watch) | +0.4 on 1761 (+1.1 SE), over 50% |
| CFB | 445 | 163 | 96 | 8.5 | 8.5 | +0.8 on 445 (+1.6 SE), over 48% | +0.6 on 445 (+0.9 SE), over 49% |
| NBA | 390 | 158 | 89 | 10.4 | 10.4 | +0.3 on 390 (+0.5 SE), over 48% | -0.9 on 390 (-1.0 SE), over 48% |
| NFL | 116 | 46 | 24 | 7.4 | 7.5 | +0.4 on 116 (+0.4 SE), over 47% | +0.6 on 116 (+0.5 SE), over 53% |

## Drift (this season against the model)

- CBB: finals vs the model -0.1 on 1765 games (-0.3 SE)
- CFB: finals vs the fair line +0.4 on 58 games (+0.2 SE)
- CFB: finals vs the model +0.4 on 389 games (+0.8 SE)
- NBA: finals vs the fair line -0.5 on 3 games (-0.0 SE)
- NBA: finals vs the model +0.2 on 387 games (+0.3 SE)
- NFL: finals vs the fair line +3.6 on 13 games (+1.4 SE)
- NFL: finals vs the model -0.1 on 103 games (-0.2 SE)

## Resting middles, what-if (assumes both legs filled)

| sport | window | games | hits | P&L |
|---|---|---|---|---|
| CBB | half | 1752 | 303 | $+3,742 |
| CBB SHADOW | half | 7 | 3 | $+69 |
| CFB | half | 386 | 54 | $+1,524 |
| NBA | half | 386 | 46 | $+1,544 |
| NBA | end of 3rd | 368 | 59 | $+858 |
| NFL | half | 102 | 16 | $+375 |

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
| CBB | shadow | 41 | 1104 | 2216 | 1598 | 404 | 495 of 1113 | 13 | 608 | $-1,257 | $-161 | $-1,096 | $+1,187 | $-2,444 |
| CFB | shadow | 17 | 131 | 264 | 208 | 110 | 77 of 132 | 8 | 54 | $-384 | $-240 | $-144 | $+48 | $-432 |
| NBA | shadow | 45 | 265 | 1596 | 1178 | 298 | 299 of 975 | 5 | 580 | $-814 | $+534 | $-1,349 | $+867 | $-1,682 |
| NFL | shadow | 13 | 57 | 114 | 88 | 62 | 31 of 57 | 9 | 26 | $-43 | $-20 | $-22 | $+111 | $-154 |

The same fills as a return on the money behind them (the dollars above ride on the size the shadow ran that week):

| sport | filled at the break | risked | P&L | return | filled in play | risked | P&L | return |
|---|---|---|---|---|---|---|---|---|
| CBB | 404 | $5,005 | $-161 | -3.2% | 1194 | $14,196 | $-1,096 | -7.7% |
| CFB | 110 | $1,603 | $-240 | -14.9% | 98 | $1,356 | $-144 | -10.6% |
| NBA | 298 | $4,094 | $+534 | +13.1% | 880 | $11,090 | $-1,349 | -12.2% |
| NFL | 62 | $856 | $-20 | -2.4% | 26 | $324 | $-22 | -6.9% |
| ALL | 874 | $11,558 | $+113 | +1.0% | 2198 | $26,966 | $-2,611 | -9.7% |
