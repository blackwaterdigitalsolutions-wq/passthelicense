#!/usr/bin/env python3
"""Weekly D1 report: site feedback and subscribers (issue #282).

    CLOUDFLARE_API_TOKEN=... python3 scripts/d1_report.py [--days 7]

Queries the Cloudflare D1 database bound as DB to the Pages project (the
one functions/api/feedback.js and functions/api/subscribe.js write to)
through the D1 REST API and prints a plain-text section for the weekly
ops report:

  - new feedback rows (created_at, rating, page, score, note); a note
    that names a question ID is flagged TRIAGE FOR CLAUDE
  - count of new subscribers in the window, plus total active
  - rate-limit pressure: hourly buckets where one ip hash reached the
    per-hour cap (feedback 20, subscribe 5). The functions return the
    429 without storing it, so cap-reaching buckets are the visible
    proxy for slow_down spikes.

Empty sections print "none". The token needs D1 Read on the account
(plus Account Read if the account and database must be discovered).
Set CF_ACCOUNT_ID / CF_D1_DATABASE_ID to skip discovery.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request

API = "https://api.cloudflare.com/client/v4"
QUESTION_ID = re.compile(r"\bPC-[A-Z]{2}-\d{3}\b|\b[A-Z]{2}-\d{3}\b|\b[PLC]-\d{3}\b")
CAPS = {"feedback": 20, "subscribe": 5}


def api(path, token, payload=None):
    req = urllib.request.Request(
        API + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST" if payload is not None else "GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = json.loads(r.read())
    except urllib.error.HTTPError as e:
        sys.exit(f"Cloudflare API {path} failed: HTTP {e.code} {e.read().decode()[:300]}")
    if not body.get("success"):
        sys.exit(f"Cloudflare API {path} failed: {body.get('errors')}")
    return body["result"]


def discover(token):
    account = os.environ.get("CF_ACCOUNT_ID")
    if not account:
        accounts = api("/accounts", token)
        if len(accounts) != 1:
            sys.exit("Set CF_ACCOUNT_ID: token sees "
                     + ", ".join(f"{a['name']} ({a['id']})" for a in accounts))
        account = accounts[0]["id"]
    db = os.environ.get("CF_D1_DATABASE_ID")
    if not db:
        dbs = api(f"/accounts/{account}/d1/database", token)
        if len(dbs) != 1:
            sys.exit("Set CF_D1_DATABASE_ID: account has "
                     + ", ".join(f"{d['name']} ({d['uuid']})" for d in dbs))
        db = dbs[0]["uuid"]
    return account, db


def query(token, account, db, sql, params):
    out = api(f"/accounts/{account}/d1/database/{db}/query", token,
              {"sql": sql, "params": params})
    return out[0]["results"] if out else []


def format_report(feedback, new_subs, total_subs, cap_events, days, unsynced=None):
    lines = [f"SITE FEEDBACK AND SUBSCRIBERS (last {days} days)", "", "Feedback:"]
    if not feedback:
        lines.append("  none")
    for f in feedback:
        flag = "  [TRIAGE FOR CLAUDE: names a question]" if QUESTION_ID.search(f.get("note") or "") else ""
        score = f.get("score")
        lines.append(f"  {f['created_at']}  {f['rating']}  page {f.get('page') or '-'}"
                     f"  score {score if score is not None else '-'}")
        if f.get("note"):
            lines.append(f"    note: {f['note']}{flag}")
    lines += ["", f"New subscribers: {new_subs} (total active: {total_subs})"]
    if unsynced is not None:
        lines.append(f"Signups not yet in the newsletter provider: {unsynced}"
                     + ("  [RECOVER: see db/migrations/2026-10-22-subscriber-sync.sql]" if unsynced else ""))
    lines += ["", "Rate-limit cap hits:"]
    if not cap_events:
        lines.append("  none")
    for kind in sorted(cap_events):
        lines.append(f"  {kind}: {cap_events[kind]} hour bucket(s) at the {CAPS[kind]}/hour cap")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    a = ap.parse_args()
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not token:
        sys.exit("CLOUDFLARE_API_TOKEN is not set (needs a Cloudflare API token with D1 Read).")
    account, db = discover(token)
    now = dt.datetime.now(dt.timezone.utc)
    cutoff_iso = (now - dt.timedelta(days=a.days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    cutoff_epoch = int((now - dt.timedelta(days=a.days)).timestamp())

    feedback = query(token, account, db,
                     "SELECT created_at, page, rating, score, note FROM feedback "
                     "WHERE created_at >= ? ORDER BY created_at", [cutoff_iso])
    new_subs = query(token, account, db,
                     "SELECT COUNT(*) AS n FROM subscribers WHERE created_at >= ?",
                     [cutoff_iso])[0]["n"]
    total_subs = query(token, account, db,
                       "SELECT COUNT(*) AS n FROM subscribers WHERE status = 'active'",
                       [])[0]["n"]
    try:  # column exists only after db/migrations/2026-10-22-subscriber-sync.sql is applied
        unsynced = query(token, account, db,
                         "SELECT COUNT(*) AS n FROM subscribers WHERE status = 'active' AND sync_status != 'synced'",
                         [])[0]["n"]
    except SystemExit:
        unsynced = None
    cap_rows = query(token, account, db,
                     "SELECT kind, COUNT(*) AS buckets FROM ("
                     "  SELECT ip_hash, kind, at / 3600 AS hour_bucket, COUNT(*) AS n"
                     "  FROM hits WHERE at >= ? GROUP BY ip_hash, kind, hour_bucket"
                     "  HAVING (kind = 'feedback' AND n >= 20) OR (kind = 'subscribe' AND n >= 5)"
                     ") GROUP BY kind", [cutoff_epoch])
    cap_events = {r["kind"]: r["buckets"] for r in cap_rows}
    print(format_report(feedback, new_subs, total_subs, cap_events, a.days, unsynced))


if __name__ == "__main__":
    main()
