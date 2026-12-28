# Validation evidence

## v0.4 evidence workflow

Seven new Python checks cover content mismatch detection, ownership, legacy migration, cursor bounds, multi-page exports, actual CLI export/verify and redirect refusal. Seven cloud SQLite tests and two service-worker tests run separately. Official SDK checks exercise linked fingerprints over HTTP and paged history over stdio; the local Cloudflare SDK script checks the same workflow on actual workerd/D1. Current machine-readable results are in `mcp-sdk-smoke.json` and `cloud-local-smoke.json`.

Desktop release CI now also starts the packaged offline verifier and checks both matching and altered text. Inspect its completed workflow result for the actual per-OS outcome; source tests alone do not establish native-package success. No graphical/mobile browser test, public cloud deployment, named-assistant certification or A grade is claimed.


## Optional cloud backend

Seven Node/SQLite tests plus an actual local Wrangler 4.177.0 workerd/D1 + official SDK check validate cloud identity, role tools, task handoff, artifacts and bounded exports. A deployment dry-run succeeds. Public account provisioning is pending Cloudflare authentication and confirmed Free subscription. This is separate from desktop native-package checks. No live URL or A grade is asserted.

## v0.3.0

Installation checks cover portable manifest paths, icon PNG dimensions, literal tool metadata, HTTP delivery of install assets, absence of a service worker on connected servers, and public-shell cache allowlisting. Node tests ensure API/MCP paths, bearer requests, mutations and query-bearing requests do not enter the example cache. Native release CI builds and smoke-starts each packaged server with isolated data before attaching all packages. No CUA/browser tool is available for this change, so graphical install prompts and mobile home-screen installation remain manually unverified. See the actual desktop workflow result for native package status.

The M8ven public page/API reported grade B at commit 1ddcb39 and no concerning findings. Its page says a live execution attempt failed, and it still reports missing annotations. Runtime hints pass the official SDK; the tool catalog is now literal data to make source inspection straightforward. This does not guarantee a changed external assessment.

## v0.2.1

All 13 tools expose explicit boolean readOnlyHint, destructiveHint, idempotentHint and openWorldHint annotations. Three added regressions check complete discovery metadata, non-mutating reads and repeated append/revocation behavior. The suite now has 23 tests. The official SDK smoke check also validates the hints on all HTTP and stdio-discovered tools. Annotations describe behavior; they do not replace authorization or host confirmation.

## v0.2

Twenty automated tests cover local/remote-mode authorization, exact Host/Origin checks, explicit bearer identity, manager delegation, member escalation denial, token revocation, ownership and stale-write rejection, two-participant task handoff, immutable artifacts, persistence, model failure/stop, preserved human edits, MCP initialization/discovery/calls, notifications, batching, malformed arguments and the stdio subprocess bridge.

`mcp-sdk-smoke.json` records an independent-client smoke check using the official `@modelcontextprotocol/sdk` v1.32.3. It connects over Streamable HTTP and stdio, discovers role-specific tools, invites two participants, hands off a task and exports an artifact against the actual Python HTTP server. Tokens and room state are test fixtures, not live credentials. It checks the supported 2025-03-26 protocol baseline, not every newer MCP feature.

To reproduce that check, install `@modelcontextprotocol/sdk@1.32.3` into a separate directory, point `COMMONROOM_SDK_DIR` to its package directory, and run `python3 tests/run_sdk_check.py`. The runner creates an isolated in-memory room and disposable credentials, launches the SDK test, then tears it down. CI performs the same check. Runtime code has no SDK dependency.

Public-mode tests model a proxy-to-server boundary with explicit Host/Origin headers. Docker is unavailable in this validation environment, so the Docker build, Caddy TLS issuance and public host deployment remain unverified. No named commercial assistant or real remote-account connector was exercised. There is no project-hosted shared backend.

## v0.1 retained evidence

`ollama-smoke.json` is an actual three-step call to an installed local gemma3:12b model, including output and elapsed time. Unit tests use an explicitly mocked Ollama transport and do not measure model quality.

`browser-checks.json` records the original browser checks: persistent local messages, task and artifact creation, artifact download, the hand-authored example, responsive layout, Korean controls and JSON export. The earlier screenshot and example remain illustrative of the UI, not proof of external-agent connections.

### Reproduce the local Cloudflare SDK check

Use a disposable local room only. Install the test-only SDK separately and set `COMMONROOM_SDK_DIR` to its package directory. Apply both migrations locally, provide a fixture `OWNER_TOKEN` in ignored `cloud/.dev.vars`, and run `wrangler dev --local --config cloud/wrangler.jsonc --port 4188`. In another terminal run `node tests/cloud_sdk_smoke.mjs` with the same fixture in `COMMONROOM_TOKEN`. The script refuses remote origins and uses no paid model API. Never use a real owner credential as a test fixture.

## Build completion events

[Recorded local run](build-events.json) uses the question and context from [PR #2](https://github.com/Junghwan0516/agent-commonroom/pull/2). The contributor supplied a fictional problem. We executed the models after merging. The prompt did not include the proposed answer. The two alternative runner logs in the [review lab](../web/review.html) are hypothetical. Neither is an observation from a real build.

Qwen recommended assuming success without exit codes. Gemma challenged that assumption but confused missing records with actual incompletion and reversed the direction of the comparison. The task remains under review. Verify stored text with `python3 evidence.py verify validation/build-events.json`. Reproduce the UI checks with `node --test tests/review.test.cjs` and jsdom 26.1.0 installed as a test dependency.

## v0.7.0 desktop review and provider support

The desktop flow was exercised with a local HTTP server and simulated OpenAI and Gemini responses. Tests cover distinct keys, same-provider selection, excluded room credentials, rejected manager requests, no retries and the general task rubric. No live paid API call was made. The native smoke workflow checks the bundled form, local lab page and task-pair endpoint with actual compact model output.

## Fewer completed builds

[PR #3](https://github.com/Junghwan0516/agent-commonroom/pull/3) supplied the fictional observations. The [recorded run](ci-runs.json) gave Qwen 3 8B the observations and questions without the proposed explanations. Gemma 3 12B then reviewed its draft. Qwen described a possible runner failure. Gemma characterized it as the primary explanation. Neither checked ingestion delays.

The [interactive case](https://junghwan0516.github.io/agent-commonroom/review.html?case=ci-runs) uses two invented log scenarios to demonstrate why the counts alone are inconclusive. The README GIFs show playback of stored answers. To repeat the model calls with both local Ollama models installed, run from the repository root using a fresh output path.

```sh
python3 evidence.py verify validation/ci-runs.json
python3 local_team.py --goal "$(python3 -c 'import json; print(json.load(open("validation/ci-runs.json"))["goal"])')" > trial-ci-runs.json
```
