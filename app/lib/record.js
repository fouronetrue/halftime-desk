// The Record screen's arithmetic, kept apart from the screen so the tests can run it under node. It grades the same
// results rows as the nightly scorecard (scripts/readout.py), and tests/record.py holds the two to each other:
//   a window is one graded break: the half on every row, and the end of the third on a row that has one (NBA);
//   a play is what the window's push led with, at the size the push suggested, and it won if it made money;
//   a misread is a play from a window whose fair line sat 10 or more points from Kalshi's, the mark of a wrong
//   break score (a quarter's score priced as a break, fixed Oct 25; LEM @ CREI on Nov 5, a half read at 8-47 that
//   was 17-54, the kind of read the Nov 7 score guards now hold). It is graded and counted apart;
//   a shadow play (a sport in its shadow week) was pushed silently and never bought;
//   a pulled play was scratched at the break (watch.scratch: ESPN corrected the score while the game was still
//   there, and the desk voided its own push, seconds later as a rule). The final grades nothing for it, so it is
//   in no record; it is carried here so the screens can still show that the play went out.
// The record is every play off a true read, the shadow plays among them. The screen answers "what has the desk
// called", and a shadow call is one: Nick counts them (Nov 29), and a record without them read as plays gone
// missing. The scorecard asks a narrower question, what the live plays made, so it keeps the shadow plays out of
// its totals and never sorts them for misreads. `live` below is its bottom line ("all, without the misreads").
import { gradeSheet } from './desk.js';

export const MISREAD_GAP = 10;          // scripts/readout.py MISREAD_GAP
export const GO_LIVE = '2026-11-12';    // scripts/readout.py GO_LIVE: live sizing (half stake) from this slate on
export const REVIEW_N = 50;             // scripts/readout.py RULES.plays_n: plays on price since go-live to the stake review
export const FLOOR_C = 40;              // config.json single_min_price_c: the Nov 7 floor on single plays
export const SPORTS = [['nfl', 'NFL'], ['cfb', 'CFB'], ['nba', 'NBA'], ['cbb', 'CBB']];

const has = (v) => v !== null && v !== undefined && v !== '';
const num = (v) => (has(v) ? Number(v) : null);
const r2 = (x) => Math.round(x * 100) / 100;
const mine = (sport) => (x) => sport === 'all' || x.sport === sport;

// The graded windows of one results row. The row must carry its sheets (sheet, sheet_q3).
export function windowsOf(r) {
  const T = num(r.final_total);
  const one = (stage, sheet, fair, mkt, score) => {
    const g = gradeSheet(sheet || {}, T);
    const f = num(fair), m = num(mkt);
    let play = null;
    if (g && g.play) {
      const first = g.lead === 'single' ? g.options[0] : null;
      const pairs = g.lead === 'mid' ? Number(g.mid.pairs) : g.lead === 'rev' ? Number(g.rev.pairs) : 0;
      const cost = Number(g.play.cost), pnl = Number(g.play.pnl);
      // what the play makes when it lands and when it does not, and from those the share of the time it has to
      // land to break even at the price paid, fee in: a single loses its cost, a middle keeps one leg on a miss
      const up = first ? Number(first.contracts) - cost : g.lead === 'mid' ? 2 * pairs - cost : pairs - cost;
      const down = g.lead === 'mid' ? pairs - cost : -cost;
      play = { kind: g.lead, cost, pnl, win: pnl > 0, label: g.play.label, what: g.play.what,
               side: first ? first.kind : null, price_c: first ? Number(first.price_c) : null, lane: (first && first.lane) || null,
               needs: up > down ? Math.min(1, Math.max(0, -down / (up - down))) : null };
    }
    // a scratched push keeps what it voided on the sheet. When that was a PLAY the window carries it as `pulled`:
    // what the play was, why it was pulled, and what it would have done. It counts in nothing but its own line.
    const was = sheet && sheet.void && sheet.voided && sheet.voided.kind === 'play' ? gradeSheet(sheet.voided, T) : null;
    const pulled = was && was.play
      ? { why: String(sheet.void), at: sheet.voided.at || null, title: sheet.voided.title || null, what: was.play.what, label: was.play.label,
          win: Boolean(was.play.win), pnl: Number(was.play.pnl), cost: Number(was.play.cost), shadow: Boolean(sheet.voided.shadow) }
      : null;
    return { id: `${r.game_id}:${stage}`, game_id: r.game_id, sport: r.sport, game: r.game, date: String(r.date_et || ''), settled: String(r.settled_at || ''),
             stage, score, T, fair: f, mkt: m, g, play, pulled, shadow: Boolean(g && g.shadow), misread: f !== null && m !== null && Math.abs(f - m) >= MISREAD_GAP };
  };
  const out = [one('half', r.sheet, r.fair, r.mkt, r.half)];
  if (has(r.q3_score)) out.push(one('q3', r.sheet_q3, r.q3_fair, r.q3_mkt, r.q3_score));
  return out;
}

// Oldest first: the slate, then when it was graded, then the half before the end of the third.
export const oldestFirst = (a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : a.settled < b.settled ? -1 : a.settled > b.settled ? 1 : a.stage === b.stage ? 0 : a.stage === 'half' ? -1 : 1);

// Plays as a line of a record: how many, won, lost, the money behind them and what it made.
export function tally(ws) {
  const n = ws.length, w = ws.filter((x) => x.play.win).length;
  const cost = r2(ws.reduce((s, x) => s + x.play.cost, 0)), pnl = r2(ws.reduce((s, x) => s + x.play.pnl, 0));
  const priced = ws.filter((x) => x.play.needs !== null);
  return { n, w, l: n - w, cost, pnl, pct: n ? w / n : null, roi: cost ? pnl / cost : null,
           needs: priced.length ? priced.reduce((s, x) => s + x.play.needs, 0) / priced.length : null };
}

// The record of one sport ('all' for every sport) from graded windows: the record itself, the kinds of play that
// make it up, the misreads beside it, and the splits the screen shows.
export function recordOf(windows, sport = 'all') {
  const plays = windows.filter((x) => x.play).filter(mine(sport));
  const rec = plays.filter((x) => !x.misread).sort(oldestFirst);   // every play off a true read
  const live = rec.filter((x) => !x.shadow);
  const singles = rec.filter((x) => x.play.kind === 'single');
  const since = live.filter((x) => x.date >= GO_LIVE);
  const mids = windows.filter(mine(sport)).filter((x) => x.g && x.g.mid && !x.misread);
  let run = 0;
  return {
    record: tally(rec),
    // the record by kind of play: since, before and shadow add up to it
    since: tally(since),                                         // live, from go-live on
    before: tally(live.filter((x) => x.date < GO_LIVE)),         // live, the test weeks
    shadow: tally(rec.filter((x) => x.shadow)),                  // pushed silently, never bought
    live: tally(live),                                           // since and before: the scorecard's "all, without the misreads"
    // beside the record: the plays off a wrong score, live or shadow; the two together (every play the final
    // graded); and how many plays were pulled at the break and so graded on nothing
    misreads: tally(plays.filter((x) => x.misread)),
    graded: tally(plays),
    pulled: windows.filter(mine(sport)).filter((x) => x.pulled).length,
    onPrice: tally(since.filter((x) => !x.play.lane)),           // the tier the stake review counts
    lane: tally(live.filter((x) => x.play.lane)),
    cheap: tally(singles.filter((x) => x.play.price_c < FLOOR_C)),
    priced: tally(singles.filter((x) => x.play.price_c >= FLOOR_C)),
    overs: tally(singles.filter((x) => x.play.side === 'over')),
    unders: tally(singles.filter((x) => x.play.side === 'under')),
    q3: tally(rec.filter((x) => x.stage === 'q3')),
    last10: tally(rec.slice(-10)),
    mids: { n: mids.length, hits: mids.filter((x) => x.g.mid.hit).length, pnl: r2(mids.reduce((s, x) => s + Number(x.g.mid.pnl || 0), 0)) },
    curve: rec.map((x) => (run = r2(run + x.play.pnl))),
    first: rec.length ? rec[0].date : null,
  };
}

// Every PLAY push, matched to the record, for the Alerts screen's list of them. alerts: the alerts rows of kind
// 'play', and any SCRATCH row (an 'update' whose sheet holds the push it voided); rows: the results rows of those
// games, with their sheets. A push belongs to one graded window: the q3 slot is its own window only on a row that
// has one (the NBA's end of the third); football's second slot prices the half again. Each push gets a standing:
//   'record'   the push the final graded (the first PLAY push on its window), off a true read: in the record
//   'misread'  the push the final graded, off a wrong score: with the misreads
//   'second'   a later PLAY push on a window that already had one: the record counts the first, this one is
//              graded on its own sheet and counted in nothing
//   'pulled'   scratched at the break: graded on nothing, shown with what it would have done
//   'open'     no final yet
//   'ungraded' final, and the final graded no play on the push's window (not seen on a real row; said, not hidden)
// Newest first. `play` is the graded play ({ label, what, win, pnl, cost }) or null; `sheet` is the sheet the
// push's lines can be read from (its own, else the one the final graded, which for a push sent before sheets
// were kept is the rebuilt one).
export function pushesOf(alerts, rows) {
  const row = {};
  for (const r of rows || []) row[r.game_id] = r;
  const when = (a) => String(a.sent_at || '');
  const isScratch = (a) => a.kind !== 'play' && a.sheet && a.sheet.void && a.sheet.voided && a.sheet.voided.kind === 'play';
  const windowOf = (a) => {
    const r = row[a.game_id];
    if (!r || !has(r.final_total)) return null;
    const ws = windowsOf(r);
    return (a.slot === 'q3' && ws.find((w) => w.stage === 'q3')) || ws[0];
  };
  // the first PLAY push on each window is the one the final graded (watch.record_sheet)
  const first = {};
  for (const a of (alerts || []).filter((x) => x.kind === 'play').sort((x, y) => (when(x) < when(y) ? -1 : when(x) > when(y) ? 1 : Number(x.id) - Number(y.id)))) {
    const key = `${a.game_id}:${a.slot === 'q3' && row[a.game_id] && has(row[a.game_id].q3_score) ? 'q3' : 'half'}`;
    if (!(key in first)) first[key] = a.id;
  }
  const out = [];
  for (const a of alerts || []) {
    if (a.kind !== 'play' && !isScratch(a)) continue;
    const r = row[a.game_id] || null, w = windowOf(a);
    const T = r && has(r.final_total) ? Number(r.final_total) : null;
    const base = { a, id: a.id, sport: a.sport, game_id: a.game_id, at: when(a), title: a.title, T, final: r ? r.final || null : null, w, shadow: false, misread: false, fair: null, mkt: null, why: null };
    if (isScratch(a)) {
      const v = a.sheet.voided, g = T === null ? null : gradeSheet(v, T);
      out.push({ ...base, standing: 'pulled', at: String(v.at || when(a)), title: v.title || a.title, sheet: v, why: String(a.sheet.void), shadow: Boolean(v.shadow),
                 play: g && g.play ? { label: g.play.label, what: g.play.what, win: Boolean(g.play.win), pnl: Number(g.play.pnl), cost: Number(g.play.cost) } : null });
    } else if (!w) {
      out.push({ ...base, standing: 'open', sheet: a.sheet || null, play: null, shadow: Boolean(a.sheet && a.sheet.shadow) });
    } else if (first[w.id] === a.id) {
      const sheet = a.sheet || (w.stage === 'q3' ? r.sheet_q3 : r.sheet) || null;
      out.push({ ...base, standing: w.play ? (w.misread ? 'misread' : 'record') : 'ungraded', sheet, play: w.play, shadow: w.shadow, misread: w.misread, fair: w.fair, mkt: w.mkt });
    } else {
      const g = a.sheet ? gradeSheet(a.sheet, T) : null;
      out.push({ ...base, standing: 'second', sheet: a.sheet || null, shadow: Boolean(a.sheet && a.sheet.shadow),
                 play: g && g.play ? { label: g.play.label, what: g.play.what, win: Boolean(g.play.win), pnl: Number(g.play.pnl), cost: Number(g.play.cost) } : null });
    }
  }
  return out.sort((x, y) => (x.at < y.at ? 1 : x.at > y.at ? -1 : Number(y.id) - Number(x.id)));
}

// Every graded half of one sport from the light rows (no sheets needed): how many, since when, the model against
// Kalshi's line at the break, and the resting middles as the what-if they are.
// rest_a and rest_b are the resting middle's two lines (sheet.rest_mid), q3_rest_a and q3_rest_b the end of the third's.
export function halvesOf(rows, sport = 'all') {
  const rs = rows.filter(mine(sport));
  const vs = { n: 0, model: 0, market: 0, ties: 0, missModel: 0, missMarket: 0, diff: 0, overs: 0 };
  const rest = { n: 0, hits: 0, pnl: 0 };
  let first = null, last = null, q3 = 0;
  for (const r of rs) {
    const d = String(r.date_et || '');
    if (d && (first === null || d < first)) first = d;
    if (d && (last === null || d > last)) last = d;
    const T = num(r.final_total), f = num(r.fair), m = num(r.mkt);
    if (T !== null && f !== null && m !== null) {
      const a = Math.abs(T - f), b = Math.abs(T - m);
      vs.n += 1; vs.missModel += a; vs.missMarket += b; vs.diff += T - m;
      if (a < b) vs.model += 1; else if (a > b) vs.market += 1; else vs.ties += 1;
      if (T > m) vs.overs += 1;
    }
    if (has(r.q3_score)) q3 += 1;
    for (const [pnl, lo, hi] of [[r.rest_mid_pnl, r.rest_a, r.rest_b], [r.q3_rest_mid_pnl, r.q3_rest_a, r.q3_rest_b]]) {
      if (!has(pnl)) continue;
      rest.n += 1; rest.pnl += Number(pnl);
      if (T !== null && has(lo) && has(hi) ? Number(lo) < T && T < Number(hi) : Number(pnl) > 0) rest.hits += 1;
    }
  }
  rest.pnl = r2(rest.pnl);
  if (vs.n) { vs.missModel /= vs.n; vs.missMarket /= vs.n; vs.diff /= vs.n; }
  return { n: rs.length, q3, first, last, vs, rest };
}

// Graded halves per slate ('2026-11-28' -> count) for one sport, for the day lines of the list.
export function slateCounts(rows, sport = 'all') {
  const out = {};
  for (const r of rows.filter(mine(sport))) out[r.date_et] = (out[r.date_et] || 0) + 1;
  return out;
}

// Every row a select matches. Supabase hands back at most its page cap a request (1,000 rows unless the project
// raised it) and cuts a bigger limit down to that without a word, so one select of a long table comes back short
// with no error. This asks for the exact count with the first page and reads the rest by range, in parallel.
// build(count) returns a fresh select each call (count true: ask for the exact count), always in the same order
// with a unique column last; it is passed in, so nothing here knows about Supabase and the tests run it against a
// fake.
export async function everyRow(build, size = 1000) {
  const first = await build(true).range(0, size - 1);
  if (first.error) throw first.error;
  const rows = first.data || [];
  const total = typeof first.count === 'number' ? first.count : null;
  if (!rows.length || (total !== null && rows.length >= total)) return rows;
  if (total === null) {
    // no count came back: read on until a page comes back empty
    for (;;) {
      const { data, error } = await build(false).range(rows.length, rows.length + size - 1);
      if (error) throw error;
      if (!data || !data.length) return rows;
      rows.push(...data);
    }
  }
  const step = rows.length;   // what one request really returns here: the cap can sit under the size asked for
  const pages = await Promise.all(Array.from({ length: Math.ceil((total - step) / step) }, (_, i) => build(false).range((i + 1) * step, (i + 2) * step - 1)));
  for (const p of pages) {
    if (p.error) throw p.error;
    rows.push(...(p.data || []));
  }
  return rows;
}
