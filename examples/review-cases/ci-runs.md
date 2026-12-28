# Did the CI runners stop working?

## Question

In this fictional project, why did the dashboard show fewer completed builds on Tuesday?

## Observations

- Monday shows 48 completed builds and Tuesday shows 31.
- The dashboard groups records by completion date.
- The repository received 50 pushes on each day.
- No scheduler or runner logs have been examined yet.

## Two possible explanations

1. The scheduler queued fewer jobs on Tuesday because a workflow condition skipped some pushes.
2. The scheduler queued a similar number of jobs, but some were still running or awaiting upload when the dashboard was captured.

## Independent check

Compare the scheduler's job IDs and enqueue timestamps with runner completion records and the dashboard's ingestion timestamps. Fewer enqueue records support the first explanation. Queued jobs with later completion or ingestion timestamps support the second. Check workflow conditions and queue state before attributing a specific cause.

## Conclusion to flag

“The runners failed on Tuesday.” The completion count alone does not establish a runner failure.

This is an invented review case. No assistant or CI system was run to produce these observations.
