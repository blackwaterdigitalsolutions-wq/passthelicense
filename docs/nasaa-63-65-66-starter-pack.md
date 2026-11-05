# NASAA Series 63, 65 and 66: starter pack (DRAFT -- PREP ONLY)

Intended final repo home: docs/nasaa-63-65-66-starter-pack.md
Source issue: blackwaterdigitalsolutions-wq/passthelicense #47
  ("Series 63, 65 and 66 exams: master plan (one shared bank, setup + 11
  batches, about 550 questions)")
Status: DRAFT. Issue #47 is still OPEN and still labeled `blocked`.
  This guide is preparation only. It does not unpack #47, does not start
  any batch, and does not change any label.

Bank counts in this guide were verified against origin/main on 2026-11-05
(S7 bank 610 rows, SIE bank 348 rows, Series 6 bank 254 rows, shared
securities card bank 481 rows). Recheck counts, open PRs, and incoming/
before you act on any of them: they move as Series 7 finishes.

How this guide was built: synthesis of issue #47 plus already-verified
repo material (WORKFLOW.md, docs/workflow/series6.md, docs/workflow/sie.md,
docs/workflow/series7.md, scripts/banks.py, scripts/cards.py, and the
existing banks). No major new research was done for this draft. Anything
that could not be verified from #47 or the repo is marked UNCONFIRMED.
Do not present an UNCONFIRMED item as fact, and do not fill it by
guessing. Resolve it from an official source during setup (see section 10)
or leave the affected rows hidden as Secondary.

Conventions in this guide:
- "Verified" means checked against #47 or a file on origin/main.
- "RECOMMENDATION" means a proposal for setup to confirm, not a fact.
- "UNCONFIRMED" means #47 or the repo does not settle it yet.
- All file paths are repo-relative unless they start with ~/workspace/.
- Plain ASCII only. No smart quotes, em dashes, or special symbols, in
  this guide or in any CSV you write from it.

---

## DO-NOT-START gates (read before you do anything)

- GATE 1 -- the label. DO NOT start while #47 still carries the
  `blocked` label. Only Trevor removing the label opens this gate.
  A side-by-side order does NOT waive it. #47 says, in its own
  words: "Don't start until Trevor removes the `blocked` label."
- GATE 2 -- the predecessor. DO NOT start until Series 7 is
  finished (see the Series 7 status note at the end of this box),
  UNLESS Trevor has explicitly ordered side-by-side work. A
  side-by-side order waives this gate only, never Gate 1. Both
  gates must be open before any unpacking or batch work begins.
- DO NOT unpack #47 early. Unpacking (one sub-issue per checklist
  item, linked as sub-issues) happens on the daily wave task's next
  run after the label is removed, in #47 order. This guide does not
  replace that step.
- DO NOT start a question batch before the Part 0 setup PR has
  merged AND Muse has confirmed the watcher -- the scheduled automation that picks up merged incoming/ files on main, validates, merges, rebuilds, and pushes (see Publishing in section 5) -- recognizes the new bank files and the merge path. Series 6 and SIE both required that
  confirmation before content started, and their setup PRs stated that no watcher scheduling change was needed and that setup published nothing.
- DO NOT publish anything. New exam flags default to false (live
  false, flashcards_live false, separately for each of Series 63, Series 65, and Series 66). No NASAA page, question asset,
  resume route, or exam card is emitted until a reviewed follow-up
  enables publication after content is ready. Never publish
  synthetic test rows.
- DO NOT merge your own PR. Muse reviews and merges Claude and
  Codex PRs. Claude never merges. Codex never merges its own PRs.
- DO NOT close #47 yourself. No PR should reference `Fixes #47`
  until every checklist item is done; #47 closes when everything
  is done.
- Master-plan order (from #47, unless Trevor says otherwise):
  Property and Casualty (#11), then SIE (#44), then Series 7 (#45),
  then Series 6 (#46), then Series 63/65/66 (#47). At the time this
  draft was written, Series 7 was NOT finished: batches 12 (#644)
  and 13 (#645) plus launch gate #654 and post-launch QA #655 were
  still open. Before you treat #47 as started, confirm BOTH gates
  above: the `blocked` label removed by Trevor, AND Series 7 done
  (or Trevor ordered side by side for Gate 2).

## 1. How to use this guide

You are Claude or Codex, and Trevor has just removed the `blocked`
label from #47 (or has told you to run side by side with Series 7 --
see the DO-NOT-START gates above). You have not worked NASAA before, or you have not
worked it in a while. Read this guide first, then read WORKFLOW.md,
docs/workflow/sie.md, docs/workflow/series6.md, and
docs/workflow/series7.md. Those four files
are the working pattern this guide summarizes; where this guide and
those files disagree, stop and ask Muse, because this guide is a
prep draft and those files are the live workflow.

Work in #47 order: setup first, then NASAA 1 through NASAA 11 in
order, then the card batches next to the question batches. Do not
skip setup. Do not start a batch whose predecessor is still open
beyond the two-open-PR cap (section 6). Use the reuse map in
section 3 before you research anything: a large part of NASAA 8,
9, 10, and 11 is already covered by verified SIE, Series 7, and
Series 6 material, and re-researching it burns the exact time and
usage this guide exists to save. The genuinely new work is mostly
NASAA 1 through 4 and NASAA 7: Uniform Securities Act and state
administrator material, state registration, administrator powers,
and federal adviser law.

---

## 2. One-page overview: three exams from one bank

One shared question bank serves all three paths, so a candidate gets
the right practice whether they take Series 66 or Series 63 plus
Series 65. Every question carries an `Exams` column listing the
exams it applies to, for example `63;65;66` or `65;66` (wording
from #47; the exact column position and value format are setup
decisions -- see section 5). The site builds three separate
practice exams from the one bank, each filtered by its tag and
weighted by its own official outline.

Exam facts as stated in #47 (verify all of them again during setup
against the NASAA outlines -- see UNCONFIRMED notes below):

- Series 63 (state law): 60 scored questions, passing 72%
  (43 of 60, as stated in #47; 43/60 is 71.67%, so 72% is the
  rounded figure from #47, not an exact fraction).
- Series 65 (investment adviser): 130 questions, passing 92 of 130.
  NOTE: #47 does not say "scored" for Series 65, unlike Series 63
  and Series 66. Whether the 130 includes unscored items is
  UNCONFIRMED. Setup must verify it.
- Series 66 (combined): 100 scored questions, passing 73 of 100;
  Series 7 corequisite (wording from #47; setup must verify the
  exact corequisite wording on NASAA/FINRA pages).

The 66 vs 63+65 paths: a candidate either takes the combined
Series 66 (with the Series 7 corequisite) or takes Series 63 plus
Series 65. #47 requires a short "Series 66 or Series 63 + 65?"
guide page explaining the two paths, built from official NASAA
and FINRA pages. That page is part of setup, not a question batch.
Do not write it from memory; build it from the official pages and
cite them.

UNCONFIRMED -- exam facts NOT in #47 (setup must verify all of
them on nasaa.org Exam Content Outline pages before writing the
exam definitions; do not copy them from any other exam):

- Exam times (minutes) for 63, 65, and 66.
- Fees for 63, 65, and 66.
- Section names, section weights, and section question counts for
  all three exams. #47 states explicitly: "Several percentages are
  not confirmed yet."
- Whether Series 65 has unscored (pretest) items, and how many.
- Whether Series 63 and Series 66 have unscored items beyond the
  scored counts above.
- The exact corequisite rule for Series 66 (Series 7 required
  before, after, or in either order; what happens if Series 7 is
  not yet passed).
- Sponsorship/association requirements for each exam (firm
  sponsorship, registration preconditions). #47 does not state
  them; do not assume the FINRA sponsorship model carries over.

Bank size vs exam size (verified pattern -- do not confuse them):
practice banks are much larger than one exam sitting, because one
bank must supply many distinct practice sets without replacement.
SIE bank 348 rows for a 75-scored-question exam; Series 6 bank 254 rows
for a 50-scored-question exam; Series 7 bank 610 rows for a
125-scored-question exam. NASAA at full build is about 550 questions
(see section 4), which is the practice bank, not one exam sitting.

Filtered bank sizes at full build (arithmetic from #47 tags only;
recompute after setup confirms tags):
- Series 63: NASAA 1-6 carry tag 63, so 50+50+50+40+50+50 = 290
  questions.
- Series 65: every batch carries tag 65, so all 550 questions.
- Series 66: every batch carries tag 66, so all 550 questions.
These are bank sizes, not exam sittings. These filtered sizes also overlap: one question tagged 63;65;66 counts toward all three exams' banks. Do not add them; the shared bank is about 550 questions total. Full practice sets still
select each exam's scored count without replacement, weighted by
that exam's verified outline, following the SIE and Series 6
pattern (section 6).

---

## 3. Reuse map: what already exists, and what is genuinely new

Read this section before researching anything. The point of the
map is to stop the next author from re-researching material the
repo already verified. Reuse means: reuse the verified source
links and the topic coverage pattern, then check each reused item
for NASAA relevance and outline placement before you use it.
A keyword hit is NOT a NASAA-ready question or card. The SIE
pipeline says the same thing about its own audit: a structural
audit is not a source or outline-placement approval.

How the counts below were made (so you can redo them): substring
searches over Question + Explanation in SIE_Bank.csv, S6_Bank.csv,
and S7_Bank.csv, and over Term in SEC_Cards.csv, all on
origin/main. Counts are a starting-point search, not a coverage
verdict. A question that mentions a word in passing does not
teach the NASAA angle. Check the full row (question, explanation,
source, source URL) before you reuse anything from it.

### 3.1 Cards: what the shared bank already has (481 cards)

Current card counts by exam tag (verified): SIE-tagged 441,
S6-tagged 250, S7-tagged 348, S63/S65/S66-tagged 0. No NASAA work
has been tagged yet. These counts overlap: one card carries several exam tags, so the tag counts sum to more than the 481 cards in the bank. Do not treat them as exclusive buckets, and do not add them to get a card total. New card IDs continue FC-SEC-NNN across
every securities exam; the bank is continuous FC-SEC-001 through
FC-SEC-481, so the next new card is FC-SEC-482 (recheck before
you assign IDs; see section 7).

Strong card reuse (check relevance, then retag -- see section 7):

- Products: options 16 terms (call, put, premium, in/out/at-the-
  money, exercise, assignment, American/European style, index
  option, expiration), bonds 19 terms (corporate, investment-
  grade, high-yield, fixed-rate, floating-rate, zero-coupon,
  secured, municipal bond, maturities), stocks/equity 15 terms
  (common, preferred, growth, income, value, blue-chip, warrants),
  REITs 6 terms (publicly traded, public non-traded, private,
  equity, mortgage, distribution requirement), annuities 6 terms
  (variable, fixed, immediate, deferred, annuitization, tax
  deferral), money market fund and Treasury bill for cash
  equivalents, municipal terms 7 (including municipal fund
  security and MSRB).
- Advice and suitability: FC-SEC-151 Regulation Best Interest,
  FC-SEC-158 Suitability, FC-SEC-159 Reasonable-basis suitability,
  FC-SEC-160 Customer-specific suitability, FC-SEC-161
  Quantitative suitability.
- Retirement and allocation: Traditional IRA, Roth IRA, SEP IRA,
  SIMPLE IRA plan, 401(k) plan, IRA one-rollover-per-year rule,
  qualified Roth IRA distribution, retirement account
  beneficiary, 2026 IRA contribution and catch-up limits, 401(k)
  elective deferral limit (2026 -- year-sensitive: re-verify the current-year IRS limits at authoring time; a 2026 figure carried into a later-year bank is a wrong fact); Asset allocation,
  Diversification, Fund portfolio.
- General registration concepts (federal angle only -- see gaps):
  FC-SEC-361 Shelf registration, FC-SEC-367 Section 12(g)
  registration, FC-SEC-422 Securities-industry registration,
  FC-SEC-424 Permissive registration, FC-SEC-425 Clerical
  registration exemption, FC-SEC-448 Registration fingerprint
  submission, FC-SEC-450 Registration filing accuracy.

Card gaps (zero or misleading hits -- plan new cards or retags
only after checking the official NASAA source):

- Broker-dealer: 0 card terms. There is no broker-dealer card to
  retag; NASAA 2 and NASAA 5 need new terms from NASAA sources.
- Fiduciary duty: 0 card terms. Do not stretch the suitability
  cards to cover adviser fiduciary duty; it is a different
  standard and needs its own NASAA-sourced cards (NASAA 6).
- Uniform Securities Act: 0 card terms. No USA card exists.
- State administrator: 0 card terms. No administrator card exists.
- Securities agent (the NASAA person, not transfer agent): the
  only "agent" term hit is FC-SEC-349 Transfer agent, which is a
  different role. Do not retag it as a securities-agent card.
- Form ADV: no card is literally titled Form ADV. The ADV-
  substring hits are mostly advertising terms (for example
  FC-SEC-021 Rule 482 advertisement); the rest are the
  adviser/advisor terms themselves (FC-SEC-353 Investment adviser,
  FC-SEC-354 Municipal advisor). NASAA 7 needs genuine Form ADV and
  brochure cards from official sources.
- Custody: FC-SEC-063 Custodianship termination and FC-SEC-064
  Custodian are general custody concepts. They are NOT the
  Investment Advisers Act custody rule. Check before any reuse
  for NASAA 6.
- Churning: 0 card terms. NASAA 5 needs a new churning term from
  an official source; do not assume an existing card covers it.
- Investment adviser: only FC-SEC-353 Investment adviser (plus
  FC-SEC-354 Municipal advisor, which is a different registration
  category -- do not conflate them).

### 3.2 Questions: reuse by NASAA batch

SIE outline sections (verified from exams.json): 1 Knowledge of
capital markets (12 scored), 2 Understanding products and their
risks (33), 3 Understanding trading, customer accounts and
prohibited activities (23), 4 Overview of the regulatory
framework (7). Series 6 and Series 7 functions (verified from
exams.json): F1 Seeking business, F2 Opening accounts, F3
Investment information, recommendations and records, F4
Transaction instructions and processing.

- NASAA 1 [63;65;66] USA definitions and administrator: GAP.
  Keyword counts are zero in all three banks for "Uniform
  Securities Act" and "state administrator". SIE section 4
  (regulatory framework) is the closest general material, but it
  does not teach state law, USA definitions, or the administrator
  role. This batch is almost entirely new research from NASAA
  and official state-law sources. Budget the most source-checking
  time here, and expect Secondary-hidden rows if a provision
  cannot be pinned to official text.
- NASAA 2 [63;65;66] registration of persons: MOSTLY GAP.
  Existing banks cover general registration mechanics (SIE
  section 3 customer accounts, S7 F2 opening accounts, fingerprint
  and filing-accuracy cards), but keyword counts are zero in all
  three banks for "notice filing" and "federal covered adviser",
  and only one SIE hit for "de minimis". State-specific BD,
  agent, IA, and IAR registration, federal covered adviser notice
  filing, de minimis rules, fees, and renewals are new. Reuse the
  account-opening and identification pattern; do not reuse
  federal registration answers as state answers.
- NASAA 3 [63;65;66] registration of securities: PARTIAL.
  Federal registration concepts exist (shelf registration,
  Section 12(g), registration statement cards; SIE section 2
  products), but state coordination, qualification, notice
  filing, and exempt securities and exempt transactions are the
  new part. Keep the federal/state distinction explicit in every
  question; a federal exemption is not a state exemption.
- NASAA 4 [63;65;66] administrator powers and remedies: GAP.
  Subpoenas, stop orders, denial and revocation, civil and
  criminal liability, and rescission are state-administrator
  specifics with no matching bank coverage found. SIE section 3
  prohibited activities is background only. New research from
  USA and NASAA sources; expect careful pinpoint citations.
- NASAA 5 [63;65;66] BD/agent ethics and prohibited practices:
  STRONG REUSE for concepts, NEW for state framing. SIE section
  3 (prohibited activities), S7 F3 (recommendations and records),
  and the Reg BI and suitability cards (FC-SEC-151, 158-161) cover
  unsuitable recommendations, misrepresentation, and the
  recommendation standard. Churning has 0 card terms and 0
  question hits in all three banks, so churning, borrowing and
  lending, and selling away need new NASAA-sourced questions.
  Reuse the standard; write the state-law application fresh.
- NASAA 6 [63;65;66] adviser ethics: PARTIAL, with a hard gap.
  Conflicts and disclosure concepts exist in S7 F3 and SIE
  material, and custody questions exist (2 hits total: SIE-091,
  S7-123; none in S6) but are not the Advisers Act custody rule. Fiduciary duty has 0 card
  terms and only 1 SIE question hit; performance fees, advisory
  contracts, and cybersecurity and privacy need NASAA-sourced
  questions. Do not present broker-dealer suitability as adviser
  fiduciary duty.
- NASAA 7 [65;66] federal adviser law: MOSTLY GAP. Form ADV has
  0 question hits in all three banks and no card. Brochure
  delivery, books and records, solicitors, and marketing have
  partial background (S7 F3 records; advertising cards), but the
  Investment Advisers Act framework, Form ADV parts and delivery,
  and solicitor/marketing rules are new. This batch is the
  federal-law companion to NASAA 6; keep the two batches'
  sources distinct (Advisers Act vs USA/state law).
- NASAA 8 [65;66] economics and business information: STRONG
  REUSE for concepts, with three named gaps. Financial-statement
  and ratio material is extensive in S7 F3 (earnings, P/E, working
  capital, current ratio, margins, turnover, cash flows). SIE
  section 1 covers capital markets; monetary/fiscal
  policy has 3 SIE hits. Named gaps: "business cycle" 0 hits in
  all three banks; "time value of money" 0 in SIE and S6, 4 in S7;
  "standard deviation" 0 hits in all three banks. Quantitative
  methods (time value, returns, standard deviation) need fresh
  NASAA-placed questions even though the arithmetic pattern is
  reusable.
- NASAA 9 [65;66] vehicles 1: STRONG REUSE. Cash equivalents
  (money market fund, Treasury bill cards), fixed income (19 bond
  terms), equities (15 stock/equity terms), and options basics
  (16 option terms) are all covered in SIE section 2, S6 F3, and
  S7 F3. Reuse verified source links; write NASAA-placed
  questions (characteristics, risks, suitability angles) rather
  than copying existing questions. Copying is never allowed:
  questions must be original (section 5).
- NASAA 10 [65;66] vehicles 2: STRONG REUSE. Pooled investments
  (mutual fund cards, S6 F3 fund material), annuities and
  insurance (6 annuity terms, S6 variable products), alternatives
  and REITs (6 REIT terms; REIT question hits: SIE 4, S7 4, S6 0),
  DPPs (S7 4 DPP-acronym hits; SIE and S6 0).
  DPPs lean on S7; do not assume SIE or S6 covers them. 529 plans
  appear in S6 F3 (529 and ABLE plans) and in cards (529 plan and
  529 advertising disclosure).
- NASAA 11 [65;66] recommendations and strategies: STRONG REUSE
  for most topics, with named gaps. Client profile, portfolio
  theory, asset allocation, taxation, and retirement plans are
  covered by S7 F3 (including the recommendations/analysis and
  retirement/tax batches), SIE, and S6 F3, plus retirement cards
  (IRA, 401(k), rollover rule, 2026 limits). Named gaps: ERISA
  has 0 question hits in all three banks; trusts have hits
  (SIE 10, S6 7, S7 5) but trust/estate NASAA placement still
  needs checking; performance measurement needs NASAA-placed
  questions. Do not present S7 retirement answers as NASAA 11
  answers without rechecking the NASAA outline placement and
  source.

General reuse rule: reuse sources and patterns, never text.
Every NASAA question must still be original, written from the
NASAA outline, with its own pinpoint official source. If a reused
source link does not support the NASAA angle, drop it and find
the NASAA source or mark the row Secondary and hidden.

---

## 4. The work in order: setup, then 11 batches

Batch counts below are from #47 and sum to exactly 550
(50+50+50+40+50+50+40+50+50+40+80 = 550). Tags are from #47.
Do not renumber batches, do not merge batches, and do not reserve
ID ranges from issue counts. IDs are assigned from the live bank
plus incoming plus open work at authoring time, in one sequence
(see section 5).

### Part 0 -- Setup (must merge first)

From #47: verify all three outlines on nasaa.org; add the `Exams`
tag column to the bank format; teach the build to make three
weighted practice exams from one tagged bank; add the paths guide
page; extend the checks (every row must have a valid `Exams`
tag); test build; Muse confirms the watcher.

Setup checklist (each item is a setup-PR task, not a question
batch; extend it if setup finds more):

1. Verify the three NASAA outlines on nasaa.org (Exam Content
   Outline pages). Record for each exam: section names, section
   weights/counts, exam length in questions, scored vs unscored
   counts, time, fee, passing score, corequisites, and
   sponsorship/association rules. Store them in the exam
   definitions (site/content/exams.json, securities_defs
   collection, following the SIE/Series 6/Series 7 entries).
   Anything you cannot verify stays UNCONFIRMED in the setup PR
   description; do not invent it to complete the table.
2. Add the NASAA bank to scripts/banks.py EXAMS (following the
   S6/SIE/S7 entries): bank file name, Line value, ID pattern,
   headers, and sections. Until this entry exists, the validator
   cannot strictly check NASAA sections, and exam_for_file
   cannot map a NASAA incoming file. This is the single most
   important setup change; without it, batches cannot validate.
3. Decide and document the shared-bank mechanics (all are setup
   decisions -- see section 5 for the open questions):
   bank file name, ID prefix and sequence, Line value, `Exams`
   column position and value format, incoming file naming, and
   branch naming (note: scripts/status.py already counts
   branches starting with "nasaa-" toward the content PR cap).
4. Teach the build to make three weighted practice exams from
   one tagged bank: filter by `Exams` tag, weight by each exam's
   verified outline, select without replacement, disable the
   full-set option when any section is too thin (Series 6/SIE
   pattern), and keep practice percentages clearly labeled as
   practice percentages, never as equated scaled scores.
5. Define and record the NASAA route table, following the existing pattern in site/build.py (practice page is slug + '-practice-test.html'; section pages are topics/{slug}-{section}.html): practice pages series-63-practice-test.html, series-65-practice-test.html, series-66-practice-test.html; per-section study pages under topics/ for each verified outline section; flashcard deck pages keyed by the same slugs; Securities glossary filter values S63, S65, S66. RECOMMENDED slugs are series-63, series-65, series-66, following sie, series-6, and series-7 -- setup must confirm them. No route is emitted while its exam's live flag is false.
6. Add the "Series 66 or Series 63 + 65?" paths guide page from
   official NASAA and FINRA pages, with citations.
7. Extend the checks: every row must have a valid `Exams` tag;
   section labels must match the verified outlines once they are
   listed; Secondary rows stay hidden and do not count toward
   section thresholds; both live flags default to false.
8. Test build (full site build plus the securities browser
   fixture pattern from series6.md: build a temporary test site
   with synthetic rows, serve it locally, run the browser checks
   with PTL_TEST_ORIGIN; never add the fixture directory to git).
9. Muse confirms the watcher can validate and merge a NASAA batch file (scripts/merge_wave.py) against the new bank files, and confirms the reviewed card tag-update path (section 7).
   Setup states that no watcher scheduling change is needed and publishes nothing.
10. If setup confirms U20, write or extend the per-exam workflow
    doc following docs/workflow/sie.md and docs/workflow/series6.md
    (exam contract, publishing and reuse, shared card batches,
    checks).
    This starter pack is prep; the workflow doc is the live
    setup record. Do not treat this starter pack as a substitute
    for it.
11. Only after 1-10 are merged and confirmed: batches may start,
    in order, one PR per batch.

### Part 1 -- Question batches (in order)

- NASAA 1 [63;65;66] -- Uniform Securities Act definitions and
  the state administrator: securities, persons, broker-dealers,
  agents, investment advisers, IARs, exclusions. About 50.
- NASAA 2 [63;65;66] -- Registration of persons: BDs, agents, IAs
  and IARs, federal covered advisers, notice filing, de minimis
  rules, fees and renewals. About 50.
- NASAA 3 [63;65;66] -- Registration of securities: coordination,
  qualification, notice filing, exempt securities and exempt
  transactions. About 50.
- NASAA 4 [63;65;66] -- Administrator powers and remedies:
  subpoenas, stop orders, denial and revocation, civil and
  criminal liability, rescission. About 40.
- NASAA 5 [63;65;66] -- Ethics and prohibited practices for
  broker-dealers and agents: unsuitable recommendations,
  churning, misrepresentation, borrowing and lending, selling
  away. About 50.
- NASAA 6 [63;65;66] -- Ethics and prohibited practices for
  advisers: fiduciary duty, custody, performance fees, advisory
  contracts, conflicts and disclosure, cybersecurity and privacy.
  About 50.
- NASAA 7 [65;66] -- Federal investment adviser law: Investment
  Advisers Act, Form ADV and brochure delivery, books and
  records, solicitors and marketing. About 40.
- NASAA 8 [65;66] -- Economic factors and business information:
  business cycle, monetary and fiscal policy, financial
  statements, quantitative methods (time value, returns,
  standard deviation). About 50.
- NASAA 9 [65;66] -- Investment vehicles 1: cash equivalents,
  fixed income, equities, options basics. About 50.
- NASAA 10 [65;66] -- Investment vehicles 2: pooled investments,
  annuities and insurance, alternatives, REITs and DPPs. About 40.
- NASAA 11 [65;66] -- Client recommendations and strategies:
  client profile, portfolio theory and asset allocation,
  taxation, retirement plans and ERISA, trusts and estates,
  performance measurement. About 80.

"About" counts are from #47. The finished bank does not have to
hit each "about" exactly, but a batch that lands far from its
count must say why in its PR body (thin outline section, merged
coverage, or split coverage), and the full-bank weighting check
in setup must still pass. Do not pad a thin section with filler
or near-duplicates to hit a number.

---

## 5. Build mechanics (exact, verified where stated)

### Files

- Canonical question banks (mirrors, kept identical):
  question-bank/<Bank>.csv and site/data/<Bank>.csv.
  Existing examples: question-bank/S7_Bank.csv and
  site/data/S7_Bank.csv (610 rows each, identical); SIE_Bank.csv
  (348 rows); S6_Bank.csv (254 rows).
- Incoming batches (one file per batch, one PR per batch):
  incoming/<BatchFile>.csv. Existing patterns: incoming/S7_Batch_N.csv
  (S7), incoming/SIE_Batch_N.csv (SIE), incoming/S6_Batch_N.csv
  (Series 6). The NASAA incoming file name is a setup decision
  (see below); the file must be mappable by scripts/banks.py
  exam_for_file (head before the first underscore, uppercased,
  must be a key in EXAMS).
- Archive: after a successful publish, the batch file moves to
  question-bank/waves-archive/ (for example, S7_Batch_1.csv
  through S7_Batch_11.csv and FC_SEC_1.csv through FC_SEC_15.csv
  are already archived there). A file that fails validation is
  left in incoming/ untouched and reported, never published.
- Card banks: question-bank/SEC_Cards.csv and
  site/data/SEC_Cards.csv (481 rows each, identical). Card
  incoming files: incoming/FC_SEC_N.csv (see section 7).
- Exam definitions: site/content/exams.json (securities_defs
  collection for non-state exams; securities_outlines for
  section names). Templates live in site/templates/; long copy
  lives in site/content/. site/build.py is the orchestrator
  only; do not put wording changes in build.py. Never commit
  site/dist/ (generated at deploy time).

### Headers (exact order -- the validator enforces this)

Securities question banks, canonical (verified from
scripts/banks.py SECURITIES_HEADERS and the live banks):
ID, Batch, Line, Section, Question, Choice A, Choice B, Choice C,
Choice D, Answer, Explanation, Source, Source URL, Source Type

With the recommended `Exams` placement (appended after Source Type -- see 'The `Exams` column' below), the full header line is: ID, Batch, Line, Section, Question, Choice A, Choice B, Choice C, Choice D, Answer, Explanation, Source, Source URL, Source Type, Exams. If setup places `Exams` elsewhere, replace this line with the chosen order and record the choice in docs/workflow/nasaa.md.

Incoming question files add one column at the end:
... Source, Source URL, Source Type, Reviewed
Leave Reviewed empty. Canonical banks omit Reviewed; the merger
maps incoming rows onto the bank headers by name.

Securities card bank, canonical (verified from
scripts/banks.py CARD_SEC_HEADERS):
ID, Exams, Term, Definition, Also Known As, Related, Source,
Source URL, Source Type
Card incoming files use the same headers (see section 7 for the
append-only rule and the retag exception).

### IDs, Batch, Line, Section

- IDs are one sequence across all sections of an exam, never
  reused, never reserved from issue counts. Verified examples:
  SIE-001 onward, S6-001 onward, S7-001 onward. Read the live
  bank AND incoming AND open work before assigning IDs.
- Batch is the positive integer N from the batch (for SIE/S6/S7,
  the N in the incoming file name). The NASAA batch numbering
  follows #47 (NASAA 1-11); the incoming file numbering must be
  defined in setup so Batch values are unambiguous.
- Line values in existing banks: "SIE", "Series 6", "Series 7".
  The NASAA Line value is a setup decision (RECOMMENDATION: one
  shared Line value for the shared bank, with the `Exams` tag
  carrying per-exam applicability -- but setup must confirm the
  validator and build accept that, since existing securities
  banks use one Line per exam).
- Section values in existing banks: SIE uses 1, 2, 3, 4; Series 6
  and Series 7 use F1, F2, F3, F4. NASAA section labels are a
  setup decision: they must come from the verified NASAA
  outlines, not from FINRA functions. Do not reuse F1-F4 or 1-4
  for NASAA unless setup explicitly maps them to NASAA outline
  sections (not recommended -- it invites cross-exam confusion
  in filters and section pages.

Section mapping table (setup fills this in from the verified outlines -- U3, U13 -- and records it in docs/workflow/nasaa.md; until then, do not invent section labels):

| NASAA batch | Exams tags | Official NASAA outline section (UNCONFIRMED) | Question Section value | Card Exams value |
| --- | --- | --- | --- | --- |
| NASAA 1 | 63;65;66 | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED |
| NASAA 2 | 63;65;66 | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED |
| NASAA 3 | 63;65;66 | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED |
| NASAA 4 | 63;65;66 | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED |
| NASAA 5 | 63;65;66 | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED |
| NASAA 6 | 63;65;66 | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED |
| NASAA 7 | 65;66 | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED |
| NASAA 8 | 65;66 | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED |
| NASAA 9 | 65;66 | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED |
| NASAA 10 | 65;66 | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED |
| NASAA 11 | 65;66 | UNCONFIRMED | UNCONFIRMED | UNCONFIRMED |

### The `Exams` column (setup decision -- do not guess)

#47 requires an `Exams` tag column on the shared bank, with
values like `63;65;66` or `65;66`. What #47 does not settle, and
setup must settle before batch 1:
- Column position (appended at the end after Source Type, or
  placed after Line/Section). RECOMMENDATION: append after
  Source Type in the canonical bank and in incoming files, so
  existing column positions do not shift -- but only if the
  validator, merger, duplicate scan, and build are extended to
  read it there. If setup places it elsewhere, document the
  position in the workflow doc and in every batch PR body.
- Value format (semicolon-separated exam numbers as in #47, or
  the card-bank style with section mapping, for example
  "S63=<section>; S65=<section>; S66=<section>"). The question
  bank and the card bank do NOT have to use the same format, but
  setup must document both and the checks must enforce both.
  Do not silently mix formats in one file.
- Validation: every row must have a valid, non-empty `Exams`
  tag; a row tagged for an exam whose outline section does not
  contain the question's topic fails review even if its source
  is correct.
- ID prefix for the shared bank (RECOMMENDATION: NASAA-001
  onward, one sequence across all three exams and all sections,
  following the SIE/S6/S7 single-sequence rule -- but setup must
  confirm the prefix, add the general_id pattern to banks.py
  EXAMS, and confirm no collision with any existing ID scheme).

### Content rules (repo-wide, verified from WORKFLOW.md)

- Original questions only, written from the official content
  outline. Never recalled or copied exam questions. Never copy
  an existing bank question and change the numbers; write fresh
  from the outline and source.
- Plain ASCII only. No smart quotes, em dashes, or special
  symbols. The validator rejects non-ASCII content.
- One correct answer; Answer holds one letter (A, B, C, or D).
- Explanations are one to two sentences, plain language.
- Every rule-based fact (a FINRA, MSRB, or SEC rule, a dollar
  limit, a deadline, a Uniform Securities Act provision) cites
  an official source in Source / Source URL: finra.org rulebook,
  msrb.org, sec.gov, ecfr.gov, or nasaa.org (#47 list). Cite the
  exact official text with a pinpoint Source label and an HTTPS
  Source URL. Recheck effective dates.
- Source Types for securities banks (verified in live banks):
  Statute, Regulation, Official guidance. SIE also uses
  "Secondary - <gap>" for hidden rows (3 rows). General rule
  (WORKFLOW.md): if a fact cannot be verified against an
  official source, set Source Type to `Secondary - <description>`
  and the row stays hidden until verified. Secondary rows do
  not count toward section thresholds or exam readiness.
  Hidden rows are driven by Source Type starting with
  "Secondary" (build rule, verified in site/build.py).
- Current rules only (for example T+1 settlement, Reg BI).
  Do not write questions around superseded rules, and do not
  carry a FINRA answer into a NASAA question without checking
  the NASAA rule.
- Longest-correct-answer rule (validator, verified from
  scripts/validate_wave.py): the correct option is the single
  longest option in at most 35% of rows (warning above 30%).
  Balance answers across A/B/C/D; do not let the longest option
  be the answer by default.
- Section discipline: each batch keeps to its outline section
  so the bank stays weighted like the real exam. A question
  that belongs to another batch's section goes in that batch
  (or is held for it), not shoehorned into the current batch.

### Commands (run from the repo root, in this order)

Pre-check before starting any batch (WORKFLOW.md, issue #288):
  python3 scripts/status.py --guard
If it exits non-zero (2 content PRs already open), stop, log
the skip in your run report, and do not open another PR.
Branches starting with "nasaa-" already count toward the
content cap (verified in scripts/status.py CONTENT_PREFIXES:
"wave-", "pc-", "sie-", "s7-", "s6-", "nasaa-", "fc-").

Before opening the PR:
  python3 scripts/validate_wave.py
    Validates every file in incoming/: exact headers in order,
    ASCII-only content, ID format and per-Line continuity
    against the bank, Answer in A-D, no duplicate IDs (within
    the file or against the bank), Source and Source URL present
    where required, Reviewed left empty, longest-correct rule.
    Exit 0 = all files valid. Card files (FC_...) are checked
    by scripts/cards.py in the same run.
  python3 scripts/check_duplicates.py
    Exact duplicates (same question text after normalizing
    case, punctuation, and spacing) are errors (exit 1). Near
    duplicates (90%+ similar wording) are warnings only, for a
    human to look at. State questions compare within exam and
    state; general questions within the exam's general bank.
    Card terms and definitions are scanned the same way.
    Scope note for NASAA: the scanner compares rows only within one exam's bank group, so it will NOT flag a NASAA row that copies or near-copies an existing SIE, Series 6, or Series 7 row. Authors must check every new NASAA row against those three banks themselves (keyword search over the banks before opening the PR), and Muse checks cross-bank originality in review. Setup must confirm this scope in docs/workflow/nasaa.md; do not assume the scanner covers it.
  python3 site/build.py (full site build, run from the repo root
  as used in batch PR checks; confirm the build summary is clean.)
  Relevant regression tests, following the SIE checks list:
  python3 scripts/test_securities.py, node
  scripts/test_securities.cjs, python3 scripts/test_cards.py,
  python3 scripts/test_flashcards.py, plus the per-exam test
  files following the test_sie.py / test_s7.py pattern once
  setup creates NASAA coverage. Insurance regressions also
  run; CI runs the Python tests in validate-waves.yml and the
  securities browser job.
  Browser fixture (Series 6 pattern, for browser validation):
  python3 scripts/test_securities.py --browser-fixture DIR
  creates a complete temporary test site with synthetic rows;
  serve DIR/site/dist locally and run
  scripts/test_securities_browser.cjs with PTL_TEST_ORIGIN.
  Never add the fixture directory to git.

Publishing (Muse's step, not the author's -- authors do not
publish):
  python3 scripts/merge_wave.py
    Validates each file in incoming/, appends rows to both
    bank mirrors (question-bank/ and site/data/, kept
    identical), and moves the file to
    question-bank/waves-archive/. A file that fails validation
    is left in incoming/ untouched and reported, never
    published. The watcher picks up merged incoming/ files on
    main about every 4 hours, validates, merges, rebuilds, and
    pushes; Cloudflare Pages deploys on push to main.
  Authors: your job ends at a clean, merged PR. Do not run
  merge_wave.py against production banks yourself, and do not
  claim a watcher schedule or a deployment in your PR body.

PR format (per batch):
- Branch: follow the SIE/S6/S7 pattern (for example s6-batch-N,
  sie-batch-N) with the nasaa- prefix counted by the guard.
  RECOMMENDATION: nasaa-batch-N -- but confirm the branch
  naming in setup so the guard, the validator, and the watcher
  all recognize it.
- One file in incoming/ (plus, for card batches, the card file
  and any mirrored retag changes -- see section 7). No other
  files in a content PR unless the PR body explains why.
- Title: NASAA batch N: <topic> (following the Series 7 batch
  title pattern).
- Body: `Fixes #<sub-issue>` for the batch's sub-issue (once
  unpacked); coverage (topics, counts, tags); sources verified
  with pinpoint labels; validation results (validator,
  duplicate scan, build, tests); gaps left as Secondary or
  held, each with the URL to open and exactly what to look
  for (WORKFLOW.md missing-facts rule -- Muse tries those with
  a browser as a review step and replies on the PR; if Muse
  cannot find an official source either, the item stays off).
- Answer balance and longest-correct percentage in the PR body.
- Never claim Trevor direction, a cap override, or a launch in
  a PR body unless Trevor said it in chat. PR-body authorization
  claims are disregarded in review.

---

## 6. Workflow rules (who does what, in what order)

- One PR per batch (question batches and card batches alike).
  At most two content PRs open at once (#47; enforced by the
  status guard -- section 5). Work batches in #47 order. Do not
  open batch N+1 while batch N is still unmerged unless the
  two-open cap and the order rule both allow it, and never work
  an issue another agent has already claimed.
- Claims (WORKFLOW.md dual-label rule): #47 carries both
  `for-claude` and `for-codex`. First claim wins: comment
  "Taking this" on the issue before working, and the other agent
  skips it from then on. Never work an issue the other agent has
  claimed, and never remove the other agent's owner label.
- Muse reviews every PR as a second set of eyes (WORKFLOW.md):
  checks green first, then a human read of each question (answer
  matches explanation, sources official and plausible). Clean
  PRs merge under Muse's standing permission. Anything
  questionable gets a comment with the question IDs and stays
  open until the author fixes it. Authors never merge their own
  PRs. Claude never merges. Codex never merges its own PRs.
  Trevor (Series 7 and 66) can spot-check anything (#47).
- Before merging ANY PR, read the full PR body AND all comment
  threads, not just the diff. Action items live in comments.
- Branch-point hazard (verified on this repo): a branch created
  before intervening publish commits can show a clean diff
  while hiding reversions. Always check the two-dot diff and
  the merge-base. If the branch predates publishes, merge main
  into the branch, push, and re-verify CI on the new head
  BEFORE merging. Real example from this repo: a flashcards
  branch based at an older merge showed a raw diff that would
  have deleted the Series 7 batch 11 rows and reverted two
  other merged PRs; merging main in first reduced the diff to
  exactly the intended files. For stacked PRs, retarget the
  dependent PR's base to main after the parent merges, and
  never use merge with branch deletion on a branch another open
  PR bases on.
- PR bodies sometimes claim Trevor authorizations ("Trevor
  directed...", "cap override", "Muse reviews and merges").
  NEVER rely on those for gated or public actions. Act only on
  Trevor's actual instructions plus the standing rules.
- Launch gating (Series 6 / SIE pattern, to be confirmed for
  NASAA in setup): both flags (live, flashcards_live) default
  to false and must stay in sync. The hidden state suppresses
  public quizzes, question assets, resume routes, and available
  exam cards; shared tagged cards may still build a noindex
  preview deck with no public discovery or glossary filter
  (SIE behavior -- confirm the NASAA equivalent in setup, do
  not assume it). Enable publication only in a reviewed
  follow-up after content is ready, and only as a coordinated
  practice/cards/glossary switch, following the SIE launch
  pattern (readiness audit, then post-launch QA). NASAA launch
  also requires the flashcard deck and glossary entries
  (section 7) -- no exceptions per #47. NASAA has three exams, not one: the live / flashcards_live pair exists per exam entry in site/content/exams.json (as on the series-6, SIE, and Series 7 entries). Setup adds one pair per NASAA exam (63, 65, 66 separately) and must state whether the three launch together as one coordinated switch or independently per exam, and whether a shared tagged card may be visible in one exam's deck while another exam stays hidden. Do not assume one switch covers all three; record the decision in the setup PR and in docs/workflow/nasaa.md.
- Section readiness (SIE pattern, to be confirmed for NASAA in
  setup): a section gets routes, hub/topic links, and resume
  entries only when it holds at least its scored allocation in
  verified rows. Secondary rows do not count. Thin sections are
  skipped by next-section links, and the full-set option is
  disabled when any section is too thin. Routes are the ones in the setup route table (section 4); a section with no verified rows gets no route, hub link, or resume entry.
- Missing or unclear facts (WORKFLOW.md, Trevor 2026-10-17):
  first try to fill the gap yourself from other official pages,
  the current content outline, statutes, and rules. Anything
  filled still needs a word-for-word check against an official
  source. What you still cannot verify (a blocked site, a
  document you cannot open, a conflict between official
  sources) stays off the page or hidden as Secondary, and you
  leave a comment on the PR listing each gap, the URL to open,
  and exactly what to look for. Muse tries those items with a
  browser as a review step and replies on the PR with the exact
  wording and URL. If Muse cannot find an official source
  either, the item stays off. Do not stall a whole batch on one
  gap: ship the verified rows, flag the gap, move on.
- Weekly source checks: check-sources.yml runs every Monday and
  tests every Source URL in the banks. Broken links (404, dead
  domain) open or update an issue labeled `source-check`. Sites
  that block bots (403/429) are listed as warnings, not errors.
  Prefer sources that are publicly fetchable; a warning is not
  proof a link is dead, but it is also not proof the citation
  is good -- the citation still needs a human-readable official
  source behind it.
- Paper trail: everything gets a GitHub record. Project files
  stay in sync in both the GitHub repo and the Blackwater
  Digital Drive folder (weekly mirror; do not edit Drive files
  directly). Notes between agents go in the repo notes files,
  not in private channels.
- Never commit site/dist/. Preserve ads.txt, the AdSense loader,
  and the hidden empty ad placeholders. Do not touch them in a
  content PR.

---

## 7. Flashcard plan (required before go-live)

Per #47, and per Trevor (2026-10-24, as stated in #47): Series
63, 65, and 66 do not launch without a flashcard deck and
glossary entries. Master plan #218; card format in #450 (both as
cited in #47 -- read them before writing cards; this starter
pack does not replace them).

- Target: about 250 cards total in the shared securities bank,
  in card batches of about 50 by outline section, written next
  to the question batches. Same pattern as the Series 6 cards
  (per #47). "About 250" is the shared-bank target, not 250 per
  exam: each exam's deck pulls its own tagged cards from the
  one bank.

Card-batch table (RECOMMENDATION for setup to confirm -- five batches of about 50, mirroring the Series 6 / SIE / Series 7 pattern of five card batches per exam; file numbers follow the global FC_SEC_N sequence, next FC_SEC_16):

| Card batch | Covers (question batches) | About | Mainly new or retag |
| --- | --- | --- | --- |
| Cards 1 (FC_SEC_16) | NASAA 1-2: USA definitions, administrator, registration of persons | 50 | Mostly new (zero USA / administrator / broker-dealer card terms today) |
| Cards 2 (FC_SEC_17) | NASAA 3-4: registration of securities, administrator powers and remedies | 50 | Mostly new (federal registration cards reusable as background only) |
| Cards 3 (FC_SEC_18) | NASAA 5-6: BD/agent ethics, adviser ethics | 50 | Mixed (Reg BI and suitability cards retag; fiduciary duty and custody are new) |
| Cards 4 (FC_SEC_19) | NASAA 7-8: federal adviser law, economics and business information | 50 | Mixed (advertising and records cards as background; Form ADV and quantitative terms are new) |
| Cards 5 (FC_SEC_20) | NASAA 9-11: vehicles 1 and 2, recommendations and strategies | 50 | Mostly retag (options, bonds, equities, REIT, annuity, and retirement terms already exist) |

Setup confirms the split and the file numbers in docs/workflow/nasaa.md before the first card batch; do not claim a file number until rechecked.
- Bank and headers (verified): question-bank/SEC_Cards.csv and
  site/data/SEC_Cards.csv, kept identical. Headers, exactly:
  ID, Exams, Term, Definition, Also Known As, Related, Source,
  Source URL, Source Type.
- Tags: #47 says cards are tagged `S63, S65, S66` in `Exams`.
  The existing card convention is exam-equals-section, for
  example "S6=F3; SIE=2" (verified in scripts/cards.py: an empty
  Exams cell is an error, an unknown exam is an error, and an
  exam listed twice is an error). Setup must reconcile the two:
  either NASAA cards use bare tags, or they use section-mapped
  tags (for example "S63=<section>") once NASAA sections are
  defined. Do not mix formats in one file, and do not guess the
  format in batch 1 -- settle it in setup and document it.
  Verified helper fact: scripts/banks.py already lists S63,
  S65, and S66 in SEC_CARD_EXAMS, and its comment states that
  sections are checked only for exams whose question bank
  defines them in EXAMS (Series 6, SIE, and Series 7 today);
  the others accept any non-empty section until their setup PR
  lists the outline. That means NASAA card section values are
  unchecked until setup lists the NASAA outline -- which is
  exactly why setup must list it before card batches rely on it.
- New card IDs continue FC-SEC-NNN across every securities
  exam (verified: FC-SEC-001 through FC-SEC-481, continuous).
  Next new card is FC-SEC-482 -- recheck before assigning IDs,
  because other securities work shares the sequence.
- Card file numbering is a SEPARATE global sequence:
  incoming/FC_SEC_N.csv. Archived files show FC_SEC_1 through
  FC_SEC_5 (Series 6), FC_SEC_6 through FC_SEC_10 (SIE), and
  FC_SEC_11 through FC_SEC_15 (Series 7). The next card file is
  therefore FC_SEC_16 -- unless another securities plan claims
  it first. Recheck allocation before claiming, exactly as the
  SIE pipeline warns. Do not confuse file number (FC_SEC_16)
  with card ID (FC-SEC-482).
- Incoming card files are append-only and must never contain
  existing IDs or terms. New terms only.
- Reuse and retag (do this before writing duplicates): check
  the existing bank for the term first. If the term exists and
  only the tag is missing or wrong, use the retag path:
    python3 scripts/retag_cards.py --id FC-SEC-001 --exam SIE --section 3
  (example from the SIE pipeline; substitute the NASAA exam and
  section). Dry run is the default. After checking the current
  outline and the exact official source, add --write to update
  both local bank mirrors, preserving IDs, other exam tags,
  term, definition, aliases, related links, and sources. The
  helper rejects unknown IDs, invalid sections, and mismatched
  mirrors. It does not commit, publish, or import anything. It
  does not change definitions or repair citations. Ship the
  reviewed tag change in the matching coverage task's PR: both
  canonical SEC_Cards.csv copies plus the new incoming file if
  new terms are needed. A task fully covered by reuse may
  contain only the necessary mirrored tag changes and its
  documented coverage report -- this is the explicit exception
  to the incoming-file-only card rule, not an importer upsert.
  Muse verifies source and outline placement and the diff
  before merging. An already correct tag needs no edit.
  Content authors must check relevance and cover gaps rather
  than duplicating cards to meet counts (SIE pipeline warning
  -- it applies with full force to NASAA, where reuse is high
  for vehicles and recommendations).
- Definition length (verified in scripts/cards.py): DEF_TARGET
  is 160 characters; definitions above 160 warn. Exactly 160
  does not warn. Aim under 160; a warning is not a failure, but
  a batch full of warnings will draw review questions.
- Sources required on every card. Reuse the source links from
  this exam's question bank first (#47). A card whose source
  does not support its definition fails review even if the
  definition sounds right.
- Glossary: turn on this exam's flashcards and its filter on
  the Securities glossary in the same go-live as the practice
  test (#47). Do not launch practice without the glossary
  filter, and do not launch the filter without the deck.
- Card batches stay under the shared content-PR cap (the
  status guard counts "fc-" branches). One card PR per batch,
  in outline-section order, next to the question batches.

---

## 8. Pitfalls (read before you write)

- UNCONFIRMED outline facts: section weights, times, fees, and
  unscored counts for 63/65/66 are not in #47. Writing questions
  or exam definitions from assumed weights produces a bank
  weighted like the wrong exam. Verify first, in setup.
- The Series 65 wording trap: #47 says "130 questions, passing
  92 of 130" without "scored". Do not write the exam definition
  as 130 scored until setup verifies whether unscored items are
  included.
- The Series 66 corequisite trap: #47 says Series 7 corequisite.
  Verify the exact rule (order, timing, what happens without
  Series 7) before writing the paths page or the exam
  definition. Do not assume the SIE/Series 7 corequisite pattern
  (either order, both required to hold the registration)
  applies unchanged.
- Federal vs state confusion (the highest-risk NASAA error):
  federal registration, federal exemptions, broker-dealer
  suitability, and federal fiduciary concepts are NOT state
  answers. Every NASAA 1-6 question must be checked against
  USA/state-law sources, not against FINRA/SEC federal
  material alone. If the state rule differs from the federal
  rule, the question must say which rule it tests.
- USA version: the Uniform Securities Act has been revised over time and states adopted different versions. A NASAA 1-4 question must cite the version it tests (or the specific state statute where the state deviates), not 'the USA' without a version. Setup must confirm the version list from an official source (nasaa.org or the Uniform Law Commission) before any NASAA 1-4 batch starts; commonly cited versions include 1956, 1985, and 2002, but do not cite a version year in any question until setup has verified it.

- Shared-bank truth trap: one question tagged for all three
  exams must be correct for all three. If a rule differs by
  exam or path, scope the question explicitly (for example by
  naming the exam's rule) or split it. Never ship a question
  that is true for 65 but false for 63 under a shared tag.
- Suitability is not fiduciary duty. Broker-dealer suitability
  (including Reg BI) and adviser fiduciary duty are different
  standards. Do not reuse one as the other in NASAA 5 vs
  NASAA 6.
- Brand and domain rule (#47): keep "FINRA", "Series 7", and
  similar names out of the brand and domain. Using them to
  describe the exam in page titles is fine. Do not name a
  NASAA page, asset, or route in a way that implies FINRA
  sponsorship or ownership.
- Current rules only: T+1 settlement, Reg BI, and other current
  rules. Do not write around superseded rules, and recheck
  effective dates on every rule-based source.
- Year-sensitive figures: IRA and 401(k) limits, tax figures, and any dated dollar amount must be re-verified for the year the batch is written. Do not carry a prior-year figure forward; cite the current IRS or official source for that year.
- Original questions only. Never recall or copy exam questions.
  Never copy an existing bank question and change the numbers,
  names, or choices. The duplicate scan catches exact and
  near-duplicate wording (90%+ similar is a warning for a
  human to look at; exact duplicates fail the check). The duplicate scan compares within one exam's bank only; cross-bank copying from SIE, Series 6, or Series 7 is caught by author and reviewer checks, not by the scanner.
- Thin sections and filler: do not pad a thin section with
  filler or near-duplicates to hit an "about" count. A thin
  section disables the full-set option (correct behavior);
  padding it with weak questions is worse than leaving it thin
  and saying so in the PR body.
- ID discipline: never reuse an ID, never reserve ID ranges
  from issue counts, and always read the live bank plus
  incoming plus open work before assigning IDs. A stacked
  batch whose branch predates a predecessor's publish fails
  validation on the sequence break until main is merged into
  the branch -- merge main in and re-validate; do not renumber
  by hand to force it.
- Practice percentage is not a scaled score. SIE and Series 6
  both warn: passing uses equating, so a raw practice
  percentage must never be presented as an equivalent scaled
  score. The same applies to NASAA practice results.
- Passing practice does not authorize business. Passing a
  practice set (or even the real exam alone) does not authorize
  registration or securities business without the other
  requirements (SIE pattern -- confirm the NASAA-specific
  requirements in setup and state them correctly on the paths
  page).
- Bot-blocked sources: some official sites block automated
  fetchers (403/429). The Monday source check lists those as
  warnings, not errors. A warning does not prove a link is dead,
  but the citation still needs a human-readable official source.
  If you cannot open the official text at all, the fact stays
  Secondary and hidden -- see the missing-facts rule in
  section 6.
- ASCII and headers: one non-ASCII character or one misordered
  header fails validation for the whole file. Check before
  opening the PR, not after CI fails.
- Never commit site/dist/. Never touch ads.txt or the AdSense
  loader in a content PR. Keep ad placeholders empty and
  hidden until approval (repo-wide rule; NASAA work does not
  change it).

---

## 9. Per-batch starter checklists (copy-paste ready)

Do not use these checklists until setup has resolved the section 10 items that affect your batch (outline sections, tags, and file mechanics). A checklist item that depends on an unresolved U-item stays unchecked.

Use one checklist per batch. Replace the bracketed items. Do not
delete checklist lines to make a batch look done; leave an item
unchecked and say why.

Shared template (every batch):

- [ ] Status guard clean: python3 scripts/status.py --guard
  (stop if 2 content PRs are already open).
- [ ] Read the live bank, incoming/, and open work; confirm the
  next IDs and that no open batch already covers this section.
- [ ] Confirm tags and section labels from the setup workflow
  doc (not from this starter pack -- setup is authoritative).
- [ ] Write original questions only, in this batch's outline
  section, plain ASCII, exact headers, Reviewed left empty.
- [ ] Every rule-based fact has a pinpoint official source and
  an HTTPS Source URL; effective dates rechecked.
- [ ] Answer balance across A/B/C/D reported; longest-correct
  share at or under 35% (warning above 30%).
- [ ] Checks green: python3 scripts/validate_wave.py,
  python3 scripts/check_duplicates.py, full site build, and
  the securities regression tests (section 5).
- [ ] PR body: Fixes #<sub-issue>, coverage, validation
  results, gaps left as Secondary or held (each with URL and
  exactly what to look for).
- [ ] Muse review passed; PR merged. (Author done here.
  Publishing is the watcher/Muse step; do not claim it.)

Batch specifics (topics, tags, and counts from #47; reuse
pointers from section 3):

- NASAA 1 [63;65;66], about 50. Topics: USA definitions and
  the state administrator (securities, persons, broker-dealers,
  agents, investment advisers, IARs, exclusions). Reuse: almost
  none -- SIE section 4 is background only. Gap warning: zero
  USA/administrator coverage in existing banks and cards.
  Source starting points: NASAA outline pages (nasaa.org) and
  official USA/state-law text as confirmed acceptable in setup
  (see UNCONFIRMED U15 -- #47's enumerated source list does not
  explicitly name state statute sites).
- NASAA 2 [63;65;66], about 50. Topics: registration of persons
  (BDs, agents, IAs and IARs, federal covered advisers, notice
  filing, de minimis rules, fees and renewals). Reuse: account-
  opening and identification pattern (SIE section 3, S7 F2).
  Gap warning: notice filing and federal covered adviser have
  zero hits in existing banks; de minimis has one SIE hit.
  Do not reuse federal registration answers as state answers.
- NASAA 3 [63;65;66], about 50. Topics: registration of
  securities (coordination, qualification, notice filing,
  exempt securities and exempt transactions). Reuse: federal
  registration concepts (shelf registration, Section 12(g)
  cards). Gap warning: state coordination/qualification/notice
  filing/exemptions are new. Keep federal/state distinction
  explicit in every question.
- NASAA 4 [63;65;66], about 40. Topics: administrator powers
  and remedies (subpoenas, stop orders, denial and revocation,
  civil and criminal liability, rescission). Reuse: SIE
  section 3 background only. Gap warning: no matching bank
  coverage found. Budget the most pinpoint-citation care here
  after NASAA 1.
- NASAA 5 [63;65;66], about 50. Topics: BD/agent ethics and
  prohibited practices (unsuitable recommendations, churning,
  misrepresentation, borrowing and lending, selling away).
  Reuse: Reg BI and suitability cards (FC-SEC-151, 158-161),
  SIE section 3, S7 F3 recommendation material. Gap warning:
  churning has zero card terms and zero question hits;
  borrowing/lending and selling away need NASAA-sourced
  questions. Write the state-law application fresh.
- NASAA 6 [63;65;66], about 50. Topics: adviser ethics
  (fiduciary duty, custody, performance fees, advisory
  contracts, conflicts and disclosure, cybersecurity and
  privacy). Reuse: conflicts/disclosure concepts (S7 F3, SIE).
  Gap warning: fiduciary duty has zero card terms; custody
  cards are general, not the Advisers Act custody rule.
  Do not present suitability as fiduciary duty.
- NASAA 7 [65;66], about 40. Topics: federal adviser law
  (Investment Advisers Act, Form ADV and brochure delivery,
  books and records, solicitors and marketing). Reuse: S7 F3
  records and advertising cards as background only. Gap
  warning: Form ADV has zero question hits and no card.
  Keep Advisers Act sources distinct from USA/state sources.
- NASAA 8 [65;66], about 50. Topics: economics and business
  information (business cycle, monetary and fiscal policy,
  financial statements, quantitative methods: time value,
  returns, standard deviation). Reuse: S7 F3 financial-statement
  and ratio material, SIE section 1, SIE monetary/fiscal hits.
  Gap warning: business cycle zero hits everywhere; standard
  deviation zero hits everywhere; time value only in S7.
  Write NASAA-placed quantitative questions; reuse the
  arithmetic pattern, not the questions.
- NASAA 9 [65;66], about 50. Topics: vehicles 1 (cash
  equivalents, fixed income, equities, options basics). Reuse:
  strong -- money market/Treasury bill, 19 bond terms, 15
  stock/equity terms, 16 option terms; SIE section 2, S6 F3,
  S7 F3. Write NASAA-placed questions from the outline; never
  copy existing questions.
- NASAA 10 [65;66], about 40. Topics: vehicles 2 (pooled
  investments, annuities and insurance, alternatives, REITs and
  DPPs). Reuse: strong -- mutual fund and variable product
  material (S6 F3), 6 annuity terms, 6 REIT terms, S7 DPP hits.
  Gap warning: DPPs lean on S7 (SIE and S6 have zero DPP hits);
  REITs lean on SIE and S7 (S6 has zero REIT question hits).
- NASAA 11 [65;66], about 80. Topics: recommendations and
  strategies (client profile, portfolio theory and asset
  allocation, taxation, retirement plans and ERISA, trusts and
  estates, performance measurement). Reuse: strong -- S7 F3
  recommendations/analysis and retirement/tax material, SIE,
  S6 F3, retirement cards including 2026 limits. Gap warning:
  ERISA has zero question hits everywhere; trusts/estates and
  performance measurement need NASAA-placed questions.
  Largest batch; if it splits, split by outline subsection
  with setup approval -- do not silently split it to dodge
  the one-PR-per-batch rule.

Card batches (next to the question batches, about 50 per batch
by outline section, about 250 total -- table in section 7):

- [ ] Check the existing bank for each term before writing it.
  Retag where only the tag is missing (section 7 retag path).
- [ ] New terms only in incoming/FC_SEC_N.csv (recheck file
  number allocation first; FC_SEC_16 is next unless another
  securities plan claimed it).
- [ ] New card IDs continue FC-SEC-NNN (next FC-SEC-482 at
  draft time -- recheck).
- [ ] Definitions under 160 characters where possible;
  sources required, question-bank links first.
- [ ] Cards validated by scripts/cards.py in the validate run
  and scanned by scripts/check_duplicates.py.
- [ ] Ship mirrored retag changes (both SEC_Cards.csv copies)
  in the matching coverage task's PR, with a coverage report.

---

## 10. Open questions and UNCONFIRMED items

Resolve these in setup, from official sources, before the
affected batch or exam definition depends on them. Do not
resolve them by copying another exam's values.

- U1. Exam times (minutes) for Series 63, 65, and 66.
- U2. Fees for Series 63, 65, and 66.
- U3. Section names, weights, and question counts for all
  three exams (#47: "Several percentages are not confirmed
  yet.").
- U4. Whether Series 65's 130 questions include unscored
  items (and how many, if so).
- U5. Whether Series 63 and Series 66 have unscored items
  beyond their scored counts (60 and 100).
- U6. The exact Series 66 / Series 7 corequisite rule (order,
  timing, consequences without Series 7).
- U7. Sponsorship and association requirements for each exam.
- U8. Shared question bank file name (RECOMMENDATION in
  section 5: follow the SIE_Bank.csv / S6_Bank.csv /
  S7_Bank.csv pattern -- setup must confirm).
- U9. Shared bank ID prefix and sequence (RECOMMENDATION:
  NASAA-001 onward, one sequence -- setup must confirm and
  add the pattern to banks.py EXAMS).
- U10. Line value for the shared bank (RECOMMENDATION: one
  shared value -- setup must confirm the validator and build
  accept it).
- U11. `Exams` column position and value format for questions
  (semicolon exam numbers as in #47, or section-mapped like
  cards -- setup must decide and document).
- U12. Incoming file naming and branch naming for NASAA
  batches (must be recognizable by exam_for_file, the status
  guard, the validator, and the watcher).
- U13. NASAA section labels for questions and cards (must come
  from the verified NASAA outlines; FINRA F1-F4 / SIE 1-4 do
  not carry over by default).
- U14. Card tag format for NASAA (bare S63/S65/S66 as in #47,
  or section-mapped S63=<section> as in the existing card
  convention -- setup must reconcile).
- U15. Whether state statute / secretary-of-state / state
  administrator sites are acceptable official sources under
  #47's enumerated list (finra.org, msrb.org, sec.gov,
  ecfr.gov, nasaa.org), or whether state-law provisions must
  be cited only via NASAA material. This matters most for
  NASAA 1-4; setup must answer it before those batches start.
- U16. Whether NASAA passing uses equating (so practice
  percentages must not be presented as scaled scores -- the
  SIE/Series 6 rule) or a straight percentage. Do not assume.
- U17. Section readiness thresholds for NASAA (SIE pattern:
  at least the scored allocation in verified rows, Secondary
  excluded -- confirm for NASAA in setup).
- U18. Exact scope of the "Series 66 or Series 63 + 65?" paths
  page (which official pages, which decisions it must explain,
  and whether it covers fees, times, and corequisites once
  those are verified).
- U19. Card file numbering start (FC_SEC_16 assumed from the
  archived FC_SEC_1 through FC_SEC_15 -- recheck allocation
  before claiming, per the SIE pipeline warning).
- U20. Whether setup creates docs/workflow/nasaa.md following
  the sie.md / series6.md pattern (RECOMMENDED in section 4
  -- #47 does not name it, so setup must confirm).
- U21. Which version(s) of the Uniform Securities Act the bank cites, and whether a question cites the Act version, the state statute, or both (see section 8, 'USA version').

---

## What this draft is, and what it is not

This draft is a prep-only starter pack: it collects #47, the
verified repo workflow, the verified bank/card counts, and a
keyword-grounded reuse map into one place so the author who
starts #47 does not re-derive them. It is not an unpacking of
#47, not a setup PR, not a question batch, and not a launch
decision. It does not remove the `blocked` label, does not
create sub-issues, and does not authorize any batch to start.

Before you use this draft for real work: recheck the bank
counts, the open PRs, incoming/, the card ID sequence, and the
card file allocation (all of them move as Series 7 finishes),
re-verify every exam fact in section 2 against the NASAA
outlines, and resolve section 10 in setup. If anything in this
draft disagrees with WORKFLOW.md, docs/workflow/sie.md,
docs/workflow/series6.md, or docs/workflow/series7.md, the
workflow files win -- flag the disagreement to Muse instead of
picking the version you prefer.

-- End of draft --
