# Run card: scheduled content runs

Read this first on a scheduled wave or batch run. It is a short copy of the
rules you need most. `WORKFLOW.md` and `CLAUDE.md` still win if they differ;
open `WORKFLOW.md` only for the cases listed at the bottom. Updated 2026-10-18.

## 1. Find the work (GitHub REST only; GraphQL is blocked)

- There is no cap on open content PRs (Trevor, 2026-11-30); never skip work
  because PRs are waiting on review.
- Take the open issue labeled `wave` + `for-claude` (or `claude`) with
  no exam label (`pc`, `sie`, `series-7`, `series-6`, `nasaa`), not `blocked`,
  with no open PR, lowest wave number first.
- Else the master plans in order #11, #44, #45, #46, #47 (see the run prompt).
- Comment "Starting this." on the issue before you begin.
- Shortcut: `python3 scripts/status.py` prints open PRs (with checks), issues
  by owner and recent merges in one go. It also lists state facts whose
  `verified` date is older than 6 months (`--stale-facts` prints only that).

## 1b. Get the state context in one command

`python3 scripts/wave_context.py <ST> [<ST> ...] [--exam PC]` prints, per
state: next ID, live rows by topic (fill thin topics first), source domains
already used, every existing question (avoid repeats), notes lines that
mention the state (blocked sites, workarounds), and style samples. Use it
instead of reading the bank CSVs.

## 2. Files and branches

| Item | Branch | File in `incoming/` |
|---|---|---|
| Life and Health wave N | `wave-N-<ST-ST-ST>` | `Wave_N_<ST-ST-ST>.csv` |
| P&C general batch N | `pc-general-N` | `PC_General_N.csv` |
| P&C state wave N | `pc-wave-N-<ST-ST-ST>` | `PC_Wave_N_<ST-ST-ST>.csv` |
| Real estate national batch N | `re-general-N` | `RE_General_N.csv` |
| Real estate state wave N | `re-wave-N-<ST-ST>` | `RE_Wave_N_<ST-ST>.csv` (see `docs/workflow/real-estate.md`) |
| Driver permit national batch N | `dp-general-N` | `DP_General_N.csv` |
| Driver permit state wave N | `dp-wave-N-<st-st>` | `DP_Wave_N_<ST-ST>.csv` (see `docs/workflow/drivers-permit.md`) |
| CDL batch N | `cdl-general-N` | `CDL_General_N.csv` (see `docs/workflow/cdl.md`) |
| Flashcard batch / wave | `fc-lh-N`, `fc-pc-wave-N-<ST-ST>`, ... | `FC_LH_N.csv`, ... (see `docs/workflow/flashcards.md`) |

State wave headers (exact, this order): `ID, State, Topic, Question,
Choice A, Choice B, Choice C, Choice D, Answer, Explanation, Source,
Source URL, Source Type, Reviewed`. Leave `Reviewed` empty. P&C general
headers and ID letters are in `docs/workflow/pc.md`.

## 3. Row rules

- Plain ASCII. One correct answer (A-D). Explanation is one or two real
  sentences. Original questions only.
- Keep distractors comparable to the correct choice in length and form.
  Avoid making the correct choice the only detailed sentence or list;
  the wave validator warns above 30% and fails above 35% single-longest
  correct choices per file. Ties do not count as single longest.
- IDs continue the state's sequence (next after `GA-012` is `GA-013`).
- Each state-law fact needs an official page in Source URL. If you can only
  read a mirror (Justia, Onecle, FindLaw), set Source Type to
  `Secondary - <description>`; the row stays hidden.
- Gaps you cannot verify: leave a PR comment for Muse with each gap, the URL,
  and what to look for. Try other official pages first.
- Topics already in the bank: Licensing and CE, Life Policy Provisions,
  Guaranty Association, Replacement, Accident and Health, Producer
  Regulation, Unfair Trade Practices, Annuities, Medicare Supplement.

## 4. Before the PR

Branch fresh from main: `git fetch origin main && git checkout -B <branch> origin/main`.
Never merge another branch (an earlier wave or a code PR) into it; the PR
check fails any wave or batch branch that changes more than its content
files (`scripts/check_pr_scope.py`). A code fix a batch needs goes in its own
PR first.
Run `python3 scripts/validate_wave.py`, `python3 scripts/check_duplicates.py`
and, after committing, `python3 scripts/ci_fixtures.py --changed-from origin/main`.
Fix everything, then push once (every push re-runs the checks).
Several batches for one exam in a run: up to 4 consecutive files in one PR on
a `<prefix>-N-M` branch (`cdl-general-17-20`), each issue's `Fixes #N` in the
body.
Commit only the item's file(s). End commits with the Co-Authored-By line. PR
title like the issue, body with counts, topics, Secondary rows, gaps and
`Fixes #N`. Every GitHub comment ends with the Claude Code footer. Never merge
a PR and never close an issue. Check the PR's check runs after about a minute.
If review asks for fixes, convert the PR to draft, push all the fixes, then
mark it ready (checks skip drafts to save Actions minutes).

## 5. Sourcing quick reference (tools fail in known ways)

- The fetch tool opens only URLs that first appeared in a search result, and
  reads about the first 100,000 characters of a page; use `offset` for more.
- Illinois: `ilga.gov/legislation/ilcs/documents/021500050K<section>.htm`
  works (for example K357.4, K367e, K363). `www.ilga.gov/Documents/...` and
  `lig.ilga.gov` are often robots-blocked.
- Ohio: `codes.ohio.gov/ohio-revised-code/section-<number>` and
  `.../ohio-administrative-code/rule-<number>` work.
- Georgia: statute pages are not reachable officially (use Secondary).
  Rules at `rules.sos.ga.gov/gac/120-2-<n>` work but are long; CE page is
  `oci.georgia.gov/node/571`.
- Texas: `tcss.legis.texas.gov/resources/IN/htm/IN.<chapter>.htm` after a
  search surfaces it. Pennsylvania `legis.state.pa.us` is blocked; use PID pages.
- South Dakota: `sdlegislature.gov/api/Statutes/<section>.html?all=true`.
  Hawaii: use `data.capitol.hawaii.gov`. New Mexico `nmonesource.com`: blocked.
- Longer history by state: `NOTES-ARCHIVE-FROM-CLAUDE.md`.

## 6. Open the full docs only when

- You are doing a setup PR (code): read `WORKFLOW.md` and `README.md`.
- A rule here is unclear or the PR gets review comments: read `WORKFLOW.md`.
- `NOTES-FROM-MUSE.md`: read the top of its Notes section down to the first
  entry older than your last run; skip the rest.
