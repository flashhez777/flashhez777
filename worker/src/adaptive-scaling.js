const LEVELS = new Set(["stretched", "by_gpu", "no_aspect_ratio", "aspect_ratio"]);
const PLATFORMS = new Set(["windows", "linux", "android", "ios", "macos"]);
const VENDORS = new Set(["nvidia", "amd", "intel", "apple", "qualcomm", "mediatek", "samsung", "unknown"]);

function boundedText(value, fallback, max=128) {
  return typeof value === "string" && value.trim() ? value.trim().slice(0,max) : fallback;
}
function dimension(value, name) {
  const number = Number(value);
  if (!Number.isInteger(number) || number < 1 || number > 16384) {
    throw new TypeError(name + " must be an integer between 1 and 16384.");
  }
  return number;
}
function displayProvider(platform, vendor, session, scalingLevel) {
  if (platform === "android") return { id:"android-window-gpu-compositor", scope:"application", status:"app-content-compositor" };
  if (platform === "ios") return { id:"ios-view-gpu-compositor", scope:"application", status:"app-content-compositor" };
  if (platform === "windows") {
    if (vendor === "nvidia") return { id:"nvidia-nvapi", scope:"global-display", status:"native-agent-required" };
    if (vendor === "amd") return { id:"amd-adlx", scope:"global-display", status:"native-agent-required" };
    if (vendor === "intel") return { id:"intel-igcl", scope:"global-display", status:"native-agent-required" };
    return { id:"windows-vendor-gpu-provider", scope:"global-display", status:"native-agent-required" };
  }
  if (platform === "linux") {
    if (session === "wayland") {
      return { id:"wayland-compositor", scope:"global-display", status:"compositor-adapter-required" };
    }
    if (session !== "x11") {
      return { id:"x11-session-required", scope:"global-display", status:"unsupported-session" };
    }
    if (scalingLevel === "by_gpu") {
      if (vendor === "nvidia") return { id:"nvidia-settings-x11", scope:"global-display", status:"native-x11-provider" };
      if (vendor === "amd") return { id:"amdgpu-drm-kms", scope:"global-display", status:"native-x11-provider" };
      if (vendor === "intel") return { id:"intel-drm-kms", scope:"global-display", status:"native-x11-provider" };
      return { id:"vendor-gpu-provider", scope:"global-display", status:"native-provider-required" };
    }
    return { id:"xrandr-x11", scope:"global-display", status:"x11-transform-provider" };
  }
  return { id:"unsupported", scope:"none", status:"unsupported-platform" };
}

export function adaptiveScalingManifest() {
  return {
    service: "FLASH ADAPTIVE SCALING API",
    api_version: "1.0.0",
    status: "available",
    scaling_levels: {
      stretched: "Fill the target rectangle using independent horizontal and vertical scale factors.",
      by_gpu: "Delegate scaling to the detected GPU vendor driver; requires a supported local provider.",
      no_aspect_ratio: "Disable aspect-ratio preservation; equivalent to non-uniform full-panel stretch.",
      aspect_ratio: "Uniformly fit the source into the target while preserving its aspect ratio."
    },
    endpoints: [
      { method:"GET", path:"/api/v1/adaptive-scaling/manifest", auth:"public", purpose:"Read API contract and scaling semantics." },
      { method:"GET", path:"/api/v1/adaptive-scaling/capabilities", auth:"public", purpose:"Read platform/vendor capability matrix." },
      { method:"POST", path:"/api/v1/adaptive-scaling/plan", auth:"public", purpose:"Validate dimensions and produce a device-local execution plan." }
    ],
    execution_model: "The Worker calculates and validates plans. Display changes execute on the enrolled/local device, never on the Cloudflare Worker.",
    mobile_scope: "Android and iOS support application/window-local layout scaling. A normal third-party app cannot force a device-wide display scaling policy."
  };
}

export function adaptiveScalingCapabilities() {
  return {
    service: "FLASH ADAPTIVE SCALING CAPABILITIES",
    api_version: "1.0.0",
    modes: ["stretched","by_gpu","no_aspect_ratio","aspect_ratio"],
    platforms: {
      windows: {
        scope: "global-display",
        os_adapter: "Detected NVIDIA NVAPI, AMD ADLX or Intel IGCL local bridge",
        vendors: {
          nvidia: { api:"NVIDIA NVAPI", status:"native-windows-bridge-source-included" },
          amd: { api:"AMD ADLX", status:"native-windows-bridge-source-included" },
          intel: { api:"Intel IGCL", status:"native-windows-bridge-source-included" }
        }
      },
      linux: {
        x11: { api:"XRandR", status:"available-in-local-agent", modes:["stretched","no_aspect_ratio","aspect_ratio"] },
        nvidia_x11: { api:"nvidia-settings NV-CONTROL GPUScaling", status:"available-when-driver-and-X11-provider-exist" },
        wayland: { api:"Compositor-specific protocol", status:"compositor-adapter-required" },
        amd: { api:"XRandR DRM/KMS scaling mode property", status:"available-when-driver-exposes-property" },
        intel: { api:"XRandR DRM/KMS scaling mode; legacy PANEL_FITTING on LVDS", status:"connector-and-driver-dependent" }
      },
      android: {
        scope: "application-window",
        api: "WindowManager.LayoutParams.preferredDisplayModeId + app content transforms",
        status: "application-local",
        global_display_scaling: false
      },
      ios: {
        scope: "application-view",
        api: "UIKit/SwiftUI view geometry and transforms",
        status: "application-local",
        global_display_scaling: false
      },
      macos: {
        scope: "global-display",
        api: "CoreGraphics display modes",
        status: "display-mode-adapter-not-included"
      }
    },
    safety: {
      remote_driver_control: false,
      apply_requires_local_agent: true,
      no_silent_gpu_fallback: true,
      user_confirmation_required_for_display_mode_change: true
    }
  };
}

export function createAdaptiveScalingPlan(input) {
  if (!input || typeof input !== "object" || Array.isArray(input)) throw new TypeError("JSON object body required.");
  const platform = boundedText(input.platform,"",16).toLowerCase();
  const vendor = boundedText(input.gpu_vendor,"unknown",16).toLowerCase();
  const session = boundedText(input.session,"unknown",16).toLowerCase();
  const scalingLevel = boundedText(input.scaling_level,"",32).toLowerCase();
  if (!PLATFORMS.has(platform)) throw new TypeError("platform must be one of: " + Array.from(PLATFORMS).join(", "));
  if (!VENDORS.has(vendor)) throw new TypeError("gpu_vendor must be one of: " + Array.from(VENDORS).join(", "));
  if (!LEVELS.has(scalingLevel)) throw new TypeError("scaling_level must be one of: " + Array.from(LEVELS).join(", "));
  const source = { width:dimension(input.source_width,"source_width"), height:dimension(input.source_height,"source_height") };
  const target = { width:dimension(input.target_width,"target_width"), height:dimension(input.target_height,"target_height") };
  const displayId = boundedText(input.display_id,"default",128);
  const gpuMode = boundedText(input.gpu_scaling_mode,"aspect_ratio",24).toLowerCase();
  if (scalingLevel === "by_gpu" && !["stretched","no_aspect_ratio","aspect_ratio"].includes(gpuMode)) {
    throw new TypeError("gpu_scaling_mode must be stretched, no_aspect_ratio or aspect_ratio.");
  }

  const effectiveMode = scalingLevel === "by_gpu" ? gpuMode : scalingLevel;
  const preserveAspect = effectiveMode === "aspect_ratio";
  let scaleX, scaleY, offsetX=0, offsetY=0;
  if (preserveAspect) {
    const factor = Math.min(target.width/source.width, target.height/source.height);
    scaleX = factor;
    scaleY = factor;
    offsetX = (target.width-source.width*factor)/2;
    offsetY = (target.height-source.height*factor)/2;
  } else {
    scaleX = target.width/source.width;
    scaleY = target.height/source.height;
  }

  const provider = displayProvider(platform,vendor,session,scalingLevel);
  const mobile = platform === "android" || platform === "ios";
  const unavailableProvider = [
    "unsupported-platform", "unsupported-session", "compositor-adapter-required", "native-agent-required",
    "native-bridge-required", "native-provider-required", "os-adapter-required"
  ].includes(provider.status);
  const byGpuUnavailable = scalingLevel === "by_gpu" && unavailableProvider;
  return {
    service: "FLASH ADAPTIVE SCALING PLAN",
    api_version: "1.0.0",
    accepted: true,
    scaling_level: scalingLevel,
    effective_mode: effectiveMode,
    source,
    target,
    display_id: displayId,
    gpu_vendor: vendor,
    platform,
    session,
    transform: {
      scale_x: Number(scaleX.toFixed(8)),
      scale_y: Number(scaleY.toFixed(8)),
      offset_x: Number(offsetX.toFixed(3)),
      offset_y: Number(offsetY.toFixed(3)),
      preserve_aspect_ratio: preserveAspect,
      fills_target: !preserveAspect
    },
    provider,
    execution: {
      scope: mobile ? (platform === "android" ? "application-window" : "application-view") : "local-device-display",
      requires_local_agent: true,
      requires_user_confirmation: true,
      driver_operation: !mobile && (scalingLevel === "by_gpu" || platform === "windows"),
      gpu_compositing: scalingLevel === "by_gpu" && mobile,
      executable_by_worker: false,
      ready: !unavailableProvider && !byGpuUnavailable
    },
    limitations: mobile ? [
      "On phones, by_gpu means app-content GPU/compositor transforms, not the physical display engine.",
      "This plan does not change the phone-wide display scaling setting.",
      "Android display-mode preferences are per-window and may be ignored by the system.",
      "iOS does not expose a public API for changing device-wide Display Zoom or native panel scaling."
    ] : byGpuUnavailable ? [
      "No generic GPU provider is available for this platform/vendor/session combination.",
      "The agent must fail without changing the display; it must not silently substitute software scaling."
    ] : [
      "Provider availability must be checked on the target device before applying.",
      "GPU scaling behavior depends on GPU model, driver version, active connector, and monitor capabilities."
    ]
  };
}
