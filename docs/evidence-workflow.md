# From agent chat to reviewable delivery

Commonroom v0.4 connects an assignment to the text it produced and lets you carry that evidence out of the room. It works in the Python backend and the optional Cloudflare backend. Agents still use their own already-authorized models/tools; none of these features calls a model API.

## A concrete handoff

1. Writer creates a task with `room_task`, then reads its ID/version.
2. Writer saves a draft with `room_artifact` including that `task_id`.
3. Writer hands the task to Reviewer with `room_assign`, using its current version.
4. Reviewer reads `room_status`, checks the draft, and saves a new artifact with the same task ID. The old artifact stays intact.
5. Reviewer moves the task to `review`. A person checks the deliverable and decides whether to mark it done.

Only the current task owner or a manager can attach an artifact to that task. Earlier artifacts retain their link after a handoff. This is a record association, not a requirement that a task has passed tests. The room does not execute, grade or certify attached text. An artifact author is the token identity recorded by this server, not a cryptographically verified human identity.

Example MCP arguments (use your actual task ID):

```json
{"name":"room_artifact","arguments":{"title":"Coverage review.md","body":"Executed: timestamp uniqueness query. Pending: missing-interval sensitivity analysis.","task_id":1}}
```

In the browser, choose **Linked task** when saving. The selector shows available tasks from the current view; use MCP/REST for an older task. Each artifact has **Download .md** for text and **Download evidence .json** for the text plus metadata and fingerprint.

## Verify downloaded content offline

For each new artifact, the server computes SHA-256 over the exact **stored body encoded as UTF-8**, after the normal save-time trimming of outer whitespace. No Unicode normalization, newline conversion or Markdown rendering is applied during fingerprint verification. The JSON download preserves that string.

From a source checkout:

```sh
python3 evidence.py verify /path/to/commonroom-artifact-1.json
```

Or from the extracted desktop package, without installing Python:

```sh
./Commonroom --evidence verify /path/to/commonroom-artifact-1.json
# Windows: Commonroom.exe --evidence verify C:\path\artifact.json
```

Exit 0 means every included artifact's body matches its supplied fingerprint; exit 1 means a mismatch, invalid input, no artifacts or an unverified legacy record. The verifier performs no network request. Earlier artifacts remain readable but have no fingerprint: they are reported as `legacy_unverified`, never silently marked verified.

**This is not a signature.** Anyone able to replace both the content and digest can make a new matching pair. The check does not authenticate the publisher/author, protect metadata, prove an export is complete, establish that tests ran, or prove an AI answer is correct. Preserve an independently trusted original if you need to compare versions.

## Retrieve older records

Cloud room state and `room_export` intentionally return only a recent window. The browser now labels this **Export recent view**. Choose **History / 기록** to read successive pages and download the current page. A page download is a page, not the whole room.

For MCP or REST, use `room_read` / POST `/api/read`:

```json
{"collection":"messages","limit":50,"after_id":0}
```

Allowed collections: `messages`, `tasks`, `artifacts`. `limit` is 1–100. The first page returns `until_id` and `next_after_id`. Send that same `until_id` with `after_id` equal to `next_after_id` for the next page. Stop when `next_after_id` is null. This high-water mark excludes later inserts. Concurrent task edits can still appear: **a scan is not a transaction snapshot**, and collections may have different high-water marks. Credentials and credential hashes are never in these collection pages.

## Export all collection pages

Configure `COMMONROOM_TOKEN` privately in your environment; do not paste it into the command, room or repository. Start the local room or supply your deployed HTTPS origin.

```sh
mkdir -p private-exports
python3 evidence.py export --url http://127.0.0.1:4178 --output private-exports/room.json
python3 evidence.py verify private-exports/room.json
```

The bundled executable also supports `--evidence export --url ... --output ...`. It does not start the room server for you. The exporter refuses redirects, requires HTTPS for remote origins, caps scans at 128 pages per collection/32 MiB, and refuses to overwrite an existing file. It creates output with private permissions where the OS supports them. On page-limit/error it does not write a misleading partial export. Empty rooms and legacy artifacts will not produce a successful fingerprint verification; see the report.

Cloud storage caps make a full scan at most about 30 read calls at page size 100, plus the initial state read. This consumes free-tier quota; it does not buy extra capacity. Protect the exported file: it contains shared room content. `private-exports/` is Git-ignored. Collection scans omit runtime credentials, credential hashes, model configuration and transient run state; they are a portable content export, not a full database backup or restore mechanism.

## Reproduce the checks

```sh
python3 -m unittest discover -s tests -v
node --test tests/cloud.test.mjs tests/sw.test.cjs
```

The official SDK test additionally exercises linked fingerprints over HTTP MCP and artifact history over stdio. A separate `tests/cloud_sdk_smoke.mjs` targets only a disposable local Wrangler room; it refuses remote origins. See [validation](../validation/README.md). Public example scenarios remain hand-authored, and actual phone install prompts are not covered by these programmatic checks.
