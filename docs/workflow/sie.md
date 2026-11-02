# SIE pipeline

Setup #568; master #44. Extend the shared Series 6 pipeline; do not rebuild it.
Read WORKFLOW.md and agent notes before starting. Muse must confirm watcher
recognition of SIE_Batch_N.csv and the reviewed tag-update path on the setup PR
before content starts. This setup does not schedule a watcher or publish SIE.

## Exam contract

- Banks: question-bank/SIE_Bank.csv and site/data/SIE_Bank.csv, identical.
- incoming/SIE_Batch_N.csv on sie-batch-N; positive integer Batch N; Line SIE;
  Section 1, 2, 3 or 4. IDs SIE-001 onward in one sequence across sections.
- Headers: ID, Batch, Line, Section, Question, Choice A, Choice B, Choice C,
  Choice D, Answer, Explanation, Source, Source URL, Source Type, Reviewed.
  Incoming leaves Reviewed empty; canonical banks omit it.
- Run batches #569-#575 in order after setup merges and watcher confirmation.
  Verify next IDs against live, incoming and open work; targets reserve no IDs.
- Source Type: Statute, Regulation, Official guidance, or Secondary - <gap>.
  Secondary stays hidden. Cite exact official text with pinpoint Source and an
  HTTPS Source URL; recheck effective dates. Original questions, ASCII only.
- Registry discovery supplies validation, merge/archive, duplicate and source
  scanning. Full sets never borrow from a thin section. Run the status guard,
  validator, duplicate checks, relevant regressions and build before PRs.

Verified 2026-10-27 from FINRA's current exam page and the outline linked there:

- https://www.finra.org/registration-exams-ce/qualification-exams/securities-industry-essentials-exam
- https://www.finra.org/sites/default/files/2025-10/SIE_Content_Outline.pdf (page 2)

75 scored plus five unscored items, 105 minutes, passing score 70, fee $100.
Full practice uses 75 scored questions, excludes the five pretest items and
selects sections 1/2/3/4 in counts 12/33/23/7 without replacement. Short timed
sets use a labeled proportional allowance (84 seconds per question). A raw
practice percentage is not FINRA's equated score. The SIE needs no firm
sponsorship; candidates must be at least 18. Passing alone does not authorize
registration or securities business; the corresponding qualification exam
and firm association are also required.

## Publishing and reuse

SIE is live following the approved coordinated launch #584 (PR #613) and
post-launch QA #585. Both live and flashcards_live are true on main; practice,
flashcards and the SIE securities glossary filter are published together.
Keep both flags in sync. See #584 for the completed readiness decision,
including the actual question count against the original target.

For a reviewed rollback, set both flags false together. That hidden state
suppresses public SIE quizzes, question assets, resume routes and available
exam cards. Shared SIE-tagged cards still build a noindex preview deck, with
no public discovery or SIE glossary filter. scripts/test_sie.py checks both
the live build and this hidden rollback path.

Use numeric SIE sections in the existing functions mapping; section_label
controls SIE's section wording without changing Series 6's job functions.
History supports the SIE line; insurance state controls never apply.

## Shared card batches and existing tags

At the setup audit, SEC_Cards.csv had 250 cards; 233 carried valid SIE tags:
section 1 has 10, section 2 has 89, section 3 has 134, section 4 has 0. This is a
structural audit, not a source/outline-placement approval. Content authors must
check relevance and cover gaps rather than duplicate these cards to meet counts.

After checking main's archive, incoming and open PRs on 2026-10-27, slots 1-5
are used by Series 6; allocate these new global securities batch numbers:

| SIE coverage task | New cards file | Branch | Section |
| --- | --- | --- | --- |
| #576 | incoming/FC_SEC_6.csv | fc-sec-6 | 1 |
| #577 | incoming/FC_SEC_7.csv | fc-sec-7 | 2 |
| #578 | incoming/FC_SEC_8.csv | fc-sec-8 | 2 |
| #579 | incoming/FC_SEC_9.csv | fc-sec-9 | 3 |
| #580 | incoming/FC_SEC_10.csv | fc-sec-10 | 4 |

Recheck allocation before claiming because other securities plans share it.
New IDs continue FC-SEC-NNN across every securities exam. Card authoring uses
docs/workflow/flashcards.md and stays under the shared content-PR cap.

Incoming card files are append-only and must never contain existing IDs/terms.
For a genuinely needed tag correction on an existing card, use:

    python3 scripts/retag_cards.py --id FC-SEC-001 --exam SIE --section 3

Dry run is the default. After checking the current outline and exact official
source, add --write to update both local bank mirrors, preserving IDs, other
exam tags, term, definition, aliases, related links and sources. Repeated --id
can apply the same exam/section to multiple existing cards. The helper rejects
unknown IDs, invalid sections and mismatched mirrors. It does not commit,
publish or import anything. It does not change definitions or repair citations.

Ship the reviewed tag change in the matching coverage task's PR: both canonical
SEC_Cards.csv copies plus its new incoming file if new terms are needed. A task
fully covered by reuse may contain only the necessary mirrored tag changes and
its documented coverage report. This is the explicit exception to the incoming-
file-only card rule; it is not an importer upsert. Muse verifies source/outline
placement and the diff before merging. An already correct tag needs no edit.

## Checks

Section study pages (#582) use the shared securities threshold: a section
needs at least its scored allocation (12, 33, 23 or 7 verified rows). Secondary
rows do not count. Only eligible sections receive routes, hub/topic links and
resume entries; the next-section link skips thin sections. The SIE live flag
still gates all question routes and assets, including these section pages.

python3 scripts/test_sie.py, python3 scripts/test_securities.py,
node scripts/test_securities.cjs, python3 scripts/test_cards.py,
python3 scripts/test_flashcards.py, insurance regressions and full site build.
The normal Series 6 browser fixture now includes a temporary live SIE bank;
its browser suite checks both exams, including SIE timer/resume/results/thin
pools/citations. Fixtures stay outside the working repository. CI runs the new
Python tests in validate-waves.yml and the existing securities browser job.

Preserve AdSense, ads.txt and hidden empty ad placeholders. Never commit dist.
