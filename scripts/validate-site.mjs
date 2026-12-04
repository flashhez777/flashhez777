#!/usr/bin/env node
import { readFile, access } from "node:fs/promises";
import { resolve, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const REQUIRED = [
  "index.html", "styles.css", "script.js", "404.html", "favicon.svg",
  "site.webmanifest", "assets/flash-fallen-hero.svg",
  "assets/flash-fallen-orbiter-reference.webp",
  "assets/flash-fallen-orbiter-4k.svg",
  "assets/flash-fallen-orbiter-4k.mp4",
  "assets/flash-fallen-orbiter-poster.webp",
  "assets/flash-badgemaxxer-credits-animated.webp",
  "assets/flash-fallen-hero.css", "assets/origin-system-motion.css",
  "assets/origin-system-motion.js", "package.json",
  "scripts/dev-server.mjs", "scripts/build-site.mjs",
  "scripts/node-site.test.mjs", "scripts/render_orbiter_motion.py", ".github/workflows/orbiter-motion.yml", "data/live-telemetry.json",
  "assets/origin-orbiter-video.js",
  "scripts/generate_responsive_images.py",
  "scripts/test_responsive_images.py",
  ".github/workflows/responsive-images.yml"
];

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

export async function validateSite(root = ROOT) {
  const project = resolve(root);
  for (const relativePath of REQUIRED) {
    await access(resolve(project, relativePath));
  }

  const [html, svg, heroCss, motionCss, packageText, manifestText] = await Promise.all([
    readFile(resolve(project, "index.html"), "utf8"),
    readFile(resolve(project, "assets/flash-fallen-hero.svg"), "utf8"),
    readFile(resolve(project, "assets/flash-fallen-hero.css"), "utf8"),
    readFile(resolve(project, "assets/origin-system-motion.css"), "utf8"),
    readFile(resolve(project, "package.json"), "utf8"),
    readFile(resolve(project, "site.webmanifest"), "utf8")
  ]);
  const pkg = JSON.parse(packageText);
  JSON.parse(manifestText);

  const rootMatch = svg.match(/<svg\b([^>]*)>/);
  assert(rootMatch, "Hero SVG root is missing.");
  assert(/\bwidth="3840"/.test(rootMatch[1]) && /\bheight="2160"/.test(rootMatch[1]),
    "Hero must remain 3840×2160.");
  assert(/\bviewBox="0 0 3840 2160"/.test(rootMatch[1]),
    "Hero viewBox must remain 16:9 4K.");

  for (const marker of [
    'data-flash-scene="orbiter-cockpit"', 'id="pilot-frame"',
    'id="cockpit-glass"', 'id="flight-hud"',
    'id="right-console"', 'id="pilot-controls"', 'id="nodejs-runtime"'
  ]) {
    assert(svg.includes(marker), "Hero missing Orbiter cockpit marker: " + marker);
  }
  assert(svg.includes("NODE.JS"), "Node.js flight-deck bridge is missing.");
  assert((svg.match(/<circle\b/g) || []).length >= 180,
    "Hero atmospheric particle and cockpit detail count is too low.");
  assert(!/<script\b|<foreignObject\b/i.test(svg),
    "SVG contains executable or foreign content.");
  assert(!/\s(?:href|xlink:href)="https?:\/\//i.test(svg),
    "SVG must not load remote resources.");
  assert(!/\sstyle="/i.test(svg), "SVG must remain CSP-safe without style attributes.");

  const ids = [...svg.matchAll(/\bid="([^"]+)"/g)].map((match) => match[1]);
  assert(ids.length === new Set(ids).size, "Hero SVG contains duplicate IDs.");
  const knownIds = new Set(ids);
  for (const match of svg.matchAll(/url\(#([^)]+)\)/g)) {
    assert(knownIds.has(match[1]), "Unresolved SVG URL reference: #" + match[1]);
  }
  for (const match of svg.matchAll(/\b(?:href|xlink:href)="#([^"]+)"/g)) {
    assert(knownIds.has(match[1]), "Unresolved SVG link: #" + match[1]);
  }

  for (const marker of [
    "./assets/flash-fallen-hero.css",
    "./assets/origin-system-motion.css",
    "./script.js",
    "./assets/origin-system-motion.js",
    "default-src 'self'",
    "object-src 'none'"
  ]) {
    assert(html.includes(marker), "HTML is missing required site/security marker: " + marker);
  }

  assert(html.includes('src="./assets/flash-fallen-orbiter-4k.svg"'),
    "The hero must load the same-origin 4K Orbiter SVG player.");
  assert(html.includes('class="orbiter-render-cta"'),
    "The Orbiter SVG launch link is missing.");
  assert(html.includes('rel="preload" as="image" type="image/avif" imagesrcset="./assets/flash-fallen-orbiter-poster-480.avif'),
    "The responsive AVIF Orbiter poster must be preloaded at high priority.");
  assert(html.includes("flash-badgemaxxer-credits-animated-480.webp 480w")
      && html.includes("flash-badgemaxxer-credits-animated-1200.webp 1200w"),
    "The animated gallery artwork must use responsive WebP candidates.");
  assert(/loading="lazy" decoding="async" fetchpriority="low"/.test(html),
    "Below-the-fold artwork must use lazy loading, asynchronous decoding, and low fetch priority.");
  assert(!/profile-(?:fallen-silver|languages)\.svg|profile-3d-contrib/.test(html),
    "Retired contribution SVGs must not be referenced by the website.");
  const orbiterSvg = await readFile(resolve(project, "assets/flash-fallen-orbiter-4k.svg"), "utf8");
  assert(/width="3840" height="2160"/.test(orbiterSvg),
    "The animated Orbiter SVG must be 3840×2160.");
  assert(orbiterSvg.includes("<foreignObject") && orbiterSvg.includes("<xhtml:video"),
    "The Orbiter SVG must expose its HTML5 video player.");
  assert(orbiterSvg.includes('type="image/avif"') && orbiterSvg.includes('type="image/webp"'),
    "The Orbiter poster must offer AVIF and WebP responsive sources.");
  assert(orbiterSvg.includes('sizes="100vw"')
      && orbiterSvg.includes("flash-fallen-orbiter-poster-3840.avif 3840w"),
    "The Orbiter poster must select image width for the visible viewport.");
  const responsiveGenerator = await readFile(resolve(project, "scripts/generate_responsive_images.py"), "utf8");
  assert(responsiveGenerator.includes("quality=70") && responsiveGenerator.includes("quality=84")
      && responsiveGenerator.includes("\"duration\": durations")
      && responsiveGenerator.includes("ANIMATED_SIZES = (480, 768, 1200)"),
    "The AVIF/WebP generator must preserve responsive animated WebP timing.");
  assert(orbiterSvg.includes("./flash-fallen-orbiter-4k.mp4"),
    "The Orbiter SVG must reference the same-origin MP4 asset.");
  assert(orbiterSvg.includes("./flash-fallen-orbiter-poster.webp"),
    "The Orbiter SVG must reference the 4K WebP poster.");
  assert(orbiterSvg.includes('preload="none"') && !orbiterSvg.includes('autoplay="autoplay"'),
    "The Orbiter MP4 must wait for viewport-aware playback.");
  const siteScript = await readFile(resolve(project, "script.js"), "utf8");
  assert(siteScript.includes("restoreResponsiveGalleryFallback")
      && siteScript.includes("picture.responsive-visual-picture"),
    "Responsive gallery images must fall back to their original source on load errors.");
  const orbiterController = await readFile(resolve(project, "assets/origin-orbiter-video.js"), "utf8");
  assert(orbiterController.includes("iframe.orbiter-svg-player") && orbiterController.includes("IntersectionObserver"),
    "The Orbiter iframe must use visibility-aware playback.");
  assert(orbiterController.includes("restoreOriginalPoster")
      && orbiterController.includes('image.src = "./flash-fallen-orbiter-poster.webp"'),
    "The Orbiter player must fall back to the original 4K WebP if a derivative is unavailable.");
  assert(motionCss.includes("--origin-cyan: #22D3EE") && motionCss.includes("--origin-violet: #A78BFA"),
    "The saturated Origin System palette is missing.");
  assert(heroCss.includes(".orbiter-svg-player"),
    "The Orbiter SVG iframe styling is missing.");
  for (const marker of [
    'data-flash-time-phase="void"',
    'data-flash-time-phase="aurora"',
    'data-flash-time-phase="nova"',
    ".hero-visual::after",
    "prefers-reduced-motion: reduce"
  ]) {
    assert(heroCss.includes(marker), "Hero atmosphere stylesheet is missing: " + marker);
  }
  assert(motionCss.includes("@media (prefers-reduced-motion: reduce)"),
    "Page motion must respect reduced-motion.");
  assert(Number(String(pkg.engines?.node || "").replace(">=", "")) >= 22,
    "Node.js 22+ is required.");
  for (const command of ["dev", "validate", "test", "build", "check"]) {
    assert(typeof pkg.scripts?.[command] === "string", "Missing npm script: " + command);
  }
  assert(Object.keys(pkg.dependencies || {}).length === 0,
    "Site tooling should remain dependency-free.");

  return {
    files: REQUIRED.length,
    svgIds: ids.length,
    svgCircles: (svg.match(/<circle\b/g) || []).length,
    node: pkg.engines.node
  };
}

const invokedDirectly = process.argv[1]
  && import.meta.url === pathToFileURL(resolve(process.argv[1])).href;

if (invokedDirectly) {
  validateSite().then((result) => {
    process.stdout.write("Origin System validation passed: " + JSON.stringify(result) + "\n");
  }).catch((error) => {
    process.stderr.write("Origin System validation failed: " + error.message + "\n");
    process.exitCode = 1;
  });
}
