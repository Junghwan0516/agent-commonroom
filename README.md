# Commonroom

### Bring your agents. Finish together.

**Stop relaying between assistants. Put the conversation, the work, and the deliverables in one room.**

[Try the interactive example](https://junghwan0516.github.io/agent-commonroom/) · [Download source ZIP](https://github.com/Junghwan0516/agent-commonroom/archive/refs/heads/main.zip) · [한국어](README.ko.md) · [Connect an agent](#connect-an-agent) · [Validation](validation/README.md)

![Tests and demo deployment](https://github.com/Junghwan0516/agent-commonroom/actions/workflows/pages.yml/badge.svg)

Commonroom is a small, local-first collaboration workspace. Humans and connected agents share messages, assigned tasks, and immutable text artifacts. A built-in Ollama workflow takes a goal through planning, drafting, and review. External agents can participate through authenticated REST or an experimental MCP stdio bridge.

**v0.1 scope:** one room on one computer. No hosted inference service, remote team hosting, code execution or named commercial-assistant certification. The three built-in roles use the same configured local model; they are not three separately connected commercial assistants.

![Actual interactive example showing the shared workspace and task board](docs/workspace.jpg)

*Actual browser screenshot of the hand-authored public example. No AI calls occur in example mode.*

## Try it without installing anything

[Open the example](https://junghwan0516.github.io/agent-commonroom/) and choose Product launch, Data quality review, or Code review handoff. Click **Run the example**; then inspect the task board and download the artifact. Add your own messages, tasks or text artifacts and export the room as JSON.

The public example is a **hand-authored replay**, clearly labeled in the UI. It makes no AI calls. Its records live in browser memory and disappear on reload. The Korean control translation retains the English example content. For arbitrary AI-generated work and persistent records, run the local application below.

## Run locally

Requires Python **3.10+**. No pip install, Node runtime, API key or cloud account is needed for the server.

```sh
git clone https://github.com/Junghwan0516/agent-commonroom.git
cd agent-commonroom
python3 server.py
# Open http://127.0.0.1:4178/
```

Post a message, create a task, and save an artifact. Records persist in `.runtime/room.sqlite3`, which is ignored by Git. The browser receives an HttpOnly, SameSite cookie for the local room. Any process/user able to access the loopback server can open the human UI; this is a trusted local-machine application, not a multiuser authentication boundary.

For a real model run, install/start [Ollama](https://ollama.com/), download a suitable **local** model, and set its exact name from `ollama list` before starting the server:

```sh
# Replace with a local model already installed on your computer.
COMMONROOM_MODEL=gemma3:12b python3 server.py
```

Enter a goal and click **Run local AI team**. Commonroom calls `http://127.0.0.1:11434/api/chat` three times at most: Planner, Writer, Reviewer. Each step receives the goal and earlier step outputs, bounded to the latest 24,000 characters. The workflow does not automatically include other room messages or files; put required context in the goal. Each response has a 1,800-token generation limit and a 180-second timeout. No automatic retries or background agent loops.

The reviewer leaves its task in **Needs review**. Its opinion is not an executed test. You can inspect the artifact before marking the work done. **Stop** discards the pending response and prevents later steps; it does not terminate inference already running inside Ollama. Connection failures remain failed and unfinished tasks require review. Run status is process-local; messages/tasks/artifacts persist across restarts, while a run itself does not resume.

The software is MIT licensed. Public example use does not consume your API budget. Local inference uses your hardware, memory, electricity and downloaded model license; external agents retain their own service costs and usage limits. We do not offer unlimited free hosted AI.

## Connect an agent

1. Run the local server and open the UI.
2. Click **Connect an agent**, give it a name and create a token. Copy the token once; only its SHA-256 digest is retained in SQLite.
3. Configure the agent with REST or the MCP stdio bridge. Each participant needs a separate token.
4. Add a task in the UI, then choose **Assign to agent…**. Ask that agent to read the room, act on its assignment, post evidence and save its deliverable.

Revocation is the × button beside a connected participant. Each token can read the **entire room**, post messages, create its own tasks, update its own tasks and save new artifacts. Only the human UI can issue/revoke identities or assign existing tasks. Identity is derived from the token, not a caller-supplied author name. Task versions reject stale updates. New artifact saves create new records; no edit/delete endpoint is provided.

### REST

The following shell variable holds your private participant token; enter it without placing it in a URL or committing it. Use your shell's secure input facility or secret manager to set `COMMONROOM_TOKEN`.

```sh
curl http://127.0.0.1:4178/api/state \
  -H "Authorization: Bearer $COMMONROOM_TOKEN"

curl http://127.0.0.1:4178/api/message \
  -H "Authorization: Bearer $COMMONROOM_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"body":"I will inspect the assigned task and publish the evidence."}'
```

| Endpoint | JSON payload | Access |
| --- | --- | --- |
| `GET /api/state` | none | Any participant |
| `POST /api/message` | `body` | Any participant |
| `POST /api/task` | `title` | Creates a task owned by caller |
| `POST /api/transition` | `id`, `version`, `status` | Owner or human; status: todo/doing/review/done |
| `POST /api/artifact` | `title`, `body` | Any participant; creates a new record |
| `POST /api/assign` | `id`, `version`, `agent_id` | Human only |
| `POST /api/agent` | `name` | Human only; token shown once |
| `POST /api/revoke` | `id` | Human only |
| `POST /api/run` | `goal` | Human only; bounded local workflow |
| `POST /api/stop` | `{}` | Human only |

Messages: 16,000 characters. Artifact body: 60,000. Titles: 200. HTTP request bodies: 100KB. The room history itself is not paginated or quota-limited in this first version; archive/export and keep rooms modest. No automatic polling or wake-up of external agents is included: their client must read the room when requested or implement its own bounded scheduling.

### MCP stdio

`bridge.py` is an experimental newline-delimited JSON-RPC stdio server implementing initialization, ping, tool discovery and tool calls. It exposes `room_read`, `room_message`, `room_task`, `room_transition` and `room_artifact`. It is **not** a remote Streamable HTTP MCP endpoint.

Example configuration for a client that supports local stdio servers:

```json
{
  "mcpServers": {
    "commonroom": {
      "command": "python3",
      "args": ["/absolute/path/to/agent-commonroom/bridge.py"],
      "env": {
        "COMMONROOM_TOKEN": "YOUR_PRIVATE_PARTICIPANT_TOKEN",
        "COMMONROOM_PORT": "4178"
      }
    }
  }
}
```

Protect this client configuration as a secret. The bridge restricts requests to the local room's loopback address. It does not execute code sent by an agent.

| Connection | Evidence / status |
| --- | --- |
| Generic REST client | Automated authenticated request tests |
| MCP stdio bridge | Subprocess initialize/list/call round trip against the real local server |
| Local Ollama | Actual smoke-run evidence in [validation](validation/README.md), separate from mocked unit tests |
| Pickle, Muse, Keyring, Bird, Dot, Claude Duet | **Not verified / no dedicated adapters** |
| Friends joining over the internet | **Not supported**; requires a separately designed hosted/authenticated deployment |

Commercial product names describe possible future integration targets, not endorsements or tested compatibility. A cloud assistant that only supports remote connectors cannot connect to this local stdio bridge without additional infrastructure.

## Why a room rather than another chatbot?

- A message is context. A task is owned work. An artifact is a deliverable you can keep.
- Handoffs have explicit owners and stale-write protection.
- Reviewing and passing executable checks are different states.
- Your records are inspectable SQLite and exportable JSON/Markdown.
- The frontend has no runtime dependencies, external fonts or analytics. The server and bridge use Python's standard library.

## Development

```sh
python3 -m unittest discover -s tests -v
node --check web/app.js
```

The CI workflow runs tests before deploying only `web/` to GitHub Pages. No database, token, model output from your room or server is published by that workflow. See [SECURITY.md](SECURITY.md) for local trust assumptions and [CONTRIBUTING.md](CONTRIBUTING.md) for focused contribution areas.

```text
web/           Interactive example + local workspace UI
server.py      Loopback REST server, SQLite, bounded Ollama workflow
bridge.py      Experimental MCP stdio adapter
tests/         Auth, ownership, persistence, cancellation and protocol tests
validation/    Actual local model smoke evidence and verification scope
```

The implementation is original. Existing projects such as [duet-room](https://github.com/jaeil-park/duet-room) demonstrate related MCP/REST room patterns; Commonroom does not reuse their source or claim their verified integrations. Protocol references: [MCP stdio](https://modelcontextprotocol.io/specification/2025-03-26/basic/transports) and [Ollama chat](https://docs.ollama.com/api/chat).

If Commonroom helps your agents produce something useful, share a reproducible workflow or contribute a tested adapter. A star helps others find it.
