# FLASHHEZ777 — AI, Source Code & Automated-Use Policy

**Version:** 1.0 · **Effective:** 2026-11-29  
**Rights holder:** [flashhez777](https://github.com/flashhez777)

This policy supplements the [Proprietary License](./LICENSE) and applies only
to original, copyrightable material created and owned by flashhez777.

## Express reservation

Without the Owner's prior written authorization, Covered Material may not be
harvested, scraped, bulk-downloaded, or ingested for AI or code-model purposes;
used to pre-train, train, fine-tune, distil, benchmark, or evaluate AI/ML
systems; added to datasets, embeddings, vector databases, RAG indexes, or code
corpora; or supplied to coding agents to clone or reproduce protected
expression in a substitute implementation.

The Owner expressly reserves TDM rights, including the reservation
contemplated by Article 4(3) of Directive (EU) 2019/790 where applicable.
Mandatory statutory exceptions and rights that cannot lawfully be restricted
remain unaffected.

## FLASH API CopyGuard

The Worker includes a transparent best-effort access policy:
- `/.well-known/tdmrep.json` publishes a machine-readable TDM reservation.
- Worker `GET` and `HEAD` responses include `tdm-reservation: 1`.
- `/robots.txt` disallows recognized AI and dataset crawlers.
- Requests with recognized AI crawler user-agent tokens are denied with
  HTTP 403 and `FLASH_COPYGUARD_AI_CRAWLER_BLOCKED`.

This is a transparent denial policy, not a deceptive API spoofer or fake
telemetry response.

## GitHub's own platform license

Publishing material on GitHub also grants GitHub the separate permissions in
its Terms of Service. The current Section D.4 expressly includes rights for
GitHub and its Affiliates to use user-generated content to provide, develop
and improve GitHub services, including AI features and AI/ML models. Section
D.5 allows other users to view and fork public repositories. The TDM
reservation and crawler rules in this repository do not revoke or override
those separate GitHub platform rights. Review the current
[GitHub Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service)
before publishing material that must remain confidential.

## Limits — public GitHub source remains public

No license, robots.txt file, TDM declaration, or user-agent filter can
guarantee that every AI system is prevented from reading publicly accessible
GitHub source. User-agent strings can be changed, unknown crawlers may not
identify themselves, and GitHub controls its own platform and public pages.
CopyGuard protects the deployed FLASH Worker origin on a best-effort basis;
it does not hide files from visitors to this public GitHub repository.

For actual source confidentiality, place Worker source and deployment
configuration in a private repository and deploy from that private source.
The public profile README can remain in the public profile repository.
Never store secrets or credentials in a public repository.

## Third-party materials and permission

This policy does not claim rights over Discord assets, third-party images,
trademarks, open-source dependencies, public standards, external data, or
other material not owned by flashhez777. Those items remain subject to their
own licenses and terms.

Permission requests: [github.com/flashhez777](https://github.com/flashhez777).
Silence, attribution, or a link does not constitute permission.
