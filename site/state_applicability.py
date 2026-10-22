"""Reviewed sidecar metadata; incoming CSV schemas stay unchanged (issue #234)."""
import hashlib
import json
from urllib.parse import urlparse


def fingerprint(row):
    # Reviewed is an operational flag, not part of the question's meaning.
    content = {k: (v or '').strip() for k, v in row.items() if k != 'Reviewed'}
    return hashlib.sha256(json.dumps(content, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def validate(entries, rows, families):
    for ident, entry in entries.items():
        if ident not in rows:
            raise ValueError(f'Applicability ID not in state banks: {ident}')
        row = rows[ident]
        allowed = families['PC' if ident.startswith('PC-') else 'LH']
        lines = entry.get('lines', [])
        if not lines or len(set(lines)) != len(lines) or any(l not in allowed for l in lines):
            raise ValueError(f'Invalid applicability lines: {ident}')
        if entry.get('fingerprint') != fingerprint(row):
            raise ValueError(f'Re-review changed applicability question: {ident}')
        host = urlparse(entry.get('url', '')).hostname or ''
        if not (host.endswith('.gov') or host.endswith('.us')) or not entry.get('basis') or not entry.get('reviewed'):
            raise ValueError(f'Applicability needs official evidence and review date: {ident}')


def coverage(entries, rows, families):
    """Live coverage by family/state; shared rows count once in the backlog.

    Match build.py's publishability rules. Unclassified rows remain in the
    combined exam only; hidden Secondary rows do not inflate live coverage.
    Call validate before reporting so stale evidence cannot count as reviewed.
    """
    validate(entries, rows, families)
    groups = {}
    for ident, row in rows.items():
        if row.get('Answer') not in ('A', 'B', 'C', 'D') or row.get('Source Type', '').strip().lower().startswith('secondary'):
            continue
        family = 'PC' if ident.startswith('PC-') else 'LH'
        key = (family, row['State'].strip().upper())
        group = groups.setdefault(key, {'family': family, 'state': key[1], 'total': 0,
                                       'reviewed': 0, 'unclassified': [],
                                       'lines': {line: 0 for line in families[family]}})
        group['total'] += 1
        lines = entries.get(ident, {}).get('lines', [])
        if lines:
            group['reviewed'] += 1
            for line in lines:
                group['lines'][line] += 1
        else:
            group['unclassified'].append(ident)
    for group in groups.values():
        group['unclassified'].sort()
    return [groups[key] for key in sorted(groups)]

