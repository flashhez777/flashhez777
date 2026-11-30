# GitHub Profile Telemetry and Local Runtime

This repository uses two separate pieces:

1. **Scheduled profile snapshot** — GitHub Actions collects public profile, owned-public-repository, and public-event data, then commits `assets/flash-live-telemetry.svg` and `data/live-telemetry.json`.
2. **Local Worker development runtime** — the retained JavaScript Worker runs the Fallen Angel dashboard, telemetry API, CopyGuard, and Adaptive Scaling routes locally for development and regression testing.

There is no Cloudflare deployment workflow or supported remote Worker deployment in this repository. No Cloudflare account, API token, remote D1 database, or hosted Worker URL is needed.

## Profile snapshot

The [live-telemetry workflow](../.github/workflows/live-telemetry.yml) runs on its schedule and can also be started manually from GitHub Actions. It reads public GitHub API data and commits a point-in-time SVG/JSON snapshot. The `generated_at` field in the JSON file is the authoritative generation timestamp.

GitHub may conceal follower/following totals when a request is not authenticated as the profile owner. When the SVG displays `HIDDEN`, add a repository Actions secret named `PROFILE_GITHUB_TOKEN` using a token issued by `flashhez777`. The collector verifies the authenticated `/user` identity before trusting the follower values. The secret is read only at workflow runtime and is never written to the SVG or JSON. No repository write permission is needed by the collector beyond the workflow's configured contents permission for committing generated artifacts.

Open the repository settings at:

https://github.com/flashhez777/flashhez777/settings/secrets/actions/new

## Local Worker development

Requirements: Node.js 20+ and npm.

From the repository root:

```bash
cd worker
npm install
npm run db:local:apply
npm run dev
```

The first command creates the ignored local-only `worker/wrangler.jsonc`; the migration command initializes Wrangler's SQLite-backed local D1 emulator; `npm run dev` builds the JavaScript bundle and starts the desktop/API locally. Data persists below `worker/.wrangler/state`.

Run the Worker regression suite with:

```bash
cd worker
npm test
npm run build
node --check dist/worker.js
```

The full repository CI also validates Python telemetry/contribution scripts, Adaptive Scaling tests, the OpenAPI contract, SQL migration integrity, and native Windows scaling bridge builds.

## Optional authenticated local polling

Create `worker/.dev.vars` (ignored by Git) only when authenticated local polling is needed:

```dotenv
GITHUB_USERNAME=flashhez777
GITHUB_API_TOKEN=YOUR_READ_ONLY_GITHUB_TOKEN
GITHUB_API_URL=https://api.github.com
GITHUB_WEB_URL=https://github.com
GITHUB_ALLOWED_OWNERS=flashhez777
GITHUB_TRACKER_REPOSITORY=flashhez777/flashhez777
SYNC_NODE_ID=flashhez777-local
SYNC_PEERS=[]
```

Never commit `.dev.vars`, `.secrets.local`, generated `wrangler.jsonc`, local D1 state, or generated bundles.

## Operational boundaries

- The profile SVG/JSON is a scheduled snapshot, not real-time telemetry.
- GitHub's public Events API may lag or omit events.
- The local Worker and local D1 emulator are for development; no public endpoint or uptime guarantee is provided.
- Remote D1 commands, Worker deployment, remote tailing, deployment credentials, and the hosted-service watchdog have been removed.
- Obsolete repository secrets or variables from earlier Cloudflare experiments are no longer read by the workflows. Remove them manually from **Settings → Secrets and variables → Actions** if they are no longer needed.

The local route/authentication contract remains in [worker/openapi.yaml](../worker/openapi.yaml); implementation and UI notes are in [worker/README.md](../worker/README.md).
