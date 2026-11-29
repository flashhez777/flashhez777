# FLASH Telemetry Worker

The telemetry service uses **Cloudflare Workers + D1**. D1 is SQLite-compatible; the Wrangler local runtime persists its D1 emulator as local SQLite state. Production data lives in the managed D1 database, not in a SQLite file committed to Git.

## Quick start

Requirements: Node.js 20+, npm, a Cloudflare account, and a GitHub token for the selected GitHub instance.

```bash
npm install
npm run db:local:apply
npm run dev
```

For authenticated local polling, create `.dev.vars` in the `worker/` directory (this file is ignored by Git):

```dotenv
GITHUB_USERNAME=flashhez777
GITHUB_API_TOKEN=YOUR_READ_ONLY_GITHUB_TOKEN
GITHUB_API_URL=https://api.github.com
GITHUB_WEB_URL=https://github.com
GITHUB_ALLOWED_OWNERS=flashhez777
SYNC_NODE_ID=flashhez777-local
SYNC_PEERS=[]
```

Do not commit `.dev.vars`. For local webhook/federation testing, also set the required webhook and sync secrets through Wrangler local secret configuration or your local environment.

Local Wrangler state is persisted under `.wrangler/state` and is ignored by Git. The local Worker uses the same SQL migrations as production.

For deployment, configure the variables and secrets described below, then run:

```bash
npm run setup
```

The bootstrap provisions or reuses the D1 database, applies pending migrations, stores secrets through Wrangler, and deploys a one-minute Cron Trigger. It writes the webhook secret to `.secrets.local` with restricted local file permissions; that file is ignored by Git.

## Cinematic command dashboard

The Worker serves a self-contained command environment at `/` and `/dashboard`. Its visual language is inspired by high-end real-time game interfaces: layered atmospheric lighting, a metallic core illustration, depth-aware surfaces, a live topology view, and a historical signal chart.

The interface is implemented in `src/dashboard.js` and uses browser-native Canvas, SVG, CSS transforms, and the existing Worker JSON endpoints. It has no third-party runtime CDN, external font dependency, or image-host dependency. The dashboard refreshes its view every five seconds; the collector itself remains on the configured one-minute Cron Trigger, and GitHub webhook delivery can add event-driven updates.

The topology distinguishes the local GitHub API → Worker → D1 data path from remote federation peers actually observed by the receiving node. It does not invent remote nodes when federation is unconfigured. Historical charts use stored snapshot records from `/api/v1/history`; the event stream and health indicators use `/api/v1/telemetry`.

The HTML route sends a restrictive Content Security Policy, same-origin API access, anti-framing headers, and no-referrer policy. The UI also respects `prefers-reduced-motion`, pauses the ambient animation when the tab is hidden, and uses text-only DOM insertion for event and peer data.

## Storage model

| Table | Purpose |
|---|---|
| `telemetry_snapshots` | Historical profile/repository metric snapshots |
| `telemetry_events` | Normalized, deduplicated repository activity |
| `webhook_deliveries` | GitHub webhook delivery idempotency |
| `service_state` | Collector checkpoints and health state |
| `sync_outbox` | Durable per-peer event replication queue |
| `sync_peer_state` | Per-peer send health and retry state |
| `sync_nodes` | Nodes that have sent authenticated batches |
| `sync_batches` | Inbound batch idempotency and retention |

Migrations are append-only and numbered. Add a new migration rather than editing one that may already have run on a deployed D1 database.

## GitHub instance configuration

Default GitHub.com values:

| Variable | Value |
|---|---|
| `GITHUB_USERNAME` | `flashhez777` |
| `GITHUB_API_URL` | `https://api.github.com` |
| `GITHUB_WEB_URL` | `https://github.com` |
| `GITHUB_ALLOWED_OWNERS` | Comma-separated repository owners allowed to send webhooks/sync events |
| `SYNC_NODE_ID` | Unique name for this Worker node |
| `SYNC_PEERS` | JSON array of HTTPS peer Worker root URLs; default `[]` |
| `WORKER_NAME` | Unique Cloudflare Worker resource name; default `flash-live-telemetry` |
| `D1_DATABASE_NAME` | Unique D1 database name; default `flash-live-telemetry` |

For a GitHub Enterprise Server node, set `GITHUB_API_URL` to its REST API base (commonly `https://HOST/api/v3`) and `GITHUB_WEB_URL` to its web origin. Use a separate Worker deployment and a suitable GitHub token for each distinct GitHub server. Do not mix tokens between instances.

Secrets:

- `GITHUB_API_TOKEN`: read-only token for the configured GitHub instance. It is not granted repository write permissions by this service.
- `GITHUB_WEBHOOK_SECRET`: HMAC secret configured on each repository webhook pointing to this Worker.
- `SYNC_SHARED_SECRET`: optional high-entropy secret shared only by the Worker nodes that are allowed to federate.

## Federation / network sync

Federation is optional. It is disabled when `SYNC_PEERS` is empty.

To connect multiple Worker nodes in the same Cloudflare account, give each deployment a unique `WORKER_NAME` and `D1_DATABASE_NAME`. These default to `flash-live-telemetry` for the primary node.

To connect multiple Worker nodes:

1. Deploy each node with a unique `SYNC_NODE_ID`, `WORKER_NAME`, and `D1_DATABASE_NAME`.
2. Give the nodes the same high-entropy `SYNC_SHARED_SECRET`; store it as a Worker secret, never a plain variable.
3. Set `SYNC_PEERS` on each node to a JSON array containing the other nodes' HTTPS root URLs. Use reciprocal peer lists for bidirectional replication.
4. Set `GITHUB_ALLOWED_OWNERS` on each receiving node to the comma-separated repository owners it should accept.
5. Configure the repository webhooks for each GitHub instance to deliver to its corresponding Worker.

A node queues locally collected events in `sync_outbox`. The one-minute Cron Trigger sends batches to each peer using an HMAC-SHA256 signature over the timestamp and exact request body. Receivers reject stale signatures (five-minute window), oversized batches, unknown event types, and repositories outside their owner allow-list. Event keys and batch IDs make retries idempotent. Failed sends use exponential backoff; the dashboard and `/health` expose peer status, pending events, and known nodes.

Replicated events are not re-forwarded, preventing peer loops. Profile/repository metric snapshots remain local to the node that polled that GitHub instance; the federation layer replicates normalized activity events. A separate node can still expose its own metrics and its combined event timeline.

**Federation is not automatically enabled by the first deployment.** For a single GitHub.com Worker, leave peers empty and the service runs normally. To connect more servers, deploy the additional nodes and set their peer variables and shared secret.

## Webhook coverage

Configure a GitHub webhook on every repository whose activity should arrive with event-driven latency. Use:

- Payload URL: `https://YOUR-WORKER.workers.dev/webhooks/github`
- Content type: `application/json`
- Secret: `GITHUB_WEBHOOK_SECRET`
- SSL verification: enabled

Supported events: push, pull request, issues, issue comments, releases, create, delete, stars, forks, and workflow runs. The public GitHub Events API is also polled as a delayed discovery fallback, but GitHub may delay or truncate that feed. Webhooks are what provide per-repository event delivery between polls.

## Service API

| Route | Purpose |
|---|---|
| `/` | Responsive live control-room dashboard |
| `/health` | Collector freshness, errors, federation state, and pending queue |
| `/api/v1/telemetry` | Latest metrics, event trace, and seven-day push chart |
| `/api/v1/events?limit=50` | Recent normalized events |
| `/api/v1/history?limit=120` | Metric history |
| `/dashboard.svg` | Dynamic monochrome SVG |
| `/webhooks/github` | Signed GitHub webhook receiver |
| `/api/v1/sync` | Signed server-to-server replication endpoint |

## Operational limits

- Profile/repository polling target: once per minute.
- Public Events API refresh target: once every five minutes.
- Dashboard refresh target: every five seconds.
- Watchdog: GitHub Actions probes `/health` every five minutes after `TELEMETRY_WORKER_URL` is configured.
- Metric retention: 30 days; normalized event, webhook delivery, and batch retention: 90 days; delivered outbox entries are pruned after 14 days.
- Repository discovery is capped at 1,000 owned repositories per node.
- Webhook delivery and scheduled invocations are not guaranteed instantaneous. Cloudflare plan quotas, D1 limits, GitHub rate limits, and the availability of the configured hosting account apply.

No service can promise 100% uptime. The collector records stale/degraded state, retains events in the outbox until a peer acknowledges them, and retries transient peer failures.
