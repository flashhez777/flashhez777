# FLASH Visual Identity — Obsidian / Fallen Angel

## Core direction

A fallen-angel gothic identity: cathedral-scale silhouettes, blackened
architecture, feathered wings, a fractured halo, thorned filigree, moonlit
haze and quiet metallic detail. The mood is nocturnal, solemn, elegant,
technical and cinematic—not neon cyberpunk and not generic purple gaming UI.

## Palette

| Token | Hex | Use |
|---|---|---|
| Obsidian | `#07060B` | Main canvas and deepest shadow |
| Black plum | `#120D17` | Secondary surfaces |
| Ash silver | `#D8D1DA` | Primary type, borders and wing highlights |
| Bone white | `#EEE8F0` | High-contrast labels and glints |
| Dust mauve | `#B0A3B5` | Secondary labels and atmospheric light |
| Fallen garnet | `#762D45` | Restrained accent and edge glow |
| Dried rose | `#8D718C` | Secondary accent and ornamental gradients |
| Tarnished metal | `#796D80` | Muted detail and inactive states |


## Onyx-Dark website system

The standalone repository website uses a quieter onyx-dark expression of the same identity:
deep neutral surfaces, ash-silver type, muted mauve atmosphere and restrained garnet accents.
It is intentionally more editorial and less ornament-heavy than the profile artwork.

| Website token | Hex | Use |
|---|---|---|
| Onyx | `#08090C` | Main canvas |
| Deep onyx | `#050609` | Contrast / deepest surface |
| Surface | `#0E1015` | Cards and navigation |
| Raised surface | `#13161D` | Interactive panels |
| Ash silver | `#E5E2E9` | Primary text |
| Muted silver | `#92919D` | Secondary text |
| Mauve | `#94849B` | Quiet visual accent |
| Garnet | `#8C3E59` | Primary accent / focus detail |

The website uses semantic HTML, local CSS and JavaScript, system-font fallbacks
with `gg sans` first, responsive layouts, keyboard navigation and a
`prefers-reduced-motion` fallback. Its telemetry panel reads the committed
public-data JSON snapshot; it does not pretend to be a private or streaming API.

The static GitHub Pages site is separate from the Cloudflare Worker. The Worker
remains a local development runtime and no hosted Worker endpoint is implied.

## Discord-default typography

Use Discord's custom **gg sans** family first wherever the viewing
environment already provides it. The common fallback stack is
`"gg sans", "Helvetica Neue", Helvetica, Arial, sans-serif`. Keep UI copy,
labels, names, headings and profile SVG text in this clean sans-serif family.
Use normal font style; semibold weights are appropriate for labels and
display headings, while body copy remains readable at regular weight.

Discord states that gg sans is not an open-source font. Do not download,
bundle, embed, subset, convert or redistribute its font files in this
repository. Only reference the family name. A viewer without gg sans uses
the system fallbacks. Technical values, source snippets and telemetry
readouts may retain an explicit monospace stack where appropriate.

The GitHub README is rendered by GitHub's own Markdown interface and cannot
reliably install a custom typeface. Use plain Unicode/ASCII text rather than
decorative Fraktur letterforms so the interface's default sans-serif remains
in control.

Official font reference:
https://support.discord.com/hc/en-us/articles/9507780972951-gg-sans-Font-Update-FAQ

## Animated fallen-angel background

The profile hero uses a full-width fallen-angel scene with feathered wings,
a fractured celestial halo, cathedral silhouettes and drifting feathers.
Its luminous white treatment slowly crossfades into ash-grey monochrome and
returns to silver, while halo and feather accents move independently. The
local dashboard uses the same artwork as a subdued background with a
white-to-ash grayscale cycle; UI panels retain dark translucent surfaces
for contrast. Respect reduced-motion preferences.

## 4K UHD 3D artwork

- `profile-3d-contrib/profile-fallen-silver.svg` is a vector 3840 × 2160
  UHD canvas. Each dated contribution cube receives its own staggered
  transform/opacity animation, while language slices, labels, radar and
  orbital details animate independently.
- `assets/flash-3d-badges.svg` is a 3840 × 2160 UHD composition. Its five
  technology plates float independently, with rotating depth orbits,
  drifting glints and ambient particles.
- Both assets retain SVG vector geometry so browsers can scale them without
  raster pixelation. They provide reduced-motion handling where supported.
  A browser or image host may choose its own rasterization size and may not
  honor every SVG animation feature.

## Motifs and motion

Use balanced feathered wings, celestial rings, broken or offset halos,
pointed arches, lancet windows, subtle stars, smoke-like radial gradients
and thin ornamental geometry. Animation should be slow and deliberate:
orbital rotation, feather drift, a muted garnet light passing across silver,
and low-amplitude breathing. Keep motion layered and legible; never obscure
text, data or attribution.

## Asset guidance

- Keep contribution language colors distinguishable and maintain contrast.
- Preserve credited third-party Discord portraits and decoration artwork.
  Those assets remain the property of their respective creators/rightsholders.
- Use the Obsidian / Ash Silver / Fallen Garnet tokens in README assets,
  telemetry art and the local Fallen Angel desktop.
- Use the Discord-default gg sans-first system font stack consistently;
  do not apply blackletter fonts or artificial global italics to interface
  copy.
- Keep GitHub Actions badges dark and low-contrast. Do not include cloud
  deployment or hosted-service status badges.

The GitHub profile page chrome itself is controlled by GitHub. Repository
styling applies to the README composition, SVG assets, badges and local
dashboard UI.
