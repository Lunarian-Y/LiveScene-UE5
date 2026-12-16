#!/usr/bin/env python3
"""Detect local hardware, Blender, Unreal Engine 5, plugins, MSVC/WinSDK, and Python tools.

Reusable across machines without hardcoded install paths. Outputs JSON with explicit
verified capabilities and toolchain compatibility warnings (including UE Windows_SDK.json checks).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def run_cmd(cmd: list[str], timeout: int = 15) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return -1, "", str(exc)


def parse_version_tuple(ver: str) -> tuple[int, ...]:
    nums = [int(x) for x in re.findall(r"\d+", ver)]
    return tuple(nums) if nums else (0,)


def version_in_range(ver: str, range_spec: str) -> bool:
    parts = range_spec.split("-")
    v = parse_version_tuple(ver)
    if len(parts) == 1:
        return v == parse_version_tuple(parts[0])
    lo = parse_version_tuple(parts[0])
    hi = parse_version_tuple(parts[1])
    pad = max(len(v), len(lo), len(hi))
    v += (0,) * (pad - len(v))
    lo += (0,) * (pad - len(lo))
    hi += (0,) * (pad - len(hi))
    return lo <= v <= hi


def detect_hardware() -> dict[str, Any]:
    info: dict[str, Any] = {
        "os": platform.platform(),
        "os_version": platform.version(),
        "arch": platform.machine(),
        "cpu_count_logical": os.cpu_count(),
        "cpu_name": platform.processor(),
        "ram_gb": None,
        "gpus": [],
        "disks_free_gb": {},
    }

    if sys.platform == "win32":
        ps = (
            "Get-CimInstance Win32_Processor | Select-Object -First 1 -ExpandProperty Name;"
            "Write-Output '---';"
            "(Get-CimInstance Win32_OperatingSystem).TotalVisibleMemorySize;"
            "Write-Output '---';"
            "Get-PSDrive -PSProvider FileSystem | ForEach-Object { \"$($_.Name)=$(([math]::Round($_.Free/1GB,2)))\" }"
        )
        rc, out, _ = run_cmd(["powershell", "-NoProfile", "-Command", ps])
        if rc == 0 and "---" in out:
            sections = [s.strip() for s in out.split("---")]
            if len(sections) >= 1 and sections[0]:
                info["cpu_name"] = sections[0]
            if len(sections) >= 2 and sections[1].isdigit():
                info["ram_gb"] = round(int(sections[1]) / (1024 * 1024), 2)
            if len(sections) >= 3:
                for line in sections[2].splitlines():
                    if "=" in line:
                        drive, val = line.split("=", 1)
                        try:
                            info["disks_free_gb"][drive.strip()] = float(val.strip())
                        except ValueError:
                            pass

    if shutil.which("nvidia-smi"):
        rc, out, _ = run_cmd(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.total,memory.free", "--format=csv,noheader"]
        )
        if rc == 0 and out:
            for line in out.splitlines():
                cols = [c.strip() for c in line.split(",")]
                if len(cols) >= 4:
                    info["gpus"].append(
                        {
                            "name": cols[0],
                            "driver_version": cols[1],
                            "vram_total": cols[2],
                            "vram_free": cols[3],
                        }
                    )
    return info


def detect_blender() -> list[dict[str, Any]]:
    candidates: list[Path] = []
    which = shutil.which("blender")
    if which:
        candidates.append(Path(which))

    if sys.platform == "win32":
        roots = [
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Blender Foundation",
            Path(r"D:\Program Files\Blender Foundation"),
            Path(r"C:\Blender"),
            Path(r"D:\Blender"),
        ]
        for root in roots:
            if not root.exists():
                continue
            for exe in root.glob("**/blender.exe"):
                candidates.append(exe)

    seen: set[str] = set()
    results: list[dict[str, Any]] = []
    for path in candidates:
        resolved = str(path.resolve())
        key = resolved.lower()
        if key in seen or not path.is_file():
            continue
        seen.add(key)
        rc, out, _ = run_cmd([resolved, "--version"])
        first_line = out.splitlines()[0] if rc == 0 and out else "unknown"
        results.append({"path": resolved, "version": first_line})
    return results


def discover_ue_roots() -> list[Path]:
    roots: list[Path] = []
    env_ue = os.environ.get("UE5_ROOT") or os.environ.get("UNREAL_ENGINE_ROOT")
    if env_ue:
        roots.append(Path(env_ue))

    if sys.platform == "win32":
        import winreg  # type: ignore

        reg_queries = [
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Epic Games\Unreal Engine\Builds"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\EpicGames\Unreal Engine"),
        ]
        for hive, subkey in reg_queries:
            try:
                with winreg.OpenKey(hive, subkey) as key:
                    i = 0
                    while True:
                        try:
                            _, val, _ = winreg.EnumValue(key, i)
                            if isinstance(val, str) and os.path.isdir(val):
                                roots.append(Path(val))
                            i += 1
                        except OSError:
                            break
                    j = 0
                    while True:
                        try:
                            sub = winreg.EnumKey(key, j)
                            with winreg.OpenKey(key, sub) as sk:
                                val, _ = winreg.QueryValueEx(sk, "InstalledDirectory")
                                if isinstance(val, str) and os.path.isdir(val):
                                    roots.append(Path(val))
                            j += 1
                        except OSError:
                            break
            except OSError:
                pass

        launcher_dat = Path(r"C:\ProgramData\Epic\UnrealEngineLauncher\LauncherInstalled.dat")
        if launcher_dat.is_file():
            try:
                data = json.loads(launcher_dat.read_text(encoding="utf-8"))
                for item in data.get("InstallationList", []):
                    loc = item.get("InstallLocation", "")
                    if "UE_" in item.get("AppName", "") or "UnrealEngine" in loc:
                        roots.append(Path(loc))
            except (OSError, json.JSONDecodeError):
                pass

        home = Path.home()
        for base in [
            home / "Epic Games",
            Path(r"C:\Program Files\Epic Games"),
            Path(r"D:\Program Files\Epic Games"),
            Path(r"D:\Epic Games"),
            Path(r"E:\Epic Games"),
        ]:
            if not base.exists():
                continue
            for d in base.glob("UE_*"):
                if d.is_dir():
                    roots.append(d)

    unique: list[Path] = []
    seen: set[str] = set()
    for r in roots:
        if not (r / "Engine" / "Binaries").exists():
            continue
        key = str(r.resolve()).lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(r.resolve())
    return unique


def inspect_ue_install(ue_root: Path, msvc_versions: list[str]) -> dict[str, Any]:
    build_ver_file = ue_root / "Engine" / "Build" / "Build.version"
    version_info: dict[str, Any] = {}
    if build_ver_file.is_file():
        try:
            version_info = json.loads(build_ver_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass

    ver_str = (
        f"{version_info.get('MajorVersion', '?')}."
        f"{version_info.get('MinorVersion', '?')}."
        f"{version_info.get('PatchVersion', '?')}"
    )

    binaries = {
        "UnrealEditor": ue_root / "Engine/Binaries/Win64/UnrealEditor.exe",
        "UnrealEditorCmd": ue_root / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe",
        "RunUAT": ue_root / "Engine/Build/BatchFiles/RunUAT.bat",
        "BuildBat": ue_root / "Engine/Build/BatchFiles/Build.bat",
        "UnrealBuildTool": ue_root / "Engine/Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.exe",
        "UnrealGameDev": ue_root / "Engine/Binaries/Win64/UnrealGame.exe",
        "UnrealGameShipping": ue_root / "Engine/Binaries/Win64/UnrealGame-Win64-Shipping.exe",
    }

    target_plugins = {
        "PythonScriptPlugin",
        "EditorScriptingUtilities",
        "EnhancedInput",
        "Water",
        "PCG",
        "Niagara",
        "Interchange",
        "MovieRenderPipeline",
        "ModelingToolsEditorMode",
        "GeometryScripting",
        "GLTFExporter",
        "BlueprintToolsets",
        "DLSS",
    }
    found_plugins: dict[str, str] = {}
    plugins_root = ue_root / "Engine" / "Plugins"
    if plugins_root.exists():
        for dp, dirs, files in os.walk(plugins_root):
            dirs[:] = [
                d for d in dirs if d not in ("Source", "Content", "Binaries", "Intermediate", "Resources", "Shaders", "Config")
            ]
            for fn in files:
                if not fn.endswith(".uplugin"):
                    continue
                stem = fn[:-8]
                if stem in target_plugins:
                    found_plugins[stem] = str(Path(dp, fn).relative_to(ue_root))

    sdk_compat = check_sdk_compat(ue_root, msvc_versions)

    ue_py = glob.glob(str(ue_root / "Engine/Binaries/ThirdParty/Python3/**/python.exe"), recursive=True)
    return {
        "root": str(ue_root),
        "version": ver_str,
        "changelist": version_info.get("Changelist"),
        "branch": version_info.get("BranchName"),
        "binaries": {k: str(v) if v.is_file() else None for k, v in binaries.items()},
        "bundled_python": ue_py[0] if ue_py else None,
        "plugins": {k: found_plugins.get(k) for k in sorted(target_plugins)},
        "blueprint_packaging_ready": bool(
            binaries["UnrealEditorCmd"].is_file()
            and binaries["RunUAT"].is_file()
            and binaries["UnrealGameDev"].is_file()
        ),
        "cpp_toolchain_compat": sdk_compat,
    }


def detect_vs_and_sdk() -> dict[str, Any]:
    out: dict[str, Any] = {"visual_studio": [], "msvc_versions": [], "windows_sdks": []}
    if sys.platform != "win32":
        return out

    vswhere = Path(r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe")
    if vswhere.is_file():
        rc, text, _ = run_cmd([str(vswhere), "-all", "-products", "*", "-format", "json"])
        if rc == 0 and text:
            try:
                for inst in json.loads(text):
                    path = inst.get("installationPath", "")
                    out["visual_studio"].append(
                        {
                            "display_name": inst.get("displayName"),
                            "version": inst.get("installationVersion"),
                            "path": path,
                        }
                    )
                    msvc_dir = Path(path) / "VC" / "Tools" / "MSVC"
                    if msvc_dir.is_dir():
                        for d in msvc_dir.iterdir():
                            if d.is_dir():
                                out["msvc_versions"].append(d.name)
            except json.JSONDecodeError:
                pass

    sdk_inc = Path(r"C:\Program Files (x86)\Windows Kits\10\Include")
    if sdk_inc.is_dir():
        out["windows_sdks"] = sorted(d.name for d in sdk_inc.iterdir() if d.is_dir())
    out["msvc_versions"] = sorted(set(out["msvc_versions"]))
    return out


def check_sdk_compat(ue_root: Path, msvc_versions: list[str]) -> dict[str, Any]:
    sdk_json = ue_root / "Engine" / "Config" / "Windows" / "Windows_SDK.json"
    if not sdk_json.is_file():
        return {"status": "unknown", "reason": "Windows_SDK.json not found"}
    try:
        cfg = json.loads(sdk_json.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"status": "unknown", "reason": str(exc)}

    min_msvc = cfg.get("MinimumVisualCppVersion", "0")
    banned = cfg.get("BannedVisualCppVersions", [])
    valid = []
    rejected = []
    for mv in msvc_versions:
        if parse_version_tuple(mv) < parse_version_tuple(min_msvc):
            rejected.append({"version": mv, "reason": f"below minimum {min_msvc}"})
            continue
        if any(version_in_range(mv, rng) for rng in banned):
            rejected.append({"version": mv, "reason": "in BannedVisualCppVersions"})
            continue
        valid.append(mv)

    return {
        "status": "compatible" if valid else "incompatible",
        "valid_msvc": valid,
        "rejected_msvc": rejected,
        "min_vs2022": cfg.get("MinimumVisualStudio2022Version"),
        "preferred_msvc": cfg.get("PreferredVisualCppVersions", []),
        "min_winsdk": cfg.get("MinVersion"),
        "main_winsdk": cfg.get("MainVersion"),
    }


def detect_python_packages() -> dict[str, str | None]:
    pkgs = {}
    for mod in ("PIL", "numpy", "psutil", "yaml"):
        try:
            m = __import__(mod)
            pkgs[mod] = getattr(m, "__version__", "installed")
        except ImportError:
            pkgs[mod] = None
    return pkgs


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Optional JSON output file path")
    parser.add_argument("--require-ue", action="store_true", help="Exit non-zero if no UE5 install found")
    parser.add_argument("--require-blender", action="store_true", help="Exit non-zero if no Blender install found")
    args = parser.parse_args()

    vs_sdk = detect_vs_and_sdk()
    ue_installs = [inspect_ue_install(r, vs_sdk["msvc_versions"]) for r in discover_ue_roots()]
    blenders = detect_blender()

    report = {
        "hardware": detect_hardware(),
        "python": {"executable": sys.executable, "version": sys.version.split()[0], "packages": detect_python_packages()},
        "blender": blenders,
        "visual_studio_and_sdk": vs_sdk,
        "unreal_engines": ue_installs,
        "recommended_runtime_mode": (
            "cpp_or_blueprint"
            if any(u["cpp_toolchain_compat"].get("status") == "compatible" for u in ue_installs)
            else "blueprint_only_zero_compiler"
        ),
    }

    text = json.dumps(report, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    print(text)

    if args.require_ue and not ue_installs:
        return 2
    if args.require_blender and not blenders:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
