# FLASH — AI, Machine Learning, Automated Access and TDM Policy

**Version:** 3.0  
**Effective:** 2026-11-30  
**Rights holder:** [flashhez777](https://github.com/flashhez777)

This policy applies only to original material that flashhez777 owns or is
authorized to license ("Covered Material"). It does not claim rights over
third-party material, unprotectable facts or ideas, or rights independently
granted to GitHub or required by law. It supplements [LICENSE](./LICENSE).

## 1. Express rights reservation

To the maximum extent permitted by applicable law, the rights holder
expressly reserves text-and-data-mining (TDM), automated extraction and
AI/ML rights in Covered Material, including the reservation contemplated
by Article 4(3) of Directive (EU) 2019/790 where applicable.

Without prior explicit written authorization, no license or permission is
granted to use Covered Material for:
- pre-training, training, fine-tuning, reinforcement learning, distillation,
  benchmarking, evaluation or improvement of AI/ML models or systems;
- creating or enriching code datasets, training corpora, synthetic datasets,
  embeddings, vector databases, retrieval collections or RAG indexes;
- automated scraping, crawling, bulk extraction, mirroring, harvesting,
  indexing or ingestion for model development or code-generation purposes;
- directing an AI assistant, model or coding agent to clone, reproduce,
  translate or port protected expression from Covered Material;
- producing or distributing output that reproduces a substantial protected
  portion of Covered Material; or
- intentionally evading a valid rights reservation or technical access
  control.

This reservation does not claim ownership of ideas, facts, methods,
algorithms as such, public standards, programming languages, unprotectable
functionality or independently created material. It does not override
mandatory exceptions, limitations, Article 3 TDM rights, lawful research
rights or any right that cannot lawfully be restricted.

## 2. Human, automated and agent use

No external person or organization is authorized by this policy to supply
Covered Material to an AI service for model training, fine-tuning,
distillation, dataset creation or substitute-code generation without
written permission from the rights holder, subject to independent platform
rights and applicable law.

Automated agents must not be instructed to evade authentication, access
controls, rate limits, explicit restrictions or technical protections on
separate systems. No one should use a public API, CDN or repository as a
basis to infer private account, visitor, device or network information that
the source does not expose.

## 3. AI-service disclosure and confidential source

Do not upload Restricted, Confidential or Secret material to an external
AI service unless:
1. the information owner has authorized the exact disclosure and purpose;
2. the service's contract and account configuration have been reviewed;
3. retention, training, telemetry, human review and deletion terms are
   acceptable for that information class;
4. the service is approved for the information and jurisdiction; and
5. required NDA, data-processing and security agreements are in place.

A provider's "no training" setting does not by itself establish that every
other privacy, retention, access, jurisdiction or confidentiality risk has
been resolved. Use only the minimum necessary information and redact
secrets, personal data and unrelated source.

The rights holder's own use of an AI tool does not give the provider, its
users or other model developers a general reuse license in Covered Material.

## 4. AI-generated and AI-assisted contributions

AI-generated output is not presumed original, non-infringing, accurate or
secure. Before merging it:
- identify its origin and any material prompts or sources where required;
- review for substantial similarity to protected or third-party code;
- inspect dependency and license implications;
- run tests, static analysis and security review appropriate to the change;
- verify API behavior, citations and factual claims; and
- record human review and material limitations.

Do not claim human authorship, independent creation, testing or provenance
without evidence. A model's output may resemble training material or carry
third-party license obligations; responsibility for reviewing the output
remains with the person incorporating it.

## 5. Machine-readable TDM reservation

The repository publishes a machine-readable notice at
[.well-known/tdmrep.json](./.well-known/tdmrep.json). It is a rights notice
for systems that recognize the convention. It is not authentication, an
access-control mechanism, a crawler-blocking guarantee, or proof that a
particular crawler received or honored the notice.

A robots rule, user-agent block, HTTP header, repository policy or TDM
declaration can communicate preferences and reservations but cannot
identify all actors or technically prevent every copy of a public file.

## 6. GitHub platform terms — independent rights and limits

The repository is hosted publicly on GitHub and is subject to the current
[GitHub Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service).
The published Terms show an effective date of April 27, 2026 at the time
this policy was prepared. Review the linked Terms for current wording.

Key provisions include:
- **D.4 — License Grant to Us:** GitHub and its Affiliates receive rights to
  store, host, parse, display, copy and use content as needed to provide,
  develop and improve the Service, including the AI/ML uses specified there.
- **D.5 — License Grant to Other Users:** public content may be viewed and
  forked by other GitHub users through the Service.
- **D.6 — Contributions Under Repository License:** contributions to a
  repository with a license notice are licensed under the stated terms,
  subject to a separate agreement where applicable.
- **D.8 — Public Repositories and Lawful Access:** public repository content
  is made accessible to the internet, and the Terms do not otherwise
  restrict lawful third-party access or use as described in that section.
- **D.9 — Access Reciprocity:** certain automated access to public content
  for commercial-AI development is subject to a reciprocal-access waiver,
  with the academic-research and below-700-million-monthly-active-user
  exclusions stated in the current Terms.

These platform provisions are independent of this repository's own
reservation. The rights holder cannot use this document to revoke rights
already granted to GitHub, change GitHub's service terms, or guarantee
that every AI system, crawler or visitor is blocked. Do not place trade
secrets or information that must remain confidential in this public
repository.

## 7. EU text-and-data-mining framework

Article 4(3) of Directive (EU) 2019/790 provides that the Article 4 TDM
exception applies only where rights have not been expressly reserved in an
appropriate manner, such as machine-readable means for online content.
The Directive separately addresses scientific research in Article 3 and
contains other exceptions and limitations. Application depends on national
implementation, facts and applicable law.

This reservation is intended to communicate an opt-out where legally
available. It does not purport to disapply Article 3, mandatory exceptions,
limitations, lawful research rights or other non-waivable rights.

Official text:
https://eur-lex.europa.eu/eli/dir/2019/790/oj/eng

## 8. Public source versus confidential source

This repository is public. This policy does not create an NDA with visitors
or turn previously published source into confidential information. Actual
confidential source must be held in a private repository or approved
restricted system and disclosed only to individually authorized recipients
under a separately executed agreement where required.

For a separate confidentiality instrument, see
[NDA-TEMPLATE.md](./NDA-TEMPLATE.md). It is a form to complete and sign,
not an agreement with every repository user.

## 9. Third-party and contributor material

This policy does not claim ownership over Discord assets, avatars,
decorations, gg sans, GitHub data, logos, trademarks, upstream generator
code, package dependencies, external API responses or any other
third-party material. Those items remain subject to their own rights and
terms. See [THIRD-PARTY-USING.md](./THIRD-PARTY-USING.md).

Contributors must not submit third-party, employer or customer material
without authority and documented provenance. AI assistance does not itself
prove authorship, ownership or infringement.

## 10. Rights requests and reporting

Permission requests must identify the exact material, proposed AI/ML or
automated use, purpose, duration, systems, recipients and whether the use
includes training, inference, retrieval, redistribution or dataset creation.
Report rights concerns with exact repository paths, commit IDs and evidence
through https://github.com/flashhez777/flashhez777.

This policy reserves rights to the extent permitted by law; it is not legal
advice and does not promise that every reservation is enforceable in every
jurisdiction or against every platform.
