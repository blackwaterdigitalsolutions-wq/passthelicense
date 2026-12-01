# Real estate pipeline

Setup #898; master plan #846. Research and plan: `docs/real-estate-research.md`.
Scope decided by Trevor 2026-11-29: salesperson (entry-level) exams only, broker
later; launch with the national bank plus TX, FL and CA. Extends the shared
pipeline (`scripts/banks.py` registry); nothing here publishes anything.
Launch is #919, behind `REAL_ESTATE_LIVE = False` in `site/build.py`.

## Banks (identical copies in `question-bank/` and `site/data/`)

| Bank | File | IDs | Headers |
|---|---|---|---|
| National | `RE_General_Bank.csv` | `RE-001` ... one sequence | `ID, Batch, Line, Section, Question, Choice A-D, Answer, Explanation, Source, Source URL, Source Type, Pearson Section, PSI Section` |
| State | `RE_State_Questions.csv` | `RE-TX-001` ... per state | `ID, State, Topic, Question, Choice A-D, Answer, Explanation, Source, Source URL, Source Type, Pearson Section, PSI Section` |
| National cards | `RE_Cards.csv` | `FC-RE-001` | standard general card headers; Line `Real Estate`; Topic = a national `Section` |
| State cards | `RE_State_Cards.csv` | `FC-RE-TX-001` | standard state card headers; Topic = a state topic in the state bank |

Incoming files always add an empty `Reviewed` column at the end (canonical
banks omit it).

## Incoming files and branches

| Item | File in `incoming/` | Branch |
|---|---|---|
| National batch N | `RE_General_N.csv` | `re-general-N` |
| State wave N | `RE_Wave_N_<ST-ST>.csv` | `re-wave-N-<ST-ST>` |
| National cards N | `FC_RE_N.csv` | `fc-re-N` |
| State cards wave N | `FC_RE_Wave_N_<ST-ST>.csv` | `fc-re-wave-N-<ST-ST>` |

`scripts/status.py` counts `re-` and `fc-` branches as content PRs (there is no
cap on them, Trevor 2026-11-30). Validator, duplicate scan, merger, `wave_context.py --exam RE`,
`check_sources.py` and `status.py` all read the registry.

## Row rules

- National rows: `Line` is `Real Estate`, `Batch` equals N in the file name,
  `Section` is a plain topic label (this is the card Topic list), and BOTH
  outline tags are required. `Pearson Section` is I-VIII and `PSI Section`
  is I-XI, from the two vendor outlines in `site/realestate.py` (a question that
  one vendor folds into another section still gets the closest section for each).
- State rows: both outline columns stay blank; `Topic` is the state's own
  portion section; `State` matches the ID and the file name.
- Source Type: `Statute`, `Regulation`, `Official guidance`, or
  `Secondary - <gap>` (hidden). Federal topics cite HUD, CFPB, EPA, IRS,
  eCFR or US Code pages; state facts cite the state statute or commission.
  A national general principle may cite a vendor outline only for what the
  outline states. Original questions, plain ASCII, one correct answer.

## Exam definitions

`site/content/real_estate_exams.json` holds one entry per jurisdiction (50
states plus DC): entry license name, vendor, exam shape (national + state or
single state exam), scored counts, time, passing rule, fee, official source
and notes. Blank means not verified yet; fill a blank only from an official
page when that state's wave starts. A vendor may be set only with
`vendor_status` `confirmed` and an HTTPS source (`site/realestate.py` rejects
anything else, and `site/build.py` runs that check on every build).
Seventeen states are listed on a secondary source as PSI only; they stay blank
until confirmed.

Practice exam (built with #918): 80 scored national questions in the vendor's
section mix. `realestate.section_mix('Pearson VUE')` returns the published
counts (11/9/11/16/10/9/7/7); `section_mix('PSI')` converts the PSI percents
with largest-remainder rounding (8/4/6/8/15/10/6/2/5/10/6). CA, FL and NY use
their own single-exam definitions instead.

## Checks

    python3 scripts/validate_wave.py
    python3 scripts/check_duplicates.py
    python3 scripts/test_re.py
    python3 scripts/test_cards.py
    cd site && python3 build.py   (then delete site/dist)
    node scripts/test_re_browser.cjs   (fixture served on port 8769)

`scripts/test_re.py` also builds the site with and without populated RE banks
and checks that nothing changes while the section is hidden.

## Hidden until launch

The RE banks are never read as insurance rows (`site/build.py` skips `RE_*`
files). The section is built (#918) but nothing of it exists in a normal build
while `REAL_ESTATE_LIVE` is False: no page, nav link, sitemap entry or quiz
asset. #919 flips the switch. Preserve `ads.txt`, the AdSense loader and hidden
empty ad placeholders. Never commit `site/dist/`.

## Site section (#918)

Preview the section locally, as if live but noindex and out of the sitemap:

    cd site && PTL_PREVIEW_RE=1 python3 build.py   (then serve site/dist)

or `python3 scripts/test_re.py --browser-fixture DIR` (builds DIR/site/dist).

| Page | Path |
|---|---|
| Real estate hub | `real-estate.html` |
| National practice exam | `real-estate-practice-test.html` (`?state=TX` picks the vendor) |
| State pages | `real-estate/<state>.html`, one per state with questions and an exam definition |
| Flashcards / glossary | `flashcards/real-estate.html`, `glossary/real-estate.html` |

- State pages appear on their own once a state has questions and its
  definition has a license name, shape and confirmed vendor
  (`realestate.done_states`).
- National questions ship once in `assets/q-real-estate.js` with both outline
  sections (`sec` = Pearson VUE, `ps` = PSI); `site/src/re-vendor.js` picks the
  reader's vendor before the quiz starts. State files are
  `assets/q-real-estate-<st>.js`.
- Full exams use the state's own counts from `real_estate_exams.json`
  (`realestate.state_spec`): national mix for the vendor (PSI 100-question
  portions for IL and WA) plus the state portion, or the single state exam for
  CA and FL. A state with no verified scored count (NY) gets practice sets only.
  GA's national count is not in its bulletin, so its full set uses the standard 80
  and the page says so.
- Browser check: `scripts/test_re_browser.cjs` against the fixture (CI step
  "Real estate preview browser fixture").
