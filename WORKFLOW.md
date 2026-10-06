# Agent workflow — Pass the License

This repo is shared by two agents. Follow these conventions so handoffs work
without the owner in the middle.

## Source of truth

- This repo (`main`) is the master copy of all questions and site code.
- Google Drive (Blackwater Digital > Pass the License) is a weekly mirror for
  sharing and backup. Claude syncs it. Don't edit files there.
- The claude.ai Project holds notes and handoffs only, not site files.

## Roles

Team split (clarified by Trevor 2026-10-05; full statement in Drive:
Blackwater Digital > Plans & Docs > team-roles-claude-and-muse.md):

- **Claude** (cloud sessions + scheduled tasks): the heavy work -- research,
  design, and code. Authors question waves and opens them as pull requests,
  builds site code and designs, runs the weekly checks and reports, keeps
  Drive in sync.
- **Muse** (this environment): deployment and the human-in-the-loop parts --
  deploys and publishes, logs in and clicks through sites (acting as Trevor
  where a site needs an actual human), and handles simple, repeatable,
  delegable tasks. Also a second set of eyes: reviews and double-checks
  Claude's code and designs before go-live. This is a review role, not a
  rebuild -- Muse flags issues and suggests changes; Claude does the
  building.
- **Trevor** (owner): subject-matter reviewer. He has given Muse standing
  permission to merge pull requests (2026-10-05), so reviewed waves and
  changes can ship without waiting on him.

Route simple tasks to Muse so Claude's usage is saved for heavy research,
design, and building.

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
3. Muse reviews every wave pull request as a second set of eyes: checks run
   green, then a human read of each question (answer matches explanation,
   sources official and plausible). Clean waves get merged under Muse's
   standing merge permission; anything questionable gets a comment with the
   question IDs and stays open until Claude fixes it.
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
don't pile up. Trevor gave Muse standing permission to merge (2026-10-05);
Claude never merges its own pull requests.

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

- Site code and design belong to Claude: changes arrive as pull requests,
  Muse reviews them as a second set of eyes, then merges under its standing
  permission.
- Content and question logic live in `site/build.py`.
- Never commit `site/dist/` — it's generated at deploy time.
- `ads.txt` and the AdSense snippet are load-bearing. Don't remove them.
