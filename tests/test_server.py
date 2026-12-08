import pytest

fastapi = pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from ruleclock.server import app  # noqa: E402

C = TestClient(app)
MINE = {"id": "PFR-U1", "rule": "PFR", "rule_name": "Packaging Fee Rule", "published": "2026-09-01",
        "action": "final", "field": "fees_due", "label": "First fee payment due",
        "text": "the earlier of March 1, 2027 or 90 days after the launch of the producer registry",
        "body": "Producers must pay their first fee on the earlier of March 1, 2027 or 90 days after the launch "
                "of the producer registry."}
ASK = {"rule": "PFR", "field": "fees_due", "on": "2027-03-02", "known_at": "2026-12-08", "notices": [MINE]}


def test_page_and_config():
    assert "Ruleclock" in C.get("/").text
    cfg = C.get("/v1/config").json()
    assert cfg["provider"] == "mock" and {r["rule"] for r in cfg["rules"]} >= {"SRR", "IER", "HLS"}


def test_forced_mistake_is_repaired():
    r = C.post("/v1/ask", json={"rule": "SRR", "field": "reporting_opens", "on": "2027-01-31",
                                "known_at": "2026-06-01", "simulate": "collapse"}).json()
    assert r["source"] == "repair" and r["attempts"][0]["violations"]


def test_visitor_notice_runs_end_to_end():
    r = C.post("/v1/ask", json=ASK).json()
    assert r["source"] == "model" and r["facts"]["in_force"]["date"] == "March 1, 2027"
    assert [h["id"] for h in r["history"]] == ["PFR-U1"]


def test_visitor_notice_must_quote_its_date():
    bad = dict(MINE, body="Producers pay on March 2, 2027.")
    assert not C.post("/v1/check-notice", json=bad).json()["ok"]
    assert C.post("/v1/ask", json=dict(ASK, notices=[bad])).status_code == 400


def test_visitor_answer_is_gated():
    v = C.post("/v1/verify", json=dict(ASK, answer="No, fees are due June 1, 2027.")).json()
    assert not v["passed"]
    assert {x["kind"] for x in v["violations"]} == {"unsupported_date", "missing_date", "verdict_contradicted"}


def test_limits_hold():
    many = [dict(MINE, id=f"PFR-U{i}") for i in range(20)]
    assert C.post("/v1/ask", json=dict(ASK, notices=many)).status_code == 400
    dup = C.post("/v1/ask", json=dict(ASK, notices=[MINE, MINE]))
    assert dup.status_code == 400
