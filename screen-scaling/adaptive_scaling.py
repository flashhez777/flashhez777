#!/usr/bin/env python3
"""FLASH Adaptive Scaling local agent.

The Worker creates deterministic plans; this process applies them on the local
machine. GPU-provider requests never silently fall back to another scaler.
"""
from __future__ import annotations
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from urllib.parse import urlsplit, urlunsplit
from pathlib import Path

LEVELS = ("stretched", "by_gpu", "no_aspect_ratio", "aspect_ratio")
VENDORS = ("nvidia", "amd", "intel", "apple", "qualcomm", "mediatek", "samsung", "unknown")
DEFAULT_PLATFORM = {"Windows":"windows", "Linux":"linux", "Darwin":"macos"}.get(platform.system(), "linux")

def run(command, *, input_text=None, check=True, timeout=20):
    result = subprocess.run(command, input=input_text, text=True, capture_output=True, check=False, timeout=timeout)
    if check and result.returncode:
        raise RuntimeError((result.stderr or result.stdout or f"Command failed: {command[0]}").strip()[:1000])
    return result

def state_dir():
    if os.name == "nt":
        root = Path(os.environ.get("APPDATA", str(Path.home())))
        return root / "FLASH" / "AdaptiveScaling"
    if platform.system() == "Darwin":
        return Path.home() / "Library" / "Application Support" / "FLASH" / "AdaptiveScaling"
    return Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "flash-adaptive-scaling"

def profile_path():
    return state_dir() / "profiles.json"

def detect_linux_gpus():
    found = []
    drm = Path("/sys/class/drm")
    if drm.exists():
        for card in sorted((p for p in drm.glob("card[0-9]*") if p.name[4:].isdigit())):
            vendor_file = card / "device" / "vendor"
            device_file = card / "device" / "device"
            if not vendor_file.exists():
                continue
            vendor_id = vendor_file.read_text(encoding="ascii").strip().lower()
            device_id = device_file.read_text(encoding="ascii").strip().lower() if device_file.exists() else None
            vendor = {"0x10de":"nvidia", "0x1002":"amd", "0x8086":"intel"}.get(vendor_id, "unknown")
            found.append({"name":card.name,"vendor":vendor,"vendor_id":vendor_id,"device_id":device_id})
    if not found and shutil.which("lspci"):
        output = run(["lspci", "-nn"], check=False).stdout
        for line in output.splitlines():
            low = line.lower()
            if any(word in low for word in ("vga", "3d controller", "display controller")):
                vendor = "nvidia" if "10de:" in low else "amd" if "1002:" in low else "intel" if "8086:" in low else "unknown"
                found.append({"name":line.strip(),"vendor":vendor})
    return found

def detect_windows_gpus():
    if not shutil.which("powershell"):
        return []
    command = "Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion,PNPDeviceID | ConvertTo-Json -Compress"
    result = run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command], check=False)
    if result.returncode or not result.stdout.strip():
        return []
    try:
        values = json.loads(result.stdout)
    except json.JSONDecodeError:
        return []
    if isinstance(values, dict):
        values = [values]
    found = []
    for item in values if isinstance(values, list) else []:
        pnp = str(item.get("PNPDeviceID") or "").upper()
        vendor = "nvidia" if "VEN_10DE" in pnp else "amd" if "VEN_1002" in pnp else "intel" if "VEN_8086" in pnp else "unknown"
        found.append({"name":item.get("Name"),"driver_version":item.get("DriverVersion"),"vendor":vendor,"pnp_device_id":pnp})
    return found

def detect_xrandr_outputs():
    if not shutil.which("xrandr") or os.environ.get("WAYLAND_DISPLAY"):
        return []
    result = run(["xrandr", "--query"], check=False)
    if result.returncode:
        return []
    outputs = []
    for line in result.stdout.splitlines():
        pieces = line.split()
        if len(pieces) >= 2 and pieces[1] == "connected":
            current = next((token for token in pieces[2:] if "+" in token and "x" in token), None)
            resolution = current.split("+", 1)[0] if current else None
            outputs.append({"name":pieces[0],"current":resolution})
    return outputs

def detect():
    os_name = platform.system().lower()
    if os_name == "windows":
        gpus = detect_windows_gpus()
        session = "windows"
    elif os_name == "linux":
        gpus = detect_linux_gpus()
        session = "wayland" if os.environ.get("WAYLAND_DISPLAY") else "x11" if os.environ.get("DISPLAY") else "headless"
    elif os_name == "darwin":
        gpus = []
        session = "macos"
    else:
        gpus = []
        session = "unknown"
    vendors = list(dict.fromkeys(item["vendor"] for item in gpus if item.get("vendor") != "unknown"))
    vendor = vendors[0] if len(vendors) == 1 else "unknown"
    capabilities = {
        "xrandr_transform": os_name == "linux" and session == "x11" and bool(shutil.which("xrandr")),
        "nvidia_settings_gpu_scaling": os_name == "linux" and session == "x11" and vendor == "nvidia" and bool(shutil.which("nvidia-settings")),
        "amd_adlx_bridge": bool(shutil.which("flash-amd-scaling")),
        "intel_igcl_bridge": bool(shutil.which("flash-intel-scaling")),
        "nvidia_nvapi_bridge": os_name == "windows" and bool(shutil.which("flash-nvidia-scaling.exe")),
        "windows_display_config_bridge": os_name == "windows" and bool(shutil.which("flash-display-config.exe")),
        "wayland_compositor": os_name == "linux" and session == "wayland",
        "mobile_companion": os_name in ("android", "ios")
    }
    return {"os":os_name,"session":session,"gpu_vendor":vendor,"gpus":gpus,
            "outputs":detect_xrandr_outputs(),"capabilities":capabilities}

def calculate_plan(data):
    platform_name = str(data["platform"]).lower()
    vendor = str(data.get("gpu_vendor", "unknown")).lower()
    level = str(data["scaling_level"]).lower()
    if platform_name not in ("windows","linux","android","ios","macos"):
        raise ValueError("Unsupported platform.")
    if vendor not in VENDORS:
        raise ValueError("Unsupported GPU vendor.")
    if level not in LEVELS:
        raise ValueError("scaling_level must be one of " + ", ".join(LEVELS))
    sw, sh = int(data["source_width"]), int(data["source_height"])
    tw, th = int(data["target_width"]), int(data["target_height"])
    if any(n < 1 or n > 16384 for n in (sw, sh, tw, th)):
        raise ValueError("All dimensions must be between 1 and 16384.")
    mode = str(data.get("gpu_scaling_mode", "aspect_ratio")).lower() if level == "by_gpu" else level
    if mode not in ("stretched","no_aspect_ratio","aspect_ratio"):
        raise ValueError("gpu_scaling_mode must be stretched, no_aspect_ratio or aspect_ratio.")
    preserve = mode == "aspect_ratio"
    if preserve:
        sx = sy = min(tw/sw, th/sh)
        ox, oy = (tw-sw*sx)/2, (th-sh*sy)/2
    else:
        sx, sy, ox, oy = tw/sw, th/sh, 0.0, 0.0
    return {"platform":platform_name,"gpu_vendor":vendor,"scaling_level":level,
            "effective_mode":mode,"source":{"width":sw,"height":sh},"target":{"width":tw,"height":th},
            "display_id":str(data.get("display_id") or "default"),
            "transform":{"scale_x":round(sx,8),"scale_y":round(sy,8),"offset_x":round(ox,3),"offset_y":round(oy,3),"preserve_aspect_ratio":preserve}}

def _url_origin(value):
    try:
        parsed = urlsplit(value)
        hostname = (parsed.hostname or "").lower()
        port = parsed.port
    except (TypeError, ValueError) as error:
        raise ValueError(f"Invalid FLASH API URL: {error}") from error

    scheme = parsed.scheme.lower()
    local_hosts = {"localhost", "127.0.0.1", "::1"}
    is_local_http = scheme == "http" and hostname in local_hosts
    if scheme != "https" and not is_local_http:
        raise ValueError("FLASH API must use HTTPS. HTTP is allowed only for localhost development.")
    if not hostname or parsed.username or parsed.password:
        raise ValueError("FLASH API URL must have a hostname and must not contain credentials.")
    default_port = 80 if scheme == "http" else 443
    return scheme, hostname, port or default_port


def _validated_api_origin(base_url):
    if not isinstance(base_url, str) or not base_url.strip() or len(base_url) > 2048:
        raise ValueError("FLASH API URL must be a non-empty URL shorter than 2048 characters.")
    parsed = urlsplit(base_url.strip())
    origin = _url_origin(base_url.strip())
    if parsed.query or parsed.fragment or parsed.path not in ("", "/"):
        raise ValueError("FLASH API URL must be an origin only, without a path, query, or fragment.")
    return origin


class _SameOriginRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Do not forward a caller-supplied bearer token to another origin."""

    def __init__(self, allowed_origin):
        super().__init__()
        self.allowed_origin = allowed_origin

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        try:
            target_origin = _url_origin(newurl)
        except ValueError:
            raise urllib.error.HTTPError(
                newurl, code, "Refusing redirect to an insecure or invalid origin.", headers, fp
            ) from None
        if target_origin != self.allowed_origin:
            raise urllib.error.HTTPError(
                newurl, code, "Refusing cross-origin redirect for an authenticated request.", headers, fp
            )
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def api_plan(base_url, payload, token=None):
    origin = _validated_api_origin(base_url)
    scheme, hostname, port = origin
    netloc = hostname if port == (80 if scheme == "http" else 443) else f"{hostname}:{port}"
    if ":" in hostname and not hostname.startswith("["):
        netloc = f"[{hostname}]" if port == (80 if scheme == "http" else 443) else f"[{hostname}]:{port}"
    url = urlunsplit((scheme, netloc, "/api/v1/adaptive-scaling/plan", "", ""))
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "FLASH-Adaptive-Scaling/1.0",
    }
    if token:
        if not isinstance(token, str) or len(token) > 8192 or any(ord(char) < 32 for char in token):
            raise ValueError("FLASH API bearer token contains invalid characters or is too long.")
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    opener = urllib.request.build_opener(_SameOriginRedirectHandler(origin))
    try:
        with opener.open(req, timeout=20) as response:
            result = json.loads(response.read(1024 * 1024 + 1).decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read(2048).decode("utf-8", "replace")
        raise RuntimeError(f"FLASH API returned HTTP {error.code}: {body}") from error
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise RuntimeError(f"FLASH API request failed: {error}") from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RuntimeError(f"FLASH API returned invalid JSON: {error}") from error
    if not isinstance(result, dict):
        raise RuntimeError("FLASH API returned an unexpected response type.")
    if result.get("accepted") is not True:
        raise RuntimeError(str(result.get("error") or "FLASH API rejected scaling plan"))
    return result

def save_profile(name, payload):
    if not name or len(name) > 80:
        raise ValueError("Profile name must be 1–80 characters.")
    path = profile_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        current = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        current = {"schema_version":1,"profiles":{}}
    current.setdefault("profiles", {})[name] = payload
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(current, indent=2), encoding="utf-8")
    os.replace(temporary, path)

def list_profiles():
    try:
        return json.loads(profile_path().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"schema_version":1,"profiles":{}}

def nvidia_gpu_scaling(plan, dpy_index):
    if not shutil.which("nvidia-settings"):
        raise RuntimeError("nvidia-settings is not installed; refusing GPU-scaling fallback.")
    mode = plan["effective_mode"]
    method = 1 if mode in ("stretched","no_aspect_ratio") else 3
    target = 2  # FLATPANEL_NATIVE target
    packed = (target << 16) | method
    selector = f"[dpy:{int(dpy_index)}]/GPUScaling"
    query = run(["nvidia-settings", "--query", selector, "--terse"], check=False)
    if query.returncode:
        raise RuntimeError("NVIDIA GPUScaling attribute is unavailable for this display: " + (query.stderr or query.stdout).strip())
    values = re.findall(r"-?\d+", query.stdout or "")
    old_value = int(values[-1]) if values else None
    if old_value is None:
        raise RuntimeError("NVIDIA did not return a readable previous GPUScaling value; refusing an un-restorable display change.")
    backup = {"provider":"nvidia-settings","target":selector,"previous_value":old_value}
    state_dir().mkdir(parents=True, exist_ok=True)
    (state_dir()/"last-display-backup.json").write_text(json.dumps(backup, indent=2), encoding="utf-8")
    result = run(["nvidia-settings","--assign",f"{selector}={packed}"],check=False)
    if result.returncode:
        raise RuntimeError("NVIDIA driver rejected GPUScaling request: " + (result.stderr or result.stdout).strip())
    verify = run(["nvidia-settings","--query",selector,"--terse"],check=False)
    values = re.findall(r"-?\d+", verify.stdout or "")
    verified = int(values[-1]) if values else None
    if verify.returncode or verified != packed:
        run(["nvidia-settings","--assign",f"{selector}={old_value}"],check=False)
        raise RuntimeError("NVIDIA GPUScaling read-back did not match the requested value; previous value was restored.")
    return {"provider":"nvidia-settings","selector":selector,"packed_value":packed,"previous_value":old_value,"verified":True}

def apply_xrandr(plan, output):
    if os.environ.get("WAYLAND_DISPLAY"):
        raise RuntimeError("Wayland detected. Use a compositor-specific adapter; xrandr must not be used under Wayland.")
    if not shutil.which("xrandr"):
        raise RuntimeError("xrandr is required for Linux X11.")
    mode = plan["effective_mode"]
    if mode == "by_gpu":
        raise RuntimeError("GPU mode must use a vendor provider; refusing generic XRandR fallback.")
    transform = plan["transform"]
    sx, sy = transform["scale_x"], transform["scale_y"]
    ox, oy = round(transform["offset_x"]), round(transform["offset_y"])
    source = plan["source"]
    target = plan["target"]
    # Save the selected output's original mode and position before mutating it.
    snapshot = run(["xrandr","--query"],check=False).stdout
    output_line = next((line for line in snapshot.splitlines()
                        if line.startswith(output + " connected")), None)
    if output_line is None:
        raise RuntimeError(f"Display output {output!r} is not connected.")
    geometry = next((part for part in output_line.split()
                     if "x" in part and "+" in part and part[0].isdigit()), None)
    original_mode = geometry.split("+", 1)[0] if geometry else None
    original_position = None
    if geometry:
        pieces = geometry.split("+")
        if len(pieces) >= 3:
            original_position = pieces[1] + "x" + pieces[2]
    state_dir().mkdir(parents=True,exist_ok=True)
    (state_dir()/"last-display-backup.json").write_text(json.dumps({
        "provider":"xrandr","output":output,"original_mode":original_mode,
        "original_position":original_position,"query":snapshot
    },indent=2),encoding="utf-8")
    command = ["xrandr","--output",output,"--mode",f"{source['width']}x{source['height']}",
               "--scale",f"{sx:.6f}x{sy:.6f}","--pos",f"{ox}x{oy}",
               "--fb",f"{target['width']}x{target['height']}"]
    run(command)
    return {"provider":"xrandr","command":command,"note":"X11 output transform applied; this is not a vendor-driver GPUScaling toggle."}

def _write_private_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    try:
        os.chmod(temporary, 0o600)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise
    os.replace(temporary, path)


def apply_vendor_bridge(vendor, plan, display_index=0, operation="apply", mode=None, enabled=None):
    if vendor not in ("nvidia", "amd", "intel"):
        raise ValueError(f"Unsupported native GPU vendor: {vendor!r}")
    if operation not in ("apply", "restore"):
        raise ValueError("Native GPU operation must be apply or restore.")
    if type(display_index) is not int or display_index < 0:
        raise ValueError("Native GPU display index must be a non-negative integer.")
    if enabled is not None and (vendor != "intel" or type(enabled) is not bool):
        raise ValueError("The enabled flag is supported only by the Intel IGCL provider and must be boolean.")

    executables = {
        "nvidia": "flash-nvidia-scaling.exe" if os.name == "nt" else "flash-nvidia-scaling",
        "amd": "flash-amd-scaling.exe" if os.name == "nt" else "flash-amd-scaling",
        "intel": "flash-intel-scaling.exe" if os.name == "nt" else "flash-intel-scaling",
    }
    executable = shutil.which(executables[vendor])
    if not executable:
        raise RuntimeError(f"{vendor} native provider bridge is not installed. No display changes were made.")

    requested_mode = mode or plan.get("effective_mode")
    if not isinstance(requested_mode, str) or not requested_mode:
        raise ValueError("A native GPU scaling mode is required.")

    command = [
        executable,
        "--operation", operation,
        "--display-index", str(display_index),
        "--mode", requested_mode,
    ]
    if enabled is not None:
        command.extend(["--enabled", "true" if enabled else "false"])

    result = run(command, check=False, timeout=30)
    if result.returncode:
        detail = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(f"{vendor} provider failed: {detail[:1000]}")
    try:
        response = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(f"{vendor} provider returned invalid JSON.") from None
    if not isinstance(response, dict):
        raise RuntimeError(f"{vendor} provider returned an unexpected response type.")
    if response.get("success") is not True:
        raise RuntimeError(str(response.get("error") or f"{vendor} provider did not confirm the change."))
    if response.get("applied_mode") != requested_mode:
        raise RuntimeError(
            f"{vendor} provider reported mode {response.get('applied_mode')!r}; "
            f"requested {requested_mode!r}."
        )
    if vendor == "intel" and enabled is not None and response.get("applied_enabled") is not enabled:
        raise RuntimeError(
            f"Intel provider reported enabled={response.get('applied_enabled')!r}; "
            f"requested enabled={enabled!r}."
        )

    if operation == "apply":
        previous_mode = response.get("previous_mode")
        if not isinstance(previous_mode, str) or not previous_mode or previous_mode == "unknown":
            raise RuntimeError(
                f"{vendor} provider did not return a readable previous mode; "
                "the provider must capture rollback state before applying changes."
            )
        backup = {
            "provider": vendor + ("-adlx" if vendor == "amd" else "-igcl" if vendor == "intel" else "-nvapi"),
            "display_index": display_index,
            "previous_mode": previous_mode,
            "applied_mode": response["applied_mode"],
        }
        if vendor == "intel":
            previous_enabled = response.get("previous_enabled")
            if type(previous_enabled) is not bool:
                raise RuntimeError(
                    "Intel provider did not return the previous enable state; "
                    "rollback state is incomplete."
                )
            backup["previous_enabled"] = previous_enabled
            backup["applied_enabled"] = response.get("applied_enabled")
        _write_private_json(state_dir() / "last-display-backup.json", backup)

    return response

def kms_scaling_mode(level):
    modes = {'aspect_ratio': 'Full aspect', 'stretched': 'Full', 'no_aspect_ratio': 'Full'}
    if level not in modes:
        raise ValueError('Unsupported KMS scaling mode: ' + str(level))
    return modes[level]

def output_property_section(output, text):
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith(output + ' connected')), None)
    if start is None:
        raise RuntimeError(f'Display output {output!r} is not connected.')
    end = len(lines)
    for i in range(start + 1, len(lines)):
        parts = lines[i].split()
        if len(parts) >= 2 and parts[1] in ('connected', 'disconnected') and not lines[i].startswith(' '):
            end = i
            break
    return lines[start:end]

def read_kms_scaling_property(output, vendor):
    result = run(['xrandr', '--output', output, '--prop'], check=False)
    if result.returncode:
        raise RuntimeError('Unable to query XRandR display properties: ' + (result.stderr or result.stdout).strip())
    section = output_property_section(output, result.stdout)
    for line in section:
        if line.strip().lower().startswith('scaling mode:'):
            return 'scaling mode', line.split(':', 1)[1].strip()
    if vendor == 'intel' and output.upper() in ('LVDS1', 'LVDS-1'):
        for line in section:
            if line.strip().upper().startswith('PANEL_FITTING:'):
                return 'PANEL_FITTING', line.split(':', 1)[1].strip()
    raise RuntimeError(f'{vendor} GPU scaling is not exposed for {output}; the driver/connector must expose the DRM scaling mode property.')

def set_kms_scaling_property(output, property_name, value):
    result = run(['xrandr', '--output', output, '--set', property_name, value], check=False)
    if result.returncode:
        raise RuntimeError('XRandR rejected GPU scaling property: ' + (result.stderr or result.stdout).strip())

def apply_linux_kms_scaling(output, vendor, level):
    if os.environ.get('WAYLAND_DISPLAY'):
        raise RuntimeError('Wayland detected. Use the active compositor; XRandR KMS control is X11-only.')
    if not shutil.which('xrandr'):
        raise RuntimeError('xrandr is required for Linux X11 GPU scaling.')
    property_name, previous_value = read_kms_scaling_property(output, vendor)
    value = kms_scaling_mode(level)
    if property_name == 'PANEL_FITTING':
        value = 'full_aspect' if level == 'aspect_ratio' else 'full'
    state_dir().mkdir(parents=True, exist_ok=True)
    backup = {'provider': 'xrandr-kms', 'vendor': vendor, 'output': output, 'property': property_name, 'previous_value': previous_value, 'applied_value': value}
    (state_dir() / 'last-display-backup.json').write_text(json.dumps(backup, indent=2), encoding='utf-8')
    set_kms_scaling_property(output, property_name, value)
    _, actual = read_kms_scaling_property(output, vendor)
    norm = lambda item: item.strip().lower().replace('_', ' ')
    if norm(actual) != norm(value):
        try:
            set_kms_scaling_property(output, property_name, previous_value)
        finally:
            raise RuntimeError(f'GPU scaling verification failed: requested {value!r}, driver reports {actual!r}.')
    return {'provider': 'xrandr-kms', 'vendor': vendor, 'output': output, 'property': property_name, 'previous_value': previous_value, 'applied_value': actual}

def apply_plan(plan, output=None, nvidia_dpy=0, display_index=0):
    os_name = platform.system().lower()
    level = plan['scaling_level']
    vendor = plan['gpu_vendor']
    if os_name == 'Linux':
        if level == 'by_gpu':
            if vendor == 'nvidia':
                if plan.get('session','x11') == 'wayland' or os.environ.get('WAYLAND_DISPLAY'):
                    raise RuntimeError('NVIDIA NV-CONTROL scaling provider requires an X11 session in this agent.')
                return nvidia_gpu_scaling(plan,nvidia_dpy)
            if vendor in ('amd', 'intel'):
                return apply_linux_kms_scaling(output or plan.get('display_id',''), vendor, plan['effective_mode'])
            raise RuntimeError(f'No supported Linux GPU scaling provider exists for {vendor}.')
        return apply_xrandr(plan,output or plan.get('display_id',''))
    if os_name == 'Windows':
        if vendor not in ('nvidia', 'amd', 'intel'):
            raise RuntimeError(f'No Windows GPU scaling provider exists for {vendor}.')
        # All Windows scaling levels are routed through the selected GPU driver.
        # For by_gpu, effective_mode already includes the gpu_scaling_mode choice.
        return apply_vendor_bridge(vendor, plan, display_index=display_index)
    if os_name == 'darwin':
        raise RuntimeError('macOS display scaling is not implemented by this agent yet.')
    raise RuntimeError('Use the Android or iOS companion for application-scoped phone scaling.')
def reset_last():
    path = state_dir() / "last-display-backup.json"
    if not path.is_file():
        raise RuntimeError("No saved display backup exists.")
    try:
        backup = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Saved display backup is unreadable: {error}") from error
    if not isinstance(backup, dict):
        raise RuntimeError("Saved display backup must be a JSON object.")

    provider = backup.get("provider")
    if provider == "nvidia-settings":
        if type(backup.get("previous_value")) is not int or not backup.get("target"):
            raise RuntimeError("Previous NVIDIA setting is incomplete; refusing a guessed reset.")
        run(["nvidia-settings", "--assign", f"{backup['target']}={backup['previous_value']}"])
        verify = run(["nvidia-settings", "--query", backup["target"], "--terse"], check=False)
        values = re.findall(r"-?\d+", verify.stdout or "")
        if verify.returncode or not values or int(values[-1]) != backup["previous_value"]:
            raise RuntimeError("NVIDIA GPUScaling rollback could not be verified.")

    elif provider == "xrandr":
        output = backup.get("output")
        if not isinstance(output, str) or not output or any(ord(char) < 32 for char in output):
            raise RuntimeError("Saved XRandR output name is invalid.")
        command = ["xrandr", "--output", output]
        if backup.get("original_mode"):
            command += ["--mode", backup["original_mode"]]
        if backup.get("original_position"):
            command += ["--pos", backup["original_position"]]
        command += ["--scale", "1x1"]
        run(command)
        query = run(["xrandr", "--query"], check=False)
        if query.returncode:
            raise RuntimeError("XRandR reset command completed but the restored mode could not be read back.")
        section = output_property_section(output, query.stdout)
        geometry = next(
            (part for part in section[0].split() if "x" in part and "+" in part and part[0].isdigit()),
            None,
        )
        if backup.get("original_mode") and (not geometry or geometry.split("+", 1)[0] != backup["original_mode"]):
            raise RuntimeError("XRandR reset did not restore the original display mode.")
        if backup.get("original_position"):
            if not geometry:
                raise RuntimeError("XRandR reset position could not be verified.")
            pieces = geometry.split("+")
            restored_position = pieces[1] + "x" + pieces[2] if len(pieces) >= 3 else None
            if restored_position != backup["original_position"]:
                raise RuntimeError("XRandR reset did not restore the original display position.")

    elif provider == "xrandr-kms":
        output = backup.get("output")
        property_name = backup.get("property")
        previous_value = backup.get("previous_value")
        if not all(isinstance(value, str) and value for value in (output, property_name, previous_value)):
            raise RuntimeError("Saved KMS scaling rollback state is incomplete.")
        set_kms_scaling_property(output, property_name, previous_value)
        _, actual = read_kms_scaling_property(output, backup.get("vendor", "unknown"))
        normalize = lambda value: value.strip().lower().replace("_", " ")
        if normalize(actual) != normalize(previous_value):
            raise RuntimeError("KMS scaling reset did not restore the previous connector property.")

    elif provider in ("amd-adlx", "intel-igcl", "nvidia-nvapi"):
        vendor = {
            "amd-adlx": "amd",
            "intel-igcl": "intel",
            "nvidia-nvapi": "nvidia",
        }[provider]
        previous_mode = backup.get("previous_mode")
        display_index = backup.get("display_index")
        if not isinstance(previous_mode, str) or not previous_mode:
            raise RuntimeError("Native GPU rollback mode is missing.")
        if type(display_index) is not int or display_index < 0:
            raise RuntimeError("Native GPU rollback display index is invalid.")
        previous_enabled = backup.get("previous_enabled") if vendor == "intel" else None
        if vendor == "intel" and type(previous_enabled) is not bool:
            raise RuntimeError("Intel rollback state is missing the previous enable/disable flag.")
        rollback_plan = {
            "effective_mode": previous_mode,
            "scaling_level": "by_gpu",
            "gpu_vendor": vendor,
        }
        result = apply_vendor_bridge(
            vendor,
            rollback_plan,
            display_index=display_index,
            operation="restore",
            mode=previous_mode,
            enabled=previous_enabled,
        )
        if result.get("applied_mode") != previous_mode:
            raise RuntimeError("Native GPU provider did not verify the restored display mode.")
        if vendor == "intel" and result.get("applied_enabled") is not previous_enabled:
            raise RuntimeError("Intel provider did not verify the restored enable/disable state.")

    else:
        raise RuntimeError("Unknown or unsupported display backup provider.")

    path.unlink(missing_ok=True)
    return {
        "success": True,
        "provider": provider,
        "restored": True,
        "backup_removed": True,
    }

def main(argv=None):
    parser = argparse.ArgumentParser(description="FLASH Adaptive Scaling local agent")
    subs = parser.add_subparsers(dest="action",required=True)
    subs.add_parser("detect")
    plan = subs.add_parser("plan")
    for item in (plan,):
        item.add_argument("--platform",choices=("windows","linux","android","ios","macos"),default=DEFAULT_PLATFORM)
        item.add_argument("--gpu-vendor",choices=VENDORS)
        item.add_argument("--scaling-level",choices=LEVELS,required=True)
        item.add_argument("--source",required=True,help="WIDTHxHEIGHT")
        item.add_argument("--target",required=True,help="WIDTHxHEIGHT")
        item.add_argument("--gpu-scaling-mode",choices=("stretched","no_aspect_ratio","aspect_ratio"),default="aspect_ratio")
        item.add_argument("--display",default="default")
        item.add_argument("--api-url")
        item.add_argument("--api-token")
    apply = subs.add_parser("apply")
    apply.add_argument("--platform",choices=("windows","linux","android","ios","macos"),default=DEFAULT_PLATFORM)
    apply.add_argument("--gpu-vendor",choices=VENDORS)
    apply.add_argument("--scaling-level",choices=LEVELS,required=True)
    apply.add_argument("--source",required=True)
    apply.add_argument("--target",required=True)
    apply.add_argument("--gpu-scaling-mode",choices=("stretched","no_aspect_ratio","aspect_ratio"),default="aspect_ratio")
    apply.add_argument("--display",default="default")
    apply.add_argument("--nvidia-dpy",type=int,default=0)
    apply.add_argument("--display-index",type=int,default=0,help="Global display index for native Windows GPU adapters")
    apply.add_argument("--api-url")
    apply.add_argument("--api-token")
    apply.add_argument("--yes",action="store_true",help="Confirm disruptive display change.")
    subs.add_parser("profiles")
    subs.add_parser("reset")
    save = subs.add_parser("save-profile")
    save.add_argument("name")
    save.add_argument("--plan-file",required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "detect":
            print(json.dumps(detect(),indent=2))
            return 0
        if args.action == "profiles":
            print(json.dumps(list_profiles(),indent=2))
            return 0
        if args.action == "reset":
            print(json.dumps(reset_last(),indent=2))
            return 0
        if args.action == "save-profile":
            payload = json.loads(Path(args.plan_file).read_text(encoding="utf-8"))
            save_profile(args.name,payload)
            print("Saved profile:",args.name)
            return 0
        source = tuple(int(x) for x in args.source.lower().split("x",1))
        target = tuple(int(x) for x in args.target.lower().split("x",1))
        detected = detect()
        vendor = args.gpu_vendor or detected["gpu_vendor"]
        payload = {"platform":args.platform,"gpu_vendor":vendor,"session":detected["session"],
                   "scaling_level":args.scaling_level,"source_width":source[0],"source_height":source[1],
                   "target_width":target[0],"target_height":target[1],"gpu_scaling_mode":args.gpu_scaling_mode,
                   "display_id":args.display}
        if args.api_url:
            result = api_plan(args.api_url,payload,args.api_token)
            plan_result = result
            plan_data = {**payload,"source":result["source"],"target":result["target"],
                         "transform":result["transform"],"effective_mode":result["effective_mode"]}
        else:
            plan_data = calculate_plan(payload)
            plan_result = {"accepted":True,**plan_data}
        if args.action == "plan":
            print(json.dumps(plan_result,indent=2))
            return 0
        if not args.yes:
            print(json.dumps(plan_result,indent=2))
            answer = input("Apply this display change now? [y/N] ").strip().lower()
            if answer not in ("y","yes"):
                print("Cancelled; no display change was made.")
                return 0
        result = apply_plan({**plan_data,"session":detected["session"]},args.display,args.nvidia_dpy,args.display_index)
        print(json.dumps({"success":True,"applied":result},indent=2))
        return 0
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,subprocess.SubprocessError,json.JSONDecodeError) as error:
        print("FLASH Adaptive Scaling:",str(error),file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
