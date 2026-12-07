# Series 24 pipeline

Status: setup #1207. Master plan #1206 (parent #1128, research #1067). The
exam is hidden: `live` and `flashcards_live` stay false in
`site/content/exams.json` until launch #1220, which turns both on together.

## Exam facts

Checked 2026-12-04 against the official pages:

- https://www.finra.org/registration-exams-ce/qualification-exams/series24
  (eligibility, corequisites, fee $235, "does not cover municipal securities
  or options", GP registration = SIE + Series 7 + Series 24)
- https://www.finra.org/sites/default/files/Series_24_Outline.pdf
  (page 4: 150 scored multiple-choice items plus 10 unidentified unscored
  pretest items, 160 total, and the function counts; page 5: 3 hours 45
  minutes, passing score 70%)

The exam page says "150 items"; the outline gives the full split (150 scored
plus 10 pretest). The site shows "150 scored plus 10 unscored", like the
Series 7.

Association with and sponsorship by a FINRA member (or other applicable SRO
member) firm is required. Corequisites: the SIE plus Series 7, 57, 79, 82 or
86/87, or the Series 16, depending on the principal registration.

| Function | Name (outline) | Items |
|---|---|---|
| F1 | Supervision of Registration of the Broker-Dealer and Personnel Management Activities | 9 |
| F2 | Supervision of General Broker-Dealer Activities | 45 |
| F3 | Supervision of Retail and Institutional Customer-Related Activities | 32 |
| F4 | Supervision of Trading and Market Making Activities | 32 |
| F5 | Supervision of Investment Banking and Research | 32 |

The full practice exam draws 9/45/32/32/32 without replacement and never
borrows from another function. Pretest items are omitted. A raw practice
percent is not FINRA's score.

## Question publishing contract

Same as the Series 7 (docs/workflow/series7.md), with prefix S24:

- Identical banks: `question-bank/S24_Bank.csv` and `site/data/S24_Bank.csv`,
  header-only at setup. No production fixtures.
- `incoming/S24_Batch_N.csv` on `s24-batch-N`. Batch N matches the file name,
  Line `Series 24`, Section `F1`-`F5`. IDs `S24-001` onward, one sequence across
  all functions, continuing merged and pending work.
- Headers: ID, Batch, Line, Section, Question, Choice A, Choice B, Choice C,
  Choice D, Answer, Explanation, Source, Source URL, Source Type, Reviewed
  (empty). Canonical banks omit Reviewed.
- Source Type: Statute, Regulation, Official guidance, or `Secondary - <gap>`
  (hidden from the site).
- The shared validator, duplicate scan, merger and archive handle S24 files.
  CI runs `scripts/test_s24.py` for S24 and SEC data changes
  (`scripts/ci_fixtures.py`).
- Watcher: validate, run `scripts/merge_wave.py`, append both mirrors, archive,
  build. Muse confirms the external watcher recognizes `S24_Batch_N.csv`.

## Cards

S24 is in `SEC_CARD_EXAMS`. Cards live in the shared `SEC_Cards.csv` with
tags such as `S24=F2`; sections are checked against F1-F5. Reuse first:
`scripts/retag_cards.py` adds an S24 tag to an existing card through the
reviewed tag-update path. New cards go in `incoming/FC_SEC_N.csv`.

## Launch gate

`COUPLED_LAUNCH` in `site/build.py` holds Series 7 and Series 24: practice,
cards and glossary tags publish only when both flags are on and the bank has
rows. `scripts/test_s24.py` checks every flag combination.

Cheat sheets (#1218): `series-24` in `site/content/cheat_sheets.json` and
`series-24-deadlines` in `site/content/cheat_topics.json`. They build only
once both flags are on; `test_s24.py` builds them live, and the browser print
check skips them until the pages exist.

## Plan

| Item | Issue | File / branch | Covers |
|---|---|---|---|
| Setup | #1207 | - | bank, definition, hidden pages |
| Batch 1 | #1208 | S24_Batch_1 / s24-batch-1 | F1; F2.1-2.2 (~75) |
| Batch 2 | #1209 | S24_Batch_2 / s24-batch-2 | F2.3-2.7 (~85) |
| Batch 3 | #1210 | S24_Batch_3 / s24-batch-3 | F3 (~95) |
| Batch 4 | #1211 | S24_Batch_4 / s24-batch-4 | F4 (~95) |
| Batch 5 | #1212 | S24_Batch_5 / s24-batch-5 | F5.1 (~55) |
| Batch 6 | #1213 | S24_Batch_6 / s24-batch-6 | F5.2-5.3 (~40) |
| Cards 1-4 | #1214-#1217 | FC_SEC_21-24 / fc-sec-21..24 | F1-F2, F3, F4, F5 |
| Cheat sheets | #1218 | - | main + deadlines and filings |
| Guide | #1219 | - | Series 24 vs Series 9 and 10 |
| Launch | #1220 | - | flags, nav, sitemap, QA |
