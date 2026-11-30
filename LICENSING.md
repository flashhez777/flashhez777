# FLASH — Licensing, Rights and Permission Guide

**Version:** 1.0  
**Effective:** 2026-11-30  
**Rights holder:** [flashhez777](https://github.com/flashhez777)  
**Status:** Proprietary / restricted-use; not an open-source project license.

This guide explains how the repository's license and related policies fit
together. It is an operational summary, not a substitute for the operative
[LICENSE](./LICENSE), a signed NDA, or advice from qualified counsel.

## 1. Document hierarchy

| Document | Function |
|---|---|
| [LICENSE](./LICENSE) | Reserves rights in original copyrightable material owned by FLASH. |
| [POLICY.md](./POLICY.md) | Defines repository governance, restricted access and confidentiality procedure. |
| [AI-USING-POLICY.md](./AI-USING-POLICY.md) | Reserves AI, automated extraction and text/data-mining rights to the extent legally effective. |
| [THIRD-PARTY-USING.md](./THIRD-PARTY-USING.md) | Identifies external services and materials whose rights remain with their owners. |
| Separate written permission / NDA / contributor agreement | Controls the specific recipient, confidential material, purpose and scope it expressly covers. |

For a third-party component, its own license or terms govern that component.
This repository's proprietary license does not relicense third-party software,
fonts, avatars, decoration assets, trademarks or datasets.

## 2. What is covered

Covered Material is limited to original copyrightable expression that
flashhez777 owns or is authorized to license. Examples include original
implementation code, authored tests, documentation prose, visual composition,
original SVG artwork, animation source, and original interface layouts.

The reservation does not claim ownership of facts, ideas, algorithms as such,
programming languages, public standards, independently created code, or
material created by another rights holder.

A file being present in this repository is not proof that every component
inside it is owned by FLASH. Generated assets may combine first-party
composition with third-party portraits, logos, data, dependencies or other
licensed resources.

## 3. Default permission matrix

| Activity | Default position for first-party Covered Material |
|---|---|
| Read the public repository through GitHub | Subject to GitHub's Terms and platform functionality. |
| Link to a repository page or file | Permitted. |
| Fork through GitHub | Subject to GitHub Terms, including Section D.5. |
| Reuse source outside GitHub | No general permission is granted by this License. |
| Modify, port, adapt or make derivatives | Prior written permission required, except for independent rights under law or platform terms. |
| Redistribute, mirror or package | No general permission is granted. |
| Commercial use or resale | Prior written permission required to the extent the Owner can lawfully control it. |
| AI training, fine-tuning, distillation or dataset ingestion | Expressly reserved; see the AI policy and GitHub platform limitations. |
| Confidential-source access | Only through a private, access-controlled channel and a separately executed agreement. |

This table is a summary. The [LICENSE](./LICENSE) and applicable platform
terms control if there is any inconsistency.

## 4. Public GitHub is not NDA-protected

The repository is currently public. Public visibility is incompatible with a
claim that the source is secret or confidential merely because a file says
"restricted", "private" or "NDA".

GitHub's Terms effective 2026-04-27 include:
- **D.4:** rights granted to GitHub and its Affiliates to host, display,
  analyze and use content for service development, including AI/ML training.
- **D.5:** a platform license allowing other users to view and fork public
  repository content.
- **D.8:** the Terms do not otherwise restrict lawful third-party access to
  or use of public repository content.
- **D.9:** a conditional reciprocal-access provision concerning certain
  automated access for commercial-AI development, subject to the exclusions
  and thresholds stated in the current Terms.

These provisions are not interchangeable with this repository's license.
A repository notice cannot cancel rights GitHub has separately received,
change GitHub's public-repository model, or guarantee that every third party
is prevented from accessing public material.

Read the current [GitHub Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service)
before publishing content that must remain confidential.

## 5. Genuine restricted access

For material that must remain confidential:
1. Keep it out of this public repository.
2. Place it in a private repository or approved access-controlled storage.
3. Identify the owner, the confidential material, permitted purpose and
   authorized recipients in writing.
4. Execute an NDA or other confidentiality agreement before disclosure.
5. Give each recipient the minimum access necessary and revoke access when
   the approved purpose ends.
6. Keep credentials, keys, personal data and production secrets in an
   appropriate secret manager, never in source control.

A policy, unsigned template or public README is not a substitute for a signed
agreement. A signed NDA binds only its actual parties and only within its
valid scope.

## 6. Contributions and ownership

A pull request does not automatically transfer copyright to the repository
owner. GitHub's Terms Section D.6 addresses contributions to repositories
with a license notice. Contributors must have the rights needed to submit
their changes under the applicable terms.

Do not submit third-party code, proprietary employer material, private source,
or assets without the necessary rights. Where the project requires assignment,
additional confidentiality, or a different licensing arrangement, that
arrangement must be documented in a separate signed contributor agreement
before access or merging.

The [CODEOWNERS](./.github/CODEOWNERS) file identifies the intended owner
reviewer. Actual owner-only enforcement requires the corresponding GitHub
branch ruleset or protection settings to be active.

## 7. Permission requests

A permission request should identify:
- the exact repository path, commit or asset;
- the intended use and whether it is commercial;
- the proposed distribution, audience and duration;
- the territory and any modifications or sublicensing; and
- the requesting legal person or organization.

Submit requests through [the FLASH GitHub profile](https://github.com/flashhez777).
No permission exists until an authorized written approval is issued.

## 8. Legal and platform references

- [GitHub Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service)
- [Directive (EU) 2019/790, Article 4 — text and data mining](https://eur-lex.europa.eu/eli/dir/2019/790/oj/eng)
- [Repository License](./LICENSE)
- [Third-party Materials Policy](./THIRD-PARTY-USING.md)
- [AI Use Policy](./AI-USING-POLICY.md)

The rights reservation is intended to operate only to the extent permitted
by applicable law. Obtain jurisdiction-specific legal review before using
these documents as a commercial licensing or enforcement instrument.
