# Property and Casualty files (P&C setup, issue #55)

Part of the shared workflow. Moved out of `WORKFLOW.md` on 2026-10-21 so
every run reads only the rules its job needs; the content is unchanged.
The core rules in `WORKFLOW.md` still apply.

Same flow as Life and Health: one pull request per item, it adds one file to
`incoming/`, checks run, Muse reviews and merges, the watcher runs
`scripts/merge_wave.py`, which routes the file to the right bank by its name.

| Item | Branch | File in `incoming/` | Goes into |
|---|---|---|---|
| General batch N (1-6) | `pc-general-N` | `PC_General_N.csv` | `PC_General_Bank.csv` |
| State wave N | `pc-wave-N-<ST-ST-ST>` | `PC_Wave_N_<ST-ST-ST>.csv` | `PC_State_Questions.csv` |

Both banks live in `question-bank/` and `site/data/` (kept identical, like the
`LH_` files). Any file whose name starts with `PC_` is Property and Casualty;
any other name is Life and Health.

- General batch columns (exact, in order):
  `ID, Batch, Line, Section, Question, Choice A, Choice B, Choice C, Choice D, Answer, Explanation, Reviewed`
  Line is `Property` or `Casualty`. IDs are `P-001...` for Property and
  `C-001...` for Casualty, continuing the bank's sequence per letter. Batch
  is the batch number and must match N in the file name. No source columns,
  same as the Life and Health general bank. Leave `Reviewed` empty.
- State wave columns: the same 14 headers as a Life and Health wave.
  IDs are `PC-<ST>-001...` (for example `PC-CA-001`), so they never collide
  with Life and Health IDs like `CA-001`. State matches the ID's code.
- The validator rejects an ID that exists in any bank, a Line that is not
  Property or Casualty, an ID letter that does not match its Line, and a
  `_General_` file with state headers (or the reverse).
- The site builds the Property and Casualty exam (exam page, Property only
  and Casualty only pages, topic pages, and one state page per state) as
  soon as the `PC_` banks have rows. P&C state pages are separate from the
  Life and Health ones (`states/<state>-property-and-casualty-practice-exam.html`).
- Order (master plan #11): all 6 general batches merge before any P&C state
  wave, so a state page never shows up without general questions.
- The bank list lives in `scripts/banks.py`. A later exam's setup PR adds
  its entry there; the validator, merger, duplicate scan and Monday link
  check all read that list.

Waves only reach `incoming/` on `main` through a merged pull request.
Each author agent (Claude, Codex) keeps at most two wave pull requests
open at a time, so reviews don't pile up. Before opening a wave pull
request, run `python3 scripts/status.py --guard`; if it stops you, log
the skip and end the run without opening the pull request. Trevor gave Muse standing
permission to merge (2026-10-05; extended to Codex's PRs 2026-10-20);
author agents never merge their own pull requests.
