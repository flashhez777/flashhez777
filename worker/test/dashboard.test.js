import test from "node:test";
import assert from "node:assert/strict";
import { dashboardHTML } from "../src/dashboard.js";

test("dashboard renders the cinematic command environment without external assets", () => {
  const html = dashboardHTML("flashhez777");
  assert.match(html, /Obsidian Command Environment/);
  assert.match(html, /Network \/ System Topology/);
  assert.match(html, /history-chart/);
  assert.match(html, /atmosphere/);
  assert.match(html, /prefers-reduced-motion/);
  assert.match(html, /\/api\/v1\/telemetry/);
  assert.match(html, /\/api\/v1\/history/);
  assert.doesNotMatch(html, /https:\/\/cdn\./i);
  assert.doesNotMatch(html, /https:\/\/fonts\./i);
});

test("dashboard escapes operator text before placing it in markup", () => {
  const html = dashboardHTML('flash<script>alert("x")</script>');
  assert.match(html, /FLASH&lt;SCRIPT&gt;ALERT\(&quot;X&quot;\)&lt;\/SCRIPT&gt;/);
  assert.doesNotMatch(html, /<script>alert\("x"\)<\/script>/i);
});

test("dashboard exposes a real authenticated-peer view instead of fabricated nodes", () => {
  const html = dashboardHTML();
  assert.match(html, /AUTHENTICATED PEER/);
  assert.match(html, /NO REMOTE PEERS CONFIGURED/);
  assert.match(html, /GITHUB API/);
  assert.match(html, /D1 \/ SQLITE/);
});
