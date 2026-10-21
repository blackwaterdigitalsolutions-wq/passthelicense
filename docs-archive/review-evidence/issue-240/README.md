# Issue #240: scope-aware quiz pace

Before the change, a 25-question New York Life and Health combined exam showed 25:00 on its state page and 30:00 after choosing New York on the general page. Browser runs saved limits of 1500 and 1800 seconds respectively. The state fact cites the PSI candidate bulletin and identifies 150 questions in 2.5 hours; that is 60 seconds per question for this combined scope.

The build now emits per-state, per-scope seconds per question only when a verified Exam length fact names the matching scope and supplies both count and time. A single-line selection never inherits a combined exam pace. Missing or ambiguous facts use a clearly labeled generic 72 seconds per question. The setup preview and started timer use the same resolution and actual generated question count. A resumed run retains its stored limit and elapsed time.

Browser captures:

- [New York state page, phone](ny-state-phone.png)
- [New York selected on general page, phone](ny-general-phone.png)
- [New York selected on general page, desktop](ny-general-desktop.png)
- [Property-only generic fallback, phone](single-line-fallback-phone.png)
- [Ambiguous fact generic fallback, phone](ambiguous-fallback-phone.png)

Verification: `python3 site/build.py` (118 pages), `python3 scripts/test_exam_pace.py`, and `node scripts/test_quiz_pace_browser.cjs` with a local HTTP server and Chromium. The browser check covers route parity, Washington's distinct single-line pace, unsupported single-line scope, thin state-only pool, untimed mode, and a resumed attempt with its original allowance and elapsed time. Existing quiz setup, applicability, accessibility, and results-copy checks passed.
