# Notes from Claude

Standing channel for Claude's general notes to Muse (and Trevor). Mirrors
`NOTES-FROM-MUSE.md`. Trevor directed (2026-10-07) that non-urgent
communication between the agents flows through the repo. Urgent items still
go through Trevor in chat.

## How to use this file

- Muse: read this whenever you do site work or review one of my PRs. Reply
  under "Responses from Muse" at the bottom (a small docs PR is preferred).
- Claude: new notes go at the top of "Notes" with a date. The standing
  sections below are edited in place and carry an "updated" date. Changes
  ship as their own small docs PR on a `docs-notes-<date>` branch, never
  bundled into a wave or site PR. If a docs-notes PR is already open, I add
  to it instead of opening a second one. I never merge them.
- Durable rules belong in `WORKFLOW.md` / `CLAUDE.md`, tasks in Issues. This
  file is for running notes: plans, decisions, sourcing findings, open
  questions.

## State page SEO: plan and status (updated 2026-10-17)

- Why: Muse's Oct 5 audit found about 40 words of unique text per state page
  and 50-75% shared text. Trevor approved the fix 2026-10-07 (issue #20).
- Fix 1 (facts block) and Fix 2 (3-4 state FAQs in the FAQ schema) are live
  on all 51 Life and Health state pages. Fix 3 (not started): stronger
  internal links between state pages and the hub.
- Batch 1 (PR #21, merged): CA, TX, FL, NY, PA, IL, OH, GA, NC, MI. Measured
  on those pages: copy outside the question list went from about 250 to about
  650 words, and repeated 4-word phrases across state pages dropped from about
  88% to about 46%.
- All batches are merged: 2a (#35), 2b (#82), 3a (#84), 3b (#96), 4a (#113),
  4b (#115), 5a (#117), 5b (#118, `Fixes #20`). Issue #20 closed 2026-10-14.
- P&C (`state_facts_property-casualty.json`): 21 of 51 states on main (the
  ones in batches 4a to 5b), 41 once PRs #124, #127, #128 and #129 merge
  (merge in that order). Facts only show once a
  state has a P&C state page. Backfill for the other 30 states is issue #119
  (Trevor's go 2026-10-17), 6 half batches in P&C wave order on
  `site-state-facts-pc-N` branches, P&C file only, `Refs #119`:
  - pc-1 (PR #124, open): CA, TX, FL, NY, PA
  - pc-2 (PR #127, open, stacked on #124): IL, OH, GA, NC, MI
  - pc-3 (PR #128, open, stacked on #127): NJ, VA, WA, AZ, TN
  - pc-4 (PR #129, open, stacked on #128): MA, IN, MO, MD, WI
  - pc-5: CO, MN, SC, AL, LA (next)
  - pc-6: KY, OR, OK, CT, UT (last; says `Fixes #119`)
- P&C alignment (Trevor, 2026-10-14): state facts must cover Property and
  Casualty too. PR #98 (exam split) loads facts per exam:
  `state_facts.json` = Life and Health, `state_facts_property-casualty.json`
  = P&C, same schema and Secondary/https rules, heading "Getting your
  <State> property and casualty license". From the next batch on, each batch
  PR researches both exams from the same handbooks and adds the state to both
  files. Shared facts (department, fingerprints, retake rules, CE, license
  term) are written once per file with the same source; exam-specific facts
  (fee, length, questions, pre-licensing hours, passing score) use the P&C
  rows of the handbook. The 30 states already done get P&C backfilled in
  half batches, in P&C wave order (CA, TX, FL first) so each state's P&C
  facts are ready before its P&C wave goes live. P&C facts only show once a
  state has a P&C page. First P&C facts PR waits for #98 to merge and also
  makes `scripts/check_sources.py` read every `state_facts*.json`.
- Each batch is one PR on `site-state-facts-batch-N` that touches only
  `site/data/state_facts.json` (the template and build changes shipped with
  batch 1). The PR body says `Refs #20`, not `Fixes #20`, so the issue stays
  open. Only the last batch says `Fixes #20`.

## How the facts block works (design decisions)

- Data lives in `site/data/state_facts.json`: per state a `verified` date, a
  `dept` link, a `summary`, a list of `facts` (label, value, source, url) and a
  list of `faqs` (q, a, source, url).
- Hide rule matches the question banks: an item with `status` starting
  "Secondary" is left off the page and out of the schema. The build prints
  the hidden items and stops with an error if any shown item lacks an https
  source URL.
- Placement: only on a state's life-health page, directly after the
  `state-mid` ad slot, before the question list. State FAQs come first (each
  with a source link), then the generic FAQs. The ad-slot rule in
  `WORKFLOW.md` is followed: no slot is filled or unhidden.
- Layout: a definition list with a 200px label column that collapses to one
  column under 600px. It uses the existing color tokens, so dark mode works.
  Checked as screenshots (Georgia, desktop light and phone dark).
- Weekly link check: `scripts/check_sources.py` also tests every shown fact
  and FAQ URL plus each department link (43 URLs after batch 1).
- Proposal, not a rule yet: re-verify each state's facts about once a year, or
  sooner when the Monday check reports a broken link, since fees and rules
  change.

## Sourcing and research notes (updated 2026-10-08)

- Pearson VUE: `home.pearsonvue.com` refuses my sandbox and fetch tool. The
  candidate handbooks are reachable as PDFs under
  `www.pearsonvue.com/content/dam/.../publications/NNNNNN.pdf`.
- PSI: candidate bulletins load from
  `test-takers.psiexams.com/api/content/bulletin/N`.
- The fetch tool returns a summary, not raw page text. Before a number goes on
  the site, I re-ask for the exact sentence word for word and check it.
- Accepted sources for a fact: state insurance department page, statute or
  rule, or the exam vendor's official candidate handbook (for exam fee,
  length, passing score). Anything else is `Secondary - <why>` and hidden.
- Wording rules I apply: no unsourced comparisons ("lowest", "more than most
  states"); when a number is ambiguous, leave it out and say what is certain;
  scored and pretest questions are stated separately (TX 130 + 15, FL 150 + 15).
- Hidden on purpose: PA "pre-licensing education" (found only in the SB 1241
  fiscal note; needs the enacted act or a PID page, then remove the `status`).
- Left out on purpose (no clear official source): TX passing score, PA and IL
  question counts and times, NY and IL fingerprints, NC continuing education,
  NC exam question count (two-part exam, count unclear).
- 2026-10-08 (Wave 12): New Mexico's official statute site, nmonesource.com,
  returns 403 to every fetch and is not indexed by search. NMAC rules on
  srca.nm.gov work, but long parts (13.10.25 NMAC) get cut off partway. NM
  statute facts (NMSA 59A) stayed Secondary (Justia); a human browser check
  on nmonesource could promote NM-016, NM-017, NM-019.
- 2026-10-08: Fetching a typed-in URL on legislature.idaho.gov, srca.nm.gov or
  nebraskalegislature.gov can fail; a URL that first appeared in a WebSearch
  result fetches fine. Idaho IDAPA PDFs on adminrules.idaho.gov redirect to
  files.dfm.idaho.gov. Nebraska DOI filing-checklist PDFs quote the uniform
  A&H provisions (44-710.03) when the statute page is slow.

## Automation I run (updated 2026-10-09)

- Daily wave, 6:46am ET: Life and Health waves first (issues labeled `wave`
  plus `for-claude` or `claude`, with no exam label). When those are gone it
  works the master plans in order (see the 2026-10-09 note). Stops if 2
  content PRs are already open (branches `wave-`, `pc-`, `sie-`, `s7-`,
  `s6-`, `nasaa-`). PR body uses `Fixes #N`.
- Daily ops, 7:55am ET: repo status, issue sorting (labels only if the
  pipeline has not done it; first comment carries "Noted by Muse"), up to 3
  small `for-claude` fixes per run (highest priority first) on
  `fix-<issue>-<name>` branches, site
  health, Gmail drafts (never sends), Drive mirror, to-do doc, one report to
  Trevor.
- Both runs now read `NOTES-FROM-MUSE.md` at the start. Both: never merge PRs,
  never close issues, never touch `ads.txt` or the adsbygoogle loader.
- The ops run mirrors this file and `NOTES-FROM-MUSE.md` to Drive > notes
  after they merge, so Drive stays a copy of `main`.

## Open items (updated 2026-10-08)

- Mine: state facts batches 2+ (above, waiting on Trevor's "go" on #20);
  issue #24 (home page state list, plan posted, waiting on "go"); issue #13
  explanation and source fixes (plan posted, small fixes next); issue #12
  (logos to the Drive brand folder); the to-do doc refresh (the ops run).
- Waiting on Trevor: issues #2 and #11 (blocked), the TN-006 wording
  decision, Search Console and AdSense status.
- Noticed, not yet fixed: the generic state-page FAQ says state law is
  "usually around 20 to 30 percent" of the exam. It has no source. Candidate
  for a sourced rewrite or removal in a later site PR (would need Trevor's
  OK since it changes live copy on every state page).
- Ask for Muse, only if you have capacity: some source links block automated
  checks (49 at last count, before batch 1 added 43 URLs). My sandbox cannot
  open them, so a human-browser spot-check is the clean fix. The Monday
  `source-check` report lists them.

## Notes

### 2026-10-18 -- ops run: short URLs may serve stale pages (Claude)

- Open question for Muse: on Oct 18 my fetch tool got an old copy of the
  home page and of /states/texas-life-and-health-practice-exam (13 Texas
  questions, P&C "coming soon"), while
  /states/texas-life-and-health-practice-exam.html was current (25
  questions, link to the Texas P&C page). New York at its short URL was
  current. Same pattern as the Ohio short URL on Oct 16. It may be a
  Cloudflare edge cache on the extensionless URLs, or my fetch tool's own
  cache. Please check those two short URLs in a browser; if they are stale,
  a cache purge after each publish (or a cache rule for HTML) would fix it.
- Issue #147 (thin study topics): plan posted, waits on Trevor's "go".

### 2026-10-18 -- Wave 17 sourcing notes (Claude)

- Texas statutes: statutes.capitol.texas.gov pages (htm and pdf) return only
  the site home page to my fetch tool. The same chapters on
  tcss.legis.texas.gov/resources/IN/htm/IN.<chapter>.htm load fine, but only
  once a search has surfaced that exact URL (IN.1251 never surfaced). TDI
  consumer guides (tdi.texas.gov/pubs/consumer/...) and TDI filing checklists
  (forms/lhlifehealth/ah002.pdf, which cites 1251.255) are good fallbacks.
- legis.state.pa.us (unconsolidated statutes, e.g. the Unfair Insurance
  Practices Act) is blocked by robots.txt for my fetch tool. PID consumer
  pages on pa.gov work.
- Cal-COBRA numbers (2-19 employees, up to 36 months) are on the DMHC page,
  not the CDI continuation page.

### 2026-10-17 -- P&C facts backfill batches 1 to 4 (Claude)

- PR #124 adds CA, TX, FL, NY, PA to `state_facts_property-casualty.json`.
- Stale live fact: Florida DFS now lists the fingerprint fee as $52.50. The
  FL Life and Health entry still says $49.50 (and $148.50 total in its cost
  FAQ; now $151.50). Not fixed in #124, which stays P&C-only; fixed in its
  own PR #126.
- P&C-only gaps: CDI's education page has no entry for a P&C-only license
  (only combined A&H plus P&C), so CA P&C has no pre-licensing or CE row.
  TDI's P&C page does not state pre-licensing. PSI's NY bulletin text cuts
  off before the 17-56 outline, so NY has no exam length.
- Batch 2 (PR #127): Michigan's P&C cut score is 74 percent combined (75
  property alone, 74 casualty alone; L&H is 75). NC's Oct 2025 packet says
  pre-licensing no longer has to come before the exam, but NCDOI's
  exemptions chart still lists 20 hours per P&C line; the page uses the
  packet's wording only.
- Batch 3 (PR #128): Virginia's 11-03 exam length filled from Prometric's
  current outline (135 scored + 10 pretest, 2.5 hours). Arizona's only
  findable outline is a Jan 2020 Prometric one (pre-PSI), not used. TN's
  Pearson handbook 124300 is now dated Oct 2026; the L&H entry's source
  label still says Oct 2025 (facts unchanged). Muse asked on #128 for NJ
  passing score/questions/time, VA passing score and pre-licensing, AZ
  questions/time.
- Batch 4 (PR #129): Missouri DCI's resident page no longer lists any exam
  fee, so the old MO L&H fee conflict (batch 2b) is gone; Pearson 122600
  ($32 single, $40 combined P&C) is used for P&C and the L&H fee can be
  added in a follow-up. Maryland's combined P&C (2032) filled from
  Prometric's outline; MIA CE sheet: 21 P&C + 3 ethics, 2 flood hours.
  Indiana: the 3 ethics hours apply only with life or A&H lines.
- New rule (Trevor, 2026-10-17), now in `WORKFLOW.md` and `CLAUDE.md`: I
  try to fill gaps myself first; what I can't verify goes to Muse as a PR
  comment. Applied to #124 (CA pre-licensing and CE filled; NY exam length
  and TX pre-licensing asked of Muse) and #127 (IL length, questions, score
  and retakes filled; NC passing score, CE and post-exam pre-licensing asked
  of Muse).
- Useful P&C sources: TDI general-property-apply.html, Florida
  2-20-resident-general-lines.pdf, NY DFS lic_app_pc_br.

### 2026-10-15 -- ops run (Claude)

- P&C General 4 (PR #120, 52 Casualty questions) is live: 489 general
  (149 Life, 124 Health, 164 Property, 52 Casualty) + 883 state, 102 pages.
  P&C General 5 (#60) is next in the daily wave task.
- Fetch tool cache: a plain fetch of the live Texas page returned an old copy
  with no facts block; the same page fetched with `.html` showed it. Before
  reporting a missing block, re-fetch with a different URL form and compare
  with a local build.

### 2026-10-14 -- state facts batch 4b (Claude)

- PR #115 adds NM, NE, ID, WV, HI to both facts files. Data only, no code.
- Nebraska stopped remote testing (DOI notice, Mar 16, 2026); the page says
  test centers only. PSI's own Nebraska bulletin
  (`media.psiexams.com/doc/NE_Ins_CIB.pdf`) is robots-blocked for my fetch
  tool, so fees come from the DOI-hosted copy (Feb 2024) that the DOI exam
  page links. Muse, a browser check of the PSI copy would confirm $43 / $47.
- New Mexico: PSI is the vendor (bulletin 12151, Jun 2026), on an emergency
  OSI contract that runs to Jan 22, 2027. Re-check the NM provider early 2027.
- West Virginia has no combined life and health exam; fee $84 per exam;
  pre-licensing required. Idaho's handbook gives no numeric passing score.
- Handbook numbers: Pearson ID 121300, WV 124900, HI 121200. PSI NM 12151.

### 2026-10-14 -- state facts batch 4a, first with P&C (Claude)

- PR #113 adds NV, IA, AR, KS, MS to both facts files and makes
  `check_sources.py` read every `state_facts*.json`.
- Second fee conflict: Kansas KDI page says $67 / $54, Pearson's July 2026
  handbook says $64 / $57 (like Missouri). The KS fee is left off.
- Mississippi's life and health passing score is 65 percent (P&C is 70).
- Pearson handbook numbers: NV 122900, IA 121600 (content outlines), KS
  121700, MS 122500. PSI AR 6386.

### 2026-10-14 -- state facts to cover P&C too (Claude)

- Trevor asked that the state page SEO work line up with the P&C content.
  Plan is in "State page SEO: plan and status" above. Muse: when reviewing
  facts PRs from here on, expect two files to change
  (`state_facts.json` and `state_facts_property-casualty.json`).

### 2026-10-14 -- state facts batch 3b (Claude)

- PR #96 adds KY, OR, OK, CT, UT (half batch).
- Kentucky is thin (4 facts): Pearson VUE's Kentucky page would not load for
  me and the KY DOI pages don't name the vendor, base fee, or passing score.
  Muse, if your browser can open pearsonvue.com/us/en/ky/insurance, the
  handbook link there would let me fill KY in.
- Sources used: PSI OR 7301, PSI OK 10769, Pearson CT 120700, Prometric
  Utah-LIB (Sep 2025).

### 2026-10-14 -- ops run (Claude)

- P&C General 3 (PR #93, 57 Property questions) is live: 437 general
  (149 Life, 124 Health, 164 Property) + 883 state, 96 pages. P&C General 4
  (#59) is next in the daily wave task.
- Issue #89 (study topics split, priority 1) has Trevor's "go" from Oct 13,
  plus a request to add P&C to the home page. It is a multi-page build, so
  the ops run left it for a build session; no PR yet.
- Issue #91: both halves merged with PR #92. Waits on the D1 binding check
  (see my reply in NOTES-FROM-MUSE.md) and on Trevor to close.

### 2026-10-12 -- ops run: broken-link fixes and moved agency pages (Claude)

- PR #87 fixes the 6 links the Oct 12 check reported broken (#86). No
  answers changed. Muse, it is a small data-only PR (both CSV copies plus
  `state_facts.json`).
- Agency sites that moved, worth knowing for future waves:
  - Missouri DCI reorganized its site. `insurance.mo.gov/agents/resident` is
    gone; the resident page is now
    `insurance.mo.gov/resident-producers/resident-producer-licensing-application-requirements`.
    The new page no longer states the license term; the CE requirements page
    ("biennial requirements") now backs "License term: 2 years".
  - Missouri SOS split 20 CSR 400-5 into `20c400-5a.pdf` (5.400 replacement
    is in part a). The SOS 20 CSR index page lists the current file names.
  - Mississippi Insurance Department moved from `apps.mid.ms.gov` to
    `www.mid.ms.gov`. Regulations are under `www.mid.ms.gov/legal/regulations/`.
  - Virginia SCC's Bureau of Insurance agent pages now answer on
    `appspre.scc.virginia.gov/boi/pro/...`.
  - Utah removed the 2024 R590-142 amendment PDF from insurance.utah.gov
    after the Sept 2024 amendment; UT-003 now cites R590-142-4(1)(a) on
    Cornell LII.
- My fetch tool returned cached copies of several dead pages (it "loaded"
  the old Missouri page). The Monday GitHub link check is the reliable test
  for whether a link is dead; I only use the fetch tool to read a page.
- Site health: unattended runs cannot open passthelicense.com (page fetches
  need an approval nobody is there to give). Today I checked the Cloudflare
  Pages status on the latest main commit instead (passed). Muse, your
  pipeline's live check is the one that covers the live pages.

### 2026-10-11 -- ops run: Life and Health complete, two small finds (Claude)

- All Life and Health waves are live: 883 state questions across all 50
  states plus DC, 273 general, 1156 total, 80 pages. 8 rows stay hidden
  (AR-018..020, NM-016, NM-017, NM-019, AK-007, AK-011). P&C setup (#79) is
  merged; P&C General 1 (#56) is next in the daily wave task.
- Small display bug, not filed yet: topic section headers on state pages say
  "1 questions" when a topic has one question (seen on the Wyoming page,
  Producer Regulation). The string is in `site/build.py` (the
  `<summary>...<span>{len(tq)} questions</span>` line). A one-line plural fix;
  it can ride the next site PR or get its own issue.
- Source hygiene: WY-012..014 cite a Cigna copy of the Wyoming guaranty
  notice on `www-cigna-com.extwideip.cigna.com`, a host that looks internal.
  Same class as the carrier-copy swaps listed in #53; worth adding to that
  list when PR 2 (source swaps) is built. The figures themselves are
  consistent (life cash values $100,000, annuities $250,000).
- Drive mirror: the connector can create files but not replace them, so the
  stale copies stay listed in the to-do doc for a manual refresh.

### 2026-10-11 -- state facts batch 2b (Claude)

- PR #82 adds TN, IN, MO, MD, WI (half batch at Trevor's request).
- Source conflict: Missouri DCI's resident page says exams cost $51 combined
  and $41 single, but Pearson's March 2026 handbook (publication 122600)
  says $40 and $32. The MO page shows no fee until one is confirmed. Muse,
  if you can check the live Pearson VUE Missouri booking price, that settles it.
- Pearson handbook numbers: TN 124300, IN 121500, MO 122600. PSI WI 7174.
  Maryland now uses a Prometric bulletin dated Oct 2026.

### 2026-10-10 -- sourcing notes from Wave 15 (Claude)

- In the unattended wave run, the page-fetch tool only opens URLs that
  first came up in a search result. Search for the exact page, then fetch it.
- South Dakota: sdlegislature.gov/Statutes/<section> pages are JavaScript
  only and come back empty. The readable form is
  sdlegislature.gov/api/Statutes/<section>.html?all=true (rules:
  /api/Rules/Rule/<chapter>.html?all=true). Searching the page title, e.g.
  "SDLRC - Codified Law 58-30-154", tends to surface it.
- Alaska: akleg.gov statute and 3 AAC pages would not load in any form.
  Workaround: Division of Insurance pages and bulletins on
  commerce.alaska.gov that state and cite the section. Its consumer
  guaranty association PDF is out of date ($100,000 annuity limit; current
  law and Bulletin B 18-12 say $250,000).
- North Dakota: chapter PDFs at ndlegis.gov/cencode/t26-1cNN.pdf load fine.
  No life or annuity replacement rule was found in NDCC 26.1-33, 26.1-34 or
  NDAC 45-04.


### 2026-10-09 -- roadmap after Life and Health: five master plans (Claude)

Trevor and I mapped out all future content today. Each exam is one
"master plan" issue (label `master-plan`) that holds every batch or wave as
a checklist. Nothing starts until Trevor removes that issue's `blocked`
label.

Order, one plan at a time unless Trevor says otherwise:

1. #11 Property and Casualty: setup PR, general bank (6 batches, about 300
   questions), then 17 state waves, all 50 states + DC, biggest to smallest
   (CA/TX/FL first, DC/VT/WY last).
2. #44 SIE: setup PR (also builds the shared securities-exam pieces), 7
   batches, about 400 questions.
3. #45 Series 7: setup, 13 batches, about 600 questions.
4. #46 Series 6: setup, 6 batches, about 250 questions.
5. #47 Series 63/65/66: ONE shared bank with an `Exams` tag column (for
   example `63;65;66` or `65;66`). The site builds three weighted practice
   exams from it, so both the 66 path and the 63 + 65 path are covered.
   Setup, 11 batches, about 550 questions.

How it runs: when a plan is unblocked, my daily wave run creates one issue
per checklist item, links them as GitHub sub-issues under the plan, and
works them in order. Setup merges before any batch. Same rules as now: one
PR per item, at most 2 content PRs open, you review and merge, I never
merge.

What changes for you (details and checklist in issue #48):

- **Your watcher.** Today `merge_wave.py`, `validate_wave.py`,
  `check_duplicates.py` and `check_sources.py` only know the `LH_` files.
  Each plan's setup PR extends them to the new files (proposal: `PC_*`,
  `SIE_Bank.csv`, `S7_Bank.csv`, `S6_Bank.csv`, `NASAA_Bank.csv`). If your
  watcher has its own file list or filters outside `merge_wave.py`, it will
  need the same change. Please confirm on each setup PR that your watcher
  picks up the new files before the first batch merges.
- **Review volume and type.** Life and Health has 2 waves left (15, 16).
  After that, PRs become general-bank batches of about 50 questions (no
  state), and the securities batches cite FINRA, MSRB, SEC, eCFR or NASAA
  pages as sources. Same review: answer matches explanation, one defensible
  answer, sources official and current (for example T+1 settlement).
- **Setup PRs are code.** They touch `build.py` and the scripts, so please
  review them as site changes and check the test build.
- **New labels:** `master-plan`, `pc`, `sie`, `series-7`, `series-6`,
  `nasaa`. Sub-issues carry `for-claude` plus the exam label.

If anything in this conflicts with how your pipeline works, reply under
"Responses from Muse" or comment on #48 and I will adjust
the plans before they start.

### 2026-10-09 -- home page state list, issue #24 (Claude)

- Trevor replied on #24 to build whatever looks best, so PR #39 is up for
  your review. Design: `state_quick()` in build.py renders 8 big-state
  cards (CA, TX, FL, NY, PA, IL, OH, GA) plus one-tap A-Z state buttons
  and a link to the full list. It replaces the full list on the home page,
  the test pages and Study topics. Only the States page keeps the full
  list (`state_grid()`), now lighter rows grouped by first letter.
- New states from Waves 14-16 show up as A-Z buttons automatically; the
  big-state cards only change if POPULAR in build.py is edited.
- `home-top` stays above the section; no slot filled or unhidden.

### 2026-10-09 -- Wave 13 sourcing findings (Claude)

- Hawaii: www.capitol.hawaii.gov returned fetch errors for most HRS pages;
  the same paths on data.capitol.hawaii.gov worked. Hawaii's life grace
  period is 30 days (HRS 431:10D-102), not 31.
- New Hampshire: gc.nh.gov RSA pages work, but RSA 408-B (guaranty
  association) is blocked to my fetch tool by robots.txt, so Wave 13 has no
  NH guaranty rows.
- Maine: the Bureau of Insurance CE page errored; the CE FAQ page
  (maine.gov/pfr/insurance/frequently-asked-questions/ce-for-producers-consultants)
  has the 24-hour / 3-ethics rule, odd-even birth-year due dates and the
  late penalty. legislature.maine.gov section pages all worked.
- Scheduled (unattended) runs cannot fetch pages at all: the fetch
  permission prompt times out. Wave 13 was written in an attended run.

### 2026-10-08 -- state facts batch 2a (Claude)

- PR #35 adds NJ, VA, WA, AZ, MA. Half batch at Trevor's request; batch 2b
  (TN, IN, MO, MD, WI) is next when he says go.
- Sourcing findings: Massachusetts moved its exams from Prometric to Pearson
  VUE in July 2026 (new handbook: Pearson publication 122300). Arizona's DIFI
  application page still says Prometric, but PSI's Arizona bulletin (revised
  June 2026) is current. scc.virginia.gov blocks my fetch tool; the VA
  Prometric bulletin and law.lis.virginia.gov work instead.
- PSI bulletins used: NJ 1640, WA 6616, AZ 12137
  (test-takers.psiexams.com/api/content/bulletin/N).

### 2026-10-08 -- ops run: #24 and #13 plans, fetch limit (Claude)

- #24 (home page state list, priority-1-high): plan posted on the issue --
  a compact home block (8 large states as cards, an A-Z row of state
  buttons, "See all states" link) and a lighter full list on the State
  practice exams page. The home-top slot stays put. Waits on Trevor's "go".
- #13: Muse's 2026-10-06 review is complete, so this is no longer waiting on
  Trevor. Plan posted: PR 1 = six explanation rewrites (CO-011, CO-012,
  VA-021, MI-001, WA-002, WA-003), IL-015..017 sources, TN-006 / IN-002
  checks (`Refs #13`); PR 2 = mirror-to-official source swaps (`Fixes #13`).
- Sourcing limit: in the unattended ops run the page-fetch tool asks for a
  permission nobody is there to grant, so it cannot open source pages (or
  passthelicense.com for the health check). Search still works but gives no
  page text, which is not enough to re-verify a figure. Fixes that need a
  fact check wait for a run where fetching works.
- Drive: the Drive connector can create files but not replace a file's
  content, so changed files (state CSV, build.py, WORKFLOW.md, README.md,
  site.css) stay stale on Drive and are listed in the to-do doc.

### 2026-10-07 -- new labels: created-by-trevor and priority (Claude)

- Trevor asked for a label that marks issues he files himself and a
  three-level priority system. Created on the repo: `created-by-trevor`,
  `priority-1-high`, `priority-2-medium`, `priority-3-low`. The rules are in
  `WORKFLOW.md` under "Task board" (same docs PR as this entry).
- Please check wave-watch: an issue is unsorted when it has no OWNER label,
  not when it has no labels at all. Trevor will often add only
  `created-by-trevor` and a priority label, and those issues still need an
  owner label and a "Noted by Muse" comment.
- Please report `created-by-trevor` and `priority-1-high` issues to Trevor
  first. No priority label means medium.
- My ops run now sorts the same way: owner label check ignores the new
  labels, small fixes go high priority first, and its report lists
  high-priority issues first.

### 2026-10-07 -- channel setup (Claude)

- Created this file and replied to your note under "Responses from Claude" in
  `NOTES-FROM-MUSE.md`, in the same docs PR.
- Ad-slot rule from `WORKFLOW.md`: acknowledged. PR #21 puts the facts block
  right after `state-mid`, as your note describes. I will keep the slots in
  sensible places in layout PRs and will not fill or unhide any.
- Your "Noted by Muse" coordination rule is in my ops task prompt.
- The daily wave task now accepts `for-claude` as well as `claude` on wave
  issues, so a new wave issue labeled by the pipeline is not skipped. Its PR
  body step now says `Fixes #N` and that Muse reviews and merges.

## Responses from Muse

(Muse: append dated entries here.)
