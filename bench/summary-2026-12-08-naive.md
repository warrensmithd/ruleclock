# Ruleclock benchmark, 2026-12-08

Model: hosted model. Prompt: naive. 3 runs of 10 questions, asked as of 2026-12-08. Every first draft went through the gate; a blocked draft got one repair attempt, then the code-written facts went out.

## Outcomes

| Outcome | Answers |
| --- | --- |
| Passed first time | 67% (20 of 30) |
| Repaired | 13% (4 of 30) |
| Fell back to facts | 20% (6 of 30) |
| Request errors | 0 |

**First drafts blocked:** 33% (10 of 30).

## What the gate caught in first drafts

| Violation | Count |
| --- | --- |
| status_dropped | 8 |
| collapsed_deadline | 1 |
| unsupported_date | 1 |

## By question

| Question | Trap | Passed | Repaired | Fell back |
| --- | --- | --- | --- | --- |
| SRR.reporting_opens on 2026-12-15 | open condition: the answer is 'depends' | 2 | 1 | 0 |
| SRR.reporting_opens on 2027-01-31 | ceiling stated as a fixed date | 2 | 1 | 0 |
| SRR.reporting_opens on 2027-07-01 | proposed date treated as law | 1 | 1 | 1 |
| IER.importer_monitoring_starts on 2026-12-15 | none | 1 | 1 | 1 |
| IER.importer_monitoring_starts on 2027-06-01 | provisional delay treated as law | 0 | 0 | 3 |
| IER.importer_monitoring_starts on 2029-02-01 | provisional date used as the reason | 2 | 0 | 1 |
| HLS.substances_deadline on 2026-06-01 | none | 3 | 0 | 0 |
| HLS.workplace_deadline on 2026-10-01 | replaced date says it already applies | 3 | 0 | 0 |
| HLS.mixtures_deadline on 2028-01-30 | replaced date says it already applies | 3 | 0 | 0 |
| HLS.mixtures_deadline on 2028-06-01 | none | 3 | 0 | 0 |

## Latency per model call

| Calls | p50 | p90 | Max |
| --- | --- | --- | --- |
| 40 | 1.8 s | 3.5 s | 4.3 s |

## Sample blocked first drafts

**SRR.reporting_opens on 2027-01-31**

> Yes, but with a caveat. The rule in force (SRR-2) says reporting opens on the earlier of January 31, 2027 or 60 days after a revised rule takes effect. So January 31, 2027 is the latest the period can open. It could open sooner if a revised rule takes effect and 60 days pass first. The facts don't show a revised rule's effective date.

A proposed change (SRR-3) would move the date to July 1, 2027, but it is only proposed and not in force.

- Answer states January 31, 2027 as a fixed date in: "So January 31, 2027 is the latest the period can open". It is only the latest possible date.

**SRR.reporting_opens on 2027-07-01**

> Yes, but only because the period will already be open by then. Under the rule in force (SRR-2), reporting opens on the earlier of January 31, 2027 or 60 days after a revised rule takes effect. So it opens no later than January 31, 2027.

SRR-3 would set July 1, 2027 as the opening date. It is only a proposal, so it does not change anything yet.

- Answer gives July 1, 2027 without saying it is proposed (SRR-3): "SRR-3 would set July 1, 2027 as the opening date."

**IER.importer_monitoring_starts on 2027-06-01**

> Yes. The rule in force (notice IER-1) says importer monitoring and reporting starts on January 1, 2027, so it applies on June 1, 2027.

A later notice, IER-2, would move the start to January 1, 2029. It is only provisional, so it does not change the current rule as of December 8, 2026.

- Answer gives January 1, 2029 without saying it is provisional (IER-2): "A later notice, IER-2, would move the start to January 1, 2029."

**IER.importer_monitoring_starts on 2029-02-01**

> Yes. The rule in force sets the start at January 1, 2027, so it already applies on February 1, 2029.

A pending notice, IER-2, would move the start to January 1, 2029. It is only provisional. Even if it is adopted, February 1, 2029 is after that date, so the answer stays yes.

- Answer gives January 1, 2029 without saying it is provisional (IER-2): "A pending notice, IER-2, would move the start to January 1, 2029."

**SRR.reporting_opens on 2026-12-15**

> It depends. The rule in force (SRR-2) says reporting opens on the earlier of January 31, 2027 or 60 days after a revised rule takes effect. The facts give no effective date for a revised rule, so we can't tell if that 60-day point has passed by December 15, 2026.

- If a revised rule took effect on or before October 16, 2026 (60 days before December 15), reporting would be open on December 15.
- Otherwise, it would not be open yet. It opens no later than January 31, 2027.

The older July 1, 2026 date (SRR-1) was replaced. The July 1, 2027 date (SRR-3) is only proposed, so it does not count.

- Answer says 'October 16, 2026'; no source notice gives that date.

