# FLASH Telemetry Worker

The telemetry service uses **Cloudflare Workers + D1**. D1 is SQLite-compatible; Wrangler's local runtime persists its local database under the ignored .wrangler/state directory. Production data lives in the managed Cloudflare D1 database, not in a SQLite file committed to Git.

## Quick start — local development

Requirements: Node.js 20+ and npm. A Cloudflare account is **not required** for local development.

From the repository root:

    cd worker
    npm install
    npm run db:local:apply
    npm run dev

The first local command creates the ignored worker/wrangler.jsonc file from wrangler.template.jsonc when no local configuration exists. The local configuration uses a placeholder D1 identifier for the local emulator only. It does not create a Cloudflare database, authenticate to Cloudflare, or deploy a Worker. Local D1 state is persisted under worker/.wrangler/state.

The local commands are implemented by local.mjs:

| Command | Behavior |
|---|---|
| npm run db:local:apply | Generate local configuration when necessary, then apply SQL migrations to local D1. |
| npm run dev | Generate local configuration when necessary, build the Worker bundle, then start wrangler dev with persistent local state. |
| npm run build | Bundle and obfuscate first-party Worker modules into the ignored dist/worker.js file. |
| npm test | Run the Worker Node.js test suite. |
| npm run db:remote:apply | Apply migrations to the configured remote D1 database; requires a valid deployment configuration and Cloudflare authentication. |
| npm run deploy | Build and deploy using the existing remote configuration; refuses the local placeholder D1 identifier. |
| npm run tail | Stream logs from the configured remote Worker; requires Cloudflare authentication. |
| npm run setup | Provision/reuse remote D1, store Worker secrets and deploy; requires Cloudflare account credentials. |

### Optional local GitHub API polling

Create worker/.dev.vars for authenticated local collection. This file is ignored by Git:

    GITHUB_USERNAME=flashhez777
    GITHUB_API_TOKEN=YOUR_READ_ONLY_GITHUB_TOKEN
    GITHUB_API_URL=https://api.github.com
    GITHUB_WEB_URL=https://github.com
    GITHUB_ALLOWED_OWNERS=flashhez777
    SYNC_NODE_ID=flashhez777-local
    SYNC_PEERS=[]

Use a read-only token. Do not commit .dev.vars, .secrets.local, Wrangler state, or generated deployment configuration. For local manual-sync testing, also provide FLASH_SYNC_API_TOKEN in .dev.vars; generate a high-entropy token with:

    openssl rand -base64 48

Webhook and federation secrets are only needed when testing those respective request paths locally. Do not reuse the manual bearer token as the webhook or federation key.

### Changing the local D1 database

The local configuration is generated once and then preserved. If you need a different local D1 database name, stop the local Worker, back up any data you need, remove the ignored worker/wrangler.jsonc file, set D1_DATABASE_NAME to a valid lowercase Cloudflare resource name, and run the local migration command again. Existing .wrangler/state data is separate and should only be removed when you intentionally want to reset local state.

## Remote deployment

A Cloudflare account is required for remote deployment. Configure the repository Actions secrets and variables described in [the telemetry deployment guide](../docs/LIVE_TELEMETRY.md), then run the local interactive bootstrap:

    npm run setup

The setup script requires Wrangler to be installed in worker/node_modules. It checks Cloudflare authentication, provisions or reuses the named D1 database, applies pending remote migrations, stores the GitHub polling token, webhook secret and FLASH Sync bearer token as Worker secrets, builds the production bundle, and deploys a one-minute Cron Trigger. It writes generated deployment configuration and local recovery secrets with owner-only permissions; those files are ignored by Git.

For GitHub Actions deployment, use **Actions → Deploy FLASH Live Telemetry → Run workflow** and provide the documented repository secrets/variables. The workflow does not commit credentials.

## Fallen Angel hybrid desktop

The Worker serves the **Fallen Angel desktop environment** at `/` and `/dashboard`. It combines several interface eras into one original shell:

- **Windows 7:** translucent Aero-inspired title bars, glass surfaces and desktop shortcuts.
- **Windows 8 / 8.1:** application launcher and pinned live-tile layout.
- **Windows 10:** Start-menu workflow, taskbar application switching and desktop utilities.
- **Windows 11:** Fluent-inspired acrylic layers, rounded surfaces, soft depth and restrained motion.
- **Windows 12-inspired concept:** an experimental adaptive workspace presentation; this is a visual concept label, not a claim about an official Windows release.
- **Linux / Arch-inspired:** keyboard-oriented navigation, compact system panels and a direct command prompt.
- **Kali-inspired:** high-contrast operator console and security-tool visual language.

The fallen-angel art direction uses an obsidian wallpaper, silver insignia, subtle bronze highlights, animated particles and orbital geometry. The main telemetry window contains profile metrics, a GitHub → Worker → D1 topology, service/federation health, historical snapshots and a live event stream.

### Desktop applications

Desktop shortcuts, the applications menu and taskbar launch Explorer, Network Operations, the FLASH Sync API console, System Monitor, Control Panel, About and Terminal windows. The Sync console shows live API/source/peer status and can trigger a full run using a bearer token entered into a password field; the token is cleared after the request and is never persisted by the browser. The Start launcher includes Windows 8-inspired live tiles bound to actual follower, repository, star and observed-peer values. Accent palettes can be changed from the Control Panel. App windows support focus, drag and maximize/close controls. The main telemetry window can be minimized and restored from the taskbar.

The Arch/Kali-inspired terminal is deliberately a **read-only browser console**, not a host shell. Its allow-listed commands are `help`, `status`, `metrics`, `peers`, `events`, `flash-sync`, `fastfetch`, `uname`, `date`, `whoami`, and `clear`. It never executes arbitrary commands, shell scripts, `sudo`, or host processes.

### Data and rendering

The UI lives in `src/desktop.js`; `src/dashboard.js` remains the stable entry point imported by the Worker. It uses browser-native CSS, SVG and Canvas and the existing same-origin endpoints: `/api/v1/telemetry`, `/api/v1/history`, and `/health`. It has no third-party runtime CDN, remote fonts or remote image dependencies.

### FLASH Adaptive Scaling API

The Worker exposes a stateless adaptive-scaling planner:

- `GET /api/v1/adaptive-scaling/manifest`
- `GET /api/v1/adaptive-scaling/capabilities`
- `POST /api/v1/adaptive-scaling/plan`

The plan accepts a platform, GPU vendor, source/target resolution and one of
`stretched`, `by_gpu`, `no_aspect_ratio` or `aspect_ratio`. It returns
validated scale factors, offsets, provider selection, scope and limitations.
The API does not execute display changes. A device-local agent must verify the
installed provider and request local confirmation.

The local agent now has these provider paths:

- Linux NVIDIA X11: NV-CONTROL `GPUScaling` through `nvidia-settings`, with a
  saved prior value and read-back verification.
- Linux AMD and Intel X11: the DRM/KMS `scaling mode` connector property through
  XRandR when the active driver exposes it. Intel's legacy `PANEL_FITTING`
  fallback is limited to internal LVDS outputs.
- Windows NVIDIA: an NVAPI bridge using `NvAPI_DISP_GetDisplayConfig` and
  `NvAPI_DISP_SetDisplayConfig`.
- Windows AMD: an ADLX bridge using display enumeration and
  `IADLXDisplayScalingMode::SetMode`.
- Windows Intel: an IGCL bridge using `ctlGetSupportedScalingCapability`,
  `ctlGetCurrentScaling`, and `ctlSetCurrentScaling`.

The Windows bridges are source projects under `screen-scaling/native/`; build
them with the matching vendor SDKs and keep the SDK/driver binaries out of this
repository. The agent confirms the previous setting, applies a selected mode,
and reads it back. Unsupported connectors, providers, or driver responses fail
without claiming that scaling succeeded. Linux Wayland compositor integration,
Windows non-GPU DisplayConfig mode changes, and macOS display control remain
unimplemented.

Phone support is app-scoped: the Android companion can transform app content and
request a supported display mode for its own window; the iOS SwiftUI modifier
scales app views. On phones, `by_gpu` means GPU/compositor-backed app-content
transforms, not a physical panel scaling switch. Neither changes device-wide
display zoom or phone system resolution. Android's requested display mode is a
window preference which the OS may ignore.

See [the Adaptive Scaling guide](../screen-scaling/README_ADAPTIVE.md) and
the local agent at [adaptive_scaling.py](../screen-scaling/adaptive_scaling.py).

The topology displays the local GitHub API → Worker → D1 path and only remote peers actually observed by the receiving node. No peer, device, CPU or memory statistics are fabricated. The history chart uses stored snapshots; event rows and node labels are inserted as text or escaped markup. Dashboard polling is five seconds; that is the UI refresh interval, not the upstream collection cadence.

The page route sets a restrictive Content Security Policy, anti-framing headers, no-referrer policy and permissions policy. The UI respects `prefers-reduced-motion`, pauses the ambient canvas when the browser tab is hidden, and adapts to narrow screens. The top-panel fullscreen control uses the browser Fullscreen API; Control Panel provides a separate fullscreen scale preference (`auto`, `match`, or 85–125%). Fullscreen scale is persisted independently as `fullscreen_scaling_value` and recalculated on fullscreen, viewport, visual-viewport and orientation changes.

## FLASH API CopyGuard and repository tracking

FLASH Sync now also publishes the cached **CopyGuard Tracker** at
`GET /api/v1/copyguard/tracker`. The collector refreshes it at most once
every 15 minutes using the configured GitHub API token.

The tracker reports the repository's fork total and observed forks, the
pull-request total and latest observed PRs, and external repositories that
match the unique source fingerprint. Potential code matches are **unverified
candidates**, not proof of copying. GitHub code search may be unavailable
depending on token permissions or API limits. Private repositories, unmarked
copies and off-GitHub copies are not discoverable through this endpoint.

The dedicated `GET /api/v1/copyguard/activity?limit=100` endpoint powers the animated
**ACTIVITY LOG** tab and returns a bounded audit timeline plus the current observed
fork inventory. It records confirmed post-baseline fork creations, metadata updates,
new pull requests, exact source-marker matches and aggregate fork bursts. The first
successful scan establishes a baseline: existing forks are not falsely presented as
newly created during that scan. The activity history is capped at 200 events.

For up to eight newly observed fork owners per scan, the Worker may query GitHub's
public user profile endpoint and cache only public profile fields: numeric GitHub
user ID, username, public display name, profile/avatar URL, account creation date,
public repository/follower counts and email **only if GitHub exposes it publicly**.
Profile lookups are limited and cached to avoid unbounded API calls. Private email
addresses are not accessible and are never inferred.

**IP addresses, MAC addresses and device fingerprints are not available for a
GitHub forker.** GitHub's fork metadata and webhook payloads do not provide those
identifiers; MAC addresses are not transmitted across the Internet. The dashboard
marks these fields unavailable rather than attempting covert fingerprinting.

Review signals are deliberately conservative. An account created within seven days
before its fork receives a review flag, five or more new forks between scans create
a burst flag, and an exact source-marker match is shown as a verification lead.
These are triage heuristics, not proof of misconduct. A normal fork is not itself
abuse and is never automatically reported. The activity log links to GitHub's
official [abuse-report contact form](https://support.github.com/contact/report-abuse?category=report-abuse&report=other&report_type=unspecified)
for a human to review and submit when there is actual evidence of a Terms of Service
or Community Guidelines violation.

### Animated CopyGuard workspace, timelines and comparisons

The CopyGuard application is now an eight-view workspace: **Overview, Forks, Pull
Requests, Code Matches, Activity Log, Timeline, Compare, and Claude / AI**. Tabs use
animated transitions, responsive metric cards, and reduced-motion fallbacks. The
Timeline view retains up to 200 scan points. Compare selects two saved scans and
calculates signed deltas and percentage changes for fork totals, observed forks,
pull requests, source-marker matches, review flags, Claude bot commits, bot PRs and
Claude-related workflow runs. The latest 200 scan points are also stored in the
normalized D1 table `copyguard_scans`; they can be recovered independently of the
cached service-state JSON. Up to 10,000 activity records per repository are retained
in `copyguard_activity_events` for at most 90 days.

Additional read-only API routes:

- `GET /api/v1/copyguard/ai-activity` returns the cached Claude scan plus
  verified webhook-attributed Claude activity.
- `GET /api/v1/copyguard/compare?from_index=0&to_index=20` compares two
  timeline points (indices refer to the oldest-to-newest retained scan list).
- `GET /api/v1/copyguard/tracker` includes the scan timeline and Claude scan summary.
- `GET /api/v1/copyguard/activity?limit=100` returns the unified repository audit log.

The tracker collects public PR commit metadata for the 20 most recently updated
pull requests and the first 100 GitHub Actions workflow runs during each 15-minute
CopyGuard scan. It identifies the official Claude Code bot account by GitHub login
`claude[bot]` and stable user ID `41898282`. It also records Claude-related workflow
names/paths, but these are explicitly weaker metadata signals. The existing
GitHub webhook receiver can add event-driven activity as soon as authenticated
`pull_request`, `push`, and `workflow_run` deliveries reach the Worker. Enable
these events on the repository webhook for the fastest API timeline updates.

### Claude bot contribution restriction

The workflow `.github/workflows/claude-contribution-guard.yml` runs on pull request
open, reopen, synchronize and ready-for-review events targeting `main`. It uses
the GitHub API without checking out or executing pull-request code. If GitHub
attributes a pull request or any of its commits to the exact official
`claude[bot]` identity, it posts an evidence comment, closes that PR and fails
the **Claude bot contribution policy** check.

The guard does **not** close human-authored PRs merely because they mention Claude.
A person using Claude privately and committing under their own GitHub identity
cannot reliably be distinguished from ordinary human work through Git metadata.
Workflow-name matches alone remain review signals, not proof of AI authorship.

The `.github/CODEOWNERS` file assigns all paths to `@flashhez777`. To enforce
owner review and main-branch push restrictions, enable a branch ruleset or
branch-protection rule as documented in
[.github/CLAUDE-CONTRIBUTION-POLICY.md](../.github/CLAUDE-CONTRIBUTION-POLICY.md).
The connected GitHub integration cannot create or edit repository rulesets;
the owner must enable **Require review from Code Owners**, require the
**Claude bot contribution policy** check, require pull requests, and restrict
main-branch updates to the owner. An automatic PR guard cannot prevent the
initial creation of a pull request, but it closes matching Claude-bot PRs
before they can be merged.

The Worker implements FLASH API CopyGuard:
- `/.well-known/tdmrep.json` declares `tdm-reservation: 1`.
- GET and HEAD responses include the `tdm-reservation: 1` header.
- `/robots.txt` disallows recognized AI / dataset crawlers.
- Requests using recognized AI crawler user-agent tokens receive HTTP 403.

This is best-effort. User-agent strings can be changed, unknown crawlers may
not identify themselves, and this policy does not stop visitors or AI systems
from reading source code in this public GitHub repository. For confidentiality,
the Worker source must be moved to a private repository; deployment obfuscation
does not make the public source secret.

### Obfuscated deployment build

The editable source remains in `src/` for owner maintenance and CI testing.
`npm run build` bundles all first-party Worker modules (including the full
desktop UI) and obfuscates the production output into `dist/worker.js`.
Source maps are disabled and the generated `dist/` directory is ignored by Git.
Wrangler deployments use the obfuscated bundle. This increases reverse-
engineering effort but is not encryption or a guarantee against deobfuscation.

## FLASH Sync API

The machine-readable **OpenAPI 3.1** contract is maintained at [`openapi.yaml`](./openapi.yaml). It describes the complete Worker route set, request/response shapes, bearer authorization, peer HMAC headers and GitHub webhook signatures. CI validates the contract version, required routes and security schemes.

**FLASH Sync** is the unified, versioned orchestration surface for all telemetry components. GitHub REST polling, signed repository webhooks, normalized event storage, D1 snapshots/history, the peer outbox, federated Worker nodes, the dashboard and watchdog health all converge on this API.

| Method | Route | Authentication | Purpose |
|---|---|---|---|
| GET | `/api/v1/sync` | Public | API manifest plus live sync status |
| GET | `/api/v1/sync/manifest` | Public | Versioned contract, sources, sinks and cadence |
| GET | `/api/v1/sync/status` | Public | GitHub source freshness, storage counts, last run and federation health |
| GET | `/api/v1/sync/runs?limit=20` | Public | Recent orchestration history |
| POST | `/api/v1/sync/run` | Bearer token | Trigger a full GitHub collection and peer outbox dispatch |
| POST | `/api/v1/sync` | HMAC peer signature | Receive a signed federation batch |
| POST | `/webhooks/github` | GitHub HMAC signature | Ingest repository webhook events |

The public GET endpoints expose public-data telemetry and operational metadata only. They never expose access tokens, webhook secrets or federation shared secrets. The manual trigger uses the Worker secret `FLASH_SYNC_API_TOKEN`; it is not embedded in the desktop JavaScript and is never stored in browser local storage.

### Provision the manual-sync token

The setup script creates a high-entropy token when `FLASH_SYNC_API_TOKEN` is not supplied and saves it with restricted permissions in `worker/.secrets.local`. Keep that file private and out of Git. For GitHub Actions deployment, configure repository secret `FLASH_SYNC_API_TOKEN`; the deploy workflow requires it and stores it in the Worker secret store. Keep the original value in a password manager or another private local secret store because GitHub does not reveal saved secret values. The desktop Sync console accepts that same token in its password field and clears the field after each request.

A token can be generated with:

```bash
openssl rand -base64 48
```

### Trigger a full sync

Read status and the machine-readable contract:

```bash
curl --fail-with-body "$FLASH_WORKER_URL/api/v1/sync"
curl --fail-with-body "$FLASH_WORKER_URL/api/v1/sync/status"
curl --fail-with-body "$FLASH_WORKER_URL/api/v1/sync/runs?limit=20"
```

Start a full collection using the bearer token. A unique idempotency key prevents an accidental repeated request from starting a second run:

```bash
curl --fail-with-body \
  -X POST "$FLASH_WORKER_URL/api/v1/sync/run" \
  -H "Authorization: Bearer $FLASH_SYNC_API_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: desktop-manual-run-0001" \
  --data '{"mode":"full"}'
```

Manual requests have a 30-second cooldown and share a ten-minute renewable-by-expiry execution lock with Cron collection. A competing run receives HTTP 409; a cooldown response is HTTP 429 with `Retry-After`. The current implementation records each run in `sync_runs`, including source outcomes, duration, seven-day event totals, peer count, pending queue size, CopyGuard scan status and a bounded CopyGuard error summary. CopyGuard partial/degraded results are now visible in the run record and contribute to overall FLASH Sync health instead of being only written to the Worker log. Request IDs are unique in D1, so retries with the same idempotency key return the original result. Cron-triggered runs and manual runs use the same orchestration function.

The full run performs GitHub profile and owned-repository polling, refreshes the public event fallback when due, persists the normalized event/snapshot data, and dispatches the durable peer outbox. The public GitHub event feed can be delayed or incomplete; repository webhooks remain the preferred event-driven path. The collector target is once per minute, the public-event fallback is five minutes, and the dashboard view refreshes every five seconds.

**Peer protocol remains separate:** `POST /api/v1/sync` still requires HMAC-SHA256 headers and `SYNC_SHARED_SECRET`. Do not send the manual bearer token to peer nodes. GitHub webhooks continue to use `GITHUB_WEBHOOK_SECRET`.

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
| `sync_runs` / `sync_locks` | Unified collector run history and cross-trigger execution lock |
| `copyguard_scans` | Durable CopyGuard snapshots and the latest 200 timeline points |
| `copyguard_activity_events` | Deduplicated CopyGuard/Claude activity records with bounded retention |

Migrations are append-only and numbered. Add a new migration rather than editing one that may already have run on a deployed D1 database.

## GitHub instance configuration

Default GitHub.com values:

| Variable | Value |
|---|---|
| `GITHUB_USERNAME` | `flashhez777` |
| `GITHUB_API_URL` | `https://api.github.com` |
| `GITHUB_WEB_URL` | `https://github.com` |
| `GITHUB_ALLOWED_OWNERS` | Comma-separated repository owners allowed to send webhooks/sync events |
| `GITHUB_TRACKER_REPOSITORY` | Repository owner/name scanned for forks, PRs and source-marker matches; default `flashhez777/flashhez777` |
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

Supported events: push, pull request, issues, issue comments, releases, create, delete, stars, forks, and workflow runs. For fork activity, enable the repository **Forks** event when creating or editing the webhook; the Worker persists verified fork deliveries in the CopyGuard Activity Log. Without that webhook, the fork inventory and audit fallback update on the tracker's 15-minute scan cadence. The public GitHub Events API is also polled as a delayed discovery fallback, but GitHub may delay or truncate that feed. Webhooks are what provide per-repository event delivery between polls.

### Verified follower count

GitHub can return `followers: 0` and `following: 0` for a profile whose
visibility is private when the request is not authenticated as that same
account. The automation now verifies the authenticated `GET /user` identity
against `GITHUB_USERNAME`. It never uses the repository's `GITHUB_TOKEN`
identity as proof that the profile owner is authenticated.

Add repository Actions secret `PROFILE_GITHUB_TOKEN` containing a token owned
by `flashhez777` with the `read:user` scope. The live telemetry workflow
uses it for the authenticated identity check. For the Worker deployment,
add repository Actions secret `TELEMETRY_GITHUB_API_TOKEN` with the same
owner token; the `Deploy FLASH Live Telemetry` workflow maps it to the Worker
secret `GITHUB_API_TOKEN`. Run that workflow manually from Actions after
adding the secret to deploy the updated Worker and verify the live count.
A missing or mismatched owner token is rendered as unavailable, not a
misleading zero. The connected GitHub integration cannot create or read
repository secrets or dispatch that deployment workflow, so the owner must
add the secret and run the workflow in GitHub.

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