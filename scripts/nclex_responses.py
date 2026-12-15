#!/usr/bin/env python3
"""NCLEX answer data report and item calibration (issue #1607).

    CLOUDFLARE_API_TOKEN=... python3 scripts/nclex_responses.py [--exam RN|PN] [--min 200] [--out calib.json]
    python3 scripts/nclex_responses.py --rows rows.json ...      # offline, from a saved export

Reads item_responses (written by functions/api/responses.js) from the D1 database through the same REST
path as scripts/d1_report.py, then prints, per exam:
  - attempts and answers collected, and how many items have reached --min answers (the calibration bar);
  - the items with the fewest answers, so we know where data is thin.
With --out it also fits a dichotomous Rasch model (an item counts as right only at full points) by joint
maximum likelihood over attempts, for items with at least --min answers, and writes
{item_id: {"n", "p_full", "b"}} where b is item difficulty in logits (mean 0 over the calibrated items).
This is a first pass for the adaptive exam; partial credit (the NGN scoring rules) comes later.
Read-only: it never writes to D1. The token needs D1 Read.
"""
import argparse
import collections
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def fetch_rows():
    import d1_report
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not token:
        sys.exit("Set CLOUDFLARE_API_TOKEN (D1 Read), or pass --rows with a saved export.")
    account, db = d1_report.discover(token)
    return d1_report.query(token, account, db,
                           "SELECT attempt_id, exam, mode, item_id, points, max_points FROM item_responses", [])


def summary(rows, exam, minimum):
    rows = [r for r in rows if r["exam"] == exam]
    per = collections.Counter(r["item_id"] for r in rows)
    attempts = {r["attempt_id"] for r in rows}
    ready = sorted(i for i, n in per.items() if n >= minimum)
    thin = sorted(per.items(), key=lambda kv: (kv[1], kv[0]))[:10]
    return {"exam": exam, "attempts": len(attempts), "answers": len(rows), "items": len(per),
            "ready": len(ready), "thin": thin}


def rasch(rows, exam, minimum, iters=200):
    """Joint ML Rasch fit on full-credit right/wrong. Returns {item: {n, p_full, b}}."""
    rows = [r for r in rows if r["exam"] == exam]
    per = collections.Counter(r["item_id"] for r in rows)
    keep = {i for i, n in per.items() if n >= minimum}
    data = [(r["attempt_id"], r["item_id"], 1 if r["points"] >= r["max_points"] else 0) for r in rows if r["item_id"] in keep]
    if not data:
        return {}
    by_item, by_person = collections.defaultdict(list), collections.defaultdict(list)
    for k, (a, i, x) in enumerate(data):
        by_item[i].append(k)
        by_person[a].append(k)
    # Persons and items with all-right or all-wrong records have no finite estimate; drop them, then refit.
    def extreme(ks): s = sum(data[k][2] for k in ks); return s == 0 or s == len(ks)
    persons = {a for a, ks in by_person.items() if not extreme(ks)}
    items = {i for i, ks in by_item.items() if not extreme(ks)}
    data = [d for d in data if d[0] in persons and d[1] in items]
    theta = {a: 0.0 for a in persons}
    b = {i: 0.0 for i in items}
    for _ in range(iters):
        delta = 0.0
        for group, est, sign, idx in ((by_item, b, -1, 1), (by_person, theta, 1, 0)):
            sums = collections.defaultdict(lambda: [0.0, 0.0, 0.0])  # observed, expected, information
            for a, i, x in data:
                p = 1.0 / (1.0 + math.exp(-(theta[a] - b[i])))
                key = (a, i)[idx]
                s = sums[key]
                s[0] += x; s[1] += p; s[2] += p * (1 - p)
            for key, (obs, exp, info) in sums.items():
                if info > 0:
                    step = max(-1.0, min(1.0, sign * (obs - exp) / info))
                    est[key] += step
                    delta = max(delta, abs(step))
        mean_b = sum(b.values()) / len(b)
        for i in b: b[i] -= mean_b
        for a in theta: theta[a] -= mean_b
        if delta < 1e-4:
            break
    # Usual JML bias correction (Wright): shrink by (L - 1) / L, L = items per attempt on average.
    load = len(data) / max(1, len(persons))
    shrink = (load - 1) / load if load > 1 else 1.0
    out = {}
    for i in sorted(b):
        xs = [x for (_, j, x) in data if j == i]
        out[i] = {"n": len(xs), "p_full": round(sum(xs) / len(xs), 3), "b": round(b[i] * shrink, 3)}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--exam", choices=["RN", "PN"], action="append")
    ap.add_argument("--min", type=int, default=200, help="answers an item needs before it is calibrated")
    ap.add_argument("--rows", help="JSON list of item_responses rows instead of querying D1")
    ap.add_argument("--out", help="write the Rasch item difficulties here as JSON")
    args = ap.parse_args(argv)
    rows = json.load(open(args.rows)) if args.rows else fetch_rows()
    calib = {}
    for exam in args.exam or ["RN", "PN"]:
        s = summary(rows, exam, args.min)
        print(f"NCLEX-{exam}: {s['attempts']} attempts, {s['answers']} answers on {s['items']} items; "
              f"{s['ready']} items have {args.min}+ answers")
        if s["thin"]:
            print("  fewest answers: " + ", ".join(f"{i} ({n})" for i, n in s["thin"]))
        if args.out:
            calib[exam] = rasch(rows, exam, args.min)
            print(f"  calibrated {len(calib[exam])} items")
    if args.out:
        with open(args.out, "w") as fh:
            json.dump(calib, fh, indent=1, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
