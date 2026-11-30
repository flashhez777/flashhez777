#!/usr/bin/env python3
"""Patch the pinned upstream profile-3d-contrib bundle for a fuller language chart.

The upstream v0.9.3 generator aggregates repository language data, but its pie
renderer truncates that data to five entries and hard-codes an eight-row legend.
This safe, exact-match patch expands the chart to 16 individually colored
languages plus the upstream "other" bucket, and sizes the legend rows to fit.
It fails closed if the pinned upstream bundle changes unexpectedly.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_LANGUAGE_LIMIT = "const languages = userInfo.contributesLanguage.slice(0, 5);"
NEW_LANGUAGE_LIMIT = "const languages = userInfo.contributesLanguage.slice(0, 16);"
OLD_ROW_COUNT = "const row = 8;"
NEW_ROW_COUNT = "const row = Math.max(8, languages.length);"

def patch_bundle(path: Path) -> bool:
    if not path.is_file():
        raise FileNotFoundError(f"Upstream generator bundle not found: {path}")
    source = path.read_text(encoding="utf-8")
    already_patched = NEW_LANGUAGE_LIMIT in source and NEW_ROW_COUNT in source
    if already_patched:
        return False
    if source.count(OLD_LANGUAGE_LIMIT) != 1:
        raise RuntimeError(
            "Pinned upstream generator did not contain exactly one known top-five "
            "language limit. Refusing to patch an unknown bundle."
        )
    if source.count(OLD_ROW_COUNT) != 1:
        raise RuntimeError(
            "Pinned upstream generator did not contain exactly one fixed legend "
            "row count. Refusing to patch an unknown bundle."
        )
    patched = source.replace(OLD_LANGUAGE_LIMIT, NEW_LANGUAGE_LIMIT, 1)
    patched = patched.replace(OLD_ROW_COUNT, NEW_ROW_COUNT, 1)
    if OLD_LANGUAGE_LIMIT in patched or OLD_ROW_COUNT in patched:
        raise RuntimeError("Generator patch verification failed.")
    if NEW_LANGUAGE_LIMIT not in patched or NEW_ROW_COUNT not in patched:
        raise RuntimeError("Generator patch did not apply both expected changes.")
    path.write_text(patched, encoding="utf-8")
    return True

def main() -> int:
    parser = argparse.ArgumentParser(description="Expand the pinned 3D language chart to 16 languages.")
    parser.add_argument("bundle", type=Path, help="Path to upstream dist/index.js")
    args = parser.parse_args()
    changed = patch_bundle(args.bundle)
    print("Patched upstream generator: top 16 languages + responsive legend." if changed
          else "Upstream generator already contains the FLASH language-chart patch.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
