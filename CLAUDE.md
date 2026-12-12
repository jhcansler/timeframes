# Timeframes

A daily film puzzle at https://playtimeframes.com, made by Cansler Culture (Jakob Cansler's Substack on soft power).
Players drag seven Academy Award winners from one category into order of release year. Four tries; after each
guess, films in the right spot turn blue and lock. Posters unlock after the first guess. No. 1 is Dec 16, 2026.

The owner is not a coder. Explain changes in plain language, and give click-by-click steps for anything he has to
do in a browser. Keep the game Wordle-simple: he has turned down stacked mechanics, accounts, leaderboards and
hard modes.

## How it is published
- This repo is connected to Cloudflare Pages. Every push to `main` publishes automatically (about a minute).
- Build settings in Cloudflare: no build command, output directory `site`.
- `functions/` holds the private stats (Cloudflare Pages Functions + a D1 database bound as `DB`).
  The stats page is `/stats?key=…`; the key is the `STATS_KEY` secret in Cloudflare.
- Nothing needs building before a push: `site/` is served exactly as committed.

## Layout
- `site/index.html` — the whole game (HTML, CSS and JS in one file).
- `site/days/YYYY-MM-DD.json` + `.jpg` — one puzzle and its poster strip per calendar date.
- `site/og.png`, icons, `manifest.webmanifest` — link-preview card and home-screen icon.
- `scripts/generate_year.py` — makes the puzzles; `scripts/build_days.py` — writes `site/days/`;
  `scripts/qa.py` — content check; `scripts/fetch_tmdb.py` — refreshes TMDB data (needs `TMDB_KEY`).
- `data/oscars.csv` — Academy nominations (from github.com/DLu/oscar_data, Academy-sourced).
- `data/tmdb.json` — saved TMDB lookups; `data/posters/` — saved w154 posters (so rebuilds need no network).
- `data/puzzle_review.csv` — every puzzle in a spreadsheet for review.

## Rules the content follows
- Years are Oscar **qualifying years** (the year a film first played in Los Angeles), on purpose, and the game
  says so in the help and results. Known cases far from the original release: Limelight (1952 film, 1972 year),
  La Strada (1954 film, 1956 year).
- Only films from 1934 on. No Documentary.
- Weekdays and Saturdays: a regular category, weighted by how many eligible winners it has; no category
  repeats within 5 regular days.
- Fridays: a special category by calendar quarter: International Feature (Jan–Mar, plus launch month
  Dec 2026), Best Director (Apr–Jun), Best Cinematography (Jul–Sep), Best Original Score (Oct–Dec).
  Set in `QUARTER_SPECIAL` in `generate_year.py`. The running special is kept off regular days.
  International Feature cards show the country.
- Sundays: "Sunday Edition", nominees that lost (from 1950 on), any category; never International Feature
  two Sundays running. Each film notes what it lost to.
- Difficulty comes from year gaps (templates in `generate_year.py`); no two films in a puzzle share a year.
- A film should not come back within 120 days (winners) or 180 days (Sunday nominees); the generator relaxes
  this only when it has to.
- Eligibility uses TMDB vote counts as a familiarity floor (150 for winners, 400 for Sunday nominees;
  lower for International Feature).

## Making more puzzles (current run ends Dec 31, 2027)
New puzzles must not change days that already exist. Generate only from the day after the last file:
```
python3 scripts/generate_year.py data data/puzzles_next.json 2028-01-01 2028-12-31
python3 scripts/build_days.py data/puzzles_next.json site data/posters data/puzzle_review_2028.csv
python3 scripts/qa.py site data
```
Notes: ask the owner which Friday specials he wants for the new year and update `QUARTER_SPECIAL`;
spacing is not carried over from the previous run, so check `qa.py`'s repeat report near the boundary;
new posters download from image.tmdb.org; a newer `oscars.csv` needs `fetch_tmdb.py` for new films.
Commit `site/days/`, the review CSV and the raw JSON, then push.

## Things to keep working
- Storage keys start with `timeframes:v1` in the player's browser. Changing them wipes everyone's streaks.
- The site address must stay playtimeframes.com: stats live per address.
- Share text ends with `playtimeframes.com`. On phones the Share button opens the phone's share menu.
- The `Beta` tag on the title screen and the "Beta." note in About hide themselves from Jan 1, 2027
  (`BETA_UNTIL` in `site/index.html`). They can be deleted from the page any time after that.
- TMDB terms require their logo in the credits (`site/tmdb-logo.svg`, shown in the About section).
- Analytics events (`open`, `start`, `finish`, `share`) carry no IDs, cookies or IP addresses; keep it that way,
  because the privacy note in the About section says so.
