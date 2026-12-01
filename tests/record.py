"""The Record screen's all-time numbers (app/lib/record.js) held to the nightly scorecard (scripts/readout.py) on the
same results rows, and the screen held to reading all of them.
1. The screen reads every graded game: no select on it carries a limit (it used to read the newest 400 of the
   table and call that the record), every table it reads goes through everyRow(), and every column it names exists
   in supabase/*.sql (a misspelled column is an error in production and a silent null in the preview's mock).
2. everyRow() reads past the API's row cap: all the rows, once each, in order, when the cap is the size asked for,
   when it is smaller, and when no count comes back; an error stops it.
3. The record. The rows are graded the way the watcher writes them (watch.grade_sheet into the results columns, the
   sheets beside them): singles won and lost, under and over the 40c floor, before and since go-live; a middle-led
   play that hit and one that missed; a reverse-led play; spot-lane plays; shadow plays (a single, a middle, and
   one priced off a wrong half score); a misread at the half and one at the end of the third; a clean end-of-third
   play; a scratched push; reads with a resting middle; a middle that missed and still paid (a win, by the money).
   The app's record is every play off a true read, the shadow plays in it. (Nick, Nov 29: the screen had kept the
   shadow plays out of each sport's row, and a 9-3 college basketball record read 2-2.) It is checked against the
   scorecard's own windows and its own misread rule: the live plays equal the scorecard's "all, without the
   misreads" line, the shadow plays sit on top of them, a misread is in neither whether it was live or shadow (the
   scorecard never sorts a shadow play for a misread; the app does), and the kinds add up: since go-live, before it
   and shadow make the record, and the record and the misreads make every graded play. Tiers and splits included.
   A play the desk scratched at the break is graded on nothing: it is in no record and no misread, and it is
   carried as the window's pulled play (what it was, why it was pulled, what it would have done). A scratched read
   is not a play at all.
4. Every graded half: the model against Kalshi's line (closer, ties, both misses, finals against the line) and the
   resting what-if equal the scorecard's tables.
5. The Alerts screen's "Plays only" is every PLAY ever pushed, not the plays among the newest pushes (Nick, Nov 30:
   it listed the PLAYs among the newest 120 pushes, a day or two of college basketball). The plays are read
   through everyRow() with no limit, the results rows are the Record screen's own, and pushesOf() gives each push
   its standing: the first PLAY push on a window is the one the final graded (in the record, or a misread), a
   later one on the same window is a second push counted in nothing, a scratched play is listed from the SCRATCH
   row that took its place, and the pushes in the record add up to the record.
The node half runs when node is on the box, like the fee and calculator parity checks."""
import sys, os, re, json, glob, shutil, subprocess, tempfile, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import engine, watch
from scripts import readout as ro

PAGE = open(os.path.join(ROOT, 'app', 'app', 'record', 'page.jsx'), encoding='utf-8').read()
ALERTS = open(os.path.join(ROOT, 'app', 'app', 'alerts', 'page.jsx'), encoding='utf-8').read()
LIB = open(os.path.join(ROOT, 'app', 'lib', 'record.js'), encoding='utf-8').read()


def const(name):
    """A string constant of the page, its pieces joined: const NAME = 'a,' + 'b';"""
    m = re.search(r"const %s = ((?:\s*\+?\s*'[^']*')+);" % name, PAGE)
    assert m, f'the Record page has no string constant {name}'
    return ''.join(re.findall(r"'([^']*)'", m.group(1)))


LIGHT, ORDER_COLS = const('LIGHT'), const('ORDER_COLS')

# 1. the screen reads the whole table, and only columns that exist
assert '.limit(' not in PAGE, 'a limit on the Record page caps the record at the newest rows'
assert PAGE.count('everyRow(') >= 4, 'results (light and plays), orders and positions each go through everyRow()'
# each sport's row is the record, shadow plays in it: the live line alone left a sport's shadow plays off its row
assert 'const t = table[k].record,' in PAGE and '<b>{t.w}-{t.l}</b>' in PAGE, "the all-time table's rows are the record, not the live plays alone"


def columns(table):
    cols = set()
    for path in sorted(glob.glob(os.path.join(ROOT, 'supabase', '*.sql'))):
        sql = open(path, encoding='utf-8').read()
        m = re.search(r'create table if not exists %s \((.*?)\n\);' % table, sql, re.S)
        for ln in (m.group(1).splitlines() if m else []):
            word = ln.strip().split(' ')[0]
            if word and not word.startswith('--') and word not in ('unique', 'primary', 'check', 'foreign', 'constraint'):
                cols.add(word)
        cols.update(re.findall(r'alter table %s add column if not exists (\w+)' % table, sql))
    return cols


SCHEMA = {t: columns(t) for t in ('results', 'orders', 'positions', 'games', 'control', 'alerts', 'suggestions')}
assert {'sheet', 'sheet_q3', 'flickers', 'q3_score', 'n_plays', 'plays', 'q3_plays'} <= SCHEMA['results'] and {'client_order_id', 'touch_phase'} <= SCHEMA['orders'], SCHEMA
assert {'kind', 'slot', 'title', 'sheet', 'sent_at'} <= SCHEMA['alerts'], SCHEMA['alerts']
base = lambda part: part.split(':')[-1].split('->')[0].strip()


def reads(text, where, tables):
    """Every table the screen reads is one it should, and every column it selects, filters or orders by exists in
    supabase/*.sql (a misspelled column is an error in production and a silent null in the preview's mock)."""
    selects = re.findall(r"from\('(\w+)'\)\s*\.select\(\s*(?:'([^']*)'|([A-Z_]+))", text)
    assert {t for t, _, _ in selects} == set(tables), (where, sorted({t for t, _, _ in selects}))
    for table, lit, name in selects:
        for part in (lit or const(name)).split(','):
            assert part == '*' or base(part) in SCHEMA[table], f'{where}: {table} has no column {base(part)} (supabase/*.sql)'
    every = set().union(*(SCHEMA[t] for t in tables))
    named = re.findall(r"\.(?:order|eq|in|like)\('(\w+)'", text) + [c.split('.')[0] for expr in re.findall(r"\.or\('([^']*)'\)", text) for c in expr.split(',')]
    assert named and all(c in every for c in named), (where, [c for c in named if c not in every])


reads(PAGE, 'the Record page', ('results', 'orders', 'positions', 'games', 'control'))
reads(ALERTS, 'the Alerts page', ('alerts', 'games', 'suggestions', 'results'))
# the scratched plays are read on their own, by what the watcher writes on a voided row ("void (bad half score ...)")
assert ".like('plays', 'void%')" in PAGE and ".like('q3_plays', 'void%')" in PAGE, 'the Record page reads the rows a scratch voided, both windows'
# 5. Plays only on the Alerts screen is every PLAY ever pushed: its own read, through everyRow(), with no limit (the one
# limit on the page is the newest-120 list of every kind), graded against the same results rows the Record screen reads
PLAYS_FILTER = ".or('n_plays.gt.0,q3_n_plays.gt.0')"
assert ALERTS.count('.limit(') == 1 and '.limit(120)' in ALERTS, 'one limit on the Alerts page: the newest pushes of any kind'
assert re.search(r"everyRow\(\(n\) => supabase\.from\('alerts'\)\.select\('\*', n \? \{ count: 'exact' \} : undefined\)\.eq\('kind', 'play'\)", ALERTS), 'every PLAY push is read through everyRow()'
assert ".like('title', 'SCRATCH%')" in ALERTS, 'a scratched PLAY is read from the SCRATCH row that took its place'
assert PLAYS_FILTER in ALERTS and PLAYS_FILTER in PAGE, 'the Alerts plays are graded against the rows the Record screen reads'
assert 'pushesOf(' in ALERTS
for text, where in ((PAGE, 'the Record page'), (ALERTS, 'the Alerts page'), (LIB, 'app/lib/record.js'), (open(__file__, encoding='utf-8').read(), 'this test')):
    assert chr(8212) not in text, where
print('record: the screens read every row through everyRow(), with no limit on a record or on the list of plays, and name only columns the tables have')


# 3 and 4, the rows. A single is n shares at a price with the taker fee in its cost, as the engine sizes one.
def S(kind, line, price, n, **kw):
    return dict(kind=kind, line=line, price_c=price, contracts=n, cost=round(n * price / 100 + engine.order_fee(n, price / 100), 2), **kw)


def pair(a_line, a_price, b_line, b_price, pairs):
    cost = round(pairs * (a_price + b_price) / 100 + engine.order_fee(pairs, a_price / 100) + engine.order_fee(pairs, b_price / 100), 2)
    return dict(a_line=a_line, a_price=a_price, b_line=b_line, b_price=b_price, pairs=pairs, cost=cost)


def sheet(half, total, spread, fair, mkt, singles=(), mid=None, rev=None, rest=None, lead=None, shadow=False, void=None):
    a, h = (int(x) for x in half.split('-'))
    sh = dict(total=total, spread=spread, h1a=a, h1h=h, fair=fair, mkt=mkt, singles=list(singles), mid=mid, rest_mid=rest)
    if rev:
        sh['rev'] = rev
    if lead:
        sh['lead'] = lead
    if shadow:
        sh['shadow'] = True
    if void:   # a scratched push grades nothing and keeps the sheet it voided, whole (watch.scratch)
        pushed = dict(sh, kind='play' if (singles or lead in ('mid', 'rev')) else 'update', lead=lead or ('single' if singles else 'rest'),
                      title=('PLAY' if singles else 'UPDATE') + ': the push on the bad score', at='2026-11-22T20:00:04+00:00')
        sh = dict(void=void, voided=pushed, lead='rest', singles=[], mid=None, rest_mid=None, h1a=a, h1h=h, total=total, spread=spread, fair=None, mkt=mkt,
                  kind='update', title='SCRATCH: the real score', at='2026-11-22T20:00:11+00:00')
    return sh


def game(i, sport, name, date, half, total, spread, fair, mkt, T, q3=None, **kw):
    """One results row as watch.settle() writes it: the graded columns from grade_sheet, the sheets beside them.
    q3 = (score, fair, mkt, sheet keywords) adds the end-of-third window on the same row."""
    sh = sheet(half, total, spread, fair, mkt, **kw)
    gr = watch.grade_sheet(sh, T)
    r = dict(id=i, game_id=f'g{i}', sport=sport, game=name, date_et=date, settled_at=f'{date}T23:{i:02d}:00+00:00', half=half, total=total, home_spread=spread, fair=fair, mkt=mkt,
             final=f'A {T // 2}, H {T - T // 2}', final_total=T, model_err=round(abs(T - fair), 1), mkt_err=None if mkt is None else round(abs(T - mkt), 1),
             n_plays=gr['n_plays'], plays_cost=gr['cost'], plays_pnl=gr['pnl'], mid_pnl=gr['mid_pnl'], plays=gr['detail'] or None, rest_mid=gr['rest_text'] or None,
             rest_mid_pnl=gr['rest_pnl'], sheet=sh, flickers=[])
    if q3:
        score, f3, m3, kw3 = q3
        sh3 = sheet(score, total, spread, f3, m3, **kw3)
        g3 = watch.grade_sheet(sh3, T)
        r.update(q3_score=score, q3_fair=f3, q3_mkt=m3, q3_n_plays=g3['n_plays'], q3_plays_cost=g3['cost'], q3_plays_pnl=g3['pnl'], q3_mid_pnl=g3['mid_pnl'], q3_plays=g3['detail'] or None,
                 q3_rest_mid=g3['rest_text'] or None, q3_rest_mid_pnl=g3['rest_pnl'], sheet_q3=sh3, flickers_q3=[])
    return r


LANE = 'home_fav_trailing'
DB = [
    # the test weeks, before go-live
    game(1, 'cfb', 'WSU @ ORST', '2026-10-17', '10-27', 52.5, -18.5, 61.5, 63.5, 78, singles=[S('under', 61.5, 36, 220), S('under', 58.5, 25, 264)]),        # under 40c, lost
    game(2, 'cfb', 'PSU @ MICH', '2026-10-17', '3-0', 43.5, -6.0, 24.5, 21.5, 39, singles=[S('over', 24.5, 35, 210), S('over', 27.5, 24, 245)]),              # under 40c, won
    game(3, 'cfb', 'WMU @ CMU', '2026-10-17', '3-3', 46.5, 2.5, 30.5, 44.0, 27, singles=[S('under', 37.5, 17, 529)]),                                       # a misread at the half, won
    game(4, 'nfl', 'DAL @ GB', '2026-10-18', '0-17', 47.5, -6.5, 42.5, 45.0, 36, singles=[S('under', 43.5, 44, 147)], rest=pair(40.5, 52, 43.5, 52, 129)),
    game(5, 'nba', 'MIA @ CHA', '2026-10-24', '31-31', 228.5, -3.5, 230.5, 231.0, 225, rest=pair(228.5, 49, 233.5, 53, 60),
         q3=('88-91', 172.5, 231.0, dict(singles=[S('under', 216.5, 17, 734)]))),                                                                           # a misread at the end of the third, lost
    game(6, 'nba', 'DEN @ OKC', '2026-10-26', '48-44', 221.5, -6.5, 219.5, 220.5, 214, rest=pair(217.5, 50, 223.5, 52, 60),
         q3=('84-80', 211.5, 210.5, dict(singles=[S('over', 210.5, 48, 100)], rest=pair(208.5, 55, 215.5, 51, 50)))),                                       # a clean end-of-third play, won
    # the shadow week: a single and a middle off true reads (in the record), and a single off a wrong half score
    # (LEM @ CREI as it was pushed on Nov 5: the half read 8-47 and was 17-54, so the fair line sat 16.5 from Kalshi's)
    game(7, 'cbb', 'UNI @ DRKE', '2026-11-05', '30-41', 138.5, -4.5, 139.5, 141.0, 133, singles=[S('under', 141.5, 21, 324)], shadow=True),
    game(21, 'cbb', 'LEM @ CREI', '2026-11-05', '8-47', 155.5, -29.0, 135.5, 152.0, 138, singles=[S('under', 141.5, 21, 87)], shadow=True),                  # a shadow misread, won
    game(22, 'cbb', 'ARMY @ NHVN', '2026-11-10', '19-24', 134.5, 1.5, 112.5, 112.0, 118, mid=pair(98.5, 79, 123.5, 69, 29), lead='mid', shadow=True),        # a shadow middle-led play, hit
    # live, from Nov 12 (the go-live slate itself counts as since)
    game(20, 'cbb', 'WOF @ TENN', '2026-11-12', '30-41', 150.5, -17.5, 152.5, 151.5, 144, singles=[S('under', 150.5, 55, 20)]),
    game(8, 'cbb', 'CMU @ NKU', '2026-11-14', '33-30', 142.5, -5.5, 138.5, 139.5, 134, singles=[S('under', 140.5, 64, 16)]),
    game(9, 'cbb', 'MAN @ MIA', '2026-11-20', '32-53', 151.5, -19.5, 161.5, 160.0, 158, singles=[S('over', 159.5, 51, 13)]),
    game(10, 'nfl', 'BUF @ LAR', '2026-11-15', '13-7', 55.5, -3.5, 46.5, 45.5, 51, singles=[S('over', 44.5, 46, 24, lane=LANE), S('over', 47.5, 38, 20, lane=LANE)]),   # the lane's play, won
    game(11, 'nfl', 'PIT @ CLE', '2026-11-16', '10-14', 41.5, -3.0, 45.5, 44.5, 40, singles=[S('over', 44.5, 47, 22, lane=LANE)]),                           # the lane's play, lost
    game(12, 'cfb', 'FRES @ SDSU', '2026-11-14', '10-14', 51.5, 2.5, 48.5, 49.5, 48, mid=pair(45.5, 55, 50.5, 52, 120), lead='mid'),                         # a middle-led play, hit
    game(13, 'cfb', 'UTAH @ COLO', '2026-11-21', '13-0', 45.5, 3.0, 35.5, 37.5, 44, mid=pair(33.5, 58, 38.5, 49, 40)),                                       # a middle-led play, missed: one leg pays
    game(14, 'cfb', 'ND @ SYR', '2026-11-21', '35-10', 62.5, 17.5, 74.5, 75.0, 82, rev=pair(70.5, 35, 78.5, 30, 50), lead='rev'),                            # a reverse-led play, outside the hole
    game(15, 'cfb', 'GT @ UGA', '2026-11-22', '0-35', 58.5, -10.5, 60.5, 61.0, 63, singles=[S('under', 61.5, 53, 19)], void='bad half score 0-28, real 0-35'),  # a PLAY scratched at the break: nothing to grade, a pulled play
    game(23, 'cbb', 'MEM VS DAY', '2026-11-29', '34-28', 148.5, -2.5, 145.5, 145.0, 148, rest=pair(142.5, 55, 148.5, 52, 25), void='bad half score 34-30, real 34-28'),   # a read scratched at the break: not a play
    game(16, 'nba', 'BOS @ DET', '2026-11-20', '55-57', 224.5, 4.5, 226.5, 226.5, 226, rest=pair(224.5, 51, 229.5, 52, 60)),                                 # a read whose resting middle hit; the model and Kalshi tie
    game(17, 'cfb', 'TULN @ RICE', '2026-11-28', '21-17', 63.5, 6.5, 66.5, 60.5, 71, singles=[S('over', 62.5, 48, 187)], mid=pair(62.5, 48, 68.5, 47, 60)),  # a single with a middle beside it
    game(18, 'cbb', 'DUQ @ DAY', '2026-11-28', '31-38', 139.5, -8.5, 141.5, None, 135),                                                                       # no market line at the break
    game(19, 'cfb', 'SAC @ HAW', '2026-11-28', '10-10', 39.0, -13.5, 39.5, 40.5, 29, mid=pair(36.5, 44, 42.5, 50, 30), lead='mid'),                          # a free roll that missed and still paid: won, by the money
]
rows = ro.dedupe(DB, [])
wins = ro.windows(rows)
assert len(rows) == 23 and len(wins) == 25, (len(rows), len(wins))
sport_of = lambda w: w['sport'].split()[0]


def tal(ws):
    return dict(n=len(ws), w=sum(1 for w in ws if w['pnl'] > 0), cost=round(sum(w['cost'] for w in ws), 2), pnl=round(sum(w['pnl'] for w in ws), 2))


def expected(sport):
    """The app's record for a sport ('all': every sport), from the scorecard's own windows and its own misread rule
    (scripts/readout.py): every play off a true read, live or shadow, with the misreads beside it."""
    mine = [w for w in wins if w['cost'] and (sport == 'all' or sport_of(w) == sport)]
    rec = [w for w in mine if not ro.misread(w)]
    live = [w for w in rec if not w['shadow']]
    assert all(ro.tier_of(w) for w in live) and not any(ro.tier_of(w) for w in mine if w not in live), 'the live record is the plays that sit in a tier'
    return dict(record=tal(rec), live=tal(live), shadow=tal([w for w in rec if w['shadow']]), misreads=tal([w for w in mine if ro.misread(w)]), graded=tal(mine),
                since=tal([w for w in live if w['date'] >= ro.GO_LIVE]), before=tal([w for w in live if w['date'] < ro.GO_LIVE]),
                onPrice=tal([w for w in live if w['date'] >= ro.GO_LIVE and ro.tier_of(w) == 'price']), lane=tal([w for w in live if ro.tier_of(w) != 'price']),
                q3=tal([w for w in rec if w['stage'] == 'q3']))


SCOPES = ['nfl', 'cfb', 'nba', 'cbb', 'all']
want = {k: expected(k) for k in SCOPES}
# the rows mean what the comments say, by the scorecard's own table
tbl = ro.play_table(wins)
a = want['all']
card = tal([w for w in wins if w['cost'] and not w['shadow']])   # the scorecard's "all" line: the live plays, misreads in
assert (card['n'], card['w']) == (16, 11) and f"| all | all | 16 | 11 | ${card['cost']:,.0f} | ${card['pnl']:+,.0f} |" in tbl, tbl
assert f"| all, without the misreads | all | 14 | 10 | ${a['live']['cost']:,.0f} | ${a['live']['pnl']:+,.0f} |" in tbl, tbl   # the app's live line is the scorecard's bottom line
assert any(ln.startswith('Misreads: 2 plays') and 'CFB WMU @ CMU Oct 17' in ln and 'NBA MIA @ CHA Oct 24 (end of 3rd)' in ln and 'LEM @ CREI' not in ln for ln in tbl), tbl
# the scorecard's shadow lines hold all three shadow plays, the one off a wrong score among them; the app's record
# takes the two true reads and counts the third with the misreads
shadow_lines = [ln.split('|') for ln in tbl if '| CBB SHADOW |' in ln]
assert sum(int(c[3]) for c in shadow_lines) == 3 and (a['shadow']['n'], a['shadow']['w']) == (2, 2), (shadow_lines, a['shadow'])
assert (a['record']['n'], a['record']['w'], a['misreads']['n'], a['misreads']['w'], a['graded']['n'], a['lane']['n'], a['q3']['n']) == (16, 12, 3, 2, 19, 2, 1), a
c_ = want['cbb']   # college basketball, the sport with a shadow week: three live plays, two shadow plays, one misread
assert (c_['record']['n'], c_['record']['w'], c_['live']['n'], c_['live']['w'], c_['shadow']['n'], c_['misreads']['n'], c_['graded']['n']) == (5, 4, 3, 2, 2, 1, 6), c_
assert a['onPrice']['n'] == 8 and a['since']['n'] == 10 and a['before']['n'] == 4 and want['nba']['record'] == tal([w for w in wins if w['game'] == 'DEN @ OKC' and w['stage'] == 'q3']), a


# the splits only the screen shows, from the sheets: the lead single's side and price, the middles, the price each play needs
def lead_plays(sport):
    out = []
    for r in DB:
        if sport != 'all' and r['sport'] != sport:
            continue
        for stage, key, fk, mk in (('half', 'sheet', 'fair', 'mkt'), ('q3', 'sheet_q3', 'q3_fair', 'q3_mkt')):
            sh = r.get(key)
            if not sh or (stage == 'q3' and not r.get('q3_score')):
                continue
            gr = watch.grade_sheet(sh, r['final_total'])
            if not gr['cost'] or (r.get(mk) is not None and abs(r[fk] - r[mk]) >= ro.MISREAD_GAP):
                continue   # no play, or a misread: a shadow play off a true read stays
            first = gr['options'][0] if gr['lead'] == 'single' else None
            n = sh['mid']['pairs'] if gr['lead'] == 'mid' else sh['rev']['pairs'] if gr['lead'] == 'rev' else 0
            up = (first['contracts'] - gr['cost']) if first else (2 * n - gr['cost']) if gr['lead'] == 'mid' else n - gr['cost']
            down = (n - gr['cost']) if gr['lead'] == 'mid' else -gr['cost']
            out.append(dict(date=r['date_et'], at=r['settled_at'], stage=stage, cost=gr['cost'], pnl=gr['pnl'], side=first and first['kind'], price=first and first['price_c'],
                            needs=min(1, max(0, -down / (up - down)))))
    return sorted(out, key=lambda p: (p['date'], p['at'], p['stage'] != 'half'))


def split(ps):
    return dict(n=len(ps), w=sum(1 for p in ps if p['pnl'] > 0), cost=round(sum(p['cost'] for p in ps), 2), pnl=round(sum(p['pnl'] for p in ps), 2))


FLOOR = watch.load_json(watch.CONFIG_PATH, {})['single_min_price_c']
for k in SCOPES:
    ps = lead_plays(k)
    assert split(ps) == want[k]['record'], (k, split(ps), want[k]['record'])
    singles = [p for p in ps if p['side']]
    run, curve = 0.0, []
    for p in ps:
        run = round(run + p['pnl'], 2)
        curve.append(run)
    mids = [(r, watch.grade_sheet(r['sheet'], r['final_total'])) for r in DB if (k == 'all' or r['sport'] == k) and r['sheet'].get('mid')
            and not (r['mkt'] is not None and abs(r['fair'] - r['mkt']) >= ro.MISREAD_GAP)]
    want[k].update(cheap=split([p for p in singles if p['price'] < FLOOR]), priced=split([p for p in singles if p['price'] >= FLOOR]),
                   overs=split([p for p in singles if p['side'] == 'over']), unders=split([p for p in singles if p['side'] == 'under']), last10=split(ps[-10:]),
                   mids=dict(n=len(mids), hits=sum(1 for _, g in mids if g['mid_hit']), pnl=round(sum(g['mid_pnl'] for _, g in mids), 2)),
                   curve=curve, needs=(sum(p['needs'] for p in ps) / len(ps)) if ps else None, first=ps[0]['date'] if ps else None)
assert want['all']['mids'] == dict(n=5, hits=2, pnl=want['all']['mids']['pnl']) and want['all']['cheap']['n'] == 3 and want['all']['priced']['n'] == 8, want['all']   # the shadow middle and the shadow 21c single are in


# 4. every graded half, by the scorecard's own tables
def halves(sport):
    rs = [r for r in rows if sport == 'all' or r['sport'] == sport]
    both = [r for r in rs if ro.num(r.get('model_err')) is not None and ro.num(r.get('mkt_err')) is not None]
    xs = [r['final_total'] - r['mkt'] for r in both]
    ws = [w for w in wins if (sport == 'all' or sport_of(w) == sport) and w['rest'] is not None]
    return dict(n=len(rs), q3=sum(1 for r in rs if r.get('q3_score')), first=min(r['date'] for r in rs), last=max(r['date'] for r in rs),
                vs=dict(n=len(both), model=sum(1 for r in both if r['model_err'] < r['mkt_err']), market=sum(1 for r in both if r['model_err'] > r['mkt_err']),
                        ties=sum(1 for r in both if r['model_err'] == r['mkt_err']), missModel=sum(r['model_err'] for r in both) / len(both),
                        missMarket=sum(r['mkt_err'] for r in both) / len(both), diff=sum(xs) / len(xs), overs=sum(1 for x in xs if x > 0)),
                rest=dict(n=len(ws), hits=sum(1 for w in ws if w['rest'] > 0), pnl=round(sum(w['rest'] for w in ws), 2)))


want_h = {k: halves(k) for k in SCOPES}
model = ro.model_lines(rows)
for k in SCOPES[:-1]:
    v = want_h[k]['vs']
    assert any(ln.startswith(f"| {k.upper()} | {v['n']} | {v['model']} | {v['ties']} | {v['missModel']:.1f} | {v['missMarket']:.1f} | {v['diff']:+.1f} on {v['n']} ") for ln in model), (k, v, model)
rest = ro.rest_lines(wins)
assert any(ln.startswith('| NBA | half | 3 | 1 | ') for ln in rest) and any(ln.startswith('| NBA | end of 3rd | 1 | 1 | ') for ln in rest), rest
assert want_h['nba']['rest']['n'] == 4 and want_h['nba']['rest']['hits'] == 2, want_h['nba']['rest']
assert want_h['all']['vs']['n'] == 22 and want_h['all']['vs']['ties'] == 1 and want_h['all']['q3'] == 2, want_h['all']


def pick(row, select):
    """One row as PostgREST hands it back for a select: plain columns, and alias:column->key->key into a JSON column."""
    out = {}
    for part in select.split(','):
        alias, _, expr = part.strip().rpartition(':')
        col, *path = expr.split('->')
        v = row.get(col)
        for key in path:
            v = v.get(key) if isinstance(v, dict) else None
        out[alias or expr] = v
    return out


if not shutil.which('node'):
    print('record: node not found, the app half of the record check is skipped')
    sys.exit(0)

lib = os.path.join(ROOT, 'app', 'lib', 'record.js').replace('\\', '/')
# 5. The pushes behind those rows, as the alerts table holds them: one row a game and slot (the NBA's end of the third
# is the q3 slot; so is football's second push, which prices the half again). A window the final graded a play on has a
# PLAY row; a read has an UPDATE row; a scratched push has the SCRATCH row that took its place, its sheet keeping what
# it voided. Then the cases the list has to tell apart: a second PLAY push on a game (with its own sheet, and one
# from before sheets were kept), a first push from before sheets were kept, and a PLAY on a game that is not final.
def alert(r, slot, kind, sent, title, sh):
    return dict(id=len(PUSHED) + 1, sent_at=sent, game_id=r['game_id'], sport=r['sport'], slot=slot, kind=kind, priority='high', title=title, body='', event_ticker=None,
                suggestion_at=sent, sheet=sh)


PUSHED = []
for r in DB:
    for stage, key in (('half', 'sheet'), ('q3', 'sheet_q3')):
        sh = r.get(key)
        if not sh or (stage == 'q3' and not r.get('q3_score')):
            continue
        sent = f"{r['date_et']}T21:{r['id']:02d}:{0 if stage == 'half' else 30:02d}+00:00"
        if sh.get('void'):
            PUSHED.append(alert(r, stage, 'update', sent, f"SCRATCH: {r['game']}", sh))
        elif watch.grade_sheet(sh, r['final_total'])['cost']:
            PUSHED.append(alert(r, stage, 'play', sent, f"PLAY: {r['game']}", None if r['game'] == 'PSU @ MICH' else sh))   # one push from before sheets were kept
        else:
            PUSHED.append(alert(r, stage, 'update', sent, f"UPDATE: {r['game']}", sh))
by_game = {r['game']: r for r in DB}
again = sheet('21-17', 63.5, 6.5, 66.5, 60.5, singles=[S('over', 65.5, 40, 50)])   # the second push's own play: over 65.5, and the final was 71
PUSHED.append(alert(by_game['TULN @ RICE'], 'q3', 'play', '2026-11-28T21:40:00+00:00', 'PLAY: TULN @ RICE (Q3)', again))
PUSHED.append(alert(by_game['WSU @ ORST'], 'q3', 'play', '2026-10-17T21:40:00+00:00', 'PLAY: WSU @ ORST (Q3)', None))
PUSHED.append(alert(dict(game_id='g99', sport='cbb'), 'half', 'play', '2026-11-30T01:00:00+00:00', 'PLAY: a game still on', sheet('30-30', 140.5, -2.5, 141.5, 142.0, singles=[S('under', 142.5, 52, 20)])))
assert sum(1 for x in PUSHED if x['kind'] == 'play') == 19 + 3 and sum(1 for x in PUSHED if x['title'].startswith('SCRATCH')) == 2, [(x['kind'], x['title']) for x in PUSHED]

tmp = tempfile.mkdtemp()
json.dump(dict(rows=DB, light=[pick(r, LIGHT) for r in DB], alerts=PUSHED), open(os.path.join(tmp, 'rows.json'), 'w'))
script = r'''
import fs from 'node:fs';
import { windowsOf, recordOf, halvesOf, slateCounts, everyRow, pushesOf, MISREAD_GAP, GO_LIVE, REVIEW_N, FLOOR_C, SPORTS } from '%s';
const { rows, light, alerts } = JSON.parse(fs.readFileSync('%s', 'utf8'));
const wins = rows.flatMap(windowsOf);
const slim = (t) => ({ n: t.n, w: t.w, cost: t.cost, pnl: t.pnl });
const out = { consts: { MISREAD_GAP, GO_LIVE, REVIEW_N, FLOOR_C, sports: SPORTS.map((s) => s[0]) }, windows: wins.length, record: {}, halves: {}, slates: slateCounts(light, 'all'), cbbSlates: slateCounts(light, 'cbb') };
for (const k of [...SPORTS.map((s) => s[0]), 'all']) {
  const r = recordOf(wins, k);
  out.record[k] = { needs: r.record.needs, pct: r.record.pct, roi: r.record.roi, mids: r.mids, curve: r.curve, first: r.first };
  for (const key of ['record', 'live', 'shadow', 'misreads', 'graded', 'since', 'before', 'onPrice', 'lane', 'q3', 'cheap', 'priced', 'overs', 'unders', 'last10']) out.record[k][key] = slim(r[key]);
  out.record[k].pulled = r.pulled;
  out.halves[k] = halvesOf(light, k);
}
out.labels = wins.filter((w) => w.play).map((w) => [w.game, w.stage, w.play.kind, w.play.label, w.play.win, w.shadow, w.misread, w.play.lane]);
out.pulled = wins.filter((w) => w.pulled).map((w) => [w.game, w.stage, w.pulled.what, w.pulled.win, w.pulled.pnl, w.pulled.cost, w.pulled.why, w.pulled.title, w.pulled.at, Boolean(w.play)]);
const gameOf = Object.fromEntries(rows.map((r) => [r.game_id, r.game]));
out.pushes = pushesOf(alerts, rows).map((p) => ({ game: gameOf[p.game_id] || null, slot: p.a.slot, standing: p.standing, shadow: p.shadow, misread: p.misread, at: p.at, title: p.title, why: p.why,
  final: p.final, sheet: Boolean(p.sheet), play: p.play ? { win: p.play.win, pnl: p.play.pnl, what: p.play.what } : null }));
out.pushesFew = pushesOf(alerts.filter((a) => a.kind === 'play'), rows.filter((r) => r.n_plays > 0 || r.q3_n_plays > 0)).length;   // without the SCRATCH rows: the scratched play is the only one lost

// everyRow against a table of 2,345 rows behind an API that hands back at most `cap` rows a request
const table = Array.from({ length: 2345 }, (_, i) => ({ id: i }));
const api = (cap, counted, failAt) => {
  const calls = [];
  const build = (count) => ({ range: async (from, to) => {
    calls.push([from, to, Boolean(count)]);
    if (failAt !== undefined && from >= failAt) return { data: null, error: new Error('statement timeout'), count: null };
    return { data: table.slice(from, Math.min(to + 1, from + cap)), error: null, count: count && counted ? table.length : null };
  } });
  return { build, calls };
};
const whole = (got) => got.length === table.length && got.every((r, i) => r.id === i);
const runs = {};
for (const [name, cap, counted] of [['capped', 1000, true], ['smaller', 400, true], ['uncounted', 1000, false], ['roomy', 5000, true]]) {
  const a = api(cap, counted);
  runs[name] = { whole: whole(await everyRow(a.build)), calls: a.calls.length, counts: a.calls.filter((c) => c[2]).length };
}
const short = api(1000, true);
runs.custom = { whole: whole(await everyRow(short.build, 250)), calls: short.calls.length };
const empty = { build: () => ({ range: async () => ({ data: [], error: null, count: 0 }) }) };
runs.empty = (await everyRow(empty.build)).length;
for (const failAt of [0, 1000]) {
  try { await everyRow(api(1000, true, failAt).build); runs['fail' + failAt] = 'returned'; } catch (e) { runs['fail' + failAt] = e.message; }
}
out.runs = runs;
console.log(JSON.stringify(out));
''' % (lib, os.path.join(tmp, 'rows.json').replace('\\', '/'))
open(os.path.join(tmp, 'record_check.mjs'), 'w').write(script)
res = subprocess.run(['node', '--no-warnings', os.path.join(tmp, 'record_check.mjs')], capture_output=True, text=True)
assert res.returncode == 0, res.stderr[-2000:]
got = json.loads(res.stdout.strip())

# 2. everyRow
runs = got['runs']
assert runs['capped'] == dict(whole=True, calls=3, counts=1), runs['capped']      # 1,000 + 1,000 + 345, the count asked for once
assert runs['smaller'] == dict(whole=True, calls=6, counts=1), runs['smaller']    # the API gave 400 of the 1,000 asked for: the pages follow what it gives
assert runs['uncounted'] == dict(whole=True, calls=4, counts=1), runs['uncounted']   # no count: on until a page comes back empty
assert runs['roomy'] == dict(whole=True, calls=3, counts=1), runs['roomy']        # a roomier API still answers in the pages asked for
assert runs['custom'] == dict(whole=True, calls=10) and runs['empty'] == 0, runs
assert runs['fail0'] == 'statement timeout' and runs['fail1000'] == 'statement timeout', runs   # a failed page is an error, never a short table
print('record: everyRow reads past the row cap, every row once and in order, and a failed page is an error')

# 3. the record
c = got['consts']
assert c['MISREAD_GAP'] == ro.MISREAD_GAP and c['GO_LIVE'] == ro.GO_LIVE and c['REVIEW_N'] == ro.RULES['plays_n'] and c['FLOOR_C'] == FLOOR, c
assert c['sports'] == SCOPES[:-1] and got['windows'] == len(wins)
close = lambda x, y: (x is None and y is None) or (x is not None and y is not None and abs(x - y) < 1e-9)
for k in SCOPES:
    g, w = got['record'][k], want[k]
    for key in ('record', 'live', 'shadow', 'misreads', 'graded', 'since', 'before', 'onPrice', 'lane', 'q3', 'cheap', 'priced', 'overs', 'unders', 'last10'):
        assert g[key] == w[key], (k, key, g[key], w[key])
    assert g['mids'] == w['mids'] and g['curve'] == w['curve'] and g['first'] == w['first'] and close(g['needs'], w['needs']), (k, g, w)
    p = w['record']
    assert close(g['pct'], p['w'] / p['n'] if p['n'] else None) and close(g['roi'], p['pnl'] / p['cost'] if p['cost'] else None), (k, g['pct'], g['roi'])
    # the kinds add up, so no play is in two rows of the screen and none is in no row
    for f in ('n', 'w'):
        assert g['since'][f] + g['before'][f] + g['shadow'][f] == g['record'][f] and g['record'][f] + g['misreads'][f] == g['graded'][f], (k, f, g)
    for f in ('cost', 'pnl'):
        assert abs(g['since'][f] + g['before'][f] + g['shadow'][f] - g['record'][f]) < 0.021 and abs(g['record'][f] + g['misreads'][f] - g['graded'][f]) < 0.021, (k, f, g)
labels = {(game_, stage): rest_ for game_, stage, *rest_ in got['labels']}
assert labels[('FRES @ SDSU', 'half')] == ['mid', 'HIT', True, False, False, None] and labels[('UTAH @ COLO', 'half')] == ['mid', 'MISS', False, False, False, None], labels
assert labels[('ND @ SYR', 'half')] == ['rev', 'WIN', True, False, False, None] and labels[('BUF @ LAR', 'half')] == ['single', 'WIN', True, False, False, LANE], labels
assert labels[('UNI @ DRKE', 'half')][3:5] == [True, False] and labels[('WMU @ CMU', 'half')][3:5] == [False, True] and labels[('MIA @ CHA', 'q3')][3:5] == [False, True], labels
assert labels[('SAC @ HAW', 'half')] == ['mid', 'MISS', True, False, False, None], labels   # the window missed, the pair still paid: a win in the record, as on the scorecard
assert labels[('ARMY @ NHVN', 'half')] == ['mid', 'HIT', True, True, False, None] and labels[('LEM @ CREI', 'half')] == ['single', 'WIN', True, True, True, None], labels   # shadow and in; shadow and a misread
assert ('GT @ UGA', 'half') not in labels and ('MIA @ CHA', 'half') not in labels and len(labels) == 19, sorted(labels)   # the scratched push and the reads named no play
# the play that was scratched at the break: in no record and no misread, carried as its window's pulled play, with
# what it would have done (under 61.5, final 63: a loss of its cost). The scratched read is not a play.
lost = S('under', 61.5, 53, 19)['cost']
assert got['pulled'] == [['GT @ UGA', 'half', 'Under 61.5 at 53c, 19 shares', False, -lost, lost, 'bad half score 0-28, real 0-35', 'PLAY: the push on the bad score', '2026-11-22T20:00:04+00:00', False]], got['pulled']
assert [got['record'][k]['pulled'] for k in SCOPES] == [0, 1, 0, 0, 1], [got['record'][k]['pulled'] for k in SCOPES]
print(f"record: the app's record holds on every sport ({a['record']['w']}-{a['record']['n'] - a['record']['w']} here: the scorecard's live line and "
      f"{a['shadow']['n']} shadow plays, {a['misreads']['n']} misreads apart), the kinds add up, tiers and splits included")

# 4. every half
for k in SCOPES:
    g, w = got['halves'][k], want_h[k]
    assert (g['n'], g['q3'], g['first'], g['last']) == (w['n'], w['q3'], w['first'], w['last']), (k, g, w)
    for key in ('n', 'model', 'market', 'ties', 'overs'):
        assert g['vs'][key] == w['vs'][key], (k, key, g['vs'], w['vs'])
    for key in ('missModel', 'missMarket', 'diff'):
        assert close(g['vs'][key], w['vs'][key]), (k, key, g['vs'], w['vs'])
    assert g['rest'] == w['rest'], (k, g['rest'], w['rest'])
assert got['slates'] == dict(collections.Counter(r['date_et'] for r in DB)) and got['cbbSlates'] == dict(collections.Counter(r['date_et'] for r in DB if r['sport'] == 'cbb'))
print('record: every graded half counts the same (model against Kalshi, finals against the line, the resting what-if)')

# 5. the list of PLAY pushes
P = got['pushes']
standing = collections.Counter(x['standing'] for x in P)
assert standing == dict(record=a['record']['n'], misread=a['misreads']['n'], second=2, pulled=1, open=1) and len(P) == 23, standing
assert [x['at'] for x in P] == sorted((x['at'] for x in P), reverse=True), 'newest first'
of = lambda game, st: [x for x in P if x['game'] == game and x['standing'] == st]
# the pushes in the record are the record: the same plays, the same money
inrec = [x for x in P if x['standing'] == 'record']
assert sum(1 for x in inrec if x['play']['win']) == a['record']['w'] and abs(sum(x['play']['pnl'] for x in inrec) - a['record']['pnl']) < 0.011, (len(inrec), a['record'])
assert abs(sum(x['play']['pnl'] for x in P if x['standing'] == 'misread') - a['misreads']['pnl']) < 0.011
assert sorted(x['game'] for x in P if x['standing'] == 'misread') == ['LEM @ CREI', 'MIA @ CHA', 'WMU @ CMU'] and of('MIA @ CHA', 'misread')[0]['slot'] == 'q3'
assert of('DEN @ OKC', 'record')[0]['slot'] == 'q3'   # the NBA's q3 slot is the end of the third, a window of its own: its first PLAY is the one graded
assert [x['shadow'] for x in of('UNI @ DRKE', 'record') + of('ARMY @ NHVN', 'record') + of('LEM @ CREI', 'misread')] == [True, True, True] and not of('CMU @ NKU', 'record')[0]['shadow']
# football's q3 slot prices the half again: a second PLAY push there is graded on its own sheet and is in nothing
first, second = of('TULN @ RICE', 'record')[0], of('TULN @ RICE', 'second')[0]
assert (first['slot'], second['slot']) == ('half', 'q3') and second['play'] == dict(win=True, pnl=round(50 - again['singles'][0]['cost'], 2), what='Over 65.5 at 40c, 50 shares'), (first, second)
assert of('WSU @ ORST', 'second')[0]['play'] is None and not of('WSU @ ORST', 'second')[0]['sheet']   # a second push from before sheets were kept: listed, not graded
assert of('PSU @ MICH', 'record')[0]['sheet'] and of('PSU @ MICH', 'record')[0]['play']['win']   # a first push from before sheets were kept reads from the sheet the final graded
# the scratched PLAY is listed from the SCRATCH row, under the PLAY's own title and time, with what it would have done
pulled = of('GT @ UGA', 'pulled')[0]
assert (pulled['title'], pulled['at'], pulled['why'], pulled['play']) == ('PLAY: the push on the bad score', '2026-11-22T20:00:04+00:00', 'bad half score 0-28, real 0-35', dict(win=False, pnl=-lost, what='Under 61.5 at 53c, 19 shares')), pulled
assert not [x for x in P if x['game'] in ('MEM VS DAY', 'BOS @ DET')] and [x['title'] for x in P if x['standing'] == 'open'] == ['PLAY: a game still on']   # a scratched read and a read are not plays
assert got['pushesFew'] == len(P) - 1
print(f"record: the Alerts list holds every PLAY push ({len(P)} here: {standing['record']} in the record, {standing['misread']} misreads, {standing['second']} second pushes, "
      f"{standing['pulled']} scratched, {standing['open']} not final) and the ones in the record add up to it")
print('record: ok')
