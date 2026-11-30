import test from "node:test";
import assert from "node:assert/strict";
import worker from "../src/index.js";

test("FLASH Adaptive Scaling manifest and capability routes are public JSON", async () => {
  const manifestResponse = await worker.fetch(new Request("https://flash.example/api/v1/adaptive-scaling/manifest"), {});
  assert.equal(manifestResponse.status, 200);
  const manifest = await manifestResponse.json();
  assert.equal(manifest.service, "FLASH ADAPTIVE SCALING API");
  assert.deepEqual(Object.keys(manifest.scaling_levels), ["stretched", "by_gpu", "no_aspect_ratio", "aspect_ratio"]);

  const capabilitiesResponse = await worker.fetch(new Request("https://flash.example/api/v1/adaptive-scaling/capabilities"), {});
  assert.equal(capabilitiesResponse.status, 200);
  const capabilities = await capabilitiesResponse.json();
  assert.equal(capabilities.service, "FLASH ADAPTIVE SCALING CAPABILITIES");
  assert.equal(capabilities.platforms.android.global_display_scaling, false);
});

test("FLASH Adaptive Scaling plan endpoint validates and calculates aspect scaling", async () => {
  const response = await worker.fetch(new Request("https://flash.example/api/v1/adaptive-scaling/plan", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({
      platform: "linux", session: "x11", gpu_vendor: "intel",
      scaling_level: "aspect_ratio",
      source_width: 1280, source_height: 1024,
      target_width: 1920, target_height: 1080
    })
  }), {});
  assert.equal(response.status, 200);
  const plan = await response.json();
  assert.equal(plan.accepted, true);
  assert.equal(plan.transform.scale_x, 1.0546875);
  assert.equal(plan.transform.scale_x, plan.transform.scale_y);
  assert.equal(plan.execution.executable_by_worker, false);
});

test("FLASH Adaptive Scaling plan route rejects malformed or unsupported requests", async () => {
  const malformed = await worker.fetch(new Request("https://flash.example/api/v1/adaptive-scaling/plan", {
    method: "POST", headers: { "content-type": "application/json" }, body: "{"
  }), {});
  assert.equal(malformed.status, 400);

  const invalid = await worker.fetch(new Request("https://flash.example/api/v1/adaptive-scaling/plan", {
    method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({
      platform: "linux", gpu_vendor: "intel", scaling_level: "stretch",
      source_width: 1920, source_height: 1080, target_width: 1920, target_height: 1080
    })
  }), {});
  assert.equal(invalid.status, 400);
});

test("FLASH Adaptive Scaling preflight supports the plan endpoint", async () => {
  const response = await worker.fetch(new Request("https://flash.example/api/v1/adaptive-scaling/plan", {
    method: "OPTIONS",
    headers: { "access-control-request-headers": "content-type" }
  }), {});
  assert.equal(response.status, 204);
  assert.match(response.headers.get("access-control-allow-methods") || "", /POST/);
});
