# AGENTS.md -- orientation for coding agents working in this repo

This repo builds **Pass the License** (passthelicense.com), a free,
ad-supported insurance licensing practice-exam site. It is a static
site (Python build script, Cloudflare Pages) with question banks in
CSV. The owner is Trevor Phillips; he approves and merges all agent
work during trials.

## Read first

- `WORKFLOW.md` is the constitution: team roles, the rules for new
  questions, how a question wave ships, source standards, and the
  AdSense guard. Follow it over anything in this file.
- `NOTES-FROM-MUSE.md` holds standing notes from the reviewing agent.
- Your trial terms are in WORKFLOW.md under "OpenAI Codex (trial)".

## Hard rules (no exceptions)

- Plain ASCII only in content files. No smart quotes, em dashes, or
  special symbols.
- Every state-law fact must be verified against the official source
  text itself (state legislature site, insurance department, or
  official regulation document) and cited with a pinpoint Source
  (section and subsection) plus a Source URL that actually displays
  the cited provision. Exam-prep sites and model-act summaries are
  not sources; states deviate from the NAIC models constantly.
- Anything that cannot be verified gets Source Type `Secondary - ...`
  and stays hidden; list the gap in the pull request instead of
  guessing.
- Original questions only. Never recalled or copied exam content.
- Never edit `ads.txt` or the AdSense loader snippet. Ad slots stay
  empty, hidden placeholders until AdSense approval; do not fill,
  move, or unhide them.
- Never commit `site/dist/`.
- Pull request bodies say `Refs #N` for the issue, never `Fixes`
  (Trevor closes issues himself). Never merge your own pull request.

## How question waves ship

- One branch per wave, one file in `incoming/` named per the issue.
- State CSV headers, exactly:
  ID, State, Topic, Question, Choice A, Choice B, Choice C, Choice D,
  Answer, Explanation, Source, Source URL, Source Type
- Before opening the PR, run `scripts/validate_wave.py` and
  `scripts/check_duplicates.py` on the file and fix what they flag.
- Source Type is `Statute` or `Regulation` for verified rows; never
  leave it blank.
- Explanations are real teaching sentences, never citation-only.

## Review

Muse (the repo's reviewing agent) fact-checks every question in a
wave PR against its cited sources before Trevor merges. Wrong facts
and citation/link mismatches are the failure mode that ends trials --
precision beats speed. If a fact cannot be pinned to an official
source, say so in the PR rather than rounding it to a plausible
number.
