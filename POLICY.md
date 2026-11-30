# FLASH — Repository, Confidentiality, NDA and Restricted-Access Policy

**Version:** 1.0  
**Effective:** 2026-11-30  
**Maintainer:** [flashhez777](https://github.com/flashhez777)

This policy defines governance and access rules for the FLASH repository and
related project materials. It supplements the [LICENSE](./LICENSE),
[Licensing Guide](./LICENSING.md), [AI Use Policy](./AI-USING-POLICY.md),
and [Third-Party Materials Policy](./THIRD-PARTY-USING.md).

> **Public-repository notice:** this repository is currently public. This
> document does not make it private, does not create an NDA with anonymous
> visitors, and cannot override GitHub's Terms of Service or applicable law.

## 1. Access classification

| Classification | Examples | Required handling |
|---|---|---|
| Public | Material intentionally committed to this public repository | Treat as publicly disclosed; do not describe it as secret or NDA-protected. |
| Restricted | Unreleased source, internal designs, non-public build artifacts, private operational notes | Keep in a private repository or approved access-controlled system; grant named access only. |
| Confidential | Material expressly identified as confidential and disclosed under an executed agreement | Use only for the agreed purpose; no onward disclosure; secure storage and return/destruction as agreed. |
| Secret / credential | Tokens, passwords, private keys, signing keys, recovery codes, production secrets | Never commit to source control; use a secret manager and rotate immediately if exposed. |

A file does not become confidential merely because it contains a
"confidential", "restricted" or "NDA" label. Classification must be
consistent with where and how the material is stored and disclosed.

## 2. NDA and confidentiality rule

A binding NDA requires an actual agreement between identifiable parties,
valid acceptance/signatures, sufficiently defined confidential information,
permitted purpose, confidentiality obligations, exclusions, duration and
applicable remedies under governing law.

Before a recipient receives non-public FLASH material:
1. Identify the disclosing party and recipient legal entities or persons.
2. Identify the specific source, design, data or information treated as
   confidential.
3. Define the permitted evaluation, development or support purpose.
4. Agree permitted recipients, security controls, retention and deletion.
5. Agree duration, exceptions, compelled-disclosure procedure and remedies.
6. Execute the NDA or confidentiality agreement before granting access.

An unsigned policy, README, invitation, license notice or NDA template is
not itself an executed NDA. A signed NDA binds only its actual parties and
only within its enforceable scope. This policy does not retroactively impose
confidentiality on public material.

## 3. Restricted-access operating procedure

For genuinely non-public material, the maintainer should:
- use a private repository or approved encrypted storage;
- grant access to named accounts only and apply least privilege;
- require strong account security and multi-factor authentication;
- require written confidentiality and contributor terms before access;
- keep access and change history available for review;
- prohibit public mirrors, personal-device copies and onward sharing unless
  expressly authorized;
- revoke access when the agreed purpose ends or authorization is withdrawn;
- require return or secure deletion of confidential copies as the agreement
  specifies; and
- keep production credentials outside source control.

GitHub's private-repository confidentiality terms are described in Section
E of its current Terms of Service. They do not remove the need to configure
repository visibility and user permissions correctly.

## 4. Repository visibility and enforcement

This repository remains publicly visible unless its owner changes visibility
in GitHub settings. A Markdown policy cannot change visibility, turn off
forks, activate branch protection or restrict access to public files.

The intended source-control posture is:
- owner review for all changes to main;
- Code Owner review for all repository paths;
- no unapproved force-pushes or branch deletion;
- required CI and policy status checks before merge; and
- restricted bypass permissions limited to the owner.

These are target settings, not a claim that GitHub has activated them.
Actual enforcement requires an active branch ruleset or branch-protection
configuration in repository settings. The owner must verify the live settings
in GitHub; this policy file alone cannot apply them.

## 5. Contributions and third-party content

Contributions must be original or supported by permission compatible with
the repository's intended use. A contributor must identify external code,
fonts, images, profiles, decorations, data, generated output and AI-assisted
material where relevant.

Do not submit material owned by an employer, customer or another person
without authority; credentials, private data, trade secrets or confidential
source; third-party assets without redistribution permission; dependencies
with incompatible obligations; or content that the contributor cannot
lawfully license under the applicable terms.

A pull request does not itself assign copyright to the maintainer. A separate
signed contributor agreement is required where assignment, additional
confidentiality duties or special licensing terms are necessary.

## 6. AI and automation boundaries

The [AI policy](./AI-USING-POLICY.md) reserves rights in first-party Covered
Material to the extent permitted by law and subject to GitHub's independent
platform rights. Do not use restricted or confidential source as input to
external AI systems unless that use is authorized and the service terms meet
the required confidentiality, training and retention conditions.

Automation must not bypass authentication or access-control systems,
collect private data or infer unavailable identity/device data, misrepresent
AI/bot attribution as proven without evidence, scrape third-party assets
without permission, or publish secrets, confidential source or unreviewed
output.

## 7. Security incidents and disclosure

Report exposed credentials, suspected unauthorized access, malware, data
exposure or a rights concern to the maintainer through an appropriate
private channel. Do not publish exploit details, personal information,
private keys or confidential material in public issues.

If a secret is committed, removing it from the latest revision is not enough:
revoke or rotate it, inspect usage, and follow the provider's incident
response process. Historical Git objects and forks may retain copies.

## 8. Enforcement and exceptions

The maintainer may reject contributions, revoke authorized private access,
remove material from repositories under their control, or pursue remedies
available under a separate agreement or applicable law. These actions remain
subject to GitHub's platform terms and mandatory law.

Exceptions require explicit written approval identifying the material,
recipient, purpose, scope and duration. Silence, attribution, a public link
or an informal discussion does not constitute approval.

## 9. Governing law and legal effect

This policy does not independently select a governing law, create a
contract with every repository visitor, or replace a signed NDA, contributor
agreement or data-processing agreement. Mandatory law and non-waivable
statutory rights remain unaffected. Obtain jurisdiction-specific legal
review before relying on this policy for confidentiality, licensing or
enforcement.
