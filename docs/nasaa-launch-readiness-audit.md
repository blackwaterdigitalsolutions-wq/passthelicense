# NASAA launch readiness audit (issue #773)

Status: audit and gap fill only. Nothing is flipped live. S63, S65 and S66
stay `live: false` and `flashcards_live: false` in `site/content/exams.json`
until Trevor gives explicit launch authorization on the launch PR.

## Bank counts (after batch 11 and batch 12 merge)

- Shared bank rows: 589 (NASAA-001..589). Verified (non-Secondary): 572.
  Hidden `Secondary - <gap>` rows: 17 (NASAA-547..563, from batch 11).
- Tagged counts overlap and must not be added. Planned total stays 550 unique.
- Verified rows per exam (all sections overlap across exams):
  S63 257, S65 524, S66 476. Union of verified tagged rows: 572.

## Full-set draw readiness (verified rows vs official draw, no borrowing)

| Exam | Section | Verified | Draw | Status |
|------|---------|----------|------|--------|
| S63 | I | 19 | 3 | ok |
| S63 | II | 4 | 3 | ok (thin) |
| S63 | III | 24 | 7 | ok |
| S63 | IV | 11 | 8 | ok (thin) |
| S63 | V | 64 | 5 | ok |
| S63 | VI | 44 | 7 | ok |
| S63 | VII | 22 (was 6) | 12 | ok after batch 12 |
| S63 | VIII | 69 | 15 | ok |
| S65 | I | 61 (was 51) | 20 | ok |
| S65 | II | 95 | 32 | ok |
| S65 | III | 63 | 39 | ok |
| S65 | IV | 305 | 39 | ok |
| S66 | I | 17 (was 7) | 8 | ok after batch 12 |
| S66 | II | 64 | 17 | ok |
| S66 | III | 58 | 30 | ok |
| S66 | IV | 337 | 45 | ok |

Target differences: S63 scores 60 questions (plus 5 unscored), S65 130
(plus 10), S66 100 (plus 10). Counts above are scored draws only. The gaps
were closed with sourced questions (FINRA Rules 2210, 2264, 2360, FINRA
social media guidance, NIST statistics handbook), not filler. S63 II (4 vs 3)
and IV (11 vs 8) pass with little repeat variety; more rows would help later.

## Flashcards and glossary

SEC_Cards.csv has 696 cards. Tagged: S63 139, S65 326, S66 266 (reuse
included, so these are not additive). Thin card sections: S63 VII (3),
S63 II (2), S66 I (4). The roughly 250 useful-term target is met by unique
terms across the shared card file; no per-exam 250 is assumed. Follow-up:
add cards for the thin sections.

## Checks run

Passing locally: test_securities, test_sie, test_s7, test_s7_site, test_cards,
test_flashcards, test_applicability, test_official_pass, test_stale_facts,
test_api_schema, JS suites, full `site/build.py`, `check_links.py`.
Batch 12 validator: valid; duplicate scan: 0 exact. A launch rehearsal in a
scratch copy (all flags on) built practice, hub, guide, topic and glossary
pages with no Secondary text leaked. `test_nasaa.py` passes apart from the
byte-identical mirror check, which only failed because my scratch merge
wrote CRLF; the real merger writes both copies identically. The browser
fixture (`test_nasaa_browser.cjs`) is left to CI.

## Coupled rollback plan

Keep one `live` and one `flashcards_live` per exam, all three enabled in one
reviewed launch PR (practice, cards, glossary and discovery together).
Rollback is a single revert of that PR, or setting all six flags false and
rebuilding. Any per-exam stagger needs a recorded owner decision.

## Gaps for Muse

- 17 hidden Secondary rows (NASAA-547..563: theory/performance math,
  ownership/per stirpes/UTMA, dollar-cost averaging, QDIA) need official
  sources before they can count.
- No build fix needed: `site/securities.load_bank` skips any Source Type starting
  with Secondary before building questions (covered by `test_nasaa.py`), so none
  of NASAA-547..563 can reach practice, card or glossary pages.
- Launch authorization is not inferred from the unpacking request; verify
  Trevor's current authorization on the launch PR.
