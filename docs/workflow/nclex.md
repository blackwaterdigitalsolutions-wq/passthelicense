# NCLEX-RN and NCLEX-PN pipeline

Setup #1563; master plan #1560. Research: `docs/nclex-research.md`. The style guide, scope rules, house tables
and guideline register come with #1562 and go in the sections marked below.

Two national exams under the Healthcare field (name-only byline, #1123), both hidden (`"live": false`) until
their launches (#1605 RN, #1606 PN): `nclex-rn` (prefix `RN`) and `nclex-pn` (prefix `PN`) in
`site/content/fields.json`. They set `"engine": "ngn"`: Next Generation NCLEX items are nested, so their banks
are JSON, not the flat CSVs other exams use, and the multiple-choice exam page is not built for them. The NGN
pages come with the engine issues (#1564-#1570) and the site section (#1604); until then the registry refuses
`"live": true` for an ngn exam.

## The exam (registry facts)

| | RN | PN |
|---|---|---|
| Length | 85 to 150 items, 5 hours | same |
| Minimum-length exam | 52 content items + 3 case studies (18 items) + 15 pretest | same |
| Passing standard | 0.00 logits | -0.18 logits |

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

## Banks (identical copies in `question-bank/` and `site/data/`)

| Bank | File | Holds |
|---|---|---|
| Items | `NCLEX_Items.json` | `{"items": [...]}`: every RN and PN item, any status |
| Case studies | `NCLEX_Cases.json` | `{"cases": [...]}`: every case study |

Only `published` items reach the site, plus `published` case studies whose six items are all published.
The site build checks the whole bank every run, so a bad edit stops the build with a plain message.

## Incoming files, branches and ID blocks

| Item | File in `incoming/` | Branch | IDs (batch N owns) |
|---|---|---|---|
| RN standalone batch | `NCLEX_RN_N.json` | `nclex-rn-N` | `RN-0001` ...: (N-1)x100+1 to Nx100 |
| PN standalone batch | `NCLEX_PN_N.json` | `nclex-pn-N` | `PN-0001` ...: same blocks |
| Bow-tie and trend batch | `NCLEX_NGN_N.json` | `nclex-ngn-N` | `RN-NGN-0001` or `PN-NGN-0001`: same blocks, one exam per file |
| RN case studies | `NCLEX_RN_CS_N.json` | `nclex-rn-cs-N` | cases `RN-CS-001` ...: (N-1)x20+1 to Nx20; items `RN-CS-001-1` to `-6` |
| PN case studies | `NCLEX_PN_CS_N.json` | `nclex-pn-cs-N` | cases `PN-CS-001` ...: same blocks |
| Flashcards | `FC_NCLEX_N.csv` | `fc-nclex-N` | deck wiring comes with the first card batch (#1599) |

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

## Item schema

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
| `difficulty` | 1-5 (author's estimate; seeds the adaptive phase #1607) |
| `bloom_level` | `apply`, `analyze`, `evaluate` or `create` |
| `item_type` | one of the 17 types below |
| `is_trend` | trend items are standalone NGN items with an `exhibit` (any type but bow-tie) |
| `stem`, `instructions` | instructions required except for plain multiple choice |
| `exhibit_refs` / `exhibit` | case items name the case tab versions they show; standalone items may carry their own `{"tabs": [...]}` |
| `layout`, `key` | per type, below |
| `scoring_model`, `scoring_unit`, `max_points`, `ui_constraints` | must equal what the type, layout and key give (table below) |
| `rationale_overall`, `rationale_by_option`, `teaching_point` | a rationale for every option, row, drop-down choice, token, highlight part or region |
| `references` | 1+ `{"source", "detail", "url"}` (url https, optional) |
| `number_sources` | `{"value", "refs"}` for every clinical number with a unit in the rationales or teaching point, unless it is scenario data the item shows |
| `status`, `author_id`, `checked_by`, `checked_date` | status flow below |
| `guideline_flags` | `AHA2025`, `SSC2026`, `ADA2026`, `AHA_BP2025`, `TJC_NPG2026` (register below) |

### Types, layouts and scoring

| `item_type` | Layout | Key | Model / unit / max | UI constraint |
|---|---|---|---|---|
| `mc` | `options` (3-6) | `correct`: id | zero_one / item / 1 | select 1 |
| `sata` | `options` (5-10) | `correct`: [ids] | plus_minus / item / keys | at least 1 |
| `select_n` | `options` (5-10), `select`: N | `correct`: N ids | zero_one / option / N | exactly N |
| `mr_grouping` | `groups` (2-5) of `{id, label, options}` | `correct`: {group: [ids]} | plus_minus / group / keys | 1+ per group |
| `matrix_mc` | `rows` (2-10), `columns` (2-5) | `correct`: {row: column} | zero_one / row / rows | one per row |
| `matrix_mr` | `rows`, `columns` | `correct`: {column: [rows]} | plus_minus / column / keys | 1+ per column |
| `dropdown_cloze` | `text` with 1-5 `{slot}` markers, `slots`: {slot: 3-5 options} | `correct`: {slot: id} | zero_one / slot / slots | fill all |
| `dropdown_table` | `table` {columns, rows} with 2-10 `{slot}` cells, `slots` | same | zero_one / slot / slots | fill all |
| `dropdown_rationale` | `text` with 2 (dyad) or 3 (triad) slots, `slots` | `correct`, `pairs`: [[cause, effect]] (triad: two pairs, same cause) | rationale / pair / 1 or 2 | fill all |
| `dnd_cloze` | `text` with 1-5 slots, `tokens` (4-10, more than slots) | `correct`: {slot: token} (each token once) | zero_one / slot / slots | fill all |
| `dnd_rationale` | `text` with 2-3 slots, `tokens` | `correct`, `pairs` | rationale / pair / 1 or 2 | fill all |
| `highlight_text` | `segments`: `{text}` (fixed) and `{id, text}` (selectable), 4+ selectable | `correct`: [ids] | plus_minus (or zero_one) / item / keys | at least 1 |
| `highlight_table` | `columns`, `rows` of `{id, cells}` (4+) | `correct`: [row ids] | plus_minus (or zero_one) / item / keys | at least 1 |
| `bowtie` | `condition` (3-6), `actions` (4-6), `parameters` (4-6) | `condition`, 2 `actions`, 2 `parameters` | zero_one / target / 5 | 1 + 2 + 2; standalone only |
| `ordered_response` | `options` (4-6) | `sequence`: every id | dichotomous / item / 1 | order all |
| `calc_fib` | `units`, `rounding` (whole, tenth, hundredth) | `answer` (already rounded), `tolerance` | dichotomous / item / 1 | numeric |
| `hotspot_image` | `image` (in `site/src/q-img/`), `alt`, `regions` (rect 4, circle 3, poly 6+ coords) | `correct`: region id | dichotomous / item / 1 | select 1 |

Option, row, column, group and region ids are distinct lower-case ids within the item. The scoring library
(#1564) scores from these fields; highlight reads its model from the item (master plan decision 4).

### Case studies

`case_id`, `exam`, `title`, `setting`, `client_summary`, `client_need_tags`, `references`, `status`,
`author_id`, `checked_by`, `checked_date`, `guideline_flags`, `item_ids` (`<case_id>-1` to `-6`) and `tabs`.
A tab is `{"tab": "Nurses' Notes", "version": 1, "entries": [...]}`; versions of a tab count up from 1 and
each later version is the whole tab as it reads by then. An entry is `{"time": "1330", "text": ...}` or
`{"time": ..., "table": {"columns": [...], "rows": [[...]]}}` (time optional, 24-hour). Each item's
`exhibit_refs` picks one version per tab it shows, and a later step never shows an earlier version.

## Status flow (accuracy process, master plan #1560)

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

## Mechanical checks (validator and build)

Schema and type rules above; plain ASCII; ID formats and blocks; new items never `published`; every option
has a rationale; 1+ reference per item and case; clinical numbers covered by `number_sources`; case items in
step order with the right function and forward-only tab versions; a published case only with published
items; hot spot images present; PN keys that use RN-only verbs (assess, evaluate, titrate, delegate, develop
or initiate the plan, initial teaching, triage) give a warning so the author re-reads the item for PN scope.
Exact duplicates (stem plus every choice) fail; 90 percent near duplicates are warnings.

Fixture test: `scripts/test_nclex.py` (in `ci_fixtures.py` as `NCLEX`).

## Style guide, scope, house tables and guideline register (#1562)

To be written by #1562: RN vs PN scope verbs, delegation rules, prioritization frameworks, NCSBN terms, the
item-writing checklist, the self-check checklist for every PR body, the house lab table
(`site/content/nclex_labs.json`) and the guideline register behind `guideline_flags`.
