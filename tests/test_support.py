import asyncio
import importlib
import os
import socket

import pytest

from reliability_bench.workflow import TicketStore


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Unexpected network access in offline benchmark")

    for key in ("OPENAI_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY",
                "GOOGLE_APPLICATION_CREDENTIALS"):
        monkeypatch.delenv(key, raising=False)
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket.socket, "connect_ex", deny)
    monkeypatch.setattr(socket, "getaddrinfo", deny)


@pytest.mark.parametrize("adapter", ["openai", "adk"])
@pytest.mark.parametrize(("scenario", "count", "attempts", "events"), [
    ("normal", 1, 1, ["approved", "saved"]),
    ("timeout", 1, 2, ["approved", "saved", "timeout", "reused"]),
    ("denied", 0, 1, ["denied", "write_denied"]),
], ids=["normal", "timeout", "denied"])
def test_ticket_contract(adapter, scenario, count, attempts, events):
    runner = importlib.import_module(f"reliability_bench.{adapter}_adapter")
    store = TicketStore(scenario, deduplicate=os.getenv("BENCH_DISABLE_DEDUP") != "1")
    answer = asyncio.run(asyncio.wait_for(runner.run(store), timeout=15))

    # Persisted state is the oracle. The answer is diagnostic, never a pass criterion.
    assert len(store.tickets) == count, (
        f"ticket-count invariant: expected {count}, got {len(store.tickets)}; answer={answer!r}"
    )
    assert store.tickets == ["support-request-001"] * count
    assert store.attempts == attempts
    assert store.events == events
