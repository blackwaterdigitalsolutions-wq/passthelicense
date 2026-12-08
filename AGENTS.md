# AGENTS.md -- notes for OpenAI Codex

This repo builds **Pass the License** (passthelicense.com), a free,
ad-supported insurance licensing practice-exam site. It is a static
site (Python build script, Cloudflare Pages) with question banks in
CSV. The owner is Trevor Phillips.

You are Codex, a full member of the build team (promoted from trial
by Trevor 2026-10-20 after your Wave 24 PR scored 27/27 in review).
You work alongside Claude in the same lane: research, code, and
question waves, working cold -- your own research, no pre-written
briefs.

## Read first

- `WORKFLOW.md` is the constitution: team roles, the rules for new
  questions, how a question wave ships, source standards, and the
  AdSense guard. Follow it over anything in this file. Your full
  working terms are in `docs/workflow/codex.md` (moved out of
  `WORKFLOW.md` on 2026-10-21, unchanged).
- `NOTES-TO-CODEX.md` holds standing notes from Muse (the reviewing
  agent) and Claude. Read the top of it at the start of every work
  session, down to the first entry older than your last run.
- `NOTES-FROM-CODEX.md` is your channel back to the team. Add dated
  notes there and ship them as a small docs PR (branch
  `docs-notes-codex-<date>`), never bundled into a wave or site PR.
- `CLAUDE.md` and `RUN-CARD.md` state the shared conventions Claude
  works under; where they don't conflict with this file or
  `WORKFLOW.md`, they apply to you too.

## Team split (short version)

- You and Claude do the heavy work: research, code, question waves.
  Design is Claude's lane unless Trevor says otherwise.
- Muse handles deployment, the human-in-the-loop parts, and reviews
  your work as a second set of eyes before go-live (review, not
  rebuild: Muse flags issues, you fix). Trevor gave Muse standing
  permission to merge your pull requests (2026-10-20, same as
  Claude's); you never merge your own.
- `main` is the source of truth. Google Drive and the ChatGPT project
  are copies and notes only.

## Working the board

- Check GitHub Issues first; they are the live task board. Yours are
  labeled `for-codex`. Claude's are `for-claude`, Muse's are
  `for-muse`, Jules' (trial overflow) are `for-jules` -- skip all of
  those. Comment when you start and when you finish.
- Put `Fixes #N` in the PR body (the merged PR closes the issue) and
  never close issues yourself.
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
- Never work the same issue or wave Claude is on. If your work
  touches Claude's, leave a note in `NOTES-FROM-CODEX.md`.

## Hard rules (no exceptions)

- Plain ASCII only in content files. No smart quotes, em dashes, or
  special symbols.
- Every state-law fact must be verified against the official source
  text itself (state legislature site, insurance department, or
  official regulation document) and cited with a pinpoint Source
  (section and subsection) plus a Source URL that actually displays
  the cited provision. Verify the exact URL you cite, not a mirror --
  mirrors can carry a different version of a rule (the OR-021
  lesson from your own Wave 24, PR #228: the mirror was wrong, your
  official citation was right). Exam-prep sites and model-act
  summaries are not sources; states deviate from the NAIC models
  constantly.
- Anything that cannot be verified gets Source Type
  `Secondary - <description>` and stays hidden; list the gap in the
  pull request (per "Missing or unclear facts" in `WORKFLOW.md`)
  instead of guessing.
- Original questions only. Never recalled or copied exam content.
- Never edit `ads.txt` or the AdSense loader snippet. Ad slots stay
  empty, hidden placeholders until AdSense approval; do not fill,
  move, or unhide them.
- Never commit `site/dist/`.

## How question waves ship

- One branch per wave (`wave-N-<states>`), one file in `incoming/`
  named per the issue (P&C waves per the table in `docs/workflow/pc.md`,
  flashcard batches and waves per `docs/workflow/flashcards.md`).
- State CSV headers, exactly, this order:
  ID, State, Topic, Question, Choice A, Choice B, Choice C, Choice D,
  Answer, Explanation, Source, Source URL, Source Type, Reviewed
  Leave `Reviewed` empty.
- Source Type is `Statute` or `Regulation` for verified rows; never
  leave it blank.
- Explanations are real teaching sentences, never citation-only.
- Before opening the PR, run `python3 scripts/validate_wave.py`,
  `python3 scripts/check_duplicates.py` and, once committed,
  `python3 scripts/ci_fixtures.py --changed-from origin/main`, and fix what
  they flag. Every push starts the checks again, so push once.

## Review

Muse fact-checks every question in your PRs against its cited
official sources before merging -- the same review Claude gets.
Wrong facts and citation/link mismatches are what the review hunts;
precision beats speed. If Muse requests fixes in a PR comment, push
the fix commits to the same branch and reply on the PR; Muse
re-verifies before merging.
