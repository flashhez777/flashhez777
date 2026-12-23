#!/usr/bin/env python3
"""Static structural checks for the FLASH portfolio, Codex and GitHub telemetry."""

from __future__ import annotations

import json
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
    not_found_path = ROOT / "404.html"
    design_test_path = ROOT / "tests" / "test_2027_design_contract.py"
    css_path = ROOT / "assets" / "site.css"
    js_path = ROOT / "assets" / "site.js"
    readme_path = ROOT / "README.md"
    sync_path = ROOT / "tools" / "sync_github_activity.py"
    state_path = ROOT / "data" / "activity-state.json"
    test_path = ROOT / "tests" / "test_sync_github_activity.py"
    deploy_path = ROOT / ".github" / "workflows" / "deploy-portfolio.yml"

    for path in (
        home_path, codex_path, not_found_path, css_path, js_path, readme_path,
        sync_path, state_path, test_path, design_test_path, deploy_path,
    ):
        check(path.is_file(), f"Required file is missing: {path.relative_to(ROOT)}", failures)
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1

    home, home_doc = parse(home_path)
    codex, codex_doc = parse(codex_path)
    not_found, not_found_doc = parse(not_found_path)
    css = css_path.read_text(encoding="utf-8")
    js = js_path.read_text(encoding="utf-8")
    readme = readme_path.read_text(encoding="utf-8")
    sync_script = sync_path.read_text(encoding="utf-8")
    deploy = deploy_path.read_text(encoding="utf-8")

    for label, source, document, base in (
        ("index.html", home, home_doc, home_path.parent),
        ("dossier/index.html", codex, codex_doc, codex_path.parent),
        ("404.html", not_found, not_found_doc, not_found_path.parent),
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
            clean_asset = asset.split("?", 1)[0].split("#", 1)[0]
            if clean_asset.startswith("/flashhez777/"):
                local = (ROOT / clean_asset.removeprefix("/flashhez777/")).resolve()
            elif clean_asset.startswith("/"):
                local = (ROOT / clean_asset.lstrip("/")).resolve()
            else:
                local = (base / clean_asset).resolve()
            check(local.is_file(), f"{label} references a missing local asset: {asset}", failures)

    chapters = codex.count('<details class="codex-entry reveal"')
    check(chapters == 100, f"Codex must contain exactly 100 chapter entries; found {chapters}", failures)
    check(readme.count("<!-- FLASH_PROFILE_AUTO_START -->") == 1, "README generated-section start marker must appear once", failures)
    check(readme.count("<!-- FLASH_PROFILE_AUTO_END -->") == 1, "README generated-section end marker must appear once", failures)
    check("https://flashhez777.github.io/flashhez777/dossier/" in readme, "README must link to the public codex URL", failures)
    check('<a id="github-activity"></a>' in readme, "README must expose its live activity section anchor", failures)
    check("https://flashhez777.github.io/flashhez777/#activity" in readme, "README must link to the live activity dashboard", failures)
    check("github-readme-stats.vercel.app" not in readme, "README should not depend on third-party stat-card images", failures)
    check(not re.search(r"windows|powershell|win32|win64|winnt|threadtool|winring0|inpout32|winio|wmi|winrt|microsoft|batchfile", readme, re.IGNORECASE),
          "Profile README must remain Kali/Linux-focused without Windows-specific references", failures)
    check('class="menu-toggle"' in codex and 'id="primary-nav"' in codex, "Codex must include accessible mobile navigation", failures)
    check('class="hero-layout"' in home and 'class="mr-desktop reveal" id="terminal"' in home, "Homepage must include the Kali terminal desktop hero", failures)
    check("KALI DESKTOP / 2027" in home and "family=Space+Grotesk" in home and "family=Space+Grotesk" in codex, "Homepage and Codex must share the 2027 typography system", failures)
    check('class="site-page site-codex mr-robot-kali-theme"' in codex and ".site-codex" in css, "Codex must use the shared design-system scope", failures)
    check('class="site-page site-not-found mr-robot-kali-theme"' in not_found and "noindex" in not_found, "404 page must use the shared design system and noindex metadata", failures)
    check("event.key === \'Escape\'" in js, "Mobile navigation must close on Escape", failures)
    check("frameInterval = 1000 / 30" in js and "ambientObserver" in js, "Ambient canvas must be throttled and suspended off-hero", failures)
    check("min-height:44px" in css and "@media(hover:hover)" in css, "Design system must provide touch-sized controls and hover-only enhancements", failures)
    check("@container" in css, "Responsive components must include container-query behavior", failures)
    check("prefers-reduced-motion:reduce" in css, "CSS must honor reduced-motion preferences", failures)
    check("@keyframes" in css, "CSS must provide animation keyframes", failures)
    check("requestAnimationFrame" in js and "ambient-canvas" in js, "JavaScript must include the ambient animation loop", failures)
    check("IntersectionObserver" in js, "JavaScript must include scroll-reveal observation", failures)
    check("reducedMotion" in js, "JavaScript must disable continuous motion when reduced motion is requested", failures)
    check("pointer-glow" in css and "pointer-glow" in js, "Pointer lighting should be implemented in both CSS and JS", failures)

    required_activity_ids = {
        "activity", "activity-status", "activity-updated", "activity-refresh",
        "activity-chart", "activity-chart-labels", "activity-feed",
        "activity-languages", "activity-repositories",
    }
    missing_activity_ids = sorted(required_activity_ids - set(home_doc.ids))
    check(not missing_activity_ids, f"Live activity dashboard is missing IDs: {missing_activity_ids}", failures)
    check(home.count("data-activity-value=") == 6, "Activity dashboard must expose six public metric counters", failures)
    check('href="#activity"' in home, "Primary navigation must link to live activity", failures)
    check("img{filter:grayscale(100%)}" in css, "All website imagery must use the monochrome filter", failures)
    check("--void:#07090d" in css and "color-scheme:dark;" in css and "mr-robot-kali-theme" in css,
          "Shared site design system must use the dark Kali-inspired theme", failures)
    check('content="dark"' in home and 'content="dark"' in codex and 'content="dark"' in not_found,
          "Homepage, Codex and 404 must all advertise a dark color scheme", failures)
    check('content="light"' not in home and 'content="light"' not in codex and 'content="light"' not in not_found,
          "No public page may retain light color-scheme metadata", failures)
    check("kaliAmbient" in css and "terminalBoot" in css and "scanlineDrift" in css,
          "Linux terminal theme must include layered desktop and terminal motion", failures)
    manifest = json.loads((ROOT / "site.webmanifest").read_text(encoding="utf-8"))
    check(manifest.get("theme_color") == "#080b10" and manifest.get("background_color") == "#080b10",
          "Installed web app colors must match the dark Linux theme", failures)
    check('id="portfolio-terminal-form"' in home and "Object.prototype.hasOwnProperty.call(commands, command)" in js,
          "Portfolio terminal must use a fixed safe command allowlist", failures)
    check("LOCAL COMMANDS ONLY" in home and "eval(" not in js and "new Function" not in js,
          "Browser terminal must not evaluate arbitrary commands", failures)
    check('id="quotes"' in home and 'id="mr-quote-text"' in home and "h4ndshake" in js,
          "Mr. Robot quote carousel must have an attributed quote set", failures)
    check("Hack" in css and "font:12px/1.48" in css and "#aaa" in css,
          "Kali terminal must use Hack 12px and muted grey text", failures)
    check("Linux-first" in readme and "linux-workstation" in readme and "Kali Linux" in readme,
          "README must reflect the Linux-first workstation direction", failures)
    check("activity-chart-line" in css and "activityPulse" in css, "Activity charts and status indicators must be animated", failures)
    check("new URL('data/activity.json'" in js, "Browser must read the published activity snapshot", failures)
    check("refreshDelay = 90000" in js, "Browser polling should be bounded to a 90-second snapshot check", failures)
    check("safeGithubLink" in js and "textContent" in js, "Activity rendering must validate links and render API text safely", failures)

    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        state = {}
        failures.append(f"Activity ETag state must be valid JSON: {exc}")
    check(state.get("schema_version") == 2 and isinstance(state.get("pages"), dict),
          "Activity ETag state must use schema_version 2 and a pages object", failures)

    check("If-None-Match" in sync_script and "ETag" in sync_script,
          "Activity collector must use GitHub ETag conditional requests", failures)
    check("X-Poll-Interval" in sync_script and "public_only" in sync_script,
          "Activity collector must honor poll guidance and public-only scope", failures)
    check("MAX_EVENT_PAGES = 3" in sync_script and "MAX_EVENT_PAGES * 100" in sync_script or "[:300]" in sync_script,
          "Activity collector must cap the event window at 300 events", failures)
    check('cron: "*/5 * * * *"' in deploy, "Portfolio deployment must schedule five-minute telemetry refreshes", failures)
    check('      - "**"' in deploy, "Any push to main should trigger a public activity refresh", failures)
    check("python tools/sync_github_activity.py" in deploy and "actions/deploy-pages@v4" in deploy,
          "Deployment must build telemetry and publish the Pages artifact", failures)
    check("actions/cache@v4" in deploy and "flash-activity-state-v2-" in deploy,
          "Deployment must retain the public-event ETag state in Actions cache", failures)
    check("contents: read" in deploy and "git push origin HEAD:main" not in deploy,
          "Telemetry deployment must not write cache commits to the source repository", failures)
    check("GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}" in deploy,
          "Telemetry workflow must use the scoped Actions token instead of a browser token", failures)

    if failures:
        print("Portfolio validation failed:", file=sys.stderr)
        print("\n".join(f"- {failure}" for failure in failures), file=sys.stderr)
        return 1

    print(
        f"Portfolio validation passed: {home_doc.image_count} home images, "
        f"{codex_doc.image_count} codex images, {not_found_doc.image_count} error-page images, "
        f"{chapters} chapters, six live activity metrics, ETag-backed public telemetry, "
        "2027 design contracts."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
