#!/usr/bin/env python3
"""Run the validate-waves fixture tests, skipping the slow ones a data-only PR cannot affect.

Keeps data PR checks fast (Trevor, 2026-12-02). The slow fixtures (test_s7_site, test_nasaa, test_re,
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
  python3 scripts/ci_fixtures.py --changed-from HEAD^1 --unless-browser   # validate-waves on PRs
  add --jobs N to run the slow fixtures N at a time (CI passes the core count) (each already works in its own temp dir)
  add --shard K/N to run one machine's share (browser-regressions.yml splits them across its four shards)

--unless-browser (Trevor, 2026-12-08): when the PR also triggers browser-regressions.yml, that
workflow runs this same plan, so validate-waves skips it instead of running it twice. In early
December about 1,200 minutes went to the same full fixture set running in both workflows.
"""
import argparse
import fnmatch
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

FAST = [
    'test_securities.py', 'test_flashcards.py', 'test_seo_lengths.py', 'test_sitemap_core.py', 'test_securities.cjs',
    'test_applicability.py', 'test_official_pass.py', 'test_stale_facts.py', 'test_state_licensing.py',
    'test_applicability.cjs', 'test_history.cjs', 'test_results_copy.cjs', 'test_planner.cjs',
    'test_subscribe_sync.mjs', 'test_api_handlers.mjs', 'test_api_responses.mjs', 'test_nclex_responses.py', 'test_exam_attempts.py', 'test_api_schema.py', 'test_ci_fixtures.py', 'test_fields.py', 'test_check_pr_scope.py',
    'test_ngn_score.cjs', 'test_ngn_sim.cjs', 'test_share.cjs', 'test_practice_check.cjs', 'test_indexnow.py', 'test_sheet_pdf.py', 'test_single_line.py', 'test_pass_rates.py', 'test_license_cost.py', 'test_standout_choice.py',
]

# Exam or topic prefix -> slow fixtures that read that data. An empty list means the fast
# fixtures cover it. 'Wave' is the old Life and Health state wave naming (Wave_16_VT-WY-DC.csv).
SLOW = {
    'LH': [], 'Wave': [], 'PC': [], 'S6': [],
    'SIE': ['test_sie.py'],
    'S7': ['test_s7.py', 'test_s7_site.py'],
    'S24': ['test_s24.py'],
    'S57': ['test_s57.py'],
    'S9': ['test_s910.py'],
    'S10': ['test_s910.py'],
    'NASAA': ['test_nasaa.py'],
    'SEC': ['test_sie.py', 'test_s7.py', 'test_nasaa.py', 'test_s24.py', 'test_s57.py', 'test_s910.py'],
    'RE': ['test_re.py'],
    'DP': ['test_dp.py'],
    'CDL': ['test_cdl.py'],
    'MLO': ['test_mlo.py'],
    'PTCB': ['test_ptcb.py'],
    'NCLEX': ['test_nclex.py'],
    'CARDS': ['test_cards.py'],
    'CHEAT': ['test_cheat_topics.py'],
    'NONE': [],
}

ALL_SLOW = ['test_sie.py', 'test_s7.py', 'test_s7_site.py', 'test_s24.py', 'test_s57.py', 'test_s910.py', 'test_nasaa.py', 'test_re.py', 'test_dp.py', 'test_dp_site.py', 'test_cdl.py', 'test_mlo.py', 'test_ptcb.py', 'test_nclex.py', 'test_ad_slots.py',
            'test_cards.py', 'test_cheat_topics.py', 'test_exam_page.py']

# Data files and how to find their topic. Anything else is code and runs everything.
CSV_DIRS = ('incoming/', 'question-bank/', 'site/data/')
NO_SLOW_DATA = ['site/data/state_facts*.json', 'site/data/state_license_guides.json',
                'site/content/guides/*', 'site/src/guides/*', 'site/print/*']
CHEAT_DATA = ['site/content/cheat_sheets.json', 'site/content/cheat_topics.json']
EXAM_JSON = 'site/content/*_exams.json'   # per-state exam facts, e.g. real_estate_exams.json
EXAM_JSON_TOPIC = {'real_estate': 'RE', 'permit': 'DP', 'cdl': 'CDL', 'mlo': 'MLO'}   # file stem before _exams.json -> SLOW prefix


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
    if path.endswith('.json') and path.startswith(CSV_DIRS) and name.startswith('NCLEX_'):
        return {'NCLEX'}  # NCLEX JSON batches and banks (#1563)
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


BROWSER_WORKFLOW = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.github', 'workflows',
                                'browser-regressions.yml')


def _glob_rx(pattern):
    """GitHub paths-filter glob: ** crosses folders, * and ? stay inside one."""
    out, i = '', 0
    while i < len(pattern):
        if pattern.startswith('**', i):
            out += '.*'
            i += 2
        elif pattern[i] == '*':
            out += '[^/]*'
            i += 1
        elif pattern[i] == '?':
            out += '[^/]'
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out + r'\Z')


def browser_paths(text=None):
    """The pull_request paths list of browser-regressions.yml, in order."""
    if text is None:
        with open(BROWSER_WORKFLOW) as fh:
            text = fh.read()
    m = re.search(r'pull_request:.*?\n\s*paths:\s*\[(.*?)\]', text, re.S)
    if not m:
        return []
    return re.findall(r"'([^']+)'", m.group(1))


def browser_runs(changed, patterns=None):
    """True if GitHub would start browser-regressions.yml for this change list."""
    patterns = browser_paths() if patterns is None else patterns
    for path in changed:
        hit = False
        for pat in patterns:
            neg = pat.startswith('!')
            if _glob_rx(pat[1:] if neg else pat).match(path):
                hit = not neg
        if hit:
            return True
    return False


def changed_since(ref):
    out = subprocess.run(['git', 'diff', '--name-only', ref, 'HEAD'], capture_output=True, text=True)
    if out.returncode:
        print(f'git diff against {ref} failed, running everything: {out.stderr.strip()}')
        return []
    return [l for l in out.stdout.splitlines() if l.strip()]


def _one(t):
    cmd = ['node' if t.endswith(('.cjs', '.mjs')) else sys.executable, f'scripts/{t}']
    start = time.time()
    out = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return t, out.returncode, out.stdout, time.time() - start


# Seconds per slow fixture on a CI runner, for --shard: measured Dec 10 2026 (PR run 48539415372, four at a
# time on a 4-core runner, so each is slower than it would be alone; only the ratios matter). Unknown ones count as 150.
WEIGHTS = {'test_s7_site.py': 370, 'test_nasaa.py': 339, 'test_re.py': 221, 'test_sie.py': 204, 'test_s57.py': 176,
           'test_s24.py': 172, 'test_s7.py': 171, 'test_dp_site.py': 167, 'test_cdl.py': 113, 'test_cards.py': 101,
           'test_exam_page.py': 77, 'test_ad_slots.py': 63, 'test_cheat_topics.py': 54, 'test_dp.py': 39,
           'test_nclex.py': 2}  # test_nclex: about 1 s locally (no site build)
DEFAULT_WEIGHT = 150


def shard(tests, k, n):
    """Tests for shard k of n (1-based). Fast fixtures go to shard 1; slow ones are dealt longest first to the
    least-loaded shard, so the machines finish close together."""
    slow = sorted((t for t in tests if t not in FAST), key=lambda t: (-WEIGHTS.get(t, DEFAULT_WEIGHT), t))
    load, mine = [0] * n, []
    for t in slow:
        i = load.index(min(load))
        load[i] += WEIGHTS.get(t, DEFAULT_WEIGHT)
        if i == k - 1:
            mine.append(t)
    return ([t for t in tests if t in FAST] if k == 1 else []) + mine


def run(tests, reason, jobs=1):
    print(f'ci_fixtures: {reason}')
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    failed = []
    lines = []
    # Fast fixtures one at a time; the slow ones (each in its own temp dir) `jobs` at a time.
    fast = [t for t in tests if t in FAST]
    slow = [t for t in tests if t not in FAST]
    results = [_one(t) for t in fast]
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        results += list(pool.map(_one, slow))
    for t, rc, output, secs in results:
        print(f'::group::{t}', flush=True)
        print(output, end='', flush=True)
        print('::endgroup::', flush=True)
        lines.append(f'- {t}: {"ok" if rc == 0 else "FAILED"} ({secs:.0f}s)')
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
    ap.add_argument('--unless-browser', action='store_true')
    ap.add_argument('--jobs', type=int, default=1)
    ap.add_argument('--shard', help='K/N: run only shard K of N (fast fixtures on shard 1)')
    a = ap.parse_args()
    if a.plan is not None:
        tests, reason = plan(a.plan)
        print(reason)
        print('\n'.join(tests))
        return
    changed = [] if a.all or not a.changed_from else changed_since(a.changed_from)
    if a.unless_browser and changed and browser_runs(changed):
        print('ci_fixtures: this PR also runs browser-regressions.yml, which runs these fixtures; '
              'skipping them here')
        return
    tests, reason = plan(changed)
    if a.shard:
        k, n = (int(x) for x in a.shard.split('/'))
        tests, reason = shard(tests, k, n), f'{reason} (shard {k}/{n})'
    run(tests, reason, jobs=a.jobs)


if __name__ == '__main__':
    main()
