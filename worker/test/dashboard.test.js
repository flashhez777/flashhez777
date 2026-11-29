import test from "node:test";
import assert from "node:assert/strict";
import { dashboardHTML } from "../src/dashboard.js";
import { Script } from "node:vm";

test("hybrid desktop renders the Fallen Angel Windows and Linux-inspired shell", () => {
  const html = dashboardHTML("flashhez777");
  assert.match(html, /FALLEN ANGEL/);
  assert.match(html, /FALLEN ANGEL — SYSTEM EXPLORER/);
  assert.match(html, /DESKTOP ENVIRONMENT/);
  assert.match(html, /start-menu/);
  assert.match(html, /taskbar/);
  assert.match(html, /desktop-icons/);
  assert.match(html, /LIVE TILES \/ WINDOWS 8 WORKSPACE/);
  assert.match(html, /tile-followers/);
  assert.match(html, /tile-nodes/);
  assert.match(html, /Fallen silver/);
  assert.match(html, /Kali crimson/);
  assert.match(html, /FLASH SYNC/);
  assert.match(html, /API CONTROL PLANE/);
  assert.match(html, /sync-run-button/);
  assert.match(html, /sync-api-token/);
  assert.match(html, /FLASH_SYNC_API_TOKEN/);
  assert.match(html, /flash-sync show unified API status/);
  assert.match(html, /Windows 7 Aero glass/);
  assert.match(html, /Windows 8 live tiles/);
  assert.match(html, /Windows 10 desktop workflow/);
  assert.match(html, /Windows 11 Fluent acrylic/);
  assert.match(html, /Windows 12-inspired concept/);
  assert.match(html, /Arch-inspired/);
  assert.match(html, /Kali-inspired/);
});

test("desktop keeps live telemetry, network, history and terminal interfaces", () => {
  const html = dashboardHTML();
  assert.match(html, /Network \/ System Topology/);
  assert.match(html, /topology-links/);
  assert.match(html, /history-chart/);
  assert.match(html, /api\/v1\/telemetry/);
  assert.match(html, /api\/v1\/history/);
  assert.match(html, /terminalCommand/);
  assert.match(html, /fastfetch/);
  assert.match(html, /NO REMOTE PEERS CONFIGURED/);
  assert.match(html, /prefers-reduced-motion/);
});

test("dashboard has no third-party runtime CDN and safely escapes operator text", () => {
  const html = dashboardHTML('flash<script>alert("x")</script>');
  assert.doesNotMatch(html, /https:\/\/cdn\./i);
  assert.doesNotMatch(html, /https:\/\/fonts\./i);
  assert.match(html, /FLASH&lt;SCRIPT&gt;ALERT\(&quot;X&quot;\)&lt;\/SCRIPT&gt;/);
  assert.doesNotMatch(html, /<script>alert\("x"\)<\/script>/i);
});

test("desktop terminal is read-only and refuses host-level sudo execution", () => {
  const html = dashboardHTML();
  assert.match(html, /browser telemetry console, not a host shell/);
  assert.match(html, /sudo/);
  assert.match(html, /read-only commands/);
});


test("Fallen Angel desktop has a complete adaptive motion system", () => {
  const html = dashboardHTML();
  assert.match(html, /motionSuite/);
  assert.match(html, /motion-reveal/);
  assert.match(html, /IntersectionObserver/);
  assert.match(html, /pointermove/);
  assert.match(html, /radarSweep/);
  assert.match(html, /sheenSweep/);
  assert.match(html, /valuePulse/);
  assert.match(html, /prefers-reduced-motion/);
});


test("desktop exposes the animated FLASH CopyGuard forks, PR and source-match tracker", () => {
  const html = dashboardHTML();
  assert.match(html, /CopyGuard Tracker/);
  assert.match(html, /data-app="copyguard"/);
  assert.match(html, /data-copyguard-tab="forks"/);
  assert.match(html, /data-copyguard-tab="pull_requests"/);
  assert.match(html, /data-copyguard-tab="potential_copies"/);
  assert.match(html, /data-copyguard-tab="overview"/);
  assert.match(html, /data-copyguard-tab="activity_log"/);
  assert.match(html, /data-copyguard-tab="timeline"/);
  assert.match(html, /data-copyguard-tab="compare"/);
  assert.match(html, /data-copyguard-tab="claude_ai"/);
  assert.match(html, /COMPARE TIMELINES/);
  assert.match(html, /CLAUDE BOT COMMITS/);
  assert.match(html, /copyguard-timeline/);
  assert.match(html, /ACTIVITY LOG/);
  assert.match(html, /OPEN GITHUB REPORT FORM/);
  assert.match(html, /GITHUB USER ID/);
  assert.match(html, /cgaCardEnter/);
  assert.match(html, /IP addresses, MAC addresses, device fingerprints/);
  assert.match(html, /api\/v1\/copyguard\/compare/);
  assert.match(html, /copyguardSheen/);
  assert.match(html, /api\/v1\/copyguard\/tracker/);
  assert.match(html, /api\/v1\/sync\/status/);
  assert.match(html, /D1 SCAN ROWS/);
  assert.match(html, /D1 ACTIVITY ROWS/);
  assert.match(html, /UNVERIFIED MATCH/);
});


test("generated desktop and CopyGuard browser scripts parse as valid JavaScript", () => {
  const html = dashboardHTML();
  const scripts = Array.from(html.matchAll(/<script>([\s\S]*?)<\/script>/g), match => match[1]);
  assert.ok(scripts.length >= 2, "expected desktop and CopyGuard scripts");
  scripts.forEach((source, index) => {
    assert.doesNotThrow(() => new Script(source), "inline script " + index + " must parse");
  });
});
