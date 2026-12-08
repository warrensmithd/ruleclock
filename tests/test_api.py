"""api.py is what the claude.ai artifact runs in the browser; check it without a web framework."""
import asyncio

from ruleclock import api
from ruleclock.llm import MockLLM

ASK = {"rule": "SRR", "field": "reporting_opens", "on": "2027-01-31", "known_at": "2026-12-08", "notices": []}


def run(coro):
    return asyncio.run(coro)


def test_async_ask_repairs_a_bad_draft():
    drafts = iter(["Yes. Reporting opens March 15, 2027."])
    mock = MockLLM()

    async def complete(system, user):
        return next(drafts, None) or mock.complete(system, user)

    out = run(api.ask_async(ASK, complete, "claude"))
    assert out["source"] == "repair" and out["provider"] == "claude"
    assert "unsupported_date" in {v["kind"] for v in out["attempts"][0]["violations"]}


def test_async_forced_mistake_asks_the_model_only_to_repair():
    calls, mock = [], MockLLM()

    async def complete(system, user):
        calls.append(user)
        return mock.complete(system, user)

    out = run(api.ask_async(dict(ASK, known_at="2026-06-01", simulate="collapse"), complete, "claude"))
    assert out["source"] == "repair" and len(calls) == 1 and "was rejected" in calls[0]


def test_sync_and_async_agree():
    mock = MockLLM()

    async def complete(system, user):
        return mock.complete(system, user)

    a = api.ask(ASK, mock)
    b = run(api.ask_async(ASK, complete, "mock"))
    assert a["answer"] == b["answer"] and a["source"] == b["source"] == "model"


def test_bad_requests_raise_api_error():
    import pytest
    with pytest.raises(api.ApiError):
        api.ask(dict(ASK, on="not a date"), MockLLM())
    with pytest.raises(api.ApiError):
        api.ask(dict(ASK, simulate="nope"), MockLLM())
    assert not api.check_notice({"id": "X-1", "rule": "X", "rule_name": "X", "published": "2026-01-01",
                                 "action": "final", "field": "f", "label": "l", "text": "March 2, 2027",
                                 "body": "Nothing here."})["ok"]
