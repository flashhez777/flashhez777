# FLASH Adaptive Scaling

FLASH Adaptive Scaling is a control-plane API plus a device-local agent. The API
validates requests and calculates transforms; it does **not** remotely change a
monitor, GPU driver, Android system setting or iPhone Display Zoom.

## Scaling levels

| Level | Behavior |
|---|---|
| `stretched` | Non-uniform scale to fill the target rectangle. |
| `by_gpu` | Use a vendor GPU display scaler; requires the matching local provider. |
| `no_aspect_ratio` | Disable aspect-ratio preservation; non-uniform full-panel stretch. |
| `aspect_ratio` | Uniform fit with centered letterbox/pillarbox offsets. |

For `by_gpu`, `gpu_scaling_mode` may be `stretched`, `no_aspect_ratio`, or
`aspect_ratio`; the default is `aspect_ratio`.

## FLASH API

- `GET /api/v1/adaptive-scaling/manifest`
- `GET /api/v1/adaptive-scaling/capabilities`
- `POST /api/v1/adaptive-scaling/plan`

Example:

```bash
curl -fsS https://YOUR-WORKER.workers.dev/api/v1/adaptive-scaling/plan \
  -H 'Content-Type: application/json' \
  --data '{"platform":"windows","gpu_vendor":"nvidia","scaling_level":"by_gpu","gpu_scaling_mode":"aspect_ratio","source_width":1280,"source_height":1024,"target_width":1920,"target_height":1080}'
```

The plan endpoint is stateless and public. It does not apply the returned plan.

## Desktop agent

Requirements: Python 3.10+. Linux X11 scaling requires `xrandr`; NVIDIA X11
GPU scaling requires the NVIDIA driver and `nvidia-settings`.

```bash
python3 adaptive_scaling.py detect
python3 adaptive_scaling.py plan --scaling-level aspect_ratio --source 1280x1024 --target 1920x1080
python3 adaptive_scaling.py apply --scaling-level stretched --source 1280x1024 --target 1920x1080 --display HDMI-1
python3 adaptive_scaling.py apply --scaling-level by_gpu --gpu-vendor nvidia --gpu-scaling-mode stretched --source 1280x1024 --target 1920x1080 --nvidia-dpy 0
python3 adaptive_scaling.py reset
```

The agent prompts before changing display state; `--yes` opts into unattended
application. It stores a local rollback snapshot before changing the output. Use
`reset` to restore the saved NVIDIA GPUScaling value or reset the XRandR output
to its previously active mode and position with a 1:1 transform.

### Provider matrix

| OS / GPU | Provider |
|---|---|
| Linux + NVIDIA + X11 | NVIDIA NV-CONTROL `GPUScaling` through `nvidia-settings`; saves and verifies driver state. |
| Linux + AMD + X11 | DRM/KMS connector `scaling mode` through XRandR, when the active AMDGPU driver exposes it. |
| Linux + Intel + X11 | DRM/KMS connector `scaling mode` through XRandR; legacy `PANEL_FITTING` fallback only on internal LVDS outputs. |
| Linux + Wayland | Requires compositor-specific API; this agent refuses XRandR under Wayland. |
| Windows + NVIDIA | Native NVAPI bridge using display-path scaling enums and read-back verification. |
| Windows + AMD | Native ADLX bridge using `IADLXDisplayScalingMode`. |
| Windows + Intel | Native IGCL bridge using `ctlSetCurrentScaling` and capability checks. |

The Windows bridge sources and CMake recipes are committed under
`screen-scaling/native/`. Build them against the matching official vendor SDKs
and install `flash-nvidia-scaling.exe`, `flash-amd-scaling.exe`, and
`flash-intel-scaling.exe` on PATH. The repository does not redistribute
proprietary SDKs or driver DLLs. Unsupported connectors or driver capabilities
fail closed rather than silently switching to software scaling.

## Phones

The Android companion is a reusable `AdaptiveScalingLayout` and example Activity.
It applies transforms to app content and can request a supported display mode for
the current app window. Android's `preferredDisplayModeId` is a window preference
and may be ignored by the system.

The iOS companion is a SwiftUI `ViewModifier` for app-view layout scaling.
On phones, `by_gpu` selects GPU/compositor-backed app-content transforms; it does
not switch the physical panel's driver scaling policy. Neither mobile companion
changes device-wide scaling settings. Mobile operating systems restrict global
display configuration to the OS, OEM, or privileged system components.

## Semantics and safety

- GPU mode never silently falls back to XRandR/software scaling.
- Display modes and external monitors vary by driver, display and connector.
- Plans validate integer dimensions in the 1–16384 pixel range.
- The API cannot inspect private device data; the local agent reports only the
  capability data explicitly passed to it.
- A monitor can blank during a driver modeset. Confirm settings locally and keep
  a recovery path available.
