# NCLEX answer data (issue #1607, step 1 of the adaptive exam)

Anonymous answer data so items can be calibrated before the adaptive (CAT) exam is built.

## What is collected

When a visitor finishes an NCLEX practice exam, topic quiz or case study set, `site/src/ngn-sim.js`
posts one request to `/api/responses` (`functions/api/responses.js`):

```
{"attempt": "<32 random hex, made fresh for this attempt>", "exam": "RN" | "PN",
 "mode": "sim85" | "sim150" | "quiz" | "cases", "items": [{"id": "RN-0201", "p": 1, "m": 1}, ...]}
```

Stored in D1 table `item_responses`: day (no time), attempt_id, exam, mode, item_id, points, max_points.
No IP address, IP hash, name, email or chosen answers. The daily-salted IP hash goes only into `hits` for the
rate limit (30 attempts per hour), the same as the feedback form, and is cleared after a day.

Not sent when Global Privacy Control or Do Not Track is on, or, where the consent rules may apply
(`ptlConsentRegion`), until `consent.js` reports analytics consent (`ptlAnalyticsConsent`).

## Turning it on (Trevor approves; Muse does the clicks)

Three switches, all off today:

1. Apply `db/migrations/2026-12-15-item-responses.sql` to the production D1 (`passthelicense-site`).
   Until then the endpoint answers 503 `db_not_ready`.
2. Set the Pages environment variable `RESPONSES_ENABLED` to `1` (production). Any other value: 503
   `collection_off`, nothing read or written.
3. Add `"collect_responses": "YYYY-MM-DD"` (the go-live day) to the `nclex-rn` and `nclex-pn` entries in
   `site/content/fields.json`. That day the build adds `data-ngn-collect="1"` to the exam page and the
   "Anonymous NCLEX answer data" text to the Privacy Policy, dated that day. Without the date the policy keeps
   saying quiz answers are not sent, and the page sends nothing.

Do 1 and 2 first, then merge 3, so the policy and the sending go live together.
To stop: remove the dates (page stops sending) or set `RESPONSES_ENABLED` to `0` (server refuses).

## Reading it

`CLOUDFLARE_API_TOKEN=... python3 scripts/nclex_responses.py` prints attempts, answers and how many items have
reached 200 answers. `--out calib.json` adds a first-pass Rasch difficulty (logits, full credit = right) for
items past the bar. Read-only.

## Next steps (later PRs)

- Partial-credit calibration that follows the NGN scoring rules.
- The adaptive exam itself: 95 percent confidence rule, maximum length and run-out-of-time rules
  (docs/nclex-research.md), once enough items are calibrated.
