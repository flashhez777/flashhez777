# FLASH Screen Scaling
Standalone display detection and scaling-profile helper.

Modes: aspect (uniform ratio fit), stretched (independent X/Y), gpu (vendor-driver scaling; not generically controllable), none (1:1).

Supported: Linux X11 detection and apply transforms using xrandr; Linux GPU detection via lspci. Windows GPU name detection via PowerShell/CIM only. Wayland apply is compositor-specific; Windows display scaling apply, macOS, GPU vendor scaling, GUI, and hotplug profiles are not implemented yet.

## Use
```bash
python3 flash_screen_scaling.py detect
python3 flash_screen_scaling.py list-profiles
python3 flash_screen_scaling.py save-profile gaming --mode aspect --source 1280x1024 --target 1920x1080
python3 flash_screen_scaling.py apply --output HDMI-1 --mode aspect --source 1280x1024 --target 1920x1080
python3 flash_screen_scaling.py apply --output HDMI-1 --mode stretched --source 1280x1024 --target 1920x1080
python3 flash_screen_scaling.py apply --output HDMI-1 --mode none --source 1920x1080
```
For aspect/stretch, the target argument is the desired display/framebuffer size used to calculate transforms. Applying changes immediately modifies the selected X11 output. Reset with `xrandr --output HDMI-1 --scale 1x1` (replace the output name). Profile JSON is stored at `~/.config/flash-screen-scaling/profiles.json`.

Generic GPU scaling APIs are not exposed; the helper explicitly reports unsupported rather than claiming driver-level control.
