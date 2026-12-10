# Halftime Desk scorecard

Written by the nightly export on 2026-12-10 (UTC) from the Supabase results table (2407 games, graded by the worker and the GitHub backup) plus the 0 games only log/results.csv has (graded before the mirror existed). One row a game window; 2734 windows on 2407 games. The repo scorecard (python watch.py --scorecard) sees only what reached the CSV; this one sees everything.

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
| Dec 8 to Dec 9 | CBB | 1 | 1 | $14 | $+3 |
| all | all | 43 | 20 | $1,670 | $+251 |
| all, without the misreads | all | 37 | 17 | $1,005 | $-119 |

Misreads: 6 plays ($+370) from windows whose fair line sat 10+ points from the market, the quarter-break bug's signature (a quarter's score priced as a break; fixed Oct 25, claude/breaks-oct25.md): CFB WMU @ CMU Oct 17 $+106, NFL ARI @ LAR Oct 18 $+408, NBA DEN @ OKC Oct 22 (end of 3rd) $+251, NBA GS @ PHX Oct 24 (end of 3rd) $-132, NBA MIA @ CHA Oct 24 $-132, NBA LAC @ OKC Oct 25 (end of 3rd) $-132.

End of 3rd (NBA): 327 windows graded, 3 with a play, $-13 on $354.

## The tiers (live Nov 12)

What each live play was made on: the price (the desk number against the ask) or a spot lane. Misreads and shadow plays are left out. Plays on price run at half stake and the live lane at a quarter of full size until the rules below say otherwise.

| tier | when | plays | won | risked | P&L | return |
|---|---|---|---|---|---|---|
| plays on price | before Nov 12 | 20 | 6 | $881 | $-150 | -17.0% |
| plays on price | Nov 12 on | 12 | 8 | $108 | $+27 | +25.5% |
| spot lane: home_fav_trailing | before Nov 12 | 0 | 0 | $0 | $+0 |  |
| spot lane: home_fav_trailing | Nov 12 on | 5 | 3 | $16 | $+4 | +21.7% |

## Spot cells at the Kalshi line

Every graded half that sat in a configured cell, live or shadow, counted on the side the cell leans: the final against the Kalshi 50-50 line at the break. A cell earns a lane here, at the market number, not against the model.

| sport | cell | mode | lane side | halves | on the lane side of the line | finals past the line, lane side |
|---|---|---|---|---|---|---|
| CBB | 15+ point favorite not up by 15 | shadow | under | 229 | 119 of 223 (53%) | +0.8 |
| CFB | favorite leading by 1-7 | shadow | over | 121 | 58 of 115 (50%) | +1.0 |
| CFB | first half 10+ over the pace | shadow | over | 67 | 33 of 66 (50%) | +0.9 |
| NFL | home favorite trailing | live | over | 16 | 10 of 16 (62%) | +1.7 |

## The go-live rules, and where each stands

Set on Nov 12, before the plays they judge (the Playbook has them in full).

- Plays on price: 12 of 50 graded since Nov 12, 8 won, $+27 on $108. Half stake stays (38 more to the review).
- Spot lane home_fav_trailing: 5 of 30 graded plays since Nov 12, 3 won, $+4 on $16. The lane stays at its stake (25 more to the review).
- Shadow cell CBB 15+ point favorite not up by 15 (under): 119 of 223 on its side of Kalshi's line (53%). Stays in shadow.
- Shadow cell CFB favorite leading by 1-7 (over): 58 of 115 on its side of Kalshi's line (50%). Stays in shadow (35 more to the first review).
- Shadow cell CFB first half 10+ over the pace (over): 33 of 66 on its side of Kalshi's line (50%). Stays in shadow (84 more to the first review).
- Resting orders, filled at the break (shadow fill model): 457 of 300 since Nov 12, $-210 on $5,245 (-4.0%). The resting block stays on the push.

## Model against the market

Miss is the distance from the final total. Finals vs a line is the final minus that line (plus means the overs hit); the pregame total is the closing line the game was priced off.

| sport | games | model closer | ties | miss: model | miss: market | finals vs the market at the break | finals vs the pregame total |
|---|---|---|---|---|---|---|---|
| CBB | 1484 | 563 | 340 | 9.5 | 9.5 | +0.6 on 1484 (+1.7 SE), over 49% | +0.1 on 1484 (+0.2 SE), over 49% |
| CFB | 438 | 159 | 95 | 8.6 | 8.5 | +0.8 on 438 (+1.6 SE), over 47% | +0.6 on 438 (+0.8 SE), over 49% |
| NBA | 340 | 141 | 72 | 10.5 | 10.4 | +0.1 on 340 (+0.1 SE), over 47% | -1.3 on 340 (-1.3 SE), over 47% |
| NFL | 113 | 46 | 21 | 7.6 | 7.6 | +0.5 on 113 (+0.5 SE), over 47% | +0.8 on 113 (+0.6 SE), over 54% |

## Drift (this season against the model)

- CBB: finals vs the model -0.3 on 1487 games (-1.0 SE)
- CFB: finals vs the fair line +0.4 on 58 games (+0.2 SE)
- CFB: finals vs the model +0.4 on 382 games (+0.8 SE)
- NBA: finals vs the fair line -0.5 on 3 games (-0.0 SE)
- NBA: finals vs the model -0.0 on 337 games (-0.0 SE)
- NFL: finals vs the fair line +3.6 on 13 games (+1.4 SE)
- NFL: finals vs the model -0.1 on 100 games (-0.1 SE)

## Resting middles, what-if (assumes both legs filled)

| sport | window | games | hits | P&L |
|---|---|---|---|---|
| CBB | half | 1475 | 266 | $+3,429 |
| CBB SHADOW | half | 7 | 3 | $+69 |
| CFB | half | 379 | 53 | $+1,509 |
| NBA | half | 336 | 41 | $+1,445 |
| NBA | end of 3rd | 320 | 49 | $+707 |
| NFL | half | 99 | 16 | $+382 |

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
| CBB | shadow | 33 | 928 | 1857 | 1330 | 350 | 407 of 935 | 9 | 516 | $-705 | $-47 | $-658 | $+1,116 | $-1,821 |
| CFB | shadow | 14 | 126 | 254 | 200 | 107 | 74 of 127 | 8 | 52 | $-381 | $-228 | $-154 | $+52 | $-433 |
| NBA | shadow | 38 | 233 | 1423 | 1056 | 279 | 271 of 868 | 5 | 514 | $-794 | $+529 | $-1,323 | $+783 | $-1,577 |
| NFL | shadow | 11 | 55 | 110 | 84 | 61 | 29 of 55 | 9 | 26 | $-39 | $-30 | $-9 | $+115 | $-154 |

The same fills as a return on the money behind them (the dollars above ride on the size the shadow ran that week):

| sport | filled at the break | risked | P&L | return | filled in play | risked | P&L | return |
|---|---|---|---|---|---|---|---|---|
| CBB | 350 | $4,088 | $-47 | -1.2% | 980 | $11,229 | $-658 | -5.9% |
| CFB | 107 | $1,569 | $-228 | -14.5% | 93 | $1,307 | $-154 | -11.8% |
| NBA | 279 | $3,940 | $+529 | +13.4% | 777 | $10,291 | $-1,323 | -12.9% |
| NFL | 61 | $843 | $-30 | -3.5% | 23 | $284 | $-9 | -3.3% |
| ALL | 797 | $10,440 | $+225 | +2.2% | 1873 | $23,111 | $-2,144 | -9.3% |
