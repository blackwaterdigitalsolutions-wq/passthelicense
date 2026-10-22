# Guide PDF print layout (issue #206)

Publication-style PDF for each guide: navy masthead with the exam timeline,
byline, main column plus a side rail (quick answer, pull quotes, boxes),
author box and disclaimer. Letter size, 3 pages max, plain ASCII, no ads.

Draft stage: `guides/*.txt` are the four launch drafts in this layout for
Trevor's review. They move into `site/content/guides/` only after he
approves them. Not wired into `build.py` yet.

Render: copy `site/src/fonts/*.woff2` to `fonts/` and
`site/src/blackwater-logo.webp`, plus `brand/pass-the-license/ptl-logo-horizontal-for-dark-bg.svg` as
`logo-dark-bg.svg` next to these files, then
`python3 render.py guides/*.txt && node print.cjs` (needs Playwright).
