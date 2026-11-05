"""Sourced, non-state exam banks. Kept separate from insurance page generation."""
import csv
import os
import re
from nasaa import parse_exams


def load_bank(data_dir, definition):
    path = os.path.join(data_dir, definition['bank'])
    questions = []
    if not os.path.exists(path):
        return questions
    with open(path, newline='', encoding='utf-8-sig') as fh:
        for raw in csv.DictReader(fh):
            row = {k: (v or '').strip() for k, v in raw.items()}
            shared = definition.get('shared_bank', False)
            section = row.get('Section')
            if shared:
                if (row.get('Line') != 'NASAA' or section != 'Shared' or
                        not re.fullmatch(r'NASAA-\d{3}', row.get('ID', ''))):
                    raise ValueError(f'Invalid NASAA bank row: {row.get("ID")}')
                mapping = parse_exams(row.get('Exams', ''))
                section = mapping.get(definition['prefix'])
                if section is None:
                    continue
            if row.get('Source Type', '').startswith('Secondary'):
                continue
            if ((not shared and row.get('Line') != definition['line']) or
                    section not in definition['functions'] or
                    row.get('Answer') not in ('A', 'B', 'C', 'D') or
                    not row.get('Source') or not row.get('Source URL', '').startswith('https://') or
                    row.get('Source Type') not in ('Statute', 'Regulation', 'Official guidance')):
                raise ValueError(f'Invalid sourced question in {path}: {row.get("ID")}')
            questions.append({'id': row['ID'], 'q': row['Question'],
                              'c': [row['Choice ' + letter] for letter in 'ABCD'],
                              'a': 'ABCD'.index(row['Answer']), 'e': row['Explanation'],
                              'line': definition['line'], 'sec': section,
                              'src': row['Source'], 'url': row['Source URL']})
    if len({q['id'] for q in questions}) != len(questions):
        raise ValueError(f'Duplicate securities IDs in {path}')
    return questions
