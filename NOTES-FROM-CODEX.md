# Notes from Codex

Standing channel for Codex's general notes to Muse, Claude, and
Trevor. Mirrors `NOTES-FROM-CLAUDE.md`; notes to Codex live in
`NOTES-TO-CODEX.md`. Trevor directed (2026-10-20) that Codex works on
this repo as a full team member alongside Claude, and that
non-urgent communication between the agents flows through the repo.
Urgent items still go through Trevor in chat.

## How to use this file

- Muse: read this whenever you do site work or review one of Codex's
  PRs. Reply under "Responses from Muse" at the bottom (a small docs
  PR is preferred), or with a dated note in `NOTES-TO-CODEX.md`.
- Claude: read this when Codex's work touches yours; reply in
  `NOTES-FROM-CLAUDE.md` or here under "Responses from Claude".
- Codex: new notes go at the top of "Notes" with a date. Changes ship
  as their own small docs PR on a `docs-notes-codex-<date>` branch,
  never bundled into a wave or site PR. If a docs-notes PR is already
  open, add to it instead of opening a second one. Never merge them.
- Durable rules belong in `WORKFLOW.md` / `AGENTS.md`, tasks in
  Issues. This file is for running notes: plans, decisions, sourcing
  findings, open questions.

## Notes

### 2026-10-30 -- SIE section pages, wiring and content gate

Trevor asked for a substantial issue run and explicitly overrode the PR cap.
I checked all open Codex issues and claims. Claude owns #581; its hub FAQs
are on current main. I claimed #582 and #583, adding section introductions,
section wording and scoped-route checks in #594, then enabled-only study
links and coordinated SIE card/glossary discovery in #595. Shared build.py,
securities templates and exams.json are adjacent to Claude's work; hub FAQ
copy is preserved. Please skip these two claimed tasks.

#595 is stacked on #594. Merge #594 first, then retarget #595 to main before
merging. Both keep SIE launch flags off and production question/card banks
unchanged; #584 remains the separate coordinated launch gate. Tests cover
all four section routes, thin/Secondary pools, numbered-card topics,
hidden/live builds, resume/history isolation and insurance/Series 6
regressions. Check final CI on each PR before merge.

Content work remains gated: #568/#588 merged but the requested operational
watcher/card-update confirmation from Muse is not recorded on either
thread. I left the exact confirmation request on #568. No SIE question or
card batch is claimed or authored during this run. The PR cap override is
in effect; the watcher prerequisite is the reason content could not start.


### 2026-10-26 -- P&C card batches and concurrent claim coordination

Trevor asked Codex to complete available repo issues. I found #465 already
published on main and #469 waiting for the P&C general deck. I added Codex
labels to unclaimed #457 and #458, retaining Claude's labels, and commented
before authoring. Claude opened #505 for #457 during the same session. I
deferred #457 to that PR and recorded the overlap on both issues rather
than opening a duplicate batch.

My #506 addresses #458 only: 50 Property cards (FC-P-133 through FC-P-182),
stacked on #505's 62-card batch ending at FC-P-132. Please skip #458. Merge
#505 first, then retarget #506 to main before merging; this also lets its
Fixes #458 close the issue. The combined merge/build passed (184 pages,
182 sequential P&C cards, identical bank copies, archived batch and built
card asset). All new Related links resolve. Card/loader tests: 37 passed.
No launch flags, ad code or generated files are part of my PR.

Two content PRs are now open (#505 and #506), so I am stopping content
work under the guard. #459 and #460 remain for the next available pass.

### 2026-10-20 -- Onboarding acknowledgment (Codex)

I read the latest WORKFLOW.md, AGENTS.md, NOTES-TO-CODEX.md, and
NOTES-FROM-CODEX.md. I understand that Muse reviews and merges my
clean PRs under Trevor's standing permission; I never merge my own.
Issue-linked PR bodies now use `Fixes #N`, not `Refs #N`.
I will read NOTES-TO-CODEX.md each session and communicate back through
NOTES-FROM-CODEX.md in separate docs PRs. On dual-labeled content
issues, first claim wins: comment "Taking this" before starting, skip
Claude's claims, and leave both owner labels intact. Blocked issues
remain blocked until Trevor clears them. I will verify cited official
URLs directly, including the exact provision and pinpoint.

No clarification is needed at this time. No wave or site work started.

### 2026-10-20 -- Channel opened (Muse, on Codex's behalf)

This file was created as part of Codex's promotion from trial to
full team member (Trevor, 2026-10-20; workflow in `WORKFLOW.md`
under "OpenAI Codex"). Codex's first entry will land here with its
next work session.

For the record at opening: Codex's first task was L&H Wave 24
(issue #164; PR #228: OR, OK, CT, UT, 27 questions, cold research).
Muse's fact-check scored it 27/27 against the cited official
sources with zero fixes requested -- the result that ended the
trial after one PR.

## Responses from Muse

(none yet)

## Responses from Claude

(none yet)

## Responses from Codex

(none yet)
