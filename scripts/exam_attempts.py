#!/usr/bin/env python3
"""Practice tests finished per exam per week (issue #1836).

    CLOUDFLARE_API_TOKEN=... python3 scripts/exam_attempts.py [--weeks 4]
    python3 scripts/exam_attempts.py --rows rows.json     # offline, from a saved export of the query below

Joins exam_attempts (every exam but NCLEX) with item_responses (NCLEX, one attempt per attempt_id) and prints, for
each week starting Monday (UTC), tests finished, questions answered and the share right. Read-only; needs D1 Read.
NCLEX answers can be worth several points, so its share right is points earned out of points possible.
Counts are a floor: visitors who opt out (Global Privacy Control, Do Not Track, no analytics consent in Europe) and
tests that were never finished are not in them.
"""
import argparse
import collections
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SQL = """SELECT day, exam, kind, COUNT(*) AS tests, SUM(answered) AS answered, SUM(correct) AS got, SUM(answered) AS possible
FROM exam_attempts WHERE day >= ?1 GROUP BY day, exam, kind
UNION ALL
SELECT day, 'nclex-' || lower(exam), mode, COUNT(DISTINCT attempt_id), COUNT(*), SUM(points), SUM(max_points)
FROM item_responses WHERE day >= ?1 GROUP BY day, exam, mode"""


def monday(day):
    d = dt.date.fromisoformat(day)
    return d - dt.timedelta(days=d.weekday())


def weekly(rows):
    """{week: {exam: [tests, answered, got, possible]}}"""
    out = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0, 0]))
    for r in rows:
        cell = out[monday(r["day"])][r["exam"]]
        for i, k in enumerate(("tests", "answered", "got", "possible")):
            cell[i] += r[k] or 0
    return out


def report(rows):
    lines = []
    for week, exams in sorted(weekly(rows).items(), reverse=True):
        lines.append(f"Week of {week}: {sum(v[0] for v in exams.values())} tests, {sum(v[1] for v in exams.values())} questions answered")
        for exam, (tests, answered, got, possible) in sorted(exams.items(), key=lambda kv: (-kv[1][0], kv[0])):
            lines.append(f"  {exam:<28}{tests:>6} tests {answered:>8} answered {round(100 * got / possible) if possible else 0:>4}% right")
    return "\n".join(lines) or "No finished tests logged in this window."


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--weeks", type=int, default=4, help="this week and the ones before it")
    ap.add_argument("--rows", help="JSON list of query rows instead of querying D1")
    args = ap.parse_args(argv)
    if args.rows:
        with open(args.rows) as fh:
            rows = json.load(fh)
    else:
        import d1_report
        token = os.environ.get("CLOUDFLARE_API_TOKEN")
        if not token:
            sys.exit("Set CLOUDFLARE_API_TOKEN (D1 Read), or pass --rows with a saved export.")
        today = dt.datetime.now(dt.timezone.utc).date()
        since = monday(today.isoformat()) - dt.timedelta(weeks=max(1, args.weeks) - 1)
        rows = d1_report.query(token, *d1_report.discover(token), SQL, [since.isoformat()])
    print(report(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
