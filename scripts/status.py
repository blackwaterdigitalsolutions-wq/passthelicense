#!/usr/bin/env python3
"""One-command repo status for scheduled runs (saves a dozen API calls).

    python3 scripts/status.py                 # last 24 hours
    python3 scripts/status.py --hours 72      # e.g. Monday, to cover the weekend
    python3 scripts/status.py --build         # also run the site build and print its summary
    python3 scripts/status.py --guard         # wave pre-check: exit 1 when 2+ content PRs are open

Prints, in plain text:
  - open pull requests: number, title, branch, days open, check result, who it waits on
  - flashcard counts per deck
  - open issues grouped by owner label, with priority / blocked / review / source-check flags
  - pull requests merged and issues closed in the window
  - failed GitHub Actions runs in the window
  - (with --build) the site build summary; site/dist is deleted afterwards

Uses `gh api` (REST only; GraphQL is blocked). Read-only: it changes nothing
on GitHub.
"""
import argparse
import csv
import glob
import datetime as dt
import json
import os
import shutil
import subprocess
import sys

import banks
from validate_wave import longest_correct_count, standout_count

REPO = "blackwaterdigitalsolutions-wq/passthelicense"
OWNERS = [("for-claude", "Claude"), ("claude", "Claude"), ("for-codex", "Codex"),
          ("for-muse", "Muse"), ("muse", "Muse"),
          ("for-trevor", "Trevor")]
FLAGS = ["priority-1-high", "priority-3-low", "blocked", "review", "source-check",
         "created-by-trevor", "wave", "master-plan"]
CONTENT_PREFIXES = ("wave-", "pc-", "sie-", "s7-", "s6-", "nasaa-", "re-", "dp-", "cdl-", "mlo-", "ptcb-", "nclex-", "fc-")


def api(path):
    try:
        out = subprocess.run(["gh", "api", f"repos/{REPO}/{path}"], capture_output=True, text=True)
    except FileNotFoundError:
        sys.exit("gh command not found. Please install the GitHub CLI ('gh') to query GitHub API status.")
    if out.returncode:
        sys.exit(f"gh api {path} failed: {out.stderr.strip()}")
    return json.loads(out.stdout)


def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def checks(sha):
    runs = api(f"commits/{sha}/check-runs?per_page=100").get("check_runs", [])
    if not runs:
        return "no checks"
    if any(r["status"] != "completed" for r in runs):
        return "running"
    bad = [r["name"] for r in runs if r["conclusion"] not in ("success", "skipped", "neutral")]
    return "FAILED: " + ", ".join(bad) if bad else "green"


# No cap on open content PRs (Trevor, 2026-11-30). --guard still reports the
# count for older run prompts but always exits 0.
CONTENT_LIMIT = None


def content_pr_numbers(prs):
    return [p["number"] for p in prs if p["head"]["ref"].startswith(CONTENT_PREFIXES)]


def over_limit(count, limit=CONTENT_LIMIT):
    return limit is not None and count >= limit


def waits_on(pr):
    # Rule of thumb from WORKFLOW.md: Muse reviews/merges Claude and Codex PRs;
    # Trevor merges Muse's PRs (Muse never merges its own).
    head = pr["head"]["ref"]
    if head.startswith("muse") or "[muse]" in pr["title"].lower():
        return "Trevor"
    return "Muse"


def answer_length_report():
    """Print the single-longest correct-answer rate for each canonical bank."""
    print("\nANSWER LENGTHS (single-longest correct choice)")
    for prefix, kind, path in banks.all_banks():
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        longest, total = longest_correct_count(rows)
        right, stand = standout_count(rows)
        share = 100 * longest / total if total else 0
        print(f"  {prefix} {kind}: {longest}/{total} ({share:.1f}%)"
              + (" -- above 35%" if longest * 100 > 35 * total else
                 " -- above 30%" if longest * 100 > 30 * total else "")
              + (f"; standout choice is right {right}/{stand} ({100 * right / stand:.0f}%)" if stand else "")
              + (" -- above 40%" if right * 100 > 40 * stand else ""))


def card_report():
    """Flashcard counts per deck (issue #450); offline."""
    print("\nFLASHCARDS")
    for deck, kind, path in banks.all_card_banks():
        try:
            with open(path, newline="", encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
        except FileNotFoundError:
            rows = []
        label = f"{banks.CARD_DECKS[deck]['name']} {kind}"
        if kind == "state":
            per = {}
            for r in rows:
                per[r["State"]] = per.get(r["State"], 0) + 1
            spread = f", {len(per)} states, {min(per.values())}-{max(per.values())} per state" if per else ""
            print(f"  {label}: {len(rows)} cards{spread}")
        elif deck == "SEC":
            tags = {}
            for r in rows:
                for part in r.get("Exams", "").split(";"):
                    t = part.split("=")[0].strip()
                    if t:
                        tags[t] = tags.get(t, 0) + 1
            print(f"  {label}: {len(rows)} cards" + (" (" + ", ".join(f"{t} {n}" for t, n in sorted(tags.items())) + ")" if tags else ""))
        else:
            print(f"  {label}: {len(rows)} cards")


STALE_FACTS_DAYS = 183  # about 6 months (issue #295)


def stale_facts(today=None, days=STALE_FACTS_DAYS):
    """State fact entries whose `verified` date is older than `days`, or missing."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    today = today or dt.date.today()
    total, stale = 0, []
    for path in sorted(glob.glob(os.path.join(root, "site", "data", "state_facts*.json"))):
        name = os.path.basename(path)[len("state_facts"):-len(".json")].lstrip("_-") or "life-health"
        with open(path, encoding="utf-8") as fh:
            states = json.load(fh)["states"]
        for code, st in states.items():
            total += 1
            try:
                age = (today - dt.date.fromisoformat(st["verified"])).days
            except (KeyError, TypeError, ValueError):
                stale.append((name, code, "no date"))
                continue
            if age > days:
                stale.append((name, code, f"{st['verified']} ({age}d old)"))
    return total, stale


def stale_facts_report(**kw):
    total, stale = stale_facts(**kw)
    print(f"\nSTALE STATE FACTS (older than {STALE_FACTS_DAYS // 30} months, {total} entries checked)")
    if not stale:
        print("  none")
    for name, code, why in stale:
        print(f"  STALE {name} {code}: {why}")
    return stale


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=float, default=24)
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--stale-facts", action="store_true",
                    help="print only the stale state facts section (offline); exit 1 if any are stale")
    ap.add_argument("--guard", action="store_true",
                    help="report open content PRs; always exits 0 (no PR cap since 2026-11-30)")
    a = ap.parse_args()
    if a.stale_facts:
        sys.exit(1 if stale_facts_report() else 0)
    now = dt.datetime.now(dt.timezone.utc)
    since = now - dt.timedelta(hours=a.hours)

    prs = api("pulls?state=open&per_page=100")
    if a.guard:
        nums = content_pr_numbers(prs)
        if over_limit(len(nums)):
            print(f"STOP: {len(nums)} content PRs open (limit {CONTENT_LIMIT}): "
                  + ", ".join(f"#{n}" for n in nums))
            print("Do not open another content PR. Log the skip and end the run.")
            sys.exit(1)
        print(f"OK: {len(nums)} content PR(s) open (no cap).")
        sys.exit(0)
    print(f"OPEN PULL REQUESTS ({len(prs)})")
    content = 0
    for p in prs:
        age = (now - ts(p["created_at"])).days
        if p["head"]["ref"].startswith(CONTENT_PREFIXES):
            content += 1
        print(f"  #{p['number']} {p['title']} [{p['head']['ref']}] {age}d, "
              f"checks {checks(p['head']['sha'])}, waits on {waits_on(p)}"
              + (" (draft)" if p.get("draft") else ""))
    print(f"  content PRs open: {content} (no cap)"
          + (" -- LIMIT REACHED: do not open another content PR" if over_limit(content) else ""))
    answer_length_report()
    card_report()
    stale_facts_report()

    issues = [i for i in api("issues?state=open&per_page=100") if "pull_request" not in i]
    print(f"\nOPEN ISSUES ({len(issues)})")
    groups = {}
    for i in issues:
        names = [l["name"] for l in i["labels"]]
        owner = next((o for lab, o in OWNERS if lab in names), "NO OWNER")
        flags = [f for f in FLAGS if f in names]
        groups.setdefault(owner, []).append(
            f"  #{i['number']} {i['title']}" + (f"  [{', '.join(flags)}]" if flags else ""))
    for owner in ["NO OWNER", "Trevor", "Claude", "Codex", "Muse"]:
        if owner in groups:
            print(f" {owner}:")
            print("\n".join(groups[owner]))

    print(f"\nLAST {a.hours:g} HOURS")
    closed = api(f"pulls?state=closed&sort=updated&direction=desc&per_page=50")
    merged = [p for p in closed if p.get("merged_at") and ts(p["merged_at"]) >= since]
    print("  merged PRs: " + (", ".join(f"#{p['number']} {p['title']}" for p in merged) or "none"))
    ci = api(f"issues?state=closed&since={since.isoformat()}&per_page=100")
    ci = [i for i in ci if "pull_request" not in i and i.get("closed_at") and ts(i["closed_at"]) >= since]
    print("  closed issues: " + (", ".join(f"#{i['number']} {i['title']}" for i in ci) or "none"))
    runs = api("actions/runs?per_page=50").get("workflow_runs", [])
    failed = [r for r in runs if r["conclusion"] == "failure" and ts(r["created_at"]) >= since]
    print("  failed Actions: " + (", ".join(f"{r['name']} ({r['head_branch']}) {r['html_url']}"
                                           for r in failed) or "none"))

    if a.build:
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        site = os.path.join(root, "site")
        out = subprocess.run([sys.executable, "build.py"], cwd=site, capture_output=True, text=True)
        print("\nBUILD")
        print("\n".join("  " + l for l in out.stdout.strip().splitlines()[-6:]))
        if out.returncode:
            print("  BUILD FAILED:\n" + out.stderr[-1500:])
        shutil.rmtree(os.path.join(site, "dist"), ignore_errors=True)


if __name__ == "__main__":
    main()
