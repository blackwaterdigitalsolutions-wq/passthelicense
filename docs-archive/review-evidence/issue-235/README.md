# Issue 235 verification

Keyboard focus uses a 3px white inner band and 3px navy (#141b3d)
outer outline. The bands contrast 16.75:1 with each other. At least one
band exceeds 3:1 against every tested surface (paper, wash, navy hero
and footer, yellow selections, blue buttons, and answer backgrounds).
Forced colors uses a system CanvasText outline without a shadow.

The transparent homepage radio mirrors its ring onto the visible label.
Focus rules follow button shadows and the grid's position outline so
those states cannot override the keyboard ring. Focused elements have
scroll margins to clear the sticky header. Existing control corner
radii are preserved.

## Contrast ratios

| Pair | Before | After |
| --- | --- | --- |
| Focus outline against white | 1.45:1 | 16.75:1 (navy band) |
| Focus against light navy hero | 9.00:1 | 13.04:1 (white band) |
| Focus against selected yellow | 1.11:1 | 12.86:1 (navy band) |
| Dark correct answer letter/green | 1.87:1 | 8.96:1 |
| Dark wrong answer letter/red | 2.28:1 | 7.34:1 |
| Light correct answer letter/green | 5.37:1 | 5.37:1 |
| Light wrong answer letter/red | 5.60:1 | 5.60:1 |

## Checks performed

- `python3 site/build.py`: 118 pages built successfully.
- `node scripts/test_quiz_accessibility.cjs`: existing keyboard regression
  checks passed (quiz answers, navigation, review grid, resume, results,
  retry, source/report activation, and accessibility-tree assertions).
- `node scripts/test_focus_contrast.cjs`: passed in Chromium 153 at
  320x900 and 1280x900, in light and dark mode. Uses keyboard activation
  and inspects computed focus styles, answer-letter ratios, ancestor
  clipping, viewport clearance, and sticky-header clearance. Covers
  menu/nav, picker radio/select/button, home sample, newsletter,
  setup, quiz answers, flag, grid, submission, results, retry/start-over
  controls, feedback input, and forced-colors focus.
- Wrong answers still include the explicit correct answer letter in
  feedback. Radio checked state and selected-control semantics are retained.

To reproduce, build and serve `site/dist` on localhost:8765, with
Playwright available. Use `PTL_TEST_BROWSER_PATH` for a custom Chromium
executable and `PTL_TEST_EVIDENCE_DIR` to save screenshots and computed
answer ratios. External requests are blocked and no forms are submitted.

This is browser automation and visual inspection, not a manual screen-reader
or complete WCAG audit. Screenshots below are representative after views;
the before values above come from the original declared colors.

## Representative screenshots

- [Light phone picker](light-320-picker.png)
- [Dark phone picker](dark-320-picker.png)
- [Light phone answers](light-320-answers.png)
- [Dark phone answers](dark-320-answers.png)
- [Light desktop answers](light-1280-answers.png)
- [Dark desktop answers](dark-1280-answers.png)
- [Light desktop review grid](light-1280-grid.png)
- [Dark desktop sample](dark-1280-sample.png)

All screenshots use the local build with self-hosted fonts. AdSense,
ads.txt, and all five empty hidden ad placeholders are unchanged.
