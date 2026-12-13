# Flashcards pipeline

Setup issue: #450. Master plan: #218. Read WORKFLOW.md and the agent notes
first. Code: `scripts/cards.py` (rules), `scripts/banks.py` (deck registry),
tests in `scripts/test_cards.py`.

## Standing rule: every exam launches with its flashcards

Per Trevor (2026-10-24), every exam on the site ships with its flashcard deck
and glossary entries at launch: Life and Health, Property and Casualty,
Series 6, and later SIE, Series 7, 63/65/66, adjuster (#219) and anything
after. When a new exam is set up:

- Insurance-style exam: its setup PR adds a `CARD_DECKS` entry in
  `scripts/banks.py` and empty card banks.
- Securities exam: its cards go in the shared `SEC_Cards.csv`. Its setup PR
  lists the outline sections in `EXAMS` (so card sections are checked) and
  its plan opens card batches next to the question batches.
- The exam does not go live until its deck is merged.
- It also needs its main cheat sheet (`docs/workflow/cheat-sheets.md`, #1009).

## Card type

Term on the front, plain-English meaning on the back. Not converted
multiple-choice questions. One idea per card. No filler, no near-duplicates.

## Banks (question-bank/, copied to site/data/, kept identical)

| Deck | Bank | IDs |
|---|---|---|
| Life and Health general | `LH_Cards.csv` | `FC-L-001`, `FC-H-001` |
| Property and Casualty general | `PC_Cards.csv` | `FC-P-001`, `FC-C-001` |
| Securities (shared) | `SEC_Cards.csv` | `FC-SEC-001` |
| L&H state decks | `LH_State_Cards.csv` | `FC-LH-CA-001` |
| P&C state decks | `PC_State_Cards.csv` | `FC-PC-CA-001` |

IDs continue the sequence per letter (or per state). Read the live bank and
any open card PR before numbering. `status.py` prints card counts per deck;
`wave_context.py <ST> --cards [--exam PC]` prints a state's cards, the next
card ID and the verified state facts.

## Files and branches

| Item | Branch | File in `incoming/` |
|---|---|---|
| L&H general batch N | `fc-lh-N` | `FC_LH_N.csv` |
| P&C general batch N | `fc-pc-N` | `FC_PC_N.csv` |
| Securities batch N | `fc-sec-N` | `FC_SEC_N.csv` |
| NCLEX batch N (#1599) | `fc-nclex-N` | `FC_RN_N.csv` and `FC_PN_N.csv` (Topic = a client need of that exam) |
| L&H state wave N | `fc-lh-wave-N-<ST-ST>` | `FC_LH_Wave_N_<ST-ST>.csv` |
| P&C state wave N | `fc-pc-wave-N-<ST-ST>` | `FC_PC_Wave_N_<ST-ST>.csv` |

There is no cap on open card PRs (Trevor, 2026-11-30). There is no Reviewed column.

## Headers (exact, this order)

- General (L&H, P&C): `ID, Line, Topic, Term, Definition, Also Known As,
  Related, Source, Source URL, Source Type`
- Securities: `ID, Exams, Term, Definition, Also Known As, Related, Source,
  Source URL, Source Type`
- State: `ID, State, Topic, Term, Definition, Also Known As, Source,
  Source URL, Source Type`
- Driver permit (#1226): the general or state header above plus `Image, Image Alt`
  at the end. The DP banks always carry both columns; a card file without images may
  leave both off.

## Column rules (enforced by validate_wave.py)

- **Line / Topic:** general cards use the exam's Line names; Topic must be a
  Section of that Line in the general question bank (for example Life,
  `Policy Types`). State cards use a Topic already in the state question
  bank. This keeps cards lined up with the practice-test topics.
- **Exams (securities):** semicolon list of `TAG=section`, e.g.
  `S6=F3; SIE=2`. Tags: SIE, S6, S7, S63, S65, S66. Series 6 sections are
  checked (F1-F4); other exams accept a syntactically valid section until their setup PR lists
  the outline. Tag every exam the term really applies to, so later decks
  reuse the card and a fix applies everywhere. Re-tag an existing card
  instead of writing a second one.
- **Term:** up to 60 characters, unique in the deck (state decks: unique per
  state), case and punctuation ignored. Also checked against every Also
  Known As entry in the deck.
- **Definition:** plain English, one or two sentences, must not start by
  repeating the term. Target under 160 characters (warning above), hard cap
  240 (fits the 8-per-sheet printed card).
- **Also Known As:** semicolon list of synonyms and acronyms (for example
  `ADB; accidental death benefit`). The quiz term links (#468) match on Term
  plus these, so fill them in.
- **Related:** semicolon list of other terms in the same deck. A term not in
  the deck yet is a warning (it may land in a later batch); the site drops
  links it cannot resolve.
- **Sources:** required on state and securities cards (Source, HTTPS Source
  URL, Source Type), same standards as their question banks. Can't verify:
  Source Type `Secondary - <description>` and the card stays hidden. Optional
  on L&H and P&C general cards, but all three or none; add one where the
  definition comes from a statute, NAIC model or federal rule.
- Source Type must be Statute, Regulation, Official guidance, State insurance
  department, or Secondary - followed by a nonempty verification gap. Arbitrary
  labels are errors, so unverified content cannot masquerade as verified.
- Pending card batches are processed in numeric batch/wave order (2 before 10).
  Term/alias collisions across pending batches are errors, just like bank collisions.
- **Image / Image Alt (driver permit only, #1226):** same rules as question images
  (#1164): a lower-case file name in `site/src/q-img/` (svg, png or webp, at most
  100 KB), alt text required with an image and an image required with alt text, and
  the file added in the same PR and listed in `site/src/q-img/SOURCES.md`. The study
  tool shows the picture on the term side at a fixed size (120 px, 96 px on phones,
  on a white plate in dark mode), and printed cards put it on the front only. The
  build copies only the files a card uses. Browser test:
  `scripts/test_flashcards_images_browser.cjs`.
- Plain ASCII everywhere.

## Content guidance

- General decks: about 250 cards per exam in batches of about 50 by topic
  (the validator warns outside 30-70). Start from the terms in our questions
  and explanations for those topics, then fill real gaps.
- P&C: describe ISO form concepts in our own words; do not copy form text.
- State decks: target 25 cards, floor about 15, up to about 40 where there
  is real material. State-specific facts and terms only; do not restate a
  general term with the state name added (the duplicate scan warns). Reuse
  `site/data/state_facts*.json` and the sourced state questions first.
- Not in the glossary: state cards (they live on state pages and in state
  decks).

## Existing securities card tags

New incoming rows remain append-only. To reuse an existing card for SIE, use the
reviewed tag-only local mirror update path in `docs/workflow/sie.md` and
`scripts/retag_cards.py`. Never reimport its ID or term as a new card. That workflow
explicitly permits both canonical SEC bank copies in the coverage PR, preserves
other exam tags and sources, and requires Muse review before merge.

## Before the PR

`python3 scripts/validate_wave.py` and `python3 scripts/check_duplicates.py`
(both cover card files). `python3 scripts/cards.py` runs the card checks
alone. Commit only the item's file. Merging is the usual
`scripts/merge_wave.py`, which appends to both bank copies and archives the
file.

## Sample cards

`scripts/fixtures/cards/` holds five sample cards per deck (official sources on state and securities cards). The
tests use them, and site work (#466, #467) can build against them before the
first batch merges. They are not in the live banks.

## The study tool (issue #466)

- `site/flashcards.py` reads the card banks; `site/src/flashcards.js` is the tool (plain ES5, minified by
  the build like `quiz.js`); templates `flashcards_deck.html` and `flashcards_hub.html`; styles at the end of
  `site/src/site.css`; tests `scripts/test_flashcards.py` (loader, and `--browser-fixture DIR` which builds a
  full site with synthetic cards) and `scripts/test_flashcards_browser.cjs` (run in CI against that fixture).
- URLs: `/flashcards/<exam slug>` per deck (`life-health`, `property-casualty`, `series-6`) and a hub at
  `/flashcards/`. Card data is `assets/q-fc-<exam slug>.js`, so it sits under the existing Cloudflare rate
  limit on `/assets/q-*`.
- A deck page is built as soon as its bank has at least one visible card. Until the exam's
  `flashcards_live` flag in `site/content/exams.json` is true, the page is `noindex`, out of the sitemap and
  unlinked (a preview). The hub lists only live decks; if none is live it is `noindex` and lists the previews.
  Flipping the flag is the launch switch (#473), in its own small PR.
- Progress and settings live in `localStorage` per deck (`ptl-fc-marks:`, `ptl-fc-run:`, `ptl-fc-opts:`
  plus the deck slug). The tool never sends them anywhere.
- One hidden ad placeholder, `cards-below`, under the card area. It is hidden while a deck is being studied
  (`html.fc-studying`) and never sits between card flips.
- Preview a fixture by hand:
  `python3 scripts/test_flashcards.py --browser-fixture /tmp/ptl-fc-fixture`, then serve
  `/tmp/ptl-fc-fixture/site/dist` with `python3 -m http.server`.

## The glossary (issue #467)

- Pages: `/glossary/life-health`, `/glossary/property-casualty` and one `/glossary/securities` for every securities
  exam, plus a hub at `/glossary/`. Built from the same card banks as the flashcards (no separate content), by
  `site/glossary.py` and `site/templates/glossary.html`; `site/src/glossary.js` adds the search.
- Every term is in the page HTML (A-Z list with an anchor per term, then a "Browse by topic" index), so it works
  without scripts and is readable by search engines. With scripts: instant search over terms, also-called names
  and definitions; letter links that gray out when nothing matches; the A-Z / By topic switch; and, on the
  securities page, an exam filter (SIE, Series 6, Series 7, ...) that also filters the topic view.
- A card shows "Study this card" when a flashcard deck page exists for it (`/flashcards/<exam>#card=<ID>`
  opens that card's topic with the card first), its source when it has one, and "See also" links for `Related`.
- Gating is the same as the flashcards: a glossary is built once a bank has cards and stays `noindex`, out of
  the sitemap and unlinked until the exam's `flashcards_live` flag is on. The securities glossary shows every
  securities exam while none is live, and only live exams' cards (and filter chips) after the first one is.
- Exam names and outline section names for the securities topic view are in `securities_outlines` in
  `site/content/exams.json`. Series 6 uses its function names from `securities_defs`; add an exam's outline there
  when that exam is set up. Cards whose exam has no outline entry show as "Section <n>".
- Structured data: `DefinedTermSet` with each term's name and link (definitions are not repeated in the markup).
- One hidden ad placeholder, `glossary-mid`, after the middle letter section.
- Tests: `scripts/test_glossary_browser.cjs` runs in CI against the same fixture as the flashcard test.

## Quiz links to the cards (issue #468)

- On a quiz page for an exam whose flashcards are live, `build.py` adds `window.PTL_TERMS_CFG` and
  `assets/termlinks.js`. Exams that are not live get neither, so nothing about a hidden deck leaks.
- Nothing changes while a question is being answered. Once the explanation shows (and in the end-of-test review),
  up to three card terms in it get a quiet dotted underline. Matching is whole words, case-insensitive, on the
  card's term or any "Also Known As" name; each term is underlined at its first appearance and the more specific
  (longer) terms win, so very common words do not underline everywhere. Tapping or clicking a term opens a small
  definition with "Study this card" (`/flashcards/<exam>#card=<ID>`); Escape, Close, a click elsewhere or
  tapping the term again closes it, and focus returns to the term.
- The card data file is the same `assets/q-fc-<exam>.js` the flashcard page uses. It is fetched the first time
  an explanation is shown, not on page load.
- On the results screen, one quiet line offers flashcards for the topics most missed (up to three), linking to
  `/flashcards/<exam>#topic=<key>`. General-bank questions map to card topics by line and topic name
  (`life-annuities`); securities questions by outline section (`f1`). State-law questions have no cards yet, so
  they add no line.
- quiz.js has three one-line hooks (`PTL_TERMS.decorate` for the explanation and the review list, and
  `PTL_TERMS.results`); everything else is in `site/src/termlinks.js`. `scripts/test_termlinks_browser.cjs` runs in CI.

## State decks on the site (issue #471)

`site/flashcards.py` `load_state` reads `LH_State_Cards.csv` / `PC_State_Cards.csv`. The build writes one file per
state, `assets/q-fc-<deck>-<ST>.js`. Once an exam's `flashcards_live` flag is on, its state pages show a "Key
[State] terms" section (only for states with merged cards) and the tool gets an "Add your state" picker
(`General + state` or `Just state`). Browser test: `scripts/test_flashcards_states_browser.cjs`.

