# Halftime Desk

Watches NFL, college football and NBA games, and at the half prices every Kalshi full-game total strike with a
second-half points model fit on 2,290 NFL, 13,109 FBS and 12,849 NBA games. When a single leg or a middle (Yes on
a lower total plus No on a higher one) clears the edge, it sends a push notification with the play, the price,
how many shares or pairs, and the resting limits for every strike near fair.

## What it does each run
1. Reads ESPN's scoreboards (NFL, FBS, NBA, men's college basketball). For games not yet kicked off it stores the pregame spread and total
   (ESPN's odds block, then ESPN's odds endpoint, then Kalshi's 50-50 strikes). That stored line is the only
   line a game is ever priced off. Once a game has kicked off nothing read from a feed is accepted as its
   pregame line (by then the feeds show the live line); a watcher that lost its record of the line takes it
   from the games table in Supabase, where the other watcher saved it before kickoff, or skips the game.
2. For games at the half, or in the first minutes of the third quarter while the score is still the halftime
   score, it pulls the Kalshi total event for that game, prices each strike (fair over and under, max price to
   take, max resting limit), scores every single leg and every Yes-low/No-high pair against the asks, and sizes
   anything that clears the edge. The moment the live score moves off the halftime score, pricing stops: no
   row is logged or written and nothing is pushed, so the newest suggestions row is always one priced at the
   score it shows, and the app marks it stale when the games row's live score no longer matches it.
3. Pushes exactly twice per game: once the first time the game is seen at the half (within about a minute of
   the end of Q2), once the first time it is seen after the Q3 kick with the score unchanged. The title is
   `PLAY: Away 21, Home 45 (half, CFB)` when something clears, `UPDATE: ...` when nothing does. The body reads
   in the same order every time (Oct 22):
   - `Fair 44.5. Book 46.5.` The book's number is the full-game total (the half score plus the sharp
     second-half line, when one was read), so nothing has to be added up on the phone.
   - What to do: `Buy UNDER 102.5 for $90 at 55c (-122)` lines (best first, the rest are backups, not a stack),
     then `MIDDLE:` with both legs as shares and dollars and one finals line (`43 to 45 pays +$124 (10%). Any
     other final -$5.`), then a reverse middle when one clears.
   - What you hold, as one position: `YOU HOLD Over 50.5, 279 sh at 52c. Worth 83c. Hold.` a leg (or `Bid 68c:
     SELL for +$18.`), then `Together it's a 51 to 57 middle: 50 or less -$93 (17%), 51 to 57 +$186 (25%), 58
     or more +$46 (58%).`, then `NO-LOSE HEDGE:` when one leg leaves every final at zero or better. The hedge
     is sized to the net downside of everything you hold on the total, never to one leg.
   - `REST A MIDDLE (cancel unfilled legs when the 3rd starts):` with the limit prices to post, shares and
     dollars, and the finals line. If they don't fill during the break, you didn't want it: a leg that fills
     after play resumes fills because the game moved against it (the section below has the count). A middle
     you already hold on the total counts against the $15 loss cap first: when it has spent the cap the push
     says `Nothing new to post` instead of offering the same middle again.
   A PLAY always goes to the phone at high priority, and so does an UPDATE with a SELL verdict or a hedge on
   a position you hold. Every other UPDATE goes where `read_push` sends the sport's reads, and since Dec 12
   that is the app only (`read_push` is `app` for every sport: "alerts for plays only"). Such a read is
   recorded exactly as a pushed one was: its row in the `alerts` table (so it is in the app's Alerts list), its
   slot (so the two looks a game and which look is the first do not change) and the sheet the final grades
   (so the record still has the resting middle as a what-if). Only the ntfy call is skipped. A SCRATCH of a PLAY,
   or of a read that was pushed, goes out at high priority; a read that never reached the phone is scratched
   on record and in the app, without a push. `tests/plays_only.py` pins all of it. Through the Dec 11 slate the
   desk had sent 3,351 halftime alerts: 62 PLAYs, 30 SCRATCHes and 3,259 UPDATEs.
4. Logs every priced halftime to `log/halftime_log.csv`, and when the game goes final grades what the first push
   said against the final total in `log/results.csv` (first single, middle, reverse middle, and the what-if resting middle),
   plus the model's fair line against the market's. What is graded is what was pushed: every push carries its
   sheet (the plays at their prices and sizes) on its row in the `alerts` table, and the game's record is the
   first PLAY push (the half, or Q3 when the half was a read), else the first push's resting what-if. The play
   is what the push led with: the first single (the rest are backups, one or the other, never a stack), the
   middle when the push led with one, or the reverse middle when it was all that cleared. Both watchers grade that same push, so a watcher that saw the game
   late never overwrites the record with an empty sheet. `scripts/regrade.py` (the `regrade` input on the
   portfolio sync workflow) rebuilds every settled game from its pushes. The push is a snapshot; between the
   pushes the ladder keeps moving and a line can clear the edge for a while and go away again (that is what the
   Today screen shows and the push did not). At the final the watcher also grades every line that cleared in any
   priced row of the half, pushed or not, at the best price it showed (`results.flickers`; the Record screen
   calls them "came and went"), so whether those are worth chasing is answered by the count, not by memory.
   Today tags each live BET line with how long it has held. `python watch.py --scorecard` prints the season to date;
   every run prints it too. Both files and `state.json` are committed back to the repo by
   `scripts/save_run.py`, which appends the run's CSV rows to whatever is on main and takes `state.json`
   whole, so a run can never commit a merge conflict into the log.
5. If any game is approaching the half (Q2 under 5:00) or at the half, the run keeps polling every
   `poll_seconds` for up to `max_poll_minutes`, so a 5-minute cron still covers the whole halftime window.
6. With Supabase keys set, everything above also lands in Supabase as it happens: `games`, `quote_snapshots`
   (every strike's bid and ask next to the model's number, every poll; pregame, the strikes near the line as they
   move, plus the whole ladder twice with a phase label: `pre60`, the first read between 60 and 30 minutes before the
   listed start (a watcher that first sees the game later writes none), and `pre0`, the close, the last read inside the 30 minutes before the kick, written by the first pass
   that sees the game kicked off at the time it was read, so a move before kick can be graded strike by strike;
   both watchers may write a set, so a grader takes the earliest `pre60` and the latest `pre0`), `suggestions` (with the live score it
   was priced at, the ranked singles, middles and reverse middles, and what you held with the verdicts;
   `supabase/005_reverse.sql` adds the last two columns), `alerts` (the exact push text) and `results`. The CSVs stay the source of truth; a
   failed write prints one line and the watch goes on. A column the schema does not have yet (a file in
   `supabase/` not run) is dropped from the write and reported once, so the mirror keeps flowing.
7. With a Kalshi API key set, the run ends by pulling your balance, positions and fills (read-only) into
   `portfolio_snapshots`, `positions` and `bets`. A separate `portfolio sync` workflow does the same every two
   hours between game windows. Fills in a market the watcher priced at the half, filled after the half, are
   tagged `halftime`; everything else is `personal` until you retag it. The sync never overwrites a tag. The
   balance goes to Supabase only; no dollar figure is printed to the Actions log.

## Live since Nov 12: sizing, lanes and the rules
The desk ran as a test from Oct 16 to Nov 11, 2026: 791 halves graded at the prices Kalshi actually showed at
the first look. `claude/go-live-nov12.md` has the readout. Three findings set how it runs live.

**1. No edge on price is proven, so plays on price run at half stake.** Replayed at the real first-look asks,
the desk's blend (model plus the sharp second-half line) cleared 3 cents 97 times and made 4.8c a contract with
a standard error of 4.9. The model alone (250 calls) and the sharp line alone (119) made nothing. That is not a
loss and it is not an edge. `stake_scale` (0.5) halves the budget of every single and reverse middle, after the
risk cap, so a half-stake play risks at most 1.25% of bankroll whatever its price (applied before the cap, an
83c favorite would have stayed at full size). `edge_cap_c` (6) is the most edge a play is credited when it is sized: the 60 calls that claimed 3 to 5c won
42, the 37 that claimed 5c or more won 17. A big gap to the market is more often the model missing something.
The rules that do not change without a reason did not change: the 3-cent margin, the 15 to 85c band, the 40c
floor on singles, quarter Kelly, 2.5% risk and 7.5% cost a game, 20% a day, two pushes a game. The stake works
under the caps, never over them, and comes off in one line of `config.json`.

**2. Resting orders come down when play resumes.** The shadow fill model posted 1,251 resting orders from
Oct 23 to Nov 11 and the ladder reached 945 of them. After the maker fee every one of those fills would have
paid (see Fees below; the numbers here were first written without it), the 605 reached after play resumed lost
$991 on $9,980 (minus 10%), at both sizes the shadow ran; before the fee they lost on 20 of 28 sport-nights, and
resampling the 19 slates put the return about three standard errors under zero: the firmest number the test
produced. The 341 reached during the break made $435 on $5,194, but nearly all of it on the first three nights
at five times the later size; since then they are about $20 down on about $3,300. A fair price at best, not a
proven profit. It is mostly an NBA result (break fills plus 13%, in-play fills minus 11%); college basketball
was flat both ways (plus 0.8% at the break, minus 1.1% in play) and football has too few fills to say. The reason is the old one: a bid
left up in a live game fills when the game moves against it. So the push now says to cancel unfilled legs when
play resumes (`engine.cancel_by`), not at the 4th quarter, and a live auto order expires with the break whatever
`auto.rest_until` says (shadow keeps resting to the 4th, which is how the scorecard keeps telling the two kinds
of fill apart). Only 12 of 722 resting middles filled both legs inside a break: a resting middle is mostly one
fair single.

**3. One spot has a live lane, at a quarter of full size. The rest are watched.** A spot lane
(`engine.spot_lane`, config `spots.<sport>.<cell>`) is a cell of the halftime study, measured against the
book's own second-half line and the blend the desk prices from:

| sport | cell | lean | record against the book's 2H line | against the model, every season | mode |
|---|---|---|---|---|---|
| NFL | home favorite trailing at the half | over, +1.5 | 104 of 179 over (58%), 2023-26: 55, 61, 60, 56 by season | +0.1 on 1,359 games 2000-22, +1.4 on 182 since | live, quarter stake |
| CFB | favorite leading by 1-7 | over, +1.1 | 247 of 442 over (56%), 2023-25 | +0.1 on 2,793 games | shadow |
| CFB | first half 10+ over the pace | over, +1.0 | 233 of 422 over (55%), 2023-25 | +0.1 on 2,778 games | shadow |
| CBB | 15+ point favorite not up by 15 | under, -1.0 | 454 of 1,023 over (44%), 2007-08 to 2010-11 | -1.6 on 2,944 games | shadow |

A live cell does two things. Its lean is added to the blended mean, and a single on its side priced 40 to 60c
(`lane_band_c`) is scored at the model's full weight instead of halved against Kalshi's own price. The lean was
measured against the market's line, so blending it back toward that line threw half of it away: from Nov 7 to
Nov 12 the lane named the spot and could not call a play. A lane's play carries `lane` on the sheet, the grade
and the record, says `Spot play:` and the lane's record on the push, and is sized at the cell's own `stake`
(0.25 of full size). A lane does not ride on `stake_scale`: each tier has its own knob, so `stake_scale` 0 turns
the plays on price into reads and leaves the lane alone, and a cell with `stake` 0 keeps its lean and calls no
play. A shadow cell is named on the push (`Spot (watch): ...`) and never applied. Against
Kalshi's own halftime line this season the shadow cells have not shown it (the scorecard's "Spot cells at the
Kalshi line" table), which is why they are shadow.

| key | meaning | config.json |
|---|---|---|
| stake_scale | multiplies the budget of every single on price and every reverse middle, after the risk cap; 0 turns them off (the lines stay on the row, none is a play); middles are sized by their loss cap and do not move | 0.5 |
| edge_cap_c | the most edge, in cents, a play is credited when sized (the edge on record is still the claim) | 6 |
| lane_band_c | the prices a live lane's own single may cost | 40 to 60 |
| spots.SPORT.CELL | lean (points, plus is over), mode (live or shadow), stake (0 to 1, a live lane's share of full size), note (one line of the lane's record, printed on the push) | above |
| play_push.SPORT | min puts a sport's PLAYs in a shadow week (silent, marked, graded apart); empty since Nov 12, when college basketball went live | {} |

The rules that move any of this were written down before the plays they judge, and the nightly scorecard
(`data/desk/scorecard.md`, section "The go-live rules, and where each stands") prints where each one is:
plays on price go back to full stake at 50 graded plays with a profit, and become reads (`stake_scale` 0) if
those 50 are down more than a tenth of the money risked; a live lane is reviewed at 30 graded plays (55% winners
and a profit doubles its stake, under 48% sends it back to shadow); a shadow cell goes live at a quarter stake once 150 graded
halves have landed on its side of Kalshi's line 55% of the time; the resting block stays on the push while the
break fills return better than minus 5% on the next 300. `tests/lanes.py` pins the sizing and the lane's play.

## Setup (10 minutes)
1. Create a GitHub repo (public is free for Actions minutes; private gets 2,000 minutes a month, enough if you
   trim the cron windows). Upload these files, or let Claude push them once GitHub is connected in claude.ai.
2. Install the ntfy app on your phone (free) and subscribe to a topic with a name nobody would guess, for example
   `halftime-desk-7k2m9q`. In the repo: Settings > Secrets and variables > Actions > New repository secret:
   name `NTFY_TOPIC`, value the topic name. (Pushover works too: `PUSHOVER_TOKEN` and `PUSHOVER_USER`.)
3. Actions tab > enable workflows. `halftime watch` runs on its own schedule; use Run workflow to test it now.
4. Edit `config.json` when the bankroll changes:

| key | meaning | default |
|---|---|---|
| bankroll | Kalshi balance used for sizing | 3590 |
| risk_pct | most to lose on one game, % of bankroll | 2.5 |
| cost_pct | most to spend on one game, % | 7.5 |
| margin_c | edge needed before a play is called, cents | 3 |
| trust_pct | weight on the model vs the market price in the fair number | 50 |
| order | taker (7% x P x (1 - P)) or maker (resting, 1.75% x P x (1 - P)) when pricing the asks | taker |
| read_push | per sport, where an UPDATE goes: default (a normal push), min (a silent push), app (no push: recorded for the app's Alerts list and the record), off (nothing recorded, and the slot stays open) | app for every sport since Dec 12 (the code's default: nfl default, cfb default) |
| min_price_c, max_price_c | ignore legs priced outside this band (model tails are not trusted) | 15, 85 |
| day_cost_pct | most to suggest across all plays in one day, % of bankroll | 20 |
| mid_loss_cap | most a middle may lose on a miss, dollars; a middle you already hold on the total spends it first | 15 |
| poll_seconds, max_poll_minutes | in-run polling during a halftime | 60, 22 |
| sharp_model_pct | per sport, the weight the model keeps when the sharp second-half line is in hand at the half (needs ODDS_API_KEY) | nfl 50, cfb 80, nba 0 |
| weather | per sport, the bad-weather haircut: pts added to the model's second-half mean when it is raining or snowing, or the wind is at wind_mph or more, outdoors (NFL only; the Weather section) | nfl -1.0 at 16 mph |
| require_center | sports that never price without a usable market center at the break (the NBA: its model alone is wrong-signed, trust study) | [nba] |
| mismatch | per sport, the mismatch lane: at a pregame spread of `spread` or more the ladder's width is `width` of the block's and the band's top is `band_hi`; mode shadow logs and shows a SHOT line, live prices the desk with it (the Mismatch lane section) | cfb 28, 0.87, 90c, shadow |

## The Odds API (optional, 5 minutes): the sharp pregame line
Without it the pregame total and spread come from ESPN's consensus, then ESPN's odds endpoint, then Kalshi's
50-50 strike. With a key the worker reads The Odds API instead: Pinnacle's close when Pinnacle has both
numbers, else the median across DraftKings, FanDuel, BetMGM, BetOnline, LowVig, Bovada and BetRivers. ESPN's
number and every book's are kept beside it in the games row (`pre_books`, `supabase/008_pre_books.sql`), so
the ESPN-vs-sharp gap and closing line value are on record. One call covers every upcoming game of a sport
and costs 2 of the 500 free credits a month: the worker calls once when a kickoff is within three hours and
once more inside the last 25 minutes (the closing read), at most 12 calls a day per sport, only the closing
read under 40 credits left and nothing under 10. The GitHub backup never carries the key, so the quota is
spent once; it inherits the worker's lines through the games table.
1. the-odds-api.com > Get API key (free plan). The key arrives by email.
2. Railway > the halftime-desk project > the worker service > Variables > New Variable: name `ODDS_API_KEY`,
   value the key. Railway redeploys the worker on its own; the log then shows lines like
   `odds api nfl: 14 games (14 with Pinnacle), closing read, 468 credits left this month`.
3. Supabase SQL Editor: run `supabase/008_pre_books.sql` and `supabase/009_sharp.sql` once.

With the key the desk also reads the sharp second-half total at the half (Pinnacle's 2H line, else the median
of the books), one credit a game, read once and once more after four minutes, and centers the ladder between
the model and that line: `sharp_model_pct` in config.json is the weight the model keeps (nfl 50, cfb 80, nba
0). A market line is a median, and the engine turns it into the mean that puts the block's own median on the
line before blending (every block's residual median sits below its mean; taking the line as the mean had
shifted a market-centered ladder down by half a point to a point, 2 to 3 cents of under-saying the over at
every strike). On 944 NFL halftimes 2023-2026 the model and DraftKings' 2H line were a dead heat (7.54 vs 7.53 points
of miss) and within a point of each other in 99 percent of games, so the blend halves the model's own misses
without giving up its view; the 5-point gaps the live desk had seen were Kalshi's thin ladder sitting off the
sharp line, which is the edge, not the model being off. On 873 college halftimes 2024-2025 the model beat the
book's 2H line out of sample (closer in 472 games to 401, 8.28 vs 8.40 points of miss, best blend 0.9 on
the model), so college keeps 80. On 3,579 NBA halftimes 2023-24 to 2025-26 the book's line beat the model at every
weight (closer in 2,028 games to 1,551, best blend 0.0, the model's leans wrong-signed), so the NBA keeps 0 and
the model only shapes the ladder, which it does to within a cent of actual at the rungs. `claude/trust-study.md`
has the tables. The push says `Sharp 2H 24.5.` when a line was in
hand; the sheet and the suggestions row carry the center, where it came from and the sharp line, so the
model-versus-market study keeps running on every half (`python scripts/trust_study.py nfl`). The GitHub backup
carries the key too, so both watchers price the same way.

On a paid plan the history is there too: the market's second-half total at halftime for every game since May
2023, five-minute snapshots, 10 credits a game. `data/half_times_nfl.csv` (scripts/build_half_times.py, off
the nflverse play-by-play clock) says when each break started; Actions > odds history > Run workflow pulls
`data/odds_h2_nfl.csv` with the key as a repository secret (`ODDS_API_KEY` there too), resumable, inside the
credits you allow. That table is what the model-versus-market trust study runs on (Build Plan week 5).

## Supabase (optional, 10 minutes)
1. Create a free project at supabase.com. In the SQL Editor paste `supabase/schema.sql` and run it, then
   `002_week2.sql` through `009_sharp.sql` in order (all safe to run again). Every table has row level
   security on; the app reads as a signed-in user and only the secret key can write.
2. Settings > API Keys: copy the project URL and the **secret** key (`sb_secret_...`). Add two repository secrets:
   `SUPABASE_URL` and `SUPABASE_SECRET_KEY`. The publishable key is for the app later, not for the worker.

### Nightly export to the repo
`.github/workflows/export.yml` runs `scripts/export_desk.py` every morning at 10:40 UTC (after the slate closes
at 05:00 ET) and commits the desk's own rows as `data/desk/TABLE/DATE.csv.gz`: games, suggestions, alerts,
results, quote_snapshots and venue_quotes, one file per table per slate. It re-checks the last three slates, so
a missed night heals itself; games, suggestions, alerts and results are rewritten when a day's rows changed (a
final or a grade landing late), the quote files are written once. Two tables are thinned so the repo grows about
10 MB a month instead of 70: quote_snapshots keeps every row at a break and, pregame, one poll an hour per game
plus the close; suggestions keeps every row's numbers but the singles, mids and revs JSON only on the first and
last row of a game's break and on the row a push came from. Run it by hand from the Actions tab with a date or
`force`. The repo is public, so it never exports bets, positions, portfolio_snapshots, desk_state (the
bankroll), control or orders, drops bankroll, max_risk, max_cost and held from suggestions, and strips the held
block out of every JSON column; `tests/export.py` holds it to that. Once the files are in, old quote rows can be
pruned from Supabase before the free tier fills (around March at the current rate).

Two readouts ride along, since the export job is where the Supabase keys are (`scripts/readout.py`, `tests/readout.py`):
`data/desk/shadow/DATE.csv` is the shadow orders' night in counts and dollars (per sport: resting orders
posted, would-fills at the break and in play, tight and wide pairs, seconds to the fill, middles with both legs or
one leg filled, P&L at the fill model split the same way, takes), never an order; a fill at the break is counted
by the break of the stage that posted the order, so a half order touched at the end of the third is a fill in
play. `data/desk/scorecard.md` is the honest scorecard: the results table (both watchers grade into it, one row a
game) plus any game only `log/results.csv` has, the lead play per game window by week and sport with the
quarter-break misreads (a window whose fair line sat 10+ points from the market) set apart, the end-of-third
window, the model against the market, finals against the market at the break and the pregame total, the
resting-middle what-if, drift, the mismatch lane's shadow shots, the lines that came and went, and the shadow
totals. Pages are read by primary key and the suggestions JSON only for the rows that keep it (`supabase/015_export_indexes.sql`
adds the indexes the slate filters need); a slate that still fails is written up in `data/desk/export_errors.txt`,
the others land, and the run fails so the email still goes out.

The app's Record screen shows that same record all time, one row a sport and the total (record, win rate, P&L and
return on the money risked), then the numbers behind the sport you pick: the win rate against the share the prices
paid needed, the plays since Nov 12, the model against Kalshi's line, the splits (before go-live, under and over the
40c floor, overs and unders, the spot lane, the end of the third, the last ten) and every play that made them. The
record is every play off a true read, the shadow plays in it (a shadow call is still a call the desk made; it is
tagged, the splits show the live plays and the shadow week apart, and a sport's row with shadow plays in it says how
many of its plays are live and how many are shadow, because the auto orders box lower on the screen is also called
shadow and holds orders, not plays). A misread, live or shadow, is graded and shown on a row of its own, in no
sport's. A PLAY the desk scratched at the break (ESPN corrected the score seconds after the push) was graded on
nothing: it is listed with what it would have done and counted on a line of its own. It reads the whole results table (until Nov 29 it read the
newest 400 rows and called that the record, when 1,899 games had been graded). Supabase returns at most 1,000 rows
a request and cuts a longer select to that without a word, so `everyRow()` in `app/lib/record.js` asks for the
exact count and pages past the cap: a few light columns for every graded half, the whole row only for a half that
had a play, and every auto order for the fill model's box. "Every half" lists the rest a page at a time. The other
rules are the scorecard's own (the lead play per window, the end of the third as its own window, a play won if it
made money, the 10-point misread mark, the Nov 12 tiers), and `tests/record.py` holds the screen's numbers to
`scripts/readout.py` on the same rows: the screen's live plays are the scorecard's "all, without the misreads" line,
and the shadow plays sit on top. One difference is on purpose: the scorecard keeps shadow plays out of its totals, so
it never sorts them for misreads; the screen counts them, so there a shadow play off a wrong score (LEM @ CREI,
Nov 5, a half read at 8-47 that was 17-54) is a misread like any other. The screen is current to the last graded
game; `scorecard.md` to the last export.

The Alerts screen has two lists. All is the newest 120 alerts of any kind (since Dec 12 an UPDATE is recorded
there and not pushed to the phone). Plays only is every PLAY the watcher has
ever pushed (until Nov 30 it was the PLAYs among the newest 120 pushes, a day or two of college basketball, so a
play from last week was on no list), read through `everyRow()` and matched to the record by `pushesOf()` in
`app/lib/record.js`, so the two screens count the same plays the same way: the first PLAY push on a game window is
the one the final graded (in the record, or a misread); a later PLAY push on the same window (football's second
slot prices the half again) is graded on its own sheet and counted in nothing; a scratched PLAY, whose row in the
alerts table the SCRATCH took (one row a game and slot), is listed from that SCRATCH row's sheet with what it would
have done. The line above the list says how many pushes stand where, and the ones in the record add up to the
Record screen's row.

## Kalshi portfolio sync (optional, 10 minutes)
1. kalshi.com > profile > API Keys > Create New API Key. Ed25519 (the default) or RSA both work. Save the
   private key file; Kalshi shows it once.
2. Add two repository secrets: `KALSHI_API_KEY_ID` (the key id) and `KALSHI_PRIVATE_KEY` (paste the whole PEM
   file, BEGIN and END lines included).
3. Actions > portfolio sync > Run workflow with backfill checked, once, to pull your fill history.

Kalshi API keys have no permission scopes: a key that can read your fills could also trade. The read-only
guarantee lives in the code instead. `portfolio.py` signs GET requests only, nothing in the repo names an order
endpoint, and `tests/readonly.py` fails the build if either changes. Nothing here places, cancels or changes an
order.

With the key in place the worker also watches what you hold (`held.py`). For every open full-game total, once a
minute from three hours before kickoff, it prices the other side on nearby strikes from the live Kalshi book. When
owning both would clear the middle breakeven (pair cost with fees under 0.97 + 3.5c per winning number NFL, 2.4c
CFB, with at least 1c of room and both prices inside 15 to 85c) it pushes MIDDLE OPEN: the leg to buy, the share
count (held to a $15 miss), both outcomes, and what selling at the bid would make instead. It pushes once, and
again only when the pair gets 2c better. Games at the half are the engine's; live games are skipped.

## NBA
Same loop, same ladder, same rules (3-cent margin, 15 to 85c band, quarter Kelly and the caps, two pushes a
game), one difference in where the center of the ladder comes from. 24,437 games of history (2007-08 through
2025-26, `data/nba_games.csv`) say the NBA second half runs at the pregame pace whatever the half looks like:
expected second-half points are 5.3 + 0.474 x the pregame total, and the halftime margin, who is favored, home
or away and first-half pace all carry a coefficient of zero. No spot leans over or under against the market's
own second-half line (home favorite trailing, small favorite leading, blowouts: every cell 47 to 53 percent).
The model's center is 2.4 points from the sharp line in the median game and never beats it; its shape is
calibrated to a cent at every strike. So for the NBA the watcher centers the ladder on the market (Kalshi's
implied full-game line at the half minus the first-half points) and keeps the model for the shape, with
`center_model_pct` (25) on the model's own number. Football keeps its own center as before. Kalshi's NBA
ladder has 31 strikes every 2 points, so an NBA middle is two numbers wide at least; a number is worth 2.9c a
pair in the breakeven rule. Overtime is in the fit (a full-game total settles on it). The Q3 push slot is the
first 30 seconds of the third quarter, because a basket comes in seconds and the score-moved rule then stops
pricing. The study and the decisions are in `claude/nba-halftime.md`; `python scripts/fit_nba.py
data/nba_games.csv` reprints it (`--write` refits the block in `model.json`). Run `supabase/004_nba.sql` once
so the games table accepts the sport.

The NBA's second push is the end of the third quarter, not the start (a basket comes in seconds, so the
early-Q3 look never happens there). In the break before the fourth, and its first 30 seconds while the score is
still the end-of-third score, the watcher prices the same ladder with the end-of-third model (`engine.LateModel`,
the `nba_q3` block: regulation fourth-quarter points plus an overtime mixture by the margin after three, 9 percent
in a close game and 0.3 percent at 18+), centered on the ladder the same way, and pushes once as slot q3 ("end of
3rd, NBA"). Resting middles there say "cancel unfilled legs when the 4th starts". The final
grades it on the game's results row in the q3_ columns (`supabase/007_q3.sql`); `log/results.csv` upgrades its
own header the first time. `python scripts/fit_nba_q3.py` reprints the fit and its calibration.

## College basketball
Same loop, same ladder, same rules, added Nov 3, 2026 (the season's second day) and run in a shadow week first.
Kalshi lists men's college totals under `KXNCAAMBTOTAL` (spreads `KXNCAAMBSPREAD`), 20 to 60 games a night, each
on a 12 to 14 strike ladder spaced 2 to 5 points apart, thinner than the NBA's. ESPN's college scoreboard plays
two 20-minute halves numbered 1 and 2, so the half is the end of period 1, "approaching" is the last five minutes
of the first half, and the second half at a full clock before the first basket still counts as the half (the
score-moved rule stops the pricing at the first basket). There is no second window (no quarter break after the
half), the early-half floor is 35 minutes after the listed tip (the first half runs about 45), and the
NBA-only reads (the first-half box, the spread ladder) stay NBA-only.

The `cbb` block is fit on 38,737 games, 2015-16 through 2023-24 (the 30-second shot clock seasons), from
`data/cbb_games.csv`: 63,329 lined games 2007-08 on, halftime scores from ESPN's schedules (2022-23 on) and
the hoopR play by play (`data/cbb_half_scores.csv`, 2011-12 through 2021-22), closing lines from covers.com
(zachmayer/point_spreads) and the SBR archive for 2007-11, which also carries the market's second-half line.
Expected second-half points are 8.0 + 0.428 x the total + 0.115 x the first-half points, minus a little per
point of halftime margin; sd 1.42 x sqrt(mu), about 12.5 points, calibrated within half a cent from fair-9 to
fair+9. On the 12,855 games with a 2H line the model and the market are a dead heat (MAE 9.78 vs 9.74, the model
closer in 48 percent, every blend within 0.03 of each other), so the ladder centers on the market with
`center_model_pct` 50 (a sharp 2H line from The Odds API, `basketball_ncaab`, the same 50), and unlike the NBA
it can price on the model alone when Kalshi's ladder gives no center. The spots: the second half runs within
half a point of the model nearly everywhere, blowouts included; a 20+ point favorite that has not pulled away
by the half runs 2 under the model (and 1.5 under the market's own 2H line, n 973), and a first half well over
the pregame pace runs a point over. A number near fair is worth 3.4c a pair in the middle breakeven rule.
`python scripts/fit_cbb.py data/cbb_games.csv` reprints the study (`--write` refits the block);
`scripts/build_cbb_half_scores.py` and `scripts/build_cbb_games.py` rebuild the tables. The study is in
`claude/cbb-halftime.md`. Run `supabase/016_cbb.sql` once so the games table accepts the sport.

The shadow week: `config.json` sets `read_push.cbb` and `play_push.cbb` to `min`, so every college push is
silent (it shows in the app's Alerts list, the phone does not buzz) and a PLAY goes out marked SHADOW, is graded
like any play (the results row's detail starts with "shadow", the sheet carries `shadow: true`), never counts
against the day's cap, and sits in its own line on the scorecard, the readout's play table and the Record and
Alerts screens, apart from the live record. College priced rows are written to Supabase a minute apart at most
(`EVAL_WRITE_GAP`), since the thin ladders change on most passes. Dropping the `play_push` entry makes the
college PLAYs live (high priority, counted).

That happened on Nov 12, after 340 graded halves: the shadow week's own plays were 8 of 9, and replayed at the
first-look asks the college calls made 7c a contract at the model's full weight (59 of 77, standard error 4.7),
the best of the four sports and still not proof. College PLAYs are live at half stake like every other play on
price; the reads stayed silent (`read_push.cbb` min), since a college night is 20 to 60 games, until Dec 12, when
every sport's reads went to the app only (`read_push` `app`).

## Football models
The `nfl` block (2,290 games, SBR archive) was checked on Oct 22 against 5,496 nflverse games 2006-2026
(`data/nfl_games.csv`, 7,058 games 2000-2026 with roof, temp and wind, built by `scripts/build_nfl_games.py`):
it prices within a cent of actual at the rungs the desk uses, blowouts included, and a running-clock term fits
at zero, so it stays as it is. The one lean is big spreads (10.5+), 2.3 cents hot on 535 games, under the
margin; a spread-size term is the candidate if the live scorecard ever shows those overs bleeding.
`python scripts/fit_nfl.py data/nfl_games.csv` reprints the check.

The `cfb` block is fit on 13,109 FBS games, 2006-2025 (`data/cfb_games.csv`: halftime scores off the cfbfastR
play by play, finals checked against the schedules, Pinnacle closing lines). It carries one term the NFL block
does not: the running clock, minus 0.16 second-half points for every point of halftime margin past 14. A team
up four scores sits on the ball, and the six-term shape prices that second half as if both sides kept
throwing: refit without the term and scored out of sample, it misses 36+ point blowouts by 1.8 points and says
OVER 50 percent at the rungs the desk prices where overs hit 45.5. With the term the same bucket misses by 0.6
and reads 46.0 against 45.5, and every halftime-margin bucket under 36 sits within 0.4 points of zero out of
sample. The oft-repeated "60+ first-half points means a 20-point second half" is not in the data (133 games,
30.8 actual, 32.6 model). `python scripts/fit_cfb.py data/cfb_games.csv` reprints the study (`--write` refits
the block); `scripts/build_cfb_games.py` rebuilds the table. The study is in `claude/cfb-blowout-refit.md`.

The home spread in that table was wrong until Nov 12, 2026. The builder matched a spread row to a team only when
the lines file's label equaled ESPN's abbreviation; the file labels rows with a sportsbook feed's own
abbreviations in a sixth of the 2006-19 games and with the full team name from 2020 on, so those games fell back
to the play by play's spread, which is signed the other way (and is a 2.5 placeholder where ESPN had no line).
5,644 of 13,127 games carried the wrong sign: the correlation between the final home margin and the home team
being favored read -0.5 in 2021-25, where a right table reads +0.7. Totals were never touched, which is why the
block still priced within a point: its favorite terms had fit to noise and sat at zero. The live desk was never
wrong about who was favored (it prices off the line it captured before kickoff); what was wrong was every study
that named a favorite on those seasons, including the spot cell "home favorite trailing by 1-7", which with the
favorite named right is 91 of 177 over (51%). `scripts/repair_cfb_spreads.py` rewrote the column from the lines
file with the fixed resolver in `scripts/build_cfb_games.py` (14 games whose sides could not be told apart were
dropped), `data/half_times_cfb.csv` took the same spreads, and the block was refit: leave-one-season-out error
8.82 (it was 8.83), and the trailing-favorite terms now carry weight. On this season's 159 college halves with a
sharp 2H line the refit misses the second half by 8.58 points on average, the old block by 8.62 and the book by
8.56: a small repair to the prices, a large one to the studies. `tests/football.py` checks the sign season by
season so it cannot come back.

## Bankroll from the live balance
Every cap is a percentage of `bankroll`. The worker sets it from Kalshi instead of a number typed into
`config.json`: the first time it runs with no stored bankroll, and every Tuesday after that (the unit-reset day),
the bankroll becomes the newest portfolio snapshot's cash plus positions at market, rounded to the dollar, when
that snapshot is under 36 hours old and the number is at least $500. It is stored in `desk_state` (id `bankroll`)
so the worker and the GitHub backup size alike; `config.json` is the seed and the fallback. `"bankroll_auto": false`
in `config.json` turns it off.

## The push carries the market
Every push's tap target is the Kalshi event page (`kalshi.com/markets/<series>/event/<event ticker>`), and the
notification carries an Open market button; Pushover gets the same as its supplementary URL. One tap from the
alert to the market. The Today card at a break and the Desk have the same button.

## Auto orders (trade.py): the shadow planner, and the pilot
`trade.py` is the one module that may send an order, and `tests/readonly.py` fails the build if any other file
names an order endpoint. It runs in the worker only, and only with an `auto` block in `config.json`. Two things
live in it.

**The shadow planner** records what the desk would have posted and whether it would have filled. Nothing it plans
is ever sent.

| key | meaning | default |
|---|---|---|
| mode | the label on the planner's rows. It is `shadow`, and it sends nothing whatever it says | shadow |
| sports | which sports it plans for | nba |
| rest_mode | pair: the push's resting middle legs (tight and wide for the NBA); ladder: YES on every strike at or below fair and NO on every strike at or above it, within rest_near_pts | pair |
| rest_until | how long a shadow resting order lives: break (the end of the half) or q4 (the start of the fourth, so the readout can split break fills from in-play fills) | q4 |
| pair_miss_pct, pair_miss_max | per game: if every resting order filled, the worst final loses at most this % of bankroll (or this many dollars when set), less what you already hold on the total | 0.5, none |
| night_loss_pct, night_loss_max | once the night's graded shadow orders have lost this much, nothing new is planned | 5, none |
| rest_capital_pct | open resting orders at once, % of bankroll | 40 |
| max_orders_per_game, max_orders_per_night | hard stops | 12, 200 |

At the first look at a break the worker plans the orders at the resting limits the push names, sizes them under
the cap (the caps count every leg at once, plus a middle you already hold), and writes them to the `orders` table
(`supabase/011_orders.sql`). It then keeps reading that game's ladder through the third quarter: a resting bid is
marked touched when the ask reaches it, with the phase (the break or in play) and the seconds since the first
look, and at the final every touched order is graded with the fee it would have paid. `python trade.py --readout`
prints the readout (orders, fills at the break vs in play, both legs of a middle filled, P&L); the scorecard
carries the same line.

**The pilot** (`auto.pilot`, Nov 12) is the only way an order leaves the repo. For the sports it lists (college
basketball), at the first look at the half, the worker does what the push says, at pilot size. On a PLAY it takes
the lead single (immediate-or-cancel at the ask the push named). On a read it posts the two legs of the REST A
MIDDLE block (post-only, expiring with the break, cancelled when the second half starts). Never both on one game:
a PLAY push names no resting middle, so none is posted. It stays out of any game where you already hold the
total, and the push carries one line saying what it did so nobody places the same orders by hand.

| key | meaning | config |
|---|---|---|
| sports | the sports the pilot trades | cbb |
| wallet | the most the pilot may lose, ever. At minus this it stops for good | 500 |
| night_cap | the most order money it may post in a night, filled or not, with a walled key | 200 |
| rest_pairs | pairs in a resting middle | 5 |
| single_cost | dollars on a play | 15 |
| kinds | rest (the resting middle), take (the single) | both |
| leash | the night cap and sizes until the trade key is walled | 50 a night, 3 pairs, $5 a play |

Sending needs all of these at the moment of sending: the `auto.pilot` block with the sport and a wallet, the
environment's `TRADE_ENABLED=1`, the trade key (`KALSHI_TRADE_KEY_ID` and `KALSHI_TRADE_PRIVATE_KEY`, a second
Kalshi key kept in the Railway worker's variables only, never in GitHub secrets, so the Actions backup can never
trade), the `control` row (id `trade`) not saying kill, and the self-test passed in this process. The self-test
(`Trader.preflight`) runs once the switches are on and every ten minutes until it passes: the key reads its
balance, a one-contract YES bid at 1c and a one-contract NO bid at 1c are posted on a market whose asks are
nowhere near, read back, checked for side and price, and cancelled. The phone gets the result once: armed, with
the numbers in force, or not armed, with the step it stopped at and Kalshi's words.

The walls, checked inside `send()` for every order whatever planned it:
- **The wallet.** The pilot's realized P&L is read from the `orders` table before every order (an order from an
  earlier night that may have filled and was never graded counts as lost). At minus the wallet it stops.
- **The night cap.** A sum of what was posted, not a model of what is at risk: every order counts at its limit
  price with its fee, and a resting order that expires unfilled still counts. A pair goes as a pair or not at
  all. `tests/pilot.py` runs three nights of random orders with Kalshi timing out and the table dropping out at
  random, grades every order a total loss, and checks the worst case stays inside the cap and the wallet.
- **The leash.** A key is walled when it is locked to a numbered Kalshi subaccount that holds the wallet and no
  more; then Kalshi itself refuses a cent past it, and the full numbers apply. Any other key (one that can reach
  the whole account) gets the leash's numbers. Subaccounts are an API-only Kalshi feature: money moved into one
  does not show in the Kalshi app.
- **The ceilings.** `trade.PILOT_HARD`, in code: a $500 wallet, $250 a night, $20 and 40 contracts an order, 150
  orders a night. A typo in config cannot open more; raising one is a commit with a reason.
- **No read, no send; no record, no send.** An unreadable `orders` table or `control` row stops an order. Every
  order is claimed in the table before it is sent, and the table's key is the order's id, so a restart cannot
  send it twice. An order that got no clean answer from Kalshi counts as posted, and as lost until it is settled.
- **The kill switch** (the Record tab) cancels what is resting and stops every send, the self-test's included.

Kalshi's order API as read on Nov 12, 2026 (docs.kalshi.com): orders are created and cancelled on the V2
event-order path, which replaced the old write calls in June 2026; the legacy calls this module was first written
for were never used. The book is the YES book: the over is a bid at its price, the under an ask at 100 minus its
price. Counts and prices are fixed-point strings. A fill is read back with the price and fee Kalshi booked, and
that is what the final grades. When the night's last live order is graded, one push sums it: orders posted,
fills, P&L after fees, the wallet left, and the pilot's fill rate beside the shadow model's at the break, which
is the number the pilot exists to produce. Live orders never reach the public export (`scripts/export_desk.py`
filters them out at the query and again after it); they show on the app's Record page.
`tests/trade_guard.py` and `tests/pilot.py` (a fake Kalshi built from the documented calls) pin all of it.

## Fees, and the fee watch
The engine prices a take at 7% x P x (1 - P) and a resting order that fills at 1.75% x P x (1 - P)
(`engine.FEE_RATE`, `engine.MAKER_RATE`): 1.75c and 0.44c a share at 50c. Both are inside every number the desk
prints: a REST limit is the highest price whose all-in cost (price plus the maker fee) still leaves the margin, a
resting pair's cost, win and miss carry the fee on both fills, the auto cap counts it, the held-leg math
(`held.py`) charges it on a resting hedge, and a shadow or live fill is graded net of it (`engine.fill_pnl`). The
app mirrors the same two rates (`app/lib/desk.js`; `tests/fees.py` and `tests/held.py` hold the two to each other).

Until Nov 12, 2026 the desk priced a resting fill at no fee. That came from Kalshi's published fee schedule (the
July 7, 2026 update), whose list of maker-fee series names the game-winner series and no total series. Kalshi's
own record of each series says otherwise: `/series/TICKER` reads `fee_type quadratic_with_maker_fees`, multiplier
1, for all four total series, and `/series/fee_changes` dates that to Nov 15, 2025 for college basketball, the NBA
and college football. The record is what gets charged, so the engine follows the record. Two consequences of the
old pricing: about four REST limits in ten were a cent too high, and the shadow fills were graded about 0.9% of
the money risked too kindly. The orders table's `pnl` column still holds the old grading on rows graded before
Nov 12; every reader (`scripts/readout.py`, the app's Record page, `trade.net_pnl`) regrades from the order and
its final, so the scorecard is net of the fee across the whole history. The per-slate files in
`data/desk/shadow/` written before Nov 12 are not rewritten and read before the maker fee.

Every six hours the worker reads Kalshi's record of each total series it prices and compares it with what the
engine charges itself (`watch.Desk.fee_check`, `tests/fees.py`). A record that differs is pushed once: high
priority when Kalshi charges more than the desk counts (a higher multiplier, a flat fee: the desk's limits are too
high, skip that sport), normal priority when it charges less (a series drops the maker fee: the limits are a
touch low, which is safe). When a series that was pushed reads as priced again, one push says so. The watch
covers the total series only; the Sharp Bet Ledger's prop series are not read.

## Polymarket price log
At every break the worker also reads Polymarket's total lines for the same game (the public Gamma API, no key;
events are slugged `nba-bos-det-2026-10-20`, with full-game and first-half totals) every 15 seconds and writes each
line's Over bid and ask in cents beside Kalshi's quote at that strike at the same moment (`venue_quotes`,
`supabase/012_venues.sql`). Nothing prices off it. It answers the cross-venue question before any order crosses a
venue: does one ladder lag the other at the half, on which strikes, by how much. NBA and NFL for now (no slug
scheme for college yet).

What the log says so far (Oct 23 to Nov 11, 171 games), and why it is not yet an answer: on about one row in ten
inside the 15 to 85c band the two venues' quotes cross by more than a cent after Kalshi's fee, in 144 of the
games, and the gap sits there read after read. Free money that sits for minutes on two liquid books is far more
likely to be a quote that is not there: Gamma's `bestBid` and `bestAsk` are a summary with no size, and the log
never reads the order book. Before anyone treats a gap as a middle, the reader has to take Polymarket's order
book with sizes at the break, and whether that market can be traded from here has to be checked.

## Manual use
```
python cli.py --sport nfl --away BUF --home LAR --spread -3.5 --total 55.5 --half 13-7 --quotes "45.5y59,48.5y47,51.5n66"
python cli.py --sport nba --away BOS --home DET --spread -1.5 --total 221.5 --half 58-61 --center 230.5 --quotes "236.5y21,238.5n73"
```
Quotes are Kalshi asks in cents. Same engine, same PLAY/UPDATE text as the push, then the full ladder. For the
NBA, `--center` is the market's full-game line at the half (Kalshi's 50-50 line, or a sharp 2H line plus the
halftime score); without it the model prices on its own center.

## When the desk cannot see (Dec 14)
From 9:52 PM ET on Dec 12 (the deploy of the plays-only change) to the evening of Dec 14 the worker's heartbeat
kept ticking while the desk wrote nothing: no game row, no priced half, no alert (all 13 NFL games, 36 college
basketball and 6 NBA on Dec 13). The app said Watching the whole time, and what stopped it was written only to
the worker's own log. What changed so that cannot happen quietly again:

- **One bad game no longer ends the pass.** A game that raises is stepped over and tried again on the next pass;
  every other game is read, priced and mirrored (`watch.Desk.fault`). The same for a scoreboard that does not
  answer (that sport only) and for each closing step (the prune, the games mirror, the pregame snapshots).
- **The worker says so** (`worker.Health`). Three failed passes over two minutes is a high-priority `DESK DOWN`
  push with the error and the line of code, repeated hourly, and `DESK BACK` when a pass gets through. A
  scoreboard missing ten minutes is a push; a stepped-over game is one push per distinct fault, six a day at
  most. These go out whatever `read_push` says. A failed pass is retried within the minute.
- **The app says so.** The heartbeat's note leads with `DOWN` or `WARN` in the same words and Today shows that
  in place of Watching (`watcherState` in `app/lib/desk.js`). An empty Today under a failing watcher says the
  watcher is not reading, not that ESPN has no games.
- **The backup checks the worker** on each of its runs (`watch.worker_check`): a heartbeat older than 20 minutes
  or one that reads `DOWN` is a push from the backup, and its log prints the worker's own line.
- **Today's basketball board is asked for by date.** ESPN's undated NBA and college boards stay on yesterday
  until about 11 AM ET, so every 10 and 11 AM tip was first seen after it started and never priced (21 college
  games from Nov 3 to Dec 11). From 5 AM ET until the undated board catches up, today's board is read by date
  (`watch.Desk.with_today`). ESPN's second host is tried when the first does not answer.
- **The games mirror keeps what the other watcher wrote.** A watcher that never read a half sends no half columns
  and no empty ticker (the backup's nulls had been wiping the worker's), a batch Supabase turns down is sent row
  by row, and a row that failed is tried again in 30 seconds.
- **A stale pregame line prices nothing.** A line last read more than 24 hours before the start is not the line
  the game started at (`watch.Desk.pre_stale`); the game is priced only if the games table holds one read inside
  the day.

`tests/health.py` pins all of it.

## What deploys the worker (Railway)
Railway builds the worker from the `worker` branch, not from `main`. `worker release` (`.github/workflows/release.yml`)
moves `worker` to a commit on `main` only when it changes what the worker runs (the root `.py` modules,
`config.json`, `model.json`, `requirements.txt`, `.python-version`, `railway.json`) and only after the full test
suite passes on it, fast-forward only. The backup's `state.json` and log saves, the nightly `data/desk` export, the
app and the docs never touch `worker`, so they never rebuild or restart the worker. Before Oct 24 Railway followed
`main`: its watch patterns skipped most state saves but not all, so the worker restarted mid-slate for a save, and
Railway's own builder failures arrived as emails about commits with no code in them. `tests/release.py` keeps
the path list matched to what `worker.py` imports. After moving the branch the run waits for Railway's status on
the commit and fails (GitHub emails you) if none shows up in 4 minutes, which means Railway is not listening to
`worker` (its service settings have been reported to drift back to `main`). To ship by hand: Actions > worker
release > Run workflow.
A Railway variable change still redeploys the worker on its own, from the newest commit on `worker`.

## Weather at the half (NFL)
The tail study (claude/tail-study-oct24.md) found one thing visible before the second half that the model did
not carry: in rain or snow, or 16+ mph wind, outdoors, the NFL second half ran about a point under the model on
927 games since 2000, and the 80-90c overs there won 80 percent at an 85c price in every five-year stretch. So
at the half the worker reads the weather at the stadium (`weather.py`: Open-Meteo's current observation at the
home stadium's coordinates, or the neutral site's; free, no key) and, when it is bad, takes `weather.nfl.pts`
(-1.0) off the model's own second-half mean before the blend with the sharp line, which already shades for
weather, so the blended number moves about half a point. A dome or a retractable roof never gets it; no reading
means no haircut. The push's first line says so when it applies (`Weather: rain, 18 mph wind. Model -1.0.`), the
reading is on every priced row (`suggestions.weather`, supabase/014_weather_shot.sql) and on the graded sheet.

## The mismatch lane (college, 28+ point spreads)
The same study found the ladder too wide in college mismatches: at a pregame spread of 28 or more the second
half's spread runs 0.87 of the block's, so the 80-90c sides there won 88 percent at an 85c price (both halves
of 20 seasons, and against the book's halftime line). `mismatch.cfb` puts those games in a lane. In `shadow`
mode (today) the desk's own numbers do not change; beside them a narrowed ladder (width 0.87, the band's top at
90c, the model alone against Kalshi's ask) picks the high-probability side it would take, the push shows it as
one line (`SHOT (shadow, 31-point spread): UNDER 63.5 at 83c, fair 88c (desk says 85c). 106 sh for $89 wins
$22. Logged, not a play.`), the row keeps it (`suggestions.shot`) and the final grades it as a what-if
(`shot ...` in the results detail, never in the play's P&L). After three weeks of Saturdays the graded shots say
whether Kalshi's ladder is as wide as the book's; `mode: live` then narrows the desk itself in those games and
the usual trust blend and margin apply.

## Quarter breaks: what counts as the half
ESPN marks a quarter break with the next period's number and a 0:00 clock, so "period 2, 0:00" can be the end
of the first quarter and "period 3, 0:00" the start of the third. On Oct 24 the NBA desk priced Heat-Hornets
31-31 as the half and Warriors-Suns 54-57 as the end of the third, each a $132 loss on an under the model
thought was free. Four guards now stand in front of a break (`feeds.half_score`, `feeds.third_score`,
`feeds.break_too_early`, `tests/breaks.py`): a break needs evidence the period was played (the desk saw its
clock running, or a linescore with points in it); it cannot come before it could have happened (the half 50
minutes after the listed start, the end of the third 30 minutes after the half was read); the break score is
taken once, so a score that moves while ESPN still shows the break stops the pricing; and the NBA never prices
without a usable market center (`require_center`), since a center the plausible range rejects is the surest
sign of a bad read and the NBA model alone is a ruler, not a compass.

## Honest limits
- Nothing on the desk has proven an edge yet. Four weeks and 791 graded halves at the real first-look asks say
  Kalshi's halftime totals are priced about as well as the books' (the model misses the final by as much as the
  market does in every sport), the plays on price are inside their own noise, and the resting fills at the
  break are about even. The live sizes are small for that reason, and the scorecard's rules section says what
  has to happen for any of them to grow. `claude/go-live-nov12.md` has the numbers.
- The model knows the lines, the score and the clock. It does not know injuries or pace (and weather only in the NFL, at the half). That is why the
  market price gets half the weight once it is known, and why a 3-cent edge is required.
- Kalshi's second-half line already discounts blowouts. The edge the desk reports is the gap between the model
  and the price you can actually get, nothing more.
- GitHub's cron can run a few minutes late. In-run polling covers most of it; the log shows what was missed.
  The windows run until about 4 AM Eastern after each game night so West Coast finals get graded.
- A game the watcher never saw before kickoff has no pregame line on record and is skipped at the half, on
  purpose: a line read after kickoff is the live line, and pricing off it cost real money on Oct 17.
- Nothing places an order except the pilot (the Auto orders section): college basketball, inside its wallet and
  night cap, and only once you have put the trade key in Railway and it has passed its self-test. Everything else,
  you tap buy.
- The pilot's order calls were written from Kalshi's documentation and a fake built from it. The first real
  check is the self-test, and the first real fills are the test of the rest: until a few nights reconcile against
  Kalshi's own record, treat its numbers as provisional.

## Files
`engine.py` model and pricing (pure). `feeds.py` ESPN and Kalshi readers and game matching. `watch.py` the loop,
state and alerts. `data/nba_games.csv` and `scripts/fit_nba.py` the NBA history and its fit. `data/cbb_games.csv`, `data/cbb_half_scores.csv`, `scripts/build_cbb_half_scores.py`, `scripts/build_cbb_games.py` and `scripts/fit_cbb.py` the college basketball history (63,329 lined games, 2007-2024), how it is built and its fit. `data/cfb_games.csv`, `scripts/build_cfb_games.py` and `scripts/fit_cfb.py` the FBS history (13,127 games, 2006-2025, halftime scores from play by play), how it is built, and the second-half fit with the blowout study; `data/nfl_games.csv`, `scripts/build_nfl_games.py` and `scripts/fit_nfl.py` the same for the NFL (7,058 games, 2000-2026). `worker.py` the always-on loop. `weather.py` the venue weather read and the bad-weather call. `notify.py` push. `store.py` Supabase writer. `portfolio.py`
read-only Kalshi sync. `held.py` open-position watch. `trade.py` the order executor (shadow by default). `cli.py` manual desk. `model.json` fitted coefficients and
residual quantiles. `data/nfl_features.csv.gz` and `data/cfb_features.csv.gz` (`scripts/build_nfl_features.py`,
`scripts/build_cfb_features.py`) per-game play-by-play features by half (yards, plays, turnovers, missed kicks,
return TDs, red zone, fourth downs, late and garbage-time points, kickoff time, weather) and
`scripts/study_tails.py` the tail study that reads them (claude/tail-study-oct24.md). `supabase/` the tables, in order. `scripts/save_run.py` commits a run's state and log rows
without ever committing a conflict. `scripts/export_desk.py` the nightly Supabase export to `data/desk/`. `tests/` parity check against the ledger artifact, the read-only proof, the
mirror check, the worker and held-position checks, the Oct 17 fixes (`fixes.py`), the NBA path (`nba.py`, on
`fixtures_nba/`), the college basketball path (`cbb.py`, on `fixtures_cbb/`), reverse middles and held positions at the half (`reverse.py`), the football model blocks and game tables (`football.py`), what moves the worker branch (`release.py`), the Record screen's all-time record against the scorecard (`record.py`), and an offline run on fixtures.
