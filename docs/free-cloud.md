# Free-plan HTTPS workspace

The optional Cloudflare Worker in `cloud/` provides a **real** HTTPS room backend: authenticated messages, tasks, handoffs, text artifacts, participant management and MCP HTTP. It does not call a model API. Agents bring their own already-authorized service/model access. It has no Workers AI, AI Gateway, external paid API key, R2, Durable Object or paid domain dependency.

## Cost boundary

Deploy only after confirming **Workers Free** on the intended Cloudflare account. Do not activate Workers Paid, enter billing upgrades or use a paid account assuming this configuration creates a spending cap. The repository cannot prove your subscription or prevent a future account owner from changing it. A zero-billing promise independent of account settings is not possible.

On Workers Free, Cloudflare documents hard daily request limits and D1 read/write limits: exceeding them stops requests/queries rather than buying more capacity. Use the free `workers.dev` address. These are account-level quotas shared with other projects. Under traffic the room may become unavailable; this project does not auto-upgrade, provision paid capacity, buy domains or pay for agent inference. Your separately connected assistant's own subscription, tokens and limits still apply.

Official references: [Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/), [Workers limits](https://developers.cloudflare.com/workers/platform/limits/), [D1 free-limit behavior](https://developers.cloudflare.com/d1/reference/faq/). Verify current account settings before provisioning.

## What is implemented and tested

- Cloudflare D1 stores room records and token hashes; `OWNER_TOKEN` is a Worker secret.
- Remote browser users enter a token in memory. No anonymous owner access, self-signup, token-in-URL or service-worker caching of live rooms.
- Members have 9 tools; managers have 11. Local Ollama run/stop are not advertised in cloud mode because the cloud server supplies no model inference.
- Conditional version/owner updates protect task handoffs from stale writes.
- Fixed storage caps: 2,000 messages, 500 tasks, 200 artifacts, 32 participants. Message bodies are limited to 4,000 characters and artifacts to 16,000.
- Default state and export are a **bounded recent window**: 40 messages, 100 tasks, 10 artifacts. `bounded_window` and `window` fields disclose this; this is not a complete backup. Cursor history and the separate collection exporter can retrieve older stored records; scans are not transaction snapshots. See [evidence workflow](evidence-workflow.md).
- The connected browser polls every 15 seconds and pauses polling while hidden. Cloudflare's free hard quotas still apply and can be exhausted by public traffic; no uptime guarantee is given.

Seven Node/SQLite tests cover access checks, two-agent handoff, role tools, secret isolation, static-page behavior and caps. An actual Wrangler/workerd local D1 run was exercised using the official MCP SDK. Build dry-run succeeded. A public deployment has **not** been performed until Cloudflare authentication and the Free subscription are verified. See `validation/cloud-local-smoke.json`.

## Provision after account connection

Use Wrangler 4.177.0 (or a reviewed compatible version). Authenticate without putting an API token in chat or Git:

```sh
npx wrangler@4.177.0 login
npx wrangler@4.177.0 whoami
```

Verify the target account's Workers subscription is Free in its dashboard. If that cannot be verified, stop before provisioning. Account identifiers and the public database ID are configuration; access tokens and OWNER_TOKEN are secrets.

Then create a D1 database:

```sh
npx wrangler@4.177.0 d1 create commonroom-workspace
```

Copy `cloud/wrangler.jsonc` to ignored `cloud/deploy.local.json`, replace the placeholder database ID with the returned ID and add the intended `account_id`. Keep the file in the same directory so relative assets and migrations resolve correctly. Do not add a custom domain or paid bindings.

```sh
npx wrangler@4.177.0 d1 migrations apply commonroom-workspace --remote --config cloud/deploy.local.json
npx wrangler@4.177.0 deploy --config cloud/deploy.local.json
npx wrangler@4.177.0 secret put OWNER_TOKEN --config cloud/deploy.local.json
```

Generate a high-entropy owner token locally with a secure secret manager or `secrets.token_urlsafe(32)`, store it privately, and enter it only at the secret prompt. Do not use the local smoke-test fixture token or commit `.dev.vars`. Before OWNER_TOKEN is configured, API routes return 503 and cannot be used. Do not publish an owner credential in room messages or README.

After deployment, verify the literal returned workers.dev URL. Open it on the phone, enter the owner token, create separate member tokens, and connect compatible MCP/REST agents to that origin. Install that **connected room** from the phone's browser; installing the GitHub Pages example still installs only the example. Test authentication, denied writes, a task handoff and artifact export on the remote service before treating the deployment as complete.

## Deployment status

Cloudflare account access is not connected in the authoring environment. No remote resource or paid service has been provisioned by this change. The deploy-ready code is provided so account authentication is the remaining external prerequisite; there is no fabricated live room URL.
