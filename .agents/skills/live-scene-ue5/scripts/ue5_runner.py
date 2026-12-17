#!/usr/bin/env python3
"""Safe cross-path wrapper for UnrealEditor-Cmd.exe and RunUAT.bat.

Handles:
- Automatic UE5 binary discovery via env_check
- Forward-slash conversion for -ExecutePythonScript (avoids UE backslash escape bugs like \\r / \\u)
- Scene-local FileSystem DDC graph to prevent ZenServer port/timeout failures
- UTF-8 log scanning & structured error extraction with non-zero exit codes
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from env_check import discover_ue_roots


ERROR_PATTERNS = [
    re.compile(r"LogPython:\s*Error:.*", re.IGNORECASE),
    re.compile(r"LogEditorPythonExecuter:\s*Error:.*", re.IGNORECASE),
    re.compile(r"LogBlueprint:\s*Error:.*", re.IGNORECASE),
    re.compile(r"LogOutputDevice:\s*Error:.*", re.IGNORECASE),
    re.compile(r"Failed to compile Material.*", re.IGNORECASE),
    re.compile(r"LogWindows:\s*Error:.*", re.IGNORECASE),
    re.compile(r"LogCook:\s*Error:.*", re.IGNORECASE),
    re.compile(r"Fatal error:.*", re.IGNORECASE),
    re.compile(r"AutomationException:.*", re.IGNORECASE),
]


def resolve_ue_root(explicit: str | None = None) -> Path:
    if explicit:
        p = Path(explicit).resolve()
        if (p / "Engine").is_dir():
            return p
        raise FileNotFoundError(f"Invalid UE root: {p}")
    roots = discover_ue_roots()
    if not roots:
        raise FileNotFoundError("No Unreal Engine 5 installation discovered. Pass --ue-root or set UE5_ROOT.")
    return sorted(roots, key=lambda r: r.name)[-1]


def to_ue_slash(path: Path | str) -> str:
    return Path(path).resolve().as_posix()


def extract_log_diagnostics(log_text: str) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    for line in log_text.splitlines():
        s = line.strip()
        if not s:
            continue
        if any(pat.search(s) for pat in ERROR_PATTERNS):
            errors.append(s)
            continue
        if "Warning:" in s and len(warnings) < 80:
            warnings.append(s)
    return {"error_count": len(errors), "warning_count": len(warnings), "errors": errors[:50], "warnings": warnings[:30]}


def run_editor_python(
    uproject: Path,
    script: Path,
    ue_root: Path,
    use_gpu: bool = False,
    ddc_dir: Path | None = None,
    log_file: Path | None = None,
    extra_args: list[str] | None = None,
    timeout: int = 600,
) -> dict[str, Any]:
    ue_cmd = ue_root / "Engine" / "Binaries" / "Win64" / "UnrealEditor-Cmd.exe"
    if not ue_cmd.is_file():
        raise FileNotFoundError(f"UnrealEditor-Cmd.exe not found at {ue_cmd}")

    uproj_posix = to_ue_slash(uproject)
    script_posix = to_ue_slash(script)
    cmd = [
        str(ue_cmd),
        uproj_posix,
        f"-ExecutePythonScript={script_posix}",
        "-unattended",
        "-nop4",
        "-nosplash",
        "-utf8output",
    ]
    if use_gpu:
        cmd.append("-RenderOffScreen")
    else:
        cmd.append("-NullRHI")

    if ddc_dir:
        ddc_dir.mkdir(parents=True, exist_ok=True)
        cmd.append("-DDC=(InstalledEnginePak,Local(DeprecationWarning=false))")
        cmd.append(f"-LocalDataCachePath={to_ue_slash(ddc_dir)}")

    if extra_args:
        cmd.extend(extra_args)

    project_log = uproject.parent / "Saved" / "Logs" / f"{uproject.stem}.log"
    previous = project_log.stat().st_mtime_ns if project_log.is_file() else None
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )

    combined_log = proc.stdout + "\n" + proc.stderr
    if project_log.is_file() and project_log.stat().st_mtime_ns != previous:
        combined_log += "\n" + project_log.read_text(encoding="utf-8", errors="replace")

    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        log_file.write_text(combined_log, encoding="utf-8")

    diag = extract_log_diagnostics(combined_log)
    return {
        "command": cmd,
        "exit_code": proc.returncode,
        "project_log": str(project_log),
        "diagnostics": diag,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uproject", type=Path, required=True, help="Path to .uproject")
    parser.add_argument("--script", type=Path, required=True, help="UE5 Editor Python script to execute")
    parser.add_argument("--ue-root", help="Optional explicit UE5 root directory")
    parser.add_argument("--gpu", action="store_true", help="Use GPU (-RenderOffScreen) instead of -NullRHI (required for material compilation/screenshots)")
    parser.add_argument("--ddc", type=Path, help="Optional scene-local DerivedDataCache directory")
    parser.add_argument("--log-out", type=Path, help="Optional combined log output path")
    parser.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args()

    if not args.uproject.is_file():
        print(f"ERROR: .uproject not found: {args.uproject}", file=sys.stderr)
        return 2
    if not args.script.is_file():
        print(f"ERROR: script not found: {args.script}", file=sys.stderr)
        return 2

    ue_root = resolve_ue_root(args.ue_root)
    result = run_editor_python(
        uproject=args.uproject,
        script=args.script,
        ue_root=ue_root,
        use_gpu=args.gpu,
        ddc_dir=args.ddc,
        log_file=args.log_out,
        timeout=args.timeout,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return result["exit_code"] or int(result["diagnostics"]["error_count"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
