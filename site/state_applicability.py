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
