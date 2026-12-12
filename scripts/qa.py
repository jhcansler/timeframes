"""Content check for the built daily puzzle files.

Usage: python3 qa.py SITE_DIR DATA_DIR
Hard errors (exit 1): missing day, duplicate year in a puzzle, wrong order, fewer than 7 films,
Sunday film without "lost to", missing poster strip.
Notes (informational): films whose TMDB release year differs from the Academy qualifying year by 2+
years (the game uses the qualifying year on purpose), and the shortest gap before a film repeats.
"""
import json, os, sys, glob, datetime as dt, collections

SITE, DATA = sys.argv[1], sys.argv[2]
tmdb = json.load(open(f'{DATA}/tmdb.json'))
files = sorted(glob.glob(f'{SITE}/days/*.json'))
days = [json.load(open(f)) for f in files]
errors, notes = [], []

dates = [dt.date.fromisoformat(p['date']) for p in days]
for a, b in zip(dates, dates[1:]):
    if (b - a).days != 1:
        errors.append(f'gap in dates between {a} and {b}')

seen = collections.defaultdict(list)
for p in days:
    ys = [f['year'] for f in p['films']]
    if len(p['films']) != 7: errors.append(f"{p['date']}: {len(p['films'])} films")
    if len(set(ys)) != len(ys): errors.append(f"{p['date']}: duplicate year")
    if ys != sorted(ys): errors.append(f"{p['date']}: not sorted")
    if not os.path.exists(f"{SITE}/days/{p['date']}.jpg"): errors.append(f"{p['date']}: no poster strip")
    wd = dt.date.fromisoformat(p['date']).weekday()
    if (wd == 6) != (p['kind'] == 'sunday') or (wd == 4) != (p['kind'] == 'friday'):
        errors.append(f"{p['date']}: kind {p['kind']} on weekday {wd}")
    for f in p['films']:
        if p['sunday'] and not f.get('lostTo'): errors.append(f"{p['date']}: {f['film']} has no lost-to")
        seen[(p['cat'], f['imdb'], f.get('person') or f.get('song') or '')].append(dt.date.fromisoformat(p['date']))
        rd = (tmdb.get(f['imdb']) or {}).get('release_date') or ''
        if rd[:4].isdigit() and abs(int(rd[:4]) - f['year']) >= 2:
            notes.append((p['date'], f['film'], f['year'], rd[:4], p['category']))

gaps = [(min((b - a).days for a, b in zip(v, v[1:])), k) for k, v in seen.items() if len(v) > 1]
print(f'{len(days)} days checked, {sum(len(p["films"]) for p in days)} film slots, {len(seen)} distinct entries')
print('ERRORS:', len(errors)); [print('  ', e) for e in errors]
print(f'Qualifying year differs from TMDB release year by 2+ years: {len(notes)}')
for n in sorted(set(notes), key=lambda x: x[1]): print('   ', n)
if gaps:
    gaps.sort()
    print('repeats:', len(gaps), 'shortest gaps (days):', [(g, k[1]) for g, k in gaps[:8]])
sys.exit(1 if errors else 0)
