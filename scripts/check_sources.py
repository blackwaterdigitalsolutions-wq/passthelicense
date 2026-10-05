#!/usr/bin/env python3
"""Check every Source URL in the question banks.

Writes a Markdown report to source-report.md and prints a summary.

  - BROKEN: 404/410, dead domain, or connection failure. These need fixing.
  - BLOCKED: 401/403/429/503. Many state legislature sites block automated
    requests, so these are warnings, not failures.
  - OK: everything else that loads.

Exit 1 if anything is BROKEN, else 0.
Run from the repo root: python3 scripts/check_sources.py
"""
import csv
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

BANKS = ['question-bank/LH_State_Questions.csv', 'question-bank/LH_General_Bank.csv']
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0 Safari/537.36')
BLOCKED_CODES = {401, 403, 405, 406, 429, 503}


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
    return urls


def check(url):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return url, 'OK', resp.status
    except urllib.error.HTTPError as e:
        if e.code in BLOCKED_CODES:
            return url, 'BLOCKED', e.code
        return url, 'BROKEN', e.code
    except Exception as e:  # DNS, timeout, TLS, reset
        return url, 'BROKEN', type(e).__name__


def main():
    urls = collect()
    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(check, sorted(urls)))
    broken = [r for r in results if r[1] == 'BROKEN']
    blocked = [r for r in results if r[1] == 'BLOCKED']

    lines = [f'Checked {len(results)} unique source URLs: '
             f'{len(results) - len(broken) - len(blocked)} OK, '
             f'{len(broken)} broken, {len(blocked)} blocked by the site.', '']
    if broken:
        lines += ['## Broken (fix these)', '', '| URL | Result | Used by |', '|---|---|---|']
        lines += [f'| {u} | {c} | {", ".join(urls[u])} |' for u, _, c in broken]
        lines.append('')
    if blocked:
        lines += ['## Blocked automated check (spot-check by hand)', '',
                  '| URL | Result | Used by |', '|---|---|---|']
        lines += [f'| {u} | {c} | {", ".join(urls[u])} |' for u, _, c in blocked]
    report = '\n'.join(lines) + '\n'
    with open('source-report.md', 'w') as f:
        f.write(report)
    print(report)
    return 1 if broken else 0


if __name__ == '__main__':
    sys.exit(main())
