"""Alerts for plays only (Nick, Dec 12, 2026): "From now on I only want alerts for plays and not all updates."

Through the Dec 11 slate the desk had sent 3,351 halftime alerts: 62 PLAYs, 30 SCRATCHes and 3,259 UPDATEs (the
read that goes out when nothing clears). config.json now sets read_push to 'app' for every sport: a read is
recorded exactly as before (its row in the alerts table, the slot, the sheet the final grades), so the app's Alerts
list, the two pushes a game and the record's resting-middle what-if do not move, and nothing is sent to the phone.
What still reaches the phone from a break:
  a PLAY, always, at high priority;
  a read with something to do on a position you hold (a SELL verdict or a no-lose hedge), at high priority;
  a SCRATCH of a PLAY, or of a read that was pushed. A read that never reached the phone is scratched as
  quietly as it was made: the void is on record, and nobody is told to ignore a push they never got.
No network: the college basketball, NFL and NBA fixtures."""
import sys, os, csv, copy, json, shutil, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import watch, feeds, store, notify, engine

scratch = tempfile.mkdtemp()
watch.LOG_PATH = os.path.join(scratch, 'halftime_log.csv')
watch.RESULTS_PATH = os.path.join(scratch, 'results.csv')
pushes = []
notify.push = lambda title, body, priority='default', tags='football', url=None, url_title='Open market': (pushes.append((title, body, priority)) or ['test'])

# A stand-in alerts table with the real one's key, one row a game and slot: a claim inserts only where no row
# is, a write upserts. Everything else the watcher writes is kept by table.
alerts, captured = {}, {}


def fake_claim(table, row, on_conflict, strict=False):
    key = tuple(row[k] for k in on_conflict.split(','))
    if table == 'alerts':
        if key in alerts:
            return False
        alerts[key] = copy.deepcopy(row)
    return True


def fake_write(table, rows, on_conflict=None, ignore_duplicates=False):
    for r in rows:
        if table == 'alerts':
            alerts.setdefault((r['game_id'], r['slot']), {}).update(copy.deepcopy(r))
        else:
            captured.setdefault(table, []).append(copy.deepcopy(r))
    return True


def fake_read(table, params):
    if table == 'alerts':
        gid = str(params.get('game_id', '')).split('.', 1)[-1]
        return sorted((copy.deepcopy(r) for (g, _), r in alerts.items() if g == gid), key=lambda r: r['sent_at'])
    return []


store.enabled, store.claim, store.write, store.read = (lambda: True), fake_claim, fake_write, fake_read


def fresh():
    pushes.clear(); alerts.clear(); captured.clear()


# 1. the config: every sport's reads go to the app only, and no sport's PLAYs are silenced
cfg_file = watch.load_json(watch.CONFIG_PATH, {})
assert set(cfg_file['read_push']) == set(cfg_file['sports']) and all(v == 'app' for v in cfg_file['read_push'].values()), cfg_file['read_push']
assert not [v for v in (cfg_file.get('play_push') or {}).values() if v in ('min', 'app', 'off')], 'a PLAY always buzzes'
print("config: read_push is 'app' for every sport; a PLAY always goes out")

# 2. college basketball, one pass over the fixtures: Wofford at Tennessee (601) clears a play, Drexel at Virginia
#    (604) does not. The phone gets the PLAY and nothing else; the read is on record like any read.
FIX = os.path.join(ROOT, 'tests', 'fixtures_cbb')
cfg = dict(cfg_file, sports=['cbb'])
fresh()
d = watch.Desk(cfg, {}, FIX)
d.run_pass()
rec, rec4 = d.state['games']['601'], d.state['games']['604']
assert [(p[0], p[2]) for p in pushes] == [('PLAY: Terriers 30, Volunteers 41 (half, CBB)', 'high')], [(p[0], p[2]) for p in pushes]
assert d.pushed == ['PLAY: Terriers 30, Volunteers 41 (half, CBB)'], d.pushed
assert rec['slots'] == {'half': 'play'} and not rec['sheet'].get('quiet') and rec.get('counted_day'), 'the play is the play it always was'
assert rec4['slots'] == {'half': 'read'}, 'a read that is not pushed still takes its slot: what counts as the first look does not change'
sh4 = rec4['sheet']
assert sh4['kind'] == 'update' and sh4['quiet'] is True and sh4['lead'] == 'rest' and sh4['rest_mid'], sh4
row = alerts[('604', 'half')]
assert row['kind'] == 'update' and row['priority'] == 'app' and row['channels'] == watch.NOT_PUSHED, (row['kind'], row['priority'], row['channels'])
assert row['title'] == 'UPDATE: Dragons 24, Cavaliers 33 (half, CBB)' and 'REST A MIDDLE' in row['body'] and row['body'].rstrip().endswith('KXNCAAMBTOTAL-26NOV02DREXUVA'), row['body']
assert row['sheet']['quiet'] is True and row['sheet']['rest_mid'] == sh4['rest_mid'], 'the app reads the same sheet a pushed read carried'
play_row = alerts[('601', 'half')]
assert play_row['kind'] == 'play' and play_row['priority'] == 'high' and play_row['channels'] == 'test' and not play_row['sheet'].get('quiet')
# a second pass sends nothing and records nothing new: the slot is taken
n_alerts = len(alerts); d._events = {}; d.run_pass()
assert len(pushes) == 1 and len(alerts) == n_alerts
# the final grades the read's resting middle as the what-if, off the alerts row, as it does for a pushed read
g4 = copy.deepcopy([x for x in d.games('cbb') if x['id'] == '604'][0])
g4.update(state='post', status='STATUS_FINAL', period=2, clock='0:00', clock_s=0)
g4['away']['score'], g4['home']['score'] = 61, 70
g4['away']['linescores'], g4['home']['linescores'] = [24, 37], [33, 37]
d.settle(g4, rec4)
res = [r for r in csv.DictReader(open(watch.RESULTS_PATH)) if r['game'] == g4['short']]
assert len(res) == 1 and res[0]['final_total'] == '131' and res[0]['n_plays'] == '0' and res[0]['half'] == '24-33', res
assert res[0]['rest_mid'].startswith('over ') and res[0]['rest_mid_pnl'] not in ('', None) and res[0]['fair'] and res[0]['mkt'], res[0]
db_row = [r for r in captured.get('results', []) if r['game_id'] == '604']
assert db_row and db_row[0]['sheet']['kind'] == 'update' and db_row[0]['sheet']['rest_mid'], 'the results row carries the read sheet'
# the old settings still do what they did: min is a silent push
fresh()
dm = watch.Desk(dict(cfg, read_push={'cbb': 'min'}), {}, FIX); dm.run_pass()
readp = [p for p in pushes if 'Dragons' in p[0]]
assert len(readp) == 1 and readp[0][2] == 'min' and not dm.state['games']['604']['sheet'].get('quiet') and alerts[('604', 'half')]['channels'] == 'test', readp
print('reads: recorded for the app and the record, never pushed; the PLAY on the same pass buzzes; min is still a silent push')

# 3. the NFL fixture with the ladder at fair and the bid on a strike you hold run up past it: the read carries a
#    SELL verdict, and that one buzzes at high priority whatever the sport's read setting. With nothing held the
#    same read stays in the app.
FIXN = os.path.join(ROOT, 'tests', 'fixtures')
EV = 'KXNFLTOTAL-26OCT15BUFLAR'
fix = json.load(open(os.path.join(FIXN, 'kalshi_KXNFLTOTAL.json')))
hm = engine.HalfModel('nfl', 55.5, -3.5, 7, 13)
for mk in fix['events'][0]['markets']:
    k = mk['floor_strike']
    po = hm.p_over_2h(k - 20)
    yb, y = max(1, int(round(100 * po)) - 2), min(99, int(round(100 * po)) + 2)
    mk['yes_bid_dollars'], mk['yes_ask_dollars'], mk['no_bid_dollars'], mk['no_ask_dollars'] = f'{yb / 100:.4f}', f'{y / 100:.4f}', f'{(100 - y) / 100:.4f}', f'{(100 - yb) / 100:.4f}'
    if k == 45.5:
        mk['yes_bid_dollars'], mk['yes_ask_dollars'] = '0.6400', '0.6600'
flat = tempfile.mkdtemp()
for f in os.listdir(FIXN):
    shutil.copy(os.path.join(FIXN, f), flat)
json.dump(fix, open(os.path.join(flat, 'kalshi_KXNFLTOTAL.json'), 'w'))
cfgn = dict(cfg_file, sports=['nfl'], spots={})   # the spot lane off: this half is a read (tests/reverse.py)
assert cfgn['read_push']['nfl'] == 'app'
fresh()
dh = watch.Desk(cfgn, {}, flat)
dh.holdings = {EV: [dict(ticker=f'{EV}-46', event_ticker=EV, sport='nfl', side='yes', shares=60, paid_c=44.0, fee=1.05)]}
dh.run_pass()
assert len(pushes) == 1 and pushes[0][0].startswith('UPDATE: Bills 13, Rams 7 (half, NFL)') and pushes[0][2] == 'high' and 'Bid 64c: SELL for' in pushes[0][1], pushes
hrow = alerts[('401', 'half')]
assert hrow['priority'] == 'high' and hrow['channels'] == 'test' and not hrow['sheet'].get('quiet') and dh.state['games']['401']['slots'] == {'half': 'read'}
fresh()
dn = watch.Desk(cfgn, {}, flat)
dn.run_pass()
assert not pushes and dn.state['games']['401']['slots'] == {'half': 'read'} and dn.state['games']['401']['sheet']['quiet'] is True and alerts[('401', 'half')]['priority'] == 'app', pushes
print('held: a SELL verdict or a hedge on a position you hold still buzzes; the same read with nothing held stays in the app')

# 4. the scratch. Celtics at Pistons at the half with the home score one too high (62 for 61, quarters agreeing),
#    on a ladder where nothing clears: a read. ESPN corrects it while the game still shows halftime.
FIXB = os.path.join(ROOT, 'tests', 'fixtures_nba')


def nba_dir(home=None, repair=True):
    """The NBA fixtures, Detroit's score set when given. repair: the stale 236.5 strike put right (tests/nba.py),
    so nothing clears at the half and the push is a read; left as it is, the half clears a play (tests/scratch.py)."""
    out = tempfile.mkdtemp()
    for f in os.listdir(FIXB):
        src = json.load(open(os.path.join(FIXB, f)))
        if f == 'kalshi_KXNBATOTAL.json' and repair:
            for mk in src['events'][0]['markets']:
                if mk['floor_strike'] == 236.5:
                    mk['yes_bid_dollars'], mk['yes_ask_dollars'], mk['no_bid_dollars'], mk['no_ask_dollars'] = '0.3200', '0.3400', '0.6600', '0.6800'
        if f == 'espn_nba.json' and home:
            ev = next(e for e in src['events'] if e['id'] == '501')
            c = next(x for x in ev['competitions'][0]['competitors'] if x['homeAway'] == 'home')
            c['score'] = str(home[0]); c['linescores'] = [{'value': v} for v in home[1]]
        json.dump(src, open(os.path.join(out, f), 'w'))
    return out


def scratched(read_pri):
    """Price the wrong half as a read at this read setting, then let ESPN correct it. Returns (the record, the
    pushes of the first pass, the pushes of the correcting pass)."""
    cfgb = dict(cfg_file, sports=['nba'], read_push={'nba': read_pri})
    fresh()
    d1 = watch.Desk(cfgb, {}, nba_dir(home=(62, [30, 32])))
    d1.run_pass()
    r = d1.state['games']['501']
    assert r.get('half') == {'away': 58, 'home': 62} and r['slots'].get('half') == 'read', (r.get('half'), r.get('slots'))
    first = [p for p in pushes if 'Pistons' in p[0]]
    pushes.clear()
    d2 = watch.Desk(cfgb, d1.state, nba_dir())
    d2.run_pass()
    return d2.state['games']['501'], first, [p for p in pushes if 'Pistons' in p[0]]


rec5, first, after = scratched('app')
assert not first and not after, 'a read that never reached the phone is scratched without a push'
note = rec5['scratched'][0]
assert note['kind'] == 'read' and note['bad'] == {'away': 58, 'home': 62} and note['real'] == {'away': 58, 'home': 61}, note
assert not rec5.get('half') and not rec5.get('slots') and 'sheet' not in rec5, 'the break is re-armed all the same'
vrow = alerts[('501', 'half')]
assert vrow['title'] == 'SCRATCH: Celtics 58, Pistons 61 (half, NBA)' and vrow['kind'] == 'update' and vrow['priority'] == 'app' and vrow['channels'] == watch.NOT_PUSHED, vrow
assert vrow['sheet']['void'] == 'bad half score 58-62, real 58-61' and vrow['sheet']['quiet'] is True and vrow['sheet']['voided']['kind'] == 'update' and vrow['sheet']['voided']['quiet'] is True
assert 'priced a wrong score, 58-62' in vrow['body'] and 'not sent to your phone' in vrow['body'] and 'sell it back' not in vrow['body'], vrow['body']
gr = watch.grade_sheet(vrow['sheet'], 230)
assert gr['n_plays'] == 0 and gr['pnl'] == 0 and gr['detail'].startswith('void (bad half score'), gr
# a read that was pushed is scratched out loud, as before
rec6, first, after = scratched('default')
assert len(first) == 1 and first[0][0].startswith('UPDATE: Celtics 58, Pistons 62') and first[0][2] == 'default', first
assert len(after) == 1 and after[0][0] == 'SCRATCH: Celtics 58, Pistons 61 (half, NBA)' and after[0][2] == 'high' and 'sell it back' in after[0][1], after
assert alerts[('501', 'half')]['priority'] == 'high' and not alerts[('501', 'half')]['sheet'].get('quiet')
# and so is a PLAY, whatever the read setting: the wrong half of tests/scratch.py (71 for 61) clears a play
fresh()
cfgb = dict(cfg_file, sports=['nba'])
d7 = watch.Desk(cfgb, {}, nba_dir(home=(71, [30, 41]), repair=False))
d7.run_pass()
assert d7.state['games']['501']['slots'].get('half') == 'play' and [p for p in pushes if p[0].startswith('PLAY: Celtics 58, Pistons 71') and p[2] == 'high'], [(p[0], p[2]) for p in pushes]
pushes.clear()
d8 = watch.Desk(cfgb, d7.state, nba_dir(repair=False))
d8.run_pass()
sc = [p for p in pushes if p[0].startswith('SCRATCH')]
assert len(sc) == 1 and sc[0][2] == 'high' and "Don't buy anything from that push" in sc[0][1], pushes
assert alerts[('501', 'half')]['sheet']['voided']['kind'] == 'play' and alerts[('501', 'half')]['priority'] == 'high'
print("scratch: a quiet read's scratch is quiet and on record; a pushed read's scratch and a PLAY's scratch buzz at high priority")
print('plays_only: ok')
