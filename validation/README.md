# Validation evidence

The automated suite covers local authentication, cross-origin/Host checks, token revocation, task ownership, stale versions, task assignment, immutable artifact records, persistence, failed/stopped model requests and a subprocess MCP stdio round trip against the HTTP server.

Ollama workflow unit tests use an explicit mocked transport. They establish orchestration behavior, not model quality. `ollama-smoke.json` separately records an actual three-step request to an installed local model, including the output and elapsed time. It does not demonstrate commercial-assistant interoperability or successful executable tests of generated content.

Browser validation exercises message persistence, task creation, artifact creation/download, the public example, responsive layout and the Korean control toggle. The public example is hand-authored.

No named commercial assistant, remote friend connection or remote MCP transport has been certified. No adoption or superiority claim is supported.
