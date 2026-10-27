"""Flashcard decks for the study tool, glossary and quiz links (issues #218, #466).

Reads the card banks in site/data/ (format and rules: docs/workflow/flashcards.md):
  LH_Cards.csv / PC_Cards.csv   general decks for the insurance exams
  SEC_Cards.csv                 one shared securities bank; each row says which exams it is for
Rows whose Source Type starts with "Secondary" are held back, like hidden questions.
State decks (LH_State_Cards.csv, PC_State_Cards.csv) are read by load_state (issue #471).

A card is a dict: id, term, definition, line, topic, aka (list), related (list), src, url.
A deck's topics are ordered the way the page lists them; each card carries its topic key.
"""
import csv
import json
import os
import re


def slug(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')


def _rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline='', encoding='utf-8-sig') as fh:
        return [{k: (v or '').strip() for k, v in raw.items()} for raw in csv.DictReader(fh)]


def _split(cell):
    return [part.strip() for part in cell.split(';') if part.strip()]


def _card(row, line, topic):
    if not row.get('Term') or not row.get('Definition') or not topic:
        raise ValueError(f'Card {row.get("ID")} needs a term, a definition and a topic')
    return {'id': row['ID'], 'term': row['Term'], 'definition': row['Definition'], 'line': line, 'topic': topic,
            'aka': _split(row.get('Also Known As', '')), 'related': _split(row.get('Related', '')),
            'src': row.get('Source', ''), 'url': row.get('Source URL', '')}


def _check_ids(cards, where):
    ids = [c['id'] for c in cards]
    if len(set(ids)) != len(ids):
        raise ValueError(f'Duplicate card IDs in {where}')
    terms = [c['term'].lower() for c in cards]
    if len(set(terms)) != len(terms):
        raise ValueError(f'Duplicate card terms in {where}')


def load_general(data_dir, bank, lines):
    """Insurance general deck: every visible row of one bank, Line must be one of the exam's lines."""
    cards = []
    for row in _rows(os.path.join(data_dir, bank)):
        if row.get('Source Type', '').startswith('Secondary'):
            continue
        if row.get('Line') not in lines:
            raise ValueError(f'Card {row.get("ID")} in {bank} has Line "{row.get("Line")}"')
        cards.append(_card(row, row['Line'], row.get('Topic', '')))
    _check_ids(cards, bank)
    return cards


def load_state(data_dir, bank):
    """State decks: {state code: {'cards': [...], 'topics': [{'key', 'name', 'count'}]}}. Topics follow the
    order they first appear in the bank. Visible rows only (Secondary rows are held back)."""
    out = {}
    for row in _rows(os.path.join(data_dir, bank)):
        if row.get('Source Type', '').startswith('Secondary'):
            continue
        code = row.get('State', '')
        if not re.fullmatch(r'[A-Z]{2}', code):
            raise ValueError(f'Card {row.get("ID")} in {bank} has State "{code}"')
        out.setdefault(code, []).append(_card(row, code, row.get('Topic', '')))
    result = {}
    for code, cards in out.items():
        _check_ids(cards, f'{bank} {code}')
        order = []
        for c in cards:
            if c['topic'] not in order:
                order.append(c['topic'])
        for c in cards:
            c['tkey'] = slug(c['topic'])
        result[code] = {'cards': cards, 'topics': [
            {'key': slug(t), 'name': t, 'line': '', 'count': sum(c['topic'] == t for c in cards)} for t in order]}
    return result


def state_payload(deck_slug, code, deck):
    """assets/q-fc-<deck>-<ST>.js: one state's cards for the study tool (topic index k is local to the file)."""
    idx = {t['key']: i for i, t in enumerate(deck['topics'])}
    data = {'topics': [{'k': t['key'], 'n': t['name']} for t in deck['topics']],
            'cards': [{'i': c['id'], 't': c['term'], 'd': c['definition'], 'k': idx[c['tkey']],
                       **({'a': '; '.join(c['aka'])} if c['aka'] else {})} for c in deck['cards']]}
    return ('window.FCS=window.FCS||{};window.FCS[' + json.dumps(deck_slug + '-' + code) + ']=' +
            json.dumps(data, ensure_ascii=True, separators=(',', ':')) + ';\n')


def exam_sections(cell):
    """'S6=F3; SIE=2' -> {'S6': 'F3', 'SIE': '2'}."""
    out = {}
    for part in _split(cell):
        tag, _, sec = part.partition('=')
        out[tag.strip()] = sec.strip()
    return out


def load_securities(data_dir, bank, tag, functions):
    """One exam's slice of the shared securities bank. Topic is the exam's outline section;
    `functions` (section key -> {'name': ...}) names and limits the sections for that exam."""
    cards = []
    for row in _rows(os.path.join(data_dir, bank)):
        if row.get('Source Type', '').startswith('Secondary'):
            continue
        sec = exam_sections(row.get('Exams', '')).get(tag)
        if sec is None:
            continue
        if sec not in functions:
            raise ValueError(f'Card {row.get("ID")} in {bank} has {tag} section "{sec}"')
        cards.append(_card(row, tag, sec))
    _check_ids(cards, bank)
    return cards


def load_securities_all(data_dir, bank):
    """Every visible card of the shared securities bank, with card['exams'] = {exam tag: outline section}.
    Used by the securities glossary, which shows all exams on one page (issue #467)."""
    cards = []
    for row in _rows(os.path.join(data_dir, bank)):
        if row.get('Source Type', '').startswith('Secondary'):
            continue
        exams = exam_sections(row.get('Exams', ''))
        if not exams or any(not sec for sec in exams.values()):
            raise ValueError(f'Card {row.get("ID")} in {bank} needs Exams like "S6=F3; SIE=1"')
        card = _card(row, 'SEC', '; '.join(f'{t}={sec}' for t, sec in exams.items()))
        card['exams'] = exams
        cards.append(card)
    _check_ids(cards, bank)
    return cards


def topics(cards, line_order=(), names=None):
    """Ordered topic list for a deck: [{'key', 'name', 'line', 'count'}]. Also sets card['tkey'].
    Insurance decks sort by line then topic name; securities decks follow `names` (section key -> label)."""
    groups = {}
    for c in cards:
        groups.setdefault((c['line'], c['topic']), []).append(c)
    if names:
        order = sorted(groups, key=lambda k: list(names).index(k[1]))
    else:
        order = sorted(groups, key=lambda k: (list(line_order).index(k[0]) if k[0] in line_order else 99, k[1]))
    out = []
    for line, topic in order:
        key = slug(topic) if names else slug(f'{line}-{topic}')
        for c in groups[(line, topic)]:
            c['tkey'] = key
        out.append({'key': key, 'name': names[topic] if names else topic, 'line': '' if names else line,
                    'count': len(groups[(line, topic)])})
    return out


def payload(deck_slug, cards, topic_list):
    """The data file the study tool loads: assets/q-fc-<deck>.js (under the existing /assets/q-* rate limit)."""
    idx = {t['key']: i for i, t in enumerate(topic_list)}
    data = {'topics': [{'k': t['key'], 'n': t['name'], 'g': t['line']} for t in topic_list],
            'cards': [{'i': c['id'], 't': c['term'], 'd': c['definition'], 'k': idx[c['tkey']],
                       **({'a': '; '.join(c['aka'])} if c['aka'] else {})} for c in cards]}
    return ('window.FC=window.FC||{};window.FC[' + json.dumps(deck_slug) + ']=' +
            json.dumps(data, ensure_ascii=True, separators=(',', ':')) + ';\n')
