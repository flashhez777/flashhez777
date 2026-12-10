# GitHub Copilot instructions — FLASH profile

Before editing, read the repository-root [`AGENTS.md`](../AGENTS.md). It is the canonical source for repository purpose, current design direction, SVG requirements, security, and verification.

## Project context

- This is FLASH's public GitHub profile and visual identity repository, not a general-purpose application.
- The root `README.md` is the profile landing page. The hero is `assets/fallen-angel-hero.svg`.
- The current art direction is **Fallen Angel — Living Nebula**, based on the supplied astronomical reference: rust-red and ember-orange gas, pearl-white smoke filaments, a dark central cavity, an electric-blue star cluster, and a dense star field.
- Preserve the original photographic nebula texture and its irregular cloud structure. Do not replace it with generic vector waves, simple gradients, galaxy icons, orbital frames, planets, or unrelated decorative graphics.
- Keep the Fallen Angel reference abstract. Do not introduce a human portrait or literal angel into the hero unless explicitly requested.

## Recently added repositories and profile views

- The README repository tabs are generated between `RECENT_PUBLIC_REPOSITORIES` markers by `scripts/update_profile_readme.py`. Edit the generator and tests, not the generated block.
- Show only the newest four public repositories owned by `flashhez777`, ordered by creation date; exclude the profile repository and all private repositories.
- Tabs depend only on repository name, creation date, and URL. Description or language edits must not cause README commits.
- The `.github/workflows/recent-repositories.yml` workflow polls every five minutes and also supports manual `workflow_dispatch`. GitHub may delay scheduled jobs, so describe it as a five-minute polling cadence rather than instantaneous real-time updates.
- The workflow uses `GITHUB_TOKEN` with `contents: write`, runs the standard-library unit tests, and commits only when the rendered README block changes.
- The Komarev counter key is `flashhez777`; it measures aggregate image hits, not unique people or outbound link clicks. GitHub Camo prevents visitor-level identification. Do not claim individual visitor or click tracking.

## Implementation expectations

- Inspect the relevant files and history before editing. Preserve unrelated work and keep changes scoped to the task.
- Keep the SVG self-contained, valid XML, responsive, and free of remote dependencies, JavaScript animation, telemetry, or tracking.
- Preserve the embedded WebP reference texture, accessible SVG title/description, accurate README alternative text, stable IDs, and the `2048 × 1236` viewBox unless asked otherwise.
- Motion should be ambient and non-flashing. Preserve separate slow animation for camera drift, nebula illumination, dust, stars, and glints.
- The explicit design requirement keeps animation active under `prefers-reduced-motion: reduce`, with much slower cycles and lower-amplitude movement.
- Preserve original contributor name colors and animate only opacity, brightness, and matching-color neon glow: literally.shadow red (#ff3b4f), wept white (#ffffff), rockykln blue (#42a5ff), and flash black–white monochrome. Do not use rainbow cycling or hue rotation.
- Under `prefers-reduced-motion: reduce`, fully disable contributor-name animation and glow while preserving the original static colors.
- Keep flash and the HELPER role wordmark in black–white monochrome gradients. Flash's HELPER `</>` code glyph uses a grey-to-white gradient inside a black mini-hexagon.
- Keep the README layout editorial and restrained: a visible nebula masthead with explicit intrinsic dimensions, a concise profile introduction, three focus areas, one featured project, and the contributor row. Prefer GitHub-compatible HTML and Markdown over unsupported custom CSS.
- Wept's DEV icon is a white `</>` glyph inside a compact black mini-hexagon.
- RockyKln's DEV icon is a blue `#42a5ff` `</>` glyph inside a compact black mini-hexagon.
- Flash's HELPER code icon is a grey-to-white `</>` glyph inside a compact black mini-hexagon.
- Keep all three mini-hexagon assets on the same 22×18 canvas and use centered role-row containers in the contributor table. Align the code icon and role wordmark vertically.
- Keep Markdown, relative links, and project descriptions accurate. Do not invent capabilities, metrics, badges, contact information, or deployment status.
- Never expose secrets or private information in this public repository.

## Verification and reporting

- Run only checks that the repository actually supports; do not invent build or test commands.
- For SVG changes, parse the XML and inspect IDs, references, dimensions, accessible text, embedded image data, and motion rules. Verify contributor wordmark animation stops under `prefers-reduced-motion: reduce`.
- Check local paths and links, inspect the final diff, and report precisely what was and was not verified.
- Do not claim a commit, push, merge, or deployment unless confirmed.
