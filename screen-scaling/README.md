# FLASH Screen Scaling — Standalone X11 Helper

This directory contains two related tools:

- **Standalone helper:** flash_screen_scaling.py applies basic XRandR transforms on Linux X11.
- **Adaptive Scaling agent:** adaptive_scaling.py adds vendor GPU-provider integrations, native Windows bridges, API planning, rollback state, and Android/iOS app-scoped components.

Use the [Adaptive Scaling implementation guide](./README_ADAPTIVE.md) for GPU-driver scaling and cross-platform provider details. The standalone helper is intentionally smaller and does not claim to control vendor GPU scaling.

## Standalone helper capability

| Platform | Detection | Apply transform |
|---|---:|---:|
| Linux X11 | Yes | Yes, through XRandR |
| Linux Wayland | Limited environment detection | No; use a compositor-specific implementation |
| Windows | GPU name detection only | No |
| macOS | No | No |
| Android / iOS | No | No |

Supported standalone modes:

| Mode | Behavior |
|---|---|
| aspect | Uniform scale factors; preserves aspect ratio. |
| stretched | Independent X/Y factors to fill the target rectangle. |
| none | 1:1 transform. |
| gpu | Deliberately rejected by this helper; use the Adaptive Scaling agent and a supported vendor provider. |

## Commands

Run from screen-scaling/:

    python3 flash_screen_scaling.py detect
    python3 flash_screen_scaling.py list-profiles
    python3 flash_screen_scaling.py save-profile gaming --mode aspect --source 1280x1024 --target 1920x1080
    python3 flash_screen_scaling.py apply --output HDMI-1 --mode aspect --source 1280x1024 --target 1920x1080
    python3 flash_screen_scaling.py apply --output HDMI-1 --mode stretched --source 1280x1024 --target 1920x1080
    python3 flash_screen_scaling.py apply --output HDMI-1 --mode none --source 1920x1080

For aspect/stretch modes, the target argument is the desired display/framebuffer size used to calculate transforms. Applying a change immediately affects the selected X11 output. Replace HDMI-1 with an output reported by xrandr --query.

Profile JSON is stored under ~/.config/flash-screen-scaling/profiles.json.

## Reset and limitations

The helper reports unsupported operations instead of silently substituting software scaling for a vendor GPU mode. It is an XRandR transform tool, not a universal display driver interface.

For provider-aware operation, capability checks, saved rollback state and native GPU APIs, use [FLASH Adaptive Scaling](./README_ADAPTIVE.md).