#!/usr/bin/env node
import { cp, copyFile, mkdir, rm, writeFile } from "node:fs/promises";
import { resolve, dirname, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { validateSite } from "./validate-site.mjs";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const OUT = resolve(ROOT, "_site");
const ROOT_FILES = [
  "index.html",
  "styles.css",
  "script.js",
  "favicon.svg",
  "site.webmanifest",
  "robots.txt",
  "404.html"
];

await validateSite(ROOT);
await rm(OUT, { recursive: true, force: true });
await mkdir(resolve(OUT, "assets"), { recursive: true });
await mkdir(resolve(OUT, "data"), { recursive: true });
await mkdir(resolve(OUT, "profile-3d-contrib"), { recursive: true });

for (const name of ROOT_FILES) {
  await copyFile(resolve(ROOT, name), resolve(OUT, name));
}
await Promise.all([
  cp(resolve(ROOT, "assets"), resolve(OUT, "assets"), { recursive: true }),
  copyFile(
    resolve(ROOT, "data/live-telemetry.json"),
    resolve(OUT, "data/live-telemetry.json")
  ),
  copyFile(
    resolve(ROOT, "profile-3d-contrib/profile-fallen-silver.svg"),
    resolve(OUT, "profile-3d-contrib/profile-fallen-silver.svg")
  ),
  copyFile(
    resolve(ROOT, "profile-3d-contrib/profile-languages.svg"),
    resolve(OUT, "profile-3d-contrib/profile-languages.svg")
  )
]);
await writeFile(resolve(OUT, ".nojekyll"), "", "utf8");

process.stdout.write("Built static GitHub Pages site at " + relative(ROOT, OUT) + "/\n");
process.stdout.write("Node.js tooling stays out of the published site.\n");
