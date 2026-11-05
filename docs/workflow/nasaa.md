# NASAA shared-bank pipeline

Setup #752; master #47. Read WORKFLOW.md and agent notes first. The starter
pack is a research/reuse aid; this file records setup decisions (U1-U21).
No NASAA question/card authoring until setup merges AND Muse confirms #769.
Setup neither changes watcher scheduling nor publishes an exam.

## Verified exam contract (2026-11-05)

| Exam | Scored | Pretest | Minutes | Correct to pass | Fee | Section draws |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Series 63 | 60 | 5 | 75 | 43 | $147 | I-VIII: 3/3/7/8/5/7/12/15 |
| Series 65 | 130 | 10 | 180 | 92 | $187 | I-IV: 20/32/39/39 |
| Series 66 | 100 | 10 | 150 | 73 | $177 | I-IV: 8/17/30/45 |

Sources checked directly: NASAA's current linked test specifications,
effective June 12, 2023; exam overview pages; NASAA Exam FAQs; FINRA's
Series 66 page (fallback for an intermittently blocked NASAA 66 overview).

- https://www.nasaa.org/exams/general-exam-information/series-63-exam-content-outline/
- https://www.nasaa.org/exams/general-exam-information/series-65-exam-content-outline/
- https://www.nasaa.org/exams/general-exam-information/series-66-exam-content-outline/
- https://www.nasaa.org/wp-content/uploads/2023/02/Series-63-Outline-June-2023.pdf
- https://www.nasaa.org/wp-content/uploads/2023/02/Series-65-Outline-June-2023.pdf
- https://www.nasaa.org/wp-content/uploads/2023/02/Series-66-Outline-June-2023.pdf
- https://www.nasaa.org/exams/exam-faqs/
- https://www.finra.org/registration-exams-ce/qualification-exams/series66

Use raw correct-count requirements, not rounded percentages. In particular
43/60 is about 71.67%, not an exact 72% threshold. NASAA's FAQ expressly
states the Series 65 requirement is a correct count, not a percentage.
Config retains passing_score for the shared UI contract but passing_count
drives NASAA full-practice feedback. A short/scoped set receives no
full-exam passing verdict. A practice result never guarantees an exam result;
do not copy the FINRA equated-score explanation into NASAA copy.

Candidates need no sponsor to sit these exams. Series 7 is a corequisite
for Series 66; either exam can be taken first. NASAA's FAQ also requires a
valid SIE and Series 7 when registering via Series 66. Passing alone is not
registration; state requirements, validity and exemptions still apply.
The future paths guide (#770) must cite these official pages and distinguish
the two exam paths from permission to transact business. Fees and times are
comparisons, not a claim that every state requires the same path.

Time-sensitive authoring notes from those current pages:

- NASAA says adviser-advertising model-rule amendments adopted in May 2026
  will enter exam questions in early 2027, with the exact date still to be
  announced. Recheck before writing the affected ethics/marketing material;
  distinguish law effective dates from exam incorporation. Do not silently
  teach a future exam assumption as current or preserve obsolete law.
- NASAA's announced January 4, 2027 retake change applies to new enrollment
  windows and differs from FINRA qualification-exam announcements. Recheck
  the FAQ before adding retake text; setup adds no retake FAQ to public pages.

## One physical question bank, three independent mappings

Banks: question-bank/NASAA_Bank.csv and site/data/NASAA_Bank.csv, identical.
Registry prefix NASAA only (one all_banks entry); Line NASAA; Section Shared.
IDs NASAA-001 onward, one continuous sequence across batches and exams.
Incoming batch N: incoming/NASAA_Batch_N.csv; branch nasaa-batch-N.
Exact canonical headers:

    ID, Batch, Line, Section, Question, Choice A, Choice B, Choice C, Choice D, Answer, Explanation, Source, Source URL, Source Type, Exams

Incoming adds Reviewed as the final column, left empty. Positive integer
Batch matches filename N. The shared Section value never determines a draw;
the required Exams mapping does. Example:

    S63=III; S65=IV; S66=IV

Only S63, S65, S66 with their valid Roman section keys are accepted. Each
exam occurs once; empty parts, bare numeric tags, duplicate exams, unknown
exams and sections fail closed. Do not tag a row for an exam whose outline
does not cover its fact. A shared row is stored once and may be selected
once in a set; the site converts its Line/Section into that exam's own
display line and mapped section. Independent exam assets, history keys,
question content stamps and resume routes prevent cross-exam reinterpretation.
The home resume index retains all live exam memberships for each shared ID.

### Outline section map for authors

Series 63: I advisers; II adviser representatives; III broker-dealers;
IV broker-dealer agents; V securities/issuers; VI remedies/administrator;
VII customer/prospect communications; VIII ethics/obligations.
Series 65/66: I economics/business information; II investment vehicles;
III client recommendations/strategies; IV laws/regulations/ethics.
Exact labels and draw counts live in site/content/exams.json.

| Batch | S63 section possibilities | S65 / S66 section possibilities |
| --- | --- | --- |
| 1: definitions/administrator | I-VI, based on the precise fact | IV |
| 2: person registration | I-IV; S63 adviser/IAR coverage is narrower | IV; S65 BD/agent coverage is narrower |
| 3: securities registration | V | IV |
| 4: powers/remedies | VI (or V for securities enforcement) | IV |
| 5: BD/agent ethics | VII or VIII | IV, only facts covered by that outline |
| 6: adviser ethics | VII/VIII only where S63 supports the particular fact; otherwise omit S63 | IV |
| 7: federal adviser law | Normally omit S63 | IV |
| 8: economics/business | Omit S63 | I; S66 economics coverage is narrower |
| 9-10: vehicles | Omit S63 | II |
| 11: recommendations | Omit S63 | III |

This is a placement guide, not blanket approval for every row/tag. In
particular S63 VII needs explicit communications coverage; do not fill all
ethics rows into VIII and leave the full set impossible. Detailed mapping
and source verification is the author/reviewer duty.

## Sources and Uniform Securities Act version

NASAA's current FAQ says the exams test the 1956 USA as amended by NASAA,
plus NASAA statements of policy and model rules. It does not announce a
switch to USA 2002. Baseline official text:
https://www.nasaa.org/wp-content/uploads/2021/10/1956-Uniform-Securities-Act-with-NASAA-Updates-and-Commentary.pdf

Use a pinpoint citation naming the version/provision. Other USA versions
are not interchangeable exam defaults. A specific state's enactment may be
cited from its official legislature/regulator under WORKFLOW.md's official
state-source rule, but explicitly scope such a question and verify it fits
the exam outline. Do not substitute a state's variation for the NASAA model
baseline. Use applicable official federal sources for federal questions.

Allowed sourced types: Statute, Regulation, Official guidance; or
Secondary - <specific gap>. Secondary stays hidden and never satisfies
section readiness. Reuse source research, never existing question wording.
The existing duplicate scanner groups by bank; authors must also manually
keyword-check NASAA rows against SIE, S6 and S7. Record that cross-bank
originality review in each PR. Outline inclusion alone does not prove a rule.

## Shared cards and global batch slots

Audit on setup's pinned main: 481 SEC cards, ZERO S63/S65/S66 tags. No
existing NASAA tags need migration before enabling strict section checks.
Definitions/sources are rechecked before reuse; this zero-tag audit is not
an approval of prospective term placement. Preserve all other exam tags.

Canonical card mirrors remain SEC_Cards.csv. Card Exams uses the same Roman
section keys, e.g. SIE=2; S7=F3; S65=II; S66=II. Existing IDs use:

    python3 scripts/retag_cards.py --id FC-SEC-NNN --exam S65 --section II

Dry run first; --write changes both local mirrors for a reviewed PR. This
is tag-only reuse, not an importer upsert: preserve every other field and
exam tag. Meaningful definition/source changes require their own scoped
review. Incoming rows remain append-only, with no existing terms/IDs.

Archive uses global FC_SEC_1 through FC_SEC_15; incoming was empty and no
open PRs reserved later slots at setup. Allocate and RECHECK before claim:

| Coverage task | Global new-card file | Branch | Matching questions |
| --- | --- | --- | --- |
| #764 | incoming/FC_SEC_16.csv | fc-sec-16 | #753-#754 |
| #765 | incoming/FC_SEC_17.csv | fc-sec-17 | #755-#756 |
| #766 | incoming/FC_SEC_18.csv | fc-sec-18 | #757-#758 |
| #767 | incoming/FC_SEC_19.csv | fc-sec-19 | #759-#760 |
| #768 | incoming/FC_SEC_20.csv | fc-sec-20 | #761-#763 |

Read current banks/pending work for next FC-SEC ID; no ID ranges reserved.
Around 250 useful terms across these tasks includes reuse, not 250 new
terms or 250 automatically valid terms per exam. Report per-exam coverage.

## Publishing and routes

All three live and flashcards_live pairs are false. One coordinated launch
#773 after all exam pools and card coverage are ready; changing to a stagger
requires a recorded owner decision. Flags are still independently evaluated
per exam: a shared card may appear in a live exam while remaining absent
from a hidden exam's deck/filter. Each pair must be true to publish practice
and cards; mismatched flags fail closed. There are no NASAA preview routes
or card/question assets while hidden, even if a bank gains reviewed rows.
Other live exams remain unchanged.

| Type | Contract |
| --- | --- |
| Practice | series-63-practice-test.html, series-65-practice-test.html, series-66-practice-test.html |
| Sections | topics/{exam-slug}-{slugified section name}.html (existing securities pattern) |
| Cards | flashcards/{exam-slug}.html |
| Glossary | glossary/securities.html, separate S63/S65/S66 filters |

Study routes require at least that section's scored draw in verified rows.
Thin sections get no study route/next link/resume entry; full sets disable
instead of borrowing. Short exam-mode sets use a clearly labeled proportional
allowance; full scored practice uses the real duration but omits pretest items.
Hub/guide presentation #770, section enhancements #771 and links #772 follow
this setup; do not duplicate #750's separate Series 65/66 discovery work.

## Validation and review

Run status.py --guard before content work (Trevor may override the cap for
an authorized run), validate_wave.py, check_duplicates.py, test_nasaa.py,
test_securities.cjs, existing securities/cards/insurance regressions and
the full build. test_nasaa.py --browser-fixture DIR builds a temporary site;
serve DIR/site/dist and run test_nasaa_browser.cjs with PTL_TEST_ORIGIN.
Fixtures never enter production banks. CI covers the new Python/JS/browser
fixtures. Standard merge_wave.py recognizes NASAA_Batch_N.csv, preserves
Exams in both mirrors and archives it once; numeric file ordering is reused.

Muse #769 must confirm actual watcher recognition and reviewed card retags
on the setup PR before authors begin. Do not treat local fixtures as a
production watcher/deployment confirmation. Authors never merge their PRs.
Preserve ads.txt, AdSense loader and empty hidden slots; never commit dist.
