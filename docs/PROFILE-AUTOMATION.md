# FLASH profile automation

## Design

- `README.md` is the public profile page.
- `profile/updates.json` is the public-safe, append-only log of discoveries, research notes, learning outcomes, and project milestones.
- `tools/update_profile.py` validates the log, discovers public repositories through the GitHub REST API, and rewrites only the README region between the FLASH profile auto-update markers.
- `.github/workflows/update-profile.yml` runs the generator daily, on profile-data/tool changes, or by manual dispatch.
- `tests/test_update_profile.py` covers public/private repository filtering, update-log validation, generated content, and marker-safe README replacement.

## Update behavior

The automation refreshes repository names, descriptions, languages, star counts, archive status, and last-push dates for public repositories. It excludes private repositories and the profile repository itself. It does not derive personal traits from commit messages or publish private project information.

The biography is human-curated. Research notes appear only after a public-safe, sourced entry is added to `profile/updates.json`. This gives the profile continuity without allowing arbitrary repository text or conversation content to rewrite personal claims automatically.

## Trigger and permissions

The workflow requires the standard GitHub Actions `GITHUB_TOKEN` with `contents: write` for this repository. It commits generated README changes as `github-actions[bot]`. The scheduled job runs daily at 04:17 UTC; GitHub may delay scheduled workflows during high load. Use **Actions → Refresh FLASH developer profile → Run workflow** to request an immediate refresh.

## Local verification

Run:

```bash
python -m unittest discover -s tests -v
python tools/update_profile.py
```

The generator requires network access to the GitHub REST API for the public repository scan. The unit tests run locally without network access.
