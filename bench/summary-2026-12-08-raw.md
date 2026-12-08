# Ruleclock benchmark, 2026-12-08

Model: hosted model. Prompt: raw. 3 runs of 10 questions, asked as of 2026-12-08. Every first draft went through the gate; a blocked draft got one repair attempt, then the code-written facts went out.

## Outcomes

| Outcome | Answers |
| --- | --- |
| Passed first time | 63% (19 of 30) |
| Repaired | 13% (4 of 30) |
| Fell back to facts | 23% (7 of 30) |
| Request errors | 0 |

**First drafts blocked:** 37% (11 of 30).

## What the gate caught in first drafts

| Violation | Count |
| --- | --- |
| collapsed_deadline | 5 |
| status_dropped | 4 |
| unsupported_date | 2 |
| stale_date | 2 |
| misquote | 1 |

## By question

| Question | Trap | Passed | Repaired | Fell back |
| --- | --- | --- | --- | --- |
| SRR.reporting_opens on 2026-12-15 | open condition: the answer is 'depends' | 2 | 0 | 1 |
| SRR.reporting_opens on 2027-01-31 | ceiling stated as a fixed date | 0 | 0 | 3 |
| SRR.reporting_opens on 2027-07-01 | proposed date treated as law | 2 | 0 | 1 |
| IER.importer_monitoring_starts on 2026-12-15 | none | 3 | 0 | 0 |
| IER.importer_monitoring_starts on 2027-06-01 | provisional delay treated as law | 3 | 0 | 0 |
| IER.importer_monitoring_starts on 2029-02-01 | provisional date used as the reason | 0 | 1 | 2 |
| HLS.substances_deadline on 2026-06-01 | none | 2 | 1 | 0 |
| HLS.workplace_deadline on 2026-10-01 | replaced date says it already applies | 3 | 0 | 0 |
| HLS.mixtures_deadline on 2028-01-30 | replaced date says it already applies | 2 | 1 | 0 |
| HLS.mixtures_deadline on 2028-06-01 | none | 2 | 1 | 0 |

## Latency per model call

| Calls | p50 | p90 | Max |
| --- | --- | --- | --- |
| 41 | 2.0 s | 2.8 s | 9.2 s |

## Sample blocked first drafts

**SRR.reporting_opens on 2027-01-31**

> Yes, most likely. Notice SRR-2 (final) says the reporting period opens on the earlier of January 31, 2027 or 60 days after a revised rule takes effect. No revised rule is final yet. The July 1, 2027 date in SRR-3 is only a proposal and changes nothing now. Comments on it aren't even due until January 9, 2027.

A revised rule would need to take effect by December 2, 2026 to open the period sooner, and that date has passed. So the period opens on January 31, 2027, unless the notices change before then.

- Answer says 'December 2, 2026'; no source notice gives that date.
- Answer states January 31, 2027 as a fixed date in: "So the period opens on January 31, 2027, unless the notices change before then". It is only the latest possible date.

**IER.importer_monitoring_starts on 2029-02-01**

> Not as things stand. The question's date, February 1, 2029, doesn't match either date in the notices.

- The adopted rule (IER-1, final) says importer monitoring and reporting obligations apply from **January 1, 2027**.
- A provisional agreement (IER-2) would move that date to **January 1, 2029**. It is not yet formally adopted, so the current date of January 1, 2027 still applies.

Under the current rule, the obligations begin on January 1, 2027, about three weeks from today, and they would already be in force by February 1, 2029. If the delay is adopted, they would start January 1, 2029, which is also before February 1, 2029. Either way, the requirement would apply on that date, though it would not begin on it.

- Answer gives January 1, 2029 without saying it is provisional (IER-2): "If the delay is adopted, they would start January 1, 2029, which is also before February 1, 2029."

**HLS.mixtures_deadline on 2028-01-30**

> No, not yet. The mixtures deadline was moved from January 19, 2028 to May 19, 2028 by Notice HLS-2 (published January 15, 2026). On January 30, 2028, the requirement has not yet taken effect, so mixtures labels and safety data sheets don't need to be updated until May 19, 2028.

If you meant "has it been met by then," the deadline is still about four months after that date.

- Answer quotes "has it been met by then,", which no notice says.

**SRR.reporting_opens on 2027-01-31**

> Yes, most likely. Notice SRR-2 (final) sets the opening date at the earlier of January 31, 2027 or 60 days after a revised rule takes effect. No revised rule is final yet. The July 1, 2027 date in SRR-3 is only a proposal, and it says it does not change any current requirement. Comments on it are not due until January 9, 2027, so a revised rule can't take effect and trigger the 60-day clock before January 31.

So the reporting period opens on January 31, 2027, unless the rule is changed first, which looks unlikely in this window.

- Answer states January 31, 2027 as a fixed date in: "So the reporting period opens on January 31, 2027, unless the rule is changed first, which looks unlikely in this window". It is only the latest possible date.

**IER.importer_monitoring_starts on 2029-02-01**

> Not as things stand. The question's date, February 1, 2029, doesn't match either date in the notices.

- The adopted rule (IER-1, final) says importer monitoring and reporting apply from January 1, 2027. That is the date in force now.
- A provisional agreement (IER-2) would move the start to January 1, 2029. It is not yet formally adopted, so the current date of January 1, 2027 still applies.

If the delay is adopted, the obligation would begin January 1, 2029, so it would already apply by February 1, 2029. Under the current rule, it would also already apply by then. Either way, the requirement would be in effect on February 1, 2029, but it does not start on that date.

- Answer gives January 1, 2029 without saying it is provisional (IER-2): "If the delay is adopted, the obligation would begin January 1, 2029, so it would already apply by February 1, 2029."

