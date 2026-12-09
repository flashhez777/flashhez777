# GitHub Copilot instructions — FLASH profile

Before making changes, read the repository-root `AGENTS.md`. It is the detailed project guidance and remains the primary source of truth. These Copilot instructions make the key constraints explicit for Copilot surfaces that load `.github/copilot-instructions.md`.

## Project identity

- This repository is FLASH's public GitHub profile and visual-identity site, not a generic application.
- Preserve the established Fallen Angel / cosmic void art direction: spacious, atmospheric, celestial, restrained, monochrome or near-monochrome, and cohesive.
- The hero artwork is an abstract universe, not a character portrait. Do not add a human character, literal angel, or portrait to the main hero unless explicitly requested.
- Preserve existing identity, messaging, navigation, responsive composition, and established assets unless the task specifically requests a change.
- Prefer the smallest complete change. Avoid unrelated rewrites, speculative features, and unnecessary dependencies.

## Engineering expectations

- Inspect the existing files, dependencies, deployment configuration, and relevant history before editing. Do not assume a framework or build command.
- Preserve semantic HTML, keyboard access, visible focus, contrast, responsive behavior, and meaningful alternative text.
- For SVG, keep valid XML, a deliberate `viewBox`, stable IDs/references, bounded complexity, and no broken relative asset paths.
- Make motion intentional, subtle, and non-flashing. Respect the task's explicit reduced-motion requirements and provide practical pause/static alternatives where feasible.
- For the current Fallen Angel multiverse hero, follow the durable visual and motion decisions in the repository-root `AGENTS.md`; it supersedes older monochrome/eclipse-era composition notes for this asset.
- Do not introduce hidden network calls, telemetry, tracking pixels, obfuscated code, or unreviewed external dependencies.
- Never commit secrets, tokens, private notes, personal archives, or credentials.

## Verification and Git

- Run only checks actually defined by the repository. Do not invent test scripts or claim checks passed without observing their results.
- Review the final diff for unrelated edits, accidental deletions, broken links/assets, accessibility regressions, and exposed secrets.
- Preserve unrelated work. Do not force-push, rewrite history, or use destructive cleanup.
- Report exactly what changed and what was or was not verified. Do not claim a commit, merge, or deployment unless confirmed.
- Keep private memory/archive content in its designated private repository; do not put it in this public profile repository.
