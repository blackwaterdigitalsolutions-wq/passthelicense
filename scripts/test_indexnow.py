#!/usr/bin/env python3
"""Offline fixtures for scripts/indexnow.py (#1742): no network, fake site and fake HTTP."""
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import indexnow  # noqa: E402

SITE = 'https://passthelicense.com'


def make_dist(root, pages):
    """pages: {sitemap path: html}. Writes the files and a sitemap the way build.py does."""
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset>\n'
    for path, html in pages.items():
        f = 'index.html' if path == '' else (path + 'index.html' if path.endswith('/') else path + '.html')
        os.makedirs(os.path.dirname(os.path.join(root, f)) or root, exist_ok=True)
        open(os.path.join(root, f), 'w').write(html)
        sm += f'  <url><loc>{SITE}/{path}</loc></url>\n'
    open(os.path.join(root, 'sitemap.xml'), 'w').write(sm + '</urlset>\n')


class FakeResp:
    def __init__(self, status):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Recorder:
    def __init__(self, status=202):
        self.status, self.bodies = status, []

    def __call__(self, req, timeout=None):
        self.bodies.append(json.loads(req.data))
        if self.status >= 400:
            raise urllib.error.HTTPError(req.full_url, self.status, 'err', {}, io.BytesIO())
        return FakeResp(self.status)


class IndexNowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.dist = os.path.join(self.tmp, 'dist')
        make_dist(self.dist, {'': '<a href="/assets/site.css?v=aaa111">home</a>', 'exams': 'exams',
                              'guides/': 'guides hub', 'series-7-practice-test': 's7'})

    def test_page_file_maps_every_sitemap_shape(self):
        self.assertTrue(indexnow.page_file(self.dist, SITE + '/').endswith('dist/index.html'))
        self.assertTrue(indexnow.page_file(self.dist, SITE + '/guides/').endswith('dist/guides/index.html'))
        self.assertTrue(indexnow.page_file(self.dist, SITE + '/exams').endswith('dist/exams.html'))

    def test_first_run_sends_everything_then_only_changes(self):
        first = indexnow.page_hashes(self.dist)
        self.assertEqual(len(indexnow.changed(first, {})), 4)
        open(os.path.join(self.dist, 'exams.html'), 'w').write('exams, new copy')
        second = indexnow.page_hashes(self.dist)
        self.assertEqual(indexnow.changed(second, first), [SITE + '/exams'])

    def test_asset_version_alone_is_not_a_change(self):
        first = indexnow.page_hashes(self.dist)
        open(os.path.join(self.dist, 'index.html'), 'w').write('<a href="/assets/site.css?v=bbb222">home</a>')
        self.assertEqual(indexnow.changed(indexnow.page_hashes(self.dist), first), [])

    def test_new_page_is_sent(self):
        first = indexnow.page_hashes(self.dist)
        make_dist(self.dist, {'': '<a href="/assets/site.css?v=aaa111">home</a>', 'exams': 'exams',
                              'guides/': 'guides hub', 'series-7-practice-test': 's7', 'series-9-practice-test': 's9'})
        self.assertEqual(indexnow.changed(indexnow.page_hashes(self.dist), first), [SITE + '/series-9-practice-test'])

    def test_submit_payload_and_success(self):
        rec = Recorder(202)
        self.assertTrue(indexnow.submit([SITE + '/', SITE + '/exams'], 'k' * 32, opener=rec))
        body = rec.bodies[0]
        self.assertEqual(body['host'], 'passthelicense.com')
        self.assertEqual(body['keyLocation'], f'https://passthelicense.com/{"k" * 32}.txt')
        self.assertEqual(body['urlList'], [SITE + '/', SITE + '/exams'])

    def test_submit_batches_over_the_limit(self):
        rec = Recorder(200)
        urls = [f'{SITE}/p{i}' for i in range(indexnow.BATCH + 5)]
        self.assertTrue(indexnow.submit(urls, 'k' * 32, opener=rec))
        self.assertEqual([len(b['urlList']) for b in rec.bodies], [indexnow.BATCH, 5])

    def test_rejected_submission_fails(self):
        self.assertFalse(indexnow.submit([SITE + '/'], 'k' * 32, opener=Recorder(403)))

    def test_manifest_written_only_after_success(self):
        manifest = os.path.join(self.tmp, 'm', 'manifest.json')
        real = indexnow.submit
        try:
            indexnow.submit = lambda urls, key: False
            self.assertEqual(indexnow.main(['--dist', self.dist, '--manifest', manifest]), 1)
            self.assertFalse(os.path.exists(manifest))
            indexnow.submit = lambda urls, key: True
            self.assertEqual(indexnow.main(['--dist', self.dist, '--manifest', manifest]), 0)
            self.assertEqual(len(json.load(open(manifest))), 4)
        finally:
            indexnow.submit = real

    def test_key_matches_build(self):
        key = indexnow.site_key()
        self.assertRegex(key, r'^[0-9a-f]{32}$')


if __name__ == '__main__':
    unittest.main()
