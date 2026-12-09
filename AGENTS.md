# AGENTS.md — Flash project instructions

These instructions apply to the entire `flashhez777/flashhez777` repository.

## Project identity and design direction

- Treat this repository as Flash's public GitHub profile and visual identity site, not as a generic application.
- Preserve the established **Fallen Angel / cosmic void** art direction: spacious, atmospheric, celestial, restrained, and cohesive.
- Prefer the existing monochrome or near-monochrome visual language, orbital geometry, eclipses, stars, nebulae, and abstract feather-like forms.
- Do not introduce a human character, portrait, or literal angel into the main hero artwork unless the user explicitly requests one.
- Keep the existing identity, messaging, navigation, and overall composition intact unless the task specifically asks to redesign them.
- Make the smallest complete change that solves the task. Avoid unrelated rewrites, speculative features, and unnecessary dependencies.

## Working method

1. Inspect the repository structure, current branch, recent relevant changes, and existing conventions before editing.
2. Read the relevant source files and existing build, lint, test, and deployment configuration. Do not assume a framework or command that is not present.
3. Establish the current behavior before changing it. Trace dependencies and callers when modifying shared assets or components.
4. Implement the requested change with a focused diff. Preserve unrelated user work and existing content.
5. Run the most relevant available checks, inspect their output, and review the final diff for regressions.
6. Report what changed, what checks actually ran, and any remaining limitations. Never claim a test, build, preview, deployment, or verification succeeded unless it was run and its result was observed.

## Visual design, SVG, and motion

- Keep layouts responsive and verify that content remains readable on narrow screens as well as desktop.
- Maintain semantic HTML, meaningful alternative text, keyboard accessibility, visible focus states, and sufficient text contrast.
- For SVG, use valid, well-formed XML; set an appropriate `viewBox`; keep important shapes inside the viewBox; and avoid unnecessary filters, excessive path complexity, and oversized embedded raster data.
- Prefer self-contained assets where practical. Do not add remote dependencies or third-party trackers for decorative effects.
- Motion should feel intentional and smooth, not distracting. Avoid flashing, rapid strobing, or large unexpected movement.
- Normally provide a reduced-motion alternative. When the user's explicit design brief requires animation to remain active with reduced-motion enabled, preserve that requested behavior while keeping it subtle and non-flashing; add a practical pause or static alternative where feasible.
- Do not replace a working design or asset with a placeholder, blank state, or unrelated visual concept.

## Engineering and security

- Prefer native platform capabilities and the repository's existing toolchain over adding dependencies.
- Validate external input and escape untrusted content before rendering it.
- Never commit API keys, access tokens, passwords, private keys, session cookies, personal data, or other secrets. Use environment variables or an established secret manager when a task genuinely requires credentials.
- Do not add opaque/minified code, obfuscated scripts, hidden network calls, telemetry, or tracking pixels.
- Treat downloaded files, generated code, SVG markup, and external responses as untrusted until inspected.
- Keep file names, links, metadata, and asset references consistent. Check for broken relative paths and case-sensitive path mismatches.

## Git and change management

- Work on the current task's intended branch. Do not silently switch branches or overwrite another branch's work.
- Use clear, scoped commit messages that describe the actual change.
- Never use force-push, destructive history rewriting, hard resets, or broad cleanup commands that could discard work unless the user explicitly authorizes that exact operation.
- Do not discard, overwrite, or reformat unrelated user changes.
- For pull requests the user asks to complete, inspect the diff, mergeability, required checks, and review status; complete the requested merge when repository rules and checks permit it. If blocked, report the exact blocker rather than bypassing protections.
- Do not claim a change is committed, pushed, merged, or deployed without confirming the corresponding result.

## Verification

- Discover and use the checks defined by the repository; do not invent package scripts.
- For documentation and profile-site changes, check Markdown/HTML structure, local asset paths, links where practical, and `git diff --check` when a local checkout is available.
- For SVG changes, parse the SVG as XML and inspect its dimensions, viewBox, IDs/references, animation behavior, and rendering in the target context where possible.
- For code changes, run the focused tests first, then relevant broader checks.
- Review the final diff for accidental deletions, unrelated formatting changes, exposed secrets, broken links, and accessibility regressions.

## Scope boundaries

- Keep private research, credentials, personal archives, and non-public notes out of this public repository.
- Store private memory/archive material only in the designated private repository when the user explicitly requests that workflow.
- Store generated images in the designated image-storage repository only when the user requests archiving and the upload can be verified.
- These instructions guide work in this repository; they do not prove that a local Codex desktop session is signed in, that a deployment is configured, or that another repository has the same instructions.


## Fallen Angel multiverse hero — durable design memory

- The hero asset is `assets/fallen-angel-hero.svg`. Its current direction is a full-width, layered multiverse panorama: distinct spiral galaxies and pocket realities, colored nebula clouds, suspended planets, and branching spacetime fractures that visibly connect separate universes.
- Do not revert to the previously rejected composition: a large central eclipse/black portal, concentric orbital frame, symmetrical feather wings, bottom spires, or a boxed left title panel. The user explicitly asked for a genuinely different multiverse composition rather than another recolor or rearrangement.
- Keep the Fallen Angel connection abstract: a small broken-halo / feather-fragment relic is acceptable; do not introduce a human character, portrait, or literal angel into the hero.
- Keep the atmosphere spacious and cinematic. Use a restrained midnight palette with distinct but balanced violet, cyan, and warm nebula accents. The multiverse must be legible through multiple separate galaxies and realities, not just a single portal.
- Motion is an explicit requirement: use self-contained CSS/SVG animation for gentle galaxy rotation, nebula drift, star shimmer, dust movement, and spacetime-fracture light. No JavaScript or remote animation dependencies.
- The user explicitly wants animation to remain present under `prefers-reduced-motion: reduce`. In that mode, keep motion very slow, subtle, and low-amplitude; never flash or strobe. Provide a practical pause affordance such as hover pause where the embedding context supports it, and keep print output static.
- Preserve the responsive `1600 × 640` viewBox, meaningful SVG title/description, valid XML, stable IDs, and README alternative text that accurately describes the asset.
- Treat this section as durable project context for Codex-style agents. Update it when the user explicitly changes these hero requirements; do not store secrets, private personal data, or unrelated conversation history in this public repository.
