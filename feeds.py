"""Data feeds: ESPN scoreboards (scores, status, pregame odds) and Kalshi public market data.
No API keys needed. Every function returns plain dicts so the rest of the desk can run on fixtures."""
import re, json, time, unicodedata, datetime as dt
from zoneinfo import ZoneInfo

try:
    import requests
except ImportError:  # the engine and tests work without it
    requests = None

ET = ZoneInfo('America/New_York')
ESPN = {
    'nfl': 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard',
    'cfb': 'https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard?groups=80&limit=300',
    'nba': 'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard',
    # men's college basketball: groups=50 is Division I, and a Saturday in January has 150-odd games
    'cbb': 'https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard?groups=50&limit=400',
}
ESPN_LEAGUE = {'nfl': 'football/leagues/nfl', 'cfb': 'football/leagues/college-football', 'nba': 'basketball/leagues/nba',
               'cbb': 'basketball/leagues/mens-college-basketball'}
# Sports whose scoreboard lists one day at a time. ESPN's undated call keeps showing yesterday until about 11 AM ET,
# so a game that tips before then was first seen after its tip: no pregame line, never priced (21 college games
# from Nov 3 to Dec 11, 2026, every 10 and 11 AM tip, Georgia vs Cincinnati on Thanksgiving among them). For these
# sports the desk also asks for today's date by name until the undated board is showing it (watch.Desk.with_today).
DAILY = ('nba', 'cbb')
# The same scoreboards on ESPN's second host, tried once when the first does not answer.
ESPN_HOST, ESPN_ALT_HOST = 'site.api.espn.com', 'site.web.api.espn.com'
KALSHI = 'https://api.elections.kalshi.com/trade-api/v2'
SERIES = {'nfl': {'total': 'KXNFLTOTAL', 'spread': 'KXNFLSPREAD'}, 'cfb': {'total': 'KXNCAAFTOTAL', 'spread': 'KXNCAAFSPREAD'},
          'nba': {'total': 'KXNBATOTAL', 'spread': 'KXNBASPREAD'}, 'cbb': {'total': 'KXNCAAMBTOTAL', 'spread': 'KXNCAAMBSPREAD'}}
# Kalshi's team codes where they differ from ESPN's abbreviation (ticker KXNBATOTAL-26OCT20PHINYK is PHI at NYK; ESPN says NY).
# College codes are a bonus in match_event (the title's school names carry the match on their own, as in football);
# these are the ones seen in Kalshi's Nov 2-3, 2026 tickers.
KALSHI_CODES = {'nba': {'GS': 'GSW', 'NY': 'NYK', 'SA': 'SAS', 'NO': 'NOP', 'UTAH': 'UTA', 'WSH': 'WAS'},
                'cbb': {'TA&M': 'TXAM', 'MIZ': 'MIZZ', 'CSUF': 'CSF', 'TOW': 'TOWS', 'SPU': 'SPC', 'UL': 'ULL', 'NU': 'NW', 'LUC': 'LCHI',
                        'OU': 'OKLA', 'LIN': 'LINW', 'KC': 'UMKC', 'UIW': 'IW', 'GCU': 'GC', 'SC': 'SCAR', 'UTC': 'CHAT', 'HPU': 'HP',
                        'BTLR': 'BUT', 'CLE': 'CLEV', 'NOLA': 'UNO', 'UAPB': 'ARPB', 'IU': 'IND', 'MERC': 'MHU'}}
# Seconds left in Q3 above which the game still counts as 'early3' (the Q3 push slot): the first minute of football,
# the first 30 seconds of an NBA quarter (a basket comes in seconds, and the score-moved check then stops pricing).
EARLY3_SECONDS = {'nfl': 12 * 60, 'cfb': 13 * 60, 'nba': 11 * 60 + 30}
# The period whose end is the half: the second quarter everywhere but college basketball, which plays two
# 20-minute halves (ESPN numbers them 1 and 2), so its half is the end of period 1 and the second half is period 2.
HALF_PERIOD = {'cbb': 1}
# Sports with no second window: a basket comes in seconds, and the game has no quarter break after the half.
ONE_WINDOW = {'cbb'}
MONTHS = {m: i for i, m in enumerate(['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'], 1)}


def get_json(url, params=None, tries=3, timeout=20):
    last = None
    for i in range(tries):
        try:
            r = requests.get(url, params=params, timeout=timeout, headers={'User-Agent': 'halftime-desk/1.0'})
            if r.status_code == 200:
                return r.json()
            last = f'HTTP {r.status_code}'
        except Exception as e:  # network hiccup, retry
            last = str(e)
        time.sleep(1.5 * (i + 1))
    raise RuntimeError(f'GET {url} failed: {last}')


# ---------- ESPN ----------
def parse_clock(s):
    """'12:34' -> seconds; '0:00' -> 0; the NBA's last-minute forms '45.3', ':45.3' and '0.0' -> whole seconds;
    anything odd -> None"""
    s = str(s or '').strip()
    m = re.match(r'^(\d+):(\d\d)(?:\.\d+)?$', s)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    m = re.match(r'^:?(\d+(?:\.\d+)?)$', s)
    if m:
        return int(float(m.group(1)))
    return None


def parse_espn(data, sport):
    games = []
    for ev in data.get('events', []):
        comp = (ev.get('competitions') or [{}])[0]
        comps = comp.get('competitors') or []
        home = next((c for c in comps if c.get('homeAway') == 'home'), None)
        away = next((c for c in comps if c.get('homeAway') == 'away'), None)
        if not home or not away:
            continue
        st = ev.get('status') or comp.get('status') or {}
        typ = st.get('type') or {}
        def side(c):
            t = c.get('team') or {}
            ls = [x.get('value') for x in (c.get('linescores') or [])]
            return dict(abbr=t.get('abbreviation', ''), name=t.get('displayName', ''), loc=t.get('location', ''), short=t.get('shortDisplayName', ''),
                        score=int(float(c.get('score') or 0)), linescores=[int(float(v)) for v in ls if v is not None])
        odds = (comp.get('odds') or [{}])[0]
        vn = comp.get('venue') or {}
        venue = dict(name=vn.get('fullName', ''), city=(vn.get('address') or {}).get('city', ''), state=(vn.get('address') or {}).get('state', ''),
                     indoor=bool(vn.get('indoor'))) if vn else None
        try:
            when = dt.datetime.fromisoformat(ev['date'].replace('Z', '+00:00'))
        except Exception:
            when = None
        games.append(dict(
            id=str(ev.get('id')), sport=sport, name=ev.get('name', ''), short=ev.get('shortName', ''),
            start_utc=when.isoformat() if when else None, date_et=when.astimezone(ET).strftime('%Y-%m-%d') if when else None,
            home=side(home), away=side(away), neutral=bool(comp.get('neutralSite')), venue=venue,
            state=typ.get('state', ''), status=typ.get('name', ''), detail=typ.get('shortDetail', ''),
            period=int(st.get('period') or 0), clock=st.get('displayClock', ''), clock_s=parse_clock(st.get('displayClock')),
            odds_details=odds.get('details'), over_under=odds.get('overUnder'),
        ))
    return games


def scrub(text):
    """Error text that is safe to show outside the worker's own log (a push, the app's status line, a public
    Actions log): a URL's query string is cut and anything that reads like a key is starred. A failed Odds API
    call carries the key in its URL, and the exception text quotes the URL."""
    return ' '.join(scrub_lines(text).split())


def scrub_lines(text):
    """scrub() for text whose line breaks matter (a traceback)."""
    s = re.sub(r'(?i)\b(api_?key|token|secret|signature|key)=[^&\s\'")]+', r'\1=***', str(text or ''))
    return re.sub(r'(https?://[^\s\'"?)]+)\?[^\s\'")]*', r'\1?...', s)


SLATE_HOUR = 5   # a slate runs from 5 AM ET to 5 AM ET (a West Coast final lands after midnight); scripts/export_desk.py cuts its files the same way


def slate_day(now=None):
    """The day whose games the desk is on right now, YYYY-MM-DD: today in Eastern time from 5 AM on, yesterday
    before that. The hours after midnight belong to the night's last games; the new day's board is not asked
    for until they are over."""
    return ((now or clock_now()).astimezone(ET) - dt.timedelta(hours=SLATE_HOUR)).strftime('%Y-%m-%d')


def board_day(games):
    """The day a one-day scoreboard is showing when ESPN does not say: the Eastern date most of its games start
    on (a tip past midnight ET still sits on the board of the day before). None for an empty board."""
    days = {}
    for g in games:
        if g.get('date_et'):
            days[g['date_et']] = days.get(g['date_et'], 0) + 1
    return max(sorted(days), key=lambda d: days[d]) if days else None


def espn_data(sport, date_yyyymmdd=None):
    """The scoreboard JSON for a sport, the undated board or one day's by date. ESPN's second host is tried once
    when the first does not answer, and believed only when what comes back is a scoreboard (an events list):
    an empty answer from a wrong address must read as no answer, never as a day with no games."""
    url = ESPN[sport]
    params = {'dates': date_yyyymmdd} if date_yyyymmdd else None
    try:
        return get_json(url, params)
    except Exception as first:
        try:
            data = get_json(url.replace(ESPN_HOST, ESPN_ALT_HOST), params, tries=1)
        except Exception:
            raise first
        if not isinstance(data, dict) or not isinstance(data.get('events'), list):
            raise first
        print(f'espn {sport}: the first host did not answer ({scrub(first)}), read from {ESPN_ALT_HOST}')
        return data


def espn_games(sport, date_yyyymmdd=None):
    return parse_espn(espn_data(sport, date_yyyymmdd), sport)


def espn_board(sport, date_yyyymmdd=None):
    """(games, day): the scoreboard and the day it is showing, YYYY-MM-DD: ESPN's own day stamp when the board
    carries one, else the date most of its games start on. The day is what tells the desk that the undated
    board has not moved to today yet."""
    data = espn_data(sport, date_yyyymmdd)
    games = parse_espn(data, sport)
    day = (data.get('day') or {}).get('date') if isinstance(data.get('day'), dict) else None
    m = re.match(r'^(\d{4})-?(\d\d)-?(\d\d)', str(day or ''))
    return games, (f'{m.group(1)}-{m.group(2)}-{m.group(3)}' if m else board_day(games))


PERIOD_SECONDS = {'nba': 720, 'cbb': 1200}        # a quarter's clock; football 900; a college basketball half 1200
# A break can't come before this much wall clock has passed: the half after the listed start, the end of the
# third after the half was read (a quarter plus the halftime break). ESPN marks a quarter break with the NEXT
# period's number and a 0:00 clock, so "period 2, 0:00" can be the end of the first and "period 3, 0:00" the
# start of the third (Oct 24: Heat-Hornets priced 31-31 as the half, Warriors-Suns 54-57 as the end of the third).
# A college basketball first half runs about 45 minutes of wall clock and tips a few minutes after the listed
# start, so its floor is 35.
MIN_HALF_MINUTES = 50
MIN_HALF_MINUTES_BY_SPORT = {'cbb': 35}
MIN_Q3END_MINUTES = 30
MIN_Q3END_FROM_START = 95


def half_period(sport):
    """The period whose end is the half (2, or 1 in college basketball)."""
    return HALF_PERIOD.get(sport, 2)


def period_played(g, n, rec=None):
    """Evidence that period n was actually played: the desk saw its clock running (rec['seen']), or both teams
    have a linescore for it and somebody scored in it. A 0:00 clock on its own is not evidence, and neither is
    a linescore entry of 0-0 (ESPN can list the next period before it starts)."""
    if rec and str(n) in (rec.get('seen') or {}):
        return True
    ls_h, ls_a = g['home'].get('linescores') or [], g['away'].get('linescores') or []
    return len(ls_h) >= n and len(ls_a) >= n and (ls_h[n - 1] + ls_a[n - 1]) > 0


def note_clock(g, rec):
    """Remember a period whose clock the desk has seen running (strictly between 0 and the period length)."""
    secs = PERIOD_SECONDS.get(g.get('sport'), 900)
    c = g.get('clock_s')
    if g.get('state') == 'in' and c is not None and 0 < c < secs and g.get('period'):
        rec.setdefault('seen', {})[str(g['period'])] = True


def clock_now():
    """The wall clock the break guards read (tests replace it)."""
    return dt.datetime.now(dt.timezone.utc)


def _minutes_since(iso, now=None):
    try:
        t = dt.datetime.fromisoformat(str(iso).replace('Z', '+00:00'))
    except Exception:
        return None
    now = now or clock_now()
    return (now - t).total_seconds() / 60


def break_too_early(g, rec, stage, now=None):
    """A reason string when a break is being reported before it could have happened, else None."""
    if stage == 'half':
        m = _minutes_since(g.get('start_utc'), now)
        if m is not None and m < MIN_HALF_MINUTES_BY_SPORT.get(g.get('sport'), MIN_HALF_MINUTES):
            return f'half reported {m:.0f} min after the listed start'
        return None
    half_at = (rec or {}).get('half_at')
    if half_at:
        m = _minutes_since(half_at, now)
        if m is not None and m < MIN_Q3END_MINUTES:
            return f'end of 3rd reported {m:.0f} min after the half'
        return None
    m = _minutes_since(g.get('start_utc'), now)
    if m is not None and m < MIN_Q3END_FROM_START:
        return f'end of 3rd reported {m:.0f} min after the listed start'
    return None


def scores_add_up(g, n):
    """False when a team's first n period scores are all listed and do not add to its live score: one of the
    two numbers is wrong, and a break read on it is not a break. True when the periods are not all listed yet
    (nothing to check against). Nov 7: ESPN carried Georgia State at 36 for one read at the half of a 26-14 game,
    and the desk priced and pushed it."""
    for side in ('home', 'away'):
        ls = g[side].get('linescores') or []
        if len(ls) >= n and sum(ls[:n]) != g[side]['score']:
            return False
    return True


def half_score(g, rec=None):
    """(away_pts, home_pts) at the half, or None if not known yet. The live score counts as the half only with
    evidence the half's last period was played (period_played: the second quarter, or college basketball's
    first half) and only when it agrees with the period scores (scores_add_up); once the next period has started
    the linescores through the half are the half."""
    hp = half_period(g.get('sport'))
    if g['status'] == 'STATUS_HALFTIME' or (g['period'] == hp and g['clock_s'] == 0 and g['state'] == 'in'):
        if period_played(g, hp, rec) and scores_add_up(g, hp):
            return g['away']['score'], g['home']['score']
        return None
    if g['period'] >= hp + 1 and len(g['home']['linescores']) >= hp and len(g['away']['linescores']) >= hp:
        return sum(g['away']['linescores'][:hp]), sum(g['home']['linescores'][:hp])
    return None


def third_score(g, rec=None):
    """(away_pts, home_pts) at the end of the third quarter, or None if not known yet. Same rule: the live
    score is the end of the third only with evidence the third was played."""
    if g['period'] == 3 and (g['status'] == 'STATUS_END_PERIOD' or (g['clock_s'] == 0 and g['state'] == 'in')):
        if period_played(g, 3, rec) and scores_add_up(g, 3):
            return g['away']['score'], g['home']['score']
        return None
    if g['period'] >= 4 and len(g['home']['linescores']) >= 3 and len(g['away']['linescores']) >= 3:
        return sum(g['away']['linescores'][:3]), sum(g['home']['linescores'][:3])
    return None


def phase(g):
    """pre | approaching (Q2 under 5:00) | half | early3 | live | post
    NBA only, the second window: approaching3 (Q3 under 5:00) | q3end (the break before the 4th) | early4 (the first
    30 seconds of the 4th, while the score is still the end-of-third score). The NBA has no early3: a basket comes
    in seconds, so its second push slot is the end of the third instead of the start."""
    if g['state'] == 'pre':
        return 'pre'
    if g['state'] == 'post':
        return 'post'
    if g['status'] == 'STATUS_HALFTIME':
        return 'half'
    if g['sport'] in ONE_WINDOW:
        # College basketball: the half is the end of period 1. Approaching under 5:00 of the first half; the half
        # when ESPN shows it, or the second half at a full clock before the first basket (the score is still the
        # halftime score, and the moved-score check stops the pricing once it is not); live from there to the end.
        # The end of the game (period 2 under 5:00) is not a break.
        hp = half_period(g['sport'])
        if g['period'] == hp and g['clock_s'] is not None and g['clock_s'] <= 300:
            return 'approaching'
        if g['period'] == hp + 1 and g['clock_s'] == PERIOD_SECONDS.get(g['sport'], 900) and g['status'] == 'STATUS_IN_PROGRESS':
            return 'half'
        return 'live'
    if g['period'] == 2 and g['clock_s'] is not None and g['clock_s'] <= 300:
        return 'approaching'
    if g['sport'] == 'nba':
        if g['period'] == 3 and (g['status'] == 'STATUS_END_PERIOD' or g['clock_s'] == 0):
            return 'q3end'
        if g['period'] == 4 and g['clock_s'] is not None and g['clock_s'] >= 11 * 60 + 30:
            return 'early4'
        if g['period'] == 3 and g['clock_s'] is not None and g['clock_s'] <= 300:
            return 'approaching3'
        return 'live'
    if g['period'] == 3 and g['clock_s'] is not None and g['clock_s'] >= EARLY3_SECONDS.get(g['sport'], 13 * 60):
        return 'early3'
    return 'live'


def espn_lines(g):
    """Pregame spread (home perspective, minus = home favored) and total from ESPN's odds block, if present."""
    d, ou = g.get('odds_details'), g.get('over_under')
    spread = None
    if d:
        m = re.match(r'^\s*([A-Z]{2,5})\s*([+-]?\d+(?:\.\d+)?)', str(d))
        if m:
            team, num = m.group(1), float(m.group(2))
            if team == g['home']['abbr']:
                spread = num
            elif team == g['away']['abbr']:
                spread = -num
        elif re.match(r'^\s*(EVEN|PK|PICK)', str(d), re.I):
            spread = 0.0
    try:
        total = float(ou) if ou is not None else None
    except Exception:
        total = None
    return spread, total


def espn_odds_endpoint(sport, game_id):
    """Fallback pregame line from ESPN's odds endpoint: (home_spread, total) or (None, None)."""
    league = ESPN_LEAGUE.get(sport, 'football/leagues/college-football')
    try:
        data = get_json(f'https://sports.core.api.espn.com/v2/sports/{league}/events/{game_id}/competitions/{game_id}/odds', tries=1, timeout=8)
    except Exception:
        return None, None
    items = data.get('items') or []
    if not items:
        return None, None
    it = items[0]
    total = it.get('overUnder')
    spread = it.get('spread')
    try:
        spread = float(spread) if spread is not None else None
        total = float(total) if total is not None else None
    except Exception:
        return None, None
    home_fav = (it.get('homeTeamOdds') or {}).get('favorite')
    if spread is not None and home_fav is not None:
        spread = -abs(spread) if home_fav else abs(spread)
    return spread, total


# ---------- The Odds API (pregame closing lines; needs ODDS_API_KEY) ----------
ODDS_API = 'https://api.the-odds-api.com/v4/sports/{key}/odds'
ODDS_SPORT = {'nfl': 'americanfootball_nfl', 'cfb': 'americanfootball_ncaaf', 'nba': 'basketball_nba', 'cbb': 'basketball_ncaab'}
# Up to ten bookmakers count as one region, so this list with two markets costs 2 credits a call (500 free a month).
# Pinnacle first (the sharp line, from its public site), then the US books for a median when Pinnacle is quiet.
ODDS_BOOKS = ['pinnacle', 'draftkings', 'fanduel', 'betmgm', 'betonlineag', 'lowvig', 'bovada', 'betrivers']


def parse_odds_api(events):
    """Odds API events -> one row per game: home, away, start_utc, books {key: (home_spread, total)}, and the line
    the desk should use: Pinnacle's when it has both numbers, else the median across the books that do.
    home_spread is minus when the home team is favored, as everywhere in the desk."""
    rows = []
    for ev in events or []:
        home, away = ev.get('home_team') or '', ev.get('away_team') or ''
        books = {}
        for bk in ev.get('bookmakers') or []:
            spread = total = None
            for mk in bk.get('markets') or []:
                outs = mk.get('outcomes') or []
                if mk.get('key') == 'spreads':
                    for o in outs:
                        if o.get('name') == home and o.get('point') is not None:
                            spread = float(o['point'])
                elif mk.get('key') == 'totals':
                    for o in outs:
                        if str(o.get('name', '')).lower() == 'over' and o.get('point') is not None:
                            total = float(o['point'])
            if spread is not None or total is not None:
                books[bk.get('key')] = (spread, total)
        if not books:
            continue
        p = books.get('pinnacle')
        if p and p[0] is not None and p[1] is not None:
            spread, total, source = p[0], p[1], 'pinnacle'
        else:
            spreads = sorted(v[0] for v in books.values() if v[0] is not None)
            totals = sorted(v[1] for v in books.values() if v[1] is not None)
            if not spreads or not totals:
                continue
            spread, total = spreads[len(spreads) // 2], totals[len(totals) // 2]
            source = f'median{len(totals)}'
        rows.append(dict(id=ev.get('id'), home=home, away=away, start_utc=ev.get('commence_time'), books=books,
                         home_spread=spread, total=total, source=source))
    return rows


# ---------- Polymarket (public Gamma API, no key): the same game's total lines, logged beside Kalshi's ----------
POLY_EVENTS = 'https://gamma-api.polymarket.com/events'
POLY_SLUG = {'nba': 'nba', 'nfl': 'nfl'}   # game events are slugged <league>-<away>-<home>-<date>, e.g. nba-bos-det-2026-10-20
POLY_TYPES = {'totals': 'fg', 'first_half_totals': '1h'}


def polymarket_slug(game):
    """The Gamma event slug for an ESPN game: league, away and home codes (Kalshi's spellings where ESPN's differ,
    which are Polymarket's too: nop, was, gsw), the game's Eastern date."""
    pre = POLY_SLUG.get(game.get('sport'))
    if not pre or not game.get('date_et'):
        return None
    alias = KALSHI_CODES.get(game.get('sport'), {})
    a, h = game['away']['abbr'], game['home']['abbr']
    a, h = alias.get(a, a), alias.get(h, h)
    return f"{pre}-{a.lower()}-{h.lower()}-{game['date_et']}"


def polymarket_event(game, timeout=10):
    """The game's Gamma event (markets nested), or None when Polymarket has no event under that slug."""
    slug = polymarket_slug(game)
    if not slug:
        return None
    data = get_json(POLY_EVENTS, {'slug': slug}, tries=1, timeout=timeout)
    if isinstance(data, list):
        return data[0] if data else None
    return data if isinstance(data, dict) and data.get('markets') else None


def _poly_list(v):
    if isinstance(v, list):
        return v
    try:
        return json.loads(v) if isinstance(v, str) else []
    except Exception:
        return []


def polymarket_totals(ev, kind='fg'):
    """{strike: {'y': over_ask_c, 'yb': over_bid_c, 'n': under_ask_c, 'nb': under_bid_c, 'ticker': market slug}} from
    a Gamma event's totals markets (kind 'fg' the full game, '1h' the first half). Gamma quotes the first outcome
    (Over) as bestBid and bestAsk in dollars; the Under side is the mirror (an Under ask at 1 minus the Over bid),
    which is how a two-outcome CLOB prices it. A market with no bid or ask is left out."""
    out = {}
    want = {t for t, k in POLY_TYPES.items() if k == kind}
    for m in (ev or {}).get('markets') or []:
        if m.get('sportsMarketType') not in want or m.get('closed'):
            continue
        outs = [str(o).lower() for o in _poly_list(m.get('outcomes'))]
        if outs[:1] != ['over']:
            continue
        line = m.get('line')
        if line is None:
            mm = re.search(r'O/U (\d+(?:\.\d+)?)', m.get('question') or '')
            line = float(mm.group(1)) if mm else None
        bid, ask = m.get('bestBid'), m.get('bestAsk')
        if line is None or bid is None or ask is None:
            continue
        try:
            yb, y = int(round(float(bid) * 100)), int(round(float(ask) * 100))
        except Exception:
            continue
        if not (0 < yb <= y < 100):
            continue
        out[float(line)] = dict(y=y, yb=yb, n=100 - yb, nb=100 - y, ticker=m.get('slug') or m.get('conditionId'))
    return out


def odds_api_lines(sport, key, timeout=20):
    """One call: every upcoming game of the sport with its closing-side lines, plus the quota from the response
    headers (remaining, used, last). Raises on a failed call so the caller can back off."""
    if sport not in ODDS_SPORT or not key:
        return [], {}
    r = requests.get(ODDS_API.format(key=ODDS_SPORT[sport]), timeout=timeout, headers={'User-Agent': 'halftime-desk/1.0'},
                     params=dict(apiKey=key, bookmakers=','.join(ODDS_BOOKS), markets='spreads,totals', oddsFormat='american', dateFormat='iso'))
    usage = {k: int(v) for k, v in [('remaining', r.headers.get('x-requests-remaining')), ('used', r.headers.get('x-requests-used')),
                                     ('last', r.headers.get('x-requests-last'))] if v not in (None, '')}
    if r.status_code != 200:
        raise RuntimeError(f'odds api {sport}: HTTP {r.status_code} {r.text[:120]}')
    return parse_odds_api(r.json()), usage


def parse_h2(data):
    """An Odds API event (live or a historical snapshot) -> {book: [line, over_price, under_price]} for the
    second-half total (market totals_h2)."""
    books = {}
    for bk in (data or {}).get('bookmakers') or []:
        for mk in bk.get('markets') or []:
            if mk.get('key') != 'totals_h2':
                continue
            line = over = under = None
            for o in mk.get('outcomes') or []:
                nm = str(o.get('name', '')).lower()
                if o.get('point') is None:
                    continue
                if nm == 'over':
                    line, over = float(o['point']), o.get('price')
                elif nm == 'under':
                    under = o.get('price')
                    line = float(o['point']) if line is None else line
            if line is not None:
                books[bk.get('key')] = [line, over, under]
    return books


def sharp_h2(books):
    """The second-half line to center on: Pinnacle's when it has one, else the median across the books.
    (line, source, n_books), or (None, None, 0)."""
    if not books:
        return None, None, 0
    if 'pinnacle' in books:
        return books['pinnacle'][0], 'pinnacle', len(books)
    lines = sorted(v[0] for v in books.values())
    return lines[len(lines) // 2], f'median{len(lines)}', len(lines)


def odds_api_h2(sport, event_id, key, timeout=15):
    """The live second-half total on one game, one credit: {book: [line, over, under]} and the quota headers."""
    if sport not in ODDS_SPORT or not key or not event_id:
        return {}, {}
    r = requests.get(f'https://api.the-odds-api.com/v4/sports/{ODDS_SPORT[sport]}/events/{event_id}/odds', timeout=timeout,
                     headers={'User-Agent': 'halftime-desk/1.0'},
                     params=dict(apiKey=key, bookmakers=','.join(ODDS_BOOKS), markets='totals_h2', oddsFormat='american', dateFormat='iso'))
    usage = {k: int(v) for k, v in [('remaining', r.headers.get('x-requests-remaining')), ('used', r.headers.get('x-requests-used')),
                                     ('last', r.headers.get('x-requests-last'))] if v not in (None, '')}
    if r.status_code != 200:
        raise RuntimeError(f'odds api h2 {sport} {event_id}: HTTP {r.status_code} {r.text[:120]}')
    return parse_h2(r.json()), usage


def match_odds(game, rows, window_s=5400):
    """The Odds API row for an ESPN game: start within 90 minutes and both team names agree (ESPN's display name
    is 'Pittsburgh Steelers', 'Ohio State Buckeyes'; the Odds API uses the same form). None when nothing fits."""
    try:
        start = dt.datetime.fromisoformat(str(game.get('start_utc')).replace('Z', '+00:00')).timestamp()
    except Exception:
        return None
    best, best_s = None, 0.0
    for row in rows:
        try:
            t = dt.datetime.fromisoformat(str(row.get('start_utc')).replace('Z', '+00:00')).timestamp()
        except Exception:
            continue
        if abs(t - start) > window_s:
            continue
        s = min(sim(game['home']['name'], row['home']), sim(game['away']['name'], row['away']))
        if s >= 2.0 and s > best_s:
            best, best_s = row, s
    return best


def parse_box_stats(data, sport='nba'):
    """Per-team box score from ESPN's summary endpoint (cumulative at the moment it is read, so at the half it is
    the first-half box): field goal and free throw attempts, offensive rebounds, turnovers, fouls, and the
    possession estimate FGA - OREB + TOV + 0.44 x FTA. {'home': {...}, 'away': {...}, 'poss': mean of the two}
    or None when the box is not there yet."""
    teams = ((data or {}).get('boxscore') or {}).get('teams') or []
    out = {}
    for t in teams:
        side = t.get('homeAway')
        st = {x.get('name'): x.get('displayValue') for x in (t.get('statistics') or [])}
        def pair(key):
            v = st.get(key) or ''
            m = re.match(r'^\s*(\d+)\s*-\s*(\d+)', str(v))
            return (int(m.group(1)), int(m.group(2))) if m else (None, None)
        def num(key):
            try:
                return int(float(st.get(key)))
            except Exception:
                return None
        fgm, fga = pair('fieldGoalsMade-fieldGoalsAttempted')
        ftm, fta = pair('freeThrowsMade-freeThrowsAttempted')
        tpm, tpa = pair('threePointFieldGoalsMade-threePointFieldGoalsAttempted')
        oreb, fouls = num('offensiveRebounds'), num('fouls')
        tov = num('totalTurnovers') if num('totalTurnovers') is not None else num('turnovers')
        if side not in ('home', 'away') or None in (fga, fta, oreb, tov):
            continue
        out[side] = dict(fga=fga, fgm=fgm, fta=fta, ftm=ftm, tpa=tpa, oreb=oreb, tov=tov, fouls=fouls,
                         poss=round(fga - oreb + tov + 0.44 * fta, 2))
    if 'home' not in out or 'away' not in out:
        return None
    out['poss'] = round((out['home']['poss'] + out['away']['poss']) / 2, 2)
    return out


def espn_box_stats(sport, game_id):
    """The live box score for a game (one request), or None."""
    league = ESPN_LEAGUE.get(sport)
    if not league:
        return None
    try:
        data = get_json(f'https://site.api.espn.com/apis/site/v2/sports/{league.replace("/leagues/", "/")}/summary', {'event': game_id}, tries=1)
    except Exception:
        return None
    return parse_box_stats(data, sport)


# ---------- Kalshi ----------
def cents(m, key):
    """Price in cents from either the dollars-string fields or legacy integer-cents fields."""
    v = m.get(key + '_dollars')
    if v is not None:
        try:
            return int(round(float(v) * 100))
        except Exception:
            return None
    v = m.get(key)
    return int(v) if isinstance(v, (int, float)) else None


def kalshi_events(series, status='open'):
    out, cursor = [], None
    for _ in range(20):
        params = {'series_ticker': series, 'status': status, 'with_nested_markets': 'true', 'limit': 200}
        if cursor:
            params['cursor'] = cursor
        data = get_json(f'{KALSHI}/events', params)
        out.extend(data.get('events') or [])
        cursor = data.get('cursor')
        if not cursor:
            break
    return out


def kalshi_series(series):
    """Kalshi's own record of a series. fee_type and fee_multiplier say what a fill costs there: 'quadratic' is the
    general table (7% x P x (1 - P) to take a price, nothing to rest an order), 'quadratic_with_maker_fees' adds
    1.75% x P x (1 - P) on a resting order that fills (Kalshi's fee schedule, Maker Fees). {} when it cannot be read."""
    try:
        return (get_json(f'{KALSHI}/series/{series}', tries=1, timeout=8) or {}).get('series') or {}
    except Exception:
        return {}


def kalshi_url(event_ticker):
    """The Kalshi page for an event: kalshi.com/markets/<series>/event/<event ticker>, lower case. Opens the Kalshi
    app on a phone that has it."""
    if not event_ticker:
        return None
    t = str(event_ticker).lower()
    return f"https://kalshi.com/markets/{t.split('-')[0]}/event/{t}"


def ticker_date(event_ticker):
    """KXNFLTOTAL-26OCT15SEADEN -> ('2026-10-15', 'SEADEN')"""
    m = re.match(r'^[A-Z0-9]+-(\d\d)([A-Z]{3})(\d\d)([A-Z0-9]+)$', event_ticker or '')
    if not m:
        return None, None
    y, mon, d, teams = m.groups()
    return f'20{y}-{MONTHS[mon]:02d}-{int(d):02d}', teams


# Team name forms that differ between the play-by-play, ESPN and the books, applied before matching.
TEAM_ALIASES = {'massachusetts': 'umass', 'app state': 'appalachian state', 'se louisiana': 'southeastern louisiana',
                'long island university': 'liu', 'hawaii rainbow warriors': 'hawaii', 'ole miss': 'mississippi', 'pitt': 'pittsburgh',
                'miami oh': 'miami ohio', 'miami (oh)': 'miami ohio', 'uconn': 'connecticut', 'utep': 'utep', 'la clippers': 'los angeles clippers'}


def norm(s):
    s = unicodedata.normalize('NFKD', str(s or '')).encode('ascii', 'ignore').decode().lower()   # Jose for Jose, Hawai'i for Hawaii
    s = re.sub(r"[^a-z0-9 ()]", '', s)
    s = TEAM_ALIASES.get(s.strip(), s)
    s = re.sub(r"[()]", '', s)
    s = re.sub(r"\bmiami oh\b", 'miami ohio', s)
    s = s.replace(' state', ' st').replace('saint ', 'st ')
    return ' '.join(s.split())


# a school name followed by one of these is a different school (Texas and Texas State, Miami and Miami Ohio)
SCHOOL_MODIFIERS = {'st', 'tech', 'am', 'southern', 'northern', 'eastern', 'western', 'central', 'atlantic', 'international',
                    'christian', 'ohio', 'pacific', 'wesleyan', 'baptist', 'commonwealth', 'city'}


def sim(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    if a == b:
        return 3.0
    for short, long in ((a, b), (b, a)):
        m = re.search(r'(?:^|\s)' + re.escape(short) + r'(?:\s|$)', long)
        if m:
            rest = long[m.end():].split()
            return 1.0 if rest and rest[0] in SCHOOL_MODIFIERS else 2.0
    ta, tb = set(a.split()), set(b.split())
    common = (ta & tb) - {'st', 'the', 'of', 'university'}
    return 1.0 + len(common) / max(1, min(len(ta), len(tb))) if common else 0.0


def match_event(game, events):
    """Pick the Kalshi event for an ESPN game: same date, and both teams found, in the ticker codes or in the title.
    A title match needs BOTH schools to match (each side a real name match, 2.0 or more): one exact name on its
    own is not a match. Nov 4, 2026: ESPN's Saint Mary-of-the-Woods at Southern Indiana (short name "St Mary's",
    an NAIA school Kalshi does not list) was priced for a night off Kalshi's North Dakota St. vs Saint Mary's
    ladder, because the one exact side scored 3.0 and the threshold was 3.0."""
    best, best_s = None, 0.0
    for ev in events:
        d, codes = ticker_date(ev.get('event_ticker'))
        if d != game['date_et']:
            continue
        s = 0.0
        alias = KALSHI_CODES.get(game.get('sport'), {})
        ab, hb = game['away']['abbr'], game['home']['abbr']
        ab, hb = alias.get(ab, ab), alias.get(hb, hb)
        if codes and ab and hb and (codes == ab + hb or codes == hb + ab):
            s += 10
        title = re.sub(r':.*$', '', ev.get('title') or '')
        parts = [p.strip() for p in re.split(r'\s+(?:vs\.?|at|@)\s+', title) if p.strip()]
        if len(parts) == 2:
            names_a = [game['away'][k] for k in ('name', 'loc', 'short')]
            names_h = [game['home'][k] for k in ('name', 'loc', 'short')]
            title_s = 0.0
            for first, second in ((parts[0], parts[1]), (parts[1], parts[0])):
                sa, sh = max(sim(first, n) for n in names_a), max(sim(second, n) for n in names_h)
                if sa >= 2.0 and sh >= 2.0:
                    title_s = max(title_s, sa + sh)
            s += title_s
        if s > best_s:
            best, best_s = ev, s
    return best if best_s >= 3.0 else None


def total_quotes(ev):
    """{strike: {'y': yes_ask, 'n': no_ask, 'yb': yes_bid, 'nb': no_bid, 'ticker': ...}} for a totals event."""
    out = {}
    for m in ev.get('markets') or []:
        k = m.get('floor_strike')
        if k is None:
            mm = re.search(r'over (\d+(?:\.\d+)?)', m.get('title') or '', re.I)
            k = float(mm.group(1)) if mm else None
        if k is None or m.get('status') not in (None, 'open', 'active'):
            continue
        out[float(k)] = dict(y=cents(m, 'yes_ask'), n=cents(m, 'no_ask'), yb=cents(m, 'yes_bid'), nb=cents(m, 'no_bid'), ticker=m.get('ticker'))
    return out


def implied_line(points):
    """points: list of (strike, p_yes) where p_yes = P(value > strike). Returns the value where p crosses 0.5."""
    pts = sorted((k, p) for k, p in points if p is not None)
    if len(pts) < 2:
        return None
    for (k1, p1), (k2, p2) in zip(pts, pts[1:]):
        if p1 >= 0.5 >= p2 and p1 != p2:
            return round((k1 + (p1 - 0.5) / (p1 - p2) * (k2 - k1)) * 2) / 2
    return None


def kalshi_total_line(ev):
    pts = []
    for k, q in total_quotes(ev).items():
        if q['yb'] is not None and q['y'] is not None and 0 < q['yb'] <= q['y'] < 100:
            pts.append((k, (q['yb'] + q['y']) / 200))
    return implied_line(pts)


def kalshi_spread_line(ev, game):
    """Home spread (minus = home favored) implied by a spread event's 'X wins by over k' markets."""
    by_team = {}
    for m in ev.get('markets') or []:
        k = m.get('floor_strike')
        title = m.get('yes_sub_title') or m.get('title') or ''
        mm = re.match(r'^(.*?) wins by over (\d+(?:\.\d+)?)', title, re.I)
        if k is None and mm:
            k = float(mm.group(2))
        team = mm.group(1).strip() if mm else None
        yb, ya = cents(m, 'yes_bid'), cents(m, 'yes_ask')
        if team is None or k is None or yb is None or ya is None or not (0 < yb <= ya < 100):
            continue
        by_team.setdefault(team, []).append((float(k), (yb + ya) / 200))
    best = None
    for team, pts in by_team.items():
        line = implied_line(pts)
        if line is None:
            continue   # this team is the dog: its 'wins by' curve never reaches 50%
        is_home = max(sim(team, game['home'][k]) for k in ('name', 'loc', 'short')) >= max(sim(team, game['away'][k]) for k in ('name', 'loc', 'short'))
        best = -line if is_home else line
    return best
