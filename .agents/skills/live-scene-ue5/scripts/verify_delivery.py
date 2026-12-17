#!/usr/bin/env python3
"""Check delivery files and optionally compare a trusted runtime hash list. Launch separately."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def nonempty(path: Path) -> bool:
    return path.is_file() and path.stat().st_size > 0


def starts_with(path: Path, *signatures: bytes) -> bool:
    if not nonempty(path):
        return False
    with path.open("rb") as stream:
        return stream.read(16).startswith(signatures)


def json_object(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def valid_png(path: Path) -> bool:
    from PIL import Image
    try:
        with Image.open(path) as image:
            if image.format != "PNG":
                return False
            image.verify()
        return True
    except (OSError, ValueError, SyntaxError):
        return False


def runtime_checks(win_dir: Path) -> list[dict[str, Any]]:
    # The root executable is a launcher. Check the actual engine/game payload too.
    launchers = sorted(win_dir.glob("*.exe"))
    binaries = [p for p in win_dir.glob("*/Binaries/Win64/*.exe")
                if not p.name.lower().startswith("crashreportclient")]
    packs = sorted(win_dir.glob("*/Content/Paks/*.pak"))
    engine = win_dir / "Engine"
    return [
        {"check": "windows_exe_present", "ok": len(launchers) == 1 and starts_with(launchers[0], b"MZ"),
         "detail": str(launchers[0]) if len(launchers) == 1 else f"Expected one launcher, found {len(launchers)}"},
        {"check": "game_binary", "ok": any(starts_with(p, b"MZ") for p in binaries),
         "detail": ", ".join(p.name for p in binaries)},
        {"check": "pak_files_present", "ok": bool(packs) and all(map(nonempty, packs)),
         "detail": f"{len(packs)} .pak file(s) in Content/Paks"},
        {"check": "runtime_engine_deps_present", "ok": any(nonempty(p) for p in engine.rglob("*.dll")),
         "detail": str(engine)},
    ]


def runtime_hashes(win_dir: Path) -> dict[str, str]:
    return {p.relative_to(win_dir.parent).as_posix(): sha256_file(p)
            for p in sorted(win_dir.rglob("*"))
            if p.is_file() and p.suffix.lower() != ".pdb"
            and "saved" not in (part.lower() for part in p.relative_to(win_dir).parts)}


def verify_delivery(delivery_dir: Path, hashes: Path | None = None) -> dict[str, Any]:
    delivery_dir = delivery_dir.resolve()
    checks: list[dict[str, Any]] = []

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append({"check": name, "ok": ok, "detail": detail})

    win_dir = delivery_dir / "Windows"
    exes = sorted(win_dir.glob("*.exe")) if win_dir.is_dir() else []
    checks.extend(runtime_checks(win_dir))
    actual = runtime_hashes(win_dir)
    if hashes is not None:
        expected = json_object(hashes)
        changed = sorted(k for k in actual.keys() | expected.keys()
                         if k not in actual or k not in expected or actual[k] != expected[k])
        add("runtime_hashes_match", bool(expected) and not changed,
            ", ".join(changed) or ("Match" if expected else "Invalid or empty hash list"))

    uprojects = sorted((delivery_dir / "Source" / "Unreal").glob("*.uproject")) if (delivery_dir / "Source" / "Unreal").is_dir() else []
    add("unreal_source_project", bool(uprojects) and all(json_object(p).get("FileVersion") for p in uprojects),
        str(uprojects[0]) if uprojects else "Missing .uproject")

    blends = sorted((delivery_dir / "Source" / "Blender").rglob("*.blend")) if (delivery_dir / "Source" / "Blender").is_dir() else []
    add("blender_source_files", bool(blends) and all(starts_with(p, b"BLENDER", b"\x1f\x8b", b"\x28\xb5\x2f\xfd") for p in blends),
        f"{len(blends)} .blend file(s), plain, gzip or zstd")

    manifest = delivery_dir / "ASSET_MANIFEST.json"
    add("asset_manifest", bool(json_object(manifest)), str(manifest))

    progress = delivery_dir / "PROGRESS.md"
    add("progress_checkpoint", nonempty(progress) and bool(progress.read_bytes().strip()), str(progress))

    screenshots = sorted((delivery_dir / "Review" / "Screenshots").glob("*.png")) if (delivery_dir / "Review" / "Screenshots").is_dir() else []
    add("review_screenshots", bool(screenshots) and all(map(valid_png, screenshots)), f"{len(screenshots)} PNG(s)")

    readme = delivery_dir / "README.md"
    add("readme_present", nonempty(readme) and bool(readme.read_bytes().strip()), str(readme))

    # Measure packaged size
    win_bytes = sum(p.stat().st_size for p in win_dir.rglob("*") if p.is_file()) if win_dir.is_dir() else 0
    exe_sha = actual.get("Windows/" + exes[0].name) if len(exes) == 1 else None

    all_ok = all(c["ok"] for c in checks)
    return {
        "delivery_dir": str(delivery_dir),
        "passed": all_ok,
        "scope": "file checks only, runtime and source reopen require separate tests",
        "runtime_sha256": actual,
        "windows_package_mb": round(win_bytes / (1024 * 1024), 2),
        "primary_exe": str(exes[0]) if exes else None,
        "primary_exe_sha256": exe_sha,
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--delivery-dir", type=Path, required=True, help="Scene delivery root folder")
    parser.add_argument("--out", type=Path, help="Optional JSON report output path")
    parser.add_argument("--hashes", type=Path, help="Compare a trusted JSON map of Windows/... paths to SHA-256 digests")
    args = parser.parse_args()

    result = verify_delivery(args.delivery_dir, args.hashes)
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    print(text)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
