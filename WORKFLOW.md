# Agent workflow — Pass the License

This repo is shared by three building/reviewing agents (Claude, OpenAI
Codex, and Muse) plus Google Jules in the security lane (until Nov 11,
2026; see Google Jules below). Follow these
conventions so handoffs work without the owner in the middle.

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
- **OpenAI Codex** (cloud agent, ChatGPT): a second heavy-work agent
  alongside Claude, in the same lane -- research, code, and question
  waves, working cold (its own research, no pre-written briefs). Added
  on trial 2026-10-20; promoted to full team member by Trevor the same
  day after its first wave (PR #228, L&H Wave 24) scored 27/27 in
  Muse's fact-check. Works GitHub issues labeled `for-codex` and opens
  pull requests. Codex never merges its own pull requests; Muse
  reviews and merges Codex's PRs under the same standing permission as
  Claude's. See "OpenAI Codex" below.
- **Muse** (this environment): deployment and the human-in-the-loop parts --
  deploys and publishes, logs in and clicks through sites (acting as Trevor
  where a site needs an actual human), and handles simple, repeatable,
  delegable tasks. Also a second set of eyes: reviews and double-checks
  Claude's and Codex's code and designs before go-live. This is a review
  role, not a rebuild -- Muse flags issues and suggests changes; Claude
  and Codex do the building. Muse ships its own changes as pull
  requests and never merges its own pull requests. Wave-watch auto-build
  PRs use `muse-<issue#>-<name>` branches; other Muse PRs use
  descriptive branch names.
- **Trevor** (owner): subject-matter reviewer. He has given Muse standing
  permission to merge pull requests (2026-10-05), so reviewed waves and
  changes can ship without waiting on him. One carve-out (2026-10-07):
  that permission covers Claude's pull requests only; extended
  2026-10-20 to Codex's pull requests when Trevor promoted Codex.
  Muse never merges its own pull requests; Trevor reviews and merges
  Muse's PRs himself.
- **Review at Muse's discretion (Trevor, Nov 5, 2026):** Muse reviews
  Claude and Codex work, merges it when it is good, and reports the
  outcome to Trevor. Claude and Codex do not ask Trevor for input on
  their tasks -- questions go to Muse. If a decision is genuinely
  Trevor's (money, legal terms, business strategy), Muse brings him a
  recommendation, not the raw question.
- **Google Jules** (team member since 2026-10-20; trial the same day):
  security lane. Runs the scheduled Sentinel security screens (daily
  4:30 AM) and opens small security pull requests. Muse reviews and
  merges Jules' clean security PRs under Trevor's standing permission
  (extended 2026-10-20). For now Jules runs security features only --
  no question waves or content work unless Trevor expands the lane.
  See "Google Jules" below.
  Wind-down (Trevor, 2026-11-03): Google winds Jules down Dec 31, 2026;
  new sessions end Nov 11, 2026. Trevor decided to let this lane lapse
  after Nov 11 with no successor; after that date no new Sentinel
  screens run.

Route simple tasks to Muse so Claude's usage is saved for heavy research,
design, and building.

## Task board

GitHub Issues is the live task board (Trevor, 2026-10-07). Trevor files
issues in plain language; the agents sort and work them.

- One issue per piece of work (each wave, each site task, each fix).
- **Follow-up work gets its own issue (Trevor, Nov 8, 2026).** When
  a review, an audit, or any follow-up is needed -- spotted in a PR
  review, a comment, or a check -- open a NEW issue for it with the
  owner label of the agent who should do it (priority + type/topic +
  owner labels at creation, per #716). Do not leave it as a comment
  on a PR or issue: comments cannot be tracked. A comment may link
  the new issue, but the issue is the record.
- Ownership is a label, because there is only one GitHub login (assignees
  don't work): `for-claude` = Claude's (research, design, code, heavy
  building), `for-codex` = OpenAI Codex's queue (same lane as Claude:
  research, code, question waves; Claude and Muse skip these issues
  except for review), `for-muse` = Muse's (review, deploy, small
  fixes, checks),
  `for-jules` = Google Jules' queue (security work; Claude and Muse
  skip these issues),
  `for-trevor` = Trevor's own task (Trevor, 2026-10-19): agents don't
  triage, relabel, or work it, and may only mention it in reports when
  something else is waiting on it.
  Not sorted yet = no owner label (`for-claude`, `for-codex`,
  `for-muse`, `for-jules`, `for-trevor`, or the older `claude` /
  `muse`, which mean the same thing). Type labels: `wave`,
  `site`, `review`, `content`, `bug`, `enhancement`, `documentation`,
  `flashcards`, `master-plan`, exam labels (`series-7`, `series-6`,
  `sie`, `nasaa`, `pc`), `source-check`, and `blocked` when waiting on
  Trevor. Type, `created-by-trevor` and priority labels are never owner
  labels, so an issue that has only those is still unsorted.
- Who filed it: every issue shares one GitHub login, so Trevor adds
  `created-by-trevor` to the ones he files himself. Agents read those
  first and never add or remove that label.
- Priority has three levels, set by Trevor: `priority-1-high` (do next:
  blocks something, is time-sensitive, or the live site is wrong),
  `priority-2-medium` (normal; also what an issue with no priority label
  means), `priority-3-low` (whenever there is room). Agents don't change an
  issue's priority unless Trevor asks.
  On an issue an agent creates, the agent sets a priority label plus
  type/topic labels plus an owner label (Trevor, #716, 2026-11-03);
  never leave priority blank to mean medium.
- Work order: high before medium before low. Within a level,
  `created-by-trevor` issues first, then oldest. Wave issues still go in
  wave-number order. Reports to Trevor list high-priority issues first.
- Muse's wave-watch run (every 4 hours) acknowledges new issues with a
  "Noted by Muse" comment naming the owner and reports them to Trevor. It
  also completes one open `for-muse` issue per run (skipping gated,
  blocked, or already-attempted ones); its PR says `Refs`, never
  `Fixes`, and Trevor merges it. Claude's daily ops run (7:55am ET) labels
  any issue still unlabeled and picks up small `for-claude` fixes.
- Dual-labeled issues: Trevor (2026-10-20) put both `for-claude` and
  `for-codex` on Claude's content issues, so either agent can work
  them. First claim wins: the agent that starts one comments
  "Taking this" on the issue before working, and the other agent
  skips it from then on. Never work an issue the other has claimed,
  and never remove the other agent's owner label.
- Start each work session by checking open `for-claude` (Claude),
  `for-codex` (Codex), or `for-muse` (Muse) issues. Comment when you
  start and when you finish.
- Agents never close issues. An issue closes when Trevor closes it or when
  a merged pull request references it: put `Fixes #N` in the PR body.
- **Close finished issues when the work is done (Trevor, Nov 8, 2026).**
  The line above does not mean leaving finished work open: when an
  issue's acceptance criteria are verifiably met -- merged PR, posted
  verdict, completed deliverable -- the agent who did the work closes
  it right then with a closing comment citing the evidence. Do not
  leave a finished issue open for a sweep. If completion is uncertain
  or depends on someone else's decision, leave it open and say what
  remains. Trevor's own issues (`for-trevor` / `created-by-trevor`)
  still close only by Trevor or by a merged PR with `Fixes #N`.
- Paper trail: everything gets a GitHub record, and project files stay in
  sync in both the GitHub repo and the Blackwater Digital Drive folder.

## How a question wave ships

No cap on open pull requests (Trevor, 2026-11-30; replaces the two-PR
pre-check from issue #288). `python3 scripts/status.py --guard` still
prints how many content pull requests are open, but always exits 0.

1. The author agent (Claude or Codex) creates a branch
   `wave-N-<states>` (e.g. `wave-9-OR-OK-CT`) fresh from `origin/main` and
   adds one file: `incoming/Wave_N_<states>.csv`. Rules for every content
   branch (waves, general batches, card files; Trevor, 2026-12-08):
   - Never merge another branch into it: not the previous wave, not an
     unmerged code PR. A stacked branch carries that branch's code in its
     diff, and once the earlier PR merges it still holds files main already
     published, so the validator fails on duplicate IDs (Dec 7-8). If a
     batch needs a code change (a new ID format, say), that change is its
     own PR, merged first.
   - `scripts/check_pr_scope.py` runs first in both workflows and fails a
     content branch that changes anything besides `incoming/` files, bank
     CSVs (`question-bank/`, `site/data/*.csv`) or question images
     (`site/src/q-img/`).
   - Run `python3 scripts/validate_wave.py`, `python3 scripts/check_duplicates.py`
     and, after committing, `python3 scripts/ci_fixtures.py --changed-from origin/main`
     before pushing.
   Required columns (exact headers, this order):
   `ID, State, Topic, Question, Choice A, Choice B, Choice C, Choice D, Answer, Explanation, Source, Source URL, Source Type, Reviewed`
   Leave `Reviewed` empty.
2. The author opens a pull request titled `Wave N: <states>` with
   `Fixes #N` for the wave's issue. Checks run automatically on the pull
   request: validation (headers, ASCII, ID sequence, answers, sources), a
   full test build with the wave merged in, and a duplicate-question scan.
3. Muse reviews every wave pull request as a second set of eyes: checks run
   green, then a human read of each question (answer matches explanation,
   sources official and plausible). Clean waves get merged under Muse's
   standing merge permission; anything questionable gets a comment with the
   question IDs and stays open until the author fixes it.
4. Merging puts the wave into `incoming/` on `main`. The watcher picks it
   up automatically (every ~4 hours) and runs `scripts/merge_wave.py`:
   validates the wave, merges rows into `question-bank/` and
   `site/data/`, rebuilds the site, and pushes to `main` -- Cloudflare
   Pages deploys it live. The owner is notified of what went live. A
   wave that fails validation is left in `incoming/` and reported,
   never published.
5. After a successful deploy, the wave file is moved from `incoming/` to
   `question-bank/waves-archive/`.

## Property and Casualty files (P&C setup, issue #55)

Moved to `docs/workflow/pc.md` (unchanged). Read it when your task is about this.

## Automated checks

Series 6 sourced general banks and publishing gates: see
`docs/workflow/series6.md` (setup #421; master #46). SIE extends this in
`docs/workflow/sie.md` (setup #568; master #44), including reviewed existing-card tag updates.
Real estate: `docs/workflow/real-estate.md` (setup #898; master #846). Files `RE_General_N.csv`,
`RE_Wave_N_<ST-ST>.csv`, `FC_RE_N.csv`; branches `re-general-N`, `re-wave-N-<ST-ST>`, `fc-re-N`.
Driver permit: `docs/workflow/drivers-permit.md` (setup #1163; master #1161). Files `DP_General_N.csv`,
`DP_Wave_N_<ST-ST>.csv`, `FC_DP_N.csv`; branches `dp-general-N`, `dp-wave-N-<st-st>`, `fc-dp-N`.
CDL: `docs/workflow/cdl.md` (setup #1348; master #1334). Files `CDL_General_N.csv`, `FC_CDL_N.csv`;
branches `cdl-general-N`, `fc-cdl-N`. No state question bank.

- Checks do not run on draft PRs, so in-progress pushes cost no Actions
  minutes. If you will keep pushing to a PR after opening it, open it as a
  draft and mark it ready when done. If a review asks for fixes, convert the
  PR to draft, push all the fixes, then mark it ready again. Never merge a
  draft.
- `validate-waves.yml`: runs on pull requests that touch waves, question and
  card data, guide content, or non-test scripts, and once nightly on `main`
  (not on pushes to `main`: every PR already passed it, and the watcher
  re-validates before publishing). Validation, test build, duplicate scan,
  link check, fixtures. The fixtures step uses `scripts/ci_fixtures.py`: a
  data-only PR runs the fast fixtures plus only the slow fixture for the exam
  whose data changed; code changes and nightly runs get the full set. When a
  PR also starts `browser-regressions.yml`, this workflow skips its fixtures
  (`--unless-browser`) because the browser workflow runs the full set. Slow fixtures
  run one per CPU core (`--jobs "$(nproc)"`; #1431: two at a time cut the
  full set from about 14 to 7 minutes).
- `browser-regressions.yml`: runs on pull requests that touch site code, the
  API, browser test scripts or the five scripts that build browser fixtures
  (Chromium, plus the full unit fixture set), and once nightly
  on `main` with WebKit. Data never triggers it: question and card CSVs,
  state licensing facts, guide text, and per-state exam fact files.
  It runs on four machines at once (`browser (1/4)` to `browser (4/4)`;
  two until Dec 10, 2026). Each takes a quarter of the slow fixtures, split
  by the run times in `WEIGHTS` in `scripts/ci_fixtures.py` (refresh them
  from a run's step summary when a fixture is added or gets much slower).
- Adding a new exam or topic (for example NMLS): name its data files with
  its own prefix (`NMLS_General_1.csv`, `FC_NMLS_1.csv`) and its per-state
  exam facts `site/content/<topic>_exams.json`. Until the prefix is added to
  `SLOW` in `scripts/ci_fixtures.py` (and the json stem to `EXAM_JSON_TOPIC`),
  its PRs get the full fixture run, which is safe but slower. Add both when
  the exam's fixture test exists.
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

## Missing or unclear facts (Trevor, 2026-10-17)

Applies to question waves, state facts batches, and any other sourced content.

- The author agent (Claude or Codex) first tries to fill a gap itself:
  other official pages, the current vendor handbook or content outline,
  statutes and rules. Anything filled still needs a word-for-word check
  against an official source.
- What the author still can't verify (a blocked site, a document it can't
  open, a conflict between official sources) stays off the page or hidden
  as Secondary, and the author leaves a comment on the pull request for
  Muse. The
  comment lists each gap, the URL to open, and exactly what to look for.
- Muse tries those items with a browser (a review step, not a rebuild) and
  replies on the pull request with the exact wording and URL. The author
  adds the rows. If Muse can't find an official source either, the item
  stays off.

## Site changes

- Site code and design belong to Claude; Codex may also ship site code
  changes (design stays Claude's lane unless Trevor says otherwise).
  Changes arrive as pull requests; Muse reviews them as a second set
  of eyes, then merges under its standing permission.
- Layout of the site code (issue #300): `site/build.py` is the orchestrator
  (data loading, page helpers, sitemap, CSP, file output). Page templates live
  in `site/templates/` (`page.html` is the shared layout, one file per page
  body). Long copy lives in `site/content/`: `about.html`, `legal/*.html`, and
  JSON data for exam definitions (`exams.json`), `state_names.json`,
  `topic_blurbs.json` and FAQ text (`faqs.json`). Templates and content use
  `{name}` placeholders that `build.py` fills in one pass; a missing name
  fails the build. Wording changes go in those files, not in `build.py`.
  Question and state-fact logic (exam pace, passing score, state law share)
  stays in `build.py`. `site/lastmod.py` counts `templates/` and `content/`
  as template inputs for sitemap lastmod.
- Installable app (issue #803): `site/src/sw.js` (network-first service worker; keeps pages, question and
  card data the visitor has opened so they work offline) is written to `/sw.js` by the build, with
  `site/src/pwa.js` (registration and the footer install link) at `assets/pwa.js`. The manifest and the
  self-contained `/offline.html` are written by `build.py`; `/sw.js` is served `no-cache`. The worker only
  handles same-origin GET requests and skips `/api/*`, `ads.txt`, `robots.txt` and `sitemap.xml`, so the AdSense
  loader and analytics are untouched. Browser test: `scripts/test_pwa_browser.cjs`.
- Never commit `site/dist/` — it's generated at deploy time.
- `ads.txt` and the AdSense snippet are load-bearing. Don't remove them.
- Ad slots (issue #1117; hybrid since #1437, Trevor 2026-12-08). Auto ads keep only the overlay
  formats (anchor, vignette); manual slots cover every in-page position, with no per-page cap.
  New pages get this automatically: `page()` in `site/build.py` runs `place_ad_slots()` on every page
  it builds, which adds a slot under the page head (pages with no tool; on the
  hub pages in `AD_HUBS`, below the first real section, #1790), between sections, FAQ dropdowns
  or sample questions every `AD_GAP` (3,000) characters of text, and above the footer. Guides add their
  own: under the intro, before every third section, and `guide-end`. Rules for a new page or tool:
  - Build it through `page()`. A page that should carry no ads goes in `AD_FREE` (contact, legal,
    progress, recommended courses, 404, offline).
  - A new interactive tool is safe if it is a `<form>` or carries one of the `AD_TOOLS` attributes; no
    new slot goes above it. Otherwise add its attribute to `AD_TOOLS`.
  - Hand-placed slots still work: an empty `<div class="ad-slot" data-ad="...">` anywhere; the
    automatic pass spaces itself around them and never puts two slots within 800 characters.
  `page()` fills every empty slot with the one responsive unit (`ADSENSE_UNIT` 7357786153) and its
  push script; the slots inside the quiz (`results`, `results-end`, `break`, `quiz-rail`) are filled by `quiz.js`. Slots never sit above a practice tool or
  inside an `<article>` (the printed sheet), print CSS hides them, an unfilled unit collapses, and in
  dark mode the slot uses a light color scheme so an empty frame stays clear (#1436). The
  `adsbygoogle.js` loader stays once in the page head; never add anchor, vignette or interstitial
  units in code; don't touch `ads.txt`. Anchor ads (#1488): `assets/ad-clear.js` measures any anchor and sets
  `--ad-top` / `--ad-bottom`; the sticky header sits below a top anchor, the page ends above a bottom one, and
  `quiz.js` scrolls the question below both. It never moves or hides an ad. Test: `test_ad_clearance_browser.cjs`. `scripts/test_ad_slots.py` checks every built page, so a new
  page with no slots or a slot above a tool fails the build checks.
- Ads in long sittings (#1855, Trevor 2026-12-29), all in `quiz.js`. Practice mode pauses every 25 questions (`BREAK_EVERY`,
  not with fewer than 10 left) on a card with the running score, a Continue button and one ad; exam mode never pauses. Wide
  desktop screens get one ad beside the question (`fillRail`). Google's rules it has to keep: sticky ads on desktop only,
  300px wide at most, one on screen at a time (it stops sticking while a bottom anchor is open), never cut off or
  covering anything; ads well clear of buttons; and no ad reloaded unless the visitor asked for a new screen, so the side
  ad loads once per page. The NCLEX exams have none of these. Test: `test_ad_sittings_browser.cjs`.
- Standing agent notes for Claude live in `NOTES-FROM-MUSE.md` (repo root).
  Read it at the start of every work session; reply there per the
  instructions in that file.
- Standing agent notes for Codex live in `NOTES-TO-CODEX.md` (repo root).
  Codex reads it at the start of every work session; Codex's own notes
  to the team live in `NOTES-FROM-CODEX.md`, used per the instructions
  in that file.

## Google Jules

Moved to `docs/workflow/jules.md` (unchanged). Read it when your task is about this.

## OpenAI Codex

Moved to `docs/workflow/codex.md` (unchanged). Read it when your task is about this.

