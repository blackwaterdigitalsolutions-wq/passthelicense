#!/usr/bin/env bash
# Run browser test scripts a few at a time (issue #876). GitHub's private-repo runners have
# 2 CPUs, so the default is 2 at once. Each script's output is printed as one block when it
# ends (a collapsible group in Actions), and every failure is listed at the end.
#   scripts/run_browser_tests.sh scripts/test_a_browser.cjs scripts/test_b_browser.cjs ...
#   PTL_TEST_JOBS=1 scripts/run_browser_tests.sh ...   (one at a time, as before)
set -uo pipefail
[ "$#" -gt 0 ] || { echo "usage: $0 test.cjs ..." >&2; exit 2; }
export PTL_RUN_LOGS; PTL_RUN_LOGS=$(mktemp -d)
run_one() {
  local t=$1 name start status
  name=$(basename "$t"); start=$SECONDS
  if node "$t" >"$PTL_RUN_LOGS/$name.log" 2>&1; then status=ok; else status=FAILED; touch "$PTL_RUN_LOGS/$name.failed"; fi
  # One writer at a time so blocks from parallel scripts do not interleave.
  flock "$PTL_RUN_LOGS/.print" bash -c 'echo "::group::$1 ($2, $3s)"; cat "$4"; echo "::endgroup::"' _ \
    "$t" "$status" "$((SECONDS - start))" "$PTL_RUN_LOGS/$name.log"
}
export -f run_one
printf '%s\n' "$@" | xargs -P "${PTL_TEST_JOBS:-2}" -I{} bash -c 'run_one "$1"' _ {}
failed=()
for t in "$@"; do [ -e "$PTL_RUN_LOGS/$(basename "$t").failed" ] && failed+=("$t"); done
if [ "${#failed[@]}" -gt 0 ]; then
  for t in "${failed[@]}"; do echo "::error::$t failed"; done
  echo "Failed scripts: ${failed[*]}"
  exit 1
fi
echo "All $# browser scripts passed."
