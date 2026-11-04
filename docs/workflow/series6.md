# Series 6 pipeline

Status: Series 6 is LIVE since 2026-10-24 (PR #476, Trevor's explicit
go; 254-question bank). The setup description below is the record of
how it shipped.

Setup issue: #421. Master: #46. Read WORKFLOW.md and the agent notes first.

## Files and order

- Banks: question-bank/S6_Bank.csv and site/data/S6_Bank.csv; keep them identical.
- Incoming batch N: incoming/S6_Batch_N.csv on s6-batch-N.
- IDs: S6-001 onward, a single sequence across all functions. Read the live bank
  and open batches before assigning IDs. Never reserve ranges from issue counts.
- Headers, exactly: ID, Batch, Line, Section, Question, Choice A, Choice B,
  Choice C, Choice D, Answer, Explanation, Source, Source URL, Source Type, Reviewed.
  Canonical banks omit Reviewed; incoming leaves it empty.
- Batch is the positive integer N from the filename. Line is Series 6. Section
  is F1, F2, F3 or F4. Source Type is Statute, Regulation, Official guidance,
  or Secondary - followed by the verification gap. Secondary rows stay hidden.
  All rule-based facts need a pinpoint official source and an HTTPS Source URL.
- Work #422 through #427 in order, after #421 merges and Muse confirms the
  watcher can run scripts/merge_wave.py with S6_Batch_N.csv. The merger validates,
  preserves citations in both banks and archives the batch. No watcher scheduling
  or production deployment is claimed by the setup PR.

## Exam definition and publishing

site/content/exams.json has a separate securities_defs collection. This supplies
the non-state exam path without changing the insurance exam/state pipeline. The
S6 registry entry is the first user of sourced general-bank support; future
securities setups can extend it without depending on Series 7 content.

Verified 2026-10-23 against FINRA's Series 6 exam page and content outline:

- https://www.finra.org/registration-exams-ce/qualification-exams/series6
- https://www.finra.org/sites/default/files/Series_6_Content_Outline.pdf (page 2)

The exam definition records 50 scored questions, five additional unscored items,
90 minutes, a passing score of 70 and the SIE corequisite. F1/F2/F3/F4 scored
allocations are 12/8/25/5. Short labels in our UI summarize the official functions;
the linked outline provides the full wording. Passing uses equating, so a raw
practice percentage must never be presented as an equivalent scaled score.
Keep within Series 6's permitted activities; outline discussion of an underlying
security does not authorize a representative to sell that security directly.

The live flag defaults to false. The bank contains headers only in setup. No
Series 6 page, question asset, resume route or available exam card is emitted
until live is true and verified rows exist. Enable publication only in a reviewed
follow-up after content is ready; never publish synthetic test rows. Existing
insurance cards and the Series 6 coming-soon card remain available during setup.

Full weighted sets take 12/8/25/5 without replacement. When any function is too
thin, the full-set option is disabled; shorter general practice is still possible.
The full practice allowance is 90 minutes for 50 scored practice questions and
omits unscored items. Short sets use a clearly labeled proportional allowance.
Result review preserves sources and reports scores by function.

## Checks

Run status.py --guard, validate_wave.py, check_duplicates.py, test_securities.py,
test_securities.cjs, the existing insurance regression checks and the site build.
For browser validation, test_securities.py --browser-fixture DIR creates a complete
temporary test site with synthetic rows; serve DIR/site/dist locally and run
test_securities_browser.cjs with PTL_TEST_ORIGIN. Never add that directory to git.
The fixture exercises weights, timer, resume, results, citations and thin pools.

Muse reviews sources and merge support before batch 1. Authors never merge their
own PRs. Preserve ads.txt, the AdSense loader and hidden empty ad placeholders;
never commit site/dist/.
