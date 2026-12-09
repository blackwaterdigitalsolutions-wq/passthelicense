# CDL pipeline

Setup #1348; master plan #1334. Research: `docs/cdl-research.md` (#1347).
The commercial driver's license (CDL) knowledge tests run on the shared exam engine
(`site/content/fields.json`): eight national exam entries, one per test, that share one question bank
and one card bank. All eight are hidden (`"live": false`) until launch: core tests at #1365
(General Knowledge, Air Brakes, Combination), endorsements at #1377. Field: Transportation (name-only byline).

## The eight tests

| Test (`Section`) | Exam slug | Scored questions | Launch |
|---|---|---|---|
| General Knowledge | `cdl-general-knowledge` | 50 | #1365 |
| Air Brakes | `cdl-air-brakes` | 25 | #1365 |
| Combination | `cdl-combination` | 20 | #1365 |
| Doubles/Triples | `cdl-doubles-triples` | 20 | #1377 |
| Tank | `cdl-tank` | 20 | #1377 |
| HazMat | `cdl-hazmat` | 30 | #1377 |
| Passenger | `cdl-passenger` | 20 | #1377 |
| School Bus | `cdl-school-bus` | 20 | #1377 |

Lengths are the standard AAMVA test lengths most states publish; the pass mark is 80 percent on every test
(49 CFR 383.135). States that differ (Michigan's 70-question Group A General Knowledge, Wisconsin's
25-question School Bus test, Texas's own Commercial Rules test) are noted in `cdl_exams.json` and get
their own questions or cards, not their own exams.

Each entry has `"bank_section"`: it draws only that Section's rows from `CDL_General_Bank.csv`, and its
flashcard deck keeps only cards whose Topic is that test. `site/fields.py` checks that the eight share one
prefix and bank with a different `bank_section` each, and a row whose Section is not one of the eight
stops the build. `banks.CDL_SECTIONS` must match the eight `bank_section` values (`scripts/test_cdl.py`).

## Banks (identical copies in `question-bank/` and `site/data/`)

| Bank | File | IDs | Headers |
|---|---|---|---|
| Questions | `CDL_General_Bank.csv` | `CDL-001` ... `CDL-999`, then `CDL-1000` ... (four digits, no leading zero); one sequence for all eight tests | `ID, Batch, Line, Section, Question, Choice A-D, Answer, Explanation, Source, Source URL, Source Type, Image, Image Alt` |
| Cards | `CDL_Cards.csv` | `FC-CDL-001` | standard general card headers plus `Image, Image Alt`; Line `CDL`; Topic = one of the eight tests |

There is no state question bank and no state card deck: state rules are facts, not questions.
Incoming files always add an empty `Reviewed` column at the end (canonical banks omit it).

## Incoming files and branches

| Item | File in `incoming/` | Branch |
|---|---|---|
| Question batch N | `CDL_General_N.csv` | `cdl-general-N` |
| Card batch N | `FC_CDL_N.csv` | `fc-cdl-N` |

Cut each branch fresh from `origin/main` and never merge an earlier batch branch into it (see the content
branch rules in `WORKFLOW.md`; `scripts/check_pr_scope.py` fails a batch PR that changes anything else).

`scripts/status.py` counts `cdl-` and `fc-` branches as content PRs. The validator, duplicate scan, merger and
`scripts/ci_fixtures.py` (slow fixture `test_cdl.py`) all read the registry in `scripts/banks.py`.
Card Topics must already be used as a Section in the question bank, so cards for a test follow its questions.

## Row rules

- `Line` is `CDL`, `Batch` equals N in the file name, `Section` is one of the eight tests above.
- Write every question, card and image in our own words. The AAMVA model CDL manual is copyrighted and licensed
  to the states: never copy its text, tables or figures.
- Source, most specific first: a 49 CFR section (eCFR link, e.g.
  `https://www.ecfr.gov/current/title-49/section-383.111`); otherwise FMCSA or PHMSA guidance; otherwise the
  state-hosted AAMVA manual, Indiana BMV copy dated September 9, 2022 (`https://in.gov/bmv/files/cdl-manual.pdf`),
  cited by section and page, e.g. `CDL Manual 5.3.1, page 5-6`.
- Source Type: `Regulation` (49 CFR) or `Official guidance` (FMCSA, PHMSA, state manual);
  `Secondary - <gap>` keeps a row hidden. List each gap for Muse in a PR comment.
- Only facts true in every state. A state-only rule belongs in `cdl_exams.json`, not the bank.
- Images (optional): same rules as the driver permit (`docs/workflow/drivers-permit.md`): a lower-case file in
  `site/src/q-img/`, at most 100 KB, listed in `site/src/q-img/SOURCES.md`, alt text that does not give away
  the answer. Draw our own; do not trace manual figures.
- Plain ASCII, one correct answer, answer letters balanced, the correct choice not the longest too often.

## State facts and the family

`fields.json` has a `families` entry, `cdl`, that groups the eight tests and points at
`site/content/cdl_exams.json` (research #1347): one entry per state plus DC with the CLP rules (age, validity,
fee, holding period), test lengths and languages where the state publishes them, the state manual and official
page, sources, and gaps. A `federal` block holds the rules that apply everywhere. `site/fields.py` checks the
file on every build (51 entries, agency, https official page and sources, plain ASCII). Fill a null only from an
official page.

## Site section (#1364)

- Hub `cdl-practice-tests.html`: links to every CDL test that has questions, the "Which tests do you need?" chart
  (the `hub` block of `cdl_exams.json`: license rows, endorsement rows, sources), the state grid and the federal block.
  Chart rows may only name the family's own exams (`site/fields.py` checks).
- State pages `states/<state>-cdl-requirements.html`: the state's non-null facts, manual link, official page,
  sources, links to the tests and the federal block. Nulls are left off, never shown as guesses.
- The eight test pages show `Transportation / CDL / <test>` in the breadcrumb.
- Hidden (noindex, out of the sitemap, not linked) until the family's `live` flag is set. Once live, the field page,
  exams page and footer show one CDL card or link to the hub instead of eight separate tests.

## Cheat sheets (#1363, #1376)

One main sheet per test in `site/content/cheat_sheets.json`, keyed by the test slug (`cdl-general-knowledge`), plus
topic sheets in `site/content/cheat_topics.json` whose slug starts with the test slug
(`cdl-general-knowledge-which-cdl`). Every entry and figure cites cards whose Topic is that test. While the family is
hidden, a sheet builds as a preview (noindex, unlinked) once all its cards are in the deck; until then the build skips
it. `scripts/test_cdl.py` checks the sheets against the deck either way: a cited ID not merged yet must come after the
last merged card. The fixture builds drop the real CDL sheets. At launch, add the slugs to `SHEETS` in
`scripts/test_cheat_sheets_browser.cjs` and drop the CDL skip in `scripts/test_cheat_topics.py`.

## Checks

    python3 scripts/validate_wave.py
    python3 scripts/check_duplicates.py
    python3 scripts/test_cdl.py
    cd site && python3 build.py   (then delete site/dist)

`scripts/test_cdl.py` covers the registry, the validator and merger, card names, section filtering for
questions and cards, the registry's rejections, the family facts file and a hidden fixture build (eight pages
noindex, out of the sitemap and nav, each with only its own test's questions and cards).
