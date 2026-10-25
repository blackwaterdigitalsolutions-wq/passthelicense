#!/usr/bin/env python3
"""Check generated pages for broken local links, assets, and visible copy errors."""

import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urljoin, urlsplit


SITE_HOST = 'passthelicense.com'
COPY_ERRORS = re.compile(r'\b(?:1\s+(?:questions|topics)|undefined)\b', re.I)
CSS_URL = re.compile(r'url\(\s*[\'\"]?([^\)\'\"]+)[\'\"]?\s*\)', re.I)
SKIP_TEXT = {'script', 'style', 'template', 'svg'}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.references = []
        self.anchors = set()
        self.errors = []
        self.suppressed = []
        self.list_item_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'li':
            self.list_item_depth += 1
        if attrs.get('id'):
            self.anchors.add(attrs['id'])
        if tag == 'a' and attrs.get('name'):
            self.anchors.add(attrs['name'])
        for attr in ('href', 'src', 'poster'):
            if attrs.get(attr):
                self.references.append((attrs[attr], self.getpos()[0]))
        if attrs.get('srcset'):
            for candidate in attrs['srcset'].split(','):
                url = candidate.strip().split()
                if url:
                    self.references.append((url[0], self.getpos()[0]))
        if tag in SKIP_TEXT:
            self.suppressed.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in SKIP_TEXT:
            self.suppressed.pop()
        if tag == 'li':
            self.list_item_depth -= 1

    def handle_endtag(self, tag):
        if self.suppressed and tag == self.suppressed[-1]:
            self.suppressed.pop()
        if tag == 'li' and self.list_item_depth:
            self.list_item_depth -= 1

    def handle_data(self, data):
        if not self.suppressed:
            for match in COPY_ERRORS.finditer(data):
                self.errors.append((self.getpos()[0], match.group()))
            # A bare Python placeholder is suspect; ordinary sentences such as
            # "None are taken from an exam" are valid visible copy.
            if data.strip() == 'None' and not self.list_item_depth:
                self.errors.append((self.getpos()[0], 'None'))


def target_path(dist, source, raw):
    """Return a local file and fragment, or None for an external/special URL."""
    raw = raw.strip()
    if not raw or raw.startswith(('data:', 'mailto:', 'tel:', 'javascript:')):
        return None
    parsed = urlsplit(urljoin('https://' + SITE_HOST + '/' + source, raw))
    if parsed.scheme not in ('http', 'https') or parsed.hostname != SITE_HOST:
        return None
    path = unquote(parsed.path).lstrip('/')
    candidate = (dist / path).resolve()
    if not candidate.is_relative_to(dist):
        return (None, parsed.fragment, 'path escapes dist')
    # Cloudflare Pages maps /topics to topics.html, even when dist/topics/
    # also holds individual topic pages. Prefer that route over a directory.
    if not candidate.suffix and candidate.with_suffix('.html').is_file():
        candidate = candidate.with_suffix('.html')
    elif candidate.is_dir():
        candidate /= 'index.html'
    return (candidate, unquote(parsed.fragment), '')


def check(dist):
    dist = dist.resolve()
    if not dist.is_dir() or not list(dist.rglob('*.html')):
        return ['No built HTML pages found in ' + str(dist)]
    pages = {}
    for html_file in sorted(dist.rglob('*.html')):
        page = Page()
        page.feed(html_file.read_text(encoding='utf-8'))
        page.close()
        pages[html_file.resolve()] = page
    problems = []

    def inspect(source, raw, line):
        target = target_path(dist, source, raw)
        if target is None:
            return
        path, fragment, error = target
        where = f'{source}:{line}'
        if error:
            problems.append(f'{where}: {raw!r}: {error}')
        elif not path.is_file():
            problems.append(f'{where}: missing {raw!r} ({path.relative_to(dist)})')
        elif fragment and '=' not in fragment and path in pages and fragment not in pages[path].anchors:  # #key=value is page state, not an anchor (flashcards: #card=ID)
            problems.append(f'{where}: missing anchor #{fragment} in {path.relative_to(dist)}')

    for path, page in pages.items():
        source = path.relative_to(dist).as_posix()
        for raw, line in page.references:
            inspect(source, raw, line)
        for line, value in page.errors:
            problems.append(f'{source}:{line}: suspicious visible text {value!r}')

    # Fonts and images referenced by stylesheets also need to exist in dist.
    for css_file in sorted(dist.rglob('*.css')):
        source = css_file.relative_to(dist).as_posix()
        for number, line in enumerate(css_file.read_text(encoding='utf-8').splitlines(), 1):
            for match in CSS_URL.finditer(line):
                inspect(source, match.group(1), number)
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dist', nargs='?', type=Path, default=Path('site/dist'))
    args = parser.parse_args()
    problems = check(args.dist)
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        print(f'Found {len(problems)} broken links/assets or copy errors.', file=sys.stderr)
        return 1
    print('Internal links, assets, and visible copy checked successfully.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
