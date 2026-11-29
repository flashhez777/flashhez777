#!/usr/bin/env python3
"""FLASH Screen Scaling profile utility. Linux X11 transforms are supported."""
import argparse, json, os, platform, shutil, subprocess, sys
from pathlib import Path
APP_DIR=Path.home()/".config"/"flash-screen-scaling"
PROFILE_FILE=APP_DIR/"profiles.json"
MODES=("aspect","stretched","gpu","none")

def call(cmd):
    return subprocess.run(cmd,text=True,capture_output=True,check=True)

def detect_gpu():
    if platform.system()=="Linux" and shutil.which("lspci"):
        try:
            return [line.strip() for line in call(["lspci"]).stdout.splitlines()
                    if any(s in line.lower() for s in ("vga","3d controller","display controller"))]
        except (OSError,subprocess.SubprocessError): return []
    if platform.system()=="Windows":
        try:
            return [x.strip() for x in call(["powershell","-NoProfile","-Command",
                "Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name"]).stdout.splitlines() if x.strip()]
        except (OSError,subprocess.SubprocessError): return []
    return []

def detect_outputs():
    if platform.system()!="Linux" or os.getenv("WAYLAND_DISPLAY") or not shutil.which("xrandr"): return []
    try: lines=call(["xrandr","--query"]).stdout.splitlines()
    except (OSError,subprocess.SubprocessError): return []
    results=[]
    for line in lines:
        parts=line.split()
        if len(parts)>1 and parts[1]=="connected":
            current=next((x for x in parts[2:] if "+" in x and "x" in x),None)
            results.append({"name":parts[0],"current":current.split("+")[0] if current else None})
    return results

def detect():
    osname=platform.system(); wayland=bool(os.getenv("WAYLAND_DISPLAY"))
    return {"os":osname,"session":os.getenv("XDG_SESSION_TYPE","unknown"),"gpu":detect_gpu(),
        "outputs":detect_outputs(),"capabilities":{"x11_xrandr":osname=="Linux" and not wayland and bool(shutil.which("xrandr")),
        "wayland_detected":wayland,"generic_gpu_scaling_control":False,"windows_mode_change":osname=="Windows"}}

def parse_res(s):
    try:
        w,h=map(int,s.lower().split("x"))
        if not (320<=w<=16384 and 200<=h<=16384): raise ValueError()
        return (w,h)
    except ValueError: raise argparse.ArgumentTypeError("Use WIDTHxHEIGHT (e.g. 1920x1080)") from None

def factors(mode,src,target):
    sw,sh=src; tw,th=target
    if mode=="aspect":
        k=min(tw/sw,th/sh); return k,k
    if mode=="stretched": return tw/sw,th/sh
    if mode=="none": return 1.0,1.0
    raise RuntimeError("GPU scaling is vendor-specific; generic driver control is unsupported.")

def profiles():
    try: return json.loads(PROFILE_FILE.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError): return {"profiles":{}}

def save_profile(name,mode,source,target):
    APP_DIR.mkdir(parents=True,exist_ok=True); p=profiles()
    p.setdefault("profiles",{})[name]={"mode":mode,"source":list(source),"target":list(target) if target else None}
    PROFILE_FILE.write_text(json.dumps(p,indent=2),encoding="utf-8")

def apply_x11(output,mode,source,target):
    if os.getenv("WAYLAND_DISPLAY"): raise RuntimeError("Wayland scaling is compositor-controlled; use desktop settings.")
    if not shutil.which("xrandr"): raise RuntimeError("xrandr is required.")
    if mode=="gpu": raise RuntimeError("GPU scaling requires vendor-specific driver control.")
    cmd=["xrandr","--output",output,"--mode",f"{source[0]}x{source[1]}"]
    if mode in ("aspect","stretched"):
        if target is None: raise RuntimeError("--target required for aspect/stretch.")
        sx,sy=factors(mode,source,target); cmd+=["--scale",f"{sx:.5f}x{sy:.5f}"]
    else: cmd+=["--scale","1x1"]
    call(cmd); return cmd

def main(argv=None):
    p=argparse.ArgumentParser(description="FLASH Screen Scaling utility"); sub=p.add_subparsers(dest="action",required=True)
    sub.add_parser("detect"); sub.add_parser("list-profiles")
    s=sub.add_parser("save-profile"); s.add_argument("name"); s.add_argument("--mode",choices=MODES,required=True); s.add_argument("--source",type=parse_res,required=True); s.add_argument("--target",type=parse_res)
    a=sub.add_parser("apply"); a.add_argument("--output",required=True); a.add_argument("--mode",choices=MODES,required=True); a.add_argument("--source",type=parse_res,required=True); a.add_argument("--target",type=parse_res)
    args=p.parse_args(argv)
    try:
        if args.action=="detect": print(json.dumps(detect(),indent=2))
        elif args.action=="list-profiles": print(json.dumps(profiles(),indent=2))
        elif args.action=="save-profile":
            if args.mode in ("aspect","stretched") and not args.target: p.error("--target required for aspect/stretch")
            save_profile(args.name,args.mode,args.source,args.target); print("Saved profile:",args.name)
        else:
            if args.mode in ("aspect","stretched") and not args.target: p.error("--target required for aspect/stretch")
            if platform.system()!="Linux": raise RuntimeError("Applying scaling is implemented for Linux X11 only.")
            print("Applied:"," ".join(apply_x11(args.output,args.mode,args.source,args.target)))
    except (RuntimeError,OSError,subprocess.SubprocessError) as e:
        print("Error:",e,file=sys.stderr); return 2
    return 0
if __name__=="__main__": sys.exit(main())
