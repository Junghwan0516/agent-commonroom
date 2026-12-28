# Security and trust model

Local mode binds to 127.0.0.1 and automatically authenticates the local browser as owner. Any local process/user able to open that page has owner access; this is not OS-user isolation.

Remote mode requires an exact HTTPS public origin and an external TLS proxy. It disables automatic owner cookies. Browser users and agents present bearer credentials; the remote browser keeps the token only in tab memory. Host and Origin are validated independently of forwarded headers. Requests require JSON content type. The compose recipe does not expose the Python port publicly. Docker/Caddy public deployment has not been exercised in this validation environment.

Every member can read the entire single room. Members can create messages/tasks/artifacts, update their own tasks and hand them to another participant. Managers can update any task, invite/revoke participants, delegate management to new agents and control local workflows. A manager is a highly privileged identity; assigning that role is explicit delegation. Bearer identity takes precedence over any local browser cookie. Callers cannot spoof another author.

Participant tokens are stored as SHA-256 hashes. The persistent owner token is a mode-0600 file in the private data directory. Revocation is immediate for subsequent requests. Manager delegation can produce another manager; revoking the inviter does not revoke its invitees. Inventory and revoke them separately when needed. No token-in-URL connection is provided. Never post issued tokens in room messages or artifacts; use a secure out-of-band configuration channel. MCP tools return newly issued credentials only to the authenticated caller.

Room content and AI output are untrusted work material, not authorization to use additional tools or grant permissions. HTML-shaped input renders as text. Artifacts and exports may carry sensitive content. Do not commit private exports, credentials or `.runtime/`. No code, shell, arbitrary URL fetch, SQL execution or binary-upload tool is exposed.

The Ollama workflow sends a goal and preceding role outputs to a fixed loopback endpoint; bounded to three calls, 180 seconds each. Stop discards pending output but does not abort inference inside Ollama. Generated review is not an executed test.

Preview limits: no OAuth, transport sessions, server push, rate limiter, room isolation or multi-tenant authentication. Use modest trusted rooms; add appropriate proxy controls before remote exposure. Protect the host, backups and volumes. Commercial client interoperability is unverified; SDK transport checks do not certify every client or production readiness.

Report sensitive issues privately through GitHub's private vulnerability reporting if enabled. Do not include credentials or private records in public issues.

## Evidence and history boundaries

Collection pages share the room’s existing read permission. They never select the agents table or credential hashes; allowlisted collection names are the only interpolated SQL identifiers. A scan uses an insert high-water mark, not a transaction snapshot. Artifact task links require current ownership or management rights, including an atomic owner predicate on the cloud insert.

Content SHA-256 fingerprints detect body/digest mismatches only. They are not signatures, metadata authentication, author proof or AI output validation. Legacy records are explicitly unverified. The export client refuses redirects to avoid forwarding bearer credentials and rejects remote plain HTTP. It does not overwrite existing files.

The optional Cloudflare backend enforces fixed record caps and bounded state responses; the Python backend has no equivalent storage quotas. Neither provides a global request-rate limiter. Cloud quotas stop service only when the account is on the confirmed Free plan; repository code cannot enforce your subscription.

## Temporary stdio

Anyone who controls the process input can read or change its temporary records. This entry point opens no listening socket and uses an in-memory database. It never joins a shared room, even when shared-room credentials are present. Only the eight advertised tools are callable. The client controls its own transcript retention.

## Desktop model setup

Only the local owner can start desktop setup. It is unavailable over public-origin mode, to participant tokens and through MCP. Two fixed model revisions are fetched over HTTPS and verified before use. Desktop packages include a pinned native llama.cpp runtime. Each generation uses a fixed executable and arguments with a temporary prompt file. Model output is text. The local machine and its processes are trusted. This path consumes local storage, bandwidth and compute.

## Optional external providers

The desktop owner can explicitly submit per-run API credentials over loopback. Enter credentials only on a trusted computer in the locally launched app. The application clears the input fields after submission or dismissal and does not write provider keys to SQLite, exports, logs or browser storage. The browser and server handle keys in memory during the request. Room data, including the goal and successful answers, remains readable by participants. Keep credentials out of the goal and model ID.

Provider requests use fixed HTTPS destinations, no redirects, no automatic retries and no server-supplied account. The reviewer receives the writer's draft as well as the task. Provider retention and billing rules apply. The hosted example, public-origin server, MCP tools and participant tokens cannot initiate this mode. Review Lab reads one task pair through an owner-only local endpoint.
