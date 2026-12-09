# GitHub Copilot instructions — FLASH profile

Before editing, read the repository-root [`AGENTS.md`](../AGENTS.md). It is the canonical source for repository purpose, current design direction, SVG requirements, security, and verification.

## Project context

- This is FLASH's public GitHub profile and visual identity repository, not a general-purpose application.
- The root `README.md` is the profile landing page. The hero is `assets/fallen-angel-hero.svg`.
- The current art direction is **Fallen Angel — The Multiverse**: multiple distinct galaxies and pocket realities, layered violet/cyan/warm nebulae, suspended planets, and branching spacetime fractures.
- Keep the Fallen Angel reference abstract. Do not introduce a human portrait or literal angel into the hero unless explicitly requested.
- Do not revert to the older monochrome/eclipse composition or treat a simple recolor as a new composition.

## Implementation expectations

- Inspect the relevant files and history before editing. Preserve unrelated work and keep changes scoped to the task.
- Keep the SVG self-contained, valid XML, responsive, and free of remote dependencies, JavaScript animation, telemetry, or tracking.
- Preserve the SVG title/description, accurate README alternative text, stable IDs, and the `1600 × 640` viewBox unless asked otherwise.
- Motion must remain slow, subtle, and non-flashing. The explicit design requirement keeps very slow, low-amplitude animation active under `prefers-reduced-motion: reduce`; preserve that behavior.
- Keep Markdown, relative links, and project descriptions accurate. Do not invent capabilities, metrics, badges, contact information, or deployment status.
- Never expose secrets or private information in this public repository.

## Verification and reporting

- Run only checks that the repository actually supports; do not invent build or test commands.
- For SVG changes, parse the XML and inspect IDs, references, dimensions, accessibility text, and motion rules.
- Check local paths and links, inspect the final diff, and report precisely what was and was not verified.
- Do not claim a commit, push, merge, or deployment unless confirmed.
