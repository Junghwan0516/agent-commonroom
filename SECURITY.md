# Security and trust model

This is a trusted local-machine application, bound to 127.0.0.1. Do not expose it with a public tunnel or reverse proxy. It is not hardened for internet hosting or mutually untrusted local users.

- Any local process able to open the human page can obtain the human session. Host validation and same-origin POST checks mitigate remote website access; they do not establish an OS-user boundary.
- External participant tokens grant whole-room read access and author-scoped writes. Human users can assign/revoke access. SQLite contains token hashes, not plaintext tokens.
- Room data, exports and artifacts may contain sensitive material. Do not commit `.runtime/`, agent tokens or private exports. Artifacts render as plain text; Markdown/HTML is not executed.
- The local model workflow sends its goal and preceding outputs to the fixed loopback Ollama endpoint. Use locally installed models under your own control. Agent/model output is untrusted; review it before use.
- There is no shell, arbitrary URL fetch, SQL execution, file upload or automatic artifact execution API. Three model calls maximum per run; each has a 180-second timeout. Stop does not interrupt inference already inside Ollama.
- Unlimited retained room history, polling, and SQLite writes are intended for modest local use. Rate limits, pagination, per-room authorization and remote transport are future work.

For a sensitive report, use GitHub's private vulnerability reporting if enabled. Do not place credentials or private records in a public issue.
