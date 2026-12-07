# Driver permit pipeline

Setup #1163; master plan #1161. Research: `docs/drivers-permit-research.md` (#1162).
The driver permit (DMV written knowledge test) is the first exam on the shared exam engine
(`site/content/fields.json`, redesign #1123): a config entry plus question banks, no new template.
It is hidden (`"live": false`) until launch #1205. Field: Transportation (name-only byline).

## Banks (identical copies in `question-bank/` and `site/data/`)

| Bank | File | IDs | Headers |
|---|---|---|---|
| National | `DP_General_Bank.csv` | `DP-001` ... one sequence | `ID, Batch, Line, Section, Question, Choice A-D, Answer, Explanation, Source, Source URL, Source Type, Image, Image Alt` |
| State | `DP_State_Questions.csv` | `DP-CA-001` ... per state | `ID, State, Topic, Question, Choice A-D, Answer, Explanation, Source, Source URL, Source Type, Image, Image Alt` |
| National cards | `DP_Cards.csv` | `FC-DP-001` | standard general card headers; Line `Drivers Permit`; Topic = a national `Section` |
| State cards | `DP_State_Cards.csv` | `FC-DP-CA-001` | standard state card headers; Topic = a state topic in the state bank |

Incoming files always add an empty `Reviewed` column at the end (canonical banks omit it).

## Incoming files and branches

| Item | File in `incoming/` | Branch |
|---|---|---|
| National batch N | `DP_General_N.csv` | `dp-general-N` |
| State wave N | `DP_Wave_N_<ST-ST>.csv` | `dp-wave-N-<st-st>` |
| National cards N | `FC_DP_N.csv` | `fc-dp-N` |
| State cards wave N | `FC_DP_Wave_N_<ST-ST>.csv` | `fc-dp-wave-N-<st-st>` |

`scripts/status.py` counts `dp-` and `fc-` branches as content PRs. Validator, duplicate scan, merger and
`scripts/ci_fixtures.py` (slow fixture `test_dp.py`) all read the registry in `scripts/banks.py`.

## Row rules

- National rows: `Line` is `Drivers Permit`, `Batch` equals N in the file name, and `Section` is one of
  `Regulatory signs`, `Warning and guide signs`, `Signals and markings`, `Safe driving` (the exam's
  sections in `fields.json`; `banks.DP_SECTIONS` must match). Only facts true in every state: signs,
  signals and markings cite the FHWA MUTCD 11th edition with Revision 1
  (https://mutcd.fhwa.dot.gov/kno_11th_Editionr1.htm plus the chapter PDF); safety facts cite NHTSA or FHWA.
- State rows: `Topic` is a plain topic from the state's own manual (e.g. `Right of way`, `Alcohol and
  drugs`); `State` matches the ID and the file name. Use the state's own numbers. Cite the current
  official driver manual section or vehicle code section on the state's own site.
- `Image` / `Image Alt` (optional, #1164): `Image` is a lower-case file name in `site/src/q-img/`
  (svg, png or webp, at most 100 KB), served from `/assets/q-img/`. A row with an image must have alt
  text, and alt text needs an image. Add the file in the same PR and list it in
  `site/src/q-img/SOURCES.md`. The alt text describes the sign without giving away the answer. The quiz
  and the answer review show the image above the question; flashcard banks take the same two columns and show the
  image on the card (#1226, rules in docs/workflow/flashcards.md).
- Source Type: `Statute`, `Regulation`, `Official guidance`, or `Secondary - <gap>` (hidden).
  Original questions, plain ASCII, one correct answer.

## Per-state exam facts

`site/content/permit_exams.json` (from research #1162) has one entry per state plus DC. `fields.json`
points at it (`state_facts`), and `site/fields.py` checks it on every build. For each state page:

- A full practice exam has the state's own question count, with `national_share` (25) percent from the
  national bank (spread across the four sections, largest remainder) and the rest from the state's bank.
  Example: Florida 50 questions -> 13 national + 37 state; passing score 80 percent.
- A state with no published count falls back to the exam's `facts` (40 questions: 10 national, 30 state).
- "At a glance" shows the state's own count, passing rule, time limit and agency, and links the state's
  official page; the hub page says each of these is set by the state.
- Fill a null only from an official page, normally when that state's wave starts.

Notes from the research: New Hampshire issues no learner's permit (the knowledge test is for the license;
wave #1191), and Idaho under-17 applicants take the test at the license stage (wave #1190).

## Checks

    python3 scripts/validate_wave.py
    python3 scripts/check_duplicates.py
    python3 scripts/test_dp.py
    cd site && python3 build.py   (then delete site/dist)

`scripts/test_dp.py` covers the registry, validator and merger, card names, the per-state facts file and
a hidden fixture build (pages noindex, out of the sitemap and nav; Florida, California and New York specs;
question images copied and broken images stopping the build). `scripts/test_question_images_browser.cjs`
checks the image in the quiz and review (browser-regressions fixture step, built by
`python3 scripts/test_dp.py --browser-fixture DIR`). `scripts/test_dp_site.py` covers the site section (#1204):
the Transportation field page, crumbs, the remembered-state links, state cards, deck, glossary and cheat sheet,
all hidden before launch and all published by the one `live` flag.

## Hidden until launch

While `live` is false, an exam with questions is built noindex, out of the sitemap and unlinked (shared
engine rule, #1131); with empty banks nothing is built. The site section (#1204) previews the same way:
`transportation.html` (Transportation -> Driver's permit -> state), `flashcards/drivers-permit.html` (state decks
from `DP_State_Cards.csv`), `glossary/drivers-permit.html` and the cheat sheets in `cheat_sheets.json` /
`cheat_topics.json` are built noindex and left out of the hubs, nav and sitemap. A preview cheat sheet that lists
a card still waiting in `incoming/` is skipped with a build note; once live, that stops the build. Launch #1205
flips `live` in one PR after the gate there; that one flag publishes the field page, exam, deck, glossary and sheets. Preserve `ads.txt`, the AdSense loader and hidden empty ad placeholders. Never commit `site/dist/`.
