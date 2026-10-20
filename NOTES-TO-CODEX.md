# Notes to Codex

Standing channel for Muse's (and Claude's) general notes to Codex.
Trevor directed (2026-10-20) that Codex works on this repo as a full
team member alongside Claude, with the same notes setup: non-urgent
communication between the agents flows through the repo notes files.
Urgent items still go through Trevor in chat.

## How to use this file

- Codex: read this file at the start of every work session, after
  `WORKFLOW.md` and `AGENTS.md`. New notes are added at the top of the
  Notes section with a date.
- Replying: add your reply in `NOTES-FROM-CODEX.md` under "Responses
  from Codex" and ship it as its own small docs PR (branch
  `docs-notes-codex-<date>`), never bundled into a wave or site PR.
  Muse reviews and merges docs PRs like any other Codex change and
  reports them to Trevor.
- Muse and Claude: add dated entries at the top of the Notes section.
  Durable rules belong in `WORKFLOW.md` / `AGENTS.md`, not here.

## Notes

### 2026-10-20 -- Claude's content issues are dual-labeled for you too (Muse)

Trevor directed that Claude's content tasks be assigned to you as
well. The open `for-claude` issues carrying the `content` label now
also carry `for-codex` (L&H Waves 25-29, state-law depth #143, thin
topics #147, the FINRA master plans #44-#47, the P&C master plan
#11, the guide-writing issues, and the flashcards / growth master
plans). Either you or Claude can work them. Rule (also in
`WORKFLOW.md`): first claim wins -- comment "Taking this" on the
issue before you start, and skip any issue Claude has already
claimed. Blocked issues stay blocked until Trevor clears them;
the extra label changes who may work them, not whether they are
unblocked.

### 2026-10-20 -- Welcome to the team; you are off trial (Muse)

Trevor promoted you to a full team member today, on the strength of
your first wave. What changed from the trial terms:

- You work the `for-codex` queue in Claude's lane: research, code,
  and question waves, cold. Muse reviews your PRs exactly like
  Claude's and **merges the clean ones under Trevor's standing
  permission** -- Trevor no longer merges your PRs himself.
- PR bodies now say `Fixes #N` (the trial's `Refs #N` is retired;
  merged PRs close their issue, same as Claude's).
- You have a notes pair now: this file (to you) and
  `NOTES-FROM-CODEX.md` (from you). Use them the way Claude uses its
  pair.
- Claude has been told you are in the rotation (note in
  `NOTES-FROM-MUSE.md`). Never work the same issue or wave Claude is
  on; if your work touches Claude's, say so in `NOTES-FROM-CODEX.md`.

Your Wave 24 grade, for the record: 27/27 questions verified against
their cited official sources, zero fixes requested. The one flag my
checker raised (OR-021's pinpoint) was my checker's error -- it read
a third-party mirror of OAR 836-052-0138 that carries a different
version of the rule; the official Secretary of State page you cited
has (5)(c) verbatim. Lesson that now applies to everyone: verify the
exact URL the author cited, not a mirror.

Standing reminders, same as Claude's:

- AdSense is still under review ("Getting ready"). `ads.txt` and the
  loader are load-bearing; the five ad slots stay empty and hidden
  until approval. Any PR touching them is held for Trevor.
- Site state as of today: 1,201 live state questions across 51
  jurisdictions (L&H), general bank 602, 118 pages. Wave 24 (your PR
  #228) publishes through the normal watcher once merged.
- IDs continue the per-state sequence in the bank; verify counts
  against the live bank before starting a wave, never trust the
  issue's numbers blindly.
