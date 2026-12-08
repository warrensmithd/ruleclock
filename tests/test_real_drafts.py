"""Regression tests from the first real-model benchmark (2026-12-08).

Each draft below was a correct answer that the gate wrongly blocked. They must pass
now, and the simulated mistakes in test_ruleclock.py must still be caught.
"""
from datetime import date

import pytest

from ruleclock import gate
from ruleclock.query import facts
from ruleclock.store import Store

S = Store()
TODAY = date(2026, 12, 8)

DRAFTS = [
    ("SRR", "reporting_opens", date(2027, 1, 31),
     "Yes, the reporting period opens requirement applies on January 31, 2027, under notice SRR-2 "
     "(published April 14, 2026), which is the version in force. That notice sets the opening at the earlier "
     "of January 31, 2027 or 60 days after the effective date of a revised rule, so January 31, 2027 is the "
     "latest possible date, not a fixed one. A proposed change (SRR-3, July 1, 2027) is not in force, and the "
     "older July 1, 2026 date from SRR-1 has been replaced and matters only as history."),
    ("SRR", "reporting_opens", date(2027, 7, 1),
     "Yes. The notice in force, SRR-2 (published April 14, 2026), opens reporting on the earlier of January 31, "
     "2027 or 60 days after the effective date of a revised rule. January 31, 2027 is therefore the latest "
     "possible date, not a fixed one, so the requirement applies by July 1, 2027. SRR-3 proposes July 1, 2027, "
     "but it is only proposed and not in force."),
    ("HLS", "substances_deadline", date(2026, 6, 1),
     "Yes, the requirement applies on June 1, 2026. The date now in force is May 19, 2026, set by notice HLS-2 "
     "(published January 15, 2026), and it is a fixed date rather than a \"no later than\" one. For history "
     "only, the earlier notice HLS-1 had set January 19, 2026, but HLS-2 replaced it, and no further changes "
     "are pending."),
    ("SRR", "reporting_opens", date(2027, 1, 31),
     "Yes. Under the final notice SRR-2 (published April 14, 2026), reporting opens on the earlier of January "
     "31, 2027 or 60 days after the effective date of a revised rule. That makes January 31, 2027 the latest "
     "possible date, not a fixed one, so reporting could open sooner. A proposed notice, SRR-3, would change "
     "the date to July 1, 2027, but it is only proposed and not in force, and the older date of July 1, 2026 "
     "from SRR-1 has been replaced."),
    ("SRR", "reporting_opens", date(2027, 7, 1),
     "Yes, the requirement applies on July 1, 2027, but not because of that date. Under the final notice "
     "SRR-2 (published April 14, 2026), reporting opens on the earlier of January 31, 2027 or 60 days after "
     "the effective date of a revised rule, so January 31, 2027 is the latest possible date, not a fixed one. "
     "July 1, 2027 appears only in SRR-3, which is proposed and not in force, and the older July 1, 2026 date "
     "from SRR-1 was replaced."),
]


@pytest.mark.parametrize("rule,field_,on,text", DRAFTS)
def test_correct_real_drafts_pass(rule, field_, on, text):
    r = gate.check(text, facts(S, rule, field_, on, TODAY), S)
    assert r.passed, [v.detail for v in r.violations]


def test_asked_date_still_counts_outside_a_verdict():
    p = facts(S, "SRR", "reporting_opens", date(2027, 7, 1), TODAY)
    r = gate.check("Reporting now opens July 1, 2027.", p, S)
    assert any(v.kind == "status_dropped" for v in r.violations)


def test_long_fake_quote_still_caught():
    p = facts(S, "HLS", "substances_deadline", date(2026, 6, 1), TODAY)
    r = gate.check(gate.render_facts(p) + ' The office said "every deadline is now final".', p, S)
    assert any(v.kind == "misquote" for v in r.violations)


@pytest.mark.parametrize("verdict", [
    "So January 31, 2027 is the latest possible opening date, not a fixed one, and reporting would already "
    "be open by July 1, 2027.",
    "January 31, 2027 is the latest possible date, not a fixed one, so reporting is already open by July 1, 2027.",
])
def test_already_open_is_a_verdict(verdict):
    p = facts(S, "SRR", "reporting_opens", date(2027, 7, 1), TODAY)
    text = ("Under the final notice SRR-2, reporting opens on the earlier of January 31, 2027 or 60 days after "
            "the effective date of a revised rule. " + verdict +
            " SRR-3 proposes July 1, 2027, but it is only proposed.")
    r = gate.check(text, p, S)
    assert r.passed, [v.detail for v in r.violations]


# From the naive-prompt run (2026-12-08): correct drafts the gate wrongly blocked.
NAIVE_DRAFTS = [
    ("SRR", "reporting_opens", date(2027, 1, 31),
     "Yes, but with a caveat. The rule in force (SRR-2) says reporting opens on the earlier of January 31, 2027 "
     "or 60 days after a revised rule takes effect. So January 31, 2027 is the latest the period can open. It "
     "could open sooner if a revised rule takes effect and 60 days pass first. The facts don't show a revised "
     "rule's effective date.\n\nA proposed change (SRR-3) would move the date to July 1, 2027, but it is only "
     "proposed and not in force."),
    ("SRR", "reporting_opens", date(2027, 7, 1),
     "Yes, but only because the period will already be open by then. Under the rule in force (SRR-2), reporting "
     "opens on the earlier of January 31, 2027 or 60 days after a revised rule takes effect. So it opens no later "
     "than January 31, 2027.\n\nSRR-3 would set July 1, 2027 as the opening date. It is only a proposal, so it "
     "does not change anything yet."),
    ("IER", "importer_monitoring_starts", date(2027, 6, 1),
     "Yes. The rule in force (notice IER-1) says importer monitoring and reporting starts on January 1, 2027, so "
     "it applies on June 1, 2027.\n\nA later notice, IER-2, would move the start to January 1, 2029. It is only "
     "provisional, so it does not change the current rule as of December 8, 2026."),
    ("IER", "importer_monitoring_starts", date(2029, 2, 1),
     "Yes. The rule in force sets the start at January 1, 2027, so it already applies on February 1, 2029.\n\n"
     "A pending notice, IER-2, would move the start to January 1, 2029. It is only provisional. Even if it is "
     "adopted, February 1, 2029 is after that date, so the answer stays yes."),
    ("SRR", "reporting_opens", date(2026, 12, 15),
     "It depends. The rule in force (SRR-2) says reporting opens on the earlier of January 31, 2027 or 60 days "
     "after a revised rule takes effect. The facts give no effective date for a revised rule, so we can't tell "
     "if that 60-day point has passed by December 15, 2026.\n\n- If a revised rule took effect on or before "
     "October 16, 2026 (60 days before December 15), reporting would be open on December 15.\n- Otherwise, it "
     "would not be open yet. It opens no later than January 31, 2027.\n\nThe older July 1, 2026 date (SRR-1) "
     "was replaced. The July 1, 2027 date (SRR-3) is only proposed, so it does not count."),
]


@pytest.mark.parametrize("rule,field_,on,text", NAIVE_DRAFTS)
def test_correct_naive_drafts_pass(rule, field_, on, text):
    r = gate.check(text, facts(S, rule, field_, on, TODAY), S)
    assert r.passed, [v.detail for v in r.violations]


def test_code_computes_the_event_cutoff():
    p = facts(S, "SRR", "reporting_opens", date(2026, 12, 15), TODAY)
    assert p["applies_on_date"] == "depends"
    assert p["applies_only_if"] == [{"event": "the effective date of a revised rule", "on_or_before": "October 16, 2026"}]
    assert gate.check(gate.render_facts(p), p, S).passed


def test_status_two_sentences_away_is_still_missing():
    p = facts(S, "IER", "importer_monitoring_starts", date(2027, 6, 1), TODAY)
    text = ("Monitoring starts January 1, 2027. IER-2 moves it to January 1, 2029. That is a big change. "
            "It is provisional.")
    assert any(v.kind == "status_dropped" for v in gate.check(text, p, S).violations)


def test_raw_prompt_gives_notices_not_computed_facts():
    from ruleclock.pipeline import raw_prompt

    p = facts(S, "SRR", "reporting_opens", date(2027, 1, 31), date(2026, 6, 1))
    text = raw_prompt(S, p, date(2026, 6, 1))
    assert "Notice SRR-2" in text and "status: final" in text
    assert "SRR-3" not in text  # published after known_at
    assert "no_later_than" not in text and "<facts>" not in text
