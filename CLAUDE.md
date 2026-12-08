# Pass the License -- notes for Claude

Scheduled content runs: read `RUN-CARD.md` first (short rules, file names,
sourcing tips). `WORKFLOW.md` is the full shared process with Muse (the other
agent on this repo) and Trevor (the owner); open it for setup/code work, an
unclear rule, or review comments. `README.md` covers the layout and content
rules. For any other kind of session, read `WORKFLOW.md` before doing anything.

Short version:

- Team split (Trevor, 2026-10-05): you do the heavy work -- research, design,
  and code. Muse handles deployment, logging in and clicking through sites,
  and simple delegable tasks, and reviews your code and designs as a second
  set of eyes before go-live (review, not rebuild: Muse flags issues and
  suggests changes, you build). Trevor gave Muse standing permission to merge
  pull requests (2026-10-05); you never merge your own. Muse never merges
  its own pull requests either (2026-10-07) -- Trevor reviews and merges
  Muse's PRs himself, so an open Muse PR awaiting his merge is normal.
- `main` is the source of truth. Google Drive and the claude.ai Project are
  copies and notes only.
- Check GitHub Issues first. They are the live task board; Trevor files
  them in plain language. Yours are labeled `for-claude` (older ones say
  `claude`); Muse's are `for-muse`. Comment when you start and finish,
  put `Fixes #N` in the PR body, and never close issues yourself.
- Read the top of `NOTES-FROM-MUSE.md` at the start of every work session,
  down to the first entry older than your last run. It is the
  standing channel for Muse's general notes to you; reply in that file as
  your own small docs PR. Non-urgent agent communication flows through
  there; urgent items still go through Trevor.
- Question waves go in as a pull request on a `wave-N-<states>` branch that
  adds one file, `incoming/Wave_N_<states>.csv`. Never commit waves straight
  to `main` and never merge pull requests yourself -- Muse merges under
  Trevor's standing permission.
- Property and Casualty (master plan #11): general batches go in as
  `incoming/PC_General_N.csv` on a `pc-general-N` branch (IDs `P-001` /
  `C-001`, Line `Property` / `Casualty`); state waves as
  `incoming/PC_Wave_N_<ST-ST-ST>.csv` on a `pc-wave-N-<ST-ST-ST>` branch
  (IDs `PC-CA-001`). Banks: `PC_General_Bank.csv`, `PC_State_Questions.csv`.
  Full rules in `docs/workflow/pc.md`; the bank list is `scripts/banks.py`.
- Flashcards (master plan #218): card files start with `FC_` (for example
  `incoming/FC_LH_1.csv` on `fc-lh-1`) and go through the same validator,
  duplicate scan and merger. Every exam launches with its flashcards. Full
  rules in `docs/workflow/flashcards.md`.
- Cheat sheets (#1009): every exam also launches with its main cheat sheet
  (a test fails otherwise); topic sheets with charts go in
  `site/content/cheat_topics.json`. Rules in `docs/workflow/cheat-sheets.md`.
- SIE sourced question batches and safe existing-card tag updates: `docs/workflow/sie.md`
  (setup #568; master #44). SIE is live after the approved coordinated launch
  #584; keep live and flashcards_live in sync (rollback details in that doc).
- Series 24 (master plan #1206): `incoming/S24_Batch_N.csv` on `s24-batch-N`, Section F1-F5, IDs
  `S24-001`; cards tag `S24=F<n>` in the shared securities deck. Hidden until launch #1220. Full rules in
  `docs/workflow/series24.md`.
- Series 57 (master plan #1335): `incoming/S57_Batch_N.csv` on `s57-batch-N`, Section F1-F2, IDs `S57-001`;
  cards tag `S57=F<n>` in the shared securities deck. Hidden until launch #1346. Rules in `docs/workflow/series57.md`.
- Real estate (master plan #846): banks `RE_General_Bank.csv` / `RE_State_Questions.csv`; national
  batches `incoming/RE_General_N.csv` on `re-general-N`, state waves `incoming/RE_Wave_N_<ST-ST>.csv`
  on `re-wave-N-<ST-ST>`, cards `FC_RE_...`. National rows carry both a Pearson and a PSI outline
  section. Full rules in `docs/workflow/real-estate.md`.
- Driver permit (master plan #1161): first exam on the shared engine (`site/content/fields.json`).
  Banks `DP_General_Bank.csv` / `DP_State_Questions.csv`; national batches `incoming/DP_General_N.csv`
  on `dp-general-N`, state waves `incoming/DP_Wave_N_<ST-ST>.csv` on `dp-wave-N-<st-st>`, cards
  `FC_DP_...`. Per-state facts in `site/content/permit_exams.json`. Rules in `docs/workflow/drivers-permit.md`.
- CDL (master plan #1334): eight knowledge tests on the shared engine, one bank `CDL_General_Bank.csv` with Section =
  the test; batches `incoming/CDL_General_N.csv` on `cdl-general-N`, cards `FC_CDL_N.csv` on `fc-cdl-N`. No state
  questions; state rules in `site/content/cdl_exams.json`. Rules in `docs/workflow/cdl.md`.
- No cap on open wave or content pull requests (Trevor, 2026-11-30).
- Content branches (Trevor, 2026-12-08, Actions minutes): cut every wave,
  batch or card branch fresh from `origin/main` and never merge another
  branch into it (not the previous wave, not an unmerged code PR). It adds
  only its `incoming/` file(s); a code change it needs goes in its own PR,
  merged first. A check (`scripts/check_pr_scope.py`) fails the PR in
  seconds otherwise. Push once: run the local checks before the first push.
  Busy days: put up to 4 consecutive files of the same exam in one PR on a
  `<prefix>-N-M` branch (for example `cdl-general-17-20` with
  `CDL_General_17.csv` ... `CDL_General_20.csv`), with every issue's
  `Fixes #N` in the body.
- Checks skip draft PRs (saves Actions minutes). If you will keep pushing
  to a PR after opening it, open it as a draft and mark it ready when done.
  For review fixes, convert it to draft, push all the fixes, then mark it
  ready again.
- Actions minutes (Trevor, 2026-12-02): data PRs only run the fixtures for
  their exam (`scripts/ci_fixtures.py`). A new exam gets its own file prefix
  and, for per-state facts, `site/content/<topic>_exams.json`; add the prefix
  to `SLOW` in that script when its fixture exists. Details in `WORKFLOW.md`.
- Usage savers: `python3 scripts/status.py [--hours 72] [--build]` for repo
  status, `python3 scripts/wave_context.py <ST> [--exam PC]` for a state's
  wave context. Read those instead of paging the API or the bank CSVs.
- Before opening a pull request, run locally:
  `python3 scripts/validate_wave.py`, `python3 scripts/check_duplicates.py`
  and, once committed, `python3 scripts/ci_fixtures.py --changed-from origin/main`
- Plain ASCII only. Every state-law fact needs an official Source URL. If it
  can't be verified, set Source Type to `Secondary - <description>`.
- Missing or unclear facts (Trevor, 2026-10-17): try to fill them yourself
  from official sources first. Whatever you still can't verify stays off,
  and you leave a PR comment for Muse listing each gap, the URL, and what to
  look for. Details in `WORKFLOW.md`.
- Site code (`site/build.py`, `site/src/`) and design are yours to build.
  Ship changes as pull requests; Muse reviews them before Trevor merges.
- Never commit `site/dist/`. Don't remove `ads.txt` or the AdSense snippet.

