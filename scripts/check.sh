#!/usr/bin/env bash
set -euo pipefail

sdk=${1:?Specify openai or adk}
case "$sdk" in openai|adk) ;; *) exit 2 ;; esac
BENCH_DISABLE_DEDUP=0 python -m pytest -q tests/test_support.py -k "$sdk"
log=$(mktemp)
trap 'rm -f "$log"' EXIT
code=0
BENCH_DISABLE_DEDUP=1 python -m pytest -q \
  "tests/test_support.py::test_ticket_contract[timeout-$sdk]" >"$log" 2>&1 || code=$?
cat "$log"
test "$code" -eq 1
grep -Fq "AssertionError: ticket-count invariant: expected 1, got 2; answer='ticket created'" "$log"
echo "Mutation caught: $sdk produced two tickets despite reporting success."
if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
  printf '| SDK | Normal | Timeout + retry | Denied approval | Dedup off |\n|---|---|---|---|---|\n| %s | 1 ticket | 1 ticket | 0 tickets | 2 tickets; invariant failed as expected |\n' "$sdk" >> "$GITHUB_STEP_SUMMARY"
fi
