# Bolt's Journal

## 2026-11-04 - Static Site Build Non-ASCII and Duplicate ID Checks
**Learning:** In the static site build (`site/build.py`), verifying that all rendered HTML files contain plain ASCII was previously done using `any(ord(ch) > 127 for ch in c)` across ~190 large documents. This created over 15 million function calls and generator overhead (~3.4s in cProfile cumulative time). Python's built-in `str.isascii()` executes at the C level and is orders of magnitude faster (~90 microseconds vs 370ms in benchmark). Furthermore, duplicate question ID validation was calling `ids.count(i)` for every ID in a list of >2,700 items, executing quadratic O(N^2) list scans instead of O(N) using `collections.Counter`.
**Action:** When performing ASCII content assertions or frequency counts in build and data validation pipelines, always prefer `str.isascii()` before character analysis and use `collections.Counter` for duplicate detection.
