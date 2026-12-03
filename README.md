<img src="brand/pass-the-license/ptl-logo-horizontal.svg" alt="Pass the License" width="360">

# Pass the License

Free, ad-supported practice exam site for professional licensing exams.
Live at **https://passthelicense.com** (Cloudflare Pages).

## Layout

- `site/build.py` -- static site generator and orchestrator (data loading, page helpers, sitemap, CSP, file output). Reads `site/data/*.csv`, `site/templates/`, `site/content/` and `site/src/`, writes `site/dist/`.
- `site/templates/` -- page templates (`page.html` is the shared layout; `home.html`, `test.html`, `topic.html`, `state.html` and so on are page bodies). `{name}` marks a placeholder that `build.py` fills; anything else in braces is not allowed.
- `site/content/` -- copy and text data: `about.html`, `legal/*.html` (disclaimer, privacy, terms), and JSON for exam definitions (`exams.json`), state names, topic blurbs and FAQ text (`faqs.json`). Edit these for wording changes instead of `build.py`. Plain ASCII only.
- `site/data/` — question CSVs the build reads (canonical for deploys), plus `state_facts.json` (licensing facts and FAQs for state pages; every item needs an official source URL, and items with a `status` starting `Secondary` stay hidden). `state_facts.json` is for Life and Health; facts for another exam go in `state_facts_<exam slug>.json` (for example `state_facts_property-casualty.json`) with the same layout. Every state entry needs a `verified` date (YYYY-MM-DD, the day its facts were last checked against official sources); the build fails without one, the state page shows it as "Licensing facts checked on ...", and update it whenever you re-check a state. `python3 scripts/status.py --stale-facts` (also a section of the normal status report) flags any state older than about 6 months.
- Exams are split everywhere by `EXAM_DEFS` (loaded from `site/content/exams.json`): Study topics, States, the home page, and the footer get one section per exam. Rows added to `PC_State_Questions.csv` create Property and Casualty state pages on the next build, and every "coming soon" note and cross-link between a state's exams updates by itself.
- Career paths (`site/content/paths.json`, issue #1066): the homepage hero cards and the hub pages at `/paths/<slug>`. Each path lists its steps, the exam slugs per step and guide slugs; exams that are not live and guides that are not built are skipped, and a path with no live exam is not built. `soon` entries show as "coming later".
- `site/src/` — CSS/JS, fonts, images.
- `site/src/og/` -- one share image per state page (og:image and twitter:image), committed because the Cloudflare build has no image library. After adding or renaming a state page, run `python3 site/build.py && python3 scripts/make_og_images.py --only <CODE>` (needs Playwright and Pillow; template `brand/pass-the-license/og-state.html`). A state page without an image falls back to `og-image.png`.
- `site/dist/` — built output (generated; not committed).
- `question-bank/` — master copies of the question CSVs (kept in sync with `site/data/`): `LH_General_Bank.csv`, `LH_State_Questions.csv`, `PC_General_Bank.csv`, `PC_State_Questions.csv`.
- `scripts/` — checks and the merger. `banks.py` lists every bank; `validate_wave.py`, `merge_wave.py`, `check_duplicates.py` and `check_sources.py` all read it.
- `incoming/` — dropbox. New question waves from Claude go here as `.xlsx` or `.csv` (`Wave_N_<states>.csv` for Life and Health, `PC_General_N.csv` / `PC_Wave_N_<states>.csv` for Property and Casualty). Muse validates, merges into the banks, rebuilds, and pushes.
- `docs-archive/passthelicense-handoff.md` — background notes on the project.

## Deploy

Pushes to `main` auto-deploy via Cloudflare Pages (build command: `cd site && python3 build.py`, output: `site/dist`).

## Email list and test feedback (issue #91)

- `functions/api/subscribe.js` and `functions/api/feedback.js` are Cloudflare Pages Functions. They deploy with the site and only run on `/api/*` (`build.py` writes `site/dist/_routes.json`).
- They save to the D1 database `passthelicense-site`. The Pages project needs a D1 binding named `DB` pointing to it (Settings > Bindings, for both Production and Preview). Without the binding the forms show an email-us link instead.
- Tables: `subscribers`, `feedback`, and `hits` (spam limiter; one-way IP hash, deleted after a day). Schema: `db/schema.sql`. Apply the schema once to the production D1; the functions do not create tables, and answer 503 `db_not_ready` if a table is missing.
- To read or export: Cloudflare dashboard > Storage and databases > D1 > `passthelicense-site` > Console, e.g. `SELECT email, created_at FROM subscribers WHERE status = 'active';`
- Before the first send, import the list into an email service that adds unsubscribe links and your mailing address (required by CAN-SPAM).

## Content rules (standing)

- Plain ASCII only in all question content.
- Every state-law fact cited to an official source (statute/regulation URL in Source URL).
- Original questions only.
- Exact CSV headers must not change — `build.py` reads them literally.
- Rows whose Source Type starts with `Secondary` stay hidden from the site.
- Trevor (the owner) is the subject-matter reviewer.
- Flashcards: term-and-definition card banks (`*_Cards.csv`), every exam launches with its deck. Rules in `docs/workflow/flashcards.md`.
