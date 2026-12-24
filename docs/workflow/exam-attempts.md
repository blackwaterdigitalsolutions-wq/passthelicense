# Practice test counts (issue #1836)

How many practice tests people finish, per exam. NCLEX keeps its own item-level data (`nclex-responses.md`), unchanged.

## What is collected

When a visitor finishes a test on any exam that uses `site/src/quiz.js`, the page posts one request to `/api/responses`:

```
{"exam": "sie", "mode": "practice" | "exam", "kind": "test" | "topic" | "state" | "review", "n": 75, "answered": 70, "correct": 52}
```

- `exam` is the page's `data-exam` (`life-health`, `series-7`, `drivers-permit-ca`, `cdl-tank`...).
- `kind`: `state` is a state insurance page, `topic` a topic or section page, `review` a missed, saved or weak-topic set,
  `test` everything else.
- Stored in D1 table `exam_attempts` with the day. No attempt number, question IDs, IP address or time, so rows cannot be linked.

Not counted: tests that are never finished, tests with nothing answered, automated browsers, and the same opt-outs as the
NCLEX data (Global Privacy Control, Do Not Track, no analytics consent where the consent rules apply). So it is a floor.

## Turning it on (Trevor approves the policy text; Muse does the clicks)

1. Apply `db/migrations/2026-12-24-exam-attempts.sql` to the production D1 (`passthelicense-site`).
2. `RESPONSES_ENABLED` stays `1` (already set for NCLEX).
3. Merge the PR that sets `ATTEMPTS_SINCE` in `site/build.py` to the go-live day. That build turns on the sending and adds
   "Anonymous practice test counts" to the Privacy Policy together.

To stop these counts only: empty the date. To stop everything, NCLEX included: `RESPONSES_ENABLED=0`.

## Reading it

`CLOUDFLARE_API_TOKEN=... python3 scripts/exam_attempts.py --weeks 4` prints tests, questions answered and the share right per
exam per week, NCLEX included. In the D1 console:

```
SELECT exam, COUNT(*) AS tests, SUM(answered) AS answered FROM exam_attempts
WHERE day >= date('now','-7 days') GROUP BY exam ORDER BY tests DESC;
```
