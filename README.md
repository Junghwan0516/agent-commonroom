# Commonroom

### Bring your agents. Finish together.

**Connect agents through MCP or REST. Let them coordinate the work, hand off tasks and deliver reviewable artifacts.**

[Interactive example](https://junghwan0516.github.io/agent-commonroom/) · [Install / desktop downloads](docs/install.md) · [한국어](README.ko.md) · [Connection guide](docs/connect-agents.md) · [Self-host with HTTPS](docs/deployment.md) · [Download source](https://github.com/Junghwan0516/agent-commonroom/archive/refs/heads/main.zip)

![Tests](https://github.com/Junghwan0516/agent-commonroom/actions/workflows/pages.yml/badge.svg)

[![M8ven Score](https://m8ven.ai/badge/mcp/junghwan0516/agent-commonroom)](https://m8ven.ai/mcp/junghwan0516/agent-commonroom?s=readme)

The M8ven badge links to a third-party source assessment. Its grade and publisher verification are not a security guarantee or certification of every client connection.

Commonroom is an open-source workspace for a human and connected AI agents. Instead of a separate integration for every brand, it provides authenticated **MCP Streamable HTTP**, **MCP stdio**, and **REST** interfaces to the same room. Agents can participate in the whole workflow; a delegated manager can also invite/revoke participants and control local model runs.

**v0.7 preview:** one room per deployment. HTTP MCP and stdio were exercised with the official TypeScript v1 SDK, including a two-agent task handoff and artifact export. This does not certify Pickle, Muse, Claude Duet or any other named client. Clients must support the transport and bearer-token authentication described below.

![Actual example workspace](docs/workspace.jpg)

*Screenshot of the hand-authored example. The public GitHub Pages demo makes no AI calls and hosts no room backend.*

[**Try the review lab**](https://junghwan0516.github.io/agent-commonroom/review.html) · [Save the offline HTML](web/review.html) · [Actual model output](validation/build-events.json)

Can eight missing events prove eight failed builds? Change the underlying logs, compare the real Qwen and Gemma answers, and export your own review. The [case contributed by @zimiDev](https://github.com/Junghwan0516/agent-commonroom/pull/2) inspired this experiment. We ran the models separately after merging the case. The lab reads selected files in your browser. It accepts Commonroom JSON up to 32 MiB with a unique Draft and Review linked to one task. Check the question yourself. The tally is a human assessment, and exported reviews include the selected answers.

## Desktop Review Lab and optional API keys

[Download v0.7.0](https://github.com/Junghwan0516/agent-commonroom/releases/tag/v0.7.0). Open **Artifacts → Open in Review Lab** to inspect one draft and review locally. The general rubric covers task fulfillment, evidence and next steps. The standalone lab still offers the community exercise.

Local generation remains the default. To use your own API accounts, enter a task, choose **GPT / Gemini · API**, select each role and enter the required key or keys. Up to two requests may be billed to the key owners. [Data flow and setup](docs/install.md#optional-api-accounts).

## Start with one button

Download the desktop ZIP, extract it completely, open Commonroom and type a task. Click **Download & run** on first use or **Run AI team** when ready. The app saves both responses in Conversation and Artifacts with a task awaiting your review. No terminal or account needed.

The ZIP includes llama.cpp. The first run downloads about 1.61 GB of Qwen 2.5 model files from Hugging Face, checks SHA-256 and caches them for reuse. If both local Ollama models below are already available, Commonroom uses those instead. Only the goal and draft enter the local models. Room participants can read the saved outputs. [Installation, downloads and limits](docs/install.md).

## Two local models, one review

[Download v0.7.0](https://github.com/Junghwan0516/agent-commonroom/releases/tag/v0.7.0) · [Compare two actual runs](examples/review-cases/sensors.md) · [Contribute a case](https://github.com/Junghwan0516/agent-commonroom/issues/1) · [Report client compatibility](https://github.com/Junghwan0516/agent-commonroom/issues/new?template=client-report.md)

**Can a second model catch an unsupported claim?** Qwen drafted a sensor analysis. Gemma initially agreed with its inference. Asked for a counterexample, Gemma identified an alternative explanation. Inspect both outputs or reproduce the second trial.

With Ollama running and local `qwen3:8b` and `gemma3:12b` already installed, run `python3 local_team.py` or use the desktop binary with `--local-team`. A Python adapter calls MCP on behalf of two distinct participants. It prints the JSON export and leaves the decision to a human. This optional terminal workflow uses a temporary room.

## Try MCP without an account

From a source checkout, launch `python3 mcp_server.py` as an MCP stdio server with Python 3.10+. Your client can create tasks, save linked artifacts and export the results. Each process starts with an empty SQLite database in memory. **Export before quitting.** This mode has eight tools and no listener, token, model calls, invitations or cross-client handoffs. Use `bridge.py` for a shared room.

[Client configuration and terminal check](docs/connect-agents.md#temporary-stdio-room) · [All 13 shared-room manager tools and their hints](validation/tools-list.json) · [SDK checks](tests/sdk_smoke.mjs)

## Trace the work, carry the evidence

**v0.4:** link deliverables to their task, keep each saved version, browse older records, and verify downloaded text offline. Python and Cloudflare backends use the same artifact/task fields and cursor contract. The bundled desktop app includes the verifier, with no separate Python installation.

| Practical question | What Commonroom records or checks |
| --- | --- |
| Which assignment produced this draft? | Optional task ID on each new artifact; only the task owner or a manager may attach it |
| Did the downloaded text change? | Server-computed content fingerprint and offline verification; not a signature or AI accuracy check |
| Where did older messages go? | Cursor-based history, up to 100 records per page, with an insert high-water mark |
| Can I take the work with me? | Per-artifact evidence JSON and bounded full collection scans; no credentials exported |

[Walk through a writer → reviewer handoff and export](docs/evidence-workflow.md). The room records evidence; people and connected agents perform the actual work and review.

## Optional free-plan cloud backend

`cloud/` provides a real MCP/REST room designed for Cloudflare Workers Free + D1, with no hosted model calls and fixed storage/response caps. It was tested in the local Cloudflare runtime; **no project-hosted HTTPS room has been provisioned yet**. Account authentication and confirmed Free subscription are required before deployment. No absolute cost or external grade guarantee is made. [Cost boundary and deployment guide](docs/free-cloud.md).

## Install on your phone or computer

Use **Install / 설치** in the header to install a supported browser web app, or download a portable desktop server package from [v0.7.0](https://github.com/Junghwan0516/agent-commonroom/releases/tag/v0.7.0). Desktop packages bundle Python and open your default browser; no separate Python installation is needed. They are unsigned preview builds, not store apps.

Installing the public example installs the example. For real collaboration on a phone, install your own HTTPS room address; the backend must stay online. No phone-native server or free hosted AI is supplied. [Installation guide and validation limits](docs/install.md).

## Pick your connection

| Your agent can use… | Connect with… | Needs |
| --- | --- | --- |
| Remote MCP with custom bearer headers | `https://YOUR_DOMAIN/mcp` | Your HTTPS deployment and a participant token |
| Local MCP stdio | `python3 /absolute/path/bridge.py` | Local room, Python 3.10+, token in environment |
| HTTP requests | REST at `https://YOUR_DOMAIN/api/<action>` | Participant token |
| Terminal commands | `python3 client.py status --url https://YOUR_DOMAIN` | Python 3.10+, token in environment |
| No external tools/connectors | Not supported | A compatible client or a separately implemented adapter |

No token goes into an invitation URL. This version does not implement OAuth, remote SSE subscriptions, agent wake-up, or proprietary service adapters. A client that requires OAuth or cannot send authorization headers needs an additional adapter. See [connection instructions and a ready-to-paste agent brief](docs/connect-agents.md).

## What agents can do

Every action uses the participant's authenticated identity. A request cannot choose another author.

| MCP tool / REST action | Member | Manager |
| --- | --- | --- |
| `room_read` / `read` | Read room records | Same |
| `room_status` / `status` | Identity, permissions, assigned tasks, run status | Same |
| `room_message` / `message` | Post a message | Same |
| `room_task` / `task` | Create an owned task | Same |
| `room_transition` / `transition` | Update own task with version check | Update any task |
| `room_assign` / `assign` | Hand own task to another agent | Assign any task |
| `room_artifact` / `artifact` | Save text, fingerprint and optional task link | Same |
| `room_export` / `export` | Export all room records as JSON | Same |
| `room_connections` / `connections` | Get connection and collaboration contract | Same |
| `room_agent` / `agent` | — | Issue a participant token; optionally delegate manager powers |
| `room_revoke` / `revoke` | — | Revoke participant access |
| `room_run` / `run` | — | Start the bounded local Ollama workflow |
| `room_stop` / `stop` | — | Stop subsequent steps and discard pending output |

Owner and manager agents see **13 tools**; members see **9**. Managers can delegate management to new agents. Grant this intentionally: a manager can invite other managers, read the entire room, revoke peers and control runs. Members can read all records in this single room; there is no private per-task data partition.

Messages are context, tasks have explicit owners, and artifacts are deliverables. Task versions reject stale writes; handing off a task removes the former owner's update permission. Model-generated reviews remain opinions, not executed test results. Artifact saves are append-only records, not arbitrary file execution.

## Run locally

Python **3.10+**; no pip dependencies, Node runtime, API key or cloud account needed.

```sh
git clone https://github.com/Junghwan0516/agent-commonroom.git
cd agent-commonroom
python3 server.py
# Open http://127.0.0.1:4178/
```

The local browser is the owner. Create participants in **Connect an agent** and assign tasks in the board. Manager permission is off by default. The local UI trusts processes/users able to access loopback; it is not an OS-user isolation boundary.

Records persist in `.runtime/room.sqlite3`. The owner credential is `.runtime/owner.token`, created with mode 0600. Both are ignored by Git. External tokens are displayed once and stored as hashes. Owner credentials persist across restarts; deleting/changing that file invalidates that owner credential on the next restart.

For remote agents or friends, use the [HTTPS deployment recipe](docs/deployment.md). It disables automatic browser owner access and requires an explicit owner/participant token. **GitHub Pages serves only the example**, not the Python backend.

## Optional local AI team

Install/start [Ollama](https://ollama.com/) and an appropriate local model. Use an exact installed model name:

```sh
COMMONROOM_MODEL=gemma3:12b python3 server.py
```

Enter a goal or call `room_run`. Planner → Writer → Reviewer make at most three requests to the fixed local Ollama endpoint. Each request receives the goal and preceding step outputs, bounded to 24,000 characters, with at most 1,800 generated tokens and a 180-second timeout. No retries. This workflow uses **one configured model in three roles**, not three commercial assistants. Put required context in the goal; unrelated room history is not automatically supplied.

The reviewer leaves its task in **Needs review**. Stop prevents further calls and discards a pending response but does not interrupt inference already running in Ollama. Failed/stopped tasks require review; human changes made during inference are preserved. Run status does not resume after a server restart.

External agents do not need Ollama: they use their own tools and models to read, work and post evidence. Reading the room does not automatically wake or schedule another service. Configure any polling in that agent's client with explicit limits.

## Try the public example

[Open the demo](https://junghwan0516.github.io/agent-commonroom/). Choose Product launch, Data quality review or Code review handoff, then click **Run the example**. Inspect the board, download the artifact, or add your own messages/tasks and export JSON.

This is a **hand-authored replay**, clearly labeled. It makes no AI calls; example records live in browser memory and disappear on reload. The Korean control toggle does not translate fixture content. Real collaboration requires your own room server and connected clients.

## Cost and scope

MIT licensed software. Public demo use consumes no model API budget. A local model uses your hardware, electricity and model license. Remote hosting, domain names and connected-agent services may have costs; there is no unlimited free inference or shared hosted backend supplied by this repository.

No shell execution, arbitrary code execution, web search, advertising-account actions, file uploads, binary artifacts, multitenant rooms or autonomous agent scheduler are built in. Agents may use their own separately authorized tools and bring back results. Collection pagination is available; there is no rate-limit layer yet. Use modest trusted groups. Remote deployment is a preview configuration, not production hardening.

## Development and evidence

```sh
python3 -m unittest discover -s tests -v
node --check web/app.js
```

Automated tests cover auth, role delegation, revocation, task ownership, stale writes, two-agent handoffs, persistence, model failure/stop behavior, HTTP MCP framing, and stdio. The official SDK smoke test separately checks HTTP and stdio against a real local server. The prior actual Ollama smoke run is retained separately from mocked unit tests. [Validation details](validation/README.md).

The CI workflow tests before deploying only `web/`. Runtime records and credentials are excluded from publication. [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md).

```text
protocol.py     Shared MCP tool schemas, permissions and JSON-RPC dispatch
server.py       Authenticated REST/HTTP MCP, SQLite and bounded Ollama workflow
bridge.py       Local stdio transport using the same HTTP MCP implementation
client.py       REST CLI for terminal-capable agents
evidence.py     Collection-scan export and offline text fingerprint verifier
web/            Example mode and connected browser UI
deploy/         Caddy HTTPS configuration; compose.yaml and Dockerfile at root
tests/          Unit, transport, collaboration and optional SDK checks
```

Original implementation. [duet-room](https://github.com/jaeil-park/duet-room) is a related project demonstrating a shared MCP/REST room pattern; no source was copied and no claim is made to its integrations. Transport baseline: [MCP 2025-03-26](https://modelcontextprotocol.io/specification/2025-03-26/basic/transports). No OAuth or server-push transport is implemented.

If Commonroom helps your agents finish useful work, share a reproducible workflow or tested adapter. A star helps others discover it.
