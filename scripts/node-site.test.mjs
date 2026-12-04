import test from "node:test";
import assert from "node:assert/strict";
import { createSiteServer } from "./dev-server.mjs";
import { validateSite } from "./validate-site.mjs";

test("source validator recognizes the 4K cockpit and Node.js bridge", async () => {
  const result = await validateSite();
  assert.equal(result.node, ">=22");
  assert.ok(result.svgCircles >= 100);
  assert.ok(result.svgIds > 10);
});

test("local preview serves the static site and same-origin assets", async (t) => {
  const server = createSiteServer();
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });
  t.after(() => new Promise((resolve) => server.close(resolve)));
  const address = server.address();
  assert.ok(address && typeof address === "object");
  const base = "http://127.0.0.1:" + address.port;

  const page = await fetch(base + "/");
  assert.equal(page.status, 200);
  assert.match(page.headers.get("content-type") || "", /text\/html/);
  assert.equal(page.headers.get("x-content-type-options"), "nosniff");
  const pageText = await page.text();
  assert.match(pageText, /ORIGIN SYSTEM/);
  assert.match(pageText, /flash-badgemaxxer-credits-animated-480\\.webp 480w/);
  assert.match(pageText, /flash-fallen-orbiter-poster-2400\\.avif 2400w/);

  const hero = await fetch(base + "/assets/flash-fallen-hero.svg");
  assert.equal(hero.status, 200);
  assert.match(hero.headers.get("content-type") || "", /image\/svg\+xml/);
  assert.match(await hero.text(), /NODE\.JS/);

  const orbiterSvg = await fetch(base + "/assets/flash-fallen-orbiter-4k.svg");
  assert.equal(orbiterSvg.status, 200);
  assert.match(orbiterSvg.headers.get("content-type") || "", /image\/svg\+xml/);
  assert.match(orbiterSvg.headers.get("content-security-policy") || "", /frame-ancestors 'self'/);
  assert.match(orbiterSvg.headers.get("content-security-policy") || "", /media-src 'self' data:/);
  assert.match(orbiterSvg.headers.get("content-security-policy") || "", /style-src 'self' 'unsafe-inline'/);
  const orbiterSvgText = await orbiterSvg.text();
  assert.match(orbiterSvgText, /<foreignObject[\s\S]*<xhtml:video/);
  assert.match(orbiterSvgText, /type="image\/avif"/);
  assert.match(orbiterSvgText, /type="image\/webp"/);
  assert.match(orbiterSvgText, /flash-fallen-orbiter-poster-2400\.avif 2400w/);
  assert.match(orbiterSvgText, /\.\/flash-fallen-orbiter-4k\.mp4/);
  assert.match(orbiterSvgText, /\.\/flash-fallen-orbiter-poster\.webp/);

  const retiredContribution = await fetch(base + "/profile-3d-contrib/profile-fallen-silver.svg");
  const retiredLanguages = await fetch(base + "/profile-3d-contrib/profile-languages.svg");
  assert.equal(retiredContribution.status, 404);
  assert.equal(retiredLanguages.status, 404);

  const orbiterVideo = await fetch(base + "/assets/flash-fallen-orbiter-4k.mp4");
  assert.equal(orbiterVideo.status, 200);
  assert.match(orbiterVideo.headers.get("content-type") || "", /video\/mp4/);

  const orbiterPoster = await fetch(base + "/assets/flash-fallen-orbiter-poster.webp");
  assert.equal(orbiterPoster.status, 200);
  assert.match(orbiterPoster.headers.get("content-type") || "", /image\/webp/);

  const telemetry = await fetch(base + "/data/live-telemetry.json");
  assert.equal(telemetry.status, 200);
  assert.match(telemetry.headers.get("content-type") || "", /application\/json/);
});

test("local preview blocks repository internals and traversal", async (t) => {
  const server = createSiteServer();
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });
  t.after(() => new Promise((resolve) => server.close(resolve)));
  const address = server.address();
  assert.ok(address && typeof address === "object");
  const base = "http://127.0.0.1:" + address.port;

  for (const path of [
    "/package.json", "/README.md", "/.git/config",
    "/.github/workflows/pages.yml", "/worker/.wrangler/state.json",
    "/scripts/validate-site.mjs", "/%2e%2e/package.json"
  ]) {
    const response = await fetch(base + path);
    assert.equal(response.status, 404, "Expected blocked path: " + path);
  }
});

test("local preview rejects unsupported methods and does not list directories", async (t) => {
  const server = createSiteServer();
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });
  t.after(() => new Promise((resolve) => server.close(resolve)));
  const address = server.address();
  assert.ok(address && typeof address === "object");
  const base = "http://127.0.0.1:" + address.port;

  const post = await fetch(base + "/", { method: "POST" });
  assert.equal(post.status, 405);
  assert.match(post.headers.get("allow") || "", /GET, HEAD/);
  assert.equal((await fetch(base + "/assets/")).status, 404);
});
