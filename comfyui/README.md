# FLASH / ComfyUI Visual Pipeline

This directory defines the reproducible ComfyUI art direction for the GitHub profile. The goal is to create a cinematic, high-detail background plate that complements the hand-authored animated SVG insignia and typography.

## Recommended ComfyUI workflow

Use the ComfyUI workflow template **MiniMax-H3-Image: Text to Image**.

- Template name: image_minimax_h3_image_t2i
- Workflow page: https://www.comfy.org/workflows/image_minimax_h3_image_t2i
- Model family: MiniMax H3 Image
- Intended use: wide profile hero/background plate, not text rendering.

This is a distinct image-generation workflow. Do not select the user's MiniMax-H3 video/ref2va checkpoint as an image checkpoint; use the image template above or an equivalent installed text-to-image checkpoint.

## Art direction prompt

Use this prompt as the positive prompt:

> Ultra-wide cinematic gothic editorial key visual for a premium software engineer identity, symmetrical monumental silver angel wings extending from a central obsidian cathedral crest, intricate platinum feather filigree, finely engraved concentric celestial halo rings, dark polished graphite architecture, subtle silver dust suspended in deep black atmosphere, soft volumetric silver shafts of light, realistic brushed metal and carved stone materials, restrained monochrome palette of obsidian black, graphite, pewter and platinum, high contrast but preserved shadow detail, precise symmetry, sophisticated luxury art direction, elegant negative space in the center for a separately typeset title, refined 3D depth, photoreal material response, no words, no letters, no logos, no watermark, no cyan, no blue, no neon, no clutter.

Negative prompt:

> text, typography, letters, watermark, signature, logo, low resolution, oversaturated colors, cyan, blue, neon glow, asymmetrical wings, extra wings, malformed feathers, cartoon, flat clipart, noisy background, busy composition, cropped central crest, distorted geometry.

## Composition and output

- Aspect ratio: 16:9.
- Keep a clear title-safe region through the central third.
- Keep wing tips inside the frame; leave breathing room around all edges.
- Generate at the highest practical resolution supported by the selected ComfyUI workflow.
- Export PNG for the master asset. Use SVG for text, emblems, and animated details so the title stays sharp.
- Suggested repository destination after generation: assets/flash-comfyui-hero.png.
- The README can then layer the generated background plate with the current animated vector title and dividers.

## Cost and reproducibility

The Comfy Cloud template uses hosted GPU execution, billed by active GPU time; the estimator cannot reliably predict the total. No paid Comfy Cloud generation is launched by merely saving this art direction. Run it on a local ComfyUI GPU at no hosted-cloud cost, or explicitly approve a hosted Comfy Cloud run before submitting one.

Keep the generated seed, template name, model/version, output resolution, prompt, and generation date in a sidecar metadata file so later visual revisions are reproducible.
