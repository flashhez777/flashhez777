<div align="center">
  <img src="./assets/flash-fallen-hero.svg" width="100%" alt="FLASH — Fallen Angel, silver wings and celestial halo" />

  <p><strong>CURIOUS BY NATURE · PRECISE BY DESIGN</strong></p>
  <p><em>Build with intent. Refine without end.</em></p>

  <a href="https://github.com/flashhez777"><img src="https://img.shields.io/badge/GITHUB-FLASHHEZ777-222222?style=for-the-badge&logo=github&logoColor=F7F5F0" alt="GitHub profile" /></a>
  <a href="https://discord.gg/DTEBqvv9fb"><img src="https://img.shields.io/badge/BADGEMAXXER-COMMUNITY-45443F?style=for-the-badge&logo=discord&logoColor=F7F5F0" alt="BadgeMaxxer Discord community" /></a>
  <img src="https://img.shields.io/github/followers/flashhez777?style=for-the-badge&logo=github&logoColor=F7F5F0&label=FOLLOWERS&color=55534E" alt="GitHub followers" />

  <p>
    <sub>BADGEMAXXER · CREATOR CREDITS</sub><br/>
    <a href="https://github.com/itzshadow999"><img src="https://img.shields.io/badge/SHADOW-BADGEMAXXER%20CREATOR-34343B?style=for-the-badge&logo=github&logoColor=E8E5EF" alt="Shadow — BadgeMaxxer creator, GitHub itzshadow999" /></a>
    <a href="https://github.com/Rockykln"><img src="https://img.shields.io/badge/ROCKYKLN-GITHUB-34343B?style=for-the-badge&logo=github&logoColor=E8E5EF" alt="RockyKln GitHub profile" /></a>
    <img src="https://img.shields.io/badge/DISCORD-WEPT%20%28ilostmywing%29-34343B?style=for-the-badge&logo=discord&logoColor=E8E5EF" alt="Wept on Discord — username wept, handle ilostmywing" />
  </p>
  <p><sub>Shadow — BadgeMaxxer creator · Wept — Discord: <code>wept</code> (<code>ilostmywing</code>) · RockyKln — GitHub</sub></p>
  <p><img src="./assets/flash-badgemaxxer-credits.svg" width="100%" alt="Animated BadgeMaxxer credits for creator Shadow, Wept on Discord, and RockyKln on GitHub" /></p>
</div>

<p align="center">
  <img src="./assets/flash-silver-divider.svg" width="100%" alt="Silver ornamental divider" />
</p>

## 01 / The mindset

<div align="center">

**Curiosity · Craft · Precision · Evolution**

I explore complex systems, emerging technology, and the space between an idea and its implementation. My work spans software engineering, artificial intelligence, automation, infrastructure, and digital design.

*Understand the system. Engineer the solution. Verify the result.*

</div>

## 02 / Core stack

<div align="center">
  <img src="./assets/flash-3d-badges.svg" width="100%" alt="Metallic Node.js, Python, C++ and engineering badges" />
</div>

| Discipline | Focus |
|:--|:--|
| **Node.js** | Backend systems, APIs, tooling, automation |
| **Python** | AI workflows, scripting, data processing |
| **C++** | Systems programming, performance, native software |
| **SQLite / SQL** | Durable storage, event history, data integrity |
| **Networking** | Secure APIs, signed messages, distributed synchronization |

## 03 / Live telemetry

<div align="center">
  <img src="./assets/flash-live-telemetry.svg" width="100%" alt="Automatically collected public GitHub profile and activity metrics" />
  <p>
    <a href="https://github.com/flashhez777/flashhez777/actions/workflows/live-telemetry.yml"><img src="https://img.shields.io/github/actions/workflow/status/flashhez777/flashhez777/live-telemetry.yml?branch=main&style=flat-square&label=SNAPSHOT" alt="Snapshot workflow status" /></a>
    <a href="https://github.com/flashhez777/flashhez777/actions/workflows/worker-ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/flashhez777/flashhez777/worker-ci.yml?branch=main&style=flat-square&label=SQLITE%20%2F%20SYNC%20CI" alt="SQLite and sync CI status" /></a>
    <a href="https://github.com/flashhez777/flashhez777/actions/workflows/watch-telemetry.yml"><img src="https://img.shields.io/github/actions/workflow/status/flashhez777/flashhez777/watch-telemetry.yml?branch=main&style=flat-square&label=WATCHDOG" alt="Telemetry watchdog status" /></a>
    <a href="https://github.com/flashhez777/flashhez777/actions/workflows/deploy-telemetry-worker.yml"><img src="https://img.shields.io/badge/WORKER-DEPLOY%20GUIDE-45443F?style=flat-square&logo=cloudflare&logoColor=F7F5F0" alt="Telemetry Worker deployment workflow" /></a>
  </p>
</div>

The observability stack is built around **Cloudflare Workers + SQLite-compatible D1**:

- One-minute public profile and repository polling, plus a five-minute public event-feed refresh.
- Signed GitHub webhooks for event-driven repository activity.
- Durable SQLite tables for metric history, normalized events, delivery de-duplication, peer state, and a retryable sync outbox.
- Optional HMAC-authenticated Worker-to-Worker federation for event synchronization across separate GitHub instances.
- Fallen Angel hybrid desktop: Windows Aero/Fluent-inspired glass, classic taskbar and launcher, live telemetry tiles, movable utilities, Arch/Kali-inspired read-only terminal, and a dynamic network map.
- Unified, versioned **FLASH Sync API** joining GitHub REST polling, signed webhooks, D1 history, normalized event storage, federated peers, and watchdog health.
- Protected full-sync trigger with bearer authentication, idempotency keys, shared execution lock, run history, and source/peer outcomes.
- JSON/SVG endpoints, service and federation health, historical activity, and a five-minute GitHub Actions watchdog.

**Deployment state:** the repository contains the Worker, numbered database migrations, bootstrap flow, federation protocol, and CI. The Cloudflare Worker still needs account credentials and a first deployment; configure the `FLASH_SYNC_API_TOKEN` repository secret before deploying, then add repository webhooks and optional peer nodes. Until that is done, the scheduled GitHub Actions snapshot above remains the active profile fallback.

**Explore:** [Telemetry architecture and FLASH Sync API](./docs/LIVE_TELEMETRY.md) · [OpenAPI 3.1 contract](./worker/openapi.yaml) · [Fallen Angel desktop source](./worker/src/desktop.js) · [Worker, API routes and SQLite schema](./worker/README.md) · [Machine-readable snapshot](./data/live-telemetry.json)

## 04 / The silver sigil

<div align="center">
  <img src="./assets/flash-skill-insignia.svg" width="88%" alt="Animated silver celestial sigil with wings and technology emblems" />
  <p><sub>THREE DISCIPLINES · ONE CONTINUOUS CRAFT</sub></p>
</div>

## 05 / Visual engineering

<div align="center">
  <img src="./assets/flash-silver-divider.svg" width="100%" alt="Silver ornamental divider" />
</div>

The visual direction is cinematic and monochrome: obsidian, graphite, pewter, and platinum. ComfyUI is the local generative-art workbench; vector assets provide crisp, scalable typography, insignias, and motion.

[Open the ComfyUI art direction and workflow notes](./comfyui/README.md).

## 06 / Engineering fields

| Area | Workbench |
|:--|:--|
| **Artificial intelligence** | Diffusion systems, local inference, model pipelines, creative tooling |
| **Systems engineering** | Desktop software, APIs, networking, diagnostics, reproducible builds |
| **Automation & observability** | Event capture, OCR, telemetry, data processing, watchdogs |
| **Digital experiences** | Web systems, interface design, deployment, infrastructure |

## 07 / Contribution sculpture

<div align="center">
  <img src="./profile-3d-contrib/profile-fallen-silver.svg" width="100%" alt="Animated silver 3D GitHub contribution graph" />
  <a href="https://github.com/flashhez777/flashhez777/actions/workflows/profile-3d.yml"><img src="https://img.shields.io/github/actions/workflow/status/flashhez777/flashhez777/profile-3d.yml?branch=main&style=flat-square&label=3D%20GRAPH" alt="3D contribution graph workflow" /></a>
</div>

## 08 / Engineering doctrine

<div align="center">

| Principle | Practice |
|:--|:--|
| Evidence before assumptions | Test, measure, inspect logs, reproduce |
| Reliability by design | Anticipate failure and design recovery |
| Security as a foundation | Protect secrets, validate inputs, minimize access |
| Performance with intent | Optimize measured bottlenecks |
| Reproducible engineering | Make builds and setup predictable |
| Continuous refinement | Treat mistakes as data |

</div>

<p align="center">
  <img src="./assets/flash-fallen-footer.svg" width="100%" alt="FLASH silver celestial signature" />
  <br/>
  <em>“Even fallen wings can learn to fly.”</em>
  <br/>
  <sub>NODE.JS · PYTHON · C++ · SQLITE · NETWORK ENGINEERING</sub>
</p>
