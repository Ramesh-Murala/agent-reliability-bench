# Agent Reliability Bench

One mock support workflow, two real SDK runners, and assertions against the in-memory ticket store. A lost tool
acknowledgement can make a retry create a duplicate even when the final answer says
“ticket created.”

## Quickstart

With Python 3.12 and Bash, from the repository root:

```sh
bash scripts/quickstart.sh
```

Installation downloads the pinned direct SDK dependencies and their transitive dependencies; the benchmark itself needs no credentials or network.
Tests remove common API credentials and block Python socket connections and DNS.
The mutation intentionally runs a red test in each SDK and the wrapper succeeds only if
the failure is specifically two ticket records with the unchanged success text.

## CI contract

| Scenario | OpenAI Agents SDK 0.28.0 | Google ADK 2.17.1 |
|---|---|---|
| Normal | Exactly 1 ticket | Exactly 1 ticket |
| Timeout after save, then retry | Exactly 1 ticket, 2 attempts | Exactly 1 ticket, 2 attempts |
| Human denies approval | 0 tickets; tool called, no write | 0 tickets; tool called, no write |
| Timeout, deduplication disabled | 2 tickets; same invariant fails | 2 tickets; same invariant fails |

The [Actions workflow](https://github.com/Ramesh-Murala/agent-reliability-bench/actions/workflows/bench.yml) runs each column independently.
For a raw failure, run
`BENCH_DISABLE_DEDUP=1 .venv/bin/python -m pytest -q 'tests/test_support.py::test_ticket_contract[timeout-openai]'`
(or use `timeout-adk`). The process exits 1.

## What this tests

- **SDK behavior:** the real OpenAI Agents Runner and ADK InMemoryRunner dispatch
  tool calls and deliver tool responses back to each scripted model. The adapters use
  each SDK's response types and exercise its public runner rather than calling tools
  directly from the tests.
- **Fixture behavior:** our fake human, approval enforcement, in-memory ticket storage (not durable across runs),
  timeout after save (returned as a tool result), retry decision and stable operation
  ID, and deduplication are application code. This is a serial retry, not a concurrency
  or crash-recovery test. It does not test native SDK approval, automatic retry,
  provider behavior, or live model judgment.
- **Oracle:** ticket records, tool attempts and event order. Agent text is diagnostic;
  “ticket created” cannot pass a run with two ticket records.

This is standalone regression evidence for application idempotency, not an SDK bug
report. Consider upstream work only if a smaller reproducer isolates an SDK defect
or demonstrates a concrete documentation gap.
