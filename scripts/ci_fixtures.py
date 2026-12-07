#!/usr/bin/env python3
"""Run the validate-waves fixture tests, skipping the slow ones a data-only PR cannot affect.

Cuts Actions minutes (Trevor, 2026-12-02). The slow fixtures (test_s7_site, test_nasaa, test_re,
test_dp, test_s7, test_cards, test_sie, test_cheat_topics: about 4.5 of the 5 fixture minutes) mostly check
site code against temporary sample banks. A PR that only adds question, card or fact data for one
exam only needs that exam's slow fixture; the fast fixtures always run.

Rules, so new exams and topics are covered without editing this file:
- Any changed file that is not a known data file -> run everything.
- A data file whose exam prefix is not in SLOW below (a new exam, for example NMLS_...) -> run
  everything. Add the new prefix to SLOW when its fixture exists.
- No change list (nightly or manual run) -> run everything.

Usage:
  python3 scripts/ci_fixtures.py --changed-from HEAD^1   # PR merge commit vs its base
  python3 scripts/ci_fixtures.py --all
  python3 scripts/ci_fixtures.py --plan FILE...          # print the plan only (used by tests)
"""
import argparse
import fnmatch
import os
import subprocess
import sys
import time

FAST = [
    'test_securities.py', 'test_flashcards.py', 'test_seo_lengths.py', 'test_securities.cjs',
    'test_applicability.py', 'test_official_pass.py', 'test_stale_facts.py',
    'test_applicability.cjs', 'test_history.cjs', 'test_results_copy.cjs', 'test_planner.cjs',
    'test_subscribe_sync.mjs', 'test_api_handlers.mjs', 'test_api_schema.py', 'test_ci_fixtures.py', 'test_fields.py',
]

# Exam or topic prefix -> slow fixtures that read that data. An empty list means the fast
# fixtures cover it. 'Wave' is the old Life and Health state wave naming (Wave_16_VT-WY-DC.csv).
SLOW = {
    'LH': [], 'Wave': [], 'PC': [], 'S6': [],
    'SIE': ['test_sie.py'],
    'S7': ['test_s7.py', 'test_s7_site.py'],
    'S24': ['test_s24.py'],
    'S57': ['test_s57.py'],
    'NASAA': ['test_nasaa.py'],
    'SEC': ['test_sie.py', 'test_s7.py', 'test_nasaa.py', 'test_s24.py', 'test_s57.py'],
    'RE': ['test_re.py'],
    'DP': ['test_dp.py'],
    'CDL': ['test_cdl.py'],
    'CARDS': ['test_cards.py'],
    'CHEAT': ['test_cheat_topics.py'],
    'NONE': [],
}

ALL_SLOW = ['test_sie.py', 'test_s7.py', 'test_s7_site.py', 'test_s24.py', 'test_s57.py', 'test_nasaa.py', 'test_re.py', 'test_dp.py', 'test_dp_site.py', 'test_cdl.py', 'test_ad_slots.py',
            'test_cards.py', 'test_cheat_topics.py', 'test_exam_page.py']

# Data files and how to find their topic. Anything else is code and runs everything.
CSV_DIRS = ('incoming/', 'question-bank/', 'site/data/')
NO_SLOW_DATA = ['site/data/state_facts*.json', 'site/data/state_license_guides.json',
                'site/content/guides/*', 'site/src/guides/*', 'site/print/*']
CHEAT_DATA = ['site/content/cheat_sheets.json', 'site/content/cheat_topics.json']
EXAM_JSON = 'site/content/*_exams.json'   # per-state exam facts, e.g. real_estate_exams.json
EXAM_JSON_TOPIC = {'real_estate': 'RE', 'permit': 'DP', 'cdl': 'CDL'}   # file stem before _exams.json -> SLOW prefix


def topics_for(path):
    """Return the set of SLOW keys for one changed file, or None if it needs the full run."""
    name = os.path.basename(path)
    if path.endswith('.csv') and path.startswith(CSV_DIRS):
        out = set()
        stem = name[:-4]
        if stem.startswith('FC_') or stem.endswith('_Cards'):
            out.add('CARDS')
            if stem.startswith('FC_'):
                stem = stem[3:]
        prefix = stem.split('_')[0]
        if prefix not in SLOW:
            return None
        out.add(prefix)
        return out
    if any(fnmatch.fnmatch(path, p) for p in NO_SLOW_DATA):
        return {'NONE'}
    if path in CHEAT_DATA:
        return {'CHEAT'}
    if fnmatch.fnmatch(path, EXAM_JSON):
        topic = EXAM_JSON_TOPIC.get(name[:-len('_exams.json')])
        return {topic} if topic else None
    return None


def plan(changed):
    """Return (tests, reason). An empty or unknown change list runs everything."""
    if not changed:
        return FAST + ALL_SLOW, 'no change list: full run'
    slow = []
    for path in changed:
        topics = topics_for(path)
        if topics is None:
            return FAST + ALL_SLOW, f'full run: {path} is code or an unmapped exam'
        for t in sorted(topics):
            for test in SLOW[t]:
                if test not in slow:
                    slow.append(test)
    return FAST + slow, f'data-only PR: slow fixtures {", ".join(slow) or "none"}'


def changed_since(ref):
    out = subprocess.run(['git', 'diff', '--name-only', ref, 'HEAD'], capture_output=True, text=True)
    if out.returncode:
        print(f'git diff against {ref} failed, running everything: {out.stderr.strip()}')
        return []
    return [l for l in out.stdout.splitlines() if l.strip()]


def run(tests, reason):
    print(f'ci_fixtures: {reason}')
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    failed = []
    lines = []
    for t in tests:
        cmd = ['node' if t.endswith(('.cjs', '.mjs')) else sys.executable, f'scripts/{t}']
        start = time.time()
        print(f'::group::{t}', flush=True)
        rc = subprocess.run(cmd).returncode
        print('::endgroup::', flush=True)
        lines.append(f'- {t}: {"ok" if rc == 0 else "FAILED"} ({time.time() - start:.0f}s)')
        if rc:
            failed.append(t)
    if summary:
        with open(summary, 'a') as fh:
            fh.write(f'\n### Fixtures\n{reason}\n\n' + '\n'.join(lines) + '\n')
    print('\n'.join(lines))
    if failed:
        sys.exit('Failed: ' + ', '.join(failed))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--changed-from')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--plan', nargs='*')
    a = ap.parse_args()
    if a.plan is not None:
        tests, reason = plan(a.plan)
        print(reason)
        print('\n'.join(tests))
        return
    changed = [] if a.all or not a.changed_from else changed_since(a.changed_from)
    run(*plan(changed))


if __name__ == '__main__':
    main()
