# NMLS SAFE MLO pipeline

Setup #1461; master plan #1458. Research: `docs/mlo-research.md` (#1460). Outline watch: #1459.
The SAFE Mortgage Loan Originator test runs on the shared exam engine (`site/content/fields.json`) as one
national exam, `nmls-safe-mlo`, under the Mortgage field (name-only byline, #1123). It is hidden
(`"live": false`) until launch #1481.

## The exam

| Section (outline area) | Weight | Scored questions |
|---|---|---|
| Federal Mortgage Related Laws | 24% | 28 |
| Uniform State Content | 11% | 13 |
| General Mortgage Knowledge | 20% | 23 |
| Mortgage Loan Origination Activities | 27% | 31 |
| Ethics | 18% | 20 |

115 scored questions, 190 minutes, 75 percent to pass (NMLS content outline and testing handbook).
There is no state test component: one national test with Uniform State Content serves every state.

## Banks (identical copies in `question-bank/` and `site/data/`)

| Bank | File | IDs | Headers |
|---|---|---|---|
| Questions | `MLO_General_Bank.csv` | `MLO-001` ... | `ID, Batch, Line, Section, Question, Choice A-D, Answer, Explanation, Source, Source URL, Source Type, Topic` |
| Cards | `MLO_Cards.csv` | `FC-MLO-001` | standard general card headers; Line `NMLS`; Topic = one of the five Sections |

Incoming question files add an empty `Reviewed` column at the end (canonical banks omit it).

## Incoming files and branches

| Item | File in `incoming/` | Branch |
|---|---|---|
| Question batch N | `MLO_Batch_N.csv` | `mlo-batch-N` |
| Card batch N | `FC_MLO_N.csv` | `fc-mlo-N` |

Cut each branch fresh from `origin/main`; add only the incoming file (`scripts/check_pr_scope.py`).
Card Topics must already be a Section in the question bank, so cards follow their questions.

## Row rules

- `Line` is `NMLS`; `Batch` equals N in the file name; `Section` is one of the five areas above.
- `Topic` is the outline subtopic and must belong to the row's Section (`banks.MLO_TOPICS`):
  - Federal Mortgage Related Laws: RESPA, ECOA, TILA, TRID, Other federal laws, Regulatory authority
    (HMDA, FCRA/FACTA, Red Flags, GLBA, Do-Not-Call, BSA/AML, Reg N, E-Sign, PATRIOT Act, HPA and
    Dodd-Frank go under Other federal laws)
  - Uniform State Content: SAFE Act and regulators, Licensing, Compliance
  - General Mortgage Knowledge: Loan programs, Loan products, Terms
  - Mortgage Loan Origination Activities: Application and disclosures, Qualification and underwriting,
    Closing, Calculations
  - Ethics: Ethical issues, Ethical behavior
  The Topic lets a revised NMLS outline (#1459) be remapped row by row without rewriting questions.
- Source, most specific first: the statute or CFR section (eCFR link), then CFPB, HUD/FHA (Handbook
  4000.1), VA, USDA, Fannie Mae Selling Guide, Freddie Mac Guide, FFIEC or NMLS. Source Type `Statute`,
  `Regulation` or `Official guidance`; `Secondary - <gap>` keeps a row hidden (list each gap for Muse in a PR comment).
- Write everything in our own words. Never copy the NMLS outline, course providers or prep vendors.
- Figures that change every year (loan limits, HOEPA and QM thresholds) are taught as concepts; a dollar
  figure only appears when the row names the year and cites the source.
- Math rows show the worked steps in the Explanation.
- Plain ASCII, one correct answer, answer letters balanced, the correct choice not the longest too often.

## State facts and the family

The `nmls` family in `fields.json` groups the one exam with `site/content/mlo_exams.json`: one entry per
state plus DC with the licensing agency, its https site, state-specific and total PE and CE hours, the NMLS
education detail page, a second agency where a state has two, sources and gaps. A `federal` block holds
the test and SAFE Act rules that apply everywhere. `site/fields.py` checks the file on every build.
Pages built from it come with the site section #1480.

## Not yet in the agent docs

CLAUDE.md, WORKFLOW.md and RUN-CARD.md do not mention NMLS yet. Trevor adds those pointer lines himself
(or approves an agent doing it), since they are the agents' standing instructions.
