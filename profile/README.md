# FLASH profile data

This directory contains the public-safe inputs used by the profile generator.

## `updates.json`

Add one entry when a durable discovery, research result, completed project milestone, or new skill is worth documenting publicly. Keep entries factual, concise, and supported by a public HTTPS source. Do not put credentials, private conversation excerpts, private repository details, personal secrets, or information that should not be public here.

Example entry:

```json
{
  "id": "gpu-memory-planning-2026-12",
  "date": "2026-12-20",
  "kind": "research",
  "area": "GPU inference",
  "title": "VRAM-aware inference planning",
  "summary": "Researched memory budgeting and tiled execution strategies for large image-generation workloads.",
  "source_url": "https://github.com/flashhez777/comfyui-latent-nodes"
}
```

Allowed `kind` values: `discovery`, `research`, `project`, `milestone`, and `learning`.

Entries are intended to be append-only: add a new record rather than silently rewriting the history of earlier discoveries. The generator validates the schema, date, unique ID, lengths, kind, and HTTPS source before publishing the entries in the profile README.

## What the automation can and cannot discover

The GitHub Actions job scans **public GitHub repository metadata** for the `flashhez777` account and refreshes the generated project list. It runs once per day, can be started manually, and runs when profile data or the generator changes.

It cannot access private repositories, private conversations, local/offline work, browser history, or research that has not been recorded in this file. When an important new discovery happens in a conversation or project, capture a public-safe summary here (or ask the assistant to publish the update). The workflow then regenerates the visible README section.

The long-form biography is deliberately curated rather than rewritten by a bot. This prevents a commit message, repository description, or other unreviewed external text from silently changing personal claims in the public profile.
