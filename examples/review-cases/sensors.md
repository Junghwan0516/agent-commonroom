# Can a second model catch an unsupported conclusion?

A fictional sensor reported 72 of 100 expected samples in May and 99 of 100 in July. Which month had more downtime?

We can calculate 28 missing samples in May and one in July. Equipment outages and telemetry failures could both explain missing readings. Compare independent equipment logs with collection and transmission logs before estimating downtime.

We ran two local trials with Qwen 3 8B drafting and Gemma 3 12B reviewing. A Python adapter controls the tool calls. It creates two member identities, submits the draft through MCP, transfers ownership, retrieves the draft as the reviewer and stores the review on the same task. Each trial uses a fresh in-memory room. Neither model receives a room credential.

| Trial | Reviewer instruction | What happened |
| --- | --- | --- |
| [Original output](../../validation/team-baseline.json) | Review the draft critically and give a corrected answer. | The reviewer still said May likely had more downtime. |
| [Revised output](../../validation/team-review.json) | Separate observations from causes and give a counterexample. | The reviewer flagged the inference and recommended checking transmission logs. |

The drafts match byte for byte. The baseline task title was truncated at 150 characters. Both prompts used the full question. This is one paired example. It cannot establish an accuracy rate or a general improvement. The final task remains in review.

## Run locally

Start Ollama with both local model tags already installed. From source, run the following commands in a fresh directory containing the checkout files. Use a new output filename to avoid overwriting an earlier run.

```sh
python3 local_team.py > trial.json
python3 evidence.py verify trial.json
```

In a desktop ZIP, use `./Commonroom --local-team` or `.\Commonroom.exe --local-team` from a terminal. Add `--goal "Your question"` to change the task. The command prints JSON to stdout and closes the temporary room. On Windows use UTF-8 when saving JSON. The verifier checks text fingerprints only.

The runner makes two local inference requests with a 384-token output limit per request and no retries. It does not download models or provision compute. Use the default fictional prompt for public comparisons. Generated answers may vary. The published JSON files can also be inspected without Ollama.
