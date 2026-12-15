"""Checks for scripts/nclex_responses.py (issue #1607): the readiness summary and the Rasch fit recover
item difficulties from simulated answers."""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nclex_responses as nr

rng = random.Random(7)
true_b = {f"RN-{k:04d}": (k - 10.5) / 5 for k in range(1, 21)}  # -1.9 .. 1.9 logits
rows = []
for a in range(400):
    theta = rng.gauss(0, 1)
    att = f"{a:032x}"
    for i, b in true_b.items():
        if rng.random() < 0.8:
            right = rng.random() < 1 / (1 + math.exp(-(theta - b)))
            rows.append({"attempt_id": att, "exam": "RN", "mode": "quiz", "item_id": i,
                         "points": 1 if right else 0, "max_points": 1})
rows.append({"attempt_id": "f" * 32, "exam": "PN", "mode": "quiz", "item_id": "PN-0001", "points": 2, "max_points": 3})

s = nr.summary(rows, "RN", 200)
assert s["attempts"] == 400 and s["items"] == 20 and s["ready"] == 20, s
assert nr.summary(rows, "PN", 200)["ready"] == 0
fit = nr.rasch(rows, "RN", 200)
assert len(fit) == 20, len(fit)
mean_true = sum(true_b.values()) / len(true_b)
errs = [abs(fit[i]["b"] - (true_b[i] - mean_true)) for i in true_b]
assert max(errs) < 0.3, max(errs)  # JML (bias-corrected) with ~320 answers per item lands close to the truth
xs = [true_b[i] for i in true_b]; ys = [fit[i]["b"] for i in true_b]
mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
r = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
assert r > 0.98, r  # difficulty order recovered
assert nr.rasch(rows, "RN", 1000) == {}, "nothing under the bar is calibrated"
print("nclex_responses summary and Rasch checks passed")
