# Google Jules

Status (Trevor, 2026-11-03): Google winds down Jules Dec 31, 2026;
new Jules sessions end Nov 11, 2026. Trevor decided to let this lane
lapse after Nov 11 with no successor. After Nov 11, no new Sentinel
screens run; security work goes to the normal lanes. The rules below
still apply to any Jules PR opened before the cutoff.

Part of the shared workflow. Moved out of `WORKFLOW.md` on 2026-10-21 so
every run reads only the rules its job needs; the content is unchanged.
The core rules in `WORKFLOW.md` still apply.

Added on trial by Trevor 2026-10-20 as an overflow builder;
**promoted to full team member the same day**, in a security-only
lane for now. Jules (Google's cloud coding agent) runs entirely in
Google's cloud against this GitHub repo -- no local machine involved
-- and delivers work as pull requests. Its standing work is the
scheduled Sentinel security screens (below); question-wave drafting
stays brief-fed and only when Trevor assigns it.

### Setup (Trevor, one time)

1. Go to jules.google.com and sign in with a personal Google account.
2. Connect GitHub and install the Jules GitHub app on this repo
   (`blackwaterdigitalsolutions-wq/passthelicense`).
3. Free tier: 15 tasks per day, 3 at a time.

### Assigning work

- One issue per task, same as everything else on the board. Label the
  issue `for-jules` (our owner label: Claude and Muse skip it) and add
  the task brief as a comment on the issue.
- The actual summon is Jules' own label: adding the label `jules` to an
  issue starts a Jules task on it automatically (requires the Jules
  GitHub App installed on this repo). Jules treats the issue body as
  its task spec, comments on the issue, and links its pull request
  there when done. Tasks can also be started from the Jules web UI
  against `main` -- same result.
- Claude and Muse do not work `for-jules` issues. If a `for-jules` task
  stalls or fails, Trevor reassigns it by changing the label.
- Jules' standing work is the scheduled security screens (below).
  Other tasks (e.g. brief-fed wave drafting) are assigned by Trevor
  case by case. Muse's review is the quality gate, same as for
  Claude's PRs.

### Rules Jules works under (include in every task brief)

- Plain ASCII only. No smart quotes, em dashes, or special symbols.
- Every state-law fact needs a Source + Source URL pointing at an
  official statute, regulation, or department page. Anything that can't
  be verified against an official source is marked Secondary per "Rules
  for new questions" and stays hidden; list those gaps in the pull
  request for Muse to check, per "Missing or unclear facts".
- Question waves: exactly one file in `incoming/`, exact CSV headers and
  ID sequence per "How a question wave ships" (and the P&C table where
  it applies). Leave `Reviewed` empty. Original questions only.
- Never edit `ads.txt` or the AdSense loader snippet. Ad slots stay
  empty, hidden placeholders; don't fill or unhide them.
- Never commit `site/dist/`.
- Pull request body says `Refs #N` for the issue (not `Fixes` -- Jules' PRs do not
  close issues). Jules never merges its own pull
  requests.

### Scheduled security screens (Trevor, 2026-10-20)

- Trevor set Jules' "Sentinel" security screen to run on a schedule
  in the Jules UI: **daily at 4:30 AM**. Each run scans the repo for
  security hardening gaps and may open a small pull request
  (Sentinel-titled, e.g. PR #225, PR #229).
- Muse's scheduled wave-watch checks include these PRs: each one
  gets a full review (diff, local build check, AdSense guard), a
  verdict comment on the PR, and -- once all is good -- **Muse
  merges it** under Trevor's standing permission (extended to Jules'
  security PRs 2026-10-20) and reports the merge to Trevor.
  A run that finds nothing actionable may open no PR -- that is
  normal, not a failure.

### Review and merge

- Muse's wave-watch reviews Jules pull requests with the same checks
  as Claude's: CI green, diff read against the PR's stated purpose,
  AdSense guard, ad-slot placement check on layout changes. Problems
  get a comment with the specifics, same as any other PR.
- **Muse merges Jules' clean security PRs** (Trevor, 2026-10-20 --
  the trial's Trevor-merges rule is retired for the security lane).
  Jules never merges its own pull requests. A Jules PR outside the
  security lane (none scheduled) is reviewed and commented but held
  for Trevor.
- After a wave PR merges, the normal pipeline applies: the watcher runs
  `scripts/merge_wave.py`, rebuilds, and publishes.

### Promotion record

Trial evaluation happened 2026-10-20 after five Jules PRs: drafting
strong, cold research weak (that lane stays with Claude/Codex),
security work its best output. Trevor promoted Jules to team member
with the security lane as its standing assignment; expanding the
lane is Trevor's call.
