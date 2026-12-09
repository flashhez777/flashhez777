<p align="center">
  <img
    src="./assets/fallen-angel-hero.svg"
    alt="A cinematic multiverse panorama of separate spiral galaxies, violet and cyan nebulae, suspended planets, and branching spacetime fractures. A small broken halo and drifting feather fragments provide the Fallen Angel motif."
    width="100%"
  >
</p>

<h1 align="center">F L A S H</h1>

<p align="center">
  <strong>ENGINEERING · EXPERIMENTATION · VISUAL DESIGN</strong>
</p>

<p align="center">
  <em>Building practical systems. Exploring the space between code and imagination.</em>
</p>

<p align="center">
  <a href="https://github.com/flashhez777?tab=repositories">EXPLORE PROJECTS</a>
  &nbsp; · &nbsp;
  <a href="https://github.com/flashhez777">GITHUB PROFILE</a>
</p>

---

## About

I explore the intersection of software engineering, systems performance, automation, AI tooling, and visual design. The goal is to understand how things work, build useful tools, and turn ambitious concepts into reliable, maintainable projects.

This repository is the public GitHub profile and visual identity for **FLASH**. Its README is the profile landing page; the accompanying SVG supplies the animated *Fallen Angel — The Multiverse* artwork. It is intentionally lightweight: there is no application runtime, package manager, or external frontend framework.

## Areas of focus

<table>
  <thead>
    <tr>
      <th align="center">01 · SYSTEMS</th>
      <th align="center">02 · COMPUTE & AI</th>
      <th align="center">03 · BUILD & DESIGN</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td align="center">
        <strong>Engineering & performance</strong><br>
        <sub>Architecture · Windows internals · Reliability · Optimization</sub>
      </td>
      <td align="center">
        <strong>AI & GPU workflows</strong><br>
        <sub>Model tooling · Resource-aware execution · Automation</sub>
      </td>
      <td align="center">
        <strong>Tools & visual systems</strong><br>
        <sub>Developer utilities · Open source · SVG · Motion</sub>
      </td>
    </tr>
  </tbody>
</table>

## Selected work

### [COMFY-FLASH OMNI](https://github.com/flashhez777/comfy-flash-model)

An architecture-aware ComfyUI toolkit that coordinates separate image and video model routes through compatible native workflows. The project includes hardware-aware setup, selective model installation, workflow guidance, and cinematic prompt tooling.

The model families remain separate; the project connects them through routing and workflow design rather than presenting them as one merged checkpoint.

[Explore the repository →](https://github.com/flashhez777/comfy-flash-model)

## The visual identity

**Fallen Angel — The Multiverse** is an abstract space scene built around multiple distinct galaxies and pocket realities. Layered nebulae, suspended worlds, and branching spacetime fractures create depth and connect the different regions. The broken halo and feather fragments are intentionally subtle references to the Fallen Angel theme.

The hero lives in [`assets/fallen-angel-hero.svg`](./assets/fallen-angel-hero.svg). It is a self-contained SVG with embedded CSS animation; it does not depend on JavaScript, remote image services, or third-party animation libraries.

## Repository map

| Path | Purpose |
| --- | --- |
| [`README.md`](./README.md) | Public profile landing page and project overview |
| [`assets/fallen-angel-hero.svg`](./assets/fallen-angel-hero.svg) | Responsive animated multiverse hero artwork |
| [`AGENTS.md`](./AGENTS.md) | Canonical repository-wide design and engineering guidance |
| [`.github/copilot-instructions.md`](./.github/copilot-instructions.md) | Concise instructions for GitHub Copilot |

## Working on this repository

This repository is intentionally small and static. There is currently no application build, package installation, or automated test command to run.

When editing it:

1. Keep the profile README, hero artwork, and repository guidance consistent.
2. Use repository-relative paths for local assets and verify that links point to real files.
3. Keep the SVG self-contained, responsive, valid XML, and free of external dependencies or tracking.
4. Preserve meaningful alternative text, the SVG title and description, and the established multiverse composition.
5. Review the rendered profile on GitHub after visual changes; a local Markdown preview is not a substitute for checking the hosted result.

To validate the hero's XML structure with Python's standard library:

```bash
python -c "import xml.etree.ElementTree as ET; ET.parse('assets/fallen-angel-hero.svg'); print('SVG XML: OK')"
```

## Accessibility and motion

The SVG contains slow ambient motion for galaxy rotation, nebula drift, star shimmer, dust, and spacetime light. It avoids flashing and uses a static presentation for print.

The current design intentionally keeps animation present when `prefers-reduced-motion: reduce` is active, but changes it to much slower, lower-amplitude movement. This is a deliberate project design choice. The SVG also defines a hover pause for contexts in which the SVG document itself receives pointer events. GitHub's image rendering and sanitization may differ from a standalone browser, so verify the hosted profile when checking the final behavior.

---

<p align="center">
  <em>Many worlds. One direction. Keep building.</em>
</p>
