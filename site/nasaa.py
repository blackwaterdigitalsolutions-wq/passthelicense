"""Shared NASAA question/card section contract (setup #752).

Roman section keys refer to the current NASAA outlines, not FINRA functions.
A question's Exams cell maps each eligible exam to ONE independently reviewed
section, e.g. S63=III; S65=IV; S66=IV. The bank itself is registered only once.
"""
SECTIONS = {
    'S63': ('I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII'),
    'S65': ('I', 'II', 'III', 'IV'),
    'S66': ('I', 'II', 'III', 'IV'),
}


def parse_exams(cell):
    """Strict mapping; reject missing/duplicate exams, empty parts and bad sections."""
    result = {}
    for part in cell.split(';'):
        pair = [s.strip() for s in part.split('=')]
        if len(pair) != 2:
            raise ValueError('Exams needs exam=section pairs, e.g. S63=III; S65=IV; S66=IV')
        exam, section = pair
        if exam not in SECTIONS or section not in SECTIONS[exam]:
            raise ValueError(f'Invalid NASAA exam/section: {part}')
        if exam in result:
            raise ValueError(f'Duplicate exam in Exams: {exam}')
        result[exam] = section
    return result
