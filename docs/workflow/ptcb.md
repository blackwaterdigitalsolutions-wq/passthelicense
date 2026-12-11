# PTCB PTCE pipeline

Setup #1518; master plan #1516. Research: `docs/ptcb-research.md` (#1517).
The PTCB Pharmacy Technician Certification Exam (PTCE) runs on the shared exam engine
(`site/content/fields.json`) as one national exam, `ptcb-ptce`, under the Healthcare field (name-only
byline, #1123). It is hidden (`"live": false`) until launch #1535. There is no state bank and no state
facts file at launch (master plan decision 3).

## The exam

Built to PTCE content outline v1.4, effective January 6, 2026.

| Section (domain) | Weight | Scored questions | Batches |
|---|---|---|---|
| Medications | 35% | 28 | 1-4 |
| Federal Requirements | 18.75% | 15 | 5-6 |
| Patient Safety and Quality Assurance | 23.75% | 19 | 7-8 |
| Order Entry and Processing | 22.5% | 18 | 9-10 |

80 scored questions (the real exam adds 10 unscored), 110 minutes, scaled passing score of 1,400 on a
1,000-1,600 scale. `facts.passing_score` is text, so the site never shows a percent pass mark for the PTCE.

## Banks (identical copies in `question-bank/` and `site/data/`)

| Bank | File | IDs | Headers |
|---|---|---|---|
| Questions | `PTCB_General_Bank.csv` | `PTCB-001` ... | `ID, Batch, Line, Section, Question, Choice A-D, Answer, Explanation, Source, Source URL, Source Type, Topic` |
| Cards | `PTCB_Cards.csv` | `FC-PTCB-001` | standard general card headers; Line `PTCB`; Topic = one of the four Sections |

Incoming question files add an empty `Reviewed` column at the end (canonical banks omit it).

## Incoming files and branches

| Item | File in `incoming/` | Branch |
|---|---|---|
| Question batch N | `PTCB_Batch_N.csv` | `ptcb-batch-N` |
| Card batch N | `FC_PTCB_N.csv` | `fc-ptcb-N` |

Cut each branch fresh from `origin/main`; add only the incoming file (`scripts/check_pr_scope.py`).
Card Topics must already be a Section in the question bank, so cards follow their questions.

### ID blocks: batches never wait on each other

Each question batch owns a block of 100 IDs (`id_block` in `banks.EXAMS['PTCB']`): batch N numbers from
`PTCB-(N-1)01`, so batch 1 is `PTCB-001`..., batch 2 `PTCB-101`..., batch 10 `PTCB-901` to `PTCB-999`.
The validator checks a batch against its own block only, not against the bank or other open batches, so all
ten batch PRs can be built off `main` at once and merged in any order. A batch holds at most 100 rows (99 for
batch 10); there are no batches past 10. Gaps between blocks in the bank are expected.

## Row rules

- `Line` is `PTCB`; `Batch` equals N in the file name; `Section` is one of the four domains above.
- `Topic` is the outline knowledge area and must belong to the row's Section (`banks.PTCB_TOPICS`):
  - Medications: 1.1 Names and classes, 1.2 Therapeutic duplications, 1.3 Interactions and
    contraindications, 1.4 Strengths, doses and dosage forms, 1.5 Side effects and allergies,
    1.6 Indications, 1.7 Drug stability, 1.8 Storage
  - Federal Requirements: 2.1 Hazardous and non-hazardous waste, 2.2 Controlled substance prescriptions,
    2.3 Controlled substance handling, 2.4 Restricted drug programs, 2.5 Recalls, 2.6 DSCSA
  - Patient Safety and Quality Assurance: 3.1 High-alert and look-alike drugs, 3.2 Error prevention,
    3.3 Pharmacist intervention, 3.4 Event reporting, 3.5 Prescription error types, 3.6 Infection prevention
  - Order Entry and Processing: 4.1 Calculations and sig codes, 4.2 Administration supplies,
    4.3 Lot, expiration and NDC, 4.4 Returns
- Compounding and alligation were removed from the outline in 2026. The validator rejects a row whose
  question, choices or explanation uses either word (`banks.PTCB_REMOVED_TERMS`).
- Source, most specific first: FDA labeling (DailyMed or Drugs@FDA) for drug facts; the CFR (eCFR link:
  21 CFR 1300-1321 for DEA, 21 CFR 7 for recalls, 40 CFR 266 subpart P for hazardous waste
  pharmaceuticals), DEA Diversion Control, FDA (DSCSA, REMS, MedWatch), CDC, EPA or OSHA for rules; ISMP
  and FDA pages for safety lists and error-prone abbreviations. Source Type `Statute`, `Regulation` or
  `Official guidance`; `Secondary - <gap>` keeps a row hidden (list each gap for Muse in a PR comment).
- Write everything in our own words. Never copy the PTCB outline, PTCB's Practice Bank or Pre-PTCE,
  textbooks, course providers or prep vendors.
- Questions test exam knowledge (names, classes, cautions, rules). No dosing advice framed for a reader.
- Math rows show the worked steps in the Explanation.
- Plain ASCII, one correct answer, answer letters balanced, the correct choice not the longest too often.

## Not yet in the agent docs

CLAUDE.md, WORKFLOW.md and RUN-CARD.md do not mention PTCB yet. Trevor adds those pointer lines himself
(or approves an agent doing it), since they are the agents' standing instructions.
