# Issue #239: quiz setup preview

The setup screen shows the exact set size and general/state mix above Start. It uses the same selection function as the started run. It names practice or exam mode and shows the actual exam allowance when timed. The All option displays the eligible pool size, and numeric selections explain when a thin pool caps the requested count. Loading, failed state assets, and empty line-specific pools have explicit messages.

Phone captures (320px viewport):

- [Default mixed setup](default-phone.png)
- [Timed exam setup](timed-phone.png)
- [Property-only state-law selection](single-line-phone.png)

Verification: `python3 site/build.py`; `node scripts/test_applicability.cjs`; `node scripts/test_quiz_setup_browser.cjs` with a local HTTP server and Chromium; existing applicability, accessibility, results, history, and results-browser checks. The browser check compares the preview with the persisted started run across 10, 25, 50, 100, and All, plus practice/timed/untimed modes, async state loading, asset failure, and keyboard input.

Issue #240 covers timer consistency across quiz entry points separately. This change does not expand question content.
