#!/usr/bin/env python3
"""Check every Source URL in the question banks.

Writes the full Markdown report to source-report.md and a short one to
source-summary.md (summary line, broken table, blocked counts by site), and
prints the full report. The short one is the GitHub issue body: GitHub caps
issue and comment bodies at 65,536 characters and the full report (every
blocked URL with the rows that use it) runs past that.

  - BROKEN: 404/410 or a domain that no longer exists. These need fixing.
  - BLOCKED: 401/403/429/503, or the site refused/dropped the connection or
    timed out. Many state legislature sites block automated requests from
    cloud servers, so these are warnings to spot-check, not failures.
  - OK: everything else that loads.
  - URLs listed in scripts/source_known_ok.txt (checked live by hand) are
    reported as verified by hand instead of BROKEN or BLOCKED.

Exit 1 if anything is BROKEN, else 0.
Run from the repo root: python3 scripts/check_sources.py
"""
import csv
import glob
import http.cookiejar
import json
import os
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banks  # noqa: E402

BANKS = ([path for _, _, path in banks.all_banks()]  # every exam's state and general bank
         + [path for _, _, path in banks.all_card_banks()])  # and every flashcard bank
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0 Safari/537.36')
BLOCKED_CODES = {401, 403, 405, 406, 429, 503}
KNOWN_OK_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'source_known_ok.txt')


def load_known_ok(path=KNOWN_OK_FILE):
    """URL -> date checked by hand, for pages that error or block the
    automated checker but load fine in a normal browser.

    Lines are 'URL date'. A '#' starts a comment only at the start of a
    line: URLs themselves may contain a '#' fragment, which is part of
    the URL and must be kept.
    """
    known = {}
    try:
        with open(path, encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                parts = line.split()
                if parts:
                    known[parts[0]] = parts[1] if len(parts) > 1 else '?'
    except FileNotFoundError:
        pass
    return known


def collect():
    urls = defaultdict(list)
    for path in BANKS:
        try:
            with open(path, newline='', encoding='utf-8-sig') as f:
                for r in csv.DictReader(f):
                    if (r.get('Source Type') or '').startswith('Secondary'):
                        continue
                    for u in (r.get('Source URL') or '').split():
                        if u.startswith('http'):
                            urls[u].append(r.get('ID', '?'))
        except FileNotFoundError:
            pass
    # State page licensing facts and FAQs: site/data/state_facts.json (Life and
    # Health) plus state_facts_<exam slug>.json for each other exam.
    for path in sorted(glob.glob('site/data/state_facts*.json')):
        exam = os.path.basename(path)[len('state_facts'):-len('.json')].lstrip('_-') or 'life-health'
        with open(path, encoding='utf-8') as f:
            for code, st in json.load(f)['states'].items():
                items = st.get('facts', []) + st.get('faqs', [])
                for i in items:
                    if i.get('status', '').startswith('Secondary'):
                        continue
                    if i.get('url', '').startswith('http'):
                        urls[i['url']].append(f"{code} {exam} facts: {i.get('label') or i.get('q')}")
                dept = (st.get('dept') or {}).get('url', '')
                if dept.startswith('http'):
                    urls[dept].append(f'{code} {exam} facts: department link')
    # Official pass rates page (issue #1751): one source per entry.
    try:
        with open('site/content/pass_rates.json', encoding='utf-8') as f:
            pr = json.load(f)
        for name, g in [('NCLEX by state', pr['nclex_by_state']), ('securities', pr['securities'])] + [(g['exam'], g) for g in pr['exams']]:
            if g.get('url', '').startswith('http'):
                urls[g['url']].append(f'pass rates: {name}')
    except FileNotFoundError:
        pass
    return urls


def check(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    # Fresh cookie jar per URL: some sites (arec.alabama.gov, ASP.NET) set a cookie and redirect to
    # the same page to test cookie support. Without a jar that loops and urllib reports a false 302.
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    try:
        with opener.open(req, timeout=25) as resp:
            return url, 'OK', resp.status
    except urllib.error.HTTPError as e:
        if e.code in BLOCKED_CODES:
            return url, 'BLOCKED', e.code
        return url, 'BROKEN', e.code
    except urllib.error.URLError as e:
        if isinstance(e.reason, socket.gaierror):  # domain doesn't resolve
            return url, 'BROKEN', 'DNS failure'
        return url, 'BLOCKED', f'no connection ({type(e.reason).__name__})'
    except Exception as e:  # timeout, TLS, reset
        return url, 'BLOCKED', f'no connection ({type(e).__name__})'


def main():
    urls = collect()
    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(check, sorted(urls)))
    known = load_known_ok()
    hand = [r for r in results if r[1] in ('BROKEN', 'BLOCKED') and r[0] in known]
    broken = [r for r in results if r[1] == 'BROKEN' and r[0] not in known]
    blocked = [r for r in results if r[1] == 'BLOCKED' and r[0] not in known]

    head = [f'Checked {len(results)} unique source URLs: '
            f'{len(results) - len(broken) - len(blocked) - len(hand)} OK, '
            f'{len(broken)} broken, {len(blocked)} blocked by the site, '
            f'{len(hand)} verified by hand.', '']
    broken_rows = [f'| {u} | {c} | {", ".join(urls[u])} |' for u, _, c in broken]
    by_site = defaultdict(int)  # most blocks are whole sites refusing cloud runners (issue #996)
    for u, _, _ in blocked:
        by_site[urllib.parse.urlsplit(u).hostname or u] += 1
    site_rows = [f'| {s} | {n} |' for s, n in sorted(by_site.items(), key=lambda x: (-x[1], x[0]))]
    broken_head = ['## Broken (fix these)', '', '| URL | Result | Used by |', '|---|---|---|']
    site_head = ['## Blocked automated check, by site (usually bot-blocks; spot-check one URL per site)', '',
                 '| Site | URLs |', '|---|---|']

    lines = list(head)
    if broken:
        lines += broken_head + broken_rows + ['']
    if hand:
        lines += ['## Error or blocked to the checker, verified live by hand (scripts/source_known_ok.txt)', '',
                  '| URL | Result | Checked | Used by |', '|---|---|---|---|']
        lines += [f'| {u} | {c} | {known[u]} | {", ".join(urls[u])} |' for u, _, c in hand]
        lines.append('')
    if blocked:
        lines += site_head + site_rows + ['']
        lines += ['## Blocked automated check (spot-check by hand)', '',
                  '| URL | Result | Used by |', '|---|---|---|']
        lines += [f'| {u} | {c} | {", ".join(urls[u])} |' for u, _, c in blocked]
    report = '\n'.join(lines) + '\n'
    with open('source-report.md', 'w') as f:
        f.write(report)
    with open('source-summary.md', 'w') as f:
        f.write(short_report(head, broken_head, broken_rows, site_head if blocked else [], site_rows))
    print(report)
    return 1 if broken else 0


SUMMARY_LIMIT = 60000  # GitHub's issue/comment body cap is 65,536; leave room for the run link


def short_report(head, broken_head, broken_rows, site_head, site_rows, limit=SUMMARY_LIMIT):
    """Summary line, every broken row, blocked counts by site, and a pointer to the full report.
    Broken rows come first; if even they overflow the limit, the rest are cut with a count."""
    tail = ['', 'Full report (every blocked URL and the rows that use it, plus the hand-verified list): '
            'the run summary and the `source-report` artifact of this workflow run.']
    out = list(head)

    def size(extra):
        return len('\n'.join(out + extra + tail)) + 1

    if broken_rows:
        out += broken_head
        for i, row in enumerate(broken_rows):
            left = len(broken_rows) - i
            more = f'| ... {left} more broken URLs, see the full report | | |'
            if size([row] + ([more] if left > 1 else [])) > limit:
                out.append(more)
                break
            out.append(row)
        out.append('')
    if site_rows and size(site_head + site_rows) <= limit:
        out += site_head + site_rows
    return '\n'.join(out + tail) + '\n'


if __name__ == '__main__':
    sys.exit(main())
