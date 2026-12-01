'use client';
import { Fragment, useCallback, useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { supabase } from '@/lib/supabase';
import { etTime, fillPnl, money } from '@/lib/desk';
import { GO_LIVE, REVIEW_N, FLOOR_C, SPORTS as LEAGUES, windowsOf, recordOf, halvesOf, slateCounts, everyRow } from '@/lib/record';

// Record: the desk's record since the first graded half. One row a sport and the total, then the numbers behind the
// sport you pick, then every play that made them. Everything above the list is all time: every results row is read
// (a few light columns for every half, the full row for a half with a play), not the newest few hundred.
// The rules are lib/record.js's: the play is what the push led with, at the size it suggested (the first single;
// the middle when the push led with one). Every play off a true read is in the record, the shadow plays too. A
// misread (a play priced off a wrong break score) is graded and shown, and counted on its own row, never in a
// sport's. A play the desk scratched at the break was graded on nothing: it is listed, and counted on a line of its
// own. "You" is what your Kalshi positions on a graded game's total market settled for, after fees.
const SPORTS = [['all', 'All'], ...LEAGUES];
const NAMES = { all: 'All sports', nfl: 'NFL', cfb: 'College football', nba: 'NBA', cbb: 'College basketball' };
const TAG = { nfl: 'NFL', cfb: 'CFB', nba: 'NBA', cbb: 'CBB' };
const PAGE = 100;   // halves a page under "Every half"
// every graded half, light: what the all-time numbers need and nothing else (the sheets stay on the server, but for
// the two lines of each resting middle)
const LIGHT = 'id,game_id,sport,date_et,fair,mkt,final_total,rest_mid_pnl,q3_score,q3_rest_mid_pnl,flickers,flickers_q3,'
  + 'rest_a:sheet->rest_mid->a_line,rest_b:sheet->rest_mid->b_line,q3_rest_a:sheet_q3->rest_mid->a_line,q3_rest_b:sheet_q3->rest_mid->b_line';
const ORDER_COLS = 'client_order_id,created_at,game_id,sport,mode,status,kind,stage,side,strike,price_c,count,cost,reason,pair,filled_count,fill_price_c,touched_at,touch_phase,touch_s,pnl,final_total';

const signed = (v) => `${v >= 0 ? '+' : '-'}$${Math.abs(v) >= 100 ? Math.round(Math.abs(v)).toLocaleString('en-US') : Math.abs(v).toFixed(2)}`;
// whole dollars for the table and the splits, where the cents are noise
const bucks = (v) => { const n = Math.round(Math.abs(v)); return n === 0 ? '$0' : `${v > 0 ? '+' : '-'}$${n.toLocaleString('en-US')}`; };
const pct = (x) => (x === null ? 'n/a' : `${Math.round(100 * x)}%`);
const roi = (x) => { if (x === null) return 'n/a'; const n = Math.round(100 * Math.abs(x)); return n === 0 ? '0%' : `${x > 0 ? '+' : '-'}${n}%`; };
const tone = (v) => (Math.round(v) > 0 ? 'pos' : Math.round(v) < 0 ? 'neg' : '');   // the color of a whole-dollar figure: an amount that rounds to $0 has none
const count = (n) => Number(n).toLocaleString('en-US');
const md = (d) => new Date(`${d}T12:00:00Z`).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });
const line = (t) => `${t.w}-${t.l}, ${bucks(t.pnl)}`;

// The last load, kept while the app stays open: the tab reopens with the numbers on screen and refreshes behind them.
let kept = null;

// What your settled Kalshi positions made on each graded game's total, after fees: game id -> dollars.
async function loadYou() {
  const ps = await everyRow((n) => supabase.from('positions').select('ticker,event_ticker,realized_pnl,fees_paid', n ? { count: 'exact' } : undefined)
    .eq('settlement_status', 'settled').order('ticker'));
  const byEvent = {};
  for (const p of ps) {
    if (!/TOTAL$/.test(String(p.event_ticker || '').split('-')[0])) continue;
    byEvent[p.event_ticker] = (byEvent[p.event_ticker] || 0) + Number(p.realized_pnl || 0) - Number(p.fees_paid || 0);
  }
  const events = Object.keys(byEvent), chunks = [];
  for (let i = 0; i < events.length; i += 100) chunks.push(events.slice(i, i + 100));
  const got = await Promise.all(chunks.map((c) => supabase.from('games').select('id,kalshi_total_event').in('kalshi_total_event', c)));
  const out = {};
  for (const { data } of got) for (const g of data || []) out[g.id] = Math.round(byEvent[g.kalshi_total_event] * 100) / 100;
  return out;
}

function Spark({ points }) {
  if (points.length < 2) return null;
  const w = 320, h = 56, pad = 4;
  const lo = Math.min(0, ...points), hi = Math.max(0, ...points);
  const y = (v) => h - pad - ((v - lo) / (hi - lo || 1)) * (h - 2 * pad);
  const x = (i) => pad + (i / (points.length - 1)) * (w - 2 * pad);
  const d = points.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(' ');
  const last = points[points.length - 1];
  return (
    <svg className="spark" viewBox={`0 0 ${w} ${h}`} role="img" aria-label={`Cumulative plays P&L across ${points.length} plays, ending at ${signed(last)}`}>
      <line x1={pad} x2={w - pad} y1={y(0)} y2={y(0)} className="zero" />
      <path d={d} className={last >= 0 ? 'pos' : 'neg'} />
    </svg>
  );
}

// One window's calls on a game's card: the single the push led with, then the middle and the reverse middle when
// the sheet had one. A filled verdict counts in the record (a shadow play is tagged and counts); an outlined one is
// a misread, graded and counted apart.
function Calls({ w }) {
  const g = w.g;
  if (!g) return null;
  const single = g.lead === 'single' ? g.options[0] : null;
  const aside = w.misread ? ' aside' : '';
  const pre = w.shadow ? 'SHADOW ' : '';
  const at = w.stage === 'q3' ? 'End of 3rd: ' : '';
  return (
    <>
      {single && (
        <span className={`call ${single.win ? 'win' : 'loss'}${aside}`}>
          <b>{pre}{single.lane ? 'SPOT ' : ''}{single.win ? 'WIN' : 'LOSS'}</b> {at}{single.kind === 'over' ? 'Over' : 'Under'} {Number(single.line)} at {single.price_c}c, {single.contracts} shares
          <em className={single.pnl >= 0 ? 'pos' : 'neg'}>{signed(single.pnl)}</em>
        </span>
      )}
      {g.mid && (
        <span className={`call ${g.mid.hit ? 'win' : 'loss'}${aside}`}>
          <b>{pre}{g.mid.hit ? 'HIT' : 'MISS'}</b> {at}Middle O{Number(g.mid.a_line)} at {g.mid.a_price}c + U{Number(g.mid.b_line)} at {g.mid.b_price}c, {g.mid.pairs} pairs{g.lead === 'mid' ? ' (the play)' : ''}
          <em className={(g.mid.pnl || 0) >= 0 ? 'pos' : 'neg'}>{signed(g.mid.pnl || 0)}</em>
        </span>
      )}
      {g.rev && (
        <span className={`call ${g.rev.hole ? 'loss' : 'win'}${aside}`}>
          <b>{pre}{g.rev.hole ? 'HOLE' : 'WIN'}</b> {at}Reverse U{Number(g.rev.a_line)} at {g.rev.a_price}c + O{Number(g.rev.b_line)} at {g.rev.b_price}c, {g.rev.pairs} pairs{g.lead === 'rev' ? ' (the play)' : ''}
          <em className={(g.rev.pnl || 0) >= 0 ? 'pos' : 'neg'}>{signed(g.rev.pnl || 0)}</em>
        </span>
      )}
      {w.play && w.misread && <span className="call none">Misread (fair {w.fair}, Kalshi {w.mkt}). Counted apart.</span>}
      {w.pulled && (
        <>
          <span className="call aside"><b>{w.pulled.shadow ? 'SHADOW ' : ''}SCRATCHED</b> {at}{w.pulled.what}<em>not graded</em></span>
          <span className="call none">Pulled at the break ({w.pulled.why}). It would have {w.pulled.win ? 'won' : 'lost'} {signed(w.pulled.pnl)}.</span>
        </>
      )}
    </>
  );
}

// The rest of one window, inside an opened card: the backups, the resting what-if, and what kind of play it was.
function More({ w }) {
  const g = w.g;
  if (!g) return null;
  return (
    <>
      {w.stage === 'q3' && <p className="alt">End of 3rd, {w.score}: model fair {w.fair ?? 'n/a'}, Kalshi {w.mkt ?? 'n/a'}.</p>}
      {g.options.filter((s) => !s.play).map((s, i) => (
        <p key={i} className="alt">{g.lead === 'mid' ? 'Single' : 'Backup'} {s.kind === 'over' ? 'over' : 'under'} {Number(s.line)} at {s.price_c}c would have {s.win ? 'won' : 'lost'} {signed(s.pnl)}.</p>
      ))}
      {g.rest && <p className="alt">Resting middle O{Number(g.rest.a_line)} at {g.rest.a_price}c + U{Number(g.rest.b_line)} at {g.rest.b_price}c, {g.rest.pairs} pairs: {g.rest.hit ? 'final inside the window' : 'missed'}, {signed(g.rest.pnl || 0)} if both sides had filled.</p>}
      {w.pulled && <p className="alt">Scratched: the push went out on a wrong score and the desk voided it at the break, before the second half{w.pulled.at ? ` (pushed ${etTime(w.pulled.at)})` : ''}. The final graded nothing, so it is in no record. What it would have done is shown for the count, not as a result.</p>}
      {w.play && w.shadow && <p className="alt">Shadow play: a silent push from the sport's shadow week, graded at the size it gave. No money was on it.{w.misread ? '' : ' It counts in the record.'}</p>}
      {w.play && w.misread && <p className="alt">Misread: the fair line sat {Math.abs(w.fair - w.mkt)} points from Kalshi's. A true read never does; 10 or more is the mark of a wrong break score. Graded here and counted with the misreads, not in the sport's record.</p>}
    </>
  );
}

export default function Record() {
  const [d, setD] = useState(kept);           // { light, plays, orders, control, you, err, ordersErr, controlErr }
  const [sport, setSport] = useState('all');
  const [only, setOnly] = useState('plays');
  const [open, setOpen] = useState(null);
  const [every, setEvery] = useState({ key: null, rows: [], done: false, busy: false, err: null });
  const [flipping, setFlipping] = useState(false);

  useEffect(() => {
    let gone = false;
    const put = (patch) => { kept = { ...(kept || {}), ...patch }; if (!gone) setD(kept); };
    const quiet = (p) => p.catch(() => null);
    // the record: every graded half (light), and every half that had a play (whole, with its sheets)
    (async () => {
      try {
        const [light, plays] = await Promise.all([
          everyRow((n) => supabase.from('results').select(LIGHT, n ? { count: 'exact' } : undefined).order('id')),
          everyRow((n) => supabase.from('results').select('*', n ? { count: 'exact' } : undefined).or('n_plays.gt.0,q3_n_plays.gt.0').order('id')),
        ]);
        put({ light, plays, err: null });
      } catch (e) {
        put({ err: e?.message || String(e) });
      }
    })();
    // the auto orders (trade.py): shadow rows say what would have been posted and whether the ladder reached the
    // price; live rows carry Kalshi's answer. The control row is the kill switch.
    (async () => {
      try {
        const os = await everyRow((n) => supabase.from('orders').select(ORDER_COLS, n ? { count: 'exact' } : undefined).order('client_order_id'));
        put({ orders: os.sort((a, b) => (a.created_at < b.created_at ? 1 : a.created_at > b.created_at ? -1 : 0)), ordersErr: null });
      } catch (e) {
        put({ ordersErr: e?.message || String(e) });
      }
    })();
    // on its own read, so the switch is on screen whether or not the orders ever arrive
    quiet((async () => {
      const { data, error } = await supabase.from('control').select('*').eq('id', 'trade');
      put(error ? { controlErr: error.message } : { control: data && data.length ? data[0] : null, controlErr: null });
    })());
    quiet((async () => put({ you: await loadYou() }))());
    // The plays the desk scratched at the break (watch.scratch). Their rows graded nothing, so they are not among the
    // rows with a play; the sheet keeps what was voided. A read of their own: if it fails, the scratched plays are
    // missing from the screen and nothing else is.
    quiet((async () => {
      const got = await Promise.all([supabase.from('results').select('*').like('plays', 'void%'), supabase.from('results').select('*').like('q3_plays', 'void%')]);
      const rows = [];
      for (const { data, error } of got) {
        if (error) throw error;
        rows.push(...(data || []));
      }
      put({ voids: rows });
    })());
    return () => { gone = true; };
  }, []);

  // "Every half": the whole table is thousands of rows, so the list reads it a page at a time, newest slate first
  const loadEvery = useCallback(async (key, from) => {
    setEvery((e) => ({ ...(e.key === key ? e : { key, rows: [], done: false, err: null }), busy: true }));
    let q = supabase.from('results').select('*');
    if (key !== 'all') q = q.eq('sport', key);
    const { data, error } = await q.order('date_et', { ascending: false }).order('settled_at', { ascending: false }).order('id', { ascending: false }).range(from, from + PAGE - 1);
    setEvery((e) => {
      if (e.key !== key) return e;   // the sport changed while this page was on its way
      const have = new Set(e.rows.map((r) => r.game_id));
      const fresh = (data || []).filter((r) => !have.has(r.game_id));
      return { key, rows: from ? [...e.rows, ...fresh] : (data || []), done: !data || data.length < PAGE, busy: false, err: error ? error.message : null };
    });
  }, []);
  useEffect(() => {
    if (only === 'all' && every.key !== sport) loadEvery(sport, 0);
  }, [only, sport, every.key, loadEvery]);

  const light = d?.light, plays = d?.plays, you = d?.you || {}, control = d?.control || null;
  const orders = useMemo(() => d?.orders || [], [d?.orders]);

  // the halves that had a play, and the ones whose play was scratched at the break (a scratched read is not a play)
  const voids = d?.voids;
  const withPlays = useMemo(() => {
    const seen = new Set((plays || []).map((r) => r.game_id));
    const scratched = (voids || []).filter((r) => windowsOf(r).some((w) => w.pulled)).filter((r) => !seen.has(r.game_id) && seen.add(r.game_id));
    return [...(plays || []), ...scratched];
  }, [plays, voids]);
  // every graded window of those halves, and from them the record of each sport
  const windows = useMemo(() => withPlays.flatMap(windowsOf), [withPlays]);
  const table = useMemo(() => Object.fromEntries(SPORTS.map(([k]) => [k, recordOf(windows, k)])), [windows]);
  const R = table[sport];
  const H = useMemo(() => halvesOf(light || [], sport), [light, sport]);
  const All = useMemo(() => halvesOf(light || [], 'all'), [light]);
  const graded = useMemo(() => slateCounts(light || [], sport), [light, sport]);
  // the record's plays by slate, and the misreads and the scratched plays beside them, for the day lines
  const dayPlays = useMemo(() => {
    const out = {};
    for (const w of windows) {
      if (!(w.play || w.pulled) || (sport !== 'all' && w.sport !== sport)) continue;
      const t = (out[w.date] ||= { n: 0, pnl: 0, mis: 0, pulled: 0 });
      if (w.pulled) t.pulled += 1;
      else if (w.misread) t.mis += 1;
      else { t.n += 1; t.pnl += w.play.pnl; }
    }
    return out;
  }, [windows, sport]);

  // The bets that came and went: every line that cleared the edge in any priced row of a break but was not the
  // push, graded at its best moment. Split by how long it held, since a one-look flicker is usually a thin ask.
  const fx = useMemo(() => {
    const rows = (light || []).filter((r) => sport === 'all' || r.sport === sport);
    const extra = rows.flatMap((r) => [...(Array.isArray(r.flickers) ? r.flickers : []), ...(Array.isArray(r.flickers_q3) ? r.flickers_q3 : [])].filter((f) => !f.pushed));
    const rec = (xs) => ({ n: xs.length, w: xs.filter((f) => f.win).length, pnl: xs.reduce((s, f) => s + Number(f.pnl || 0), 0), cost: xs.reduce((s, f) => s + Number(f.cost || 0), 0) });
    return { games: rows.filter((r) => Array.isArray(r.flickers)).length, all: rec(extra), held: rec(extra.filter((f) => (f.secs || 0) >= 60)), quick: rec(extra.filter((f) => (f.secs || 0) < 60)) };
  }, [light, sport]);

  const youTotal = (light || []).reduce((s, r) => s + ((sport === 'all' || r.sport === sport) && you[r.game_id] !== undefined ? you[r.game_id] : 0), 0);
  const youCount = (light || []).filter((r) => (sport === 'all' || r.sport === sport) && you[r.game_id] !== undefined).length;

  // The pilot: the worker's own orders at Kalshi (mode live), kept apart from the shadow fill model below.
  const pilot = useMemo(() => {
    const os = orders.filter((o) => o.mode === 'live' && (sport === 'all' || o.sport === sport) && !['skipped', 'rejected'].includes(o.status));
    const fills = os.filter((o) => ['filled', 'partial'].includes(o.status));
    const graded = fills.filter((o) => o.pnl !== null && o.pnl !== undefined);
    const inFor = (o) => Number(o.filled_count ?? o.count) * Number(o.fill_price_c ?? o.price_c) / 100;
    return { n: os.length, games: new Set(os.map((o) => o.game_id)).size, posted: os.reduce((s, o) => s + Number(o.cost || 0), 0),
             fills: fills.length, in: fills.reduce((s, o) => s + inFor(o), 0), resting: os.filter((o) => ['resting', 'sent', 'unconfirmed'].includes(o.status)).length,
             graded: graded.length, pnl: graded.reduce((s, o) => s + Number(o.pnl), 0), unknown: os.filter((o) => o.status === 'unconfirmed').length };
  }, [orders, sport]);

  // Auto orders over the sport filter, all time: planned, filled (shadow: the ladder reached the price; live: Kalshi
  // filled), at the break vs in play, both legs of a middle, P&L of the graded fills.
  const auto = useMemo(() => {
    const os = orders.filter((o) => o.mode !== 'live' && (sport === 'all' || o.sport === sport));
    const isFilled = (o) => ['touched', 'filled', 'partial'].includes(o.status);
    // a break is a break for the stage that posted the order (scripts/readout.py): a half order touched at the end of
    // the third was filled in play
    const BREAK = { half: ['half', 'early3', ''], q3: ['q3end', 'early4', ''] };
    const isBreak = (o) => (BREAK[o.stage || 'half'] || BREAK.half).includes(o.touch_phase || '');
    const filled = os.filter(isFilled);
    const atBreak = filled.filter(isBreak);
    const graded = filled.filter((o) => o.pnl !== null && o.pnl !== undefined);
    const pairs = {};
    for (const o of os) if (o.pair) (pairs[`${o.game_id}|${o.stage}|${o.pair}|${o.reason}`] ||= []).push(o);
    const bothSets = Object.values(pairs).filter((v) => v.filter(isFilled).length >= 2);
    const both = bothSets.length;
    const bothBreak = bothSets.filter((v) => v.filter(isFilled).every(isBreak)).length;
    // resting fills as money, each window apart, every fill regraded with the maker fee it pays
    const sum = (xs, f) => xs.reduce((s, o) => s + f(o), 0);
    const gRest = graded.filter((o) => o.kind === 'rest');
    const gBreak = gRest.filter(isBreak), gPlay = gRest.filter((o) => !isBreak(o));
    const rests = os.filter((o) => o.kind === 'rest'), takes = os.filter((o) => o.kind === 'take');
    const games = new Set(os.map((o) => o.game_id)).size;
    const byGame = {};
    for (const o of orders) (byGame[o.game_id] ||= []).push(o);
    return { n: os.length, games, rests: rests.length, takes: takes.length, filled: filled.length, atBreak: atBreak.length, inPlay: filled.length - atBreak.length,
             pairs: Object.keys(pairs).length, both, bothBreak, graded: graded.length, pnl: sum(graded, fillPnl), cost: sum(graded, (o) => Number(o.cost || 0)),
             brk: { n: gBreak.length, pnl: sum(gBreak, fillPnl), cost: sum(gBreak, (o) => Number(o.cost || 0)) },
             play: { n: gPlay.length, pnl: sum(gPlay, fillPnl), cost: sum(gPlay, (o) => Number(o.cost || 0)) },
             byGame };
  }, [orders, sport]);

  async function flipKill() {
    if (!control || flipping) return;
    const next = !control.kill;
    if (next && !window.confirm('Turn the kill switch ON? Every resting auto order is cancelled and nothing is sent until it is turned off.')) return;
    setFlipping(true);
    const { error } = await supabase.from('control').update({ kill: next, updated_at: new Date().toISOString(), note: next ? 'killed from the app' : 'cleared from the app' }).eq('id', 'trade');
    setFlipping(false);
    if (!error) { kept = { ...(kept || {}), control: { ...control, kill: next } }; setD(kept); }
  }

  // Nothing to show until the record is in. If it could not be read, the screen still comes up with the reason,
  // and with the auto orders box under it: the kill switch never waits on the record.
  const ready = Boolean(light && plays);
  if (!ready && !d?.err) return <main />;

  // the list: every half that had a play (all of them, newest first), or every half a page at a time
  const newest = (a, b) => (a.date_et < b.date_et ? 1 : a.date_et > b.date_et ? -1 : a.settled_at < b.settled_at ? 1 : a.settled_at > b.settled_at ? -1 : 0);
  const playRows = withPlays.filter((r) => sport === 'all' || r.sport === sport).filter((r) => windowsOf(r).some((w) => w.play || w.pulled)).sort(newest);
  const everyRows = every.key === sport ? every.rows : [];
  const shown = only === 'plays' ? playRows : everyRows;
  const left = Math.max(0, H.n - everyRows.length);
  // the record by kind of play first, then by price and side. Live and shadow week add up to the record (shown side
  // by side wherever there is a shadow week to tell apart); the tile's "since" and "before" add up to live.
  const splits = [
    ...(R.shadow.n ? [['Live plays', R.live], ['Shadow week', R.shadow]] : []), [`${R.shadow.n ? 'Live before' : 'Before'} ${md(GO_LIVE)}`, R.before],
    [`Under ${FLOOR_C}c`, R.cheap], [`${FLOOR_C}c and up`, R.priced], ['Overs', R.overs], ['Unders', R.unders],
    ['Spot lane', R.lane], ['End of 3rd', R.q3], ...(R.record.n > 10 ? [['Last 10', R.last10]] : []),
  ].filter(([, t]) => t.n > 0);
  // the misreads: in no sport's row, so the table names them on a row of their own and says where they came from
  const M = table.all.misreads, P = table.all.graded;
  const misreadsBy = LEAGUES.filter(([k]) => table[k].misreads.n > 0).map(([k, l]) => `${l} ${table[k].misreads.n}`).join(', ');
  // the shadow weeks, by date, so "shadow" on this table can only mean those plays (the auto orders box below is
  // also called shadow, and holds orders, not plays)
  const shadowDays = windows.filter((w) => w.play && w.shadow && !w.misread).map((w) => w.date).sort();
  const pulledBy = LEAGUES.filter(([k]) => table[k].pulled > 0).map(([k, l]) => `${l} ${table[k].pulled}`).join(', ');
  const decided = H.vs.model + H.vs.market;
  let lastDate = null;
  return (
    <main>
      <header className="top">
        <h1>Record</h1>
        <div className="seg" role="tablist" aria-label="Sport">
          {SPORTS.map(([k, l]) => <button key={k} role="tab" aria-selected={sport === k} className={sport === k ? 'on' : ''} onClick={() => setSport(k)}>{l}</button>)}
        </div>
      </header>
      {d.err && <p className="err">Could not {ready ? 'refresh' : 'load'} the record: {d.err}</p>}

      {ready && (light.length === 0 ? <p className="empty">Nothing graded yet. The first rows land when a priced game goes final.</p> : (
        <>
          <section className="alltime" aria-label="All-time record by sport">
            <div className="athead"><h2>All time</h2><span>{md(All.first)} to {md(All.last)}</span></div>
            <div className="strow sthead" aria-hidden="true"><span /><span>Record</span><span>Win</span><span>P&amp;L</span><span>ROI</span></div>
            {[...LEAGUES, ['all', 'All']].map(([k, l]) => {
              const t = table[k].record, lv = table[k].live, sh = table[k].shadow;
              return (
                <Fragment key={k}>
                  <button className={`strow${sport === k ? ' on' : ''}${k === 'all' ? ' total' : ''}`} onClick={() => setSport(k)} aria-pressed={sport === k}
                    aria-label={`${NAMES[k]}: ${t.w} won, ${t.l} lost, ${bucks(t.pnl)}${t.n ? `, ${roi(t.roi)} on the money risked` : ''}. Show ${NAMES[k]}.`}>
                    <span className="sp">{l}</span>
                    <b>{t.w}-{t.l}</b>
                    <span>{t.n ? pct(t.pct) : ''}</span>
                    <span className={tone(t.pnl)}>{bucks(t.pnl)}</span>
                    <span className={tone(t.pnl)}>{t.n ? roi(t.roi) : ''}</span>
                  </button>
                  {/* a row with shadow-week plays in it says how many, so the row can only be read one way */}
                  {k !== 'all' && sh.n > 0 && <p className="strownote">{t.n} plays: {lv.n} live ({lv.w}-{lv.l}) and {sh.n} from the shadow week ({sh.w}-{sh.l})</p>}
                </Fragment>
              );
            })}
            {M.n > 0 && (
              <div className="strow apart">
                <span className="sp">Misreads</span><b>{M.w}-{M.l}</b><span /><span>{bucks(M.pnl)}</span><span />
              </div>
            )}
            <p className="sub">
              Every play the desk called, at the size the push suggested.
              {shadowDays.length > 0 ? ` Plays from a shadow week (${md(shadowDays[0])} to ${md(shadowDays[shadowDays.length - 1])}: pushed silent, no money on them) count.` : ''}
              {M.n > 0 ? ` Misreads were priced off a wrong score (${misreadsBy}) and sit on their own row. With them: ${P.w}-${P.l}, ${bucks(P.pnl)}.` : ''}
              {pulledBy ? ` Scratched at the break and graded on nothing: ${pulledBy}.` : ''}
            </p>
          </section>

          <h2 className="scope">{NAMES[sport]}<small>{H.n ? `${count(H.n)} hal${H.n === 1 ? 'f' : 'ves'} graded since ${md(H.first)}` : 'nothing graded yet'}</small></h2>
          <div className="board rec">
            <div><span>Win rate</span><b>{R.record.n ? pct(R.record.pct) : 'n/a'}</b><small>{R.record.n ? (R.record.needs !== null ? `needs ${pct(R.record.needs)} at the prices paid` : `${R.record.w} of ${R.record.n}`) : 'no play in the record yet'}</small></div>
            <div><span>Since {md(GO_LIVE)}</span><b>{R.since.w}-{R.since.l}</b><small className={tone(R.since.pnl)}>{R.since.n ? `${bucks(R.since.pnl)} on $${count(Math.round(R.since.cost))}` : 'no plays yet'}</small></div>
            <div><span>Model closer</span><b>{decided ? pct(H.vs.model / decided) : 'n/a'}</b><small>{decided ? `${count(H.vs.model)} to Kalshi's ${count(H.vs.market)}, ${count(H.vs.ties)} tie${H.vs.ties === 1 ? '' : 's'}` : 'no market line yet'}</small></div>
          </div>
          {sport === 'all' && (
            <>
              <div className="progress" role="img" aria-label={`${R.onPrice.n} of ${REVIEW_N} plays on price graded since ${md(GO_LIVE)}`}>
                <div className="fill" style={{ width: `${Math.min(100, (100 * R.onPrice.n) / REVIEW_N)}%` }} />
              </div>
              <p className="gaugetext"><b>{R.onPrice.n}</b> of {REVIEW_N} plays on price graded since {md(GO_LIVE)}, the mark for the stake review{R.onPrice.n >= REVIEW_N ? ': it is due' : ''}.</p>
            </>
          )}
          {(splits.length > 0 || R.mids.n > 0 || R.misreads.n > 0 || R.pulled > 0) && (
            <dl className="mstats splits">
              {splits.map(([label, t]) => <div key={label}><dt>{label}</dt><dd className={tone(t.pnl)}>{line(t)}</dd></div>)}
              {R.mids.n > 0 && <div><dt>Middles called</dt><dd className={tone(R.mids.pnl)}>{R.mids.hits} of {R.mids.n}, {bucks(R.mids.pnl)}</dd></div>}
              {R.misreads.n > 0 && <div className="out"><dt>Misreads, apart</dt><dd>{line(R.misreads)}</dd></div>}
              {R.pulled > 0 && <div className="out"><dt>Scratched</dt><dd>{R.pulled} play{R.pulled === 1 ? '' : 's'}</dd></div>}
            </dl>
          )}
          {R.curve.length > 1 && <p className="sparkcap">Plays P&amp;L, one point per play, oldest to newest</p>}
          <Spark points={R.curve} />
          {H.vs.n > 0 && (
            <dl className="mstats splits halves">
              <div><dt>Model miss</dt><dd>{H.vs.missModel.toFixed(1)} pts</dd></div>
              <div><dt>Kalshi miss</dt><dd>{H.vs.missMarket.toFixed(1)} pts</dd></div>
              <div><dt>Over Kalshi's line</dt><dd>{pct(H.vs.overs / H.vs.n)}, {H.vs.diff >= 0 ? '+' : '-'}{Math.abs(H.vs.diff).toFixed(1)} pts</dd></div>
            </dl>
          )}
          {H.rest.n > 0 && (
            <p className="sub">
              Resting middles: {count(H.rest.hits)} of {count(H.rest.n)} finals landed inside the window. That is {signed(H.rest.pnl)} only if every pair had filled both legs, which is a ceiling, not a result.
              {auto.pairs > 0 ? ` In the fill model ${count(auto.both)} of ${count(auto.pairs)} pairs filled both legs, ${count(auto.bothBreak)} of them inside the break.` : ''}
            </p>
          )}
          {youCount > 0 && <p className="sub">Your Kalshi totals on these games, after fees: <b className={tone(youTotal)}>{signed(youTotal)}</b> across {count(youCount)}.</p>}
          {fx.all.n > 0 && (
            <div className="flick">
              <h3>Came and went</h3>
              <p className="sub">Lines that cleared the edge at some moment of the half but were not the push ({count(fx.games)} games tracked). Graded at the best price each showed, at the size the engine gave it then.</p>
              <dl className="mstats">
                <div><dt>All of them</dt><dd className={fx.all.pnl >= 0 ? 'pos' : 'neg'}>{fx.all.n ? `${fx.all.w}-${fx.all.n - fx.all.w}, ${signed(fx.all.pnl)}` : 'none'}</dd></div>
                <div><dt>Held a minute or more</dt><dd className={fx.held.pnl >= 0 ? 'pos' : 'neg'}>{fx.held.n ? `${fx.held.w}-${fx.held.n - fx.held.w}, ${signed(fx.held.pnl)}` : 'none'}</dd></div>
                <div><dt>Under a minute</dt><dd className={fx.quick.pnl >= 0 ? 'pos' : 'neg'}>{fx.quick.n ? `${fx.quick.w}-${fx.quick.n - fx.quick.w}, ${signed(fx.quick.pnl)}` : 'none'}</dd></div>
              </dl>
              {fx.all.cost > 0 && <p className="sub">{signed(fx.all.pnl)} on {money(fx.all.cost)} if every one had been taken, {((100 * fx.all.pnl) / fx.all.cost).toFixed(1)}%. The pushes above are the record; this is the question, not the answer, until the count is in the dozens.</p>}
            </div>
          )}
        </>
      ))}

      {pilot.n > 0 && (
        <div className="flick auto">
          <h3>Pilot (live orders)</h3>
          <p className="sub">
            Orders the worker itself placed at Kalshi, inside the pilot's wallet. {pilot.n} posted on {pilot.games} games ({money(pilot.posted)} of orders), {pilot.fills} filled ({money(pilot.in)} in)
            {pilot.resting ? `, ${pilot.resting} still open` : ''}.
            {pilot.graded > 0 ? <> Graded: <b className={pilot.pnl >= 0 ? 'pos' : 'neg'}>{signed(pilot.pnl)}</b> after fees.</> : ''}
            {pilot.unknown ? ` ${pilot.unknown} got no answer from Kalshi: check your Kalshi orders.` : ''}
          </p>
        </div>
      )}

      {(auto.n > 0 || control || d.controlErr) && (
        <div className="flick auto">
          <h3>Auto orders (shadow)</h3>
          {d.orders ? (
            <>
              <p className="sub">
                What the worker would have posted at each break, nothing sent. These are resting orders, not plays: none of them is in the record above. A resting order counts as filled when the ladder reached its price.
                {' '}{count(auto.n)} orders on {count(auto.games)} games: {count(auto.rests)} resting, {count(auto.takes)} at the ask.
              </p>
              <dl className="mstats">
                <div><dt>Filled</dt><dd>{count(auto.filled)} of {count(auto.n)}</dd></div>
                <div><dt>At the break / in play</dt><dd>{count(auto.atBreak)} / {count(auto.inPlay)}</dd></div>
                <div><dt>Middles both legs</dt><dd>{count(auto.both)} of {count(auto.pairs)}</dd></div>
              </dl>
            </>
          ) : <p className={d.ordersErr ? 'sub err' : 'sub'}>{d.ordersErr ? `Could not read the orders: ${d.ordersErr}` : 'Reading the orders.'}</p>}
          {auto.graded > 0 && <p className="sub">Graded fills: {count(auto.graded)}, <b className={auto.pnl >= 0 ? 'pos' : 'neg'}>{signed(auto.pnl)}</b> on {money(auto.cost)}, fees in.
            {auto.brk.n + auto.play.n > 0 ? ` Resting fills at the break: ${signed(auto.brk.pnl)} on ${money(auto.brk.cost)} (${count(auto.brk.n)}). In play: ${signed(auto.play.pnl)} on ${money(auto.play.cost)} (${count(auto.play.n)}).` : ''}</p>}
          {control && (
            <p className="sub kill">
              Kill switch: <b className={control.kill ? 'neg' : 'pos'}>{control.kill ? 'ON, nothing is sent' : 'off'}</b>.{' '}
              <button className="killbtn" onClick={flipKill} disabled={flipping}>{control.kill ? 'Turn off' : 'Turn on'}</button>
            </p>
          )}
          {d.controlErr && <p className="sub err">The kill switch could not be read{control ? ' again' : ''}: {d.controlErr}. Reopen the tab to try again.</p>}
        </div>
      )}

      {ready && light.length > 0 && (
        <div className="seg" role="tablist" aria-label="Which games">
          {[['plays', 'Plays only'], ['all', 'Every half']].map(([k, l]) => <button key={k} role="tab" aria-selected={only === k} className={only === k ? 'on' : ''} onClick={() => setOnly(k)}>{l}</button>)}
        </div>
      )}
      {ready && light.length > 0 && only === 'plays' && shown.length === 0 && <p className="empty">No plays graded{sport === 'all' ? '' : ` in ${sport === 'nfl' || sport === 'nba' ? 'the ' : ''}${NAMES[sport].replace('College', 'college')}`} yet.</p>}
      {ready && only === 'all' && every.err && <p className="err">Could not load the halves: {every.err}</p>}
      <ul className="reclist">
        {(ready ? shown : []).map((r) => {
          const ws = windowsOf(r);
          const half = ws[0];
          const date = r.date_et;
          const head = date !== lastDate;
          lastDate = date;
          const day = dayPlays[date];
          const played = ws.some((w) => w.play || w.pulled);
          const counted = ws.some((w) => w.play && !w.misread);
          const quiet = !ws.some((w) => w.play || w.pulled || (w.g && (w.g.mid || w.g.rev)));
          const yours = you[r.game_id];
          const errModel = half.T === null || half.fair === null ? null : Math.abs(half.T - half.fair), errMkt = half.T === null || half.mkt === null ? null : Math.abs(half.T - half.mkt);
          const closer = errMkt === null ? 'no market line' : errModel === null ? 'no desk line' : errModel < errMkt ? 'model closer' : errModel > errMkt ? 'Kalshi closer' : 'tie';
          const flickers = [...(r.flickers || []), ...(r.flickers_q3 || [])].filter((f) => !f.pushed);
          return (
            <li key={r.game_id} className="recwrap">
              {head && (
                <h2 className="recday">
                  <span>{new Date(`${date}T12:00:00Z`).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' })}</span>
                  <span className="dayline">{count(graded[date] || 0)} graded, {day ? day.n : 0} play{day && day.n === 1 ? '' : 's'}{day && day.n ? <>, <b className={day.pnl >= 0 ? 'pos' : 'neg'}>{signed(day.pnl)}</b></> : null}{day && day.mis ? `, ${day.mis} misread${day.mis === 1 ? '' : 's'}` : ''}{day && day.pulled ? `, ${day.pulled} scratched` : ''}</span>
                </h2>
              )}
              <div className={`rec ${played ? 'played' : 'quiet'}${played && !counted ? ' aside' : ''}`}>
                <button className="rechead" onClick={() => setOpen(open === r.game_id ? null : r.game_id)} aria-expanded={open === r.game_id}>
                  <span className="game">{r.game}<small>{TAG[r.sport] || ''}</small></span>
                  <span className="recscore">{r.half ? `Half ${r.half}. ` : ''}Final {r.final}, {half.T} points.</span>
                  {ws.map((w) => <Calls key={w.id} w={w} />)}
                  {quiet && <span className="call none">No play. Fair {half.fair ?? 'n/a'}, Kalshi {half.mkt ?? 'n/a'}.</span>}
                </button>
                {open === r.game_id && (
                  <div className="recmore">
                    <p>Pregame o/u {Number(r.total)}{r.home_spread !== null && r.home_spread !== undefined ? `, home ${Number(r.home_spread) > 0 ? '+' : ''}${Number(r.home_spread)}` : ''}. Model fair {half.fair ?? 'n/a'}, Kalshi {half.mkt ?? 'n/a'}, final {half.T}: {closer}.</p>
                    {ws.map((w) => <More key={w.id} w={w} />)}
                    {r.sheet?.rebuilt && <p className="alt">Graded from the prices the push was priced at (sent before sheets were kept).</p>}
                    {yours !== undefined && <p className="alt">You on this total, after fees: <b className={yours >= 0 ? 'pos' : 'neg'}>{signed(yours)}</b>.</p>}
                    {flickers.length > 0 && (
                      <>
                        <p className="alt"><b className="chalk">Came and went</b> (cleared at some moment, not the push):</p>
                        {flickers.map((f, i) => (
                          <p key={`f${i}`} className={`alt flickline ${f.win ? 'win' : 'loss'}`}>
                            <b>{f.win ? (f.kind === 'single' ? 'would have won' : 'would have hit') : (f.kind === 'single' ? 'would have lost' : 'would have missed')}</b>{' '}
                            {f.kind === 'single' ? `${f.side === 'over' ? 'Over' : 'Under'} ${f.line} at ${f.price_c}c, ${f.contracts} shares` : f.kind === 'mid' ? `Middle O${f.a_line} at ${f.a_price}c + U${f.b_line} at ${f.b_price}c, ${f.pairs} pairs` : `Reverse U${f.a_line} at ${f.a_price}c + O${f.b_line} at ${f.b_price}c, ${f.pairs} pairs`}: {signed(f.pnl)}. Clear {f.secs >= 60 ? `${Math.round(f.secs / 60)} min` : f.n > 1 ? `${f.secs}s` : 'one look'}{f.n > 1 ? ` (${f.n} looks)` : ''}, best edge {f.best_edge_c}c, first {etTime(f.first)}.
                          </p>
                        ))}
                      </>
                    )}
                    {(auto.byGame[r.game_id] || []).length > 0 && (
                      <>
                        <p className="alt"><b className="chalk">Auto orders</b>:</p>
                        {auto.byGame[r.game_id].map((o) => (
                          <p key={o.client_order_id} className={`alt flickline ${['touched', 'filled', 'partial'].includes(o.status) ? (o.pnl === null || o.pnl === undefined ? '' : Number(o.pnl) >= 0 ? 'win' : 'loss') : ''}`}>
                            <b>{o.mode === 'live' ? 'LIVE ' : ''}{o.status}</b> {o.side === 'yes' ? 'Over' : 'Under'} {Number(o.strike)} at {o.price_c}c, {o.count} sh ({o.kind === 'rest' ? 'resting' : 'at the ask'}, {o.reason}{o.stage === 'q3' ? ', end of 3rd' : ''})
                            {o.touched_at ? `, reached ${o.touch_s !== null && o.touch_s !== undefined ? (o.touch_s < 60 ? `${o.touch_s}s` : `${Math.round(o.touch_s / 60)} min`) : ''} after the first look${['half', 'early3', 'q3end', 'early4'].includes(o.touch_phase) ? '' : ' (in play)'}` : ''}
                            {o.pnl !== null && o.pnl !== undefined ? `: ${signed(Number(o.pnl))}` : ''}
                          </p>
                        ))}
                      </>
                    )}
                    <Link className="link" href={`/desk/?g=${r.game_id}`}>Open the desk as it was</Link>
                  </div>
                )}
              </div>
            </li>
          );
        })}
      </ul>
      {ready && only === 'all' && every.key === sport && !every.done && everyRows.length > 0 && (
        <button className="morebtn" onClick={() => loadEvery(sport, everyRows.length)} disabled={every.busy}>{every.busy ? 'Loading' : left > 0 ? `Show ${Math.min(PAGE, left)} older` : 'Show older'}{!every.busy && left > PAGE ? ` (${count(left)} left)` : ''}</button>
      )}
    </main>
  );
}
