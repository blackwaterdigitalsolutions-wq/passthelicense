# Series 9 and 10 pipeline

Status: setup #1683. Master plan #1682 (parent #1128, research #1068). Both
exams are hidden: `live` and `flashcards_live` stay false for `series-9` and
`series-10` in `site/content/exams.json` until launch #1698, which turns all
four flags on together.

## Exam facts

Checked 2026-12-14 against the official pages:

- https://www.finra.org/registration-exams-ce/qualification-exams/series9-10
  (Series 9: 55 items, 1 hour 30 minutes, passing score 70, fee $175.
  Series 10: 145 items, 4 hours, passing score 70, fee $235. Corequisites for
  both: SIE and Series 7. Firm association and sponsorship required. The
  General Securities Sales Supervisor registration is approved only after both
  pass; if both are not passed within two years of each other, the passed one
  is invalidated. The Series 24 is broader in supervisory authority but does
  not cover options or municipal securities; the 9/10 does not qualify someone
  as an options or municipal principal either.)
- https://www.finra.org/sites/default/files/Series_9-10_Outline.pdf
  ((c) 2020; one outline for both parts. Series 9: 55 scored plus 5 unscored
  pretest items, 60 total. Series 10: 145 scored plus 10 unscored pretest
  items, 155 total. The exams may be taken in either order.)

The site shows "55 scored plus 5 unscored" and "145 scored plus 10 unscored",
like the Series 7, 24 and 57.

### Series 9 (options part)

| Function | Name (outline) | Items |
|---|---|---|
| F1 | Supervise the Opening and Maintenance of Customer Options Accounts | 18 |
| F2 | Supervise Sales Practices and General Options Trading Activities | 19 |
| F3 | Supervise Options Communications | 5 |
| F4 | Supervise Associated Persons and Personnel Management Activities | 13 |

### Series 10 (general part)

| Function | Name (outline) | Items |
|---|---|---|
| F1 | Supervise Associated Persons and Personnel Management Activities | 28 |
| F2 | Supervise the Opening and Maintenance of Customer Accounts | 49 |
| F3 | Supervise Sales Practices and General Trading Activities | 52 |
| F4 | Supervise Communications with the Public | 16 |

Each full practice exam draws its counts without replacement and never borrows
from another function. Pretest items are omitted. A raw practice percent is not
FINRA's score.

## Question publishing contract

Same as the Series 7, 24 and 57 (docs/workflow/series7.md), with two
prefixes:

- Identical banks: `question-bank/S9_Bank.csv` = `site/data/S9_Bank.csv` and
  `question-bank/S10_Bank.csv` = `site/data/S10_Bank.csv`, header-only at
  setup. No production fixtures.
- Series 9: `incoming/S9_Batch_N.csv` on `s9-batch-N`, Line `Series 9`, IDs
  `S9-001` onward. Series 10: `incoming/S10_Batch_N.csv` on `s10-batch-N`,
  Line `Series 10`, IDs `S10-001` onward. Batch N matches the file name;
  Section `F1`-`F4` of that exam.
- ID blocks (#1684-#1692, like PTCB): batch N owns IDs `(N-1)01` to `N00` of
  its exam (S9 batch 2 starts at `S9-101`, S10 batch 4 at `S10-301`), whatever
  the bank or other open batches hold. A batch holds at most 100 rows and
  starts at the first ID of its block with no gaps. Batches are built off main
  in parallel and merge in any order; the validator (`id_block` in
  `scripts/banks.py`) checks each one against its own block.
- The file name decides the bank (`scripts/banks.py`): one file never mixes
  the two exams. The master plan first proposed a shared `S910_` prefix; setup
  split it because one file prefix maps to one bank everywhere in the pipeline.
- Headers: ID, Batch, Line, Section, Question, Choice A, Choice B, Choice C,
  Choice D, Answer, Explanation, Source, Source URL, Source Type, Reviewed
  (empty). Canonical banks omit Reviewed.
- Source Type: Statute, Regulation, Official guidance, or `Secondary - <gap>`
  (hidden from the site).
- The shared validator, duplicate scan, merger and archive handle S9 and S10
  files. CI runs `scripts/test_s910.py` for S9, S10 and SEC data changes
  (`scripts/ci_fixtures.py`).
- Watcher: validate, run `scripts/merge_wave.py`, append both mirrors, archive,
  build. Muse confirms the external watcher recognizes `S9_Batch_N.csv` and
  `S10_Batch_N.csv`.
- Overlap: many personnel, account and communications rules are also in the
  Series 24 bank. Audit S24_Bank (and S7, SIE, S6, S57) first and write
  supervisor questions from a different angle instead of rewording.

## Cards

S9 and S10 are in `SEC_CARD_EXAMS`. Cards live in the shared `SEC_Cards.csv`
with tags such as `S9=F1` or `S10=F3`; sections are checked against F1-F4.
Reuse first: `scripts/retag_cards.py --exam S10 --section F1` adds a tag to an
existing card through the reviewed tag-update path (many Series 24 cards fit).
New cards go in `incoming/FC_SEC_28.csv` through `incoming/FC_SEC_31.csv`.

## Launch gate

`COUPLED_LAUNCH` in `site/build.py` holds Series 7, 24, 57, 9 and 10:
practice, cards and glossary tags publish only when both flags are on and the
bank has rows. `scripts/test_s910.py` checks every flag combination for both
exams. Each exam page links the other half of the registration once both are
live. Launch also needs a main cheat sheet for each exam (#1697); the cheat
sheet test fails without them. The launch adds the Series 24 vs Series 9 and
10 guide (#1219) to `COMPARE_GUIDES`.

## Plan

| Item | Issue | File / branch | Covers |
|---|---|---|---|
| Setup | #1683 | - | banks, definitions, hidden pages |
| Batch 1 | #1684 | S9_Batch_1 / s9-batch-1 | S9 F1 (~55) |
| Batch 2 | #1685 | S9_Batch_2 / s9-batch-2 | S9 F2 (~55) |
| Batch 3 | #1686 | S9_Batch_3 / s9-batch-3 | S9 F3-F4 (~55) |
| Batch 4 | #1687 | S10_Batch_1 / s10-batch-1 | S10 F1 (~85) |
| Batch 5 | #1688 | S10_Batch_2 / s10-batch-2 | S10 F2 part 1 (~75) |
| Batch 6 | #1689 | S10_Batch_3 / s10-batch-3 | S10 F2 part 2 (~72) |
| Batch 7 | #1690 | S10_Batch_4 / s10-batch-4 | S10 F3 sales practices (~80) |
| Batch 8 | #1691 | S10_Batch_5 / s10-batch-5 | S10 F3 trading (~76) |
| Batch 9 | #1692 | S10_Batch_6 / s10-batch-6 | S10 F4 (~48) |
| Cards 1-4 | #1693-#1696 | FC_SEC_28-31 / fc-sec-28..31 | S9; S10 F1; S10 F2; S10 F3-F4 |
| Cheat sheets | #1697 | - | two main sheets + options account chart |
| Launch | #1698 | - | flags, nav, sitemap, guide link, QA |
