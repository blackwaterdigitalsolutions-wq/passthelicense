# NCLEX pipeline and style guide

Master plan #1560. Research: `docs/nclex-research.md` (verified 2026-12-12, #1562). Setup: #1563
(field, banks, validator). This file covers how NCLEX content is written, sourced and checked. Read
it in full before any NCLEX content PR. File names, the item schema and the status
commands are in section 8 (setup #1563); the validator enforces the authoring limits in section 7.

Two exams on one item bank: NCLEX-RN and NCLEX-PN. Field: Healthcare (name-only byline). Both stay
hidden until their launch issues (#1605 RN, #1606 PN).

## 1. Accuracy process (Trevor, 2026-12-12)

No licensed nurse reviews this content. Trevor chose that knowingly, so the process below has to
catch errors on its own. It is stricter than the insurance rules, and it applies to every item, case
study, card, cheat sheet and page fact.

1. **Primary sources only.** Clinical facts come from the governing source:
   - a current guideline document (AHA, ADA, Surviving Sepsis Campaign, CDC, Joint Commission, ACOG,
     AAP and so on), read in the guideline itself or the publisher's official summary;
   - FDA labeling on DailyMed for drug facts (indications, doses, adverse effects, boxed warnings,
     antidotes);
   - NCSBN files for exam facts, scope and delegation (test plans, Candidate Bulletin, NCSBN
     delegation guidelines);
   - government health agencies (CDC, NIH/MedlinePlus, FDA, CMS) for public-health facts;
   - a named nursing or medical text by edition and chapter, when the fact is stable textbook content.

   Never prep sites (UWorld, Archer, Kaplan, Nurseslabs and the like), Quizlet, blogs, forums,
   Wikipedia or AI summaries. They can point you to a primary source; they are never the source.
2. **Numbers get two checks.** Every dose, lab value, vital sign threshold, timing, rate or percentage
   cites its source. A number taken straight from the governing guideline or drug label needs only
   that source. Any other number needs two independent primary sources that agree.
3. **No "Secondary" facts.** Unlike state insurance law, an NCLEX fact that cannot be verified from a
   primary source is not used. No `Secondary - ...` rows, no exceptions.
4. **Avoid practice that varies.** Where facilities, texts or guidelines disagree (lab ranges, some
   procedures, local policy), either the stem supplies the range or policy, or the item is not
   written. Section 6 covers lab values.
5. **Respect the do-not-use list.** Anything marked **[U]** in `docs/nclex-research.md` or listed in
   section 9 of that file is off limits until it is verified there.
6. **Claude self-check before every PR.** Re-read each item against its cited source: the key, every
   distractor, every number, the rationale for every option, scope (RN vs PN), and the scoring setup.
   Paste the checklist in section 9 into the PR body, filled in.
7. **Muse fact-check on every content PR**, against the cited sources, before merge. Not just format:
   Muse opens the sources and checks the facts. A disputed item is removed from the PR, not argued; it
   can come back in a later PR with better sourcing.
8. **Status flow:** `draft` -> `fact_checked` (set when Muse's pass is done) -> `published`.
   `retired` for pulled items. Only `published` items reach the site build.
9. **After launch:** a "report an error" button on every question; Claude triages reports within 3
   days; a confirmed error is set to `retired` at once (hidden), then fixed in a new PR and logged in
   the public correction log.
10. **Guideline changes:** the source watch (#1608) checks the sources monthly. When a guideline
    changes, every item with that guideline flag goes back to `draft` until it is rechecked.

## 2. What NCSBN's own item-writing tips say (paraphrased, test plans Appendix B)

Both 2026 test plans include item-writing tips for educators. In our words:

- An item has client data (a scenario or exhibits such as vital signs), a stem (a question or a
  sentence to complete), one or more keys, and distractors.
- Start from one nursing concept (a client needs category or an integrated process) and build the
  client data and stem around it.
- Write the key(s) to what an entry-level nurse should know.
- List the common errors and misconceptions about the concept, and build the distractors from that
  list.
- Write a rationale that explains the keys and the distractors.

Never copy test plan text, NCSBN sample items or NGN News example items into anything we publish. The
test plans forbid commercial reproduction.

## 3. House style for every item

**Conventions (from the test plans):**
- The client is an adult unless an age is given.
- Ethnicity, culture and beliefs are the client's self-report ("the client, who identifies as...").
- Settings: acute care, long-term care, rehabilitation, outpatient and community/home.
- Terms: "client" (never "patient"), "order" for interventions, "prescription" for medications,
  "primary health care provider" (never "doctor" or "physician" unless the role matters), "unlicensed
  assistive personnel (UAP)"; PN items may say "assistive personnel".
- Generic drug names only, lowercase (furosemide, not Lasix).
- Doses written the safe way, per the Joint Commission Official "Do Not Use" List: no trailing zero
  (5 mg, not 5.0 mg; lab results may show precision), always a leading zero (0.5 mg), "units" never
  "U", "international units" never "IU", "daily" and "every other day" never Q.D. or Q.O.D., and
  "morphine sulfate" or "magnesium sulfate" spelled out (never MS, MSO4 or MgSO4). Use "mcg", never
  "ug" or the micro sign, and "mL", never "cc" (ISMP list, via the Wolters Kluwer January 2026
  pocket card). Times on the 24-hour clock (0900, 1430), as NCSBN's examples do.
  Sources: https://www.jointcommission.org:443/-/media/tjc/documents/resources/patient-safety-topics/patient-safety/do_not_use_list_9_14_18.pdf
  and https://jointcommission.org/standards/standard-faqs/hospital-and-hospital-clinics/information-management-im/000001457
- Plain ASCII everywhere. Write "less than" or "<", never special characters.

**Stem:**
- One clear clinical problem, at the application level or higher. No pure recall dressed as a
  scenario.
- Enough data to reason. If a lab value matters, give the value and, when it is near a boundary, the
  reference range (section 6).
- Positive wording. "Except" or "not" only when unavoidable, and then capitalized ("Which action
  should the nurse NOT delegate?").
- No "all of the above" or "none of the above".
- Priority stems ("first", "priority", "most important") must have exactly one defensible answer, and
  the rationale must name the framework that decides it.

**Options:**
- Parallel in length, grammar and level of detail. The key must not be the longest or most technical.
- Plausible distractors built from real errors (wrong timing, wrong order, out of scope, unsafe but
  tempting, right action for a different condition).
- No word from the stem repeated only in the key; no absolutes ("always", "never") as giveaways.
- Each option a single action or finding, not two joined by "and".

**Rationales (every option, every item):**
- Why the key is right, tied to the source.
- Why each distractor is wrong: not just "incorrect", but what makes it unsafe, premature, out of
  scope or irrelevant.
- For priority items, name the framework (section 5).
- One-line teaching point.
- References: source name, edition or year, section or recommendation number, and URL where there is
  one.

## 4. RN vs PN scope

The 2026 test plans use different verbs for the two roles. Items must match.

| | NCLEX-RN items | NCLEX-PN items |
|---|---|---|
| Data | Assess, analyze, interpret | Collect data, monitor, recognize and report |
| Planning | Develop and initiate the plan of care | Contribute to the plan of care |
| Teaching | Provide and evaluate education | Reinforce education |
| Interventions | Perform, titrate, initiate | Provide, assist with, perform within scope |
| Others | Delegate to and supervise LPN/VN, UAP and other RNs; evaluate delegated tasks | Assign tasks to assistive personnel and monitor them |

Rules:
- A PN key never requires RN-only scope: independent comprehensive assessment, developing the plan of
  care, initial teaching, evaluating the client's response to RN-level care.
- A PN item about a change in condition is usually a "recognize and report" item: the right action is
  to collect the data and report to the RN or primary health care provider, sometimes after an
  immediate safety step.
- Scope that varies by state (for example LPN IV push, LPN in charge roles) is not tested. Write
  around it.
- RN delegation items follow the five rights of delegation (right task, circumstance, person,
  direction/communication, supervision/evaluation) and keep the RN accountable for supervision.
- Direction to UAP in a key is specific and measurable: what, how much, how often, when to report.
  "Ambulate the client in the hall" is weaker than a direction with distance, frequency and a start
  time.
- Tasks a key may not delegate to UAP: assessment, teaching, evaluation, care of an unstable client,
  medication administration.

## 5. Prioritization frameworks (name them in rationales)

- Airway, then breathing, then circulation.
- Maslow: physiological needs before safety, safety before psychosocial.
- Acute or unstable before chronic or stable; unexpected findings before expected ones.
- Safety and risk reduction: the action that prevents the most harm first.
- Assess (RN) or collect data (PN) before acting when the data are not enough to act on.
- Least restrictive and least invasive first.

These are teaching frameworks, not NCSBN rules. An item must not hinge on a framework alone when the
clinical facts point another way.

## 6. Lab values

House table: `site/content/nclex_labs.json`. For each test it holds the ABIM range (January 2026) and
the NBME range, with their URLs, plus two derived numbers:

- `clearly_low_below`: the lower of the two lower limits.
- `clearly_high_above`: the higher of the two upper limits.

Rules:
1. An item may treat a value as abnormal without stating a range only if it is below
   `clearly_low_below` or above `clearly_high_above`, so it is abnormal under both sources.
2. Anything between the two sources' limits, or any test that is not in the table, needs the reference
   range written in the stem or exhibit. Write it the way the exam does: "Potassium 5.4 mEq/L
   (3.5-5.0 mEq/L)".
3. Therapeutic drug levels (digoxin, lithium, phenytoin, vancomycin), INR goals and similar targets
   are not in either table. Take them from the drug label or the governing guideline, and state them
   in the stem.
4. Values with sex-specific ranges (hemoglobin, hematocrit, creatinine) need the client's sex in the
   stem.
5. Cheat sheets and flashcards show both ranges, or the house rule, never a single "normal" number
   that only one source supports.

## 7. Item types and scoring (how to author them)

Full catalog and the verified scoring rules: `docs/nclex-research.md` section 4. Authoring rules:

| Type | Authoring rules |
|---|---|
| Multiple choice | 4 options, 1 key. |
| SATA | 5-10 options, 1 or more keys; tell the candidate "Select all that apply". Scored +/-, floor 0. |
| Select N | "Select N"; N keys exactly; 6-10 options. Scored 0/1 per pick; the UI blocks pick N+1. |
| MR grouping | 2-5 groups (often body systems), each with 2-4 options and at least 1 key per group. +/- per group, floor 0 per group. |
| Matrix MC | 3-7 rows, 2-4 columns, exactly one key per row. 0/1 per row. |
| Matrix MR | Columns each need at least one key; a row may hold more than one key. +/- per column, floor 0 per column. |
| Drop-down cloze / table | 1-5 drop-downs, 3-5 options each. 0/1 per drop-down. |
| Drop-down or drag-and-drop rationale | Dyads only: "The client is at highest risk for [cause] as evidenced by [effect]". 1 point only if both are right. No triads (scoring not published). |
| Drag-and-drop cloze | 1-5 targets; more tokens than targets (4-10). 0/1 per target. |
| Highlight text / table | Predefined segments only (whole phrases or rows), 6-15 segments. Scored +/-, kept as a per-item setting (NCSBN has not published a rule). |
| Bow-tie | 1 condition (from 4 options), 2 actions (from 5), 2 parameters (from 5). 5 points, 0/1 per target. Standalone only. |
| Trend | Data over at least 3 time points in an exhibit, answered with any type except bow-tie. Standalone. |
| Calculation | Numeric answer with units, rounding rule stated in the stem ("Round to the nearest tenth"). Exact match after rounding. Show the full working in the rationale. |
| Ordered response | 4-6 steps, all must be placed. All-or-nothing. Only for sequences a primary source defines. |
| Hot spot (image) | Not authored until the image renderer exists (#1567); low priority. |

Case studies: six items in order, one per clinical judgment step (recognize cues, analyze cues,
prioritize hypotheses, generate solutions, take action, evaluate outcomes). The client record has
named tabs (Nurses' Notes, History and Physical, Vital Signs, Laboratory Results, Orders, and so on)
with time-stamped entries; later items may add entries, and the stem says which entry to use. Mix
formats across the six items. Every case states the setting and, for PN, keeps the LPN/VN in scope.

## 8. Exams, files, schema and status (setup #1563)

Both exams are `"engine": "ngn"` entries in `site/content/fields.json` (`nclex-rn`, prefix `RN`; `nclex-pn`,
prefix `PN`). The multiple-choice exam page is not built for them, and the registry refuses `"live": true` until
the NGN page exists (#1604). The code is the reference for every rule below: `site/ngn_items.py` (schema, used by
the build and the scripts) and `scripts/nclex.py` (files, ID blocks, merge, duplicate scan, status commands).

### The exam (registry facts)

| | RN | PN |
|---|---|---|
| Length | 85 to 150 items, 5 hours | same |
| Minimum-length exam | 52 content items + 3 case studies (18 items) + 15 pretest | same |
| Passing standard | Pass/fail by CAT; no fixed percentage. Do not state a logit value: 0.00 (RN) and -0.18 (PN) ran only through Mar 31, 2026, and the values since Apr 1, 2026 are unverified (`docs/nclex-research.md` section 9) | same |

`sections` in `fields.json` are the eight client need categories with the 52 content items split at the 2026
test plan midpoints (RN 9/7/5/5/5/8/6/7, PN 11/7/5/6/5/7/6/5). The build checks the codes and names against
`site/ngn_items.py` (`CLIENT_NEEDS`), the counts against `facts.content_items`, and
`content_items + 6 x case_studies + pretest = questions`.

| Code | RN | PN |
|---|---|---|
| `MOC` / `CC` | Management of Care | Coordinated Care |
| `SIPC` | Safety and Infection Prevention and Control | same |
| `HPM` | Health Promotion and Maintenance | same |
| `PSY` | Psychosocial Integrity | same |
| `BCC` | Basic Care and Comfort | same |
| `PPT` / `PT` | Pharmacological and Parenteral Therapies | Pharmacological Therapies |
| `RRP` | Reduction of Risk Potential | same |
| `PA` | Physiological Adaptation | same |

### Banks (identical copies in `question-bank/` and `site/data/`)

| Bank | File | Holds |
|---|---|---|
| Items | `NCLEX_Items.json` | `{"items": [...]}`: every RN and PN item, any status |
| Case studies | `NCLEX_Cases.json` | `{"cases": [...]}`: every case study |

Only `published` items reach the site, plus `published` case studies whose six items are all published.
The site build checks the whole bank every run, so a bad edit stops the build with a plain message.

### Incoming files, branches and ID blocks

| Item | File in `incoming/` | Branch | IDs (batch N owns) |
|---|---|---|---|
| RN standalone batch | `NCLEX_RN_N.json` | `nclex-rn-N` | `RN-0001` ...: (N-1)x100+1 to Nx100 |
| PN standalone batch | `NCLEX_PN_N.json` | `nclex-pn-N` | `PN-0001` ...: same blocks |
| Bow-tie and trend batch | `NCLEX_NGN_N.json` | `nclex-ngn-N` | `RN-NGN-0001` or `PN-NGN-0001`: same blocks, one exam per file |
| RN case studies | `NCLEX_RN_CS_N.json` | `nclex-rn-cs-N` | cases `RN-CS-001` ...: (N-1)x20+1 to Nx20; items `RN-CS-001-1` to `-6` |
| PN case studies | `NCLEX_PN_CS_N.json` | `nclex-pn-cs-N` | cases `PN-CS-001` ...: same blocks |
| Flashcards | `FC_RN_N.csv` and `FC_PN_N.csv` | `fc-nclex-N` | one deck per exam (`RN_Cards.csv`, `PN_Cards.csv`; IDs `FC-RN-001`, `FC-PN-001`); general card header with Line `NCLEX-RN` or `NCLEX-PN`; Topic is one of that exam's client needs; a card for both exams goes in both files |

Each batch owns its ID block, so batches merge in any order (same fix as PTCB #1539). IDs start at the block's
first number with no gaps. A standalone file is `{"items": [...]}`; a case study file is
`{"cases": [...], "items": [...]}` with each case's six items. Issue numbers map to batch numbers in order
(RN batch 1 is #1572, RN case studies 1 is #1582, ...).

Cut each branch fresh from `origin/main` and add only the incoming file (`scripts/check_pr_scope.py` allows
`incoming/NCLEX_*.json` and the two banks; nothing else). Before the PR run, from the repo root:

```
python3 scripts/validate_wave.py        # runs the NCLEX checks too (or: python3 scripts/nclex.py check)
python3 scripts/check_duplicates.py     # NCLEX items compared on stem plus every choice, case studies on summary
python3 scripts/ci_fixtures.py --changed-from origin/main   # after committing; NCLEX data runs test_nclex.py
```

The watcher merges a file with `scripts/merge_wave.py` like any other batch: both bank copies, then
`question-bank/waves-archive/`.

### Item schema

The full field list is the docstring of `site/ngn_items.py` (the code is the reference; this table is the
summary). Every item has exactly these keys, so a typo fails instead of being ignored.

| Key | Rule |
|---|---|
| `item_id`, `exam` | ID formats above; `exam` is `RN` or `PN` (no shared items: PN content is written for PN) |
| `case_id`, `case_step` | case items only (step 1-6); `null` for standalone items |
| `ncjmm_function` | `recognize_cues`, `analyze_cues`, `prioritize_hypotheses`, `generate_solutions`, `take_action`, `evaluate_outcomes`. Case step N is function N. Required for bow-tie and trend items |
| `client_need` | one code from the table above |
| `integrated_process` | 1+ of the exam's integrated processes (`ngn_items.PROCESSES`) |
| `topic`, `subtopic` | free text; subtopic may be empty |
| `body_system` (optional) | one of `ngn_items.BODY_SYSTEMS` (cardiovascular, respiratory, neurological, gastrointestinal, renal_urinary, endocrine, musculoskeletal, integumentary, hematologic_immune, reproductive, sensory, mental_health) for the topic quiz filter; leave it out when no one system fits (delegation, ethics, infection control) |
| `difficulty` | 1-5 (author's estimate; seeds the adaptive phase #1607) |
| `bloom_level` | `apply`, `analyze`, `evaluate` or `create` |
| `item_type` | one of the 17 types below |
| `is_trend` | trend items are standalone NGN items with an `exhibit` of 3+ time points (any type but bow-tie) |
| `stem`, `instructions` | instructions required except for plain multiple choice |
| `exhibit_refs` / `exhibit` | case items name the case tab versions they show; standalone items may carry their own `{"tabs": [...]}` |
| `layout`, `key` | per type, below |
| `scoring_model`, `scoring_unit`, `max_points`, `ui_constraints` | must equal what the type, layout and key give (table below) |
| `rationale_overall`, `rationale_by_option`, `teaching_point` | a rationale for every option, row, drop-down choice, token, highlight part or region |
| `references` | 1+ `{"source", "detail", "url"}` (url https, optional) |
| `number_sources` | `{"value", "refs"}` for every clinical number with a unit in the rationales or teaching point, unless it is scenario data the item shows |
| `status`, `author_id`, `checked_by`, `checked_date` | status flow below |
| `guideline_flags` | `AHA2025`, `AHA_BP2025`, `ADA2026`, `SSC2026`, `TJC_NPG2026`, `CDC_ISOLATION`, `NCSBN_2026_PLAN`, and `DAILYMED:<drug>` for drug facts |

#### Types, layouts and scoring

| `item_type` | Layout | Key | Model / unit / max | UI constraint |
|---|---|---|---|---|
| `mc` | `options` (exactly 4) | `correct`: id | zero_one / item / 1 | select 1 |
| `sata` | `options` (5-10) | `correct`: [ids] | plus_minus / item / keys | at least 1 |
| `select_n` | `options` (6-10), `select`: N | `correct`: N ids | zero_one / option / N | exactly N |
| `mr_grouping` | `groups` (2-5) of `{id, label, options}` (2-4 options each) | `correct`: {group: [ids]} | plus_minus / group / keys | 1+ per group |
| `matrix_mc` | `rows` (3-7), `columns` (2-4) | `correct`: {row: column} | zero_one / row / rows | one per row |
| `matrix_mr` | `rows` (2-10), `columns` (2-5) | `correct`: {column: [rows]} | plus_minus / column / keys | 1+ per column |
| `dropdown_cloze` | `text` with 1-5 `{slot}` markers, `slots`: {slot: 3-5 options} | `correct`: {slot: id} | zero_one / slot / slots | fill all |
| `dropdown_table` | `table` {columns, rows} with 1-5 `{slot}` cells, `slots` | same | zero_one / slot / slots | fill all |
| `dropdown_rationale` | `text` with 2 slots (dyads only), `slots` | `correct`, `pairs`: [[cause, effect]] | rationale / pair / 1 | fill all |
| `dnd_cloze` | `text` with 1-5 slots, `tokens` (4-10, more than slots) | `correct`: {slot: token} (each token once) | zero_one / slot / slots | fill all |
| `dnd_rationale` | `text` with 2 slots, `tokens` | `correct`, `pairs` | rationale / pair / 1 | fill all |
| `highlight_text` | `segments`: `{text}` (fixed) and `{id, text}` (selectable), 6-15 selectable | `correct`: [ids] | plus_minus (or zero_one) / item / keys | at least 1 |
| `highlight_table` | `columns`, `rows` of `{id, cells}` (6-15) | `correct`: [row ids] | plus_minus (or zero_one) / item / keys | at least 1 |
| `bowtie` | `condition` (3-6), `actions` (4-6), `parameters` (4-6) | `condition`, 2 `actions`, 2 `parameters` | zero_one / target / 5 | 1 + 2 + 2; standalone only |
| `ordered_response` | `options` (4-6) | `sequence`: every id | dichotomous / item / 1 | order all |
| `calc_fib` | `units`, `rounding` (whole, tenth, hundredth) | `answer` (already rounded), `tolerance` | dichotomous / item / 1 | numeric |
| `hotspot_image` | `image` (in `site/src/q-img/`, listed in its SOURCES.md), `alt`, `regions`: `{id, label, shape, coords}` (rect 4, circle 3, poly 6+ coords, in the image's own pixels) | `correct`: region id | dichotomous / item / 1 | select 1 |

Option, row, column, group and region ids are distinct lower-case ids within the item. The limits here are
the ones section 7 sets, so the validator enforces the style guide.

#### Scoring library (#1564)

`site/src/ngn-score.js` (plain ES5, no page code; `window.PTL_NGN_SCORE` in the browser, `require` in Node)
scores any item from these fields:

- `score(item, response)` -> `{points, max, model, units, note}`; `units` is the per-row, column, group,
  drop-down, pair or bow-tie side breakdown for the results screen.
- `maxPoints(item)` -> the maximum (always equal to `max_points`).
- `ready(item, response)` -> `{ok, message}`: the UI constraint that enables Next.

Response shapes are listed at the top of the file. Rules it applies:

- Highlight reads its model from the item (master plan decision 4).
- Bow-tie actions and parameters may sit in either slot on their side.
- Select N with more than N picks scores 0.
- An id not on the item counts as a wrong pick.
- Calculation answers must be plain numbers with a leading zero, rounded as the item says (trailing zeros
  are fine), within the key's tolerance.

Tests:

- `scripts/test_ngn_score.cjs` (fast fixture) holds NCSBN's worked examples (docs/nclex-research.md section 4).
- `scripts/test_nclex.py` checks that a perfect answer to every fixture item scores its `max_points`.

#### Item screens (#1565)

`site/src/ngn-render.js` draws one item and collects the response in the shape above:
`PTL_NGN_RENDER.mount(el, item, {onChange})` returns `response()`, `ready()` (the scoring library's answer
rule) and `check()` (scores, locks the item and shows the practice feedback: points out of max, the scoring
rule, a line per row / column / drop-down when there is more than one, the overall rationale, a rationale for
every option, the teaching point and the sources). Set 1 covers `mc`, `sata`, `select_n`, `matrix_mc`,
`matrix_mr`, `dropdown_cloze`, `dropdown_table`, `dropdown_rationale`, `highlight_text` and
`highlight_table`; set 2 (#1566) adds `mr_grouping`, `dnd_cloze`, `dnd_rationale` and `bowtie`; the older
formats (#1567) add `calc_fib`, `ordered_response` and `hotspot_image`, so every type has a screen.

- Calculation: a text box (so "0.5" stays as typed) labelled with the units, the rounding rule under it,
  and a message as soon as the text is not a plain number with a leading zero.
- Ordered response: press an option to add it to the order, then Up, Down or Remove; focus stays with the
  moved option and each move is announced. No dragging.
- Hot spot: click or tap the image, or use the radio group of areas (visually hidden, outlined on the image
  when focused). Each region's `label` names it for keyboard and screen reader users: write where it is
  ("Client's left midclavicular line, fifth intercostal space"), never the answer's name ("mitral area").
  Images live in `site/src/q-img/` with an entry in its SOURCES.md; the build copies only those in use.
- Exhibits: an item with an `exhibit` (trend items) shows the latest version of each tab above the question.

- Drag-and-drop and bow-tie never need dragging: press a word, then a target (or a target, then a word),
  by tap, click, Enter or Space. A filled target pressed with nothing held sends its word back; Escape lets
  go; a word only fits its own side of the bow-tie. A mouse can also drag. Every move is announced. Targets
  are named ("Blank 1 of 2: a diuretic", "Action to take 2 of 2: empty").

- Accessibility: native radios, checkboxes and selects in a fieldset or a table with header cells, so Tab,
  Space and the arrow keys work as the browser does them. Each matrix control is named "row: column", each
  drop-down "Drop-down N of M", each highlight part is a toggle button (`aria-pressed`). Select N refuses the
  pick past N and says why in a live region. Check answer uses `aria-disabled`, so it stays focusable and
  says what is missing; after Check, focus moves to the feedback. Right and wrong are shown in words as well
  as colour.
- Item text is set with `textContent`, never parsed as HTML.
- Pages load it by including `data-ngn` in the body (build.py adds `ngn-score.js` and `ngn-render.js`;
  `data-ngn` also counts as a practice tool for ad placement).
- Preview: `ngn-preview.html` (hidden: noindex, not in the sitemap, unlinked, no ads) shows the sample items
  in `site/content/ngn_preview.json`, one practice card each. They are screen fixtures only, not bank
  content; the build checks them with the item schema. The NCLEX section (#1604) replaces the page.
- Tests: `scripts/test_ngn_preview_browser.cjs` (browser regressions) answers every sample by mouse,
  keyboard and drag and checks the answer rules, scores, rationales, locking, control names and a 360px
  phone width.

#### Case study player (#1568)

`site/src/ngn-case.js` plays one case: `PTL_NGN_CASE.mount(el, caseStudy, items, {onDone})`.

- Layout: the client record on the left and the item on the right, each scrolling on its own from 900px up;
  stacked (record first) on smaller screens. A progress row names the six clinical judgment steps.
- The record shows only the tabs the current item's `exhibit_refs` names, at the version it names, in the
  order the tabs first appear in the case. A tab that is new since the step before, or at a later version,
  gets a visible New marker, opens first and is announced ("New information in the client record: ...").
  When nothing is new, the tab the user had open stays open.
- Keyboard: the tab bar is one Tab stop; arrow keys, Home and End move between tabs and show them. The panel
  is focusable for scrolling. After Next item, focus moves to the new step's heading.
- Practice mode: Check answer (gated by the item's answer rule), then Next item; after step 6, See results
  shows a table of points per step and the total.
- Pages load it with `data-ngn-case` in the body (it needs `data-ngn` too, which loads the item screens).
- Preview: the sample case `RN-CS-901` in `site/content/ngn_preview.json` (`case` and `case_items`), checked
  at build with the case and link checks. Test: `scripts/test_ngn_case_browser.cjs` plays all six steps.

#### Practice modes (#1569)

`site/src/ngn-sim.js`: `PTL_NGN_SIM.mount(el, {exam, slug, needs, items, cases, forms?})`, loaded with
`data-ngn-sim` in the body (the build adds the scoring library, item screens and case player with it).

- Full-length practice exam: two fixed forms per exam from the blueprint in `docs/nclex-research.md`
  section 8. 85 items = 52 content items at the category midpoints + 3 case studies + 15 pretest-style
  items; 150 = 117 + 18 + 15. At least 8 (85) or 18 (150) of the content items are standalone NGN items
  (`-NGN-` IDs, highlight items). Case studies are spread through the form. A bank that cannot fill a
  category gives a shorter form and says so on the start screen; it never borrows from another category.
- Exam conditions: 5-hour clock (announced at 60, 30, 10, 5 and 1 minutes left), on-screen calculator
  (buttons or keyboard, Escape closes it), no back button, Next stays disabled until the item's answer
  rule is met, no rationales or practice aids until the end. End exam asks first. Running out of time
  ends the exam; unanswered items score 0 of their maximum.
- A run in progress is saved on the device (`ptl-ngn-sim:<slug>`) after every item and resumes after a
  reload, mid-case included. The clock only runs while the page is open. If the bank changed so a saved
  item no longer exists, the saved run is dropped.
- Results: points and percent overall, by client need category and by clinical judgment step; pretest
  items are shown apart and left out of the score. No pass prediction (research doc section 8: not until
  a validated adaptive model exists, #1607).
- Topic quizzes: 10, 15, 20 or 25 standalone items filtered by client need, clinical judgment step, item
  type, body system (only items tagged with one) or NGN item types only; practice mode with rationales
  after each item. Case study practice plays 1-3 whole cases. Each exam page uses its own bank, so PN
  pages only ever show PN-scope items.
- Progress uses the shared on-device keys: `ptl-topics[slug][client need]` (an item counts as right only
  at full points) for the weak-spots box, and a `ptl-history` entry per finished exam, quiz or case set.
- Preview: `ngn-practice-preview.html` (hidden, like `ngn-preview.html`) runs a 13-item demo form and the
  real 85-item form on the sample items. Tests: `scripts/test_ngn_sim.cjs` (forms, report, filters,
  calculator) and `scripts/test_ngn_sim_browser.cjs` (the whole flow, resume, timeout, phone width).

#### Exam pages (#1604)

`nclex-rn-practice-test.html` and `nclex-pn-practice-test.html`, built by `_ngn_page` in `site/build.py` on the
shared exam page (progress box, weak spots, side column):

- The practice modes above, on the exam's published bank, which ships as `assets/ngn-<slug>.js` (only the
  fields the screens need). Weak-spot links (`?topic=<code>#practice`) open the topic quiz on that category.
- At a glance (questions, time, how you pass, fee with the February 1, 2027 change, retakes, tools, vendor),
  how the NCLEX is scored (CAT stop rules and the three partial-credit rules), the eight categories with their
  test plan ranges, a section for repeat test-takers and one for internationally educated nurses, FAQs.
- Every fact on the page comes from `site/content/nclex_exams.json`, each with its official source URL;
  update the facts there (and the verified date) when NCSBN changes them.
- Ads: the page's manual slots sit outside the practice area; nothing is placed inside a running exam.
- Hidden (noindex, unlinked) while the exam's `live` flag is false. `fields.py` refuses `live: true` until the
  published bank fills the 85-item form: each category's content count, 15 more for pretest and 3 published
  case studies. Flipping `live` (#1605, #1606) lists the exam on the Healthcare field page with its item and
  case study counts.
- Test: `scripts/test_ngn_exam_page_browser.cjs`.

#### Cheat sheets (#1603)

- Main sheets `nclex-rn` and `nclex-pn` live in `site/content/cheat_sheets.json`. The topic sheets live in
  `site/content/cheat_topics.json`: `<exam>-lab-values`, `<exam>-acid-base-vitals-glucose`, `<exam>-medications`,
  `<exam>-infection-prevention`, `<exam>-delegation-client-rights`, `<exam>-clinical-judgment-ngn` and
  `<exam>-emergencies`.
- The PN sheets match the RN sheets line for line, with each card ID matched by term. The PN deck has extra
  PN-only cards (FC-PN-167, "LPN/VN delegation"), so PN IDs run ahead of RN IDs from there. The PN delegation
  sheet adds that card. Keep the two in step.
- Every line restates a card, so a sheet can only cover what the decks cover. Medication math has no cards yet,
  so it has no sheet until its sources come back from Muse (#1700).
- NCLEX sheets carry the #1571 notices. The banner sits above the sheet on the web page and doesn't print. "Not
  clinical advice" and the trademark line sit in the printed footer.
- While the exams are hidden, the sheets are hidden previews: noindex, off the hub and the sitemap, and linked only
  from the hidden exam page. They join the hub at launch with no code change.

#### Accessibility (#1570)

Target: WCAG 2.2 AA in light and dark themes. How the screens meet it:
- Keyboard: every control is a native radio, checkbox or select, or a button.
  - Highlight segments are toggle buttons (`aria-pressed`).
  - Drag-and-drop and bow-tie work by pick-then-place, so dragging is never required.
  - Ordered response uses Up, Down and Remove buttons. Hot spots have a list of named areas.
- Matrix: the radios in each row share one `name`, so a row is a native radio group (arrow keys stay in the
  row). Each input is labelled "row: column".
- Choice lists and grouping sets are fieldsets with legends.
- Feedback, step changes and calculator results are announced through polite live regions.
- Case player: the record tabs are one Tab stop (arrow keys, Home and End). After Next item, focus moves to
  the new step's heading.
- Tap targets: every control is at least 24 by 24 px (2.5.8). Radios and checkboxes are 24 px. Keep that if
  you restyle them.

The audit, `scripts/test_ngn_a11y_browser.cjs`, covers every item type, the case player, the practice modes
(calculator open, End exam confirm, results), the exam page, and the one-time acknowledgement and Report an error
form (#1571) where a build has them. It runs in both themes at 1280 and 320 px,
plus a 200% text pass. It checks:
- text contrast
- control border and focus-ring contrast
- accessible names and duplicate ids
- target size
- sideways scrolling

It runs in the browser checks with the other `test_*_browser.cjs` files.

The audit can't judge how things sound in a real screen reader. Muse makes that pass before launch with
VoiceOver on iOS and NVDA or TalkBack, as #1570 asks.

#### Case studies

`case_id`, `exam`, `title`, `setting`, `client_summary`, `client_need_tags`, `references`, `status`,
`author_id`, `checked_by`, `checked_date`, `guideline_flags`, `item_ids` (`<case_id>-1` to `-6`) and `tabs`.
A tab is `{"tab": "Nurses' Notes", "version": 1, "entries": [...]}`; versions of a tab count up from 1 and
each later version is the whole tab as it reads by then. An entry is `{"time": "1330", "text": ...}` or
`{"time": ..., "table": {"columns": [...], "rows": [[...]]}}` (time optional, 24-hour). Each item's
`exhibit_refs` picks one version per tab it shows, and a later step never shows an earlier version.

### Status flow (accuracy process, master plan #1560)

`draft` -> `fact_checked` -> `published`; `retired` for pulled items. Only `published` reaches the site.

1. Content PRs add items as `draft` (or `fact_checked`); a PR can never add `published` items.
2. Muse fact-checks every item against its cited sources. A disputed item is removed from the PR. Then the
   author marks the rest checked in the PR:
   `python3 scripts/nclex.py mark-checked incoming/NCLEX_RN_1.json --by Muse --date YYYY-MM-DD`
   (`--ids` for a subset). The PR merges as usual.
3. Publishing is its own small PR on an `nclex-publish-N` branch that changes only the two bank copies:
   `python3 scripts/nclex.py publish --by Trevor [--exam RN] [--ids ...]`. A case study is held back until
   all six of its items are published.
4. When a guideline changes (#1608), an `nclex-reopen-N` PR runs `python3 scripts/nclex.py reopen <FLAG>`:
   every item and case study carrying the flag (and any case holding such an item) goes back to `draft`
   until it is checked again.

### Mechanical checks (validator and build)

Schema and type rules above; plain ASCII; ID formats and blocks; new items never `published`; every option
has a rationale; 1+ reference per item and case; clinical numbers covered by `number_sources`; case items in
step order with the right function and forward-only tab versions; a published case only with published
items; hot spot images present; PN keys that use RN-only verbs (assess, evaluate, titrate, delegate, develop
or initiate the plan, initial teaching, triage) give a warning so the author re-reads the item for PN scope.
Exact duplicates (stem plus every choice) fail; 90 percent near duplicates are warnings.

Fixture test: `scripts/test_nclex.py` (in `ci_fixtures.py` as `NCLEX`).

## 9. PR checklist (paste into every NCLEX content PR)

```
NCLEX accuracy checklist (docs/workflow/nclex.md section 1)
- [ ] Every fact traced to a primary source; no prep sites, blogs, Quizlet, Wikipedia or AI summaries
- [ ] Every number has its source; numbers not from the governing guideline/label have two sources
- [ ] Nothing used that is marked [U] in docs/nclex-research.md
- [ ] Key and every distractor re-read against the source (count: __ items checked)
- [ ] A rationale for every option, and a teaching point
- [ ] RN/PN scope checked against section 4 (PN keys use PN verbs only)
- [ ] Lab values follow section 6 (ranges stated where required)
- [ ] Scoring model, keys and UI constraints match section 7 for each type
- [ ] Guideline flags set; references include edition/year and URL
- [ ] Status is draft; no NCSBN text or sample items copied; plain ASCII
- [ ] Validator and duplicate scan pass
Items I was unsure of and left out: (list, with reason)
For Muse: fact-check every item against the cited sources before merge.
```

## 10. Disclaimer

Every NCLEX page carries the strong disclaimer from #1571 (no licensed nurse reviewed the content;
not clinical advice; never use for patient care; may contain errors; no pass guarantee). Rationales
end with a short practice-only line. Content must never read as clinical instructions to a real
patient's care: write it as exam reasoning about a fictional client.

Placement on the exam pages (#1793): the full text shows once, in the "Before you start" card, and opens from the
short banner at the top. The foot of the page links to it instead of repeating it. The wording is Trevor's: do not edit it.

## 11. Answer data for calibration (#1607)

How the anonymous answer data for the adaptive exam is collected, switched on and read: `docs/workflow/nclex-responses.md`.
