# NCLEX pipeline and style guide

Master plan #1560. Research: `docs/nclex-research.md` (verified 2026-12-12, #1562). Setup: #1563
(field, banks, validator). This file covers how NCLEX content is written, sourced and checked. Read
it in full before any NCLEX content PR. Where it and the setup issue disagree on file names or schema
details, setup (#1563) wins once merged, and this file gets updated in the same PR.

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

## 8. Files and branches (proposed; final in #1563)

| Content | File | Branch |
|---|---|---|
| RN standalone batch N | `incoming/NCLEX_RN_N.json` | `nclex-rn-N` |
| PN standalone batch N | `incoming/NCLEX_PN_N.json` | `nclex-pn-N` |
| RN case studies batch N | `incoming/NCLEX_RN_CS_N.json` | `nclex-rn-cs-N` |
| PN case studies batch N | `incoming/NCLEX_PN_CS_N.json` | `nclex-pn-cs-N` |
| Bow-tie and trend batch N | `incoming/NCLEX_NGN_N.json` | `nclex-ngn-N` |
| Flashcards batch N | `incoming/FC_NCLEX_N.csv` | `fc-nclex-N` |

Same branch rules as every exam: cut fresh from `origin/main`, add only the `incoming/` file, plain
ASCII, run the validator and duplicate scan before opening the PR.

Every item carries `guideline_flags` for any guideline it depends on. Current flags: `AHA2025`
(CPR/ECC), `AHA_BP2025`, `ADA2026`, `SSC2026`, `TJC_NPG2026`, `CDC_ISOLATION`, `NCSBN_2026_PLAN`.
A drug fact also carries `DAILYMED:<drug>`.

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
