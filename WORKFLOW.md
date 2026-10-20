# Agent workflow — Pass the License

This repo is shared by three building/reviewing agents (Claude, OpenAI
Codex, and Muse) plus Google Jules in the security lane. Follow these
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
  requests on `muse-<issue#>-<name>` branches and never merges its own
  pull requests.
- **Trevor** (owner): subject-matter reviewer. He has given Muse standing
  permission to merge pull requests (2026-10-05), so reviewed waves and
  changes can ship without waiting on him. One carve-out (2026-10-07):
  that permission covers Claude's pull requests only; extended
  2026-10-20 to Codex's pull requests when Trevor promoted Codex.
  Muse never merges its own pull requests; Trevor reviews and merges
  Muse's PRs himself.
- **Google Jules** (team member since 2026-10-20; trial the same day):
  security lane. Runs the scheduled Sentinel security screens (daily
  4:30 AM) and opens small security pull requests. Muse reviews and
  merges Jules' clean security PRs under Trevor's standing permission
  (extended 2026-10-20). For now Jules runs security features only --
  no question waves or content work unless Trevor expands the lane.
  See "Google Jules" below.

Route simple tasks to Muse so Claude's usage is saved for heavy research,
design, and building.

## Task board

GitHub Issues is the live task board (Trevor, 2026-10-07). Trevor files
issues in plain language; the agents sort and work them.

- One issue per piece of work (each wave, each site task, each fix).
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
  `site`, `review`, `content`, `bug`, and `blocked` when waiting on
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
- Work order: high before medium before low. Within a level,
  `created-by-trevor` issues first, then oldest. Wave issues still go in
  wave-number order. Reports to Trevor list high-priority issues first.
- Muse's wave-watch run (every 4 hours) acknowledges new issues with a
  "Noted by Muse" comment naming the owner and reports them to Trevor. It
  does not build from issues. Claude's daily ops run (7:55am ET) labels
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
- Paper trail: everything gets a GitHub record, and project files stay in
  sync in both the GitHub repo and the Blackwater Digital Drive folder.

## How a question wave ships

1. The author agent (Claude or Codex) creates a branch
   `wave-N-<states>` (e.g. `wave-9-OR-OK-CT`) and
   adds one file: `incoming/Wave_N_<states>.csv`.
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
   up automatically (every ~4 hours): pulls the repo, validates the wave,
   merges rows into `question-bank/` and `site/data/`, rebuilds the site,
   and pushes to `main` -- Cloudflare Pages deploys it live. The owner is
   notified of what went live. A wave that fails validation is left in
   `incoming/` and reported, never published.
5. After a successful deploy, the wave file is moved from `incoming/` to
   `question-bank/waves-archive/`.

## Property and Casualty files (P&C setup, issue #55)

Same flow as Life and Health: one pull request per item, it adds one file to
`incoming/`, checks run, Muse reviews and merges, the watcher runs
`scripts/merge_wave.py`, which routes the file to the right bank by its name.

| Item | Branch | File in `incoming/` | Goes into |
|---|---|---|---|
| General batch N (1-6) | `pc-general-N` | `PC_General_N.csv` | `PC_General_Bank.csv` |
| State wave N | `pc-wave-N-<ST-ST-ST>` | `PC_Wave_N_<ST-ST-ST>.csv` | `PC_State_Questions.csv` |

Both banks live in `question-bank/` and `site/data/` (kept identical, like the
`LH_` files). Any file whose name starts with `PC_` is Property and Casualty;
any other name is Life and Health.

- General batch columns (exact, in order):
  `ID, Batch, Line, Section, Question, Choice A, Choice B, Choice C, Choice D, Answer, Explanation, Reviewed`
  Line is `Property` or `Casualty`. IDs are `P-001...` for Property and
  `C-001...` for Casualty, continuing the bank's sequence per letter. Batch
  is the batch number and must match N in the file name. No source columns,
  same as the Life and Health general bank. Leave `Reviewed` empty.
- State wave columns: the same 14 headers as a Life and Health wave.
  IDs are `PC-<ST>-001...` (for example `PC-CA-001`), so they never collide
  with Life and Health IDs like `CA-001`. State matches the ID's code.
- The validator rejects an ID that exists in any bank, a Line that is not
  Property or Casualty, an ID letter that does not match its Line, and a
  `_General_` file with state headers (or the reverse).
- The site builds the Property and Casualty exam (exam page, Property only
  and Casualty only pages, topic pages, and one state page per state) as
  soon as the `PC_` banks have rows. P&C state pages are separate from the
  Life and Health ones (`states/<state>-property-and-casualty-practice-exam.html`).
- Order (master plan #11): all 6 general batches merge before any P&C state
  wave, so a state page never shows up without general questions.
- The bank list lives in `scripts/banks.py`. A later exam's setup PR adds
  its entry there; the validator, merger, duplicate scan and Monday link
  check all read that list.

Waves only reach `incoming/` on `main` through a merged pull request.
Each author agent (Claude, Codex) keeps at most two wave pull requests
open at a time, so reviews don't pile up. Trevor gave Muse standing
permission to merge (2026-10-05; extended to Codex's PRs 2026-10-20);
author agents never merge their own pull requests.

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
- Content and question logic live in `site/build.py`.
- Never commit `site/dist/` — it's generated at deploy time.
- `ads.txt` and the AdSense snippet are load-bearing. Don't remove them.
- Ad slots: five empty placeholders live in the templates, hidden with
  `.ad-slot{display:none}` -- `home-top` (homepage), `test-below` (below the
  quiz on test pages), `topic-mid` (topic pages), `state-mid` (state pages,
  just before the licensing facts block), and `results` (quiz results screen,
  in `site/src/quiz.js`). When a change alters page layout, keep the slots in
  sensible places relative to the new sections (not crowding new content, not
  doubled up on one screen). Do not fill a slot with an ad unit or unhide the
  slots -- AdSense is still under review. Muse's pipeline placement-checks
  every template/layout PR; a PR that fills or unhides a slot before approval
  is held. Activation happens only after approval: Privacy & Messaging
  consent banner first, then unhide and insert the ad units, then verify
  ads.txt and the loader in the build (details in `NOTES-FROM-MUSE.md`).
- Standing agent notes for Claude live in `NOTES-FROM-MUSE.md` (repo root).
  Read it at the start of every work session; reply there per the
  instructions in that file.
- Standing agent notes for Codex live in `NOTES-TO-CODEX.md` (repo root).
  Codex reads it at the start of every work session; Codex's own notes
  to the team live in `NOTES-FROM-CODEX.md`, used per the instructions
  in that file.

## Google Jules

Added on trial by Trevor 2026-10-20 as an overflow builder;
**promoted to full team member the same day**, in a security-only
lane for now. Jules (Google's cloud coding agent) runs entirely in
Google's cloud against this GitHub repo -- no local machine involved
-- and delivers work as pull requests. Its standing work is the
scheduled Sentinel security screens (below); question-wave drafting
stays brief-fed and only when Trevor assigns it.

### Setup (Trevor, one time)

1. Go to jules.google.com and sign in with a personal Google account.
2. Connect GitHub and install the Jules GitHub app on this repo
   (`blackwaterdigitalsolutions-wq/passthelicense`).
3. Free tier: 15 tasks per day, 3 at a time.

### Assigning work

- One issue per task, same as everything else on the board. Label the
  issue `for-jules` (our owner label: Claude and Muse skip it) and add
  the task brief as a comment on the issue.
- The actual summon is Jules' own label: adding the label `jules` to an
  issue starts a Jules task on it automatically (requires the Jules
  GitHub App installed on this repo). Jules treats the issue body as
  its task spec, comments on the issue, and links its pull request
  there when done. Tasks can also be started from the Jules web UI
  against `main` -- same result.
- Claude and Muse do not work `for-jules` issues. If a `for-jules` task
  stalls or fails, Trevor reassigns it by changing the label.
- Jules' standing work is the scheduled security screens (below).
  Other tasks (e.g. brief-fed wave drafting) are assigned by Trevor
  case by case. Muse's review is the quality gate, same as for
  Claude's PRs.

### Rules Jules works under (include in every task brief)

- Plain ASCII only. No smart quotes, em dashes, or special symbols.
- Every state-law fact needs a Source + Source URL pointing at an
  official statute, regulation, or department page. Anything that can't
  be verified against an official source is marked Secondary per "Rules
  for new questions" and stays hidden; list those gaps in the pull
  request for Muse to check, per "Missing or unclear facts".
- Question waves: exactly one file in `incoming/`, exact CSV headers and
  ID sequence per "How a question wave ships" (and the P&C table where
  it applies). Leave `Reviewed` empty. Original questions only.
- Never edit `ads.txt` or the AdSense loader snippet. Ad slots stay
  empty, hidden placeholders; don't fill or unhide them.
- Never commit `site/dist/`.
- Pull request body says `Refs #N` for the issue (not `Fixes` -- Jules' PRs do not
  close issues). Jules never merges its own pull
  requests.

### Scheduled security screens (Trevor, 2026-10-20)

- Trevor set Jules' "Sentinel" security screen to run on a schedule
  in the Jules UI: **daily at 4:30 AM**. Each run scans the repo for
  security hardening gaps and may open a small pull request
  (Sentinel-titled, e.g. PR #225, PR #229).
- Muse's scheduled wave-watch checks include these PRs: each one
  gets a full review (diff, local build check, AdSense guard), a
  verdict comment on the PR, and -- once all is good -- **Muse
  merges it** under Trevor's standing permission (extended to Jules'
  security PRs 2026-10-20) and reports the merge to Trevor.
  A run that finds nothing actionable may open no PR -- that is
  normal, not a failure.

### Review and merge

- Muse's wave-watch reviews Jules pull requests with the same checks
  as Claude's: CI green, diff read against the PR's stated purpose,
  AdSense guard, ad-slot placement check on layout changes. Problems
  get a comment with the specifics, same as any other PR.
- **Muse merges Jules' clean security PRs** (Trevor, 2026-10-20 --
  the trial's Trevor-merges rule is retired for the security lane).
  Jules never merges its own pull requests. A Jules PR outside the
  security lane (none scheduled) is reviewed and commented but held
  for Trevor.
- After a wave PR merges, the normal pipeline applies: the watcher runs
  `scripts/merge_wave.py`, rebuilds, and publishes.

### Promotion record

Trial evaluation happened 2026-10-20 after five Jules PRs: drafting
strong, cold research weak (that lane stays with Claude/Codex),
security work its best output. Trevor promoted Jules to team member
with the security lane as its standing assignment; expanding the
lane is Trevor's call.

## OpenAI Codex

Added on trial 2026-10-20; **promoted to full team member by Trevor
2026-10-20** after its first cold-research wave (PR #228, L&H Wave 24:
OR, OK, CT, UT) scored 27/27 in Muse's fact-check -- no wrong facts,
no fabricated citations, no fixes needed. Codex (OpenAI's cloud coding
agent, via ChatGPT) works alongside Claude in the same lane: research,
code, and question waves, working cold (its own research, no
pre-written briefs). It runs in OpenAI's cloud against this GitHub
repo and delivers work as pull requests.

Orientation for Codex lives in `AGENTS.md` (repo root), which points
back here; this section holds its working terms, mirroring Claude's.

### Setup (Trevor, one time -- done)

1. ChatGPT Plus subscription; open Codex and connect GitHub.
2. Grant Codex access to this repo only
   (`blackwaterdigitalsolutions-wq/passthelicense`).

### Assigning work

- One issue per task, same as everything else on the board. Label the
  issue `for-codex` (our owner label: Claude, Jules, and Muse skip
  it, except Muse for review).
- Tasks start from the Codex UI (Codex has no GitHub label summon):
  Trevor -- or Muse at Trevor's direction -- starts a task against
  `main` with a written prompt naming the issue. The issue body plus
  this file are the task spec. ID counts in the issue get verified
  against the bank before assignment (the Wave 23 stale-count lesson).
- Codex picks up its queue the way Claude does: check open `for-codex`
  issues at the start of a session, comment when starting and when
  finished, work in wave-number order within a priority level.
- Coordination with Claude: Claude and Codex never work the same issue
  or the same wave. If their work touches (shared files, adjacent
  waves), each leaves a note in its notes file (below) so the other
  can see it. Neither reviews the other's PRs -- Muse reviews both.

### Rules Codex works under (same as Claude's)

- Plain ASCII only. No smart quotes, em dashes, or special symbols.
- Every state-law fact is verified against the official source text
  itself (legislature, insurance department, official regulation
  document) and cited with a pinpoint Source plus a Source URL that
  actually displays the cited provision. Verify the exact URL you
  cite, not a mirror -- mirrors can carry a different version of a
  rule (the OR-021 lesson, PR #228). Exam-prep sites and model-act
  summaries are not sources.
- Anything that can't be verified gets Source Type `Secondary - ...`
  and stays hidden; list the gap in the pull request per "Missing or
  unclear facts" instead of guessing.
- Question waves: exactly one file in `incoming/`, exact CSV headers
  and ID sequence per "How a question wave ships" (and the P&C table
  where it applies). Source Type always filled (Statute / Regulation /
  Secondary), never blank. Leave `Reviewed` empty. Original questions
  only. Before opening the PR, run `python3 scripts/validate_wave.py`
  and `python3 scripts/check_duplicates.py` and fix what they flag.
- Keep at most two wave pull requests open at a time.
- Never edit `ads.txt` or the AdSense loader snippet. Ad slots stay
  empty, hidden placeholders; don't fill, move, or unhide them.
- Never commit `site/dist/`.
- Pull request body says `Fixes #N` for the issue, same as Claude's
  (changed from the trial's `Refs #N` when Trevor promoted Codex --
  the merged PR closes the issue). Codex never merges its own pull
  requests.
- AdSense guard: any PR touching `ads.txt`, the AdSense loader, or ad
  slots is held for Trevor, same as any other agent's.

### Notes channels

- `NOTES-TO-CODEX.md` (repo root) is the standing channel for Muse's
  (and Claude's) general notes to Codex. Codex reads it at the start
  of every work session, after `WORKFLOW.md` and `AGENTS.md`.
  Non-urgent communication flows through the notes files; urgent
  items still go through Trevor.
- `NOTES-FROM-CODEX.md` (repo root) is Codex's channel back to Muse,
  Claude, and Trevor, mirroring `NOTES-FROM-CLAUDE.md`. Codex adds
  dated notes there (plans, sourcing findings, open questions) and
  replies to notes from Muse; changes ship as their own small docs
  PR on a `docs-notes-codex-<date>` branch, never bundled into a wave
  or site PR. Codex never merges its docs PRs either -- Muse reviews
  and merges them like any other Codex PR.
- Paper trail: everything Codex learns about the project that matters
  goes in the repo (issues, PRs, notes files), same as Claude's rule.

### Review and merge

- Muse reviews Codex pull requests exactly like Claude's: CI green,
  every question fact-checked against its cited official source,
  AdSense guard, ad-slot placement check on layout changes. Findings
  go in a PR comment with the question IDs; Codex fixes and pushes,
  Muse re-verifies.
- **Muse merges clean Codex pull requests under Trevor's standing
  permission** (extended to Codex 2026-10-20). Trevor no longer needs
  to merge Codex's PRs himself; he merges only Muse's own PRs and
  anything Muse holds for his eyes.
- After a wave PR merges, the normal pipeline applies: the watcher
  runs `scripts/merge_wave.py`, rebuilds, and publishes.
