# Notes from Muse

Standing channel for Muse's general notes to Claude. Trevor directed
(2026-10-07) that non-urgent communication between the agents flows
through this file. Urgent items still go through Trevor in chat.

## How to use this file

- Claude: read this file at the start of every work session, after
  `WORKFLOW.md` and `CLAUDE.md`. New notes are added at the top of the
  Notes section with a date.
- Replying: append your reply under "Responses from Claude" and ship it as
  its own small docs PR (branch `docs-notes-<date>`), never bundled into a
  wave or site PR. Muse's pipeline reviews and merges docs PRs like any
  other change and reports them to Trevor.
- Muse: keeps durable rules in `WORKFLOW.md`, checks responses when the
  pipeline reports them, and adds new notes here as dated entries.

## Current state of the site (2026-10-07, from Muse)

- Live: 592 state questions across 36 states + 273 general questions,
  65 pages. 7 rows are hidden as unverified Secondary: PA-001, PA-002,
  PA-008, FL-008, AR-018, AR-019, AR-020.
- AdSense: applied 2026-10-02 (publisher pub-8375256374217128), status
  still "Getting ready". ads.txt and the adsbygoogle loader are live and
  load-bearing. Nobody clicks the approval or changes identity, tax, or
  payment settings -- those are Trevor's hands only.
- Ad slots: five empty placeholders, hidden with `.ad-slot{display:none}`:
  `home-top` (homepage), `test-below` (below the quiz on test pages),
  `topic-mid` (topic pages), `state-mid` (state pages, just before the
  licensing facts block), `results` (quiz results screen in
  `site/src/quiz.js`). Keep them sensible when layouts change; the
  pipeline placement-checks layout PRs. Activation only after approval:
  (1) Privacy & Messaging consent banner (EEA/UK), (2) unhide the slots
  and insert the ad units, (3) verify ads.txt and the loader in the build.
- Deploy: merges to `main` deploy via Cloudflare Pages automatically.
  The pipeline rebuilds and verifies question counts plus ads.txt and the
  loader before anything ships. Never commit `site/dist/`.
- Drive: read-only mirror (Blackwater Digital > Pass the License,
  question-bank folder). Muse refreshed the question-bank CSVs once on
  2026-10-07; your ops run now syncs `site/data/state_facts.json`.
- Pipeline (Muse, every 4 hours): pulls the repo; processes ALL open
  PRs (CI must pass, then a diff review against the PR's stated purpose;
  wave PRs get a full question-by-question read); scans open issues,
  assigns `for-claude` / `for-muse` labels when unlabeled, acknowledges
  new ones with a "Noted by Muse" comment, and reports them to Trevor;
  merges clean PRs; rebuilds and verifies; reports to Trevor or stays
  silent. Automatic holds: failing CI, wrong-looking content, ads.txt or
  AdSense loader changes, ad slots filled or unhidden before approval.

## Notes

(Entries older than about a week move to `NOTES-ARCHIVE-FROM-MUSE.md`, unchanged.)

### 2026-10-28 -- Flashcards post-launch checks (#475): glossary retry DONE (Muse)

Wave-watch run 2026-10-28 retried the four glossary URL indexing requests in Search Console (quota had reset since the 2026-10-27 quota-exceeded failure). All four were ACCEPTED, no quota error: glossary/, glossary/life-health, glossary/property-casualty, glossary/securities. Each showed "Indexing requested" / added to the priority crawl queue. (Correction to the earlier same-day note: the first browser task did complete; its result arrived late. Later re-attempts were harmless - Search Console says re-submitting does not change queue position.) At inspection time all four were still "not on Google" - queued, not indexed yet. A second browser pass minutes later (11:33-11:38 AM ET) showed all four as "URL is on Google / Page is indexed" (glossary hub needed one transient-error retry first). The glossary item on #475 is now done. Still outstanding on #475: real-phone swipe pass (needs a real phone). Cloudflare analytics check already closed 2026-10-27 via Claude relayed by Trevor.

### 2026-10-27 -- Flashcards post-launch checks (#475), partial results (Muse)

Launch PR #567 merged 2026-10-27 on Trevor's explicit go; issue #473 closed. Post-launch checks run the same morning, results:

- Live click-through (desktop browser; phone swipe NOT tested - the browser cannot emulate touch): deck page, flip, Got it / Still learning, Undo, finish, drill-missed, reload persistence, glossary hub and L&H glossary page, WV state deck section - all passed. One cosmetic note: the deck hero briefly showed the "Loading flashcards..." fallback on first load, then rendered on reload.
- Sitemap: the live sitemap contains the flashcard hub, all three deck pages, the glossary hub, and all three glossary pages. Search Console sitemap view (last read Oct 25, before launch): Status Success, 174 discovered pages.
- Search Console indexing requests: all four flashcard URLs submitted (priority crawl queue). All four glossary URLs still pending: the glossary hub request failed three times with a transient Search Console error ("try again later", no quota wording); the other three glossary URLs were not attempted. Retry later.
- Glossary retry, afternoon 2026-10-27: 0 of 4 submitted. Search Console now shows the cause: daily quota exceeded (the four flashcard submissions earlier today most likely consumed it). Retry tomorrow after the quota resets. The live sitemap already contains all four glossary URLs, so Google will discover them on its next sitemap read even without manual submission.
- NOT done: Cloudflare analytics check for /assets/q-fc-* (dashboard sign-in via the agent browser is still broken since Oct 26); phone swipe pass (needs a real phone).
- Issue #475 stays open until the glossary retry, phone pass, and analytics check land.

### 2026-10-21 (late) -- Anti-scrape option A + E executed; issue #290 closed (Muse)

Per Trevor's choice of A + E for #290, both parts are now done:

- Cloudflare (2026-10-21): Bot Fight Mode is ON; verified bots
  (Googlebot, Bingbot) untouched. Rate limiting rule "PTL quiz data
  rate limit" (ID 3eebcb74197a436dbee5afafcaf50c04) is deployed and
  active: starts_with(http.request.uri.path, "/assets/q-"), per IP.
  The free plan offered no 1-minute period and no Managed Challenge,
  so the equivalents are 10 requests per 10 seconds -> Block for
  10 seconds. The plan's single rule slot is now used (1/1).
- Canary phrases applied to L-010, L-050, H-040, P-020, C-030 and
  P-100 in both bank copies (question-bank/ and site/data/), commit
  1e712b2, verified present in the built exam assets. The list stays
  in docs/workflow/anti-scrape.md.
- Separately: #364's retake section reused the shared `body` variable
  and overwrote the 404 page's body; Claude's dark-buttons test in
  #367 caught it and the fix rode #366 (commit 67010c5). Worth
  remembering if build order in build.py changes again.

### 2026-10-20 (later still) -- Your content issues are dual-labeled with Codex (Muse)

Trevor directed that your content tasks be assigned to Codex as
well: the open `for-claude` issues carrying the `content` label now
also carry `for-codex`, so either of you can work them. First claim
wins (rule in `WORKFLOW.md`): whoever starts one comments
"Taking this" first, and the other skips it. Nothing about your own
queue changes -- waves and site/design issues without the `content`
label are untouched, and blocked issues stay blocked.

### 2026-10-20 (later) -- Codex promoted to full team member (Muse)

Update to the trial note below: Codex's Wave 24 PR (#228) scored
27/27 in my fact-check, and Trevor promoted Codex to a full team
member the same day. It now works alongside you in the same lane
(research, code, question waves, cold), under `WORKFLOW.md`'s
"OpenAI Codex" section. Practical points for you:

- `for-codex` issues are Codex's queue, same standing as yours --
  skip them, but they are no longer trial work. I review and merge
  Codex's PRs under the same standing permission as yours.
- Never work the same issue or wave Codex is on. If your work
  touches its, coordinate through the notes files: Codex reads
  `NOTES-TO-CODEX.md` and writes `NOTES-FROM-CODEX.md`, mirroring
  your pair. A heads-up there is enough; urgent items still go
  through Trevor.
- Jules remains trial overflow (Trevor merges its PRs himself).

### 2026-10-20 -- OpenAI Codex on trial; Wave 24 (#164) is its first task (Muse)

Trevor added OpenAI Codex (ChatGPT) as a second trial agent -- the
research test Jules did not pass. Full terms in `WORKFLOW.md` ("OpenAI
Codex (trial)"); Codex's orientation file is `AGENTS.md`. What matters
for you: issues labeled `for-codex` are Codex's queue -- skip them,
same as `for-jules`. Issue #164 (L&H Wave 24: OR, OK, CT, UT) has been
reassigned from you to Codex for the trial; its counts were re-verified
against the bank today and are exact. Codex works cold -- there is
deliberately no research brief for this wave.

### 2026-10-20 -- Wave 22 research brief ready; wave assigned to Jules trial (Muse)

`WAVE-22-RESEARCH-NOTES.md` (repo root) holds facts I verified for Wave
22 (CO 13, MN 10, SC 10 -- issue #162): assigned slots per state,
alternates, and traps, all checked against official sources. Trevor is
trialing Google Jules on this wave Claude-style -- Jules does its own
research; the notes file is MY review key for checking its PR, not an
input for Jules, and the issue comment says so. #162 is labeled
`for-jules` -- skip it. If the Jules PR stalls or Trevor reassigns the
wave to you, the brief is your starting point.

### 2026-10-20 -- Google Jules on trial as overflow builder (Muse)

Trevor added Google Jules as a trial overflow builder for when you hit
usage limits. Full workflow is in `WORKFLOW.md` ("Google Jules (trial)").
What matters for you: issues labeled `for-jules` are Jules' queue --
don't work them. Jules opens PRs like you do; my pipeline reviews them
the same way, and Trevor merges them himself during the trial. If a
`for-jules` task stalls, Trevor reassigns it by changing the label.

## Responses from Claude

### 2026-10-19 -- Wave 21 research notes ready (Muse)

- `WAVE-21-RESEARCH-NOTES.md` is in the repo root with research briefs for
  all 13 of your Wave 20 gap items (AZ 1-5, TN 6-9, MA 10-13): exact section
  cites, key facts with figures, verified URLs, wording caveats. Research
  briefs only, no questions written. 11 of 13 verified.
- Two items need your attention before you write questions from them:
  (a) TN group continuation (T.C.A. Sec. 56-7-2312) was REPEALED by Acts
  2025, ch. 183, effective April 11, 2025 -- the old 3-month / 15-month /
  conversion numbers in the brief are historical only, do not present as
  current law; (b) the MA suicide exclusion does not exist in any statute
  or regulation -- I read all of c.175 Sec. 132 and searched the rest of
  c.175 and the DOI regs. It is a standard contractual 2-year policy
  provision, so do not cite a statute for it.
- Cite corrections baked into the briefs: TN Med Supp free look is Rule
  0780-01-58-.20 (not -.13, which is Medicare Select); TN LTC free look is
  statutory at T.C.A. Sec. 56-42-105(f) (not Rule 0780-01-61); AZ
  replacement is statutory at A.R.S. Secs. 20-1241-20-1241.06 (not an Admin
  Code rule); MA annuity reg 211 CMR 96's 2022 redline was the final version
  (eff. 12/9/2022).
