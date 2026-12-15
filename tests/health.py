"""The desk cannot go dark without saying so (Dec 14, 2026), no network.

From 9:52 PM ET on Dec 12 the Railway worker's heartbeat kept ticking while the desk wrote nothing: no game row,
no priced half, no alert for two days (13 NFL games, 36 college basketball and 6 NBA on Dec 13 alone), and the app
said Watching throughout. These checks pin what closes that:

1. One game that raises is stepped over: every other game in the pass is still read, priced, pushed and mirrored,
   and the fault is on record with the game and the line of code.
2. A scoreboard that does not answer costs that sport only, and is on record for the worker's alarm.
3. A closing step that raises (the prune) does not cost the games mirror.
4. The games mirror: a watcher that never read a half sends no half columns and no empty ticker (the backup's
   nulls wiped the worker's half scores), a rejected batch is sent row by row, and a failed row is tried again in
   30 seconds, not in ten minutes.
5. The worker's alarm (worker.Health): DESK DOWN after three failed passes and two minutes, with the error and
   where it was raised and no key in it; a reminder an hour on; DESK BACK when a pass gets through; a scoreboard
   missing ten minutes; a stepped-over game once per fault, capped; and the note the app reads.
6. Today's board by date: while ESPN's undated basketball board is still on yesterday, today's games are asked
   for by name, so a 10 or 11 AM tip is seen and lined before it starts (21 college games were not, Nov 3 to
   Dec 11). No extra call once the undated board shows today.
7. ESPN's second host is tried when the first does not answer, and believed only when it returns a scoreboard.
8. The backup's check on the worker: a stale or failing heartbeat is a push, once, and the line it prints."""
import sys, os, copy, json, tempfile, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import watch, store, notify, feeds, worker

FIX = os.path.join(ROOT, 'tests', 'fixtures')
FIX_CBB = os.path.join(ROOT, 'tests', 'fixtures_cbb')
scratch = tempfile.mkdtemp()
watch.LOG_PATH = os.path.join(scratch, 'halftime_log.csv')
watch.RESULTS_PATH = os.path.join(scratch, 'results.csv')
cfg_file = watch.load_json(watch.CONFIG_PATH, {})
pushes = []
notify.push = lambda title, body, priority='default', tags='football', url=None: (pushes.append((title, body, priority)) or ['test'])

# a fake Supabase that takes every write, and can be told to turn some down
db = {}           # table -> list of rows written
reject = []       # callables (table, rows) -> HTTP status to fail with, or None to take the write
def fake_write(table, rows, on_conflict=None, ignore_duplicates=False):
    for rule in reject:
        status = rule(table, rows)
        if status is not None:
            store.last_error = dict(table=table, status=status or None, text='test')
            return False
    db.setdefault(table, []).append(copy.deepcopy(rows))
    return True
store.enabled, store.write, store.read, store.claim = (lambda: True), fake_write, (lambda table, params: []), (lambda table, row, on_conflict: True)

def games_written():
    return {r['id']: r for rows in db.get('games', []) for r in rows}

def fresh(sports, fixtures, **over):
    db.clear(); reject.clear(); pushes.clear()
    return watch.Desk(dict(cfg_file, sports=sports, **over), {}, fixtures)


# ---- 1. one game that raises is stepped over ----
d = fresh(['cbb'], FIX_CBB)
real_eval = watch.Desk.evaluate
def bad_eval(self, g, rec):
    if g['id'] == '601':
        raise KeyError('boom')
    return real_eval(self, g, rec)
watch.Desk.evaluate = bad_eval
try:
    active = d.run_pass()
finally:
    watch.Desk.evaluate = real_eval
assert active, 'a break was on: the pass must still say so when the game at the break raised'
assert len(d.errors) == 1, d.errors
err = d.errors[0]
assert err['game'] == 'WOF @ TENN' and err['game_id'] == '601' and err['sport'] == 'cbb' and err['error'].startswith('KeyError') and err['at'].startswith('watch.py:') and err['at'].endswith(' one_game'), err
assert set(games_written()) == {'601', '602', '603', '604'}, f'the games mirror lost rows: {sorted(games_written())}'
assert d.state['games']['604'].get('half'), 'the other game at the half was not read'
assert (d.state['games']['602'].get('pre') or {}).get('total'), 'the upcoming game was not lined'
assert d.phases == {'half': 2, 'pre': 1, 'live': 1}, d.phases
assert db.get('suggestions'), 'the other game at the half was not priced'
print('isolation: one game raised, the other three were read, priced and mirrored, and the fault is on record')

# the same game raising pass after pass is stepped over each time and its traceback is printed once
n_faults = len(d._faults)
watch.Desk.evaluate = bad_eval
try:
    d.run_pass()
finally:
    watch.Desk.evaluate = real_eval
assert len(d.errors) == 1 and len(d._faults) == n_faults == 1
# and once it stops raising it is read like any other
d.run_pass()
assert not d.errors and d.state['games']['601'].get('half'), 'the game did not recover'
print('isolation: a game that keeps raising is tried again each pass and read once it stops')

# ---- 2. a scoreboard that does not answer costs that sport only ----
d = fresh(['nfl', 'cfb'], FIX)
real_games = watch.Desk.games
def no_nfl(self, sport):
    if sport == 'nfl':
        raise RuntimeError('GET https://site.api.espn.com/x?apiKey=SECRET failed: HTTP 503')
    return real_games(self, sport)
watch.Desk.games = no_nfl
try:
    d.run_pass()
finally:
    watch.Desk.games = real_games
assert d.feeds['nfl']['ok'] is False and 'SECRET' not in d.feeds['nfl']['err'] and d.feeds['cfb'] == dict(ok=True, n=1), d.feeds
assert set(games_written()) == {'501'} and not d.errors
print('feeds: a sport ESPN does not answer for is skipped and on record, the others are read')

# ---- 3. a closing step that raises does not cost the mirror ----
d = fresh(['nfl', 'cfb'], FIX)
d.prune = lambda: (_ for _ in ()).throw(TypeError('bad last_seen'))
d.run_pass()
assert [e['where'] for e in d.errors] == ['the prune'] and set(games_written()) == {'401', '402', '501'}, (d.errors, sorted(games_written()))
print('closing steps: a failed prune is on record and the games mirror still ran')

# ---- 4. the games mirror ----
# a watcher that read the half sends it; one that never did sends no half columns at all, and no empty ticker
d = fresh(['nfl', 'cfb'], FIX)
d.run_pass()
rows = games_written()
assert rows['401']['half_away'] == 13 and rows['401']['half_at'] and rows['401']['kalshi_total_event'], rows['401']
assert not any(k in rows['402'] for k in ('half_away', 'half_home', 'half_at')), sorted(rows['402'])
g401 = next(g for g in d.games('nfl') if g['id'] == '401')
final = dict(g401, state='post', status='STATUS_FINAL')
late = watch.Desk(dict(cfg_file, sports=['nfl']), {}, FIX)   # the backup, first seeing the game after it is final
row = late.game_row(final, dict(sport='nfl', name='x', first_seen='t', phase='post'))
assert not any(k in row for k in ('half_away', 'half_home', 'half_at', 'kalshi_total_event', 'pre_total')), sorted(row)
assert row['final_away'] == g401['away']['score'] and row['phase'] == 'post'
# a read this watcher scratched is sent as empty: it knows the score it had was wrong
row = late.game_row(final, dict(sport='nfl', name='x', first_seen='t', phase='half', scratched=[dict(at='t')]))
assert row['half_away'] is None and 'half_at' in row
print('games mirror: the half columns and the ticker go out only from a watcher that has them')

# a batch Supabase turns down is sent row by row: the bad row is lost, the rest land
d = fresh(['cbb'], FIX_CBB)
reject.append(lambda table, rows: 400 if table == 'games' and any(r['id'] == '603' for r in rows) else None)
d.run_pass()
assert set(games_written()) == {'601', '602', '604'}, sorted(games_written())
# the row that did not go is tried again 30 seconds on (not ten minutes), the rows that went are not resent
db.clear(); reject.clear()
real_time = watch.time.time
try:
    t0 = real_time()
    watch.time.time = lambda: t0 + 10
    d.db_games([(g, d.state['games'][g['id']]) for g in d.games('cbb')])
    assert not games_written(), 'rows were resent inside 30 seconds'
    watch.time.time = lambda: t0 + 45
    d.db_games([(g, d.state['games'][g['id']]) for g in d.games('cbb')])
    assert set(games_written()) == {'603'}, sorted(games_written())
finally:
    watch.time.time = real_time
# a network failure (no status) is not split into single rows: every one would fail the same slow way
d = fresh(['cbb'], FIX_CBB)
calls = []
reject.append(lambda table, rows: (calls.append(len(rows)) or 0) if table == 'games' else None)
d.run_pass()
assert calls and all(n > 1 or len(calls) <= 4 for n in calls) and sum(1 for n in calls if n == 1) <= 2, calls
print('games mirror: a rejected batch goes row by row, a failed row is retried in 30 s, a dead network is not hammered')

# ---- 5. the worker's alarm ----
class FakeDesk:
    def __init__(self):
        self.cfg, self.feeds, self.errors = dict(sports=['nfl', 'cfb', 'nba', 'cbb']), {}, []
def boom():
    try:
        d0 = watch.Desk(dict(cfg_file, sports=['nfl']), {}, FIX)
        d0.games = lambda sport: (_ for _ in ()).throw(ValueError('GET https://api.the-odds-api.com/v4/odds?apiKey=SECRETKEY&x=1 failed'))
        d0.games('nfl')
    except Exception as e:
        return e
exc = boom()
text = worker.describe(exc)
assert text.startswith('ValueError: ') and 'SECRETKEY' not in text and 'health.py' in text, text
h, fd = worker.Health(), FakeDesk()
t = 1_800_000_000.0
assert h.after_pass(fd, None, now=t) == [] and h.note(t) == '' and h.ok_at == t
assert h.after_pass(fd, exc, now=t + 60) == [] and h.note(t + 60).startswith('DOWN since ')
assert h.after_pass(fd, exc, now=t + 120) == [], 'two failed passes are not an outage yet'
out = h.after_pass(fd, exc, now=t + 180)
assert len(out) == 1 and out[0][0] == 'DESK DOWN: the watcher is failing' and out[0][2] == 'high', out
assert 'ValueError' in out[0][1] and 'health.py' in out[0][1] and 'SECRETKEY' not in out[0][1] and '3 in a row' in out[0][1], out[0][1]
note = h.note(t + 180)
assert note.startswith('DOWN since ') and '3 passes failed: ValueError' in note and note.endswith(' | ') and 'SECRETKEY' not in note, note
for k in range(4, 40):   # it stays down: nothing more for an hour
    assert h.after_pass(fd, exc, now=t + 60 * k) == [], f'a second DOWN push {k} minutes in'
again = h.after_pass(fd, exc, now=t + 180 + 3600)
assert len(again) == 1 and again[0][0] == 'DESK DOWN (still): the watcher is failing', again
back = h.after_pass(fd, None, now=t + 4000)
assert len(back) == 1 and back[0][0].startswith('DESK BACK') and h.note(t + 4000) == '' and h.fails == 0, back
assert h.after_pass(fd, None, now=t + 4060) == []
# three fast failures inside two minutes (5-second passes) are not an outage; two minutes of them are
h = worker.Health()
assert [h.after_pass(fd, exc, now=t + 5 * k) for k in range(1, 20)] == [[]] * 19
assert len(h.after_pass(fd, exc, now=t + 5 + 120)) == 1
print('alarm: DESK DOWN after three failed passes and two minutes, once an hour while it lasts, DESK BACK after')

# a scoreboard missing for ten minutes, and its return
h, fd = worker.Health(), FakeDesk()
fd.feeds = dict(nfl=dict(ok=True, n=3), cfb=dict(ok=True, n=0), nba=dict(ok=False, err='HTTP 503'), cbb=dict(ok=False, err='HTTP 503'))
assert h.after_pass(fd, None, now=t) == [] and h.note(t).startswith('WARN no CBB, NBA scoreboard since ')
assert h.after_pass(fd, None, now=t + 300) == []
out = h.after_pass(fd, None, now=t + 600)
assert len(out) == 1 and out[0][0] == 'DESK: no NBA, CBB scoreboard' and out[0][2] == 'high' and 'HTTP 503' in out[0][1], out
assert h.after_pass(fd, None, now=t + 900) == [], 'the missing scoreboard was pushed twice'
fd.feeds['nba'] = dict(ok=True, n=8)
out = h.after_pass(fd, None, now=t + 960)
assert len(out) == 1 and out[0][0] == 'DESK: NBA scoreboard is back' and h.note(t + 960).startswith('WARN no CBB scoreboard'), out
fd.feeds['cbb'] = dict(ok=True, n=40)
assert h.after_pass(fd, None, now=t + 1020)[0][0] == 'DESK: CBB scoreboard is back' and h.note(t + 1020) == ''
print('alarm: a scoreboard missing ten minutes is one push, and one when it is back')

# a stepped-over game: one push per distinct fault, capped, and in the note while it lasts
h, fd = worker.Health(), FakeDesk()
fault = dict(sport='cbb', game='WOF @ TENN', game_id='601', where='the game', error="KeyError: 'boom'", at='watch.py:1 evaluate')
fd.errors = [fault]
out = h.after_pass(fd, None, now=t)
assert len(out) == 1 and out[0][0] == 'DESK: stepped over 1 game on an error' and 'WOF @ TENN' in out[0][1] and out[0][2] == 'default', out
assert h.after_pass(fd, None, now=t + 5) == [] and h.note(t + 5).startswith('WARN 1 stepped over on an error, first WOF @ TENN')
fd.errors = [dict(fault, game_id=str(i), game=f'G{i}') for i in range(20)]
out = h.after_pass(fd, None, now=t + 10)
assert len(out) == 1 and len(h.fault_said) == worker.FAULT_PUSHES, (out, len(h.fault_said))
assert h.after_pass(fd, None, now=t + 15) == [], 'more than the day\'s cap of fault pushes'
fd.errors = []
assert h.after_pass(fd, None, now=t + 20) == [] and h.note(t + 20) == ''
print('alarm: a stepped-over game is pushed once per fault, at most six a day, and shows in the note')

# ---- 6. today's board by date ----
def game(gid, start, state='pre'):
    when = dt.datetime.fromisoformat(start)
    return dict(id=gid, sport='cbb', state=state, start_utc=when.isoformat(), date_et=when.astimezone(feeds.ET).strftime('%Y-%m-%d'))
now_utc = dt.datetime(2026, 12, 14, 14, 30, tzinfo=dt.timezone.utc)   # 9:30 AM ET on Dec 14
real_now, real_board, real_dated = feeds.clock_now, feeds.espn_board, feeds.espn_games
feeds.clock_now = lambda: now_utc
yesterday = [game('y1', '2026-12-13T23:00:00+00:00', 'post'), game('y2', '2026-12-14T01:00:00+00:00', 'post')]
today = [game('t1', '2026-12-14T15:00:00+00:00'), game('t2', '2026-12-15T00:00:00+00:00'), game('y2', '2026-12-14T01:00:00+00:00', 'post')]
asked = []
feeds.espn_board = lambda sport, date=None: (list(yesterday), '2026-12-13')
feeds.espn_games = lambda sport, date=None: (asked.append(date) or list(today))
try:
    d = watch.Desk(dict(cfg_file, sports=['cbb']), {})
    got = d.games('cbb')
    assert asked == ['20261214'] and [g['id'] for g in got] == ['y1', 'y2', 't1', 't2'], (asked, [g['id'] for g in got])
    d.games('cbb')
    assert asked == ['20261214'], 'today\'s board was asked for again inside the minute with no game near its tip'
    feeds.clock_now = lambda: now_utc + dt.timedelta(minutes=22)        # 9:52: t1 tips at 10:00, inside ten minutes
    d.games('cbb'); d.games('cbb')
    assert asked == ['20261214'] * 3, f'a game near its tip must be read on every pass: {asked}'
    # a failed read keeps the last good list; the undated board stands either way
    feeds.espn_games = lambda sport, date=None: (_ for _ in ()).throw(RuntimeError('down'))
    assert [g['id'] for g in d.games('cbb')] == ['y1', 'y2', 't1', 't2']
    # once the undated board is on today, nothing is asked for by date
    asked.clear()
    feeds.espn_games = lambda sport, date=None: (asked.append(date) or list(today))
    feeds.espn_board = lambda sport, date=None: (list(today), '2026-12-14')
    assert [g['id'] for g in d.games('cbb')] == ['t1', 't2', 'y2'] and not asked and 'cbb' not in d._today
    # a weekly board (the NFL) is never asked for by date
    feeds.espn_board = lambda sport, date=None: (list(yesterday), '2026-12-13')
    assert [g['id'] for g in d.games('nfl')] == ['y1', 'y2'] and not asked
finally:
    feeds.clock_now, feeds.espn_board, feeds.espn_games = real_now, real_board, real_dated
assert feeds.board_day(yesterday) == '2026-12-13' and feeds.board_day([]) is None
# the new day's board is not asked for while the night before is still on: the slate turns over at 5 AM ET
assert feeds.slate_day(dt.datetime(2026, 12, 15, 4, 30, tzinfo=dt.timezone.utc)) == '2026-12-14'    # 11:30 PM ET
assert feeds.slate_day(dt.datetime(2026, 12, 15, 9, 59, tzinfo=dt.timezone.utc)) == '2026-12-14'    # 4:59 AM ET
assert feeds.slate_day(dt.datetime(2026, 12, 15, 10, 0, tzinfo=dt.timezone.utc)) == '2026-12-15'    # 5:00 AM ET
print("slate: today's basketball board is asked for by date until ESPN's undated one shows it")

# ---- 7. ESPN's second host ----
real_get = feeds.get_json
calls = []
def get_first_down(url, params=None, tries=3, timeout=20):
    calls.append((url, params, tries))
    if feeds.ESPN_HOST in url:
        raise RuntimeError(f'GET {url} failed: HTTP 403')
    return dict(events=[], day=dict(date='2026-12-14'))
feeds.get_json = get_first_down
try:
    games, day = feeds.espn_board('nba')
    assert games == [] and day == '2026-12-14' and len(calls) == 2 and feeds.ESPN_ALT_HOST in calls[1][0] and calls[1][2] == 1, calls
    assert feeds.espn_data('cbb', '20261214') and calls[-1][1] == {'dates': '20261214'} and 'groups=50' in calls[-1][0]
    feeds.get_json = lambda url, params=None, tries=3, timeout=20: (_ for _ in ()).throw(RuntimeError('first host down')) if feeds.ESPN_HOST in url else dict(message='not a scoreboard')
    try:
        feeds.espn_games('nba')
        raise AssertionError('an answer with no events list was believed')
    except RuntimeError as e:
        assert str(e) == 'first host down'
finally:
    feeds.get_json = real_get
assert 'SECRET' not in feeds.scrub("Max retries exceeded with url: /v4/sports/x/odds?apiKey=SECRET&markets=totals") and 'SECRET' not in feeds.scrub('GET https://h/p?token=SECRET failed')
assert feeds.scrub_lines('a\n  b?x') == 'a\n  b?x'
print("feeds: ESPN's second host is read when the first does not answer, and only a real scoreboard is believed")

# ---- 8. the backup's check on the worker ----
beat = {}
store.read = lambda table, params: [dict(beat)] if table == 'desk_state' and beat else []
pushes.clear()
t = 1_800_000_000.0
iso = lambda s: dt.datetime.fromtimestamp(s, dt.timezone.utc).isoformat()
state = {}
assert watch.worker_check(state, now=t) == 'worker: the heartbeat row could not be read' and not pushes and not state
beat.update(last_beat=iso(t - 40), note='55 games: live 3, pre 52; next pass 60s')
line = watch.worker_check(state, now=t)
assert line == 'worker: last heartbeat 40s ago; 55 games: live 3, pre 52; next pass 60s' and not pushes and not state.get('watchdog'), line
beat.update(last_beat=iso(t - 30), note="DOWN since Sat 9:52 PM ET, 14 passes failed: KeyError: 'x' (watch.py:9 one_game) | 0 games: ; next pass 60s")
watch.worker_check(state, now=t)
assert len(pushes) == 1 and pushes[0][0] == 'DESK DOWN: the worker is not reading games' and pushes[0][2] == 'high' and "KeyError: 'x'" in pushes[0][1], pushes
beat.update(last_beat=iso(t + 1770))
watch.worker_check(state, now=t + 1800)
assert len(pushes) == 1, 'the backup said it twice inside two hours'
beat.update(last_beat=iso(t + 7270))
watch.worker_check(state, now=t + 7300)
assert len(pushes) == 2
beat.update(last_beat=iso(t + 7300), note='12 games: live 12; next pass 60s')
watch.worker_check(state, now=t + 7400)
assert len(pushes) == 2 and state['watchdog'] == {}, 'a failing worker says DESK BACK itself'
beat.update(last_beat=iso(t + 7400 - 3 * 3600))
watch.worker_check(state, now=t + 7400)
assert len(pushes) == 3 and '180 minutes ago' in pushes[2][1] and state['watchdog']['sig'] == 'quiet', pushes[2]
beat.update(last_beat=iso(t + 7500))
watch.worker_check(state, now=t + 7520)
assert len(pushes) == 4 and pushes[3][0].startswith('DESK BACK') and state['watchdog'] == {}
print('backup: a quiet or failing worker is one push from the backup, and one when a quiet worker is back')

# ---- 9. the worker's loop, end to end: four failing passes, then one that gets through ----
import held, signal, time as _time
class Clock:
    t = 1_800_000_000.0
real = dict(time=_time.time, sleep=_time.sleep, run_pass=watch.Desk.run_pass, fee_check=watch.Desk.fee_check, boot=worker.boot_checks,
            load=worker.load_state, check=held.check, holdings=held.holdings, summary=held.summary, signal=signal.signal)
passes = []
def fake_pass(self):
    passes.append(Clock.t)
    self.phases, self.next_kick, self.feeds, self.errors = {}, None, {}, []
    if len(passes) <= 4:
        raise KeyError('half')            # what a pass that dies on a bad record looks like
    self.phases = {'live': 2, 'pre': 5}
    if len(passes) >= 6:
        worker._stop = True
notes = []
def loop_write(table, rows, on_conflict=None, ignore_duplicates=False):
    notes.extend(r['note'] for r in rows if table == 'desk_state' and r.get('id') == 'worker')
    return True
pushes.clear()
_time.time, _time.sleep = (lambda: Clock.t), (lambda s: setattr(Clock, 't', Clock.t + s))
watch.Desk.run_pass, watch.Desk.fee_check = fake_pass, (lambda self: [])
worker.boot_checks, worker.load_state = (lambda: None), (lambda: {})
held.check, held.holdings, held.summary = (lambda desk: []), (lambda: []), (lambda desk: {})
signal.signal = lambda *a: None
store.write, store.read = loop_write, (lambda table, params: [])
try:
    worker._stop = False
    worker.main()
finally:
    _time.time, _time.sleep = real['time'], real['sleep']
    watch.Desk.run_pass, watch.Desk.fee_check = real['run_pass'], real['fee_check']
    worker.boot_checks, worker.load_state = real['boot'], real['load']
    held.check, held.holdings, held.summary = real['check'], real['holdings'], real['summary']
    signal.signal = real['signal']
    worker._stop = False
gaps = [round(b - a) for a, b in zip(passes, passes[1:])]
assert len(passes) == 6 and gaps[:4] == [60, 60, 60, 60], f'a failed pass must be tried again within the minute: {gaps}'
titles = [p[0] for p in pushes]
assert titles == ['DESK DOWN: the watcher is failing', 'DESK BACK: the watcher is reading games again'], titles
assert "KeyError: 'half'" in pushes[0][1] and '(worker.py:' in pushes[0][1] and '3 in a row' in pushes[0][1], pushes[0][1]
assert notes[0].startswith('DOWN since ') and "1 passes failed: KeyError: 'half'" in notes[0] and notes[0].endswith('0 games: ; next pass 60s'), notes[0]
assert notes[3].startswith('DOWN since ') and '4 passes failed' in notes[3]
assert notes[4] == '7 games: live 2, pre 5; next pass 60s', notes[4]
print('loop: failing passes retry each minute, say DOWN in the heartbeat and on the phone, and BACK when one gets through')

# ---- 11. a pregame line last read more than a day before the start is not the line the game started at ----
store.write, store.read, store.claim = fake_write, (lambda table, params: []), (lambda table, row, on_conflict: True)
old = dict(total=52.5, home_spread=-1.5, source='odds:pinnacle', at='2026-10-14T01:50:00+00:00')   # 46 hours before the 00:15Z start
g = dict(start_utc='2026-10-16T00:15:00+00:00')
probe = watch.Desk(dict(cfg_file, sports=['nfl']), {}, FIX)
assert probe.pre_stale(g, old) == 'the pregame line on record was last read 46 hours before the start'
assert probe.pre_stale(g, dict(old, at='2026-10-15T01:15:00+00:00')) is None        # 23 hours: a line ESPN stopped listing still prices
assert probe.pre_stale(g, dict(old, at='2026-10-16T00:20:00+00:00')) is None        # read at the kick, as every working night
assert probe.pre_stale(g, dict(total=52.5)) is None and probe.pre_stale(dict(start_utc=None), old) is None
# the worker comes back holding Saturday's number for a Monday game; the games table has the line the other watcher
# read on game day (tests/fixtures/supabase_games.json: 35 minutes before the start), so that one prices the half
d = fresh(['nfl'], FIX)
d.state['games']['401'] = dict(sport='nfl', name='x', date='2026-10-15', first_seen='t', pre=dict(old))
d.run_pass()
rec = d.state['games']['401']
assert rec['pre']['total'] == 55.5 and rec['pre'].get('restored') and rec.get('half_at') and db.get('suggestions'), rec.get('pre')
# and when the table is no fresher, the game is not priced at all: no read, no play, nothing for the record
d = fresh(['nfl'], FIX)
d.state['games']['401'] = dict(sport='nfl', name='x', date='2026-10-15', first_seen='t', pre=dict(old))
d.db_pregame = lambda ids: {'401': dict(id='401', pre_total=52.5, pre_home_spread=-1.5, pre_source='espn', pre_at=old['at'])}
d.run_pass()
rec = d.state['games']['401']
assert rec['pre'] == old and rec.get('noted_stale_line') and not rec.get('half_at') and not rec.get('slots') and not db.get('suggestions') and not pushes, rec
assert not d.errors
print('stale line: a line last read over a day before the start prices nothing; the other watcher\'s game-day line does')

# ---- 10. the app's status line reads the same note (app/lib/desk.js watcherState); needs node, like the record check ----
import shutil, subprocess
page = open(os.path.join(ROOT, 'app', 'app', 'page.jsx'), encoding='utf-8').read()
assert 'watcherState(beat)' in page and 'The watcher is not reading games right now' in page, 'Today no longer reads the watcher state'
if not shutil.which('node'):
    print('health: node not found, the app half is skipped')
else:
    lib = os.path.join(ROOT, 'app', 'lib', 'desk.js').replace('\\', '/')
    script = """
import { watcherState } from '%s';
const now = Date.parse('2026-12-14T21:02:00Z');
const at = (s) => new Date(now - s * 1000).toISOString();
console.log(JSON.stringify([
  watcherState(null, now),
  watcherState({ last_beat: at(40), note: '55 games: live 3, pre 52; next pass 60s' }, now),
  watcherState({ last_beat: at(120), note: "DOWN since Sat 9:52 PM ET, 14 passes failed: KeyError: 'x' (watch.py:9 one_game) | 0 games: ; next pass 60s" }, now),
  watcherState({ last_beat: at(30), note: 'WARN no CBB scoreboard since Mon 3:50 PM ET | 9 games: pre 9; next pass 60s' }, now),
  watcherState({ last_beat: at(3 * 3600), note: 'DOWN since x | 0 games' }, now),
]));
""" % lib
    tmp = tempfile.mkdtemp()
    open(os.path.join(tmp, 'state_check.mjs'), 'w').write(script)
    res = subprocess.run(['node', '--no-warnings', os.path.join(tmp, 'state_check.mjs')], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr[-2000:]
    off, ok, down, warn, late = json.loads(res.stdout.strip())
    assert off == dict(state='off', text='Watcher has not checked in'), off
    assert ok == dict(state='ok', text='Watching, last look 40s ago'), ok
    assert down == dict(state='down', text="Watcher failing since Sat 9:52 PM ET, 14 passes failed: KeyError: 'x' (watch.py:9 one_game)"), down
    assert warn == dict(state='warn', text='Watching, but no CBB scoreboard since Mon 3:50 PM ET'), warn
    assert late['state'] == 'late' and late['text'] == 'Watcher quiet since 3 h ago', late
    print('app: Today says failing, warning or quiet in the watcher\'s own words, and Watching only when it is')
print('health: ok')
