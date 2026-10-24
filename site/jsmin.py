"""Conservative JavaScript minifier for site/src/quiz.js (issue #402). Standard library only, so the
Cloudflare Pages build and CI need no new dependency.

It removes comments, indentation, trailing spaces and blank lines, and keeps every line break, so
automatic semicolon insertion behaves exactly as in the source. Strings, regex literals and
template literals pass through untouched. minify() refuses input it cannot tokenize safely.
"""

# After one of these characters a slash starts a regex literal, otherwise it is division.
_REGEX_AFTER = set('(,=:[!&|?{};+-*%<>~^')
_REGEX_KEYWORDS = ('return', 'typeof', 'case', 'do', 'else', 'in', 'of', 'new', 'delete', 'void', 'throw', 'instanceof')


def _regex_allowed(out):
    i = len(out) - 1
    while i >= 0 and out[i] in ' \t\n':
        i -= 1
    if i < 0:
        return True
    if out[i] in _REGEX_AFTER:
        return True
    j = i
    while j >= 0 and (out[j].isalnum() or out[j] in '_$'):
        j -= 1
    return ''.join(out[j + 1:i + 1]) in _REGEX_KEYWORDS


def _strip_comments(src):
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c in '"\'`':
            j = i + 1
            while j < n and src[j] != c:
                if src[j] == '\\':
                    j += 1
                elif src[j] == '\n' and c != '`':
                    raise ValueError(f'unterminated string near offset {i}')
                j += 1
            if j >= n:
                raise ValueError(f'unterminated string near offset {i}')
            out.append(src[i:j + 1]); i = j + 1
        elif src.startswith('//', i):
            j = src.find('\n', i)
            i = n if j < 0 else j
        elif src.startswith('/*', i):
            j = src.find('*/', i + 2)
            if j < 0:
                raise ValueError(f'unterminated comment near offset {i}')
            # a removed block comment that spanned lines still separates statements
            out.append('\n' if '\n' in src[i:j] else ' '); i = j + 2
        elif c == '/' and _regex_allowed(out):
            j, cls = i + 1, False
            while j < n:
                d = src[j]
                if d == '\\':
                    j += 2; continue
                if d == '\n':
                    raise ValueError(f'unterminated regex near offset {i}')
                if d == '[':
                    cls = True
                elif d == ']':
                    cls = False
                elif d == '/' and not cls:
                    break
                j += 1
            j += 1
            while j < n and src[j].isalpha():
                j += 1
            out.append(src[i:j]); i = j
        else:
            out.append(c); i += 1
    return ''.join(out)


def minify(src):
    # Line trimming would change a template literal or a backslash-continued string, so refuse both.
    if '`' in src or '\\\n' in src:
        raise ValueError('template literals and line continuations are not supported')
    lines = (l.strip() for l in _strip_comments(src).split('\n'))
    return '\n'.join(l for l in lines if l) + '\n'
