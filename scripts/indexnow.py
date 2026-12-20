#!/usr/bin/env python3
"""Tell IndexNow search engines (Bing, Yandex and others) which pages are new or changed (#1742).

Reads the built site (site/dist): every URL in sitemap.xml is mapped to its HTML file and hashed.
Cache-busting asset versions (?v=<hash>) are stripped first, so a CSS or JS change alone does not
count as every page changing. The hashes are compared with the manifest from the last successful
run; new and changed URLs are POSTed to https://api.indexnow.org/indexnow, which shares them with
every IndexNow engine. With no manifest (the first run) or --all, every sitemap URL is sent.
The manifest is written only after a 200 or 202 answer, so a failed run is retried next time.

The key comes from site/build.py (INDEXNOW_KEY); the build publishes it at /<key>.txt.

Usage:
  python3 scripts/indexnow.py --dist site/dist --manifest .indexnow/manifest.json
  python3 scripts/indexnow.py ... --all        # resubmit every sitemap URL
  python3 scripts/indexnow.py ... --dry-run    # list what would be sent; no network, no manifest
"""
import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENDPOINT = 'https://api.indexnow.org/indexnow'
BATCH = 10000  # IndexNow's limit per request
LOC = re.compile(r'<loc>([^<]+)</loc>')
ASSET_VERSION = re.compile(rb'\?v=[0-9a-f]+')


def site_key(build_py=os.path.join(ROOT, 'site', 'build.py')):
    m = re.search(r"^INDEXNOW_KEY = '([0-9a-f]{8,128})'$", open(build_py).read(), re.M)
    if not m:
        sys.exit('INDEXNOW_KEY not found in site/build.py')
    return m.group(1)


def page_file(dist, url):
    """Sitemap URL -> its file in dist (the reverse of build.py's sitemap_path)."""
    path = urlsplit(url).path.lstrip('/')
    if path == '':
        return os.path.join(dist, 'index.html')
    if path.endswith('/'):
        return os.path.join(dist, path, 'index.html')
    return os.path.join(dist, path + '.html')


def page_hashes(dist):
    # #1760: sitemap.xml is Google's core list; sitemap-all.xml has every published page, which Bing gets.
    name = 'sitemap-all.xml' if os.path.exists(os.path.join(dist, 'sitemap-all.xml')) else 'sitemap.xml'
    urls = LOC.findall(open(os.path.join(dist, name)).read())
    if not urls:
        sys.exit('sitemap.xml lists no URLs')
    out = {}
    for u in urls:
        f = page_file(dist, u)
        if not os.path.exists(f):
            sys.exit(f'sitemap URL {u} has no file {f}')
        out[u] = hashlib.sha256(ASSET_VERSION.sub(b'', open(f, 'rb').read())).hexdigest()
    return out


def changed(current, previous):
    return [u for u in current if previous.get(u) != current[u]]


def submit(urls, key, opener=urllib.request.urlopen):
    """POST in batches. Returns True when every batch got 200 or 202."""
    host = urlsplit(urls[0]).netloc
    ok = True
    for i in range(0, len(urls), BATCH):
        part = urls[i:i + BATCH]
        body = json.dumps({'host': host, 'key': key, 'keyLocation': f'https://{host}/{key}.txt',
                           'urlList': part}).encode()
        req = urllib.request.Request(ENDPOINT, data=body, method='POST',
                                     headers={'Content-Type': 'application/json; charset=utf-8'})
        try:
            with opener(req, timeout=60) as resp:
                status = resp.status
        except urllib.error.HTTPError as e:
            status = e.code
        except Exception as e:  # network trouble: report and retry on the next run
            print(f'IndexNow request failed: {e}')
            return False
        print(f'IndexNow: {len(part)} URLs -> HTTP {status}')
        if status not in (200, 202):
            # 400 bad request, 403 key not valid (key file not found or wrong), 422 URLs not on host,
            # 429 too many requests (https://www.indexnow.org/documentation)
            ok = False
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dist', default=os.path.join(ROOT, 'site', 'dist'))
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--all', action='store_true', help='submit every sitemap URL')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(argv)
    current = page_hashes(a.dist)
    previous = {}
    if os.path.exists(a.manifest) and not a.all:
        previous = json.load(open(a.manifest))
    urls = changed(current, previous)
    print(f'{len(current)} sitemap URLs; {len(urls)} new or changed'
          f'{" (first run or --all: sending all)" if not previous else ""}')
    for u in urls[:20]:
        print('  ' + u)
    if len(urls) > 20:
        print(f'  ... and {len(urls) - 20} more')
    if a.dry_run or not urls:
        return 0
    if not submit(urls, site_key()):
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(a.manifest)), exist_ok=True)
    json.dump(current, open(a.manifest, 'w'), indent=0, sort_keys=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
