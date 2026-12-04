#!/usr/bin/env node
import { readFile, access } from "node:fs/promises";
import { resolve, dirname } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const REQUIRED = [
  "index.html", "styles.css", "script.js", "404.html", "favicon.svg",
  "site.webmanifest", "assets/flash-fallen-hero.svg",
  "assets/flash-fallen-orbiter-reference.webp",
  "assets/flash-fallen-hero.css", "assets/origin-system-motion.css",
  "assets/origin-system-motion.js", "package.json",
  "scripts/dev-server.mjs", "scripts/build-site.mjs",
  "scripts/node-site.test.mjs", "scripts/render_orbiter_motion.py", ".github/workflows/orbiter-motion.yml", "data/live-telemetry.json",
  "assets/origin-orbiter-video.js",
  "profile-3d-contrib/profile-fallen-silver.svg",
  "profile-3d-contrib/profile-languages.svg"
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

  const orbiterVideoActive = html.includes('data-origin-orbiter')
    && html.includes('./assets/flash-fallen-orbiter-4k.mp4')
    && html.includes('./assets/flash-fallen-orbiter-poster.webp');
  const referenceImageActive = html.includes('./assets/flash-fallen-orbiter-reference.webp');
  const svgHeroFallback = html.includes('./assets/flash-fallen-hero.svg');
  assert(orbiterVideoActive || referenceImageActive || svgHeroFallback,
    "The hero must expose its self-hosted Orbiter reference, SVG fallback, or activated native 4K video.");
  if (referenceImageActive || orbiterVideoActive) {
    assert(html.includes('class="orbiter-render-cta"'),
      "The Orbiter video launch overlay is missing.");
  }
  assert(html.includes('data-origin-orbiter autoplay muted loop playsinline'),
    "The Orbiter hero video must autoplay silently and loop inline.");
  assert(html.includes('href="./assets/flash-fallen-orbiter-4k.mp4"'),
    "The Orbiter hero must open its same-origin MP4 asset.");
  if (orbiterVideoActive) {
    assert(html.includes('./assets/origin-orbiter-video.js'),
      "Animated Orbiter playback must include the reduced-motion controller.");
    assert(heroCss.includes(".hero-visual video"),
      "Animated Orbiter video styling is missing.");
  }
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
