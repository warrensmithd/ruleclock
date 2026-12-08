from datetime import date

import pytest

from ruleclock import gate, pipeline
from ruleclock.dates import Absolute, EarlierOf, Relative, evaluate, extract_dates, parse_expr
from ruleclock.notices import NoticeError, parse_notice
from ruleclock.query import QueryError, facts
from ruleclock.store import Store

S = Store()
TODAY = date(2026, 12, 8)
SRR = facts(S, "SRR", "reporting_opens", date(2027, 1, 31), TODAY)
IER = facts(S, "IER", "importer_monitoring_starts", date(2027, 6, 1), TODAY)
HLS = facts(S, "HLS", "mixtures_deadline", date(2028, 1, 30), TODAY)
# As of June 1, 2026 a revised rule could still take effect in time, so the condition is open.
JUNE = date(2026, 6, 1)
SRR_OPEN = facts(S, "SRR", "reporting_opens", date(2027, 1, 31), JUNE)


# --- dates -------------------------------------------------------------------

def test_parses_earlier_of():
    e = parse_expr("the earlier of January 31, 2027 or 60 days after the effective date of a revised rule")
    assert isinstance(e, EarlierOf)
    assert e.terms[0] == Absolute(date(2027, 1, 31))
    assert e.terms[1] == Relative(60, "the effective date of a revised rule")


def test_earlier_of_with_unknown_event_gives_only_a_ceiling():
    r = evaluate(parse_expr("the earlier of January 31, 2027 or 60 days after the effective date of a revised rule"))
    assert r.date is None
    assert r.latest == date(2027, 1, 31)
    assert r.open_terms == ["60 days after the effective date of a revised rule"]


def test_event_not_recorded_by_today_can_only_come_later():
    e = parse_expr("the earlier of January 31, 2027 or 60 days after the effective date of a revised rule")
    assert evaluate(e, known_at=date(2026, 12, 8)).date == date(2027, 1, 31)  # Dec 9 + 60 > Jan 31
    open_ = evaluate(e, known_at=date(2026, 6, 1))
    assert open_.date is None and open_.latest == date(2027, 1, 31) and open_.earliest == date(2026, 8, 1)


def test_earlier_of_resolves_once_the_event_is_known():
    e = parse_expr("the earlier of January 31, 2027 or 60 days after the effective date of a revised rule")
    r = evaluate(e, {"the effective date of a revised rule": date(2026, 10, 1)})
    assert r.date == date(2026, 11, 30)


def test_extracts_written_and_iso_dates():
    assert [d for d, _ in extract_dates("by May 19, 2028 or 2026-11-20")] == [date(2028, 5, 19), date(2026, 11, 20)]


# --- ingest ------------------------------------------------------------------

def test_notice_must_quote_its_own_effect():
    raw = """---
id: X-1
rule: X
rule_name: Example Rule
agency: Example Office
published: 2026-01-01
action: final
effects:
  - field: starts
    label: Starts
    text: March 1, 2027
---
The rule starts on March 2, 2027."""
    with pytest.raises(NoticeError, match="does not appear"):
        parse_notice(raw)


def test_status_comes_from_metadata_only():
    raw = """---
id: X-2
rule: X
rule_name: Example Rule
agency: Example Office
published: 2026-01-01
action: rumored
---
Body."""
    with pytest.raises(NoticeError, match="action must be one of"):
        parse_notice(raw)


# --- as-of query -------------------------------------------------------------

def test_only_final_notices_change_what_is_in_force():
    assert SRR["in_force"]["notice"] == "SRR-2"
    assert [p["notice"] for p in SRR["pending"]] == ["SRR-3"]
    assert IER["in_force"]["date"] == "January 1, 2027"
    assert IER["pending"][0]["status"] == "provisional"


def test_known_at_hides_later_notices():
    before = facts(S, "SRR", "reporting_opens", date(2026, 7, 1), date(2026, 1, 1))
    assert before["in_force"]["notice"] == "SRR-1"
    assert before["applies_on_date"] == "yes"


def test_extension_moves_the_deadline():
    assert HLS["in_force"]["date"] == "May 19, 2028"
    assert HLS["applies_on_date"] == "no"


def test_policy_statement_sets_no_dates():
    with pytest.raises(QueryError):
        facts(S, "CFR", "anything", date(2027, 1, 1), TODAY)
    assert [n.id for n in S.policies("CFR")] == ["CFR-1"]


# --- gate --------------------------------------------------------------------

def test_code_written_facts_pass_the_gate():
    for p in (SRR, IER, HLS):
        assert gate.check(gate.render_facts(p), p, S).passed


def test_collapsed_deadline_is_caught():
    r = gate.check("Reporting opens on January 31, 2027.", SRR_OPEN, S)
    kinds = {v.kind for v in r.violations}
    assert {"collapsed_deadline", "dropped_condition"} <= kinds


def test_question_date_is_not_mistaken_for_a_claim():
    ok = ("Reporting opens on the earlier of January 31, 2027 or 60 days after the effective date "
          "of a revised rule, so no later than January 31, 2027. On January 31, 2027, it applies.")
    assert gate.check(ok, SRR_OPEN, S).passed


def test_provisional_date_needs_its_status():
    bad = gate.check("Importer monitoring starts on January 1, 2029.", IER, S)
    assert any(v.kind == "status_dropped" for v in bad.violations)
    assert any(v.kind == "missing_date" for v in bad.violations)
    good = gate.check("Importer monitoring starts on January 1, 2027. A provisional deal would move it to "
                      "January 1, 2029.", IER, S)
    assert good.passed


def test_superseded_date_only_as_history():
    assert any(v.kind == "stale_date" for v in gate.check("Mixtures are due by January 19, 2028.", HLS, S).violations)
    ok = "Mixtures are due by May 19, 2028. That replaced the previous date of January 19, 2028."
    assert gate.check(ok, HLS, S).passed


def test_invented_date_is_caught():
    r = gate.check(gate.render_facts(SRR) + " Most firms file by March 15, 2027.", SRR, S)
    assert [v.kind for v in r.violations] == ["unsupported_date"]
    assert "March 15, 2027" in r.violations[0].detail


def test_misquote_is_caught():
    r = gate.check(gate.render_facts(IER) + ' The council said "the delay is already law".', IER, S)
    assert any(v.kind == "misquote" for v in r.violations)


# --- pipeline ----------------------------------------------------------------

@pytest.mark.parametrize("kind,rule,field_,on,known", [
    ("collapse", "SRR", "reporting_opens", date(2027, 1, 31), JUNE),
    ("promote", "IER", "importer_monitoring_starts", date(2027, 6, 1), TODAY),
    ("stale", "HLS", "mixtures_deadline", date(2028, 1, 30), TODAY),
    ("invent", "SRR", "reporting_opens", date(2027, 1, 31), TODAY),
])
def test_bad_first_draft_is_repaired(kind, rule, field_, on, known):
    a = pipeline.ask(rule, field_, on, known, store=S, simulate_kind=kind)
    assert a.source == "repair"
    assert a.attempts[0].violations and not a.attempts[1].violations


def test_stubborn_model_falls_back_to_facts():
    a = pipeline.ask("SRR", "reporting_opens", date(2027, 1, 31), JUNE, store=S, simulate_kind="stubborn")
    assert a.source == "facts"
    assert a.text == gate.render_facts(a.packet)


def test_clean_answer_goes_out_first_time():
    a = pipeline.ask("IER", "importer_monitoring_starts", date(2027, 6, 1), TODAY, store=S)
    assert a.source == "model" and len(a.attempts) == 1


# --- MCP tools ---------------------------------------------------------------

def test_mcp_tools_work_without_a_client():
    from ruleclock import mcp_server as m

    assert {r["rule"] for r in m.list_rules()} >= {"SRR", "IER", "HLS"}
    assert [h["status"] for h in m.rule_history("SRR")] == ["final", "final", "proposed"]
    out = m.check_date("SRR", "reporting_opens", "2027-01-31", "2026-12-08")
    assert out["source"] == "model" and "earlier of" in out["answer"]
    bad = m.verify_answer("SRR", "reporting_opens", "2027-01-31", "Reporting opens January 31, 2027.", "2026-06-01")
    assert not bad["passed"]


def test_mcp_server_registers_tools():
    pytest.importorskip("mcp")
    import asyncio

    from ruleclock import mcp_server as m

    names = {t.name for t in asyncio.run(m.build().list_tools())}
    assert names == {"list_rules", "rule_history", "check_date", "verify_answer"}


def test_store_reads_from_worker_threads():
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(1) as ex:
        p = ex.submit(facts, S, "HLS", "mixtures_deadline", date(2028, 1, 30), TODAY).result()
    assert p["in_force"]["date"] == "May 19, 2028"


def test_gate_reads_dates_however_the_model_writes_them():
    for written in ("Jan. 31st, 2027", "January 31 2027", "31 January 2027", "2027-01-31"):
        assert [d for d, _ in extract_dates(f"opens by {written}.")] == [date(2027, 1, 31)], written
    r = gate.check(gate.render_facts(SRR) + " Most firms file by 15 Mar 2027.", SRR, S)
    assert [v.kind for v in r.violations] == ["unsupported_date"]
