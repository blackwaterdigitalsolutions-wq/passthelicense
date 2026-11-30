"""Content versions for /assets (issue #967).

Every file under site/dist/assets gets a short content hash, and every reference to it in the built
site becomes /assets/<name>?v=<hash>. The file names do not change (tests, the service worker and the
Cloudflare /assets/q-* rate limit all key on them); only the URL changes when the file's content does.
That lets _headers cache /assets/* for a year as immutable.

Files the browser builds a name for at run time (q-state-<CODE>.js, q-<exam>.js, q-fc-<deck>-<ST>.js,
q-resume-index.js) are looked up in window.PTL_V, a map of every q-*.js version that is written into the
top of quiz.js and flashcards.js.

Not versioned, so they keep normal caching: social share images (og/, og-image.png) and the guide PDFs
(guides/), which other sites and people link to by their plain URL.

Order matters because some assets point at others: images and fonts first, then site.css (which names
the fonts), then the q- data files, then the other scripts (quiz.js and flashcards.js carry the q- map),
and the pages last. The build fails if any page or script still names a versioned asset without ?v=.
"""
import hashlib
import json
import os
import re

UNVERSIONED = ('og/', 'og-image.png', 'guides/')
RUNTIME_LOADERS = ('quiz.js', 'flashcards.js')  # build q- file names in the browser; they get the map
MAP_MARK = '/*PTL_ASSET_VERSIONS*/'
TEXT_EXT = ('.html', '.css', '.js', '.json', '.webmanifest')
# assets/<name> with an optional /, ./ or ../ prefix, not already versioned. The name must end at a
# quote, bracket, space or similar, so assets/q-state- (a prefix built on in JS) never matches.
REF = re.compile(r'((?:\.\./)+|\./|/)?assets/([A-Za-z0-9_./-]+?\.(?:js|css|woff2|svg|webp|png|jpe?g|gif|ico))'
                 r'(?![\w./?-])')


def _hash(data):
    return hashlib.sha256(data).hexdigest()[:10]


def _rel(dist, path):
    return os.path.relpath(path, os.path.join(dist, 'assets')).replace(os.sep, '/')


def _rewrite(text, ver):
    return REF.sub(lambda m: m.group(0) + '?v=' + ver[m.group(2)] if m.group(2) in ver else m.group(0), text)


def version_assets(dist):
    """Version every asset and rewrite every reference. Returns {name: version}."""
    assets = os.path.join(dist, 'assets')
    names = []
    for root, _dirs, files in os.walk(assets):
        for f in files:
            n = _rel(dist, os.path.join(root, f))
            if not n.startswith(UNVERSIONED) and n != 'og-image.png':
                names.append(n)
    names.sort()
    ver = {}

    def read(n):
        with open(os.path.join(assets, n), encoding='utf-8') as fh:
            return fh.read()

    def write(n, text):
        with open(os.path.join(assets, n), 'w', encoding='utf-8') as fh:
            fh.write(text)

    # 1. Images and fonts: nothing inside them points at other assets.
    for n in names:
        if not n.endswith(('.css', '.js')):
            with open(os.path.join(assets, n), 'rb') as fh:
                ver[n] = _hash(fh.read())
    # 2. Stylesheets name the fonts.
    for n in names:
        if n.endswith('.css'):
            text = _rewrite(read(n), ver)
            write(n, text)
            ver[n] = _hash(text.encode('utf-8'))
    # 3. Question and card data: plain data, never rewritten (question text is left exactly as built).
    qfiles = [n for n in names if n.endswith('.js') and n.startswith('q-')]
    for n in qfiles:
        with open(os.path.join(assets, n), 'rb') as fh:
            ver[n] = _hash(fh.read())
    qmap = json.dumps({n: ver[n] for n in qfiles}, separators=(',', ':'), sort_keys=True)
    # 4. Other scripts: literal asset paths (logos) get versions; the runtime loaders get the q- map.
    for n in names:
        if n.endswith('.js') and not n.startswith('q-'):
            text = _rewrite(read(n), ver)
            if n in RUNTIME_LOADERS:
                text = ('window.PTL_V=window.PTL_V||{};(function(m){for(var k in m)window.PTL_V[k]=m[k];})('
                        + qmap + ');' + MAP_MARK + '\n' + text)
            write(n, text)
            ver[n] = _hash(text.encode('utf-8'))
    # 5. Pages and other site files outside /assets.
    for root, _dirs, files in os.walk(dist):
        if os.path.abspath(root).startswith(os.path.abspath(assets)):
            continue
        for f in files:
            if f.endswith(TEXT_EXT):
                p = os.path.join(root, f)
                with open(p, encoding='utf-8') as fh:
                    text = fh.read()
                new = _rewrite(text, ver)
                if new != text:
                    with open(p, 'w', encoding='utf-8') as fh:
                        fh.write(new)
    missed = unversioned_refs(dist, ver)
    if missed:
        raise SystemExit('asset_version: references without ?v= (would be cached for a year): '
                         + ', '.join(missed[:20]))
    return ver


def unversioned_refs(dist, ver):
    """Every 'file: assets/name' where a versioned asset is named without its ?v=."""
    out = []
    assets = os.path.abspath(os.path.join(dist, 'assets'))
    for root, _dirs, files in os.walk(dist):
        for f in files:
            p = os.path.join(root, f)
            if not f.endswith(TEXT_EXT) or (os.path.abspath(root).startswith(assets) and f.startswith('q-')):
                continue
            with open(p, encoding='utf-8') as fh:
                text = fh.read()
            for m in REF.finditer(text):
                if m.group(2) in ver:
                    out.append(os.path.relpath(p, dist) + ': assets/' + m.group(2))
    return out
