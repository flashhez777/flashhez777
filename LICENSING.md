# FLASH — Licensing, Rights and Permission Framework

**Version:** 2.0  
**Effective:** 2026-11-30  
**Rights holder:** [flashhez777](https://github.com/flashhez777)  
**Default status:** Proprietary / restricted-use; not an open-source project license.

This guide explains the rights and access model. The operative notice is
[LICENSE](./LICENSE). This guide is not an executed NDA, a substitute for a
specific signed license, or legal advice.

## 1. Document hierarchy

| Document | Role |
|---|---|
| [LICENSE](./LICENSE) | Reserves rights in first-party material owned or licensable by FLASH. |
| [POLICY.md](./POLICY.md) | Defines repository governance, information classification and access controls. |
| [NDA-TEMPLATE.md](./NDA-TEMPLATE.md) | Starting form for a separate, signed one-way confidentiality agreement. |
| [AI-USING-POLICY.md](./AI-USING-POLICY.md) | AI, machine-learning, automated-extraction and TDM reservation. |
| [THIRD-PARTY-USING.md](./THIRD-PARTY-USING.md) | Third-party provenance, licenses, attribution and restrictions. |
| Separate written permission / license / contributor agreement | Grants only the specific rights, scope and term it expressly states. |

For a third-party component, its own license and terms govern that component.
This repository's notice does not replace an upstream license or give FLASH
rights that the original owner did not grant.

## 2. Covered material and ownership

The proprietary reservation applies only to original copyrightable expression
that flashhez777 owns or is authorized to license. Examples can include
original implementation code, authored tests, documentation prose, SVG
composition, original animation source and original interface layouts.

It does not claim ownership of ideas, facts, algorithms as such, methods,
public standards, programming-language syntax, functional requirements,
independently created work, or material owned by someone else.

A generated or composite asset may include a first-party arrangement and
third-party content. Its file-level ownership must not be assumed to extend
to every portrait, icon, avatar, font, logo, dependency, data item or API
response embedded in it.

## 3. Default permission matrix

| Activity | First-party Covered Material |
|---|---|
| View the public repository through GitHub | Available subject to GitHub's Terms and platform functionality. |
| Link to a repository page | Permitted. |
| Fork through GitHub | Subject to GitHub's public-repository terms and functionality. |
| Copy source outside GitHub | No general reuse license is granted. |
| Modify, port, adapt or make derivatives | Separate written permission required, except where independent legal rights apply. |
| Redistribute, mirror, package or resell | No general permission is granted. |
| Commercial integration or sublicensing | Prior written permission required to the extent the rights holder can control it. |
| AI training, fine-tuning, distillation or dataset ingestion | Expressly reserved to the extent legally effective; see the AI policy and platform limitations. |
| Confidential-source access | Named access through a private channel and an executed agreement where required. |

The matrix is a summary. LICENSE, the applicable third-party license,
GitHub's terms, and mandatory law control in their respective scopes.

## 4. Public repository is not confidential

This profile repository is currently public. A label, license notice, TDM
reservation, robots rule, policy, or unsigned NDA template cannot turn
already-public files into confidential information or prevent all lawful
access and copying.

GitHub's current Terms of Service include:
- **D.4:** license rights to GitHub and its Affiliates to host, display,
  analyze and use content to operate, develop and improve the Service,
  including the stated AI/ML purposes.
- **D.5:** permissions for other users to view and fork public content
  through GitHub's Service.
- **D.6:** contribution licensing rules for repositories containing license
  notices, subject to separate agreements.
- **D.8:** public-repository accessibility and lawful third-party access.
- **D.9:** a reciprocal-access provision for certain automated access to
  public content for commercial AI systems, subject to its express
  exclusions and thresholds.

The details and wording of the Terms may change. Check the current
[GitHub Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service)
before relying on a particular provision. This repository's notice cannot
cancel GitHub's independent rights or disable GitHub's platform features.

## 5. Real restricted-access workflow

For information that must remain confidential:
1. Do not commit it to this public repository, an issue, a public pull
   request, a public release, or a public CI log.
2. Store it in a private repository or approved access-controlled storage.
3. Identify the disclosing party, recipient, actual confidential material,
   purpose, access period and authorized persons.
4. Execute the NDA or other required written agreement before disclosure.
5. Give each recipient the minimum permissions and data necessary.
6. Apply MFA, secret management, encryption, audit logging and retention
   controls appropriate to the information.
7. Revoke access when authorization ends and require return or deletion as
   the agreement specifies.
8. Keep signing keys, tokens and production secrets out of source control.

A signed NDA binds its actual parties and only within its valid scope. A
public policy or unsigned form is not an NDA with every person who visits.

## 6. Permission requests

A complete request should identify:
- exact file paths, assets, commit IDs or source ranges;
- the legal person or organization requesting permission;
- the intended use and whether it is commercial;
- copying, modification, redistribution and sublicensing plans;
- audience, territory and duration;
- proposed attribution and notice placement; and
- whether AI/ML, data mining, training or dataset ingestion is involved.

Permission is not granted until the rights holder issues a sufficiently
specific written authorization. Silence, attribution, a public issue or
an informal request is not approval.

## 7. Contributions and provenance

A pull request does not automatically transfer copyright. Contributors must
have authority to submit every code, image, font, data set, decoration,
document, and other asset included in a contribution. Identify upstream
sources, creators, versions, licenses, required notices and modifications.

If FLASH needs copyright assignment, special confidentiality, additional
warranties, or a different license grant, execute a separate contributor
agreement before relying on that grant. Do not imply that this repository
has a signed CLA unless one actually exists.

See [THIRD-PARTY-USING.md](./THIRD-PARTY-USING.md) for asset and dependency
handling.

## 8. Third-party rights and trademarks

Discord, GitHub, gg sans, external profile assets, user portraits,
decorations, package dependencies, fonts, logos, APIs and data retain their
respective owners and terms. A reference, download, transformation or
embedding does not create ownership or sublicense rights.

The project references the gg sans family name first for Discord-style
typography but does not package or distribute the proprietary font. Viewers
without gg sans installed will receive the system fallbacks in the SVG or UI.

## 9. AI and TDM

The separate AI policy reserves applicable rights in first-party Covered
Material and describes limits arising from public hosting, third-party
ownership, platform terms and mandatory law. Do not provide restricted or
confidential source to an external AI tool unless the disclosure and tool
terms have been approved for that information class.

## 10. Enforcement and changes

Rights holders may update this guide prospectively. Changes do not
retroactively create an NDA, transfer third-party rights, or erase rights
already granted under a platform agreement or valid written license.
Report a suspected rights issue with exact paths and evidence through
[the project repository](https://github.com/flashhez777/flashhez777).

This guide is informational and is not legal advice. Obtain qualified legal
review before using it as a licensing or contract instrument.
