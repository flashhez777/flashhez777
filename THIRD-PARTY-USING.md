# FLASH — Third-Party Materials and Use Policy

**Version:** 1.0  
**Effective:** 2026-11-30

The [LICENSE](./LICENSE) covers only original material that flashhez777 owns
or is authorized to license. It does not absorb, replace or override the
terms of a third-party component.

## 1. Core rule

Before copying, embedding, modifying, redistributing or commercially using a
third-party item, verify its owner, current license or terms, permitted use,
redistribution rights, attribution/notice requirements and modification rules.
Public availability on a CDN, GitHub, Discord, a package registry or a search
engine does not make an item public domain.

## 2. Identified third-party material

### Discord avatars, decorations and identity assets

The profile artwork may include Discord-served avatars, portraits, decoration
animations, names, usernames, logos or other material associated with Discord
users. Those assets remain owned or controlled by their respective creators,
users or licensors. The repository's visual composition does not transfer
ownership of a portrait or decoration to FLASH.

Do not extract, republish, sell, alter or use an individual's portrait or a
Discord decoration outside the permissions granted by its owner and the
applicable Discord terms. Displaying an asset supplied for a credit card is
not a blanket redistribution license.

### Discord gg sans typeface

Discord identifies gg sans as its custom default typeface and states that it
is not open source. The Discord credit SVGs reference the gg sans family name
first in a CSS/SVG fallback stack; this repository does not bundle, embed,
download or redistribute Discord font software.

If gg sans is not already available in the viewing environment, the renderer
uses the listed Helvetica/Arial sans-serif fallbacks. Do not add Discord font
binaries to this repository without a license that expressly permits the
intended distribution and use.

Official notice:
https://support.discord.com/hc/en-us/articles/9507780972951-gg-sans-Font-Update-FAQ

### Discord trademarks and platform identity

Discord names, logos, interface elements, badges and other marks remain
subject to Discord's trademark and brand rules. References identify a
platform or source and do not imply sponsorship, endorsement or affiliation.

### GitHub, profile data and badges

GitHub names, logos, marks, API responses, contribution information, profile
data and service interfaces remain subject to GitHub's terms, documentation
and applicable third-party rights. The contribution graph uses GitHub
contribution-calendar data; FLASH claims no ownership of GitHub's service,
API, trademarks or underlying user activity data. Shields.io badge images
and third-party badge content remain subject to their own terms.

### Upstream 3D contribution generator

The workflow checks out
[yoshi389111/github-profile-3d-contrib](https://github.com/yoshi389111/github-profile-3d-contrib)
at pinned revision 7d95e7d4cdc028dd1e1cbd957d65f35efb12ae39. The upstream
LICENSE declares the MIT License and copyright (c) 2021 SATO, Yoshiyuki.

The upstream MIT license remains separate from this FLASH proprietary
license. It permits use, modification, distribution, sublicensing and sale
of that upstream software subject to inclusion of its copyright and
permission notice, and provides the software without warranty. FLASH's
original modifications and composition do not claim ownership of the
upstream code.

MIT license source:
https://github.com/yoshi389111/github-profile-3d-contrib/blob/7d95e7d4cdc028dd1e1cbd957d65f35efb12ae39/LICENSE

### Google Fonts and authored typography

The local dashboard imports UnifrakturMaguntia from Google Fonts for its
gothic visual theme. The externally served font remains subject to its own
font license and delivery terms. FLASH does not claim ownership of Google
Fonts or the upstream typeface.

No external font file should be copied into the repository unless its
license and required notices have been reviewed. Discord's gg sans binary
is not downloaded or bundled by this repository.

## 3. Software dependencies

The local Worker declares Wrangler, esbuild and javascript-obfuscator as
direct development dependencies in worker/package.json. Each dependency,
transitive package and build tool remains under its own license and notices.
A package manifest is not a replacement for the package's actual license.

Before redistributing a bundled build, review the exact installed dependency
versions, their licenses, notices and special redistribution conditions.
The repository may also use GitHub-hosted Actions, runner images, Python
packages, FFmpeg, CairoSVG, browser tooling or other build-time software.
Their rights and obligations are separate from this License. Consult each
workflow, package manifest, pinned action revision and dependency metadata
for the exact version in use.

## 4. Third-party data and external services

Public GitHub data, Discord CDN responses, external profile assets, API
responses, hosted fonts and badge-service responses are not converted into
FLASH-owned content by downloading or rendering them. Use each source only
through documented interfaces and within its applicable terms, rate limits,
privacy requirements and permissions. Do not claim a data source is
authoritative beyond what it actually provides.

## 5. Contributions and asset submissions

A contributor must have permission to submit every third-party item included
in a pull request. Include its source URL, creator/rightsholder, license or
permission basis, attribution requirements and modification history where
relevant.

Do not submit assets downloaded from a CDN without redistribution rights,
unlicensed fonts, portraits, decorations, logos or music, proprietary
employer/customer assets, credentials, private data, or assets with
incompatible license obligations. The Owner may decline or remove material
whose provenance or permission cannot be established.

## 6. No implied endorsement or sublicensing

Third-party marks and services are used only for identification,
compatibility, attribution or the specific purpose permitted by their
owners. Nothing in this policy grants a sublicense to a third-party asset
or suggests that its owner endorses FLASH or this repository.

## 7. Reporting a rights issue

Report an asset, attribution or licensing concern through
https://github.com/flashhez777 with the exact repository path, commit,
source URL and the rights issue. Avoid posting private personal data or
confidential information in a public issue.

This policy is a repository notice, not a warranty that every upstream
license or permission remains unchanged. Verify current upstream terms before
each new redistribution or commercial deployment.
