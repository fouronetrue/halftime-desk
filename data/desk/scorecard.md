# Halftime Desk scorecard

Written by the nightly export on 2026-12-30 (UTC) from the Supabase results table (3228 games, graded by the worker and the GitHub backup) plus the 0 games only log/results.csv has (graded before the mirror existed). One row a game window; 3684 windows on 3228 games. The repo scorecard (python watch.py --scorecard) sees only what reached the CSV; this one sees everything.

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
| Dec 22 to Dec 28 | CFB | 1 | 0 | $8 | $-8 |
| Dec 22 to Dec 28 | NFL | 1 | 0 | $12 | $-12 |
| Dec 29 to Dec 29 | CFB | 1 | 1 | $7 | $+9 |
| all | all | 51 | 24 | $1,809 | $+244 |
| all, without the misreads | all | 45 | 21 | $1,144 | $-126 |

Misreads: 6 plays ($+370) from windows whose fair line sat 10+ points from the market, the quarter-break bug's signature (a quarter's score priced as a break; fixed Oct 25, claude/breaks-oct25.md): CFB WMU @ CMU Oct 17 $+106, NFL ARI @ LAR Oct 18 $+408, NBA DEN @ OKC Oct 22 (end of 3rd) $+251, NBA GS @ PHX Oct 24 (end of 3rd) $-132, NBA MIA @ CHA Oct 24 $-132, NBA LAC @ OKC Oct 25 (end of 3rd) $-132.

End of 3rd (NBA): 456 windows graded, 3 with a play, $-13 on $354.

## The tiers (live Nov 12)

What each live play was made on: the price (the desk number against the ask) or a spot lane. Misreads and shadow plays are left out. Plays on price run at half stake and the live lane at a quarter of full size until the rules below say otherwise.

| tier | when | plays | won | risked | P&L | return |
|---|---|---|---|---|---|---|
| plays on price | before Nov 12 | 20 | 6 | $881 | $-150 | -17.0% |
| plays on price | Nov 12 on | 18 | 11 | $241 | $+19 | +8.0% |
| spot lane: home_fav_trailing | before Nov 12 | 0 | 0 | $0 | $+0 |  |
| spot lane: home_fav_trailing | Nov 12 on | 7 | 4 | $23 | $+4 | +18.8% |

## Spot cells at the Kalshi line

Every graded half that sat in a configured cell, live or shadow, counted on the side the cell leans: the final against the Kalshi 50-50 line at the break. A cell earns a lane here, at the market number, not against the model.

| sport | cell | mode | lane side | halves | on the lane side of the line | finals past the line, lane side |
|---|---|---|---|---|---|---|
| CBB | 15+ point favorite not up by 15 | shadow | under | 345 | 169 of 339 (50%) | +0.2 |
| CFB | favorite leading by 1-7 | shadow | over | 126 | 60 of 120 (50%) | +1.0 |
| CFB | first half 10+ over the pace | shadow | over | 77 | 35 of 74 (47%) | +0.3 |
| NFL | home favorite trailing | live | over | 21 | 13 of 21 (62%) | +1.8 |

## The go-live rules, and where each stands

Set on Nov 12, before the plays they judge (the Playbook has them in full).

- Plays on price: 18 of 50 graded since Nov 12, 11 won, $+19 on $241. Half stake stays (32 more to the review).
- Spot lane home_fav_trailing: 7 of 30 graded plays since Nov 12, 4 won, $+4 on $23. The lane stays at its stake (23 more to the review).
- Shadow cell CBB 15+ point favorite not up by 15 (under): 169 of 339 on its side of Kalshi's line (50%). REVIEW: under half on 300, the cell is dropped.
- Shadow cell CFB favorite leading by 1-7 (over): 60 of 120 on its side of Kalshi's line (50%). Stays in shadow (30 more to the first review).
- Shadow cell CFB first half 10+ over the pace (over): 35 of 74 on its side of Kalshi's line (47%). Stays in shadow (76 more to the first review).
- Resting orders, filled at the break (shadow fill model): 642 of 300 since Nov 12, $-281 on $8,025 (-3.5%). The resting block stays on the push.

## Model against the market

Miss is the distance from the final total. Finals vs a line is the final minus that line (plus means the overs hit); the pregame total is the closing line the game was priced off.

| sport | games | model closer | ties | miss: model | miss: market | finals vs the market at the break | finals vs the pregame total |
|---|---|---|---|---|---|---|---|
| CBB | 2102 | 780 | 498 | 9.4 | 9.4 | +0.7 on 2102 (+2.7 SE), over 50% (past 2 SE, watch) | +0.4 on 2102 (+1.0 SE), over 50% |
| CFB | 469 | 172 | 98 | 8.5 | 8.4 | +0.8 on 469 (+1.7 SE), over 47% | +0.8 on 469 (+1.2 SE), over 50% |
| NBA | 470 | 188 | 111 | 10.4 | 10.4 | +0.0 on 470 (+0.0 SE), over 47% | -1.1 on 470 (-1.3 SE), over 47% |
| NFL | 147 | 59 | 32 | 7.4 | 7.4 | +0.0 on 147 (+0.0 SE), over 46% | -0.3 on 147 (-0.3 SE), over 50% |

## Drift (this season against the model)

- CBB: finals vs the model -0.1 on 2106 games (-0.5 SE)
- CFB: finals vs the fair line +0.4 on 58 games (+0.2 SE)
- CFB: finals vs the model +0.4 on 413 games (+0.8 SE)
- NBA: finals vs the fair line -0.5 on 3 games (-0.0 SE)
- NBA: finals vs the model -0.1 on 467 games (-0.1 SE)
- NFL: finals vs the fair line +3.6 on 13 games (+1.4 SE)
- NFL: finals vs the model -0.5 on 134 games (-0.6 SE)

## Resting middles, what-if (assumes both legs filled)

| sport | window | games | hits | P&L |
|---|---|---|---|---|
| CBB | half | 2093 | 365 | $+4,624 |
| CBB SHADOW | half | 7 | 3 | $+69 |
| CFB | half | 410 | 58 | $+1,664 |
| NBA | half | 466 | 56 | $+1,765 |
| NBA | end of 3rd | 447 | 74 | $+1,128 |
| NFL | half | 133 | 20 | $+445 |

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
| CBB | shadow | 49 | 1326 | 2661 | 1909 | 453 | 587 of 1336 | 15 | 735 | $-1,426 | $-162 | $-1,265 | $+1,494 | $-2,920 |
| CFB | shadow | 25 | 150 | 302 | 238 | 125 | 88 of 151 | 9 | 62 | $-395 | $-294 | $-101 | $+103 | $-498 |
| NBA | shadow | 54 | 313 | 1874 | 1361 | 317 | 337 of 1144 | 5 | 687 | $-1,222 | $+550 | $-1,772 | $+942 | $-2,164 |
| NFL | shadow | 20 | 85 | 170 | 133 | 87 | 48 of 85 | 12 | 37 | $-107 | $+59 | $-166 | $+162 | $-269 |

The same fills as a return on the money behind them (the dollars above ride on the size the shadow ran that week):

| sport | filled at the break | risked | P&L | return | filled in play | risked | P&L | return |
|---|---|---|---|---|---|---|---|---|
| CBB | 453 | $5,712 | $-162 | -2.8% | 1456 | $17,755 | $-1,265 | -7.1% |
| CFB | 125 | $1,937 | $-294 | -15.2% | 113 | $1,641 | $-101 | -6.2% |
| NBA | 317 | $4,266 | $+550 | +12.9% | 1044 | $12,768 | $-1,772 | -13.9% |
| NFL | 87 | $1,304 | $+59 | +4.5% | 46 | $680 | $-166 | -24.4% |
| ALL | 982 | $13,220 | $+153 | +1.2% | 2659 | $32,844 | $-3,304 | -10.1% |
