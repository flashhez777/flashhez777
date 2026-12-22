#!/usr/bin/env python3
"""Static structural checks for the FLASH portfolio and its 100-chapter codex."""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]


class Document(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.links: list[str] = []
        self.assets: list[str] = []
        self.images_without_alt: list[str] = []
        self.image_count = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = dict(attrs)
        if data.get("id"):
            self.ids.append(data["id"])
        if tag == "a" and data.get("href"):
            self.links.append(data["href"] or "")
        if tag in {"img", "script", "link"}:
            key = "src" if tag in {"img", "script"} else "href"
            value = data.get(key)
            if value:
                self.assets.append(value)
        if tag == "img":
            self.image_count += 1
            alt = data.get("alt")
            decorative = data.get("aria-hidden") == "true" or data.get("role") == "presentation"
            if alt is None or (alt == "" and not decorative):
                self.images_without_alt.append(self.get_starttag_text() or "<img>")


def check(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def parse(path: Path) -> tuple[str, Document]:
    text = path.read_text(encoding="utf-8")
    parser = Document()
    parser.feed(text)
    parser.close()
    return text, parser


def main() -> int:
    failures: list[str] = []
    home_path = ROOT / "index.html"
    codex_path = ROOT / "dossier" / "index.html"
    css_path = ROOT / "assets" / "site.css"
    js_path = ROOT / "assets" / "site.js"
    readme_path = ROOT / "README.md"

    for path in (home_path, codex_path, css_path, js_path, readme_path):
        check(path.is_file(), f"Required file is missing: {path.relative_to(ROOT)}", failures)
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1

    home, home_doc = parse(home_path)
    codex, codex_doc = parse(codex_path)
    css = css_path.read_text(encoding="utf-8")
    js = js_path.read_text(encoding="utf-8")
    readme = readme_path.read_text(encoding="utf-8")

    for label, source, document, base in (
        ("index.html", home, home_doc, home_path.parent),
        ("dossier/index.html", codex, codex_doc, codex_path.parent),
    ):
        duplicates = sorted({item for item in document.ids if document.ids.count(item) > 1})
        check(not duplicates, f"{label} has duplicate IDs: {duplicates}", failures)
        check(not document.images_without_alt, f"{label} has images without accessible alt handling", failures)
        id_set = set(document.ids)
        missing = sorted({url[1:] for url in document.links if url.startswith("#") and url[1:] not in id_set})
        check(not missing, f"{label} has broken fragment links: {missing}", failures)

        for asset in document.assets:
            parsed = urlparse(asset)
            if parsed.scheme or asset.startswith(("data:", "mailto:", "tel:", "#")):
                continue
            local = (base / asset.split("?", 1)[0].split("#", 1)[0]).resolve()
            check(local.is_file(), f"{label} references a missing local asset: {asset}", failures)

    chapters = codex.count('<details class="codex-entry reveal"')
    check(chapters == 100, f"Codex must contain exactly 100 chapter entries; found {chapters}", failures)
    check(readme.count("<!-- FLASH_PROFILE_AUTO_START -->") == 1, "README generated-section start marker must appear once", failures)
    check(readme.count("<!-- FLASH_PROFILE_AUTO_END -->") == 1, "README generated-section end marker must appear once", failures)
    check("https://flashhez777.github.io/flashhez777/dossier/" in readme, "README must link to the public codex URL", failures)
    check('class="menu-toggle"' in codex and 'id="primary-nav"' in codex, "Codex must include accessible mobile navigation", failures)
    check("prefers-reduced-motion:reduce" in css, "CSS must honor reduced-motion preferences", failures)
    check("@keyframes" in css, "CSS must provide animation keyframes", failures)
    check("requestAnimationFrame" in js and "ambient-canvas" in js, "JavaScript must include the ambient animation loop", failures)
    check("IntersectionObserver" in js, "JavaScript must include scroll-reveal observation", failures)
    check("reducedMotion" in js, "JavaScript must disable continuous motion when reduced motion is requested", failures)
    check("pointer-glow" in css and "pointer-glow" in js, "Pointer lighting should be implemented in both CSS and JS", failures)

    if failures:
        print("Portfolio validation failed:", file=sys.stderr)
        print("\n".join(f"- {failure}" for failure in failures), file=sys.stderr)
        return 1

    print(f"Portfolio validation passed: {home_doc.image_count} home images, {codex_doc.image_count} codex images, {chapters} chapters.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
