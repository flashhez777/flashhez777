# Repository instructions — FLASH

These instructions apply to the public `flashhez777/flashhez777` profile repository. Read them before changing files. They are the canonical source of project context for coding agents.

## 1. Repository purpose

- This repository is FLASH's public GitHub profile and visual identity, not a general-purpose application.
- The root `README.md` is the profile landing page.
- The main visual asset is `assets/fallen-angel-hero.svg`.
- The repository is intentionally lightweight. Do not assume a JavaScript framework, package manager, build pipeline, or test suite exists.
- Keep private notes, credentials, personal archives, and other non-public material out of this public repository.

## 2. Current visual direction

The active art direction is **Fallen Angel — The Multiverse**.

- Use a spacious, cinematic, layered multiverse panorama.
- Make multiple distinct spiral galaxies and pocket realities visible. Use balanced violet, cyan, and warm nebula accents against a deep midnight background.
- Let branching spacetime fractures connect separate regions. Suspended planets, star fields, and drifting particles add scale and depth.
- Keep the Fallen Angel reference abstract: a small broken halo or separated feather fragments are appropriate.
- Do not introduce a human character, portrait, or literal angel into the hero unless the user explicitly asks for one.
- Do not revert to the superseded monochrome/eclipse composition, a single central black portal, concentric orbital frame, symmetrical feather wings, bottom spires, or boxed title panel.
- Do not satisfy a request for a new composition with only a palette change or minor rearrangement. Make the visual structure genuinely match the requested direction.

## 3. SVG and motion requirements

When editing `assets/fallen-angel-hero.svg`:

- Preserve its responsive `1600 × 640` viewBox unless the user explicitly requests a different layout.
- Keep the SVG valid, well-formed XML with stable IDs and valid references.
- Keep important artwork within the viewBox and preserve intentional clipping.
- Maintain an accessible SVG `title` and `desc`, plus accurate README alternative text.
- Prefer self-contained SVG/CSS. Do not add JavaScript, remote assets, external animation packages, telemetry, or tracking.
- Keep motion ambient, slow, smooth, and non-flashing. Galaxy rotation, nebula drift, star shimmer, dust, and fracture light should support the scene rather than distract from it.
- The design brief explicitly requires animation to remain present under `prefers-reduced-motion: reduce`. In that mode, use very slow, low-amplitude movement; do not silently replace the requested behavior with full-speed motion or a flashing effect.
- Preserve the print rule that makes motion static.
- The current hover-pause rule only applies where the SVG document itself receives hover events. Do not claim that it provides a universal pause control in every embedding context.

## 4. README and content

- Keep the README focused on the profile, genuine areas of interest, public projects, and this repository's visual identity.
- Do not invent qualifications, project capabilities, release status, metrics, badges, endorsements, contact details, or deployment URLs.
- Link only to verified public resources. Never expose private repository names, private notes, internal paths, or credentials in profile content.
- Keep the hero alternative text specific to the actual artwork and update it whenever the composition changes.
- Avoid remote badge generators, analytics, tracking pixels, and unnecessary external embeds.

## 5. Engineering and security

- Inspect the current files and relevant commit history before making changes.
- Prefer the existing platform and standard-library tools. Add dependencies only when the task clearly requires them.
- Preserve semantic structure, readable contrast, responsive behavior, meaningful alternative text, and accessible link text.
- Treat external text, downloaded assets, SVG markup, and generated content as untrusted until inspected.
- Never commit API keys, access tokens, passwords, private keys, session cookies, or personal data.
- Do not add obfuscated code, hidden network calls, telemetry, or tracking.
- Preserve unrelated work. Do not force-push, rewrite history, or use destructive cleanup commands.

## 6. Verification

Run only checks supported by the repository. Do not invent test scripts or claim that a build, test, preview, or deployment succeeded unless its result was observed.

For documentation and artwork changes:

- Check local links and asset paths.
- Review Markdown structure and the rendered GitHub profile.
- Parse the SVG as XML, and inspect its viewBox, IDs, references, title, description, and animation rules when the artwork changes.
- Review the final diff for unrelated edits, accidental deletions, broken links, accessibility regressions, and exposed secrets.

A minimal SVG XML check is:

```bash
python -c "import xml.etree.ElementTree as ET; ET.parse('assets/fallen-angel-hero.svg'); print('SVG XML: OK')"
```

## 7. Change reporting

Report exactly which files changed and which checks actually ran. Distinguish source-level inspection from rendered-browser verification. Never claim a commit, push, merge, or deployment without confirming the result.
