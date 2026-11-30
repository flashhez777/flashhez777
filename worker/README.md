# FLASH Local Telemetry Runtime

The Fallen Angel desktop, telemetry API, CopyGuard views, and Adaptive Scaling planner remain available as a **local development runtime**. The repository no longer contains a supported Cloudflare deployment path, remote D1 provisioning, remote log tailing, or hosted-service watchdog.

## Local quick start

Requirements: Node.js 20+ and npm.

From the repository root:

```bash
cd worker
npm install
npm run db:local:apply
npm run dev
```

The local commands create an ignored `wrangler.jsonc` from `wrangler.template.jsonc`, migrate the SQLite-backed local D1 emulator, build the local bundle, and start Wrangler's development server. State is persisted under `worker/.wrangler/state`.

## Supported commands

| Command | Behavior |
|---|---|
| `npm run db:local:apply` | Apply append-only SQL migrations to the local D1 emulator. |
| `npm run dev` | Build and run the local Fallen Angel desktop and API. |
| `npm run build` | Bundle and obfuscate first-party modules for local build verification. |
| `npm test` | Run the Node.js regression suite. |

Remote commands are intentionally absent. The local launcher rejects a Wrangler configuration containing a remote D1 ID, and the committed template disables the workers.dev route and scheduled triggers. No Cloudflare token or account is required.

## Optional local GitHub API polling

Create `worker/.dev.vars` for authenticated local collection. This file is ignored by Git:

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

Use a read-only token. Never commit `.dev.vars`, `.secrets.local`, Wrangler state, or generated local configuration. Local integration tests can provide distinct webhook, manual-sync, and peer secrets as environment variables.

## Fallen Angel desktop

The local UI is an obsidian desktop environment with ash-silver typography, garnet accents, cathedral-arch geometry, a fractured halo motif, feathered ornament, and restrained ambient motion. It combines retro desktop interaction patterns with keyboard-oriented Linux-inspired navigation. It is an original visual concept, not a Microsoft or Linux distribution product.

Desktop shortcuts and the application launcher open Explorer, Network Operations, System Monitor, Control Panel, About, Terminal, FLASH Sync, and CopyGuard panels. The terminal is a read-only browser console; it never executes host commands.

## Local APIs

The local Worker exposes telemetry, health, event/history, dashboard SVG, signed webhook, FLASH Sync, CopyGuard, and Adaptive Scaling routes. The machine-readable route contract is maintained in [OpenAPI 3.1](./openapi.yaml).

The Adaptive Scaling planner validates platform/GPU/resolution inputs and returns a plan. It does not change a monitor or GPU: real display operations remain in the device-local agents under `screen-scaling/`.

## Data and secrets

- The local D1 emulator stores state below `.wrangler/state`.
- `.dev.vars`, `.secrets.local`, `wrangler.jsonc`, generated bundles, and state are ignored by Git.
- Public GitHub API data is used for telemetry; local tokens are not embedded into the browser bundle.
- HMAC validation, event bounds, idempotency, and owner allow-lists remain covered by automated tests.
- The API source is not a hosted service. No live URL, Cloudflare account, or remote availability is implied by a local test pass.

Add schema changes as new numbered migrations; do not rewrite a migration already applied to a local data directory.
