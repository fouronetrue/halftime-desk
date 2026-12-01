"""Phone-width screenshots of every screen, against mock data, with no Supabase and no sign-in.

Starts `next dev` on a spare port with fake Supabase settings, seeds a fake session in the browser, answers every
PostgREST request from the mock tables below (filters, order, limit and offset, Supabase's 1,000-row cap, the exact
count a client can ask for, and the JSON-path aliases the screens use),
and saves one PNG per route to app/preview/out/. For look-and-feel sessions: run it, look at the PNGs, change
the app, run it again. Needs Playwright with Chromium (pip install playwright; playwright install chromium).

    python app/preview/shots.py            # every screen
    python app/preview/shots.py record     # one route
"""
import json, os, re, signal, subprocess, sys, time, datetime as dt
from urllib.parse import urlparse, parse_qsl, unquote
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
OUT = os.path.join(HERE, 'out')
PORT = 3999
FAKE = 'https://mock.supabase.local'

now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
iso = lambda d: d.isoformat()
ago = lambda minutes: iso(now - dt.timedelta(minutes=minutes))
ET = dt.timezone(dt.timedelta(hours=-4))
today = now.astimezone(ET).strftime('%Y-%m-%d')
yday = (now.astimezone(ET) - dt.timedelta(days=1)).strftime('%Y-%m-%d')
sat = (now.astimezone(ET) - dt.timedelta(days=2)).strftime('%Y-%m-%d')


def single(kind, line, price_c, contracts, edge, ok=True):
    cost = round(contracts * price_c / 100 + 0.07 * contracts * price_c / 100 * (1 - price_c / 100), 2)
    return dict(kind=kind, line=line, price_c=price_c, contracts=contracts, cost=cost, edge=edge, ok=ok, eff=price_c / 100 + 0.02,
                fair_model=price_c / 100 + edge + 0.04, fair_used=price_c / 100 + edge + 0.02)


def mid(a_line, a_c, b_line, b_c, pairs, ev, ok=True, p_mid=0.22):
    c = (a_c + b_c) / 100 + 0.03
    cost = round(pairs * (a_c + b_c) / 100 + 1.4, 2)
    return dict(a=dict(line=a_line, price_c=a_c), b=dict(line=b_line, price_c=b_c), c=round(c, 4), pairs=pairs, cost=cost, ev=ev, ok=ok,
                p_mid=p_mid, p_mid_model=p_mid + 0.03, best=round(2 * pairs - cost, 2), worst=round(pairs - cost, 2))


def game(id, sport, away, home, away_name, home_name, phase, **kw):
    g = dict(id=id, sport=sport, name=f'{away_name} at {home_name}', short=f'{away} @ {home}', date_et=today, start_utc=ago(150),
             away_abbr=away, home_abbr=home, away_name=away_name, home_name=home_name, pre_source='espn', pre_at=ago(400),
             kalshi_total_event=f"KX{'NFL' if sport == 'nfl' else 'NCAAF'}TOTAL-26OCT20{away}{home}", phase=phase, status='STATUS_IN_PROGRESS',
             half_away=None, half_home=None, half_at=None, final_away=None, final_home=None, first_seen=ago(600), away_score=0, home_score=0,
             period=1, clock='15:00', detail='', last_seen=ago(0), updated_at=ago(0))
    g.update(kw)
    return g


def quotes(game_id, taken_at, fair, strikes, event):
    rows = []
    for k, (yb, y, nb, n) in strikes.items():
        p_over = max(0.03, min(0.97, 0.5 + (fair - k) * 0.07))
        rows.append(dict(taken_at=taken_at, game_id=game_id, event_ticker=event, market_ticker=f'{event}-{int(k + 0.5)}', strike=k, phase='half',
                         yes_bid=yb, yes_ask=y, no_bid=nb, no_ask=n, p_over=round(p_over, 4), p_push=0.0,
                         over_take=int(100 * p_over) - 4, over_rest=int(100 * p_over) - 7, under_take=int(100 * (1 - p_over)) - 4, under_rest=int(100 * (1 - p_over)) - 7))
    return rows


T = {}
T['games'] = [
    game('g1', 'nfl', 'BUF', 'LAR', 'Bills', 'Rams', 'half', status='STATUS_HALFTIME', half_away=13, half_home=7, half_at=ago(3), away_score=13, home_score=7,
         period=2, clock='0:00', detail='Half', pre_total=55.5, pre_home_spread=-3.5),
    game('g2', 'cfb', 'UTAH', 'COLO', 'Utah', 'Colorado', 'early3', half_away=13, half_home=0, half_at=ago(19), away_score=13, home_score=7,
         period=3, clock='13:20', detail='13:20 - 3rd', pre_total=45.5, pre_home_spread=3.0),
    game('g3', 'nfl', 'WSH', 'SF', 'Commanders', '49ers', 'pre', status='STATUS_SCHEDULED', start_utc=iso(now + dt.timedelta(hours=2)), pre_total=46.5, pre_home_spread=-7.0),
    game('g4', 'cfb', 'TULN', 'RICE', 'Tulane', 'Rice', 'live', away_score=7, home_score=3, period=1, clock='4:12', detail='4:12 - 1st', pre_total=49.5, pre_home_spread=9.5),
    game('g5', 'nfl', 'DAL', 'GB', 'Cowboys', 'Packers', 'post', status='STATUS_FINAL', half_away=0, half_home=17, half_at=ago(190), away_score=13, home_score=23,
         final_away=13, final_home=23, period=4, clock='0:00', detail='Final', pre_total=47.5, pre_home_spread=-6.5, date_et=yday),
]
for gid, (sp, aw, hm, ev, d) in {'g6': ('cfb', 'PSU', 'MICH', 'KXNCAAFTOTAL-26OCT18PSUMICH', sat), 'g7': ('cfb', 'TULN', 'RICE', 'KXNCAAFTOTAL-26OCT18TULNRICE', sat),
                                   'g8': ('nfl', 'LAC', 'KC', 'KXNFLTOTAL-26OCT19LACKC', yday), 'g9': ('cfb', 'FRES', 'SDSU', 'KXNCAAFTOTAL-26OCT18FRESSDSU', sat),
                                   'g10': ('nfl', 'BUF', 'LV', 'KXNFLTOTAL-26OCT19BUFLV', yday)}.items():
    T['games'].append(game(gid, sp, aw, hm, aw, hm, 'post', kalshi_total_event=ev, date_et=d, status='STATUS_FINAL'))
# finals the mock alerts grade against: g8 34 (all three unders win), g6 72 (over 69.5 wins, the backups lose), g9 48 (middle hits), g7 55 (over 62.5 loses)
for gid, (fa, fh) in {'g8': (18, 16), 'g6': (34, 38), 'g9': (24, 24), 'g7': (38, 17), 'g10': (33, 30)}.items():
    g = next(x for x in T['games'] if x['id'] == gid); g.update(final_away=fa, final_home=fh, away_score=fa, home_score=fh)

g1_sug = dict(taken_at=ago(0), game_id='g1', sport='nfl', game='BUF @ LAR', date_et=today, event_ticker='KXNFLTOTAL-26OCT20BUFLAR', phase='half', total=55.5, home_spread=-3.5,
              half_away=13, half_home=7, away_score=13, home_score=7, mu=27.4, sd=10.2, fair_line=47.5, market_line=45.5,
              best_single='over 42.5 @59', best_single_edge_c=4.6, best_mid='Y42.5@59+N48.5@45', best_mid_edge_c=3.4, n_plays=2,
              singles=[dict(single('over', 42.5, 59, 121, 0.046), since=ago(2)), single('under', 51.5, 66, 82, 0.012, ok=False), single('over', 45.5, 47, 150, 0.004, ok=False)],
              mids=[dict(mid(42.5, 59, 48.5, 45, 118, 0.034), since=ago(0)), mid(42.5, 59, 51.5, 34, 96, 0.021, ok=False, p_mid=0.31), mid(45.5, 47, 48.5, 45, 70, 0.011, ok=False, p_mid=0.12)],
              bankroll=3590, max_risk=89.75, max_cost=269.25)
g2_sug = dict(g1_sug, taken_at=ago(6), game_id='g2', sport='cfb', game='UTAH @ COLO', event_ticker='KXNCAAFTOTAL-26OCT20UTAHCOLO', phase='early3', total=45.5, home_spread=3.0,
              half_away=13, half_home=0, away_score=13, home_score=0, mu=22.1, sd=11.4, fair_line=35.5, market_line=38.5, best_single='under 35.5 @27', best_single_edge_c=10.7,
              n_plays=1, singles=[single('under', 35.5, 27, 88, 0.107)], mids=[mid(32.5, 60, 38.5, 42, 60, 0.012, ok=False)])
g5_sug = dict(g1_sug, taken_at=ago(188), game_id='g5', sport='nfl', game='DAL @ GB', date_et=yday, event_ticker='KXNFLTOTAL-26OCT19DALGB', total=47.5, home_spread=-6.5,
              half_away=0, half_home=17, away_score=0, home_score=17, fair_line=42.5, market_line=45.0, n_plays=2, singles=[single('under', 43.5, 44, 147, 0.052)], mids=[])
g7_sug = dict(g1_sug, taken_at=ago(2200), game_id='g7', sport='cfb', game='TULN @ RICE', date_et=sat, event_ticker='KXNCAAFTOTAL-26OCT18TULNRICE', total=63.5, home_spread=6.5,
              half_away=21, half_home=17, away_score=21, home_score=17, fair_line=66.5, market_line=60.5, n_plays=1,
              singles=[single('over', 62.5, 51, 187, 0.04), single('over', 65.5, 40, 150, 0.01, ok=False)], mids=[])
T['suggestions'] = [g1_sug, g2_sug, g5_sug, g7_sug]
T['quote_snapshots'] = quotes('g1', g1_sug['taken_at'], 47.5, {39.5: (74, 78, 21, 25), 42.5: (56, 59, 40, 44), 45.5: (44, 47, 52, 56), 48.5: (33, 37, 61, 65),
                                                                 51.5: (24, 28, 70, 74), 54.5: (13, 17, 81, 85)}, 'KXNFLTOTAL-26OCT20BUFLAR')
T['desk_state'] = [
    dict(id='worker', state={}, last_beat=ago(0), note='5 games: half 1, early3 1, live 1, pre 1, post 1; next pass 5s', updated_at=ago(0)),
    dict(id='pregame', state={'g3': dict(line=46.5, legs=[dict(side='over', k=45.5, c=53), dict(side='under', k=47.5, c=52)], at=ago(1))}, last_beat=ago(0), note='1 games', updated_at=ago(0)),
    dict(id='held', state={'KXNFLTOTAL-26OCT20WSHSF': dict(game='WSH @ SF', game_id='g3', sport='nfl', phase='pre', at=ago(1), built=[],
        legs=[dict(ticker='KXNFLTOTAL-26OCT20WSHSF-47', side='yes', strike=46.5, shares=100, paid_c=51.0, free_c=45, free_rest_c=47, sell=dict(bid_c=55, pnl=2.74),
                   targets=[dict(kind='under', strike=49.5, numbers=3, free_c=45, free_rest_c=47, target_c=56, ask_c=52), dict(kind='under', strike=50.5, numbers=4, free_c=45, free_rest_c=47, target_c=60, ask_c=45)],
                   best=dict(tier='free', kind='under', strike=50.5, price_c=45, numbers=4, lo=47, hi=50, pairs=104, cost=48.4, leg_cost=46.8, win=104.4, lose=0.2, slack_c=12.0, held_alone=0.2, other_alone=3.1, both=104.4))]),
        'KXNFLTOTAL-26OCT20BUFLAR': dict(game='BUF @ LAR', game_id='g1', sport='nfl', phase='half', at=ago(1), built=[],
        legs=[dict(ticker='KXNFLTOTAL-26OCT20BUFLAR-53', side='no', strike=52.5, shares=60, paid_c=58.0, free_c=38, free_rest_c=40, sell=None, targets=[], best=None)]),
        'KXNFLTOTAL-26OCT26LACKC': dict(game='LAC @ KC', game_id='g8', sport='nfl', phase='pre', at=ago(2), built=[],
        legs=[dict(ticker='KXNFLTOTAL-26OCT26LACKC-51', side='no', strike=50.5, shares=100, paid_c=51.0, free_c=45, free_rest_c=47, sell=None,
                   targets=[dict(kind='over', strike=48.5, numbers=2, free_c=45, free_rest_c=47, target_c=52, ask_c=58), dict(kind='over', strike=46.5, numbers=4, free_c=45, free_rest_c=47, target_c=60, ask_c=53), dict(kind='over', strike=44.5, numbers=6, free_c=45, free_rest_c=47, target_c=67, ask_c=70)],
                   best=None)])}, last_beat=ago(0), note='3 events', updated_at=ago(0)),
]
T['positions'] = [
    dict(ticker='KXNFLTOTAL-26OCT20WSHSF-47', event_ticker='KXNFLTOTAL-26OCT20WSHSF', position=100, total_traded=51.0, exposure=51.0, realized_pnl=0, fees_paid=1.7, settlement_status='unsettled', last_updated=ago(40), synced_at=ago(1)),
    dict(ticker='KXNFLTOTAL-26OCT20BUFLAR-53', event_ticker='KXNFLTOTAL-26OCT20BUFLAR', position=-60, total_traded=34.8, exposure=34.8, realized_pnl=0, fees_paid=1.0, settlement_status='unsettled', last_updated=ago(4), synced_at=ago(1)),
    dict(ticker='KXNFLSPREAD-26OCT20WSHSF-SF7', event_ticker='KXNFLSPREAD-26OCT20WSHSF', position=40, total_traded=19.2, exposure=19.2, realized_pnl=0, fees_paid=0.6, settlement_status='unsettled', last_updated=ago(90), synced_at=ago(1)),
    dict(ticker='KXNFLRECYDS-26OCT20WSHSF-DEEBO60', event_ticker='KXNFLRECYDS-26OCT20WSHSF', position=25, total_traded=11.0, exposure=11.0, realized_pnl=0, fees_paid=0.4, settlement_status='unsettled', last_updated=ago(120), synced_at=ago(1)),
    dict(ticker='KXNFLTOTAL-26OCT19DALGB-44', event_ticker='KXNFLTOTAL-26OCT19DALGB', position=0, total_traded=64.9, exposure=0, realized_pnl=82.1, fees_paid=2.3, settlement_status='settled', last_updated=ago(300), synced_at=ago(1)),
    dict(ticker='KXNCAAFTOTAL-26OCT18FRESSDSU-50', event_ticker='KXNCAAFTOTAL-26OCT18FRESSDSU', position=0, total_traded=30.0, exposure=0, realized_pnl=69.5, fees_paid=2.4, settlement_status='settled', last_updated=ago(2000), synced_at=ago(1)),
    dict(ticker='KXNCAAFTOTAL-26OCT18TULNRICE-63', event_ticker='KXNCAAFTOTAL-26OCT18TULNRICE', position=0, total_traded=90.0, exposure=0, realized_pnl=-90.0, fees_paid=0, settlement_status='settled', last_updated=ago(2000), synced_at=ago(1)),
]
T['portfolio_snapshots'] = [dict(taken_at=ago(1), balance=4100.57, portfolio_value=536.72)]


def result(gid, sport, gm, date, half, total, spread, fair, mkt, final, ft, singles, m=None, rest=None, settled_min=200, shadow=False, q3=None):
    """One graded game. q3 = (score, fair, mkt, singles) adds the end-of-third window (NBA) on the same row."""
    sh = dict(at=ago(settled_min + 120), total=total, spread=spread, h1a=int(half.split('-')[0]), h1h=int(half.split('-')[1]), mu=20.0, sd=10.0, fair=fair, mkt=mkt, singles=singles, mid=m, rest_mid=rest)
    if shadow:
        sh['shadow'] = True
    first = singles[0] if singles else None
    win = first and (ft > first['line'] if first['kind'] == 'over' else ft < first['line'])
    pnl = (first['contracts'] - first['cost'] if win else -first['cost']) if first else 0
    mp = None
    if m:
        hit = m['a_line'] < ft < m['b_line']
        mp = round((2 * m['pairs'] - m['cost']) if hit else (m['pairs'] - m['cost']), 2)
    rp = None
    if rest:
        hit = rest['a_line'] < ft < rest['b_line']
        rp = round((2 * rest['pairs'] - rest['cost']) if hit else (rest['pairs'] - rest['cost']), 2)
    row = dict(id=len(RID) + 1, settled_at=ago(settled_min), sport=sport, game=gm, date_et=date, half=half, total=total, home_spread=spread, fair=fair, mkt=mkt, final=final, final_total=ft, flickers=FL.get(gid),
               model_err=abs(ft - fair), mkt_err=abs(ft - mkt) if mkt is not None else None, n_plays=len(singles) + (1 if m else 0),
               plays_cost=round(first['cost'], 2) if first else 0, plays_pnl=round(pnl, 2), mid_pnl=mp, plays='', rest_mid='', rest_mid_pnl=rp, game_id=gid, sheet=sh,
               q3_score=None, q3_fair=None, q3_mkt=None, q3_n_plays=None, q3_plays_cost=None, q3_plays_pnl=None, q3_rest_mid_pnl=None, sheet_q3=None, flickers_q3=None)
    RID.append(gid)
    if q3:
        score, f3, m3, s3 = q3
        lead = s3[0] if s3 else None
        w3 = lead and (ft > lead['line'] if lead['kind'] == 'over' else ft < lead['line'])
        row.update(q3_score=score, q3_fair=f3, q3_mkt=m3, q3_n_plays=len(s3), q3_plays_cost=round(lead['cost'], 2) if lead else 0,
                   q3_plays_pnl=round((lead['contracts'] - lead['cost']) if w3 else -lead['cost'], 2) if lead else 0, flickers_q3=[],
                   sheet_q3=dict(at=ago(settled_min + 40), total=total, spread=spread, h1a=int(score.split('-')[0]), h1h=int(score.split('-')[1]), fair=f3, mkt=m3, singles=s3, mid=None, rest_mid=None))
    return row


S = lambda kind, line, c, n, **kw: dict(kind=kind, line=line, price_c=c, contracts=n, cost=round(n * c / 100 + 0.07 * n * c / 100 * (1 - c / 100), 2), **kw)
RID = []   # results ids in the order the rows were made
FL = {
    'g5': [dict(kind='single', side='under', line=40.5, first=ago(190), last=ago(188), n=3, rows=40, secs=95, best_edge_c=5.2, price_c=31, contracts=118, cost=38.8, at=ago(189), pushed=False, win=True, pnl=79.2),
           dict(kind='single', side='under', line=43.5, first=ago(192), last=ago(185), n=38, rows=40, secs=420, best_edge_c=6.1, price_c=44, contracts=147, cost=68.4, at=ago(190), pushed=True, win=True, pnl=78.6),
           dict(kind='mid', a_line=37.5, b_line=43.5, first=ago(187), last=ago(187), n=1, rows=40, secs=0, best_edge_c=3.2, a_price=62, b_price=44, pairs=60, cost=65.6, at=ago(187), pushed=False, win=False, pnl=-5.6)],
    'g6': [dict(kind='single', side='over', line=27.5, first=ago(1905), last=ago(1904), n=1, rows=22, secs=0, best_edge_c=3.4, price_c=22, contracts=160, cost=36.0, at=ago(1905), pushed=False, win=True, pnl=124.0),
           dict(kind='single', side='over', line=24.5, first=ago(1920), last=ago(1900), n=22, rows=22, secs=1200, best_edge_c=7.0, price_c=55, contracts=230, cost=130.6, at=ago(1910), pushed=True, win=True, pnl=99.4)],
    'g7': [dict(kind='single', side='under', line=68.5, first=ago(2095), last=ago(2093), n=2, rows=18, secs=40, best_edge_c=3.1, price_c=60, contracts=90, cost=55.3, at=ago(2095), pushed=False, win=True, pnl=34.7)],
}
T['results'] = [
    result('g5', 'nfl', 'DAL @ GB', yday, '0-17', 47.5, -6.5, 42.5, 45.0, 'DAL 13, GB 23', 36, [S('under', 43.5, 44, 147), S('under', 40.5, 33, 110)],
           rest=dict(a_line=40.5, a_price=52, b_line=43.5, b_price=52, pairs=129, cost=134.16), settled_min=180),
    result('g8', 'nfl', 'LAC @ KC', yday, '3-19', 41.5, -5.5, 41.5, 41.5, 'LAC 6, KC 22', 28, [], rest=dict(a_line=40.5, a_price=49, b_line=43.5, b_price=57, pairs=125, cost=132.5), settled_min=420),
    result('g10', 'nfl', 'BUF @ LV', yday, '13-13', 50.5, -5.0, 52.5, 53.0, 'BUF 33, LV 30', 63, [], rest=dict(a_line=50.5, a_price=53, b_line=53.5, b_price=51, pairs=129, cost=134.16), settled_min=600),
    result('g6', 'cfb', 'PSU @ MICH', sat, '3-7', 44.5, -3.5, 27.5, 25.5, 'PSU 20, MICH 24', 44, [S('over', 24.5, 55, 230)], settled_min=1900),
    result('g9', 'cfb', 'FRES @ SDSU', sat, '10-14', 51.5, 2.5, 48.5, 49.5, 'FRES 24, SDSU 24', 48,
           [], m=dict(a_line=45.5, a_price=55, b_line=50.5, b_price=52, pairs=120, cost=129.9), settled_min=1950),
    result('g7', 'cfb', 'TULN @ RICE', sat, '21-17', 63.5, 6.5, 66.5, 60.5, 'TULN 28, RICE 24', 52, [S('over', 62.5, 48, 187)], settled_min=2100),
    # what the record splits out or counts apart: a spot-lane play, a shadow play (college basketball's shadow week, in
    # the record), an end-of-third misread (the fair line 50 points off Kalshi's), a shadow play off a wrong half score
    # (a misread too), and two plays from the test weeks before go-live
    result('g11', 'nfl', 'PIT @ CLE', yday, '10-14', 41.5, -3.0, 45.5, 44.5, 'PIT 20, CLE 27', 47, [S('over', 44.5, 46, 24, lane='home_fav_trailing')], settled_min=700),
    result('g12', 'cbb', 'DUQ @ DAY', yday, '31-38', 139.5, -8.5, 141.5, 143.0, 'DUQ 64, DAY 71', 135, [S('under', 141.5, 57, 40)], settled_min=800, shadow=True),
    result('g13', 'nba', 'DEN @ OKC', sat, '58-61', 229.5, -4.5, 232.5, 232.0, 'DEN 110, OKC 118', 228, [],
           rest=dict(a_line=229.5, a_price=49, b_line=235.5, b_price=52, pairs=60, cost=61.3), settled_min=2300,
           q3=('64-70', 182.5, 232.5, [S('under', 215.5, 17, 529)])),
    result('g14', 'cfb', 'WSU @ ORST', '2026-10-17', '10-27', 52.5, -18.5, 61.5, 63.5, 'WSU 30, ORST 48', 78, [S('under', 61.5, 36, 220)], settled_min=62000),
    result('g15', 'nfl', 'NYG @ PHI', '2026-10-18', '6-13', 44.5, -6.5, 40.5, 41.5, 'NYG 13, PHI 23', 36, [S('under', 40.5, 52, 95)], settled_min=60500),
    result('g16', 'cbb', 'LEM @ CREI', '2026-11-05', '8-47', 155.5, -29.0, 135.5, 152.0, 'LEM 55, CREI 83', 138, [S('under', 141.5, 21, 87)], settled_min=34500, shadow=True),
]


def scratched(row, why, real):
    """The row as watch.scratch leaves it when ESPN corrects the break score: nothing graded, the pushed sheet kept
    whole under `voided` (a PLAY here), the real score in its place."""
    pushed = dict(row['sheet'], kind='play', lead='single', slot='half', title=f"PLAY: {row['game']} (half, {row['sport'].upper()})")
    a, h = (int(x) for x in real.split('-'))
    row.update(half=real, fair=None, model_err=None, n_plays=0, plays_cost=0, plays_pnl=0, plays=f'void ({why})',
               sheet=dict(void=why, voided=pushed, lead='rest', singles=[], mid=None, rest_mid=None, h1a=a, h1h=h, total=row['total'], spread=row['home_spread'], fair=None, mkt=row['mkt'],
                          at=ago(1438), stage='half', slot='half', kind='update', title=f"SCRATCH: {row['game']} (half, {row['sport'].upper()})"))
    return row


# a PLAY the desk scratched seven seconds after the push (S Illinois vs East Carolina, Nov 21): on no record, on both lists
T['results'].append(scratched(result('g17', 'cbb', 'SIU VS ECU', yday, '47-36', 157.5, -1.5, 164.5, 169.0, 'SIU 85, ECU 69', 154, [S('under', 170.5, 56, 18)], settled_min=1300),
                              'bad half score 47-36, real 49-38', '49-38'))
# the auto orders box and its kill switch
def order(i, gid, sport, side, strike, price, n, pair, status, phase=None, secs=None, pnl=None, final=None, mode='shadow', kind='rest'):
    return dict(client_order_id=f'c0ffee00-0000-4000-8000-{i:012d}', created_at=ago(2400 - i), game_id=gid, sport=sport, mode=mode, status=status, kind=kind, stage='half', side=side,
                strike=strike, price_c=price, count=n, cost=round(n * price / 100, 2), reason='rest_mid', pair=pair, filled_count=n if status == 'filled' else None,
                fill_price_c=price if status == 'filled' else None, touched_at=ago(2300 - i) if status in ('touched', 'filled') else None, touch_phase=phase, touch_s=secs, pnl=pnl, final_total=final)
T['orders'] = [
    order(1, 'g13', 'nba', 'yes', 229.5, 49, 60, '229.5/235.5', 'touched', 'half', 45, pnl=-29.4, final=228),
    order(2, 'g13', 'nba', 'no', 235.5, 52, 60, '229.5/235.5', 'touched', 'live', 1500, pnl=28.8, final=228),
    order(3, 'g8', 'nfl', 'yes', 40.5, 49, 125, '40.5/43.5', 'expired'),
    order(4, 'g8', 'nfl', 'no', 43.5, 57, 125, '40.5/43.5', 'touched', 'half', 200, pnl=53.75, final=28),
    order(5, 'g12', 'cbb', 'no', 141.5, 57, 8, None, 'filled', pnl=3.3, final=135, mode='live'),
]
T['control'] = [dict(id='trade', kill=False, note='auto orders: kill true stops every send', updated_at=ago(5000))]
def psheet(lead, singles, mid=None, rest=None, **kw):
    return dict(lead=lead, singles=singles, mid=mid, rest_mid=rest, total=kw.get('total', 47.5), spread=kw.get('spread', -3.5), h1a=kw.get('h1a', 3), h1h=kw.get('h1h', 3), fair=kw.get('fair', 42.5), mkt=kw.get('mkt', 44.5))
T['alerts'] = [
    dict(id=6, sent_at=ago(3), game_id='g1', sport='nfl', slot='half', kind='play', priority='high', title='PLAY: Bills 13, Rams 7 (half, NFL)',
         body='Bills 13, Rams 7 at the half. Pregame o/u 55.5, Rams -3.5. Fair 47.5, Kalshi 45.5.\n\nBuy OVER 42.5 for $73 at 59c (-144), 121 shares. Best.\n\nKXNFLTOTAL-26OCT20BUFLAR', event_ticker='KXNFLTOTAL-26OCT20BUFLAR', channels='ntfy', suggestion_at=ago(3),
         sheet=psheet('single', [S('over', 42.5, 59, 121)], total=55.5, h1a=13, h1h=7, fair=47.5, mkt=45.5)),
    dict(id=5, sent_at=ago(300), game_id='g8', sport='nfl', slot='half', kind='play', priority='high', title='PLAY: Cardinals 3, Rams 3 (half, NFL)',
         body='Fair 30.5. Book 31.5.\n\nBuy UNDER 37.5 for $90 at 17c (+488)\nBuy UNDER 40.5 for $90 at 27c (+270)\nBuy UNDER 43.5 for $90 at 35c (+186)\nBest first. The others are backups if that price is gone, not a stack.\n\nKXNFLTOTAL-26OCT19LACKC', event_ticker='KXNFLTOTAL-26OCT19LACKC', channels='ntfy', suggestion_at=ago(300),
         sheet=psheet('single', [S('under', 37.5, 17, 529), S('under', 40.5, 27, 333), S('under', 43.5, 35, 257)], total=41.5, fair=30.5, mkt=38.5)),
    dict(id=4, sent_at=ago(2000), game_id='g6', sport='cfb', slot='q3', kind='play', priority='high', title='PLAY: Navy 20, UTSA 21 (Q3, CFB)',
         body='Fair 72.5. Book 71.5.\n\nBuy OVER 69.5 for $68 at 48c (+108)\nBuy OVER 72.5 for $49 at 39c (+156)\nBuy OVER 78.5 for $36 at 22c (+355)\nBest first. The others are backups if that price is gone, not a stack.\n\nKXNCAAFTOTAL-26OCT18PSUMICH', event_ticker='KXNCAAFTOTAL-26OCT18PSUMICH', channels='ntfy', suggestion_at=ago(2000),
         sheet=psheet('single', [S('over', 69.5, 48, 141), S('over', 72.5, 39, 125), S('over', 78.5, 22, 163)], total=66, h1a=20, h1h=21, fair=72.5, mkt=70.5)),
    dict(id=3, sent_at=ago(2010), game_id='g6', sport='cfb', slot='half', kind='update', priority='default', title='UPDATE: Navy 20, UTSA 21 (half, CFB)',
         body='Fair 69.5. Book 70.5.\n\nREST A MIDDLE (cancel unfilled legs when the 3rd starts):\nOver 66.5 at 55c, 60 sh ($33)\nUnder 72.5 at 52c, 60 sh ($31)\n67 to 72 pays +$56 (18%). Any other final -$4. One leg alone is a fair single.\n\nKXNCAAFTOTAL-26OCT18PSUMICH', event_ticker='KXNCAAFTOTAL-26OCT18PSUMICH', channels='ntfy', suggestion_at=ago(2010),
         sheet=psheet('rest', [], rest=dict(a_line=66.5, a_price=55, b_line=72.5, b_price=52, pairs=60, cost=64.2), total=66, h1a=20, h1h=21, fair=72.5, mkt=70.5)),
    dict(id=2, sent_at=ago(2100), game_id='g9', sport='cfb', slot='half', kind='play', priority='high', title='PLAY: FRES 10, SDSU 14 (half, CFB)',
         body='MIDDLE: Buy OVER 45.5 at 55c + UNDER 50.5 at 52c, 120 shares each.\n\nKXNCAAFTOTAL-26OCT18FRESSDSU', event_ticker='KXNCAAFTOTAL-26OCT18FRESSDSU', channels='ntfy', suggestion_at=ago(2100),
         sheet=psheet('mid', [], mid=dict(a_line=45.5, a_price=55, b_line=50.5, b_price=52, pairs=120, cost=129.9), total=51.5, h1a=10, h1h=14, fair=48.5, mkt=49.5)),
    dict(id=1, sent_at=ago(2200), game_id='g7', sport='cfb', slot='half', kind='play', priority='high', title='PLAY: TULN 21, RICE 17 (half, CFB)',
         body='Buy OVER 62.5 for $90 at 51c, 187 shares.\n\nKXNCAAFTOTAL-26OCT18TULNRICE', event_ticker='KXNCAAFTOTAL-26OCT18TULNRICE', channels='ntfy', suggestion_at=ago(2200), sheet=None),
    # the SCRATCH that took a PLAY's row (one row a game and slot): its sheet keeps the play it voided
    dict(id=7, sent_at=ago(1438), game_id='g17', sport='cbb', slot='half', kind='update', priority='high', title='SCRATCH: S Illinois 49, East Carolina 38 (half, CBB)',
         body="The last push on this game priced a wrong score, 47-36. ESPN now shows 49-38 and the game is still at the half, so nobody scored: the read was bad.\n\nDon't buy anything from that push. If you did, sell it back. "
              'A fresh read on the real score follows if anything clears.\n\nKXNCAAMBTOTAL-26NOV21SIUECU', event_ticker='KXNCAAMBTOTAL-26NOV21SIUECU', channels='ntfy', suggestion_at=ago(1438),
         sheet=next(r for r in T['results'] if r['game_id'] == 'g17')['sheet']),
]


# ---------- a PostgREST just big enough for the screens ----------
def pick(row, select):
    if not select or select == '*':
        return row
    out = {}
    for part in select.split(','):
        part = part.strip()
        if ':' in part:
            alias, expr = part.split(':', 1)
        else:
            alias, expr = part, part
        if '->' in expr:
            col, *path = expr.split('->')
            v = row.get(col)
            for key in path:   # an index into a list or a key of an object; anything missing along the way is null
                if isinstance(v, list):
                    v = v[int(key)] if key.isdigit() and len(v) > int(key) else None
                else:
                    v = v.get(key) if isinstance(v, dict) else None
            out[alias] = v
        else:
            out[alias] = row.get(expr)
    return out


def matches(row, col, cond):
    op, _, val = cond.partition('.')
    v = row.get(col)
    if op == 'eq':
        return str(v) == val
    if op == 'neq':
        return str(v) != val
    if op == 'gte':
        return v is not None and str(v) >= val
    if op == 'gt':
        return v is not None and float(v) > float(val)
    if op == 'in':
        return str(v) in [x.strip().strip('"') for x in val.strip('()').split(',')]
    if op == 'is':
        return (v is None) == (val == 'null')
    if op == 'like':   # like.void% (or the * PostgREST also takes): the pattern against the whole value
        pat = '.*'.join(re.escape(x) for x in re.split(r'[%*]', val))
        return v is not None and re.fullmatch(pat, str(v), re.S) is not None
    if op == 'not':
        return not matches(row, col, val)
    return True


MAX_ROWS = 1000   # Supabase's own cap on one request: a longer select comes back cut to this, which is what everyRow() pages past


def query(table, qs):
    """(rows, total): the page asked for and how many rows matched in all (the exact count a client can ask for)."""
    rows = list(T.get(table, []))
    params = parse_qsl(qs, keep_blank_values=True)
    select, order, limit, offset = '*', None, None, 0
    for k, v in params:
        if k == 'select':
            select = v
        elif k == 'order':
            order = v
        elif k == 'limit':
            limit = int(v)
        elif k == 'offset':
            offset = int(v)
        elif k == 'or':   # or=(a.gt.0,b.gt.0): any one of the conditions
            conds = [c.split('.', 1) for c in v.strip('()').split(',')]
            rows = [r for r in rows if any(matches(r, col, cond) for col, cond in conds)]
        else:
            rows = [r for r in rows if matches(r, k, v)]
    for part in reversed(order.split(',')) if order else []:   # the last key first, so the first key decides
        col, _, direction = part.partition('.')
        rows.sort(key=lambda r: (r.get(col) is None, r.get(col)), reverse=direction == 'desc')
    total = len(rows)
    rows = rows[offset:offset + min(limit if limit is not None else MAX_ROWS, MAX_ROWS)]
    return [pick(r, select) for r in rows], total


def handle(route, request):
    u = urlparse(request.url)
    if '/rest/v1/' in u.path:
        table = u.path.split('/rest/v1/')[1].strip('/')
        rows, total = query(table, u.query)
        accept = request.headers.get('accept', '')
        if 'vnd.pgrst.object' in accept:
            body = json.dumps(rows[0]) if rows else json.dumps({'code': 'PGRST116', 'details': 'The result contains 0 rows', 'message': 'JSON object requested, multiple (or no) rows returned'})
            return route.fulfill(status=200 if rows else 406, content_type='application/json', body=body)
        # the exact count rides on Content-Range, as PostgREST sends it when asked (Prefer: count=exact)
        offset = next((int(v) for k, v in parse_qsl(u.query) if k == 'offset'), 0)
        span = f'{offset}-{offset + len(rows) - 1}' if rows else '*'
        return route.fulfill(status=200, content_type='application/json', body=json.dumps(rows),
                             headers={'content-range': f'{span}/{total}', 'access-control-expose-headers': 'content-range'})
    if '/auth/v1/' in u.path:
        return route.fulfill(status=200, content_type='application/json', body=json.dumps(session()))
    return route.fulfill(status=404, body='')


def session():
    return dict(access_token='mock', refresh_token='mock', token_type='bearer', expires_in=86400, expires_at=int(time.time()) + 86400,
                user=dict(id='u1', aud='authenticated', role='authenticated', email='nick@example.com', app_metadata={}, user_metadata={}, created_at=ago(0)))


ROUTES = {'today': '/', 'bets': '/bets/', 'alerts': '/alerts/', 'calc': '/calc/', 'calc-free': '/calc/?s=nfl&o=46.5&u=50.5&a=45&b=51', 'record': '/record/', 'desk': '/desk/?g=g1', 'desk-stale': '/desk/?g=g2', 'ledger': '/ledger/'}


def main(only=None):
    os.makedirs(OUT, exist_ok=True)
    env = dict(os.environ, NEXT_PUBLIC_SUPABASE_URL=FAKE, NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY='sb_publishable_mock', NEXT_TELEMETRY_DISABLED='1', PORT=str(PORT))
    # its own process group, so the stop below takes next-server down with npx (stopping npx alone left it running on
    # the port, and the next run's pages never loaded)
    dev = subprocess.Popen(['npx', 'next', 'dev', '-p', str(PORT)], cwd=APP, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           start_new_session=True)
    try:
        for _ in range(600):
            line = dev.stdout.readline()
            if 'Ready' in line or 'ready' in line:
                break
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            ctx.route(f'{FAKE}/**', handle)
            ctx.add_init_script(f"try {{ localStorage.setItem('halftime-desk-auth', {json.dumps(json.dumps(session()))}); }} catch (e) {{}}")
            page = ctx.new_page()
            page.on('console', lambda m: print('console', m.type, m.text) if m.type in ('error', 'warning') and 'Download the React DevTools' not in m.text else None)
            for name, path in ROUTES.items():
                if only and name != only:
                    continue
                page.set_default_navigation_timeout(180000)
                page.goto(f'http://localhost:{PORT}{path}', wait_until='domcontentloaded')
                page.wait_for_timeout(2500)
                shot = os.path.join(OUT, f'{name}.png')
                page.screenshot(path=shot)                        # the phone's viewport: the screen scrolls inside the shell
                page.set_viewport_size({'width': 390, 'height': 2400})
                page.wait_for_timeout(300)
                page.screenshot(path=os.path.join(OUT, f'{name}-tall.png'))   # the whole screen, for review
                page.set_viewport_size({'width': 390, 'height': 844})
                print(f'{name}: {shot}')
            if only in (None, 'alerts'):   # Alerts with one push open at a time (opening one closes the other), one shot each:
                # alerts-open: the three-unders push, where both backups would have won; alerts-open-2: the Navy push,
                # where both backups would have lost
                page.goto(f'http://localhost:{PORT}/alerts/', wait_until='domcontentloaded'); page.wait_for_timeout(2500)
                page.set_viewport_size({'width': 390, 'height': 2400}); page.wait_for_timeout(300)
                for shot, title in (('alerts-open', 'Cardinals 3, Rams 3'), ('alerts-open-2', 'Navy 20, UTSA 21 \\(Q3')):
                    page.get_by_role('button', name=re.compile(title)).click(); page.wait_for_timeout(300)
                    page.screenshot(path=os.path.join(OUT, f'{shot}.png'))
                page.set_viewport_size({'width': 390, 'height': 844})
                print('alerts-open, alerts-open-2')
            if only in (None, 'record'):   # the Record screen with a row open and with every half shown
                page.goto(f'http://localhost:{PORT}/record/', wait_until='load')
                page.wait_for_timeout(2500)
                page.get_by_role('button', name=re.compile('DAL @ GB')).click()
                page.wait_for_timeout(300)
                page.set_viewport_size({'width': 390, 'height': 2400}); page.wait_for_timeout(300)
                page.screenshot(path=os.path.join(OUT, 'record-open.png'))
                # a row of the all-time table picks the sport: the NBA's record, its misread counted apart
                page.locator('button.strow', has_text='NBA').click()
                page.wait_for_timeout(300)
                page.screenshot(path=os.path.join(OUT, 'record-nba.png'))
                page.locator('button.strow', has_text='All').click()
                page.get_by_role('tab', name='Every half').click()
                page.wait_for_timeout(600)
                page.screenshot(path=os.path.join(OUT, 'record-all.png'))
                print('record-open, record-nba, record-all')
            browser.close()
    finally:
        try:
            os.killpg(dev.pid, signal.SIGTERM)
            dev.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(dev.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
