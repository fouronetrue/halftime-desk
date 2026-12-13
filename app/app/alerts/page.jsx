'use client';
import { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { supabase } from '@/lib/supabase';
import { ago, etTime, gradeSheet, sheetFromSuggestion, kalshiUrl } from '@/lib/desk';
import { SPORTS as LEAGUES, pushesOf, everyRow } from '@/lib/record';

// Alerts: what the watcher called at each break, graded. Two lists.
//   All: the newest 120 alerts of any kind. Since Dec 12 only a PLAY is pushed to the phone (config.json read_push
//   'app'): an UPDATE is still recorded on its row in the alerts table, so it is listed here as it always was.
//   Plays only: every PLAY the watcher has ever pushed. (Until Nov 30 it was the PLAYs among the newest 120 pushes,
//   which on a college basketball night is a day or two: a play from last week was on no list here.) Each one is
//   matched to the record by lib/record.js pushesOf, so this list and the Record tab count the same plays the same
//   way: the push the final graded is in the record or with the misreads, a later PLAY push on the same game is
//   graded on its own sheet and counted in nothing, and a PLAY the desk scratched at the break is listed with what
//   it would have done. A scratched push leaves no PLAY row behind (the SCRATCH takes its row, one row a game and
//   slot), so those are read from the SCRATCH rows, whose sheet keeps what was voided.
// An UPDATE named no play, so it shows the final and nothing else.
const SPORTS = [['all', 'All sports'], ...LEAGUES];
const NAMES = { nfl: 'NFL', cfb: 'college football', nba: 'NBA', cbb: 'college basketball' };
const signed = (v) => `${v >= 0 ? '+' : '-'}$${Math.abs(v).toFixed(Math.abs(v) >= 100 ? 0 : 2)}`;
const bucks = (v) => { const n = Math.round(Math.abs(v)); return n === 0 ? '$0' : `${v > 0 ? '+' : '-'}$${n.toLocaleString('en-US')}`; };
const day = (iso) => new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', month: 'short', day: 'numeric' }).format(new Date(iso));
const md = (iso) => new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', month: 'short', day: 'numeric' }).format(new Date(iso));
// a push from the last day and a half reads as how long ago; an older one as its date
const stamp = (iso) => (Date.now() - new Date(iso).getTime() < 36 * 3600 * 1000 ? `${etTime(iso)}, ${ago(iso)}` : `${day(iso)}, ${etTime(iso)}`);
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

// The verdict on a push that named no play, or on one from the newest-120 list that the plays list has not matched yet.
function Grade({ a, g, final }) {
  if (!final) return <span className="grade">Not final yet</span>;
  if (a.kind !== 'play') return <span className="grade">Final {final.text}. No play named.</span>;
  if (!g) return <span className="grade">Final {final.text}. Could not grade this push.</span>;
  if (!g.play) return <span className="grade">Final {final.text}. Nothing to grade.</span>;
  return (
    <span className={`grade call ${g.play.win ? 'win' : 'loss'}`}>
      <b>{g.play.shadow ? 'SHADOW ' : ''}{g.play.label}</b> {signed(g.play.pnl)} on {g.play.what}. Final {final.text}.{g.play.shadow ? ' Graded only, nothing was bought.' : ''}
    </span>
  );
}

// The verdict on a PLAY push, by where it stands with the record. A filled chip is in the record; an outlined one is
// counted apart (a misread) or in nothing (a second push on a game, a play scratched at the break).
function PushGrade({ p }) {
  const fin = p.final ? ` Final ${p.final}.` : '';
  const tag = p.shadow ? 'SHADOW ' : '';
  if (p.standing === 'open') return <span className="grade">Not final yet</span>;
  if (p.standing === 'pulled') {
    return (
      <span className="grade call aside">
        <b>{tag}SCRATCHED</b> Pulled at the break ({p.why}). Not graded.{p.play ? ` It would have ${p.play.win ? 'won' : 'lost'} ${signed(p.play.pnl)} on ${p.play.what}.` : ''}{fin}
      </span>
    );
  }
  if (!p.play) {
    return <span className="grade">{p.standing === 'second' ? `A second PLAY push on this game, sent before sheets were kept. The record counts the first.${fin}` : `Could not grade this push.${fin}`}</span>;
  }
  if (p.standing === 'record') {
    return (
      <span className={`grade call ${p.play.win ? 'win' : 'loss'}`}>
        <b>{tag}{p.play.label}</b> {signed(p.play.pnl)} on {p.play.what}.{fin}{p.shadow ? ' Shadow week: pushed silent, no money on it. In the record.' : ''}
      </span>
    );
  }
  return (
    <span className={`grade call aside ${p.play.win ? 'win' : 'loss'}`}>
      <b>{tag}{p.play.label}</b> {signed(p.play.pnl)} on {p.play.what}.{fin}
      {p.standing === 'misread' ? ` Misread (fair ${p.fair}, Kalshi ${p.mkt}): priced off a wrong score, counted apart.` : ' Second push on this game: the record counts the first.'}
    </span>
  );
}

function Detail({ g, rebuilt }) {
  if (!g) return null;
  const backups = g.options.filter((o) => !o.play);
  return (
    <ul className="gradelist">
      {g.options.filter((o) => o.play).map((o, i) => (
        <li key={`p${i}`} className={o.win ? 'win' : 'loss'}><b>{o.win ? 'WIN' : 'LOSS'}</b> {o.kind === 'over' ? 'Over' : 'Under'} {Number(o.line)} at {o.price_c}c, {o.contracts} shares: {signed(o.pnl)}. The play.</li>
      ))}
      {backups.map((o, i) => (
        <li key={`b${i}`} className={`alt ${o.win ? 'win' : 'loss'}`}><b>{o.win ? 'would have won' : 'would have lost'}</b> {o.kind === 'over' ? 'Over' : 'Under'} {Number(o.line)} at {o.price_c}c: {signed(o.pnl)}. Backup, not a stack.</li>
      ))}
      {g.mid && (
        <li className={g.mid.hit ? 'win' : 'loss'}><b>{g.mid.hit ? 'HIT' : 'MISS'}</b> Middle O{Number(g.mid.a_line)} at {g.mid.a_price}c + U{Number(g.mid.b_line)} at {g.mid.b_price}c, {g.mid.pairs} pairs: {signed(g.mid.pnl)}.{g.lead === 'mid' ? ' The play.' : ' Alternative to the single, not on top of it.'}</li>
      )}
      {g.rev && (
        <li className={g.rev.hole ? 'loss' : 'win'}><b>{g.rev.hole ? 'HOLE' : 'WIN'}</b> Reverse middle U{Number(g.rev.a_line)} at {g.rev.a_price}c + O{Number(g.rev.b_line)} at {g.rev.b_price}c, {g.rev.pairs} pairs: {signed(g.rev.pnl)}.{g.lead === 'rev' ? ' The play.' : ' Alternative to the above, not on top of it.'}</li>
      )}
      {g.rest && (
        <li className="alt"><b>what-if</b> Resting middle O{Number(g.rest.a_line)} at {g.rest.a_price}c + U{Number(g.rest.b_line)} at {g.rest.b_price}c: {g.rest.hit ? 'final inside the window' : 'missed'}, {signed(g.rest.pnl)} if both sides had filled.</li>
      )}
      {rebuilt ? <li className="alt note">Graded from the prices this push was priced at; the push itself was sent before sheets were kept.</li> : null}
    </ul>
  );
}

export default function Alerts() {
  const [alerts, setAlerts] = useState(null);     // the newest 120 pushes of any kind
  const [finals, setFinals] = useState({});
  const [sugs, setSugs] = useState({});
  const [P, setP] = useState(null);               // every PLAY push: { alerts, rows, err }
  const [open, setOpen] = useState(null);
  const [only, setOnly] = useState('all');
  const [sport, setSport] = useState('all');

  useEffect(() => {
    (async () => {
      const { data } = await supabase.from('alerts').select('*').order('sent_at', { ascending: false }).limit(120);
      const list = data || [];
      setAlerts(list);
      const ids = [...new Set(list.map((a) => a.game_id))];
      if (!ids.length) return;
      const bare = list.filter((a) => !a.sheet).map((a) => a.game_id);
      const [{ data: gs }, { data: ss }] = await Promise.all([
        supabase.from('games').select('id,away_abbr,home_abbr,final_away,final_home').in('id', ids),
        bare.length ? supabase.from('suggestions').select('game_id,taken_at,total,home_spread,half_away,half_home,fair_line,market_line,singles,mids').in('game_id', bare) : Promise.resolve({ data: [] }),
      ]);
      const f = {};
      for (const g of gs || []) if (g.final_away !== null && g.final_away !== undefined) f[g.id] = { T: Number(g.final_away) + Number(g.final_home), text: `${g.away_abbr} ${g.final_away}, ${g.home_abbr} ${g.final_home}` };
      setFinals(f);
      const s = {};
      for (const x of ss || []) s[`${x.game_id}|${x.taken_at}`] = x;
      setSugs(s);
    })();
    // Every PLAY ever pushed, and the results rows that graded them (the same rows the Record tab reads). The SCRATCH
    // rows are a read of their own, so a failure there costs the scratched plays and nothing else.
    (async () => {
      try {
        const [plays, scratches, rows] = await Promise.all([
          everyRow((n) => supabase.from('alerts').select('*', n ? { count: 'exact' } : undefined).eq('kind', 'play').order('id')),
          everyRow((n) => supabase.from('alerts').select('*', n ? { count: 'exact' } : undefined).like('title', 'SCRATCH%').order('id')).catch(() => []),
          everyRow((n) => supabase.from('results').select('*', n ? { count: 'exact' } : undefined).or('n_plays.gt.0,q3_n_plays.gt.0').order('id')),
        ]);
        const pulled = scratches.filter((a) => a.sheet && a.sheet.void && a.sheet.voided && a.sheet.voided.kind === 'play');
        // a scratched play's game graded nothing, so its row is not among the rows with a play: read it for the final
        const have = new Set(rows.map((r) => r.game_id));
        const need = [...new Set(pulled.map((a) => a.game_id))].filter((id) => !have.has(id));
        const extra = need.length ? (await supabase.from('results').select('*').in('game_id', need)).data || [] : [];
        setP({ alerts: [...plays, ...pulled], rows: [...rows, ...extra], err: null });
        // a PLAY whose game has no graded row yet (tonight's, as a rule): its final from the games table, if it has one,
        // so the push is graded on its own sheet the moment the game ends and not only once the row lands
        const graded = new Set([...rows, ...extra].map((r) => r.game_id));
        const waiting = [...new Set(plays.map((x) => x.game_id))].filter((id) => !graded.has(id));
        if (waiting.length) {
          const { data: gs } = await supabase.from('games').select('id,away_abbr,home_abbr,final_away,final_home').in('id', waiting.slice(0, 100));
          const f = {};
          for (const g of gs || []) if (g.final_away !== null && g.final_away !== undefined) f[g.id] = { T: Number(g.final_away) + Number(g.final_home), text: `${g.away_abbr} ${g.final_away}, ${g.home_abbr} ${g.final_home}` };
          if (Object.keys(f).length) setFinals((old) => ({ ...old, ...f }));
        }
      } catch (e) {
        setP({ alerts: [], rows: [], err: e?.message || String(e) });
      }
    })();
  }, []);

  const pushes = useMemo(() => (P ? pushesOf(P.alerts, P.rows) : []), [P]);
  const byId = useMemo(() => Object.fromEntries(pushes.map((p) => [p.id, p])), [pushes]);

  if (alerts === null) return <main />;
  const inSport = (x) => sport === 'all' || x.sport === sport;
  const mine = pushes.filter(inSport);
  // the list: every PLAY push ever, or the newest 120 pushes (a PLAY among them reads the same in both lists)
  // (a push still waiting on its graded row, in a game the games table already has final, is graded on its own sheet)
  const settled = (p) => (p && p.standing === 'open' && finals[p.game_id] ? null : p);
  const items = only === 'plays'
    ? mine.map((p) => ({ key: `p${p.id}`, a: p.a, p: settled(p) }))
    : alerts.filter(inSport).map((a) => ({ key: `a${a.id}`, a, p: settled(byId[a.id] || null) }));
  const count = (s) => mine.filter((p) => p.standing === s).length;
  const rec = mine.filter((p) => p.standing === 'record');
  const won = rec.filter((p) => p.play.win).length, pnl = rec.reduce((s, p) => s + p.play.pnl, 0);
  const shadow = rec.filter((p) => p.shadow).length;
  const rest = [
    count('misread') ? `${plural(count('misread'), 'was a misread', 'were misreads')}` : null,
    count('second') ? `${plural(count('second'), 'was a second push on a game', 'were second pushes on a game')}` : null,
    count('pulled') ? `${plural(count('pulled'), 'was scratched at the break', 'were scratched at the break')}` : null,
    count('open') ? `${plural(count('open'), 'is not final yet', 'are not final yet')}` : null,
    count('ungraded') ? `${plural(count('ungraded'), 'could not be graded', 'could not be graded')}` : null,
  ].filter(Boolean);
  const oldest = mine.length ? mine[mine.length - 1].at : null;
  return (
    <main>
      <header className="top">
        <h1>Alerts</h1>
        <div className="seg" role="tablist" aria-label="Which pushes">
          {[['all', 'All'], ['plays', 'Plays only']].map(([k, l]) => <button key={k} role="tab" aria-selected={only === k} className={only === k ? 'on' : ''} onClick={() => setOnly(k)}>{l}</button>)}
        </div>
        <div>
          <div className="seg" role="tablist" aria-label="Sport">
            {SPORTS.map(([k, l]) => <button key={k} role="tab" aria-selected={sport === k} className={sport === k ? 'on' : ''} onClick={() => setSport(k)}>{l}</button>)}
          </div>
        </div>
        {only === 'all' && <p className="sub">The newest {alerts.length} alerts of any kind, newest first. Since Dec 12 only a PLAY goes to your phone: an UPDATE is listed here instead, unless it has a sell or a hedge on something you hold. Plays only has every PLAY ever pushed.</p>}
        {only === 'plays' && P && !P.err && mine.length > 0 && (
          <p className="sub">
            Every PLAY the watcher has pushed{sport === 'all' ? '' : ` in ${sport === 'nfl' || sport === 'nba' ? 'the ' : ''}${NAMES[sport]}`}, newest first: <b>{mine.length}</b> since {md(oldest)}.
            {' '}{rec.length ? <><b>{rec.length}</b> {rec.length === 1 ? 'is' : 'are'} in the record: <b className={Math.round(pnl) > 0 ? 'pos' : Math.round(pnl) < 0 ? 'neg' : ''}>{won}-{rec.length - won}, {bucks(pnl)}</b>{shadow ? ` (${rec.length - shadow} live, ${shadow} from the shadow week)` : ''}.</> : 'None is in the record yet.'}
            {rest.length ? ` ${rest.join(', ').replace(/^./, (c) => c.toUpperCase())}.` : ''}
          </p>
        )}
        {only === 'plays' && !P && <p className="sub">Reading every PLAY push.</p>}
        {only === 'plays' && P && P.err && <p className="sub err">Could not read the PLAY pushes: {P.err}</p>}
      </header>
      {only === 'all' && alerts.length === 0 && <p className="empty">No pushes yet. The first one goes out at the next half where the watcher finds a Kalshi total.</p>}
      {only === 'all' && alerts.length > 0 && items.length === 0 && <p className="empty">None of the newest {alerts.length} pushes is from {sport === 'nfl' || sport === 'nba' ? 'the ' : ''}{NAMES[sport]}.</p>}
      {only === 'plays' && P && !P.err && mine.length === 0 && <p className="empty">No PLAY has been pushed{sport === 'all' ? '' : ` in ${sport === 'nfl' || sport === 'nba' ? 'the ' : ''}${NAMES[sport]}`} yet.</p>}
      <ul className="feed">
        {items.map(({ key, a, p }) => {
          // a PLAY push the plays list has matched reads from that match; anything else is graded on its own sheet
          const final = finals[a.game_id];
          const sheet = p ? p.sheet : a.sheet || sheetFromSuggestion(sugs[`${a.game_id}|${a.suggestion_at}`]);
          const T = p ? p.T : final ? final.T : null;
          const g = sheet && T !== null && T !== undefined ? gradeSheet(sheet, T) : null;
          const counted = p && p.standing === 'record' && p.play;
          const isPlay = p ? true : a.kind === 'play';
          const cls = counted ? (p.play.win ? 'won' : 'lost') : !p && g?.play ? (g.play.win ? 'won' : 'lost') : '';
          return (
            <li key={key} className={`alert ${isPlay ? 'play' : 'update'} ${cls}`}>
              <button onClick={() => setOpen(open === key ? null : key)} aria-expanded={open === key}>
                <span className="kind">{isPlay ? 'PLAY' : 'UPDATE'}</span>
                <span className="title">{String(p ? p.title : a.title).replace(/^(PLAY|UPDATE):\s*/, '')}</span>
                <span className="when">{stamp(p ? p.at : a.sent_at)}</span>
                {p ? <PushGrade p={p} /> : <Grade a={a} g={g} final={final} />}
              </button>
              {open === key && (
                <>
                  <Detail g={g} rebuilt={Boolean(g && (sheet?.rebuilt || (!p && !a.sheet)))} />
                  <pre>{a.body}</pre>
                  <div className="actions">
                    {kalshiUrl(a.event_ticker) && !(p ? p.final : final) && <a className="act primary" href={kalshiUrl(a.event_ticker)} target="_blank" rel="noopener">Open on Kalshi</a>}
                    <Link className="act" href={`/desk/?g=${a.game_id}`}>Open the desk</Link>
                  </div>
                </>
              )}
            </li>
          );
        })}
      </ul>
    </main>
  );
}
