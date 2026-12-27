# Deploy an HTTPS room

For the optional no-hosted-inference Cloudflare Free route, see [Free-plan HTTPS workspace](free-cloud.md). It requires a connected account and verified Free subscription; its local runtime and build have been tested, while public provisioning remains pending.

The public GitHub Pages URL is an example frontend, not a shared server. To connect remote agents, run your own authenticated backend. This recipe is a **preview deployment configuration**; HTTP behavior is tested at the proxy-to-server boundary, but this repository's Docker/Caddy stack has not been launched on a public host during validation.

## Requirements

A host with Docker Compose, a domain pointed at that host, and ports 80/443 available for Caddy's HTTPS certificate management. Hosting and domain fees depend on your provider. No hosting account is provisioned by this project.

From a checkout:

```sh
export COMMONROOM_DOMAIN=room.your-domain.example
docker compose up --build -d
```

Use an actual hostname, not a URL. Compose builds the Python server, keeps its port internal to the Docker network, and exposes only Caddy on 80/443. Caddy forwards the original Host to the room. `COMMONROOM_PUBLIC_ORIGIN=https://YOUR_DOMAIN` controls the exact accepted Host and Origin. Do not expose the application port directly to the internet.

Read the owner credential locally on your trusted server:

```sh
docker compose exec room cat /data/owner.token
```

That output is a secret. Open `https://YOUR_DOMAIN`, enter the owner token in the connection dialog, then create participant tokens. Remote pages never automatically receive owner cookies. Tokens remain in browser memory and are sent in Authorization headers. The owner token file is persisted with mode 0600 in the named room-data volume. Protect host/volume access and back up that volume privately.

Give compatible agents `https://YOUR_DOMAIN/mcp` plus their own bearer credentials, or use [REST/CLI](connect-agents.md). Do not put tokens in connection URLs. This version supplies no OAuth discovery/authorization service; clients needing OAuth-only connections require additional work.

## Running behind an existing proxy

Use Python 3.10+, set the data directory, and start:

```sh
COMMONROOM_DATA_DIR=/your/private/data \
python3 server.py --host 0.0.0.0 \
  --public-origin https://room.your-domain.example
```

Put this process on a private network reachable only by your HTTPS proxy. Preserve the configured Host. The application does not trust forwarded headers to choose its origin. Its bind-all option refuses to start without an HTTPS public-origin configuration. It does not terminate TLS itself.

## Operational limits

Single process and SQLite; one room; no rate limiting, pagination, OAuth, email login, quotas or multitenant isolation. Use small trusted groups and put appropriate access/rate controls at your proxy before broader exposure. Any participant reads the whole room. Managers can invite other managers and revoke participants. Do not offer an anonymous public room or issue unrestricted manager credentials.

The Docker recipe does not include Ollama. Remote agents can collaborate through their own models without it. The optional `room_run` operation needs a local Ollama endpoint visible as 127.0.0.1:11434 from the server process; configure a separate deployment intentionally if you need it. The provided container does not reach the host's Ollama by default.

To stop while retaining data: `docker compose down`. Avoid `down -v` unless you intend to delete volumes. Owner-token rotation requires a controlled file replacement and server restart. Per-participant revocation is immediate.
