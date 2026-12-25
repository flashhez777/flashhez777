#!/usr/bin/env python3
"""Static structural checks for the FLASH Windows 10-inspired portfolio, Codex and telemetry."""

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
    windows_test_path = ROOT / "tests" / "test_windows10_portfolio.py"
    css_path = ROOT / "assets" / "site.css"
    windows_css_path = ROOT / "assets" / "windows10.css"
    kali_css_path = ROOT / "assets" / "kali-windows.css"
    js_path = ROOT / "assets" / "site.js"
    windows_js_path = ROOT / "assets" / "windows10-ui.js"
    linux_css_path = ROOT / "assets" / "linux-desktop.css"
    linux_js_path = ROOT / "assets" / "linux-desktop.js"
    readme_path = ROOT / "README.md"
    sync_path = ROOT / "tools" / "sync_github_activity.py"
    state_path = ROOT / "data" / "activity-state.json"
    test_path = ROOT / "tests" / "test_sync_github_activity.py"
    deploy_path = ROOT / ".github" / "workflows" / "deploy-portfolio.yml"

    for path in (
        home_path, codex_path, not_found_path, css_path, windows_css_path, kali_css_path, js_path,
        windows_js_path, linux_css_path, linux_js_path, readme_path, sync_path, state_path, test_path,
        design_test_path, windows_test_path, deploy_path,
    ):
        check(path.is_file(), f"Required file is missing: {path.relative_to(ROOT)}", failures)
    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1

    home, home_doc = parse(home_path)
    codex, codex_doc = parse(codex_path)
    not_found, not_found_doc = parse(not_found_path)
    css = css_path.read_text(encoding="utf-8")
    windows_css = windows_css_path.read_text(encoding="utf-8")
    kali_css = kali_css_path.read_text(encoding="utf-8")
    js = js_path.read_text(encoding="utf-8")
    windows_js = windows_js_path.read_text(encoding="utf-8")
    linux_css = linux_css_path.read_text(encoding="utf-8")
    linux_js = linux_js_path.read_text(encoding="utf-8")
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
    chapter_ids = re.findall(r'id="book-(\d{3})"', codex)
    volume_ids = re.findall(r'id="volume-(\d{2})"', codex)
    check(chapters == 120, f"Codex must contain exactly 120 chapter entries; found {chapters}", failures)
    check(chapter_ids == [f"{number:03d}" for number in range(1, 121)],
          "Codex chapter IDs must run consecutively from 001 through 120", failures)
    check(volume_ids == [f"{number:02d}" for number in range(1, 13)],
          "Codex must contain twelve consecutively numbered volumes", failures)
    check('<div class="codex-count">120<span>CHAPTERS</span></div>' in codex,
          "Codex hero must display the 120-chapter total", failures)
    check('<strong>12</strong><span>VOLUMES</span>' in codex,
          "Codex hero must display the twelve-volume total", failures)

    readme_chapters = re.findall(r"^## Chapter (\d{3}) —", readme, re.MULTILINE)
    check(readme_chapters == [f"{number:03d}" for number in range(1, 121)],
          "Profile README must contain chapters 001 through 120 in order", failures)
    check(readme.count("<!-- FLASH_PROFILE_AUTO_START -->") == 1,
          "README generated-section start marker must appear once", failures)
    check(readme.count("<!-- FLASH_PROFILE_AUTO_END -->") == 1,
          "README generated-section end marker must appear once", failures)
    check("https://flashhez777.github.io/flashhez777/dossier/" in readme,
          "README must link to the public Codex URL", failures)
    check('<a id="github-activity"></a>' in readme,
          "README must expose its live activity section anchor", failures)
    check("https://flashhez777.github.io/flashhez777/#activity" in readme,
          "README must link to the live activity dashboard", failures)
    check("github-readme-stats.vercel.app" not in readme,
          "README should not depend on third-party stat-card images", failures)
    check(all(term in readme for term in ("Windows 10", "Linux", "Android")),
          "Profile README must retain cross-platform engineering interests", failures)
    check("XI — Platform engineering in practice" in readme and
          "XII — Products, community and long-term direction" in readme,
          "Profile README must include the final two book volumes", failures)
    check("ARCH LINUX × KALI LINUX × MINT / SYSTEMS PORTFOLIO" in home and "ARCH × KALI × MINT / 2026" in home,
          "Homepage must identify the Arch / Kali / Mint Linux desktop portfolio", failures)
    check('class="site-page site-home windows10-desktop linux-desktop kali-arch-mint"' in home and
          'class="portfolio-window" id="portfolio-window"' in home,
          "Homepage must use the shared Linux desktop workspace shell", failures)
    check("assets/windows10.css" in home and "assets/linux-desktop.js" in home and "assets/linux-desktop.css" in home,
          "Homepage must load the retained window layout and Linux desktop controls", failures)
    check('class="site-page site-codex windows10-desktop linux-desktop kali-arch-mint"' in codex and
          "../assets/windows10.css" in codex and "../assets/linux-desktop.js" in codex and "../assets/linux-desktop.css" in codex,
          "Codex must use the same Linux desktop design system", failures)
    check('class="site-page site-not-found windows10-desktop linux-desktop kali-arch-mint"' in not_found and
          "noindex" in not_found and "assets/windows10.css" in not_found and "assets/linux-desktop.css" in not_found,
          "404 page must use the Linux desktop design system and noindex metadata", failures)

    check('class="menu-toggle"' in codex and 'id="primary-nav"' in codex,
          "Codex must include accessible mobile navigation", failures)
    check("event.key === 'Escape'" in js,
          "Mobile navigation must close on Escape", failures)
    check("frameInterval = 1000 / 30" in js and "ambientObserver" in js,
          "Ambient canvas must be throttled and suspended off-hero", failures)
    check("min-height:44px" in css and "@media(hover:hover)" in css,
          "Design system must provide touch-sized controls and hover-only enhancements", failures)
    check("@container" in css,
          "Responsive components must include container-query behavior", failures)
    check("prefers-reduced-motion:reduce" in css and
          "prefers-reduced-motion:reduce" in windows_css,
          "CSS must honor reduced-motion preferences", failures)
    check("@keyframes" in css and "@keyframes win-window-open" in windows_css,
          "Homepage and Windows desktop CSS must provide animation keyframes", failures)
    check("requestAnimationFrame" in js and "ambient-canvas" in js,
          "JavaScript must include the ambient animation loop", failures)
    check("IntersectionObserver" in js,
          "JavaScript must include scroll-reveal observation", failures)
    check("reducedMotion" in linux_js and "linux-reduce-motion" in linux_js and "aria-expanded" in linux_js,
          "JavaScript must disable continuous motion when reduced motion is requested", failures)
    check("pointer-glow" in css and "pointer-glow" in js,
          "Pointer lighting should be implemented in both CSS and JS", failures)
    check("--win-blue:#0078d7" in windows_css and
          "Segoe UI" in windows_css and ".win-start-menu" in windows_css,
          "Windows desktop design must use the blue accent, Segoe UI and Start menu surfaces", failures)
    check("win-mark-breathe" in windows_css and "win-boot-load" in windows_css and
          "win-panel-open" in windows_css,
          "Windows desktop needs animated wallpaper, boot and panel states", failures)
    check("--linux-arch:#1797d2" in linux_css and "--linux-kali:#45c8e8" in linux_css and
          "--linux-mint:#9bcf55" in linux_css and ".linux-dock" in linux_css,
          "Linux workspace must include Arch/Kali/Mint palette and a dock", failures)
    check("Applications" in home and "Workspace settings" in home and
          'class="linux-dock"' in home and 'class="linux-dock"' in codex,
          "Linux shell must include the Applications launcher, quick settings and dock", failures)

    required_activity_ids = {
        "activity", "activity-status", "activity-updated", "activity-refresh",
        "activity-chart", "activity-chart-labels", "activity-feed",
        "activity-languages", "activity-repositories",
    }
    missing_activity_ids = sorted(required_activity_ids - set(home_doc.ids))
    check(not missing_activity_ids, f"Live activity dashboard is missing IDs: {missing_activity_ids}", failures)
    check(home.count("data-activity-value=") == 6,
          "Activity dashboard must expose six public metric counters", failures)
    check('href="#activity"' in home,
          "Primary navigation must link to live activity", failures)
    check("img{filter:grayscale(100%)}" in css,
          "Legacy content styles must keep image filtering explicitly scoped", failures)

    manifest = json.loads((ROOT / "site.webmanifest").read_text(encoding="utf-8"))
    check(manifest.get("theme_color") == "#1797d2" and
          manifest.get("background_color") == "#09111a",
          "Installed web app colors must match the Linux workspace palette", failures)
    check('id="portfolio-terminal-form"' in home and
          "Object.prototype.hasOwnProperty.call(commands, command)" in js,
          "Portfolio terminal must use a fixed safe command allowlist", failures)
    check("LOCAL COMMANDS ONLY" in home and "eval(" not in js and "new Function" not in js,
          "Browser terminal must not evaluate arbitrary commands", failures)
    check('id="quotes"' in home and 'id="mr-quote-text"' in home and
          "A successful patch is not the same as a verified result." in js,
          "Engineering note carousel must contain original, unattributed notes", failures)
    check("Segoe UI" in windows_css and "font:12px/1.48" in css,
          "Desktop UI and terminal typography must use readable system fonts", failures)
    check("Linux" in readme and "Windows 10" in readme and "Android" in readme,
          "README must reflect the cross-platform workstation and Windows design direction", failures)
    check("activity-chart-line" in css and "activityPulse" in css,
          "Activity charts and status indicators must be animated", failures)
    check("new URL('data/activity.json'" in js,
          "Browser must read the published activity snapshot", failures)
    check("refreshDelay = 90000" in js,
          "Browser polling should be bounded to a 90-second snapshot check", failures)
    check("safeGithubLink" in js and "textContent" in js,
          "Activity rendering must validate links and render API text safely", failures)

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
    check("MAX_EVENT_PAGES = 3" in sync_script and
          ("MAX_EVENT_PAGES * 100" in sync_script or "[:300]" in sync_script),
          "Activity collector must cap the event window at 300 events", failures)
    check('cron: "*/5 * * * *"' in deploy,
          "Portfolio deployment must schedule five-minute telemetry refreshes", failures)
    check('      - "**"' in deploy,
          "Any push to main should trigger a public activity refresh", failures)
    check("cp -R assets/. _site/assets/" in deploy,
          "Pages artifact must include every referenced site asset", failures)
    check("python tools/sync_github_activity.py" in deploy and
          "actions/deploy-pages@v4" in deploy,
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
        f"{chapters} chapters, twelve volumes, six live activity metrics, "
        "Arch / Kali / Mint Linux desktop contracts, ETag-backed public telemetry."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
