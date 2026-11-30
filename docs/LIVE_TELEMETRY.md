# FLASH / Live Telemetry

A compact observability stack for the FLASH GitHub profile. It has three layers:

1. **GitHub Actions snapshot** — the existing scheduled workflow updates the committed SVG/JSON fallback.
2. **Worker + SQLite-compatible D1** — a one-minute event-driven collector with a persistent history database, webhook ingress, dashboard, and health API.
3. **Optional peer federation** — authenticated Worker-to-Worker replication for normalized events across separate GitHub instances or server deployments.

Cloudflare Workers execute at the edge; this is not a permanent process running in a loop. Cron Triggers schedule collection. Webhooks deliver events between polls. The dashboard refreshes its API view every five seconds.

## Data flow

```mermaid
flowchart LR
  GH[GitHub.com / GHES] -->|REST API poll| W[Telemetry Worker]
  GH -->|Signed webhooks| W
  W -->|SQLite-compatible SQL| D[(Cloudflare D1)]
  W -->|HMAC event batches| P[Peer Workers]
  P -->|Deduplicated events| PD[(Peer D1)]
  D --> H[Dashboard / JSON / SVG / Health]
  PD --> H2[Peer Dashboard / API]
  A[GitHub Actions watchdog] -->|5-minute health probe| H
```

D1 uses SQLite-compatible SQL. Wrangler's local D1 runtime persists local state as SQLite, while production data is stored in the managed D1 database. The source of truth is the database, not a checked-in database file.

## What it tracks

- Public profile followers, public repository count, and following count.
- Stars and forks across owned public repositories (up to 1,000 per node).
- Public event feed activity and configured repository webhook events.
- Pushes, pull requests, issues, issue comments, releases, branches/tags created or deleted, stars, forks, and workflow runs.
- Seven-day activity totals, latest activity, source timestamps, health, and historical metric snapshots.
- Peer node status, pending replication events, and authenticated inbound batches when federation is enabled.

The service is public-data-only by default. It does not collect private repository activity, private account data, credentials, or message content. Webhooks and replicated events are restricted by the configured repository-owner allow-list.

## API

| Route | Purpose |
|---|---|
| `/` | Responsive monochrome control-room dashboard; five-second refresh |
| `/health` | Collector freshness, errors, database-backed state, peer status and queue depth |
| `/api/v1/telemetry` | Current metrics, latest events, seven-day push chart and federation state |
| `/api/v1/events?limit=50` | Recent normalized event trace |
| `/api/v1/history?limit=120` | Historical metric snapshots |
| `/dashboard.svg` | Dynamically rendered monochrome SVG |
| `/webhooks/github` | HMAC-SHA256 authenticated GitHub webhook receiver |
| `/api/v1/sync` | GET: unified API manifest/status · POST: HMAC-SHA256 peer batch receiver |
| `/api/v1/sync/manifest` | Versioned FLASH Sync API contract and pipeline map |
| `/api/v1/sync/status` | GitHub source freshness, D1 counts, latest run and peer state |
| `/api/v1/sync/runs?limit=20` | Recent Cron/manual orchestration history |
| `/api/v1/sync/run` | Bearer-authenticated full GitHub collection and peer dispatch trigger |

### Unified FLASH Sync API

FLASH Sync is the orchestration layer across every implemented telemetry component:

```mermaid
flowchart TD
  GH[GitHub REST profile + repositories] --> ORCH[FLASH Sync orchestrator]
  WH[Signed GitHub webhooks] --> EVT[Normalized event pipeline]
  ORCH --> EVT
  EVT --> DB[(SQLite-compatible D1)]
  DB --> OUT[Durable peer outbox]
  OUT --> PEER[HMAC-authenticated Worker peers]
  ORCH --> RUNS[sync_runs / execution lock]
  DB --> UI[Fallen Angel desktop / API / SVG]
  WATCH[GitHub Actions watchdog] --> HEALTH[Health + sync status]
```

The versioned contract is exposed by `GET /api/v1/sync/manifest`; `GET /api/v1/sync` combines the contract with current status. The complete route/request/authentication schema is also published as the repository's [OpenAPI 3.1 contract](../worker/openapi.yaml), and CI validates its required routes and security schemes. `GET /api/v1/sync/status` reports the latest successful collection, freshness of GitHub data sources, webhook receipt, D1 record counts, pending outbox depth and federation state. `GET /api/v1/sync/runs` exposes the recent orchestration history.

A full manual run is started with `POST /api/v1/sync/run` using `Authorization: Bearer FLASH_SYNC_API_TOKEN`. An optional `Idempotency-Key` prevents a client retry from launching a duplicate. Manual requests have a 30-second cooldown and share a database execution lock with the Cron collector. Run outcomes, source statuses, duration and peer queue counts are persisted in the new `sync_runs` table. The `sync_locks` table prevents concurrent collection runs on one D1 database. Run/idempotency history is retained for 90 days.

The existing `POST /api/v1/sync` route remains the separate HMAC-SHA256 peer receiver. Do not reuse the manual bearer token as the federation secret: peer authentication uses `SYNC_SHARED_SECRET`, while GitHub webhook authentication uses `GITHUB_WEBHOOK_SECRET`.

For GitHub Actions deployment, add repository secret `FLASH_SYNC_API_TOKEN` (generate a high-entropy value with `openssl rand -base64 48`). The bootstrap stores it as a Worker secret. In local interactive setup, a token is generated automatically when the environment variable is absent and saved to the permission-restricted `worker/.secrets.local`. Never commit that file or expose the token in dashboard source code.

All public API/dashboard responses are sent with no-store caching headers. The federation receiver (`POST /api/v1/sync`) requires the shared secret, checks a five-minute timestamp window, caps body size and event count, validates event types and repository ownership, deduplicates batches and event keys, and only marks outbound events delivered after a valid peer acknowledgement.

## Deploy the primary GitHub.com node

**One-time credential authorization is required.** In GitHub repository **Settings → Secrets and variables → Actions**, add:

**Required repository secret**
- `CLOUDFLARE_API_TOKEN`: account-scoped Cloudflare API token with **Workers Admin**, **D1 Edit**, and **Account Settings Read** on the target account. Workers Admin is needed when the bootstrap must create the Worker; D1 Edit allows the bootstrap to find/create the database and apply migrations. Account Settings Read enables safe account discovery when no account ID is configured.

**GitHub polling secret**
- `PROFILE_GITHUB_TOKEN` (recommended): a long-lived token issued by `flashhez777`. The deploy workflow prefers this token for the Worker and the profile snapshot. It must authenticate as the profile owner for GitHub to return the true follower/following totals when the profile's privacy setting otherwise masks them.
- `TELEMETRY_GITHUB_API_TOKEN` (fallback): a separate long-lived GitHub token for Worker polling. It can replace `PROFILE_GITHUB_TOKEN` for service deployment, but the follower card will remain hidden unless it authenticates as `flashhez777`.

The deploy bootstrap creates random webhook and FLASH Sync secrets when their matching GitHub secrets are absent. For webhook registration and manual API access that you need to know in advance, set `GITHUB_WEBHOOK_SECRET` and `FLASH_SYNC_API_TOKEN` explicitly before deployment.

**Optional repository variable**
- `CLOUDFLARE_ACCOUNT_ID`: set this when your Cloudflare token can access multiple accounts or does not have Account Settings Read. If omitted, the bootstrap queries Cloudflare and selects the account only when exactly one account is returned. It never silently chooses the first of multiple accounts.

Then run **Actions → Deploy FLASH Live Telemetry → Run workflow** on `main`. The workflow provisions or reuses the D1 database, applies all numbered migrations, stores secrets through Wrangler, and deploys the Worker with a one-minute Cron Trigger. It does not commit credentials.

After deployment:
1. Copy the Worker root URL from the successful deployment log.
2. Set repository Actions variable `TELEMETRY_WORKER_URL` to that root URL (no trailing slash).
3. Add a GitHub webhook to each repository to be monitored, targeting `WORKER_URL/webhooks/github`, using `application/json`, the same webhook secret, and SSL verification.
4. Open `WORKER_URL/health` and confirm a successful first sync.
5. The separate `Watch FLASH Live Telemetry` workflow will then run five-minute probes against `/health`, the FLASH Sync manifest, and `/api/v1/sync/status`, validating collector freshness, API version, critical GitHub source status, node identity and manual-trigger configuration.

Until Cloudflare credentials and webhook configuration are completed, the Worker is deployable source, not a live service. The GitHub Actions snapshot remains the active profile fallback.

## Add other GitHub servers / peer nodes

Each distinct GitHub.com or GitHub Enterprise Server instance gets its own Worker deployment and D1 database. When multiple nodes share one Cloudflare account, set distinct `WORKER_NAME` and `D1_DATABASE_NAME` values as well as a unique `SYNC_NODE_ID` for each one. Configure these Worker variables:

| Variable | Purpose |
|---|---|
| `GITHUB_USERNAME` | Account to poll on this instance |
| `GITHUB_API_URL` | REST API base; GitHub.com default is `https://api.github.com`; GHES commonly uses `https://HOST/api/v3` |
| `GITHUB_WEB_URL` | Web origin used to identify the GitHub instance |
| `GITHUB_ALLOWED_OWNERS` | Comma-separated repository owners allowed to send webhook/sync events |
| `SYNC_NODE_ID` | Unique node identifier |
| `SYNC_PEERS` | JSON array of other Worker root URLs; leave as `[]` for a standalone node |
| `WORKER_NAME` | Unique Cloudflare Worker resource name; defaults to `flash-live-telemetry` |
| `D1_DATABASE_NAME` | Unique D1 database name; defaults to `flash-live-telemetry` |

Add the optional Worker secret `SYNC_SHARED_SECRET` to every node participating in the same federation. Use the same high-entropy value across those nodes, and never place it in a repository variable or source file. Each node needs a distinct `SYNC_NODE_ID`; each node's `SYNC_PEERS` list should contain the other nodes' HTTPS URLs. Use reciprocal peer lists for bidirectional synchronization.

For each additional node, supply a token valid for that GitHub instance and route that instance's repository webhooks to its corresponding Worker. The setup workflow accepts the GitHub-instance and federation variables from repository Actions variables and the sync key from the `SYNC_SHARED_SECRET` repository secret.

### Replication semantics

- New public API and webhook events are normalized, hashed, stored in D1, and queued per peer in `sync_outbox`.
- Cron sends up to 100 queued events per peer per minute.
- Peer requests are HMAC-SHA256 signed over timestamp plus exact body; the receiver rejects stale signatures, invalid owners, invalid event types, oversized requests, and malformed envelopes.
- Batch IDs and event keys make retries idempotent.
- Failed sends use exponential backoff; successful outbox records are pruned after 14 days.
- Replicated events are not re-forwarded, preventing federation loops.
- The event timeline is federated. Profile/repository metric snapshots remain local to the node that polled the GitHub instance; each node exposes its own account metrics.

Federation does not discover or connect GitHub servers automatically. Every additional instance must have its Worker deployed, allowed owners configured, webhooks registered, and peer URLs/shared secret configured.

## Local SQLite development

From `worker/`:

```bash
npm install
npm run db:local:apply
npm run dev
```

For authenticated local polling, create `worker/.dev.vars` with `GITHUB_USERNAME`, `GITHUB_API_TOKEN`, `GITHUB_API_URL`, `GITHUB_WEB_URL`, and `GITHUB_ALLOWED_OWNERS`. Keep that file local; it is ignored by Git. The development server persists local D1/SQLite state in `.wrangler/state`. To inspect or change the schema, add a new file under `worker/migrations/`; do not edit an already-applied migration. For Cloudflare production, run `npm run db:remote:apply` after authenticating Wrangler or use the deployment workflow.

Detailed commands, schema tables, peer configuration, and security behavior are in [worker/README.md](../worker/README.md).

## Cadence, retention and reliability

| Mechanism | Target |
|---|---|
| Profile/repository polling | Every minute |
| Public Events API refresh | Every five minutes |
| Dashboard refresh | Every five seconds |
| GitHub Actions watchdog | Every five minutes after URL configuration |
| Metric snapshot retention | 30 days |
| Normalized event/webhook/batch retention | 90 days |

GitHub's public Events API may lag and return a limited window. Configure webhooks on every repository requiring direct event delivery. GitHub delivery and Cloudflare scheduled invocations are not guaranteed instantaneous; hosting quotas, D1 limits, rate limits, and platform availability apply. No service can guarantee 100% uptime.

## Security

- API and webhook secrets are stored as Worker secrets.
- The GitHub polling token is read-only and does not need repository write permissions.
- Webhooks are verified against the raw payload using HMAC-SHA256 and delivery IDs are deduplicated.
- Peer replication uses a separate shared HMAC secret, a five-minute replay window, HTTPS-only peer URLs, bounded payloads and owner allow-lists.
- The service stores normalized public event fields rather than retaining full webhook payloads.
- Local Wrangler state, generated deployment config and local secrets are excluded by `.gitignore`.

## Existing snapshot fallback

`live-telemetry.yml` continues to update `assets/flash-live-telemetry.svg` and `data/live-telemetry.json` on a schedule. It remains useful for README rendering if the Worker has not been deployed or is temporarily unavailable.
