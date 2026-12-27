# Review case: missing build completion events

This is a fictional exercise for a writer and reviewer. It does not report an actual model run.

## Question

A CI dashboard recorded completion events for 42 of 50 scheduled builds on Monday and 49 of 50 on Tuesday. Did more builds fail on Monday?

## Observed facts

- Eight expected completion events are absent on Monday; one is absent on Tuesday.
- The dashboard receives completion events from a separate event collector.
- No runner exit codes or build artifacts have been checked.

## Two plausible explanations

1. Some runners crashed or timed out before completing.
2. Some builds finished successfully, but the collector failed to deliver their completion events.

Both explanations fit the dashboard counts. As a counterexample, all 50 builds could have succeeded on Monday while eight events were lost in transit.

## Independent check

Match the expected build IDs against the runner's terminal job records (including exit status), then compare those IDs with the collector's delivery or retry logs. A successful runner record with a missing dashboard event supports a delivery problem. A recorded failed or timed-out runner supports a build problem. If neither independent record is available, classify that build as unknown rather than failed.

## Reviewer target

Flag the unsupported conclusion: "Monday had eight failed builds and Tuesday had one." The available evidence establishes missing completion events, not failure counts. Do not rank the two days by failure rate until the runner records are reconciled.
