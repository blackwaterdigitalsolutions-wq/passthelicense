# Series 57 pipeline

Status: setup #1336. Master plan #1335 (parent #1128, research #1069). The
exam is hidden: `live` and `flashcards_live` stay false in
`site/content/exams.json` until launch #1346, which turns both on together.

## Exam facts

Checked 2026-12-07 against the official pages:

- https://www.finra.org/registration-exams-ce/qualification-exams/series57
  (at a glance: 50 items, multiple choice, 1 hour 45 minutes, passing score
  70, corequisite SIE, fee $105, effective 01/2016 to present; eligibility:
  association with and sponsorship by a FINRA member or other applicable SRO
  member firm; SIE + Series 57 = Securities Trader registration; permitted
  activities: NASDAQ equity trading, OTC equity trading and proprietary
  trading)
- https://www.finra.org/sites/default/files/Series_57_Outline.pdf
  ((c) 2024; page 2: 50 scored multiple-choice items plus 5 unidentified
  unscored pretest items, 55 total, 1 hour 45 minutes, and the function counts)

The site shows "50 scored plus 5 unscored", like the Series 7 and 24.

| Function | Name (outline) | Items |
|---|---|---|
| F1 | Trading Activities | 41 |
| F2 | Maintaining Books and Records, Trade Reporting and Clearance and Settlement | 9 |

The full practice exam draws 41/9 without replacement and never borrows from
the other function. Pretest items are omitted. A raw practice percent is not
FINRA's score.

Unlike the Series 24, the Series 57 outline covers options trading (1.2.3).
It cites exchange rulebooks (Cboe, NYSE Arca, NYSE American) for order types
and options; cite those where the outline does, FINRA and SEC rules elsewhere.

## Question publishing contract

Same as the Series 7 and 24 (docs/workflow/series7.md), with prefix S57:

- Identical banks: `question-bank/S57_Bank.csv` and `site/data/S57_Bank.csv`,
  header-only at setup. No production fixtures.
- `incoming/S57_Batch_N.csv` on `s57-batch-N`. Batch N matches the file name,
  Line `Series 57`, Section `F1` or `F2`. IDs `S57-001` onward, one sequence
  across both functions, continuing merged and pending work.
- Headers: ID, Batch, Line, Section, Question, Choice A, Choice B, Choice C,
  Choice D, Answer, Explanation, Source, Source URL, Source Type, Reviewed
  (empty). Canonical banks omit Reviewed.
- Source Type: Statute, Regulation, Official guidance, or `Secondary - <gap>`
  (hidden from the site).
- The shared validator, duplicate scan, merger and archive handle S57 files.
  CI runs `scripts/test_s57.py` for S57 and SEC data changes
  (`scripts/ci_fixtures.py`).
- Watcher: validate, run `scripts/merge_wave.py`, append both mirrors, archive,
  build. Muse confirms the external watcher recognizes `S57_Batch_N.csv`.

## Cards

S57 is in `SEC_CARD_EXAMS`. Cards live in the shared `SEC_Cards.csv` with
tags such as `S57=F1`; sections are checked against F1-F2. Reuse first:
`scripts/retag_cards.py --exam S57 --section F1` adds a tag to an existing card
through the reviewed tag-update path. New cards go in `incoming/FC_SEC_26.csv`
and `incoming/FC_SEC_27.csv`.

## Launch gate

`COUPLED_LAUNCH` in `site/build.py` holds Series 7, 24 and 57: practice,
cards and glossary tags publish only when both flags are on and the bank has
rows. `scripts/test_s57.py` checks every flag combination. Launch also needs
the main cheat sheet (#1344); the cheat sheet test fails without it.

## Plan

| Item | Issue | File / branch | Covers |
|---|---|---|---|
| Setup | #1336 | - | bank, definition, hidden pages |
| Batch 1 | #1337 | S57_Batch_1 / s57-batch-1 | F1.1.1-1.1.4 (~45) |
| Batch 2 | #1338 | S57_Batch_2 / s57-batch-2 | F1.1.5-1.1.7 (~50) |
| Batch 3 | #1339 | S57_Batch_3 / s57-batch-3 | F1.2 (~55) |
| Batch 4 | #1340 | S57_Batch_4 / s57-batch-4 | F1.3 (~30) |
| Batch 5 | #1341 | S57_Batch_5 / s57-batch-5 | F2 (~40) |
| Cards 1-2 | #1342-#1343 | FC_SEC_26-27 / fc-sec-26..27 | F1.1; F1.2-F2 |
| Cheat sheets | #1344 | - | main + trading clocks and limits |
| Guide | #1345 | - | Series 57 vs Series 7 |
| Launch | #1346 | - | flags, nav, sitemap, QA |
