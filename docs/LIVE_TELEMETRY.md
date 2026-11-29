# FLASH / 24×7 Live Telemetry

The repository contains two complementary paths:

1. **GitHub Actions snapshot fallback** — the existing repository workflow refreshes a committed SVG/JSON snapshot on a schedule.
2. **Cloudflare Worker + D1 service** — the deployable always-on service polls the public GitHub API once per minute, accepts signed GitHub repository webhooks, stores history, and serves a live dashboard/API.

The Worker is event-driven and continuously available after deployment; it is not a permanent process running in a loop. Cloudflare Cron Triggers invoke the collector every minute. The browser dashboard refreshes its API view every five seconds. Verified webhook deliveries can add events between scheduled polls.

## What it tracks

- Public profile followers, public repository count, and following count.
- Stars and forks across owned public repositories (up to 300 repositories per collection).
- Public GitHub event feed and recent activity.
- Push, pull-request, issue, comment, release, create/delete, star, fork, and workflow-run events delivered by configured repository webhooks.
- Seven-day push/event totals, latest activity, event timestamps, collection health, and historical snapshots.

It intentionally does not collect private repository activity, private account data, credentials, or message content. Webhooks are accepted only from repositories owned by flashhez777.

## Service routes

| Route | Purpose |
|---|---|
| / | Live responsive control-room dashboard; refreshes every five seconds |
| /health | Health state, last successful poll, staleness and errors |
| /api/v1/telemetry | Current profile metrics, event feed and seven-day push chart |
| /api/v1/events?limit=50 | Recent event trace; accepts type= filter |
| /api/v1/history?limit=120 | Historical one-minute metric snapshots |
| /dashboard.svg | Dynamically rendered monochrome SVG |
| /webhooks/github | HMAC-SHA256 verified GitHub webhook receiver |

All dashboard/API responses are no-store; the browser fetches fresh data rather than relying on a cached image.

## Deploy once

**Recommended: deploy from GitHub Actions without editing source files.**

1. In GitHub, open this repository's **Settings → Secrets and variables → Actions**.
2. Add these repository secrets:
   - `CLOUDFLARE_API_TOKEN`: a Cloudflare account API token with **Workers Scripts: Admin** (needed because the script creates a new Worker) and **D1: Edit** permissions.
   - `TELEMETRY_GITHUB_API_TOKEN`: a GitHub classic personal access token with only `read:user`. Do not grant `repo`, `admin:repo_hook`, or other write scopes.
   - `GITHUB_WEBHOOK_SECRET`: a high-entropy random secret. Use the same value later in each GitHub repository webhook.
3. Add the repository Actions variable `CLOUDFLARE_ACCOUNT_ID` with your Cloudflare account ID.
4. Open **Actions → Deploy FLASH Live Telemetry → Run workflow** and start it on `main`.
5. Open the finished run and find the Worker URL in **Provision D1, store Worker secrets, and deploy**. The public control-room dashboard is at that URL; the health endpoint is `/health`.
6. Add the repository Actions variable `TELEMETRY_WORKER_URL` using the Worker root URL (no trailing slash). This enables the independent five-minute health watcher.
7. Add the GitHub webhooks described below, using the deployed Worker URL plus `/webhooks/github`, and the same `GITHUB_WEBHOOK_SECRET` configured in Actions.

The deploy workflow provisions or reuses the D1 database, applies its migration, stores the GitHub API and webhook secrets as Cloudflare Worker secrets, and deploys the Worker. It never writes secrets to the repository. Cloudflare's documentation specifies that creating a new Worker requires Workers product Admin access; D1 access is required because the setup creates and migrates a database. Choose an account-scoped token restricted to the account that will host this service.

**Local alternative:** Node.js 20+, npm, a Cloudflare account, and a GitHub read token are required. Clone the repository, open `worker/`, run `npm install`, authenticate with `npx wrangler login`, and run `npm run setup`. The script can receive `GITHUB_API_TOKEN` and `GITHUB_WEBHOOK_SECRET` through environment variables; otherwise it prompts for the GitHub token using hidden terminal input and generates the webhook secret itself. Its generated `wrangler.jsonc` and `.secrets.local` files are excluded by the repository's `.gitignore`.

## Add repository webhooks

For each public repository owned by flashhez777:

1. Open Settings → Webhooks → Add webhook.
2. Set Payload URL to the deployed Worker URL followed by /webhooks/github.
3. Choose application/json.
4. Copy the value of GITHUB_WEBHOOK_SECRET from the local worker/.secrets.local file into the Secret field.
5. Keep SSL verification enabled.
6. Select these event types: Pushes, Pull requests, Issues, Issue comments, Releases, Create, Delete, Stars, Forks, and Workflow runs.
7. Save the webhook and use GitHub's Recent Deliveries page to verify a successful 2xx delivery.

The receiver checks X-Hub-Signature-256, checks X-GitHub-Delivery for duplicate deliveries, limits payload size, checks the repository owner, and stores a small normalized event record instead of retaining the full webhook payload.

## Operational behavior and limits

- **Poll cadence:** profile and repository metrics are collected once per minute, UTC; the public Events API feed is refreshed every five minutes to limit repeated D1 writes. Verified repository webhooks add supported events between polls.
- **Dashboard cadence:** browser API refresh every five seconds.
- **Webhook latency:** GitHub delivery is event-driven but not guaranteed instantaneous. GitHub notes that deliveries can take a few minutes and can be throttled.
- **Public Events API:** GitHub may publish public events with a delay; the feed is a backup/discovery source, not a real-time event bus.
- **Availability:** Cloudflare operates the service globally, but neither a cron schedule nor a free/paid hosting plan is an absolute 100% uptime guarantee. Scheduled invocations may be delayed or missed, so the service records health and resumes collection on subsequent invocations.
- **Retention:** 30 days of one-minute metric snapshots and 90 days of normalized events; scheduled cleanup runs every six hours.
- **Rate limits:** the read-only authenticated GitHub token is required for safe one-minute polling. Never use an unauthenticated API loop at this cadence.
- **Plan limits/costs:** Worker invocations, D1 row reads/writes, storage, and Cloudflare plan quotas apply. Check current usage and limits before enabling sustained production collection.
- **Independent watch:** the `Watch FLASH Live Telemetry` GitHub Actions workflow probes `/health` every five minutes after `TELEMETRY_WORKER_URL` is configured. A stale or degraded service produces a failed workflow run in addition to the Worker health status.
- **Recovery:** inspect /health, run npm run tail in worker/, and check Cloudflare Worker logs. GitHub webhook deliveries can be redelivered from the repository's webhook settings.

## Security model

- GITHUB_API_TOKEN and GITHUB_WEBHOOK_SECRET are Worker secrets, not plaintext Worker variables.
- The API token needs read-only public profile access. It does not need repository write permissions.
- Webhooks are authenticated with HMAC-SHA256 over the exact raw request body.
- Delivery IDs are stored to make redelivery idempotent.
- Only data from the configured username's repositories is accepted.
- Public dashboard routes expose only public profile/repository/event data.

## Existing GitHub Actions fallback

The existing workflow continues to maintain the repository-hosted assets/flash-live-telemetry.svg and data/live-telemetry.json snapshot. It remains useful as a README-compatible fallback. For the actual continuously refreshing control room, use the deployed Worker root URL. The Worker URL is account-specific and is therefore generated during deployment rather than guessed or hard-coded into the repository.
