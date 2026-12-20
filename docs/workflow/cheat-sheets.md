# Cheat sheets

Issues: #850 (main sheets), #999 (print columns), #1009 (expansion, master), #1014 (topic sheets).

## Standing rule: every exam launches with its cheat sheet

Per Trevor (2026-12-01, #1009), every live exam has a main cheat sheet, the
same way it launches with its flashcards. The build prints
`live exams missing a sheet: [...]` and `scripts/test_cheat_topics.py` fails
unless that list is empty, so an exam cannot go live without one. Real estate
joins the check when `REAL_ESTATE_LIVE` turns on (#919, sheet in #1019).

## Main sheets

`site/content/cheat_sheets.json`: one entry per exam slug, sections of
`[card ID, short wording]`. The short wording restates the card in fewer
characters, plain ASCII, and adds no fact the card does not state. Built only
while the exam and its deck are live.

## Topic sheets

`site/content/cheat_topics.json`: one printable page on a single subject, with
charts. Key = page slug, which starts with the exam slug
(`series-7-options` -> `cheat-sheets/series-7-options.html`).

- `exam`, `title`, `blurb`, `sections` (same rules as main sheets), `figures`.
- Figures are drawn at build time by `site/cheat_visuals.py`: `payoff`
  (option positions), `price_yield`, `current_yield`, `coinsurance`,
  `share_of`, `moneyness`, `steps` (timeline), `scale` (two bands), `boxes`
  (grouped coverages), `table`, `card_images` (each cited card's own picture and term, such as hazmat placards;
  every cited card must have an image, #1376). Payoff, yield and coinsurance numbers are
  computed, not typed.
- Every figure lists `cards` it illustrates; a worked example also lists the
  published `questions` it follows. The build stops on any ID that is not a
  visible card in the exam's deck or a question in its bank. The web page shows
  these as "Based on" links; print hides them.
- A table or caption may only restate what its cards say, or arithmetic that
  follows from them.
- Aim for 3 to 6 figures and 12 to 30 entries so the page prints on one Letter
  page. Check with `node scripts/test_cheat_sheets_browser.cjs` (finds topic
  sheets from the hub) and `python3 scripts/test_cheat_topics.py`.

New topic sheets are listed on the cheat sheet hub, the exam's main sheet, and
the exam page automatically.

A hidden registry exam (`live: false`) still gets its sheets, built as hidden previews: noindex, off the hub and the
sitemap, and reachable only from the hidden exam page. `test_cheat_sheets_browser.cjs` lists the NCLEX previews by
name, because the hub doesn't show them until launch.

## Downloadable PDFs and pin images (#1750)

Every public main sheet and topic sheet can have a one-page PDF, offered as a "Download PDF" button next to
"Print cheat sheet". The Cloudflare build has no browser, so the PDFs are made ahead of time and committed
in `site/src/sheet-pdfs/`, like the guide PDFs:

- `python3 scripts/sheet_pdf.py` builds the site and prints every sheet in the sitemap with headless Chromium,
  using the sheet's own print layout plus a small Blackwater logo in the footer. It writes `<slug>.pdf`,
  `<slug>.pdf.src` (a hash of the sheet it printed) and, for each main sheet, a 1000x1500 Pinterest image
  `<slug>-pin.jpg`, and rewrites `docs/pinterest/sheet-pins.csv` for Pinterest's bulk upload.
  `python3 scripts/sheet_pdf.py <slug> ...` redoes just those sheets; `--check` lists any that are missing or
  out of date; `--prune` also deletes the files of sheets that are no longer public.
- `build.py` offers a PDF only while its hash still matches the sheet being built. When a sheet's entries
  change (a card edit, a new topic entry), its button is left off with a build warning until the PDF is made
  again, so a visitor never downloads an old version. Content PRs don't need to touch the PDFs: refresh them
  in a separate small PR after content lands.
- Hidden sheets (exams not live yet) are not in the sitemap, so they are never printed or offered.
- PDFs and pins are served from `/assets/sheets/` with `X-Robots-Tag: noindex`, so the HTML sheet is the page
  that shows in search.
- Checks: `python3 scripts/test_sheet_pdf.py` (the committed files) and `python3 scripts/test_cheat_topics.py`
  (the build offers current PDFs only, never on a hidden sheet).
