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
