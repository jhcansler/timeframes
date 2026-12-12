"""Turn generator output into the files the game serves.

Usage: python3 build_days.py puzzles_raw.json SITE_DIR POSTER_CACHE REVIEW.csv
Writes SITE_DIR/days/YYYY-MM-DD.json and SITE_DIR/days/YYYY-MM-DD.jpg (poster strip),
downloading any missing TMDB posters (w154) into POSTER_CACHE first.
"""
import json, os, re, csv, sys, urllib.request, concurrent.futures as cf
from PIL import Image

SRC, SITE, CACHE, REVIEW = sys.argv[1:5]
d = json.load(open(SRC))
MODERN = {'picture': 'BEST PICTURE', 'director': 'DIRECTING', 'actor': 'ACTOR IN A LEADING ROLE',
          'actress': 'ACTRESS IN A LEADING ROLE', 'sactor': 'ACTOR IN A SUPPORTING ROLE',
          'sactress': 'ACTRESS IN A SUPPORTING ROLE', 'origscr': 'WRITING (Original Screenplay)',
          'adaptscr': 'WRITING (Adapted Screenplay)', 'animated': 'ANIMATED FEATURE FILM',
          'cinema': 'CINEMATOGRAPHY', 'score': 'MUSIC (Original Score)', 'song': 'MUSIC (Original Song)',
          'vfx': 'VISUAL EFFECTS', 'editing': 'FILM EDITING', 'design': 'PRODUCTION DESIGN',
          'costume': 'COSTUME DESIGN', 'intl': 'INTERNATIONAL FEATURE FILM'}

def pretty(raw):
    s = raw.lower().replace('--', ': ')
    s = re.sub(r'\b([a-z])', lambda m: m.group(1).upper(), s)
    for w in (' Of ', ' A ', ' For ', ' Or ', ' And ', ' From ', ' The ', ' On ', ' To ', ' Not '):
        s = s.replace(w, w.lower())
    return s.replace('Black-And-White', 'Black-and-White').replace('Written directly', 'Written Directly')

os.makedirs(CACHE, exist_ok=True)
os.makedirs(f'{SITE}/days', exist_ok=True)
need = {f['imdb']: f['poster_path'] for p in d for f in p['films'] if f.get('poster_path')}

def get(item):
    i, pp = item
    out = f'{CACHE}/{i}.jpg'
    if os.path.exists(out):
        return 0
    for _ in range(3):
        try:
            data = urllib.request.urlopen(f'https://image.tmdb.org/t/p/w154{pp}', timeout=30).read()
            open(out, 'wb').write(data)
            return 1
        except Exception:
            pass
    return -1

with cf.ThreadPoolExecutor(8) as ex:
    r = list(ex.map(get, need.items()))

rows, bad = [], 0
for p in d:
    ys = [f['year'] for f in p['films']]
    if len(set(ys)) != len(ys) or ys != sorted(ys):
        bad += 1
    mod = pretty(MODERN[p['cat']])
    im = Image.new('RGB', (154 * len(p['films']), 231), (40, 40, 40))
    for k, f in enumerate(p['films']):
        f['awardedAs'] = f['awardedAs'].replace('Written directly', 'Written Directly')
        if f['awardedAs'] == mod:
            f.pop('awardedAs')
        fp = f"{CACHE}/{f['imdb']}.jpg"
        if os.path.exists(fp):
            im.paste(Image.open(fp).convert('RGB').resize((154, 231)), (k * 154, 0))
        f.pop('poster_path', None)
        rows.append([p['date'], p['kind'], p['edition'] or 'Weekday', p['category'], p['difficulty'], f['year'],
                     f['film'], f.get('person') or f.get('song') or f.get('country') or '',
                     (f.get('lostTo') or {}).get('film', '')])
    p.pop('spacing', None)
    im.save(f"{SITE}/days/{p['date']}.jpg", quality=80)
    json.dump(p, open(f"{SITE}/days/{p['date']}.json", 'w'), ensure_ascii=False, separators=(',', ':'))

w = csv.writer(open(REVIEW, 'w', newline=''))
w.writerow(['Date', 'Kind', 'Edition', 'Category', 'Difficulty', 'Year', 'Film', 'Person / song / country', 'Lost to (Sundays)'])
w.writerows(rows)
print('days', len(d), 'bad', bad, 'films', len(rows), 'new posters', r.count(1), 'failed', r.count(-1),
      'no poster', sum(1 for p in d for f in p['films'] if not os.path.exists(f"{CACHE}/{f['imdb']}.jpg")))
