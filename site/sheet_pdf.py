"""Downloadable cheat sheet PDFs (issue #1750): what a sheet PDF is made from.

scripts/sheet_pdf.py prints each public cheat sheet and topic sheet from the built site to
site/src/sheet-pdfs/<slug>.pdf, and writes <slug>.pdf.src with source_hash() of the sheet it printed.
build.py copies a PDF to /assets/sheets/<slug>.pdf and adds the Download button only while that hash
still matches the sheet it is building, so a changed sheet never offers an old PDF. The Cloudflare build
has no browser, which is why the PDFs are made ahead of time and committed (like the guide PDFs).
"""
import hashlib, re

_ARTICLE = re.compile(r'<article class="cs"[^>]*>.*?</article>', re.S)


def article(html):
    """The printable sheet: its <article class="cs"> element, exactly as built. None when absent."""
    m = _ARTICLE.search(html)
    return m.group(0) if m else None


_VER = re.compile(r'\?v=[0-9a-f]+')


def source_hash(html):
    """Hash of the sheet's content. Asset version tags (?v=..., added by page()) are left out, so a new logo
    file does not make every PDF look out of date; the sheet's words are what the PDF must match."""
    a = article(html)
    return hashlib.sha256(_VER.sub('', a).encode('utf-8')).hexdigest() if a else ''
