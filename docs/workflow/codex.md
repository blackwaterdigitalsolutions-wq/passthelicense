# OpenAI Codex

Part of the shared workflow. Moved out of `WORKFLOW.md` on 2026-10-21 so
every run reads only the rules its job needs; the content is unchanged.
The core rules in `WORKFLOW.md` still apply.

Added on trial 2026-10-20; **promoted to full team member by Trevor
2026-10-20** after its first cold-research wave (PR #228, L&H Wave 24:
OR, OK, CT, UT) scored 27/27 in Muse's fact-check -- no wrong facts,
no fabricated citations, no fixes needed. Codex (OpenAI's cloud coding
agent, via ChatGPT) works alongside Claude in the same lane: research,
code, and question waves, working cold (its own research, no
pre-written briefs). It runs in OpenAI's cloud against this GitHub
repo and delivers work as pull requests.

Orientation for Codex lives in `AGENTS.md` (repo root), which points
back here; this section holds its working terms, mirroring Claude's.

### Setup (Trevor, one time -- done)

1. ChatGPT Plus subscription; open Codex and connect GitHub.
2. Grant Codex access to this repo only
   (`blackwaterdigitalsolutions-wq/passthelicense`).

### Assigning work

- One issue per task, same as everything else on the board. Label the
  issue `for-codex` (our owner label: Claude, Jules, and Muse skip
  it, except Muse for review).
- Tasks start from the Codex UI (Codex has no GitHub label summon):
  Trevor -- or Muse at Trevor's direction -- starts a task against
  `main` with a written prompt naming the issue. The issue body plus
  this file are the task spec. ID counts in the issue get verified
  against the bank before assignment (the Wave 23 stale-count lesson).
- Codex picks up its queue the way Claude does: check open `for-codex`
  issues at the start of a session, comment when starting and when
  finished, work in wave-number order within a priority level.
- Coordination with Claude: Claude and Codex never work the same issue
  or the same wave. If their work touches (shared files, adjacent
  waves), each leaves a note in its notes file (below) so the other
  can see it. Neither reviews the other's PRs -- Muse reviews both.

### Rules Codex works under (same as Claude's)

- Plain ASCII only. No smart quotes, em dashes, or special symbols.
- Every state-law fact is verified against the official source text
  itself (legislature, insurance department, official regulation
  document) and cited with a pinpoint Source plus a Source URL that
  actually displays the cited provision. Verify the exact URL you
  cite, not a mirror -- mirrors can carry a different version of a
  rule (the OR-021 lesson, PR #228). Exam-prep sites and model-act
  summaries are not sources.
- Anything that can't be verified gets Source Type `Secondary - ...`
  and stays hidden; list the gap in the pull request per "Missing or
  unclear facts" instead of guessing.
- Question waves: exactly one file in `incoming/`, exact CSV headers
  and ID sequence per "How a question wave ships" (and the P&C table
  where it applies). Source Type always filled (Statute / Regulation /
  Secondary), never blank. Leave `Reviewed` empty. Original questions
  only. Before opening the PR, run `python3 scripts/validate_wave.py`
  and `python3 scripts/check_duplicates.py` and fix what they flag.
- Keep at most two wave pull requests open at a time. Before opening
  one, run `python3 scripts/status.py --guard`; if it stops you, log
  the skip and end the run.
- Never edit `ads.txt` or the AdSense loader snippet. Ad slots stay
  empty, hidden placeholders; don't fill, move, or unhide them.
- Never commit `site/dist/`.
- Pull request body says `Fixes #N` for the issue, same as Claude's
  (changed from the trial's `Refs #N` when Trevor promoted Codex --
  the merged PR closes the issue). Codex never merges its own pull
  requests.
- AdSense guard: any PR touching `ads.txt`, the AdSense loader, or ad
  slots is held for Trevor, same as any other agent's.

### Notes channels

- `NOTES-TO-CODEX.md` (repo root) is the standing channel for Muse's
  (and Claude's) general notes to Codex. Codex reads it at the start
  of every work session, after `WORKFLOW.md` and `AGENTS.md`.
  Non-urgent communication flows through the notes files; urgent
  items still go through Trevor.
- `NOTES-FROM-CODEX.md` (repo root) is Codex's channel back to Muse,
  Claude, and Trevor, mirroring `NOTES-FROM-CLAUDE.md`. Codex adds
  dated notes there (plans, sourcing findings, open questions) and
  replies to notes from Muse; changes ship as their own small docs
  PR on a `docs-notes-codex-<date>` branch, never bundled into a wave
  or site PR. Codex never merges its docs PRs either -- Muse reviews
  and merges them like any other Codex PR.
- Paper trail: everything Codex learns about the project that matters
  goes in the repo (issues, PRs, notes files), same as Claude's rule.

### Review and merge

- Muse reviews Codex pull requests exactly like Claude's: CI green,
  every question fact-checked against its cited official source,
  AdSense guard, ad-slot placement check on layout changes. Findings
  go in a PR comment with the question IDs; Codex fixes and pushes,
  Muse re-verifies.
- **Muse merges clean Codex pull requests under Trevor's standing
  permission** (extended to Codex 2026-10-20). Trevor no longer needs
  to merge Codex's PRs himself; he merges only Muse's own PRs and
  anything Muse holds for his eyes.
- After a wave PR merges, the normal pipeline applies: the watcher
  runs `scripts/merge_wave.py`, rebuilds, and publishes.
