# FLASH — Third-Party Materials, Dependencies and Use Policy

**Version:** 2.0  
**Effective:** 2026-11-30  
**Scope:** All source files, generated output, assets, builds, documentation and contributions in this repository.

The [LICENSE](./LICENSE) covers only first-party material that flashhez777
owns or is authorized to license. It does not absorb, replace or override
third-party licenses, terms, privacy rights, publicity rights, trademarks,
database rights or other rights.

## 1. Mandatory provenance rule

Before copying, embedding, modifying, redistributing, training on, or
commercially using an external item, establish:
1. the original creator and current rights holder;
2. the exact source URL and retrieved/version date;
3. the license, terms or explicit permission that applies;
4. whether modification, embedding, redistribution and commercial use are
   permitted;
5. attribution, notice, source-offer and share-alike requirements; and
6. whether the item contains personal data, an identifiable portrait,
   a trademark, a credential or confidential information.

A public URL, CDN response, repository, package registry, image search
result or accessible API does not mean public domain or unrestricted reuse.

## 2. Identified platforms, assets and services

### 2.1 Discord and user-supplied profile assets

Discord-served avatars, portraits, usernames, profile decorations, badges,
logos and other user-associated media remain subject to the relevant
creator's, user's, licensor's and platform's rights and terms. A supplied
avatar or decoration may be displayed for the particular project purpose
authorized by its source; that does not grant blanket permission to extract,
sell, republish, train on, or reuse it elsewhere.

Do not infer that a person has assigned copyright or publicity rights by
appearing in a public CDN URL. Preserve attribution where required and
remove or replace an item when its provenance or authorization is disputed.

### 2.2 Discord gg sans typography

Discord identifies **gg sans** as its custom default typeface and states
that it is not an open-source font. The visual assets and local dashboard
may list `gg sans` first in a CSS/SVG font stack, followed by
`Helvetica Neue`, `Helvetica`, `Arial` and generic `sans-serif`
fallbacks.

This repository does not bundle, embed, host, convert, subset, or
redistribute gg sans font files. Referencing a family name is not a grant
of permission to distribute the font. When gg sans is not installed or
available in a viewer, the renderer uses the listed system fallback.

Official reference:
https://support.discord.com/hc/en-us/articles/9507780972951-gg-sans-Font-Update-FAQ

### 2.3 GitHub names, logos, avatars and public data

GitHub names, logos, service marks, profile images, public profile data,
repository metadata, API responses and event information remain subject to
GitHub's applicable terms, API policies and trademark rules. Use official
interfaces and document the source and retrieval time where relevant.

Displaying a GitHub badge or metric does not imply GitHub endorsement.
Do not claim access to private profile, device, visitor, network or identity
data that the public interfaces do not provide.

Official terms:
https://docs.github.com/en/site-policy/github-terms/github-terms-of-service

### 2.4 External badges, CDNs and hosted services

Shields.io badges, remote images, APIs, font services and CDN assets are
third-party responses. They remain subject to the service's current terms,
availability, rate limits, privacy practices and content rights. A remote
reference does not make the asset first-party or grant an offline
redistribution license.

### 2.5 Software packages, build tools and GitHub Actions

JavaScript packages, Python packages, native toolchains, browser tools,
FFmpeg, image libraries, GitHub-hosted actions, runner images and upstream
generator projects retain their own licenses and notices. Their obligations
are version-specific.

Before a release or redistribution of a bundle:
- inspect lockfiles and exact resolved dependency versions;
- record SPDX identifiers and license texts where available;
- preserve required copyright, attribution and NOTICE files;
- evaluate copyleft, source-offer, patent, attribution and notice duties;
- pin third-party Actions to reviewed immutable revisions where feasible;
- review transitive dependencies and install/build scripts; and
- retain an inventory of software included in the shipped artifact.

A package manifest or a dependency name alone is not proof of license
compatibility. Do not claim that every dependency has been audited unless
the exact release inventory has been reviewed.

## 3. Font and asset handling

Prefer system fonts or fonts with an explicit, compatible license. Do not
copy a proprietary font into this repository merely because a CSS family
name can be referenced. Do not remove notices, watermarks or attribution
from third-party artwork. Do not embed an image or animation unless its
license or permission allows that form of distribution.

Generated artwork may combine first-party composition with a user-supplied
portrait, logo, reference image, hosted font or other external element.
Track the rights for each layer separately.

## 4. Contributor intake

A contributor must be authorized to submit each item in a pull request.
For third-party material, include:
- exact upstream URL or package coordinates and version;
- creator/rightsholder and license or permission basis;
- required attribution and notice text;
- modifications or transformations applied;
- any share-alike or source-distribution obligations; and
- confirmation that submission and intended repository visibility are
  compatible with the permission.

Do not submit employer/customer source, private repositories, unreleased
assets, credentials, private personal data, or confidential material without
authority and the required agreement. Do not assume a contribution transfers
copyright to the maintainer.

## 5. No implied endorsement or sublicense

Third-party names, marks and assets are used only for identification,
compatibility, attribution or the specific purpose permitted by their owners.
Nothing here grants a sublicense, assigns a mark, or suggests endorsement
of FLASH by Discord, GitHub, a package author, a font creator or another
rights holder.

## 6. Conflicts and removal

If a license conflict, provenance gap, takedown request or rights issue is
identified, pause distribution of the affected asset, preserve the relevant
source and build record, and review the issue privately. Remove or replace
the material where required. Do not reproduce private claims or personal
data in public issue reports.

Report a concern with the repository path, commit, asset URL, rights holder
and factual basis at:
https://github.com/flashhez777/flashhez777

## 7. Relationship to other policies

This document supplements [LICENSE](./LICENSE),
[LICENSING.md](./LICENSING.md), [AI-USING-POLICY.md](./AI-USING-POLICY.md),
[POLICY.md](./POLICY.md) and any applicable signed NDA or contributor
agreement. For third-party content, the applicable third-party license and
law control over this repository's first-party rights reservation.
