"""Look up TMDB poster paths, vote counts and release dates for every nominee. Usage: TMDB_KEY=... python3 fetch_tmdb.py data"""
import csv, json, sys, os, concurrent.futures as cf, urllib.request, time
data = sys.argv[1]; KEY = os.environ['TMDB_KEY']   # set TMDB_KEY in the environment; never commit it
USE = ('BEST PICTURE','DIRECTING','ACTOR IN A LEADING ROLE','ACTRESS IN A LEADING ROLE','ACTOR IN A SUPPORTING ROLE',
 'ACTRESS IN A SUPPORTING ROLE','WRITING (Original Screenplay)','WRITING (Adapted Screenplay)','ANIMATED FEATURE FILM',
 'CINEMATOGRAPHY','MUSIC (Original Score)','MUSIC (Original Song)','VISUAL EFFECTS','FILM EDITING','ART DIRECTION','COSTUME DESIGN','INTERNATIONAL FEATURE FILM')
rows=[x for x in csv.DictReader(open(f'{data}/oscars.csv'),delimiter='\t') if x['Year'] and '/' not in x['Year'] and x['Year']>='1934']
ids=set()
for x in rows:
    cc=x['CanonicalCategory']
    if any(cc==u or cc.startswith(u+' (') for u in USE) and x['FilmId'] and '|' not in x['FilmId']:
        ids.add(x['FilmId'])
cache_f=f'{data}/tmdb.json'
cache=json.load(open(cache_f)) if os.path.exists(cache_f) else {}
todo=[i for i in ids if i not in cache]
print(len(ids),'ids',len(todo),'todo',flush=True)
def get(i):
    u=f'https://api.themoviedb.org/3/find/{i}?api_key={KEY}&external_source=imdb_id'
    for a in range(4):
        try:
            d=json.load(urllib.request.urlopen(u,timeout=20))
            m=d.get('movie_results') or d.get('tv_results') or []
            if not m: return i,None
            m=m[0]
            return i,{k:m.get(k) for k in ('id','title','poster_path','popularity','vote_count','release_date')}
        except Exception as e:
            time.sleep(1+a)
    return i,'ERR'
with cf.ThreadPoolExecutor(8) as ex:
    for n,(i,v) in enumerate(ex.map(get,todo)):
        if v!='ERR': cache[i]=v
        if n%500==0: print(n,flush=True); json.dump(cache,open(cache_f,'w'))
json.dump(cache,open(cache_f,'w'))
print('done',len(cache))
