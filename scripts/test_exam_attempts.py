"""Issue #1836: the weekly report's SQL and maths, the quiz's opt-outs, and the build switch with its policy text."""
import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import exam_attempts as ea

with sqlite3.connect(":memory:") as db:
    db.row_factory = sqlite3.Row
    db.executescript((ROOT / "db/schema.sql").read_text())
    ins = "INSERT INTO exam_attempts (day, exam, mode, kind, questions, answered, correct) VALUES (?, ?, ?, ?, ?, ?, ?)"
    for row in [("2026-12-28", "sie", "exam", "test", 75, 70, 35), ("2027-01-03", "sie", "practice", "topic", 10, 10, 5),
                ("2027-01-04", "sie", "practice", "topic", 10, 10, 10), ("2026-12-27", "cdl-tank", "exam", "test", 20, 20, 20)]:
        db.execute(ins, row)
    for item, p, m in [("RN-0001", 1, 1), ("RN-0002", 1, 3)]:
        db.execute("INSERT INTO item_responses (day, attempt_id, exam, mode, item_id, points, max_points) VALUES (?, ?, ?, ?, ?, ?, ?)",
                   ("2026-12-30", "a" * 32, "RN", "quiz", item, p, m))
    rows = [dict(r) for r in db.execute(ea.SQL, ["2026-12-28"])]
weeks = {str(k): {x: v for x, v in e.items()} for k, e in ea.weekly(rows).items()}
assert weeks == {"2026-12-28": {"sie": [2, 80, 40, 80], "nclex-rn": [1, 2, 2, 4]}, "2027-01-04": {"sie": [1, 10, 10, 10]}}, weeks
assert "Week of 2026-12-28: 3 tests, 82 questions answered" in ea.report(rows) and "50% right" in ea.report(rows)
assert ea.report([]) == "No finished tests logged in this window."

# The quiz's sender, run as written.
quiz = (ROOT / "site/src/quiz.js").read_text()
block = quiz[quiz.index("/* attempt-log:start"):quiz.index("/* attempt-log:end */")]
js = block + r"""
const assert=require('assert');
const row={exam:'sie',mode:'exam',kind:'test',n:75,answered:70,correct:35};
function sent(w,r){const calls=[];sendAttempt(Object.assign({PTL_ATTEMPTS:1,navigator:{},fetch:(u,o)=>{calls.push([u,o]);return Promise.reject(new Error('offline'));}},w),r||row);return calls;}
let c=sent({});assert.equal(c.length,1);assert.equal(c[0][0],'/api/responses');assert.deepEqual(JSON.parse(c[0][1].body),row);assert.equal(c[0][1].credentials,'omit');
for(const w of [{PTL_ATTEMPTS:undefined},{navigator:{webdriver:true}},{navigator:{globalPrivacyControl:true}},{navigator:{doNotTrack:'1'}},{doNotTrack:'1'},
  {ptlConsentRegion:true},{ptlConsentRegion:true,ptlAnalyticsConsent:false},{fetch:undefined}])assert.equal(sent(w).length,0,JSON.stringify(w));
assert.equal(sent({ptlConsentRegion:true,ptlAnalyticsConsent:true}).length,1);
assert.equal(sent({},{...row,answered:0}).length,0,'a test with nothing answered is not an attempt');
assert.equal(sent({},{...row,exam:''}).length,0);
sendAttempt({PTL_ATTEMPTS:1,navigator:{},fetch(){throw new Error('blocked');}},row);
assert.deepEqual([attemptKind('built','',''),attemptKind('built','F1','TX'),attemptKind('built','','TX'),attemptKind('retry','F1','TX'),attemptKind('drill'),attemptKind('saved')],['test','topic','state','review','review','review']);
"""
subprocess.run(["node", "-e", js], check=True)

# The policy text and the switch: off says nothing about counts; on, the page flag and the policy come together.
build = (ROOT / "site/build.py").read_text()
src = build[build.index("def privacy_answer_text(since):"):build.index("_RESPONSE_DATES = ")] + \
    build[build.index("def with_attempts_text(t, since):"):build.index("if ATTEMPTS_SINCE:\n")]
ns = {}
exec(src, ns)
base = ns["privacy_answer_text"]("2026-12-15")
assert ns["with_attempts_text"](base, "") == base
on = ns["with_attempts_text"](base, "2026-12-28")
assert on["ANSWERS_SECTION"].index("Anonymous practice test counts") < on["ANSWERS_SECTION"].index("Anonymous NCLEX answer data")
assert "Global Privacy Control" in on["ANSWERS_SECTION"].split("NCLEX answer data</h3>")[0]
dist = ROOT / "site/dist/privacy.html"
since = re.search(r"os\.environ\.get\('PTL_ATTEMPTS_SINCE', '([^']*)'\)", build).group(1)
since = os.environ.get("PTL_ATTEMPTS_SINCE", since)
if dist.exists():
    text = dist.read_text()
    assert ("Anonymous practice test counts" in text) == ("window.PTL_ATTEMPTS=1" in text) == bool(since), "policy and page flag must match"
    assert "{" not in re.sub(r"<(script|style)[\s\S]*?</\1>", "", text), "unfilled placeholder in the policy"
print("exam attempts report, sender and switch checks passed")
