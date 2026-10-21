# Issue 236: answer review

Results offer two keyboard-operable buttons in a named group. `aria-pressed`
marks the active view and a status line reports the shown count. Missed
questions, including unanswered ones, are the default when present. A
perfect score defaults to all questions. Each answer keeps its original
position and shuffled letter, explanation, stable report ID, and any
available official source. General-bank questions have no empty citation.

The review view changes only the presented list. The score, history,
topic drills, and retry pool still use the original attempt data. Results
stay in their existing order; results layout is tracked separately in #245.

## Verification

- `python3 site/build.py`: 118 pages built.
- `node scripts/test_exam_review_browser.cjs`: passed in Chromium 153.
  Covers a state exam with correct, wrong, and unanswered responses;
  shuffled answer letters; source and report links activated with Enter;
  pressed state in the accessibility tree; unchanged score/history after
  switching; retry from the all-answer view; a perfect score; and an
  unanswered 100-question exam at 320px with no horizontal overflow.
- Existing `test_quiz_accessibility.cjs`, `test_results_copy.cjs`,
  `test_results_browser.cjs`, `test_history.cjs`, and
  `test_history_browser.cjs` passed.

To reproduce the browser check, serve the generated `site/dist` locally
on port 8765 with Playwright available. Set `PTL_TEST_BROWSER_PATH` for
another Chromium executable. `PTL_TEST_EVIDENCE_DIR` saves screenshots.
External requests are blocked, and feedback forms are not submitted.

Representative local renders:

- [State missed view at 320px](state-missed-phone.png)
- [State all-answer view at 320px](state-all-phone.png)
- [Perfect score at 320px](perfect-phone.png)
- [100-question review at 320px](long-exam-phone.png)
- [100-question review at 1280px](long-exam-desktop.png)

These checks use browser automation and accessibility-tree inspection;
they do not claim a manual screen-reader audit.
