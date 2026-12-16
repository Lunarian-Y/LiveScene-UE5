#!/usr/bin/env python3
"""Verify completeness and offline readiness of a packaged live-scene-ue5 delivery folder."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def verify_delivery(delivery_dir: Path) -> dict[str, Any]:
    delivery_dir = delivery_dir.resolve()
    checks: list[dict[str, Any]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append({"check": name, "ok": ok, "detail": detail})

    win_dir = delivery_dir / "Windows"
    exes = sorted(win_dir.glob("*.exe")) if win_dir.is_dir() else []
    add("windows_exe_present", bool(exes), str(exes[0]) if exes else f"No .exe in {win_dir}")

    paks = sorted(win_dir.rglob("*.pak")) if win_dir.is_dir() else []
    add("pak_files_present", bool(paks), f"{len(paks)} .pak file(s)")

    engine_dir = win_dir / "Engine"
    add("runtime_engine_deps_present", engine_dir.is_dir(), str(engine_dir))

    uprojects = sorted((delivery_dir / "Source" / "Unreal").glob("*.uproject")) if (delivery_dir / "Source" / "Unreal").is_dir() else []
    add("unreal_source_project", bool(uprojects), str(uprojects[0]) if uprojects else "Missing .uproject")

    blends = sorted((delivery_dir / "Source" / "Blender").rglob("*.blend")) if (delivery_dir / "Source" / "Blender").is_dir() else []
    add("blender_source_files", bool(blends), f"{len(blends)} .blend file(s)")

    manifest = delivery_dir / "ASSET_MANIFEST.json"
    add("asset_manifest", manifest.is_file(), str(manifest))

    progress = delivery_dir / "PROGRESS.md"
    add("progress_checkpoint", progress.is_file(), str(progress))

    screenshots = sorted((delivery_dir / "Review" / "Screenshots").glob("*.png")) if (delivery_dir / "Review" / "Screenshots").is_dir() else []
    add("review_screenshots", bool(screenshots), f"{len(screenshots)} PNG(s)")

    readme = delivery_dir / "README.md"
    add("readme_present", readme.is_file(), str(readme))

    # Measure packaged size
    win_bytes = sum(p.stat().st_size for p in win_dir.rglob("*") if p.is_file()) if win_dir.is_dir() else 0
    exe_sha = sha256_file(exes[0]) if exes else None

    all_ok = all(c["ok"] for c in checks)
    return {
        "delivery_dir": str(delivery_dir),
        "passed": all_ok,
        "windows_package_mb": round(win_bytes / (1024 * 1024), 2),
        "primary_exe": str(exes[0]) if exes else None,
        "primary_exe_sha256": exe_sha,
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--delivery-dir", type=Path, required=True, help="Scene delivery root folder")
    parser.add_argument("--out", type=Path, help="Optional JSON report output path")
    args = parser.parse_args()

    result = verify_delivery(args.delivery_dir)
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    print(text)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
