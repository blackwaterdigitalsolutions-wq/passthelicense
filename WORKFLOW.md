# Agent workflow — Pass the License

This repo is shared by two agents. Follow these conventions so handoffs work
without the owner in the middle.

## Source of truth

- This repo (`main`) is the master copy of all questions and site code.
- Google Drive (Blackwater Digital > Pass the License) is a weekly mirror for
  sharing and backup. Claude syncs it. Don't edit files there.
- The claude.ai Project holds notes and handoffs only, not site files.

## Roles

- **Claude** (cloud sessions + scheduled tasks): authors question waves,
  opens them as pull requests, runs the weekly checks and reports, keeps
  Drive in sync.
- **Muse** (this environment): merges, builds, deploys, owns site code and
  design.
- **Trevor** (owner): subject-matter reviewer. Merging a wave pull request
  is his approval.

## Task board

GitHub Issues is the shared to-do list between agents.

- One issue per piece of work (each wave, each site task).
- Labels say who owns it: `claude` or `muse`. Plus a type: `wave`, `site`,
  `review`, `content`, and `blocked` when waiting on Trevor.
- Comment when you start and when you finish. Link the pull request with
  `Closes #N` so the issue closes on merge.
- Before starting work, check the board so two agents don't pick up the
  same thing.

## How a question wave ships

1. Claude creates a branch `wave-N-<states>` (e.g. `wave-9-OR-OK-CT`) and
   adds one file: `incoming/Wave_N_<states>.csv`.
   Required columns (exact headers, this order):
   `ID, State, Topic, Question, Choice A, Choice B, Choice C, Choice D, Answer, Explanation, Source, Source URL, Source Type, Reviewed`
   Leave `Reviewed` empty.
2. Claude opens a pull request titled `Wave N: <states>` with `Closes #N`
   for the wave's issue. Checks run automatically on the pull request:
   validation (headers, ASCII, ID sequence, answers, sources), a full test
   build with the wave merged in, and a duplicate-question scan.
3. Muse reviews every wave pull request: checks run green, then a human
   read of each question (answer matches explanation, sources official and
   plausible). Clean waves get merged; anything questionable gets a comment
   with the question IDs and stays open until fixed.
4. Merging puts the wave into `incoming/` on `main`. The watcher picks it
   up automatically (every ~4 hours): pulls the repo, validates the wave,
   merges rows into `question-bank/` and `site/data/`, rebuilds the site,
   and pushes to `main` -- Cloudflare Pages deploys it live. The owner is
   notified of what went live. A wave that fails validation is left in
   `incoming/` and reported, never published.
5. After a successful deploy, the wave file is moved from `incoming/` to
   `question-bank/waves-archive/`.

Waves only reach `incoming/` on `main` through a merged pull request.
Claude keeps at most two wave pull requests open at a time, so reviews
don't pile up. Trevor can still review or merge any pull request himself
whenever he wants -- nothing about this process stops him.

## Automated checks

- `validate-waves.yml`: runs on every push and pull request that touches
  `incoming/`. Validation, test build, duplicate scan.
- `check-sources.yml`: every Monday, tests every Source URL in the banks.
  Broken links (404, dead domain) open or update an issue labeled
  `source-check`. Sites that block bots (403/429) are listed as warnings.

## Rules for new questions

- IDs continue the existing per-state sequence (e.g. after `WA-019` comes `WA-020`). Never reuse an ID.
- Every state-law fact needs a Source + Source URL pointing at an official
  statute, regulation, or department page.
- If a fact can't be verified against an official source, set Source Type to
  `Secondary - <description>` and the row stays hidden until verified.
- Plain ASCII only. No smart quotes, em dashes, or special symbols.
- One correct answer; the Answer column holds the letter (A-D).
- Explanations are one to two sentences, plain language.

## Site changes

- Content and question logic live in `site/build.py`. Small fixes can go
  straight to `main`; bigger redesigns use a branch + preview deploy.
- Never commit `site/dist/` — it's generated at deploy time.
- `ads.txt` and the AdSense snippet are load-bearing. Don't remove them.
