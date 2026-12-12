"""Timeframes puzzle generator: one puzzle per calendar date.

Usage: python3 generate_year.py DATA_DIR OUT.json START END
  e.g. python3 generate_year.py data puzzles_raw.json 2026-12-16 2027-12-31

Schedule
  Sunday   -> Sunday Edition: nominees that lost (any category, International Feature included)
  Friday   -> Friday special by calendar quarter: International Feature (Jan–Mar, plus launch
              month Dec 2026), Best Director (Apr–Jun), Best Cinematography (Jul–Sep), Best Original Score (Oct–Dec)
  Other    -> a regular category, weighted by how many eligible winners it has.
              The current Friday special category is kept off regular days while it runs,
              and International Feature stays off regular days during its own Friday run.
Spacing: a film should not come back within SPACING_DAYS of its last use (relaxed in steps if needed).
"""
import csv, json, random, sys, re, collections, datetime as dt

DATA, OUT, START, END = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
SEED = 20261216
rng = random.Random(SEED)

rows = [x for x in csv.DictReader(open(f'{DATA}/oscars.csv'), delimiter='\t')
        if x['Year'] and '/' not in x['Year'] and x['Year'] >= '1934']
tmdb = json.load(open(f'{DATA}/tmdb.json'))

CATS = {
 'picture':   ('Best Picture', ['BEST PICTURE'], 'Academy_Award_for_Best_Picture'),
 'director':  ('Best Director', ['DIRECTING'], 'Academy_Award_for_Best_Director'),
 'actor':     ('Best Actor', ['ACTOR IN A LEADING ROLE'], 'Academy_Award_for_Best_Actor'),
 'actress':   ('Best Actress', ['ACTRESS IN A LEADING ROLE'], 'Academy_Award_for_Best_Actress'),
 'sactor':    ('Best Supporting Actor', ['ACTOR IN A SUPPORTING ROLE'], 'Academy_Award_for_Best_Supporting_Actor'),
 'sactress':  ('Best Supporting Actress', ['ACTRESS IN A SUPPORTING ROLE'], 'Academy_Award_for_Best_Supporting_Actress'),
 'origscr':   ('Best Original Screenplay', ['WRITING (Original Screenplay)'], 'Academy_Award_for_Best_Original_Screenplay'),
 'adaptscr':  ('Best Adapted Screenplay', ['WRITING (Adapted Screenplay)'], 'Academy_Award_for_Best_Adapted_Screenplay'),
 'animated':  ('Best Animated Feature', ['ANIMATED FEATURE FILM'], 'Academy_Award_for_Best_Animated_Feature'),
 'cinema':    ('Best Cinematography', ['CINEMATOGRAPHY'], 'Academy_Award_for_Best_Cinematography'),
 'score':     ('Best Original Score', ['MUSIC (Original Score)'], 'Academy_Award_for_Best_Original_Score'),
 'song':      ('Best Original Song', ['MUSIC (Original Song)'], 'Academy_Award_for_Best_Original_Song'),
 'vfx':       ('Best Visual Effects', ['VISUAL EFFECTS'], 'Academy_Award_for_Best_Visual_Effects'),
 'editing':   ('Best Film Editing', ['FILM EDITING'], 'Academy_Award_for_Best_Film_Editing'),
 'design':    ('Best Production Design', ['ART DIRECTION'], 'Academy_Award_for_Best_Production_Design'),
 'costume':   ('Best Costume Design', ['COSTUME DESIGN'], 'Academy_Award_for_Best_Costume_Design'),
 'intl':      ('Best International Feature', None, 'Academy_Award_for_Best_International_Feature_Film'),
}
# Friday special by calendar quarter: Jan–Mar, Apr–Jun, Jul–Sep, Oct–Dec.
# Launch-month December 2026 counts as part of the first (International Feature) run.
QUARTER_SPECIAL = {1: ('intl', 'International Feature Friday'), 2: ('director', 'Director Friday'),
                   3: ('cinema', 'Cinematography Friday'), 4: ('score', 'Score Friday')}
SPECIAL_OVERRIDES = {'2026-12': QUARTER_SPECIAL[1]}

def special_for(d):
    return SPECIAL_OVERRIDES.get(d.strftime('%Y-%m')) or QUARTER_SPECIAL[(d.month - 1) // 3 + 1]
PERSON = {'director', 'actor', 'actress', 'sactor', 'sactress'}
COUNTRY = {'Federal Republic of Germany': 'West Germany', 'German Federal Republic': 'West Germany',
           'German Democratic Republic': 'East Germany', 'Union of Soviet Socialist Republics': 'Soviet Union',
           'The Former Yugoslav Republic of Macedonia': 'Macedonia', 'Bosnia & Herzegovina': 'Bosnia and Herzegovina',
           "People's Republic of China": 'China', 'The Palestinian Territories': 'Palestine',
           'The Netherlands': 'Netherlands'}

def country(n):
    n = (n or '').split(';')[0].split(' - ')[0].strip()
    return COUNTRY.get(n, n)

def cat_of(x):
    if x['Category'] in ('FOREIGN LANGUAGE FILM', 'INTERNATIONAL FEATURE FILM'):
        return 'intl'
    cc = x['CanonicalCategory']
    for k, (_, pre, _) in CATS.items():
        if pre and any(cc == p or cc.startswith(p + ' (') for p in pre):
            return k
    return None

def pretty_raw(raw):
    s = raw.lower().replace('--', ': ')
    s = re.sub(r'\b([a-z])', lambda m: m.group(1).upper(), s)
    for w in (' Of ', ' A ', ' For ', ' Or ', ' And ', ' From ', ' The ', ' On ', ' To ', ' Not ', ' Directly '):
        s = s.replace(w, w.lower())
    return s.replace('Black-And-White', 'Black-and-White')

def ordinal(n):
    n = int(n)
    suf = 'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')
    return f'{n}{suf}'

entries = collections.defaultdict(list)
for x in rows:
    k = cat_of(x)
    if not k or not x['FilmId'] or '|' in x['FilmId'] or not x['Film']:
        continue
    t = tmdb.get(x['FilmId']) or {}
    e = {'cat': k, 'year': int(x['Year']), 'ceremony': int(x['Ceremony']), 'raw': x['Category'],
         'film': x['Film'], 'imdb': x['FilmId'], 'win': x['Winner'] == 'True',
         'votes': t.get('vote_count') or 0, 'poster_path': t.get('poster_path')}
    if k in PERSON:
        e['person'] = x['Name']
    if k == 'song':
        if not x['Detail']:
            continue
        e['song'] = x['Detail']
    if k == 'intl':
        e['country'] = country(x['Name'])
    entries[k].append(e)

winners = collections.defaultdict(list)
for k, lst in entries.items():
    for e in lst:
        if e['win']:
            winners[(k, e['year'], e['raw'])].append(e)

_pools = {}
def pool(k, sunday):
    if (k, sunday) not in _pools:
        if sunday:
            floor = 60 if k == 'intl' else 400
            lst = [e for e in entries[k] if not e['win'] and e['votes'] >= floor and e['year'] >= 1950
                   and winners.get((k, e['year'], e['raw']))]
        else:
            floor = 40 if k == 'intl' else 150
            lst = [e for e in entries[k] if e['win'] and e['votes'] >= floor]
        by = collections.defaultdict(list)
        for e in lst:
            by[e['year']].append(e)
        _pools[(k, sunday)] = by
    return _pools[(k, sunday)]

GAPS = {'v': (1, 2), 'c': (3, 6), 'm': (7, 14), 'f': (15, 30)}
TPL = {'easy': 'ffmmcv', 'standard': 'fmccvv', 'hard': 'mcccvv'}

def years_for(by, tpl):
    avail = sorted(by)
    if not avail:
        return None
    lo, hi = avail[0], avail[-1]
    for _ in range(40000):
        g = list(tpl); rng.shuffle(g)
        offs = [0]
        for t in g:
            offs.append(offs[-1] + rng.randint(*GAPS[t]))
        if offs[-1] > hi - lo:
            continue
        base = rng.randint(lo, hi - offs[-1])
        ys = [base + o for o in offs]
        if all(y in by for y in ys):
            return ys
    return None

last = {}                                  # (stream, ident) -> day number last used
SPACING_DAYS = {'win': 120, 'nom': 180}

def ident(e):
    return (e['cat'], e['imdb'], e.get('person') or e.get('song') or '')

def make(k, sunday, diff, day):
    stream = 'nom' if sunday else 'win'
    order = [diff] + [d for d in ('standard', 'hard', 'easy') if d != diff]
    K0 = SPACING_DAYS[stream]
    for K in (K0, K0 * 3 // 4, K0 // 2, K0 // 4, 0):
        by = {y: [e for e in l if day - last.get((stream, ident(e)), -10**6) >= max(K, 1)]
              for y, l in pool(k, sunday).items()}
        by = {y: l for y, l in by.items() if l}
        ys = None
        for d in order:
            ys = years_for(by, TPL[d])
            if ys:
                break
        if ys:
            break
    else:
        return None
    films = []
    for y in ys:
        e = rng.choice(by[y])
        last[(stream, ident(e))] = day
        f = {'year': y, 'film': e['film'], 'imdb': e['imdb'], 'ceremony': ordinal(e['ceremony']),
             'awardedAs': pretty_raw(e['raw']), 'poster_path': e['poster_path']}
        for key in ('person', 'song', 'country'):
            if key in e:
                f[key] = e[key]
        if sunday:
            w = winners[(k, y, e['raw'])][0]
            f['lostTo'] = {'film': w['film'], 'imdb': w['imdb']}
            for key in ('person', 'song', 'country'):
                if key in w:
                    f['lostTo'][key] = w[key]
        films.append(f)
    label, _, wiki = CATS[k]
    return {'cat': k, 'category': label, 'wiki': wiki, 'sunday': sunday, 'difficulty': d, 'spacing': K,
            'films': sorted(films, key=lambda f: f['year'])}

def diff_pick(sunday):
    r = rng.random()
    if sunday:
        return 'hard' if r < 0.35 else 'standard'
    return 'easy' if r < 0.25 else ('hard' if r > 0.75 else 'standard')

d0 = dt.date.fromisoformat(START); d1 = dt.date.fromisoformat(END)
all_cats = list(CATS)
reg_w = {k: sum(len(v) for v in pool(k, False).values()) for k in all_cats}
sun_w = {k: sum(len(v) for v in pool(k, True).values()) for k in all_cats}

out, recent_reg, recent_sun, fri_i = [], [], [], 0
day = 0
cur = d0
while cur <= d1:
    wd = cur.weekday()
    special = special_for(cur)
    if wd == 4:
        k, edition = special
        p = make(k, False, diff_pick(False), day)
        p.update(kind='friday', edition=edition)
        fri_i += 1
    elif wd == 6:
        opts = [c for c in all_cats if c not in recent_sun[-3:]]
        if recent_sun and recent_sun[-1] == 'intl':
            opts = [c for c in opts if c != 'intl']
        k = rng.choices(opts, [sun_w[o] for o in opts])[0]
        recent_sun.append(k)
        p = make(k, True, diff_pick(True), day)
        p.update(kind='sunday', edition='Sunday Edition · Nominees that lost')
    else:
        blocked = {special[0]}          # the running Friday special stays off regular days
        opts = [c for c in all_cats if c not in recent_reg[-5:] and c not in blocked]
        k = rng.choices(opts, [reg_w[o] for o in opts])[0]
        recent_reg.append(k)
        p = make(k, False, diff_pick(False), day)
        p.update(kind='regular', edition='')
    assert p, (cur, k)
    p['date'] = cur.isoformat()
    out.append(p)
    cur += dt.timedelta(days=1); day += 1

json.dump(out, open(OUT, 'w'), ensure_ascii=False, indent=0)
print('days', len(out))
print('by kind', collections.Counter(p['kind'] for p in out))
print('regular cats', collections.Counter(p['cat'] for p in out if p['kind'] == 'regular'))
print('friday', collections.Counter((p['date'][:7], p['cat']) for p in out if p['kind'] == 'friday'))
print('sunday cats', collections.Counter(p['cat'] for p in out if p['kind'] == 'sunday'))
print('difficulty', collections.Counter(p['difficulty'] for p in out))
print('spacing relaxed to', collections.Counter((p['kind'], p['spacing']) for p in out))
