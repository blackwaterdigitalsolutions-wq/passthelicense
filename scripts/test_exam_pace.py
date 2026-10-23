"""Issue #240: sourced exam timing is attached only to matching license scopes."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'site'))
import build

def p(slug, code, scope):
    return build.PACE.get((slug, code, scope))

assert p('life-health', 'NY', 'combined') == 60
assert p('life-health', 'NY', 'Life') == 72
assert p('life-health', 'NY', 'Health') == 72
assert p('property-casualty', 'NY', 'combined') == 60
assert p('property-casualty', 'NY', 'Property') is None
assert p('life-health', 'WA', 'combined') == 78
assert p('life-health', 'WA', 'Life') == 90
assert p('property-casualty', 'MN', 'combined') == 98
assert p('property-casualty', 'MN', 'Property') == 85
assert p('property-casualty', 'NJ', 'combined') is None
assert p('property-casualty', 'NJ', 'Property') == 159
assert p('property-casualty', 'TX', 'combined') == 62
assert p('life-health', 'TX', 'combined') == 62
assert p('life-health', 'TN', 'Life') == 82
assert p('property-casualty', 'TN', 'Property') == 82
assert p('life-health', 'SD', 'Life') == 80 and p('life-health', 'SD', 'combined') == 62
assert p('life-health', 'WV', 'Life') == 80
assert p('property-casualty', 'WV', 'combined') == 84
assert p('life-health', 'WY', 'combined') == 60
assert p('life-health', 'AK', 'combined') is None  # section-only timing is not a whole-exam pace
assert build.exam_paces('130 scored questions plus 15 unscored pretest questions, in 150 minutes', ['Life', 'Health']) == {'combined': 62}
assert build.exam_format_pace('Each exam has a general section (50 scored + 5 pretest questions) and a state section (18 scored + 4 pretest questions), with 1 hour 45 minutes per exam') == 82
assert build.exam_paces('Combined: 100 questions, 120 minutes. Property only: 50 questions, 90 minutes.', ['Property', 'Casualty']) == {'combined': 72, 'Property': 108}
assert build.exam_paces('Property and casualty are separate exams, 2 hours each.', ['Property', 'Casualty']) == {}
print('Exam pace scope and ambiguity checks passed.')
