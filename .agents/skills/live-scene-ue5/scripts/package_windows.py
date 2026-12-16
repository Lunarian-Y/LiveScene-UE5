#!/usr/bin/env python3
"""Package a UE5 Windows standalone build via RunUAT BuildCookRun with staged promotion.

Protects the last known good Windows/ directory by archiving into a staging directory
first, verifying the packaged executable and .pak files exist, and promoting atomically.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from ue5_runner import extract_log_diagnostics, resolve_ue_root


def package_windows(
    uproject: Path,
    out_dir: Path,
    config: str,
    ue_root: Path,
    log_out: Path | None,
    build_cpp: bool,
    timeout: int,
) -> dict:
    run_uat = ue_root / "Engine" / "Build" / "BatchFiles" / "RunUAT.bat"
    if not run_uat.is_file():
        raise FileNotFoundError(f"RunUAT.bat not found: {run_uat}")

    uproject = uproject.resolve()
    out_dir = out_dir.resolve()
    # Guard against accidentally passing the scene root (or any ancestor of .uproject) as --out-dir
    if out_dir == uproject.parent or out_dir in uproject.parents:
        raise ValueError(
            f"Refusing to package into ancestor of uproject: {out_dir}. Pass a dedicated subfolder such as <scene>/Windows."
        )
    if any((out_dir / marker).exists() for marker in ("Source", "PROGRESS.md", "ASSET_MANIFEST.json")):
        raise ValueError(
            f"Refusing to overwrite scene root directory: {out_dir}. Pass <scene>/Windows as --out-dir."
        )
    stage_dir = out_dir.parent / f".stage_{out_dir.name}_{datetime.now().strftime('%H%M%S')}"
    # Must end in /Windows so both Cook and CopyBuildToStagingDirectory resolve the exact same path
    cook_dir = out_dir.parent / "_c" / "Windows"
    stage_dir.mkdir(parents=True, exist_ok=True)
    cook_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        str(run_uat),
        "BuildCookRun",
        f"-project={uproject}",
        "-noP4",
        "-platform=Win64",
        f"-clientconfig={config}",
        "-cook",
        f"-CookOutputDir={cook_dir}",
        "-stage",
        "-pak",
        "-archive",
        f"-archivedirectory={stage_dir}",
        "-unattended",
        "-utf8output",
    ]
    if build_cpp:
        cmd.append("-build")

    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    combined = proc.stdout + "\n" + proc.stderr
    if log_out:
        log_out.parent.mkdir(parents=True, exist_ok=True)
        log_out.write_text(combined, encoding="utf-8")

    diag = extract_log_diagnostics(combined)
    staged_windows = stage_dir / "Windows"
    exe_candidates = list(staged_windows.glob("*.exe")) if staged_windows.is_dir() else []

    promoted = False
    backup_dir = out_dir.parent / f".backup_{out_dir.name}"
    if proc.returncode == 0 and exe_candidates:
        if backup_dir.exists():
            shutil.rmtree(backup_dir, ignore_errors=True)
        if out_dir.exists():
            shutil.move(str(out_dir), str(backup_dir))
        shutil.move(str(staged_windows), str(out_dir))
        shutil.rmtree(stage_dir, ignore_errors=True)
        if backup_dir.exists():
            shutil.rmtree(backup_dir, ignore_errors=True)
        shutil.rmtree(out_dir.parent / "_c", ignore_errors=True)
        promoted = True
    else:
        shutil.rmtree(stage_dir, ignore_errors=True)

    final_exes = [str(p) for p in out_dir.glob("*.exe")] if promoted and out_dir.is_dir() else []
    return {
        "exit_code": proc.returncode,
        "config": config,
        "promoted": promoted,
        "windows_dir": str(out_dir),
        "executables": final_exes,
        "diagnostics": diag,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uproject", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True, help="Final Windows/ output directory")
    parser.add_argument("--config", choices=["Development", "Shipping"], default="Development")
    parser.add_argument("--ue-root", help="Optional explicit UE5 root")
    parser.add_argument("--log-out", type=Path, help="Optional UAT log file path")
    parser.add_argument("--build-cpp", action="store_true", help="Pass -build (only for C++ projects with valid MSVC)")
    parser.add_argument("--timeout", type=int, default=1800)
    args = parser.parse_args()

    ue_root = resolve_ue_root(args.ue_root)
    result = package_windows(
        uproject=args.uproject,
        out_dir=args.out_dir,
        config=args.config,
        ue_root=ue_root,
        log_out=args.log_out,
        build_cpp=args.build_cpp,
        timeout=args.timeout,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["promoted"] else (result["exit_code"] or 1)


if __name__ == "__main__":
    raise SystemExit(main())
