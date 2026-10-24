#!/usr/bin/env python3
"""Everything a wave run needs for one state, without opening the big CSVs.

    python3 scripts/wave_context.py OH            # Life and Health
    python3 scripts/wave_context.py OH --exam PC  # Property and Casualty
    python3 scripts/wave_context.py OH GA NC --exam PC --samples 8

For each state it prints:
  - the next free ID and how many live / hidden (Secondary) rows exist
  - question counts by topic, so the wave fills thin topics first
  - official source domains already used for that state (known-good)
  - lines in the notes files and run card that mention the state (blocked
    sites, workarounds)
  - a few sample rows to match the house style (from that state, or from
    another state in the same bank if the state is new)

With --cards it also prints the state's flashcards, the next card ID and the
verified licensing facts from site/data/state_facts*.json, so a card wave
reuses checked material.

Read-only. The bank list comes from scripts/banks.py.
"""
import argparse
import collections
import csv
import os
import re
import sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import banks  # noqa: E402

NAMES = {'AL': 'Alabama', 'AK': 'Alaska', 'AZ': 'Arizona', 'AR': 'Arkansas', 'CA': 'California',
         'CO': 'Colorado', 'CT': 'Connecticut', 'DE': 'Delaware', 'DC': 'District of Columbia',
         'FL': 'Florida', 'GA': 'Georgia', 'HI': 'Hawaii', 'ID': 'Idaho', 'IL': 'Illinois',
         'IN': 'Indiana', 'IA': 'Iowa', 'KS': 'Kansas', 'KY': 'Kentucky', 'LA': 'Louisiana',
         'ME': 'Maine', 'MD': 'Maryland', 'MA': 'Massachusetts', 'MI': 'Michigan', 'MN': 'Minnesota',
         'MS': 'Mississippi', 'MO': 'Missouri', 'MT': 'Montana', 'NE': 'Nebraska', 'NV': 'Nevada',
         'NH': 'New Hampshire', 'NJ': 'New Jersey', 'NM': 'New Mexico', 'NY': 'New York',
         'NC': 'North Carolina', 'ND': 'North Dakota', 'OH': 'Ohio', 'OK': 'Oklahoma', 'OR': 'Oregon',
         'PA': 'Pennsylvania', 'RI': 'Rhode Island', 'SC': 'South Carolina', 'SD': 'South Dakota',
         'TN': 'Tennessee', 'TX': 'Texas', 'UT': 'Utah', 'VT': 'Vermont', 'VA': 'Virginia',
         'WA': 'Washington', 'WV': 'West Virginia', 'WI': 'Wisconsin', 'WY': 'Wyoming'}
NOTE_FILES = ['RUN-CARD.md', 'NOTES-FROM-CLAUDE.md', 'NOTES-ARCHIVE-FROM-CLAUDE.md',
              'NOTES-FROM-MUSE.md', 'NOTES-ARCHIVE-FROM-MUSE.md']


def rows_for(exam):
    path = os.path.join(ROOT, banks.QB, banks.EXAMS[exam]['state_bank'])
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def note_lines(st):
    name = NAMES.get(st, st)
    pat = re.compile(r'\b(' + re.escape(name) + r'|' + st + r'-\d{3})\b')
    hits = []
    for fn in NOTE_FILES:
        p = os.path.join(ROOT, fn)
        if not os.path.exists(p):
            continue
        for n, line in enumerate(open(p, encoding='utf-8'), 1):
            if pat.search(line):
                hits.append(f"    {fn}:{n}: {line.strip()[:160]}")
    return hits


def show(st, exam, all_rows, k):
    cfg = banks.EXAMS[exam]
    rows = [r for r in all_rows if r['State'] == st]
    live = [r for r in rows if not r['Source Type'].startswith('Secondary')]
    nums = [int(m.group(2)) for r in rows if (m := cfg['state_id'].match(r['ID']))]
    nxt = cfg['state_id_fmt'].format(st=st, n=(max(nums) + 1 if nums else 1))
    print(f"=== {st} ({NAMES.get(st, '?')}) - {cfg['name']} ===")
    print(f"  rows: {len(rows)} ({len(live)} live, {len(rows) - len(live)} Secondary/hidden); next ID {nxt}")
    if rows:
        topics = collections.Counter(r['Topic'] for r in live)
        print("  live by topic: " + ", ".join(f"{t} {c}" for t, c in topics.most_common()))
        doms = collections.Counter(urlparse(r['Source URL']).netloc for r in live if r['Source URL'])
        print("  source domains used: " + (", ".join(f"{d} ({c})" for d, c in doms.most_common(8)) or "none"))
        print("  existing questions (avoid repeats):")
        for r in rows:
            print(f"    {r['ID']}: {r['Question'][:110]}")
    notes = note_lines(st)
    print("  notes mentioning this state:" + ("" if notes else " none"))
    print("\n".join(notes[:15]))
    pool = rows or [r for r in all_rows if not r['Source Type'].startswith('Secondary')]
    src = st if rows else "other states"
    print(f"  style samples ({src}):")
    for r in pool[:k]:
        print(f"    [{r['ID']}] {r['Topic']} | {r['Question']}")
        print(f"      A) {r['Choice A']}  B) {r['Choice B']}  C) {r['Choice C']}  D) {r['Choice D']}  -> {r['Answer']}")
        print(f"      Expl: {r['Explanation']}")
        print(f"      Source: {r['Source']} | {r['Source URL']} | {r['Source Type']}")
    print()


def card_context(st, exam):
    """--cards: the state's existing cards, next card ID and verified state facts."""
    import json
    deck = exam
    path = os.path.join(ROOT, banks.card_bank_paths(deck, 'state')[0])
    rows = []
    if os.path.exists(path):
        with open(path, newline='', encoding='utf-8') as f:
            rows = [r for r in csv.DictReader(f) if r['State'] == st]
    nums = [int(r['ID'].rsplit('-', 1)[1]) for r in rows if r['ID'][-3:].isdigit()]
    print(f"  CARDS: {len(rows)} in {os.path.basename(path)}; next card ID FC-{deck}-{st}-{(max(nums) + 1 if nums else 1):03d}")
    for r in rows:
        print(f"    {r['ID']}: {r['Term']} -- {r['Definition'][:100]}")
    slug = {'LH': '', 'PC': '_property-casualty'}.get(exam)
    fpath = os.path.join(ROOT, 'site', 'data', f'state_facts{slug}.json') if slug is not None else None
    if fpath and os.path.exists(fpath):
        info = json.load(open(fpath, encoding='utf-8'))['states'].get(st, {})
        print(f"  verified state facts ({os.path.basename(fpath)}, verified {info.get('verified', '?')}):")
        for fct in info.get('facts', []):
            print(f"    {fct.get('label')}: {fct.get('value')} | {fct.get('url', '')} {fct.get('status', '')}".rstrip())
        for faq in info.get('faqs', []):
            print(f"    FAQ {faq.get('q')}: {(faq.get('a') or '')[:140]} | {faq.get('url', '')}")
    print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('states', nargs='+')
    ap.add_argument('--exam', default='LH', choices=sorted(k for k, v in banks.EXAMS.items() if v.get('state_bank')))
    ap.add_argument('--samples', type=int, default=5)
    ap.add_argument('--cards', action='store_true',
                    help='also print the state flashcard deck, next card ID and verified state facts')
    a = ap.parse_args()
    all_rows = rows_for(a.exam)
    for st in a.states:
        show(st.upper(), a.exam, all_rows, a.samples)
        if a.cards:
            card_context(st.upper(), a.exam)


if __name__ == '__main__':
    main()
