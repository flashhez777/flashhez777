import test from "node:test";
import assert from "node:assert/strict";
import { adaptiveScalingManifest, adaptiveScalingCapabilities, createAdaptiveScalingPlan } from "../src/adaptive-scaling.js";

test("adaptive scaling manifest publishes four requested levels and device-local execution", () => {
  const manifest = adaptiveScalingManifest();
  assert.deepEqual(manifest.scaling_levels && Object.keys(manifest.scaling_levels), ["stretched","by_gpu","no_aspect_ratio","aspect_ratio"]);
  assert.match(manifest.execution_model, /device/);
});

test("aspect ratio produces uniform fit and centered letterbox offsets", () => {
  const plan = createAdaptiveScalingPlan({platform:"linux",session:"x11",gpu_vendor:"intel",scaling_level:"aspect_ratio",source_width:1280,source_height:1024,target_width:1920,target_height:1080});
  assert.equal(plan.transform.preserve_aspect_ratio, true);
  assert.equal(plan.transform.scale_x, plan.transform.scale_y);
  assert.equal(plan.transform.scale_x, 1.0546875);
  assert.ok(plan.transform.offset_x > 0);
  assert.equal(plan.provider.id, "xrandr-x11");
});

test("stretched and no_aspect_ratio fill the target with independent axes", () => {
  for (const scaling_level of ["stretched","no_aspect_ratio"]) {
    const plan = createAdaptiveScalingPlan({platform:"linux",session:"x11",gpu_vendor:"amd",scaling_level,source_width:1280,source_height:1024,target_width:1920,target_height:1080});
    assert.equal(plan.transform.preserve_aspect_ratio, false);
    assert.equal(plan.transform.scale_x, 1.5);
    assert.equal(plan.transform.scale_y, 1.0546875);
    assert.equal(plan.transform.offset_x, 0);
  }
});

test("GPU mode routes to vendor adapter and does not promise Worker-side execution", () => {
  const nvidia = createAdaptiveScalingPlan({platform:"linux",session:"x11",gpu_vendor:"nvidia",scaling_level:"by_gpu",gpu_scaling_mode:"stretched",source_width:1024,source_height:768,target_width:1920,target_height:1080});
  assert.equal(nvidia.provider.id, "nvidia-settings-x11");
  assert.equal(nvidia.execution.driver_operation, true);
  assert.equal(nvidia.execution.executable_by_worker, false);
  const intel = createAdaptiveScalingPlan({platform:"windows",gpu_vendor:"intel",scaling_level:"by_gpu",source_width:1280,source_height:720,target_width:1920,target_height:1080});
  assert.equal(intel.provider.id, "intel-igcl");
});

test("Windows vendor drivers expose native providers for all explicit display scaling levels", () => {
  for (const [gpu_vendor, provider] of [["nvidia","nvidia-nvapi"],["amd","amd-adlx"],["intel","intel-igcl"]]) {
    for (const scaling_level of ["stretched","no_aspect_ratio","aspect_ratio","by_gpu"]) {
      const plan = createAdaptiveScalingPlan({
        platform:"windows",gpu_vendor,scaling_level,
        gpu_scaling_mode:"aspect_ratio",
        source_width:1280,source_height:1024,target_width:1920,target_height:1080
      });
      assert.equal(plan.provider.id, provider);
      assert.equal(plan.execution.driver_operation, true);
      assert.equal(plan.execution.executable_by_worker, false);
    }
  }
});

test("mobile plans stay application-scoped and refuse system-wide GPU claims", () => {
  const android = createAdaptiveScalingPlan({platform:"android",gpu_vendor:"qualcomm",scaling_level:"stretched",source_width:1080,source_height:2400,target_width:1080,target_height:2400});
  assert.equal(android.execution.scope, "application-window");
  assert.equal(android.execution.executable_by_worker, false);
  const ios = createAdaptiveScalingPlan({platform:"ios",gpu_vendor:"apple",scaling_level:"by_gpu",source_width:1179,source_height:2556,target_width:1179,target_height:2556});
  assert.equal(ios.execution.scope, "application-view");
  assert.equal(ios.execution.ready, true);
  assert.equal(ios.execution.gpu_compositing, true);
  assert.equal(ios.execution.driver_operation, false);
});

test("invalid scaling levels, vendors and dimensions are rejected", () => {
  const base = {platform:"linux",gpu_vendor:"nvidia",scaling_level:"stretched",source_width:1920,source_height:1080,target_width:1920,target_height:1080};
  assert.throws(() => createAdaptiveScalingPlan({...base,scaling_level:"stretch"}), /scaling_level/);
  assert.throws(() => createAdaptiveScalingPlan({...base,gpu_vendor:"mystery"}), /gpu_vendor/);
  assert.throws(() => createAdaptiveScalingPlan({...base,target_width:99999}), /target_width/);
});

test("capability matrix reports native vendor APIs and phone scope limits", () => {
  const caps = adaptiveScalingCapabilities();
  assert.equal(caps.platforms.windows.vendors.nvidia.api, "NVIDIA NVAPI");
  assert.equal(caps.platforms.windows.vendors.amd.api, "AMD ADLX");
  assert.equal(caps.platforms.windows.vendors.intel.api, "Intel IGCL");
  assert.equal(caps.platforms.android.global_display_scaling, false);
  assert.equal(caps.platforms.ios.global_display_scaling, false);
});
