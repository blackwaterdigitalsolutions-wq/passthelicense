#!/usr/bin/env python3
"""NCLEX-RN and NCLEX-PN item banks: validate, merge, scan and change status (setup #1563, master #1560).

NGN items are nested, so NCLEX banks are JSON (schema: site/ngn_items.py; rules: docs/workflow/nclex.md):

    question-bank/NCLEX_Items.json   {"items": [...]}   every item, any status
    question-bank/NCLEX_Cases.json   {"cases": [...]}   every case study
    site/data/NCLEX_Items.json, site/data/NCLEX_Cases.json   identical copies the site build reads

Batches arrive in incoming/ (one file per PR, branch named like the file):

    NCLEX_RN_N.json      standalone RN items   RN-0001...   branch nclex-rn-N      IDs (N-1)*100+1 to N*100
    NCLEX_PN_N.json      standalone PN items   PN-0001...   branch nclex-pn-N      same blocks
    NCLEX_NGN_N.json     bow-tie and trend     RN-NGN-0001  branch nclex-ngn-N     same blocks, one exam per file
    NCLEX_RN_CS_N.json   RN case studies       RN-CS-001    branch nclex-rn-cs-N   cases (N-1)*20+1 to N*20
    NCLEX_PN_CS_N.json   PN case studies       PN-CS-001    branch nclex-pn-cs-N   same blocks

Each batch owns its ID block, so batches merge in any order. A file is {"items": [...]} (case files also
{"cases": [...]}, with each case's six items in "items"). New items are draft or fact_checked, never published:
publishing is its own step (below), after the fact-check.

Commands (run from the repo root):
    python3 scripts/nclex.py check                     validate incoming/NCLEX_*.json and both banks
    python3 scripts/nclex.py mark-checked FILE --by Muse --date 2026-12-20 [--ids ID ...]
                                                       draft -> fact_checked in an incoming file or the bank
    python3 scripts/nclex.py publish --by Muse [--exam RN] [--ids ID ...]
                                                       fact_checked -> published in the bank (both copies)
    python3 scripts/nclex.py reopen FLAG               a guideline changed: every item and case carrying FLAG
                                                       goes back to draft (both copies)
validate_wave.py, merge_wave.py and check_duplicates.py call the functions here for NCLEX files.
"""
import argparse
import datetime
import difflib
import glob
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'site'))
import ngn_items  # noqa: E402

ITEMS, CASES = 'NCLEX_Items.json', 'NCLEX_Cases.json'
BANK_DIRS = ('question-bank', 'site/data')
ARCHIVE = 'question-bank/waves-archive'
NAME = re.compile(r'^NCLEX_(RN|PN|NGN)(_CS)?_([1-9]\d*)\.json$')
ITEM_BLOCK, CASE_BLOCK = 100, 20
NEAR = 0.90
IMAGE_DIR = 'site/src/q-img'  # relative to the repo root, like validate_wave.py


def is_nclex_file(path):
    return os.path.basename(path).startswith('NCLEX_') and path.endswith('.json')


def incoming_files():
    return sorted(glob.glob('incoming/NCLEX_*.json'), key=lambda p: (NAME.match(os.path.basename(p)) is None, p))


def parse_name(path):
    """(kind, exam or None, batch) for a valid file name, else None. kind: items, ngn or cases."""
    m = NAME.match(os.path.basename(path))
    if not m or (m.group(1) == 'NGN' and m.group(2)):
        return None
    kind = 'cases' if m.group(2) else ('ngn' if m.group(1) == 'NGN' else 'items')
    return kind, (None if m.group(1) == 'NGN' else m.group(1)), int(m.group(3))


def bank_path(name, where='question-bank'):
    return os.path.join(where, name)


def read_bank(where='question-bank'):
    items_p, cases_p = bank_path(ITEMS, where), bank_path(CASES, where)
    items = ngn_items.load_json(items_p)['items'] if os.path.exists(items_p) else []
    cases = ngn_items.load_json(cases_p)['cases'] if os.path.exists(cases_p) else []
    return items, cases


def write_json(path, data):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(data, fh, indent=2, ensure_ascii=True)
        fh.write('\n')


def write_bank(items, cases):
    items = sorted(items, key=lambda it: it['item_id'])
    cases = sorted(cases, key=lambda c: c['case_id'])
    for where in BANK_DIRS:
        write_json(bank_path(ITEMS, where), {'items': items})
        write_json(bank_path(CASES, where), {'cases': cases})


def read_file(path):
    """(items, cases, errors) for one incoming file."""
    try:
        data = ngn_items.load_json(path)
    except (OSError, ValueError) as exc:
        return [], [], [f'{path}: not valid JSON ({exc})']
    if not isinstance(data, dict):
        return [], [], [f'{path}: the file is a JSON object {{"items": [...]}}']
    kind = (parse_name(path) or ('items',))[0]
    allowed = {'items', 'cases'} if kind == 'cases' else {'items'}
    if set(data) != allowed or not all(isinstance(data[k], list) for k in allowed):
        want = '{"cases": [...], "items": [...]}' if kind == 'cases' else '{"items": [...]}'
        return [], [], [f'{path}: the file must be exactly {want}']
    return data['items'], data.get('cases', []), []


def _num(rx, s):
    m = rx.fullmatch(s) if isinstance(s, str) else None
    return int(m.group(2)) if m else None


def validate_file(path, bank=None, used=None):
    """Validate one incoming NCLEX file against the schema, its name, its ID block and the bank.
    used: IDs from earlier files in the same run. Returns (errors, warnings)."""
    tag = os.path.basename(path)
    parsed = parse_name(path)
    if not parsed:
        return [f'{tag}: NCLEX files are named NCLEX_RN_N.json, NCLEX_PN_N.json, NCLEX_NGN_N.json, '
                'NCLEX_RN_CS_N.json or NCLEX_PN_CS_N.json'], []
    kind, exam, n = parsed
    items, cases, errs = read_file(path)
    if errs:
        return errs, []
    if not items:
        return [f'{tag}: the file has no items'], []
    errs, warns = ngn_items.check_bank(items, cases)
    errs += ngn_items.missing_images(items, IMAGE_DIR)
    errs = [f'{tag}: {e}' for e in errs]
    warns = [f'{tag}: {w}' for w in warns]
    exams = {it.get('exam') for it in items if isinstance(it, dict)} | {c.get('exam') for c in cases if isinstance(c, dict)}
    if exam and exams != {exam}:
        errs.append(f'{tag}: every item in an {exam} file is exam {exam}')
    if not exam and len(exams) != 1:
        errs.append(f'{tag}: an NGN file holds one exam\'s items (RN or PN), found {sorted(map(str, exams))}')
    ex = exam or (sorted(map(str, exams))[0] if exams else 'RN')
    for it in items:
        if not isinstance(it, dict):
            continue
        if it.get('status') not in ('draft', 'fact_checked'):
            errs.append(f'{tag}: {it.get("item_id")}: new items are draft or fact_checked; publishing is a later step')
    for c in cases:
        if isinstance(c, dict) and c.get('status') not in ('draft', 'fact_checked'):
            errs.append(f'{tag}: {c.get("case_id")}: new case studies are draft or fact_checked')
    # ID blocks: batch N owns a fixed range, numbered from its start with no gaps.
    if kind == 'cases':
        if any(isinstance(it, dict) and it.get('case_id') is None for it in items):
            errs.append(f'{tag}: a case study file holds only case items; standalone items go in NCLEX_{ex}_N.json')
        nums = [_num(ngn_items.CASE_ID, c.get('case_id')) for c in cases if isinstance(c, dict)]
        start, block, fmt = (n - 1) * CASE_BLOCK + 1, CASE_BLOCK, f'{ex}-CS-{{:03d}}'
        if not cases:
            errs.append(f'{tag}: a case study file needs its cases')
    else:
        if cases or any(isinstance(it, dict) and it.get('case_id') is not None for it in items):
            errs.append(f'{tag}: case items go in NCLEX_{ex}_CS_N.json')
        rx = ngn_items.NGN_ID if kind == 'ngn' else ngn_items.STANDALONE_ID
        nums = [_num(rx, it.get('item_id')) for it in items if isinstance(it, dict)]
        start, block = (n - 1) * ITEM_BLOCK + 1, ITEM_BLOCK
        fmt = f'{ex}-NGN-{{:04d}}' if kind == 'ngn' else f'{ex}-{{:04d}}'
    want = list(range(start, start + len(nums)))
    if None in nums or nums != want:
        errs.append(f'{tag}: IDs must run {fmt.format(start)}, {fmt.format(start + 1)}, ... in order (batch {n} '
                    f'owns {fmt.format(start)} to {fmt.format(start + block - 1)})')
    elif len(nums) > block:
        errs.append(f'{tag}: a batch holds at most {block} {"case studies" if kind == "cases" else "items"}')
    # Against the bank and earlier files in this run.
    b_items, b_cases = bank if bank is not None else read_bank()
    taken = {it['item_id'] for it in b_items} | {c['case_id'] for c in b_cases} | (used or set())
    dup = [oid for oid in (o.get('item_id') or o.get('case_id') for o in items + cases if isinstance(o, dict))
           if oid in taken]
    if dup:
        errs.append(f'{tag}: {len(dup)} ID(s) already in the bank, from {dup[0]} (batch {n} may have merged already)')
    if used is not None:
        used |= {obj.get('item_id') or obj.get('case_id') for obj in items + cases if isinstance(obj, dict)}
    return errs, warns


def validate_all():
    """Every incoming NCLEX file plus both bank copies. Returns (errors, warnings, files checked)."""
    errs, warns = [], []
    bank = read_bank()
    if read_bank('site/data') != bank:
        errs.append('NCLEX banks: site/data/ and question-bank/ copies differ (merge and publish write both)')
    be, bw = ngn_items.check_bank(*bank)
    errs += [f'NCLEX bank: {e}' for e in be]
    used = set()
    files = incoming_files()
    for f in files:
        e, w = validate_file(f, bank, used)
        errs += e
        warns += w
    for f in glob.glob('incoming/*.json'):
        if not is_nclex_file(f):
            errs.append(f'{os.path.basename(f)}: the only JSON files in incoming/ are NCLEX batches (NCLEX_...json)')
    return errs, warns, files


def merge_one(path):
    """Append one validated file to both bank copies and archive it. Returns (ok, messages)."""
    errs, _ = validate_file(path)
    if errs:
        return False, errs
    items, cases, _ = read_file(path)
    b_items, b_cases = read_bank()
    write_bank(b_items + items, b_cases + cases)
    os.makedirs(ARCHIVE, exist_ok=True)
    shutil.move(path, os.path.join(ARCHIVE, os.path.basename(path)))
    what = f'{len(items)} items' + (f' in {len(cases)} case studies' if cases else '')
    return True, [f'{what} -> {ITEMS}' + (f' and {CASES}' if cases else '')]


def _norm(text):
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]', ' ', str(text).lower())).strip()


def _fingerprint(it):
    """Stem plus every choice text: case stems repeat by design ("Select all that apply"), choices do not."""
    lay = it.get('layout') if isinstance(it.get('layout'), dict) else {}
    texts = []

    def walk(v):
        if isinstance(v, dict):
            if 'text' in v and isinstance(v['text'], str):
                texts.append(v['text'])
            for k, x in v.items():
                if k != 'text':
                    walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
        elif isinstance(v, str):
            texts.append(v)
    walk(lay)
    return _norm(str(it.get('stem', '')) + ' | ' + ' '.join(sorted(texts)))


def duplicate_scan():
    """Exact duplicates (errors) and 90 percent near duplicates (warnings) per exam, across the bank and incoming
    files; case studies compared on their client summary. Returns (errors, warnings)."""
    pool = {}
    items, cases = read_bank()
    for it in items:
        pool.setdefault(('item', it.get('exam')), []).append((it.get('item_id'), _fingerprint(it)))
    for c in cases:
        pool.setdefault(('case', c.get('exam')), []).append((c.get('case_id'), _norm(c.get('client_summary', ''))))
    for f in incoming_files():
        f_items, f_cases, e = read_file(f)
        if e:
            continue
        for it in f_items:
            if isinstance(it, dict):
                pool.setdefault(('item', it.get('exam')), []).append((it.get('item_id'), _fingerprint(it)))
        for c in f_cases:
            if isinstance(c, dict):
                pool.setdefault(('case', c.get('exam')), []).append((c.get('case_id'), _norm(c.get('client_summary', ''))))
    errs, warns = [], []
    for (what, exam), rows in pool.items():
        seen = {}
        for oid, fp in rows:
            if fp in seen:
                errs.append(f'NCLEX {exam}: {oid} is an exact duplicate of {seen[fp]}')
            else:
                seen[fp] = oid
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                a, b = rows[i][1], rows[j][1]
                if a == b:
                    continue
                sm = difflib.SequenceMatcher(None, a, b)
                if sm.real_quick_ratio() >= NEAR and sm.quick_ratio() >= NEAR and sm.ratio() >= NEAR:
                    warns.append(f'NCLEX {exam}: {rows[i][0]} and {rows[j][0]} are {sm.ratio():.0%} similar')
    return errs, warns


def _set_checked(objs, ids, by, date):
    n = 0
    for o in objs:
        oid = o.get('item_id') or o.get('case_id')
        if o.get('status') == 'draft' and (not ids or oid in ids):
            o.update(status='fact_checked', checked_by=by, checked_date=date)
            n += 1
    return n


def cmd_mark_checked(a):
    date = a.date or datetime.date.today().isoformat()
    if a.file in ('bank', ITEMS, bank_path(ITEMS)):
        items, cases = read_bank()
        n = _set_checked(items + cases, set(a.ids or []), a.by, date)
        write_bank(items, cases)
    else:
        data = ngn_items.load_json(a.file)
        n = _set_checked(data.get('items', []) + data.get('cases', []), set(a.ids or []), a.by, date)
        write_json(a.file, data)
    print(f'{n} draft entries marked fact_checked by {a.by} on {date}')


def cmd_publish(a):
    items, cases = read_bank()
    ids, n = set(a.ids or []), 0
    for o in items + cases:
        oid = o.get('item_id') or o.get('case_id')
        if o['status'] == 'fact_checked' and (not ids or oid in ids) and (not a.exam or o['exam'] == a.exam):
            o['status'] = 'published'
            n += 1
    # A case goes live only with all six items: leave a case (and say so) whose items are not all published.
    by_item = {it['item_id']: it for it in items}
    held = []
    for c in cases:
        if c['status'] == 'published' and any(by_item.get(i, {}).get('status') != 'published' for i in c['item_ids']):
            c['status'] = 'fact_checked'
            held.append(c['case_id'])
            n -= 1
    errs, _ = ngn_items.check_bank(items, cases)
    if errs:
        print('Not published; the bank would fail its checks:')
        for e in errs:
            print('  -', e)
        return 1
    write_bank(items, cases)
    print(f'{n} entries published' + (f'; held back (items not all published): {", ".join(held)}' if held else ''))
    return 0


def cmd_reopen(a):
    if a.flag not in ngn_items.GUIDELINE_FLAGS and not ngn_items.DAILYMED_FLAG.fullmatch(a.flag):
        sys.exit(f'unknown guideline flag {a.flag}; one of {", ".join(ngn_items.GUIDELINE_FLAGS)} or DAILYMED:<drug>')
    items, cases = read_bank()
    n = 0
    for o in items + cases:
        if a.flag in o['guideline_flags'] and o['status'] != 'retired':
            o.update(status='draft', checked_by='', checked_date='')
            n += 1
    # A case with a reopened item cannot stay published.
    reopened = {it['item_id'] for it in items if it['status'] == 'draft'}
    for c in cases:
        if c['status'] == 'published' and reopened & set(c['item_ids']):
            c.update(status='draft', checked_by='', checked_date='')
            n += 1
    write_bank(items, cases)
    print(f'{n} entries carrying {a.flag} (or in a case study with one) are back to draft for re-review')
    return 0


def cmd_check(_a):
    errs, warns, files = validate_all()
    d_err, d_warn = duplicate_scan()
    for w in warns + d_warn:
        print('WARNING', w)
    for e in errs + d_err:
        print('ERROR  ', e)
    print(f'NCLEX: {len(files)} incoming file(s), {len(errs) + len(d_err)} problem(s).')
    return 1 if errs or d_err else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('check')
    p = sub.add_parser('mark-checked')
    p.add_argument('file', help='an incoming NCLEX file, or "bank"')
    p.add_argument('--by', required=True)
    p.add_argument('--date')
    p.add_argument('--ids', nargs='*')
    p = sub.add_parser('publish')
    p.add_argument('--by', required=True, help='who approved publishing (for the commit message)')
    p.add_argument('--exam', choices=('RN', 'PN'))
    p.add_argument('--ids', nargs='*')
    p = sub.add_parser('reopen')
    p.add_argument('flag')
    a = ap.parse_args(argv)
    return {'check': cmd_check, 'mark-checked': cmd_mark_checked, 'publish': cmd_publish,
            'reopen': cmd_reopen}[a.cmd](a) or 0


if __name__ == '__main__':
    sys.exit(main())
