#!/usr/bin/env python3
"""Shared registry of question banks, used by every check script.

One entry per exam family. A new exam (SIE, Series 7, ...) is added here by
its own setup pull request; the validator, merger, duplicate scan and link
check all read this list, so nothing else is hard-wired to file names.

Incoming file names (in incoming/) decide which exam a file belongs to:
  - Life and Health state wave:   Wave_N_<ST-ST-ST>.csv
  - P&C general-bank batch:       PC_General_N.csv
  - P&C state wave:               PC_Wave_N_<ST-ST-ST>.csv
A file whose name starts with "<PREFIX>_" for a prefix below belongs to that
exam. Anything else is Life and Health (the original naming). The header row
decides whether it is a state wave or a general-bank batch.
"""
import os
import re

QB = 'question-bank'
DATA = 'site/data'

STATE_HEADERS = ['ID', 'State', 'Topic', 'Question', 'Choice A', 'Choice B',
                 'Choice C', 'Choice D', 'Answer', 'Explanation', 'Source',
                 'Source URL', 'Source Type']
SECURITIES_HEADERS = ['ID', 'Batch', 'Line', 'Section', 'Question', 'Choice A',
                      'Choice B', 'Choice C', 'Choice D', 'Answer', 'Explanation',
                      'Source', 'Source URL', 'Source Type']
GENERAL_HEADERS = ['ID', 'Batch', 'Line', 'Section', 'Question', 'Choice A',
                   'Choice B', 'Choice C', 'Choice D', 'Answer', 'Explanation']

EXAMS = {
    'LH': {
        'name': 'Life and Health',
        'state_bank': 'LH_State_Questions.csv',
        'general_bank': 'LH_General_Bank.csv',
        # State IDs look like WA-020
        'state_id': re.compile(r'^([A-Z]{2})-(\d{3})$'),
        'state_id_example': 'WA-020',
        'state_id_fmt': '{st}-{n:03d}',
        # General IDs: one letter per Line, e.g. L-150, H-125
        'lines': {'Life': 'L', 'Health': 'H'},
    },
    'PC': {
        'name': 'Property and Casualty',
        'state_bank': 'PC_State_Questions.csv',
        'general_bank': 'PC_General_Bank.csv',
        # State IDs look like PC-CA-001, so they never collide with CA-001
        'state_id': re.compile(r'^PC-([A-Z]{2})-(\d{3})$'),
        'state_id_example': 'PC-CA-001',
        'state_id_fmt': 'PC-{st}-{n:03d}',
        'lines': {'Property': 'P', 'Casualty': 'C'},
    },
}
EXAMS['S6'] = {
    'name': 'Series 6', 'state_bank': None, 'general_bank': 'S6_Bank.csv',
    'lines': {'Series 6': 'S6'}, 'general_id': re.compile(r'^(S6)-(\d{3})$'),
    'headers': SECURITIES_HEADERS, 'sections': ('F1', 'F2', 'F3', 'F4'),
}
DEFAULT_EXAM = 'LH'
GENERAL_ID = re.compile(r'^([A-Z])-(\d{3})$')


def exam_for_file(path):
    """Exam prefix for an incoming file, from its name."""
    name = os.path.basename(path)
    head = name.split('_', 1)[0].upper()
    return head if head in EXAMS and '_' in name else DEFAULT_EXAM


def bank_paths(prefix, kind):
    """(question-bank path, site/data path) for an exam's 'state' or 'general' bank."""
    fname = EXAMS[prefix][f'{kind}_bank']
    return os.path.join(QB, fname), os.path.join(DATA, fname)


def all_banks():
    """Yield (prefix, kind, question-bank path) for every bank."""
    for prefix in EXAMS:
        for kind in ('state', 'general'):
            if EXAMS[prefix].get(f'{kind}_bank'):
                yield prefix, kind, bank_paths(prefix, kind)[0]
