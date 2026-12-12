#!/usr/bin/env python3
"""Fail fast when a content PR carries code (cut Actions minutes, Trevor 2026-12-08).

A content branch (question waves, general batches, flashcard files) should add files in
incoming/ and nothing else. When a wave branch is built on top of another unmerged branch
(for example cdl-general-14 merged into cdl-general-13, which sat on the CDL site-code PR),
the PR diff picks up that branch's site code and starts the full browser suite on every push.
On Dec 7-8 that cost about 670 minutes. This check runs first in both workflows and stops the
run within seconds instead.

Content branches and the files they may change:
- incoming/*.csv and incoming/*.xlsx (the wave or batch files)
- question-bank/**/*.csv and site/data/*.csv (reviewed bank edits such as card tag updates)
- site/src/q-img/** (question images and their SOURCES.md)
- NCLEX JSON batches and banks: incoming/NCLEX_*.json, question-bank/ and site/data/NCLEX_*.json
  (publish and reopen PRs edit the banks only)

Anything else (scripts, site code, docs, workflows) goes in its own PR, merged first. Then cut
the wave branch fresh from main.

Usage:
  python3 scripts/check_pr_scope.py --branch "$GITHUB_HEAD_REF" --changed-from HEAD^1
  python3 scripts/check_pr_scope.py --branch cdl-general-3 --plan FILE...   # used by tests
"""
import argparse
import fnmatch
import re
import subprocess
import sys

# wave-9-OR-OK-CT, pc-general-4, re-wave-2-TX-FL, dp-wave-12-va-wa, cdl-general-17-20 (a batched
# PR), s24-batch-3, mlo-batch-2, ptcb-batch-4, nclex-rn-2, nclex-pn-cs-1, nclex-ngn-1, nclex-publish-3, fc-lh-1,
# fc-sec-27, fc-dp-wave-3-ca-tx. Not fc-card-images (no number).
CONTENT_BRANCH = re.compile(
    r'^(wave-\d+|(pc|re|dp|cdl|lh)-(general|wave)-\d+|(s\d+|sie|nasaa|mlo|ptcb)-batch-\d+'
    r'|nclex-(rn|pn)(-cs)?-\d+|nclex-(ngn|publish|reopen)-\d+'
    r'|fc-[a-z0-9]+(-wave)?-\d+)(\D|$)')

ALLOWED = ['incoming/*.csv', 'incoming/*.xlsx', 'question-bank/*.csv', 'question-bank/*/*.csv',
           'site/data/*.csv', 'site/src/q-img/*',
           'incoming/NCLEX_*.json', 'question-bank/NCLEX_*.json', 'site/data/NCLEX_*.json']  # NCLEX (#1563)


def is_content_branch(branch):
    return bool(CONTENT_BRANCH.match(branch or ''))


def outside(changed):
    return [p for p in changed if not any(fnmatch.fnmatch(p, a) for a in ALLOWED)]


def changed_since(ref):
    out = subprocess.run(['git', 'diff', '--name-only', ref, 'HEAD'], capture_output=True, text=True)
    if out.returncode:
        print(f'git diff against {ref} failed, skipping the scope check: {out.stderr.strip()}')
        return []
    return [l for l in out.stdout.splitlines() if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--branch', default='')
    ap.add_argument('--changed-from')
    ap.add_argument('--plan', nargs='*')
    a = ap.parse_args()
    if not is_content_branch(a.branch):
        print(f'scope: {a.branch or "(no branch)"} is not a content branch, nothing to check')
        return 0
    changed = a.plan if a.plan is not None else changed_since(a.changed_from or 'HEAD^1')
    bad = outside(changed)
    if not bad:
        print(f'scope: {a.branch} changes only content files ({len(changed)})')
        return 0
    print(f'::error::Content branch {a.branch} also changes {len(bad)} non-content file(s). '
          'Code goes in its own PR; cut the wave branch fresh from main and add only its file(s).')
    for p in bad[:40]:
        print('  -', p)
    if len(bad) > 40:
        print(f'  ... and {len(bad) - 40} more')
    print('If this branch was built on another unmerged branch, rebuild it: '
          'git checkout -B <branch> origin/main, then re-add the incoming file(s).')
    return 1


if __name__ == '__main__':
    sys.exit(main())
