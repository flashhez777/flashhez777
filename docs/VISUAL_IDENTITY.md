# FLASH Visual Identity — Obsidian / Fallen Angel

## Core direction

A fallen-angel gothic identity: cathedral-scale silhouettes, blackened architecture, feathered wings, a fractured halo, thorned filigree, moonlit haze, and quiet metallic detail. The mood is nocturnal, solemn, elegant, technical, and cinematic—not neon cyberpunk and not generic purple gaming UI.

## Palette

| Token | Hex | Use |
|---|---|---|
| Obsidian | `#07060B` | Main canvas and deepest shadow |
| Black plum | `#120D17` | Secondary surfaces |
| Ash silver | `#D8D1DA` | Primary type, borders, wing highlights |
| Bone white | `#EEE8F0` | High-contrast labels and glints |
| Dust mauve | `#B0A3B5` | Secondary labels and atmospheric light |
| Fallen garnet | `#762D45` | Accent, active states, restrained edge glow |
| Dried rose | `#8D718C` | Secondary accent and ornamental gradients |
| Tarnished metal | `#796D80` | Muted detail and inactive states |

## Animated fallen-angel background

The profile hero uses a full-width fallen-angel scene with enormous feathered wings, a fractured celestial halo, cathedral silhouettes and drifting feathers. Its luminous white treatment slowly crossfades into ash-grey monochrome and returns to silver, while the halo and feather accents move independently. The local dashboard uses the same artwork as a subdued, slowly drifting background with a white-to-ash grayscale cycle; UI panels retain dark translucent surfaces for contrast. Both treatments provide a reduced-motion fallback.

## Vampyric typography

Use UnifrakturMaguntia as the primary blackletter face, with Old English Text MT, Cloister Black and Georgia as platform fallbacks. All display text, labels, names and interface copy use a heavy italic treatment. Keep uppercase metadata tracked and small, but preserve high contrast and legibility. The dashboard loads the web font when online and falls back locally without blocking the interface.

## Typography and layout

Use a restrained serif display face for identity and large editorial titles, paired with a clean sans-serif for controls and a monospace face for telemetry, code, and system status. Favor symmetrical composition, generous black negative space, narrow metallic rules, fine borders, and precise grid alignment.

## Motifs and motion

Use balanced feathered wings, celestial rings, broken or offset halos, pointed arches, lancet windows, subtle stars, smoke-like radial gradients, and thin ornamental geometry. Animation should be slow and deliberate: orbital rotation, feather drift, a muted garnet light passing across silver, and low-amplitude breathing. Respect reduced-motion preferences.

## Asset guidance

- Keep the contribution graph's language-specific colors distinguishable; use restrained, legible hues rather than flattening every language to one color.
- Preserve credited third-party Discord portraits and decoration artwork; the Rocky portrait slot uses the supplied fully transparent Discord avatar. Its surrounding section, name, username and orbit accents use neutral ash-silver; the animated Rocky decoration is desaturated. The build skips avatar grayscale conversion when the source image has zero visible alpha.
- Use the same Obsidian / Ash Silver / Fallen Garnet tokens in README assets, telemetry art, and the local Fallen Angel desktop.
- Keep GitHub Actions badges dark and low-contrast. Do not include cloud deployment or hosted-service status badges.

The GitHub profile page chrome itself is controlled by GitHub. Repository styling applies to the README composition, SVG assets, badges, and local dashboard UI.
