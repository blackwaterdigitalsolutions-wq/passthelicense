# State-question license applicability (issue #234)

`site/data/state_applicability.json` is a reviewed sidecar keyed by stable
question ID. Incoming-wave and canonical CSV schemas do not change. Missing
entries mean **unclassified**, never shared. The build emits each reviewed
entry's `lines` array into state-question assets; missing entries emit `[]`.

Single-line pools require an explicit matching line. Full combined-family
tests retain all published state questions, including unclassified questions.
The existing Secondary-source exclusion still applies before publication.
General questions continue to use their existing Line column.

## Initial coverage and limits

On 2026-10-20, six of 1,278 published state questions are classified:

| IDs | Lines | Evidence checked |
| --- | --- | --- |
| CA-003 | Life, Health | CDI's reprint of Insurance Code 1749.3(c), including the life-only/accident-and-health licensees described in that section |
| CA-011 through CA-014 | Life | The cited enacted AB 1747, sections 1-2: Insurance Code 10113.71-10113.72 explicitly govern life policies |
| CA-025 | Health | The cited DMHC page, What is Cal-COBRA: continuation of group health coverage |

The metadata entries contain exact official evidence URLs and review notes.
Current Legislature section URLs returned 403; the official enacted text
cited by these four life questions was readable. Classification uses that
text's explicit life-policy scope; this change does not rewrite question facts.

California currently offers five eligible Life state questions and two Health
state questions (CA-003 is shared). The other 19 California questions, and all
1,253 published questions outside California, remain combined-only pending
individual review. There are no published P&C state questions yet; P&C filtering
is covered by synthetic fixtures, not invented legal classifications.

Setup discloses eligible and unclassified counts, unavailable state coverage,
and the actual set size if fewer questions than requested exist. State-only
sets with no eligible questions cannot start. Mixed sets with zero eligible
state questions explicitly say they contain general questions only. Choosing
All uses all eligible questions. The line selector stays available for
state-only study. Saved misses follow the current line/state/content choices;
retry and topic drill retain the original run's scope after reload.

## Continuing classification

1. Read the complete question and cited official rule. Determine applicability
   from the subject and rule, not its broad topic label. Shared producer rules
   may list both lines of that question's exam family. Never copy the family
   onto every row as a default.
2. Add an entry with `lines`, `basis`, exact official `url`, ISO `reviewed`
   date, and `fingerprint`. Use `fingerprint(row)` from
   `site/state_applicability.py` on the canonical CSV DictReader row. It ignores
   Reviewed and normalizes surrounding whitespace, so incoming waves can be
   merged without changing their headers. It covers all question/source fields.
3. Validate with `python3 scripts/test_applicability.py` and build the site.
   Changed question/source text, invalid lines, missing IDs, or absent evidence
   fail the build until reviewed metadata is updated or removed. New unmapped
   wave IDs remain combined-only automatically. A wave can include its sidecar
   entries; CI validates them in the temporary tree after merging the wave.
4. Muse reviews classifications and their cited evidence before merging.

CI runs metadata, selection, history and result fixtures on site/script PRs,
and builds after merging incoming waves into a disposable copy. The browser
suite is `scripts/test_applicability_browser.cjs`: build and serve site/dist
on localhost:8765, run with Playwright installed, optionally set
`PTL_TEST_BROWSER_PATH` and `PTL_TEST_EVIDENCE_DIR`. External requests are blocked.

## Existing local attempts

New saves record their license scope. Resume checks that the original questions
still fit it, without changing question order, answer order, picks, flags,
position, elapsed time, or time limit. A pre-fix save may use valid recorded
history lines when all its questions fit. Otherwise it resumes with a clearly
disclosed original combined-family scope on setup, quiz and results. Retry and
drill retain that disclosed scope. Starting a new test applies today's filter.

New history records mark the selection policy. Older single-line records that
contain state questions remain visible as older/unspecified attempts and do
not enter matching averages, since their state pools were not line-safe.
Combined-family and general-only comparisons keep their existing behavior.
