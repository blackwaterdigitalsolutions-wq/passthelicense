"""
Per-page sitemap lastmod dates, taken from git history (issue #280).

A page's lastmod is the newest commit date among the inputs that page is
built from: its question rows in the bank CSVs, its state's block in the
state facts JSON, and the templates (build.py, templates/, content/, src/). Unchanged pages keep the
same date from one build to the next.

Dates come from `git blame`, so a row counts as changed only when a commit
touched its own lines. If git history is not usable (no git, not a repo, or a
shallow clone, where every line would blame to the clone's single commit), the
helper reports ok = False and build.py leaves lastmod out of the sitemap
rather than publish a wrong date. Google accepts a sitemap with no lastmod.
"""
import csv, datetime, glob, os, re, subprocess


def _git(root, *args):
    r = subprocess.run(['git', '-C', root, *args], capture_output=True, text=True, encoding='utf-8')
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or 'git failed')
    return r.stdout


def _day(ts):
    return datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc).date()


def _blame_times(root, path):
    """Commit time (unix seconds) for every line of path, in line order."""
    out = _git(root, 'blame', '--line-porcelain', '--', path)
    return [int(l.split()[1]) for l in out.splitlines() if l.startswith('committer-time ')]


class LastMod:
    def __init__(self, site_dir, data_dir):
        self.ok = False
        self.reason = ''
        self._q, self._facts = {}, {}
        self._template = None
        try:
            if _git(site_dir, 'rev-parse', '--is-shallow-repository').strip() != 'false':
                self.reason = 'shallow clone'
                return
            self.root = _git(site_dir, 'rev-parse', '--show-toplevel').strip()
            rel = lambda p: os.path.relpath(p, self.root)
            for path in sorted(glob.glob(os.path.join(data_dir, '*.csv'))):
                self._load_rows(path, rel(path))
            for path in sorted(glob.glob(os.path.join(data_dir, 'state_facts*.json'))):
                self._load_facts(path, rel(path))
            tpl = [rel(os.path.join(site_dir, n)) for n in ('build.py', 'src', 'templates', 'content', 'state_applicability.py', 'lastmod.py')]
            # `git log` times for tracked template files; a dirty working tree counts as today.
            ts = _git(self.root, 'log', '-1', '--format=%ct', '--', *tpl).strip()
            dirty = _git(self.root, 'status', '--porcelain', '--', *tpl).strip()
            self._template = datetime.date.today() if dirty else (_day(ts) if ts else None)
            self.ok = self._template is not None
            if not self.ok: self.reason = 'no history for templates'
        except (RuntimeError, OSError, ValueError) as ex:
            self.ok, self.reason = False, str(ex) or 'git unavailable'

    def _load_rows(self, path, relpath):
        times = _blame_times(self.root, relpath)
        with open(path, encoding='utf-8-sig', newline='') as fh:
            rd = csv.reader(fh)
            header = next(rd, None)
            if not header or 'ID' not in header: return
            i, prev = header.index('ID'), rd.line_num
            for row in rd:
                start, prev = prev + 1, rd.line_num
                if len(row) > i and row[i].strip():
                    span = times[start - 1:prev]
                    if span: self._q[row[i].strip()] = max(span)

    def _load_facts(self, path, relpath):
        """One date per state block (lines from `    "XX": {` up to the next state)."""
        times = _blame_times(self.root, relpath)
        lines = open(path, encoding='utf-8').read().split('\n')
        starts = [(n, m.group(1)) for n, l in enumerate(lines) for m in [re.match(r'^    "([A-Z]{2})": \{', l)] if m]
        slug = os.path.basename(path)[len('state_facts'):-len('.json')].lstrip('_-') or 'life-health'
        for k, (n, code) in enumerate(starts):
            end = starts[k + 1][0] if k + 1 < len(starts) else len(times)
            span = times[n:end]
            if span: self._facts[(slug, code)] = max(span)

    # -- queries; each returns a date, or None when the input is unknown --
    def template(self): return self._template

    def newest(self, question_ids=(), facts=(), template=True):
        ts = [self._q[i] for i in question_ids if i in self._q]
        ts += [self._facts[k] for k in facts if k in self._facts]
        d = _day(max(ts)) if ts else None
        if template and self._template and (d is None or self._template > d): d = self._template
        return d

    def all_inputs(self):
        return self.newest(self._q.keys(), self._facts.keys())
