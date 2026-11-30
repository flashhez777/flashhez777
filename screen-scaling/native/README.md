# Native Windows GPU scaling providers

This directory contains owner-buildable bridge sources. It does not redistribute
vendor SDK headers, driver DLLs, libraries, or prebuilt binaries.

## NVIDIA NVAPI

Build from a Windows Developer Command Prompt with the extracted NVIDIA NVAPI SDK:

```powershell
cmake -S .\nvidia -B .\nvidia\build -DNVAPI_SDK_ROOT=C:\SDK\nvapi
cmake --build .\nvidia\build --config Release
```

Install `flash-nvidia-scaling.exe` on PATH. The adapter uses
`NvAPI_DISP_GetDisplayConfig` and `NvAPI_DISP_SetDisplayConfig`, retains the
existing topology, modifies the selected target's scaling enum, then reads the
mode back and verifies it. NVIDIA documents that SetDisplayConfig reapplies the
global display configuration, so this operation can re-mode-set multiple
outputs even though only one target's scaling field is changed. The agent
therefore requires local confirmation and records the previous mode for reset.

## AMD ADLX

Build from a Windows Developer Command Prompt with the official AMD ADLX SDK
extracted locally:

```powershell
cmake -S .\amd -B .\amd\build -DADLX_SDK_ROOT=C:\SDK\ADLX
cmake --build .\amd\build --config Release
```

Install `flash-amd-scaling.exe` where `adaptive_scaling.py` can find it on PATH.
The bridge enumerates displays, verifies that ADLX exposes display scaling,
reads the current mode, applies the requested mode, reads back and verifies it.
Aspect ratio uses `PRESERVE_ASPECT_RATIO`; stretched/no-aspect-ratio use
`FULL_PANEL`. Centered is exposed for rollback/testing.

## Intel IGCL

Clone/extract Intel's official `drivers.gpu.control-library` source tree on
Windows and build:

```powershell
cmake -S .\intel -B .\intel\build -DIGCL_SDK_ROOT=C:\SDK\drivers.gpu.control-library
cmake --build .\intel\build --config Release
```

Install `flash-intel-scaling.exe` on PATH. The bridge enumerates adapters and
display outputs, queries supported scaling flags, reads the prior mode, checks
capability, applies the mode, and verifies the returned state. It sets
`HardwareModeSet=false` to request the less disruptive virtual modeset. Intel's
driver may still perform a hardware modeset in some cases.

## Command contract

The NVIDIA NVAPI bridge is also included. It queries the current global display paths, updates only the selected target's scaling enum, re-applies the preserved topology, and verifies the returned mode. This can re-apply the full global display configuration, so the local agent requires explicit confirmation. The bridge uses the official NVAPI SDK import library; the driver supplies the runtime DLL.\n\nThe bridges accept:

```text
--operation apply|restore --display-index N --mode aspect_ratio|stretched|no_aspect_ratio|centered
```

They return one JSON object on stdout on success and a nonzero exit code plus a
diagnostic on stderr on failure. Intel additionally accepts `--enabled true|false`
so its previous enable/disable state can be restored. The local agent saves the
returned `previous_mode` (and Intel's `previous_enabled`) before applying, then
calls the bridge with `--operation restore` to roll back.

The ADLX and IGCL runtime implementations are provided by the corresponding
GPU driver packages. These source projects are build recipes, not claims that a
vendor bridge binary has already been compiled or hardware-validated.
