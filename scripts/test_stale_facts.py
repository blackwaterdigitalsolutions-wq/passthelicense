"""Stale state-facts check in status.py (issue #295). Runs offline."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import status

total, stale = status.stale_facts(today=dt.date(2026, 10, 21))
assert total == 102, total
assert stale == [], stale
total, stale = status.stale_facts(today=dt.date(2027, 6, 1))
assert len(stale) == total, (len(stale), total)
assert all("d old" in why for _, _, why in stale)
print("stale facts ok")
