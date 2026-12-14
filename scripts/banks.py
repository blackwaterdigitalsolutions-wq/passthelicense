#!/usr/bin/env python3
"""Shared registry of question banks, used by every check script.

One entry per exam family. A new exam (SIE, Series 7, ...) is added here by
its own setup pull request; the validator, merger, duplicate scan and link
check all read this list, so nothing else is hard-wired to file names.

Incoming file names (in incoming/) decide which exam a file belongs to:
  - Life and Health state wave:   Wave_N_<ST-ST-ST>.csv
  - P&C general-bank batch:       PC_General_N.csv
  - P&C state wave:               PC_Wave_N_<ST-ST-ST>.csv
  - Real estate national batch:   RE_General_N.csv
  - Real estate state wave:       RE_Wave_N_<ST-ST>.csv
  - Driver permit national batch: DP_General_N.csv
  - Driver permit state wave:     DP_Wave_N_<ST-ST>.csv
  - CDL batch:                    CDL_General_N.csv (no state bank)
  - NMLS SAFE MLO batch:          MLO_Batch_N.csv (no state bank)
  - PTCB PTCE batch:              PTCB_Batch_N.csv (no state bank)
  - Series 9 / Series 10 batch:   S9_Batch_N.csv / S10_Batch_N.csv (two banks)
Flashcard files start with "FC_" and are handled by scripts/cards.py (decks
are registered at the bottom of this file).
A file whose name starts with "<PREFIX>_" for a prefix below belongs to that
exam. Only Wave_ names default to Life and Health; unknown prefixes fail closed. The header row
decides whether it is a state wave or a general-bank batch.
"""
import os
import re
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site'))
from nasaa import SECTIONS as NASAA_SECTIONS, parse_exams as parse_nasaa_exams
from realestate import PEARSON as RE_PEARSON, PSI as RE_PSI

QB = 'question-bank'
DATA = 'site/data'

STATE_HEADERS = ['ID', 'State', 'Topic', 'Question', 'Choice A', 'Choice B',
                 'Choice C', 'Choice D', 'Answer', 'Explanation', 'Source',
                 'Source URL', 'Source Type']
SECURITIES_HEADERS = ['ID', 'Batch', 'Line', 'Section', 'Question', 'Choice A',
                      'Choice B', 'Choice C', 'Choice D', 'Answer', 'Explanation',
                      'Source', 'Source URL', 'Source Type']
NASAA_HEADERS = SECURITIES_HEADERS + ['Exams']
# Real estate (setup #898, master #846): sourced banks plus the two vendor outline tags.
# National rows fill both tags; state rows leave them blank.
RE_OUTLINE_HEADERS = ['Pearson Section', 'PSI Section']
RE_GENERAL_HEADERS = SECURITIES_HEADERS + RE_OUTLINE_HEADERS
RE_STATE_HEADERS = STATE_HEADERS + RE_OUTLINE_HEADERS
# Driver permit (setup #1163, master #1161): sourced banks plus an optional sign image (#1164).
# Image is a file name in site/static/q-img/ or blank; a row with an Image must have Image Alt.
DP_IMAGE_HEADERS = ['Image', 'Image Alt']
DP_GENERAL_HEADERS = SECURITIES_HEADERS + DP_IMAGE_HEADERS
DP_STATE_HEADERS = STATE_HEADERS + DP_IMAGE_HEADERS
# National Section values; the same codes are the exam's sections in site/content/fields.json.
DP_SECTIONS = ('Regulatory signs', 'Warning and guide signs', 'Signals and markings', 'Safe driving')
# CDL (setup #1348, master #1334): one shared bank for the eight knowledge tests; Section is the test.
# Same optional image columns as the driver permit. No state question bank (state rules are facts only).
CDL_GENERAL_HEADERS = SECURITIES_HEADERS + DP_IMAGE_HEADERS
CDL_SECTIONS = ('General Knowledge', 'Air Brakes', 'Combination', 'Doubles/Triples', 'Tank', 'HazMat',
                'Passenger', 'School Bus')
# NMLS SAFE MLO (setup #1461, master #1458): one national bank. Section is one of the five NMLS outline
# areas; Topic is the outline subtopic, so a revised outline (watch #1459) can be remapped row by row.
MLO_SECTIONS = ('Federal Mortgage Related Laws', 'Uniform State Content', 'General Mortgage Knowledge',
                'Mortgage Loan Origination Activities', 'Ethics')
MLO_TOPICS = {
    'Federal Mortgage Related Laws': ('RESPA', 'ECOA', 'TILA', 'TRID', 'Other federal laws', 'Regulatory authority'),
    'Uniform State Content': ('SAFE Act and regulators', 'Licensing', 'Compliance'),
    'General Mortgage Knowledge': ('Loan programs', 'Loan products', 'Terms'),
    'Mortgage Loan Origination Activities': ('Application and disclosures', 'Qualification and underwriting',
                                             'Closing', 'Calculations'),
    'Ethics': ('Ethical issues', 'Ethical behavior'),
}
MLO_GENERAL_HEADERS = SECURITIES_HEADERS + ['Topic']
# PTCB PTCE (setup #1518, master #1516): one national bank. Section is one of the four PTCE domains (outline
# v1.4, effective 2026-01-06); Topic is the outline knowledge area, so a revised outline can be remapped row by row.
PTCB_SECTIONS = ('Medications', 'Federal Requirements', 'Patient Safety and Quality Assurance',
                 'Order Entry and Processing')
PTCB_TOPICS = {
    'Medications': ('1.1 Names and classes', '1.2 Therapeutic duplications', '1.3 Interactions and contraindications',
                    '1.4 Strengths, doses and dosage forms', '1.5 Side effects and allergies', '1.6 Indications',
                    '1.7 Drug stability', '1.8 Storage'),
    'Federal Requirements': ('2.1 Hazardous and non-hazardous waste', '2.2 Controlled substance prescriptions',
                             '2.3 Controlled substance handling', '2.4 Restricted drug programs', '2.5 Recalls',
                             '2.6 DSCSA'),
    'Patient Safety and Quality Assurance': ('3.1 High-alert and look-alike drugs', '3.2 Error prevention',
                                             '3.3 Pharmacist intervention', '3.4 Event reporting',
                                             '3.5 Prescription error types', '3.6 Infection prevention'),
    'Order Entry and Processing': ('4.1 Calculations and sig codes', '4.2 Administration supplies',
                                   '4.3 Lot, expiration and NDC', '4.4 Returns'),
}
PTCB_GENERAL_HEADERS = SECURITIES_HEADERS + ['Topic']
# Removed from the 2026 outline (PTCB job analysis): a row that teaches them is out of scope.
PTCB_REMOVED_TERMS = ('compounding', 'alligation')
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
EXAMS['SIE'] = {
    'name': 'SIE', 'state_bank': None, 'general_bank': 'SIE_Bank.csv',
    'lines': {'SIE': 'SIE'}, 'general_id': re.compile(r'^(SIE)-(\d{3})$'),
    'headers': SECURITIES_HEADERS, 'sections': ('1', '2', '3', '4'),
}
EXAMS['S7'] = {
    'name': 'Series 7', 'state_bank': None, 'general_bank': 'S7_Bank.csv',
    'lines': {'Series 7': 'S7'}, 'general_id': re.compile(r'^(S7)-(\d{3})$'),
    'headers': SECURITIES_HEADERS, 'sections': ('F1', 'F2', 'F3', 'F4'),
}
EXAMS['S24'] = {
    'name': 'Series 24', 'state_bank': None, 'general_bank': 'S24_Bank.csv',
    'lines': {'Series 24': 'S24'}, 'general_id': re.compile(r'^(S24)-(\d{3})$'),
    'headers': SECURITIES_HEADERS, 'sections': ('F1', 'F2', 'F3', 'F4', 'F5'),
}
EXAMS['S57'] = {  # Series 57 setup #1336
    'name': 'Series 57', 'state_bank': None, 'general_bank': 'S57_Bank.csv',
    'lines': {'Series 57': 'S57'}, 'general_id': re.compile(r'^(S57)-(\d{3})$'),
    'headers': SECURITIES_HEADERS, 'sections': ('F1', 'F2'),
}
# Series 9 and 10 setup #1683 (master #1682): the two halves of the General Securities Sales Supervisor
# registration. Two banks and two prefixes; S10 IDs never match the S1-style patterns of other exams.
EXAMS['S9'] = {
    'name': 'Series 9', 'state_bank': None, 'general_bank': 'S9_Bank.csv',
    'lines': {'Series 9': 'S9'}, 'general_id': re.compile(r'^(S9)-(\d{3})$'),
    'headers': SECURITIES_HEADERS, 'sections': ('F1', 'F2', 'F3', 'F4'),
    'id_block': 100,  # validate_wave: batch N owns S9-(N-1)01 to S9-N00, so batches merge in any order
}
EXAMS['S10'] = {
    'name': 'Series 10', 'state_bank': None, 'general_bank': 'S10_Bank.csv',
    'lines': {'Series 10': 'S10'}, 'general_id': re.compile(r'^(S10)-(\d{3})$'),
    'headers': SECURITIES_HEADERS, 'sections': ('F1', 'F2', 'F3', 'F4'),
    'id_block': 100,  # validate_wave: batch N owns S10-(N-1)01 to S10-N00, so batches merge in any order
}
DEFAULT_EXAM = 'LH'
EXAMS['NASAA'] = {
    'name': 'NASAA', 'state_bank': None, 'general_bank': 'NASAA_Bank.csv',
    'lines': {'NASAA': 'NASAA'}, 'general_id': re.compile(r'^(NASAA)-(\d{3})$'),
    'headers': NASAA_HEADERS, 'sections': ('Shared',),
}
EXAMS['RE'] = {
    'name': 'Real Estate', 'state_bank': 'RE_State_Questions.csv', 'general_bank': 'RE_General_Bank.csv',
    # State IDs look like RE-TX-001; national IDs look like RE-001
    'state_id': re.compile(r'^RE-([A-Z]{2})-(\d{3})$'),
    'state_id_example': 'RE-TX-001',
    'state_id_fmt': 'RE-{st}-{n:03d}',
    'lines': {'Real Estate': 'RE'}, 'general_id': re.compile(r'^(RE)-(\d{3})$'),
    'headers': RE_GENERAL_HEADERS, 'state_headers': RE_STATE_HEADERS,
    # File names: incoming/RE_General_N.csv and incoming/RE_Wave_N_<ST-ST>.csv
    'general_file': r'RE_General_[1-9]\d*\.csv', 'state_file': r'RE_Wave_[1-9]\d*_[A-Z]{2}(?:-[A-Z]{2})*\.csv',
    # National rows must carry both outline tags; state rows must leave them blank.
    'outline': {'Pearson Section': tuple(RE_PEARSON), 'PSI Section': tuple(RE_PSI)},
}
EXAMS['DP'] = {
    'name': 'Drivers Permit', 'state_bank': 'DP_State_Questions.csv', 'general_bank': 'DP_General_Bank.csv',
    # State IDs look like DP-CA-001; national IDs look like DP-001
    'state_id': re.compile(r'^DP-([A-Z]{2})-(\d{3})$'),
    'state_id_example': 'DP-CA-001',
    'state_id_fmt': 'DP-{st}-{n:03d}',
    'lines': {'Drivers Permit': 'DP'}, 'general_id': re.compile(r'^(DP)-(\d{3})$'),
    'headers': DP_GENERAL_HEADERS, 'state_headers': DP_STATE_HEADERS,
    # File names: incoming/DP_General_N.csv and incoming/DP_Wave_N_<ST-ST>.csv
    'general_file': r'DP_General_[1-9]\d*\.csv', 'state_file': r'DP_Wave_[1-9]\d*_[A-Z]{2}(?:-[A-Z]{2})*\.csv',
    'sections': DP_SECTIONS,
    'images': True,  # optional Image / Image Alt columns (#1164)
}
EXAMS['CDL'] = {
    'name': 'CDL', 'state_bank': None, 'general_bank': 'CDL_General_Bank.csv',
    'lines': {'CDL': 'CDL'}, 'general_id': re.compile(r'^(CDL)-(\d{3}|[1-9]\d{3})$'),  # CDL-001..CDL-9999 (#1421: eight tests outgrew 999)
    'headers': CDL_GENERAL_HEADERS,
    'general_file': r'CDL_General_[1-9]\d*\.csv',  # incoming/CDL_General_N.csv on branch cdl-general-N
    'sections': CDL_SECTIONS,
    'images': True,
}
EXAMS['MLO'] = {
    'name': 'NMLS SAFE MLO', 'state_bank': None, 'general_bank': 'MLO_General_Bank.csv',
    'lines': {'NMLS': 'MLO'}, 'general_id': re.compile(r'^(MLO)-(\d{3})$'),
    'headers': MLO_GENERAL_HEADERS,  # incoming/MLO_Batch_N.csv on branch mlo-batch-N
    'sections': MLO_SECTIONS,
    'outline': {'Topic': tuple(t for ts in MLO_TOPICS.values() for t in ts)},
    'topics_by_section': MLO_TOPICS,  # validate_wave: each row's Topic must belong to its Section
}
EXAMS['PTCB'] = {
    'name': 'PTCB PTCE', 'state_bank': None, 'general_bank': 'PTCB_General_Bank.csv',
    'lines': {'PTCB': 'PTCB'}, 'general_id': re.compile(r'^(PTCB)-(\d{3})$'),
    'headers': PTCB_GENERAL_HEADERS,  # incoming/PTCB_Batch_N.csv on branch ptcb-batch-N
    'sections': PTCB_SECTIONS,
    'outline': {'Topic': tuple(t for ts in PTCB_TOPICS.values() for t in ts)},
    'topics_by_section': PTCB_TOPICS,
    'removed_terms': PTCB_REMOVED_TERMS,  # validate_wave: not in the question, choices or explanation
    'id_block': 100,  # validate_wave: batch N owns PTCB-(N-1)01 to PTCB-N00, so batches never wait on each other
}
GENERAL_ID = re.compile(r'^([A-Z])-(\d{3})$')


def exam_for_file(path):
    """Exam prefix for an incoming file, from its name."""
    name = os.path.basename(path)
    head = name.split('_', 1)[0].upper()
    if head in EXAMS and '_' in name:
        return head
    if head == 'WAVE':
        return DEFAULT_EXAM
    raise ValueError(f'Unknown question file prefix: {name}')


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


# ---------------------------------------------------------------------------
# Flashcard decks (issue #450, master plan #218). Card files are kept apart
# from question files: an incoming name starting with "FC_" is a card file
# and is handled by scripts/cards.py, never by the question pipeline.
#   General deck batch N:  FC_LH_N.csv, FC_PC_N.csv, FC_SEC_N.csv
#   State deck wave N:     FC_LH_Wave_N_<ST-ST>.csv, FC_PC_Wave_N_<ST-ST>.csv
#   Real estate:           FC_RE_N.csv, FC_RE_Wave_N_<ST-ST>.csv (IDs FC-RE-001, FC-RE-TX-001)
#   Driver permit:         FC_DP_N.csv, FC_DP_Wave_N_<ST-ST>.csv (IDs FC-DP-001, FC-DP-CA-001)
#   CDL:                   FC_CDL_N.csv (IDs FC-CDL-001; Topic = one of the eight tests; no state deck)
#   NMLS SAFE MLO:         FC_MLO_N.csv (IDs FC-MLO-001; Topic = one of the five outline areas; no state deck)
#   PTCB PTCE:             FC_PTCB_N.csv (IDs FC-PTCB-001; Topic = one of the four PTCE domains; no state deck)
#   NCLEX-RN / NCLEX-PN:   FC_RN_N.csv / FC_PN_N.csv (IDs FC-RN-001 / FC-PN-001; Topic = a client need; no state deck)
# Every future exam ships with its flashcards at launch: a new insurance
# exam adds a CARD_DECKS entry in its setup PR; a new securities exam adds
# its tag to SEC_CARD_EXAMS (cards share one securities bank).
CARD_PREFIX = 'FC'
CARD_GENERAL_HEADERS = ['ID', 'Line', 'Topic', 'Term', 'Definition', 'Also Known As',
                        'Related', 'Source', 'Source URL', 'Source Type']
CARD_SEC_HEADERS = ['ID', 'Exams', 'Term', 'Definition', 'Also Known As',
                    'Related', 'Source', 'Source URL', 'Source Type']
CARD_STATE_HEADERS = ['ID', 'State', 'Topic', 'Term', 'Definition', 'Also Known As',
                      'Source', 'Source URL', 'Source Type']
CARD_DECKS = {
    # Insurance decks: the general deck's Topic must be a Section of the same
    # Line in the exam's general question bank; the state deck's Topic must be
    # a Topic already used in the exam's state question bank.
    'LH': {'name': 'Life and Health', 'exam': 'LH', 'bank': 'LH_Cards.csv',
           'state_bank': 'LH_State_Cards.csv', 'id_prefix': 'FC',
           'lines': {'Life': 'L', 'Health': 'H'}},
    'PC': {'name': 'Property and Casualty', 'exam': 'PC', 'bank': 'PC_Cards.csv',
           'state_bank': 'PC_State_Cards.csv', 'id_prefix': 'FC',
           'lines': {'Property': 'P', 'Casualty': 'C'}},
    'RE': {'name': 'Real Estate', 'exam': 'RE', 'bank': 'RE_Cards.csv',
           'state_bank': 'RE_State_Cards.csv', 'id_prefix': 'FC',
           'lines': {'Real Estate': 'RE'}},
    'DP': {'name': 'Drivers Permit', 'exam': 'DP', 'bank': 'DP_Cards.csv',
           'state_bank': 'DP_State_Cards.csv', 'id_prefix': 'FC',
           'lines': {'Drivers Permit': 'DP'},
           # Optional sign image on the card front (#1226): the bank headers end with Image, Image Alt.
           # Card files may leave both columns off (no images in that file).
           'images': True},
    'CDL': {'name': 'CDL', 'exam': 'CDL', 'bank': 'CDL_Cards.csv',
            'state_bank': None, 'id_prefix': 'FC',
            'lines': {'CDL': 'CDL'},
            'images': True},  # optional Image / Image Alt, as for the driver permit
    'MLO': {'name': 'NMLS SAFE MLO', 'exam': 'MLO', 'bank': 'MLO_Cards.csv',
            'state_bank': None, 'id_prefix': 'FC',
            'lines': {'NMLS': 'MLO'}},
    'PTCB': {'name': 'PTCB PTCE', 'exam': 'PTCB', 'bank': 'PTCB_Cards.csv',
             'state_bank': None, 'id_prefix': 'FC',
             'lines': {'PTCB': 'PTCB'}},
    # NCLEX (#1599, setup #1563): one deck per exam, <prefix>_Cards.csv as for every registry exam. The item bank
    # is JSON, so a card's Topic must be one of that exam's client needs (ngn_items.CLIENT_NEEDS), not a CSV Section.
    # A card that applies to both exams goes in both files (FC_RN_N.csv and FC_PN_N.csv).
    'RN': {'name': 'NCLEX-RN', 'exam': 'RN', 'bank': 'RN_Cards.csv',
           'state_bank': None, 'id_prefix': 'FC', 'ngn': True,
           'lines': {'NCLEX-RN': 'RN'}},
    'PN': {'name': 'NCLEX-PN', 'exam': 'PN', 'bank': 'PN_Cards.csv',
           'state_bank': None, 'id_prefix': 'FC', 'ngn': True,
           'lines': {'NCLEX-PN': 'PN'}},
    # One shared securities term bank. Each row's Exams cell lists the exams
    # it applies to with that exam's outline section, e.g. "S6=F3; SIE=2".
    'SEC': {'name': 'Securities', 'exam': None, 'bank': 'SEC_Cards.csv',
            'state_bank': None},
}
# Securities exam tags allowed in Exams. Sections are checked only for exams
# whose question bank defines them in EXAMS (Series 6, SIE, Series 7, Series 24, Series 57, Series 9 and Series 10 today); the others
# accept any non-empty section until their setup PR lists the outline.
SEC_CARD_EXAMS = {'SIE': 'SIE', 'S6': 'S6', 'S7': 'S7', 'S63': 'S63', 'S65': 'S65', 'S66': 'S66', 'S24': 'S24', 'S57': 'S57', 'S9': 'S9', 'S10': 'S10'}


def card_sections(exam):
    """NASAA shares a question bank, but each exam has its own card sections."""
    return NASAA_SECTIONS.get(exam) or EXAMS.get(exam, {}).get('sections')


def is_card_file(path):
    """Whether an incoming file is a flashcard file (FC_...)."""
    return os.path.basename(path).upper().startswith(CARD_PREFIX + '_')


def card_bank_paths(deck, kind):
    """(question-bank path, site/data path) for a deck's 'general' or 'state' cards."""
    fname = CARD_DECKS[deck]['bank' if kind == 'general' else 'state_bank']
    return os.path.join(QB, fname), os.path.join(DATA, fname)


def all_card_banks():
    """Yield (deck, kind, question-bank path) for every card bank."""
    for deck, cfg in CARD_DECKS.items():
        for kind, key in (('general', 'bank'), ('state', 'state_bank')):
            if cfg.get(key):
                yield deck, kind, card_bank_paths(deck, kind)[0]
