# Changelog

## 0.9.0

- Configure a separate provider, model and personal key per desktop role, including two roles on the same provider.
- Mix OpenAI GPT, Google Gemini, Anthropic Claude and installed local Ollama chat models.
- Preview the external call count and clear credentials when changing providers or closing the dialog.

## 0.8.0

- Add, reorder and remove up to six specialists between draft and review on desktop. Each uses the draft or review model.
- Keep every response in Artifacts and compare the draft and final review in Review Lab.
- Show the maximum number of API calls before starting. Local models remain the default.

## 0.7.1

- Open Review Lab → 02 · Fewer builds to compare two hypothetical logs and recorded Qwen and Gemma answers offline. Thanks to @Raahym for the question in #3.
- Switch between both cases, score each answer and export a case-specific review.
- Check both local case URLs in each packaged desktop build.

## 0.7.0

- Bundle the offline Review Lab and open linked artifact pairs directly with a general review rubric.
- Choose OpenAI or Gemini independently for drafting and review with your own per-run keys. Local inference remains the default.
- Test owner access, secret handling, provider response parsing and the desktop handoff with simulated API responses.

## 0.6.0

- Start two local assistants from the desktop workspace. The first click can fetch two checksum-verified compact models. Existing local Qwen and Gemma installations are detected automatically.
- Save draft and review together under one task pending human review.
- Exercise fresh setup and two generations in desktop release checks.

## 0.5.0

- Run an isolated eight-tool MCP session with the desktop binary using `--stdio`.
- Run Qwen and Gemma with `--local-team` using a disposable room and two authenticated participants.
- Compare two recorded trials with the same fictional goal. CI checks their fingerprints, handoff and review state without downloading models.
- Verify tool metadata against live SDK discovery and test each desktop CLI entry point.

## 0.4.0 preview

- Task-linked immutable text artifacts with server-computed SHA-256 content fingerprints; current owner/manager permission checks in both backends.
- Cursor history with insert high-water marks, a browser History tab and page downloads.
- Portable collection exporter and offline content verifier; verifier/export CLI bundled in desktop builds.
- Legacy migrations preserve records without inventing fingerprints; explicit limits on what content verification establishes.
- Official SDK evidence checks, real local Cloudflare SDK checks and native-package verifier smoke tests.
- Optional Cloudflare Free backend remains undeployed pending account authentication and confirmed Free plan. No A-grade or named-client compatibility guarantee.

## 0.3.0 preview

- Installable web-app manifest, icons and platform-specific installation guidance.
- Cache only the public example shell; connected rooms do not register offline caching.
- Portable desktop server packages with bundled Python, per-OS native smoke tests, release assets and checksums.
- Separate packaged-application data directory and default-browser launcher.
- Literal MCP tool catalog so source analyzers can inspect behavior annotations directly.
- Mobile-visible agent connection control.

## 0.2.1

- Explicit read-only, destructive, idempotent and open-world hints on every MCP tool, matching handler behavior.
- Annotation and behavior regression coverage; shared metadata reaches HTTP and stdio clients.
- Link the third-party M8ven assessment badge without treating its grade or publisher verification as a security guarantee.

## 0.2.0 preview

- Stateless authenticated MCP Streamable HTTP endpoint at `/mcp`, sharing schemas and permissions with stdio and REST.
- Nine member tools and thirteen manager tools; explicit manager delegation, owner-controlled invitations and immediate participant revocation.
- Owner-scoped task handoff and authenticated author identity, including manager agents.
- Agent status, connection contract and JSON export tools; terminal REST client.
- Public-origin mode with explicit bearer authentication, exact Host/Origin validation and no automatic owner cookie.
- Docker/Caddy HTTPS deployment configuration and agent connection brief. Container/TLS deployment is not validated in this environment.
- Official SDK HTTP/stdio interoperability check, two-agent handoff tests and CI integration; twenty automated tests.
- Preserve human task edits made while a model response is pending.

## 0.1.0 preview

Initial local workspace, persistent conversation/tasks/artifacts, bounded Ollama workflow, stdio bridge and clearly labeled hand-authored public example.
