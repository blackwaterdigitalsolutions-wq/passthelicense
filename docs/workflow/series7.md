# Series 7 pipeline

Status: setup #632 merged; all 13 question batches shipped (bank 610
rows: F1 45, F2 85, F3 365, F4 115; no Secondary rows) and S7 cards tagged
(348 cards). Launch switch #654 sets live and flashcards_live to true together.
Next: post-launch QA #655.

Setup #632; parent #45. Reuse the existing Series 6/SIE pipeline.
Do not author questions or cards until setup merges AND Muse confirms the
watcher recognizes S7 question files and reviewed mirrored card tag updates.
This PR supplies the repo-side merger/CI contract; it does not install or
verify Muse's external scheduled watcher.

## Exam facts and function mapping

Checked 2026-11-01 against the exact official pages:

- https://www.finra.org/registration-exams-ce/qualification-exams/series7
  (eligibility, corequisite, permitted activities and linked outline)
- https://www.finra.org/sites/default/files/2025-10/Series_7_Content_Outline.pdf
  (page 2: structure, timing, pretest and equating; pages 3-20: functions)
- https://www.sec.gov/rules/sro/finra/2018/34-84376.pdf
  (page 2: passing score 72; the current outline explains equating but does
  not restate the passing score, so this is the separate official citation)

125 scored items plus five unidentified unscored items, 225 minutes, passing
score 72. Full practice selects 9/11/91/14 from F1/F2/F3/F4 without replacement;
never borrow from another function when one pool is thin. Short timed practice
uses the existing proportional allowance: 108 seconds per question, labeled
as practice pacing. Omit pretest items; raw practice percent is not FINRA's
equated score. Association and sponsorship by a FINRA member or other applicable
SRO member firm is required; SIE is a corequisite. General Securities registration
covers broad securities sales, including options and municipal customer sales;
it does not qualify new representatives for municipal underwriting (Series 52).
Passing exams alone does not authorize securities business.

The planning issue's F3 margin classification is incorrect: current outline
4.4 puts margin requirements/calculations in F4. Batch #641 must use F4.
Retirement accounts, rollovers and distributions are in 2.1, so #642 must split
F2 retirement rows from F3 investment-tax rows. Complaints/disputes in #644
belong to 4.3 (F4), while records/transfers belong to 3.4 (F3). Per-batch Section
values may therefore vary. Reconcile actual function coverage at launch; do
not preserve an approximate planning total by assigning the wrong section.
The full-exam selection allocation remains exactly 9/11/91/14.

## Question publishing contract

- Identical banks: question-bank/S7_Bank.csv and site/data/S7_Bank.csv. Empty
  header-only banks at setup; no production fixtures.
- incoming/S7_Batch_N.csv on s7-batch-N; positive integer Batch N matching the
  filename, Line Series 7, Section F1/F2/F3/F4. IDs S7-001 onward, one sequence
  across all functions, continuing merged/pending work. Targets reserve no IDs.
- SECURITIES_HEADERS plus empty Reviewed for incoming rows; canonical banks
  omit Reviewed. Headers: ID, Batch, Line, Section, Question, Choice A, Choice B,
  Choice C, Choice D, Answer, Explanation, Source, Source URL, Source Type.
- ASCII, original questions, comparable four-choice answers, teaching explanations,
  exact official pinpoint citations and HTTPS URLs. Source Type: Statute,
  Regulation, Official guidance, or Secondary - <gap>. Secondary stays hidden.
- Shared registry supplies validation, duplicates, source scanning, merge/archive.
  Sourced question batches sort numerically (2 before 10). Unknown question
  prefixes fail instead of falling back to Life and Health.
- Watcher: validate first, run scripts/merge_wave.py from repo root, append both
  mirrors, archive in question-bank/waves-archive/, then build/deploy. Failures
  stay in incoming. Muse must explicitly confirm external watcher support.

## Cards and reuse

The setup audit found 458 securities cards, 250 already tagged S7. All S7
values are structurally valid. The complete semantic placement audit is
[series7-card-audit.md](series7-card-audit.md): 46 tag-only corrections, with
final F1/F2/F3/F4 counts 50/68/100/32. The 208 other cards are not automatically
S7 coverage. Check definitions, exact sources and relevance before counting
reuse; preserve other exam tags and do not duplicate a term to meet a target.

Audit main's archive, incoming and open PRs before using these five allocated
unused global slots (1-10 are already archived; no open content PRs at setup):

| Coverage issue | New file | Branch |
| --- | --- | --- |
| #646 | incoming/FC_SEC_11.csv | fc-sec-11 |
| #647 | incoming/FC_SEC_12.csv | fc-sec-12 |
| #648 | incoming/FC_SEC_13.csv | fc-sec-13 |
| #649 | incoming/FC_SEC_14.csv | fc-sec-14 |
| #650 | incoming/FC_SEC_15.csv | fc-sec-15 |

New rows use next unused FC-SEC-NNN IDs after merged/pending checks, with
CARD_SEC_HEADERS (no Reviewed). S7 tags accept only F1-F4. Existing cards use:

    python3 scripts/retag_cards.py --id FC-SEC-001 --exam S7 --section F1

Dry run first; after source/outline review add --write. Both mirrors change
together; only the S7 tag may change. Ship mirrored tag changes plus any new
incoming file in the matching coverage PR. Do not reimport an existing ID/term
through append-only incoming. Muse reviews every tag placement and source.
Substantive definition/source corrections require their own reviewed fix.

## Hidden launch and verification

Function study routes reuse securities templates. Each F1/F2/F3/F4 page
requires at least its full scored allocation (9/11/91/14) in verified rows.
Secondary rows do not count. Thin functions have no page or hub/topics/sitemap/
resume link; next-page navigation cycles through the remaining eligible pages.
F3 remains one function across all its product batches. Intros live in
site/content/exams.json; scope, sources and route generation are shared.

The shared wiring publishes the S7 deck and Securities glossary filter only
with both launch flags and a verified question pool. Function buttons use F1-F4
card topics. Explanation popups and missed-function links reuse stable FC-SEC
IDs after answering. Site tests cover all flag combinations using existing real
shared cards; browser fixtures cover filtering, topic views, card keyboard use,
shuffle/undo, printing and quiz links without changing production content.
Launch validation still requires reviewed #646-#650 coverage and processed banks.

Both live and flashcards_live stay false until coordinated launch #654.
Hidden practice has no hub/function routes, question asset, discovery link,
resume entry or sitemap entry. Series 7 also emits no preview deck/card asset or glossary filter.
Card publication requires live practice, so a lone card flag cannot expose it early.
The existing SIE/Series 6 preview behavior is unchanged. Keep both flags coupled for launch and rollback.

Run scripts/test_s7.py, scripts/test_securities.py, scripts/test_sie.py,
node scripts/test_securities.cjs, scripts/test_cards.py and scripts/test_flashcards.py,
plus insurance/history regressions and full build. Existing securities browser
fixtures now temporarily enable S7 with synthetic banks and verify exact weights,
full/short timing, resume/results, citations and desktop/mobile keyboard behavior.
Fixtures live outside production. CI runs the setup tests and browser fixture.
Preserve ads.txt, loader and all hidden empty ad placeholders. Never commit dist.

## Launch record and rollback (#654)

Readiness checked on a flipped copy of main before the switch PR:
- Bank: 610 rows, S7-001..S7-610, mirrors identical, 0 Secondary, 0 exact duplicates.
  Every function clears its full-exam pool (F1 45 of 9, F2 85 of 11, F3 365 of 91,
  F4 115 of 14). Batch 12 shipped 40 rows against the planned 35 and F3/F4 split
  differs from the planning total because margin (4.4) and complaints (4.3) are F4.
- Cards: 348 S7-tagged (F1 53, F2 78, F3 179, F4 38), mirrors identical, 0 Secondary,
  0 duplicate IDs or terms.
- Built routes: hub plus four function pages, flashcards/series-7, Securities
  glossary filter, sitemap and resume index; ads.txt, AdSense loader and hidden
  ad placeholders unchanged.
- Suites: Python (S7, S7 site, securities, SIE, cards, flashcards, official pass,
  applicability, pace, stale facts), node (securities, applicability, history,
  results copy), link check, every CI browser script and the fixture groups.

Rollback (tested by test_s7.py and test_s7_site.py hidden-path fixtures): set both
"live" and "flashcards_live" to false for the series-7 entry in
site/content/exams.json and rebuild. Never roll back only one flag; the card flag
cannot expose cards without live practice, and the hidden build removes every
route, asset, link, resume entry, sitemap entry and glossary filter.
