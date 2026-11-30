# FLASH — Security, Repository Governance, NDA and Restricted-Access Policy

**Version:** 2.0  
**Effective:** 2026-11-30  
**Maintainer:** [flashhez777](https://github.com/flashhez777)

This policy defines information classification, permissions, repository
governance and handling requirements for FLASH materials. It supplements
[LICENSE](./LICENSE), [LICENSING.md](./LICENSING.md),
[THIRD-PARTY-USING.md](./THIRD-PARTY-USING.md) and
[AI-USING-POLICY.md](./AI-USING-POLICY.md).

> **Critical public-repository boundary:** this GitHub profile repository is
> public. This policy does not make its contents confidential, create an NDA
> with visitors, or override GitHub's Terms or applicable law. Only
> specifically identified non-public material disclosed to actual parties
> under an executed agreement can be treated as NDA-protected under that
> agreement.

## 1. Information classification

| Class | Examples | Required handling |
|---|---|---|
| Public | Material intentionally committed to this public repository | Assume it is disclosed publicly; do not describe it as secret or NDA-protected. |
| Internal | Non-sensitive planning, development notes and unreleased designs | Use approved team storage; share only with project participants. |
| Restricted | Unreleased source, non-public build artifacts, internal architecture and support material | Private repository or approved access-controlled system; named accounts and least privilege. |
| Confidential | Material identified in a signed NDA or other enforceable agreement | Use only for the agreed purpose; no onward disclosure; secure storage and return/deletion as agreed. |
| Secret | Passwords, tokens, private keys, signing keys, recovery codes and production credentials | Never commit to source control; use a secret manager; rotate immediately if exposed. |
| Personal / regulated | Personal data or information subject to additional legal controls | Collect and process only when necessary and authorized; apply the relevant legal and security controls. |

A label alone does not change the classification. Classification must match
the actual storage location, disclosure method, authorization, agreement and
applicable law.

## 2. NDA and confidentiality procedure

A binding NDA requires an actual agreement between identifiable parties.
A suitable agreement should identify the parties, confidential information,
permitted purpose, authorized recipients, security duties, exclusions,
duration, return/deletion requirements, compelled-disclosure process,
governing law and remedies.

Before disclosing non-public FLASH material:
1. Identify the disclosing party and recipient legal names and addresses.
2. Identify the exact source, design, data, documentation or other material.
3. Define the permitted evaluation, development, support or other purpose.
4. Limit access to named recipients with a need to know.
5. Agree security controls, retention, deletion, subcontracting and onward
   disclosure rules.
6. Specify the confidentiality term, trade-secret treatment, exclusions,
   required legal disclosures and governing law/forum.
7. Have the actual parties execute the NDA before access is granted.
8. Record the approved files, recipients, start/end dates and revocation.

The [NDA template](./NDA-TEMPLATE.md) is a starting form only. Complete all
fields, obtain legal review where appropriate, and have both parties sign
it. An unsigned template, README, invitation, license notice or this policy
is not itself an executed NDA. A signed NDA binds only its actual parties
and only within its enforceable scope; it does not retroactively convert
public material into confidential information.

## 3. Restricted-access operating controls

For material classified Internal, Restricted, Confidential or Secret:
- store it only in an approved private repository or access-controlled
  system;
- grant named accounts the minimum permissions necessary;
- require MFA and secure account recovery;
- use encryption in transit and at rest where supported and appropriate;
- keep access and change logs available for review;
- prohibit public mirrors, personal-device copies and onward sharing unless
  specifically authorized;
- keep credentials in a secret manager, never in source files or logs;
- use short-lived credentials and rotate them after suspected exposure;
- define retention and secure-deletion dates; and
- revoke access promptly when the approved purpose ends.

Do not paste non-public source, credentials, personal data or confidential
documents into an external AI service, issue tracker, paste site or support
thread unless the information owner and applicable agreements authorize it.

## 4. Public GitHub repository controls and limitations

The current repository is public so the profile README and public artwork
can render. Public files are accessible through GitHub and may be forked or
used as provided by GitHub's Terms. The public repository is not a secure
vault and is not an NDA boundary.

A Markdown policy cannot:
- change repository visibility or GitHub account settings;
- activate branch protection, rulesets or Code Owner enforcement;
- disable all copying, downloading, caching, forking or lawful access;
- remove rights GitHub has independently received; or
- guarantee that crawlers or AI systems cannot access public files.

The intended governance baseline for any restricted source repository is:
- owner review for all changes to protected branches;
- Code Owner review for sensitive paths;
- no unapproved force-pushes or branch deletion;
- required CI, security and policy checks before merge;
- least-privilege team membership and restricted bypass permissions; and
- audit logs and security alerts enabled where available.

These are required target settings, not a claim that they have been
activated in GitHub. Verify the actual repository settings and rulesets.
Keep restricted source in a separate private repository; do not make this
public profile repository private without first assessing the impact on
public profile rendering and other integrations.

## 5. Contributor and change-control requirements

Contributors must submit only material they own or are authorized to
contribute. Identify third-party code, fonts, images, profiles, decorations,
data, generated content, AI-assisted material and license obligations where
relevant.

A pull request does not itself assign copyright or create an NDA. Separate
signed contributor or confidentiality agreements are required where
assignment, warranties, special licenses or confidentiality duties are
needed. Do not include material belonging to an employer, customer or other
person without authority.

Before merging high-impact changes, review provenance, correctness, tests,
dependency changes, security impact, secrets and license compatibility.
Do not describe a test or a static scan as complete unless it actually ran
against the relevant revision.

## 6. AI, automation and data processing

The [AI policy](./AI-USING-POLICY.md) reserves applicable rights in
first-party Covered Material, subject to GitHub's independent platform
rights and mandatory law. External AI services must not receive restricted
or confidential information unless the exact disclosure has been approved
and the service terms meet the required privacy, training, retention,
access and jurisdiction controls.

Automation must not bypass authentication or access-control systems,
scrape private data, evade rate limits, misrepresent identity or attribution,
or publish unreviewed output as verified fact. Use public APIs only within
their documented scope and applicable terms.

## 7. Incident and rights-issue response

For a credential exposure, suspected unauthorized access, personal-data
incident, malware finding or confidential-data disclosure:
1. stop further disclosure and preserve relevant logs and commit identifiers;
2. revoke or rotate affected credentials immediately;
3. restrict access to affected artifacts and remove exposed copies where
   appropriate;
4. assess affected accounts, systems, recipients and data;
5. notify affected parties and authorities where required by law or contract;
6. document remediation and prevent recurrence.

Do not publish secrets, private keys, exploit details or personal data in a
public issue. Use a private reporting channel.

## 8. Third-party content

Third-party assets and services remain subject to their original licenses,
terms and rights. The repository's license does not grant ownership of
Discord avatars, decorations, gg sans, GitHub content, trademarks, fonts,
dependencies, APIs or public datasets. See
[THIRD-PARTY-USING.md](./THIRD-PARTY-USING.md).

## 9. Review and legal limitations

This policy may be updated prospectively. It does not create retroactive
contractual obligations, transfer third-party rights, or replace a signed
NDA, data-processing agreement, contributor agreement or qualified legal
review. Mandatory law and applicable platform agreements control where
they cannot be varied by this policy.

Report suspected policy violations or request access through an authorized
private channel associated with https://github.com/flashhez777.
