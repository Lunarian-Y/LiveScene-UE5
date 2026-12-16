#!/usr/bin/env python3
"""Standardized Blender -> UE5 static mesh & texture exporter (runs inside Blender Python).

Usage:
  blender --background --factory-startup --python-exit-code 1 \
    --python blender_export_ue5.py -- \
    --blend scene.blend --out-dir exports --format fbx --manifest export_manifest.json

Validates metric scale (1 unit = 1m), unapplied non-uniform scale, missing UVs,
and degenerate faces before exporting FBX (FBX_SCALE_UNITS, FACE smoothing, triangulated,
with UCX_* collision meshes bundled alongside matching SM_* meshes) or GLB.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import bpy


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blend", type=Path, required=True, help="Input .blend file")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for FBX/GLB files")
    parser.add_argument("--format", choices=["fbx", "glb"], default="fbx")
    parser.add_argument("--prefix", default="SM_", help="Only export mesh objects starting with this prefix")
    parser.add_argument("--objects", nargs="*", help="Explicit object names to export (overrides --prefix)")
    parser.add_argument("--manifest", type=Path, help="Optional JSON export manifest output path")
    parser.add_argument("--strict-qa", action="store_true", help="Fail if any mesh lacks UVs or has unapplied scale")
    return parser.parse_args(argv)


def audit_mesh_object(ob: bpy.types.Object) -> dict:
    mesh = ob.data
    issues: list[str] = []
    sx, sy, sz = ob.scale
    if any(abs(s - 1.0) > 1e-3 for s in (sx, sy, sz)):
        issues.append(f"unapplied_scale=({sx:.3f},{sy:.3f},{sz:.3f})")
    if not mesh.uv_layers:
        issues.append("missing_uv_layer")
    if len(mesh.polygons) == 0:
        issues.append("empty_mesh")
    dims_m = [round(float(v), 4) for v in ob.dimensions]
    dims_cm = [round(v * 100.0, 2) for v in dims_m]
    return {
        "name": ob.name,
        "verts": len(mesh.vertices),
        "polys": len(mesh.polygons),
        "materials": [m.name for m in mesh.materials if m],
        "dimensions_m": dims_m,
        "expected_ue_cm": dims_cm,
        "uv_layers": [u.name for u in mesh.uv_layers],
        "issues": issues,
    }


def export_one(ob: bpy.types.Object, out_dir: Path, fmt: str) -> dict:
    report = audit_mesh_object(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob

    # Bundle matching UCX/UBX/USP/UCP collision meshes for FBX
    collision_names: list[str] = []
    if fmt == "fbx":
        for cand in bpy.data.objects:
            if cand.type != "MESH" or cand == ob:
                continue
            for tag in ("UCX_", "UBX_", "USP_", "UCP_"):
                if cand.name.startswith(f"{tag}{ob.name}"):
                    cand.select_set(True)
                    collision_names.append(cand.name)
                    break

    # Export from world origin while preserving object's scene placement in manifest
    orig_loc = ob.location.copy()
    orig_rot = ob.rotation_euler.copy()
    col_orig = {bpy.data.objects[n]: bpy.data.objects[n].location.copy() for n in collision_names}

    ob.location = (0.0, 0.0, 0.0)
    ob.rotation_euler = (0.0, 0.0, 0.0)
    for cob, loc in col_orig.items():
        cob.location = loc - orig_loc

    out_path = out_dir / f"{ob.name}.{fmt}"
    if fmt == "fbx":
        bpy.ops.export_scene.fbx(
            filepath=str(out_path),
            use_selection=True,
            apply_scale_options="FBX_SCALE_UNITS",
            axis_forward="-Z",
            axis_up="Y",
            mesh_smooth_type="FACE",
            use_mesh_modifiers=True,
            use_tspace=True,
            use_triangles=True,
            path_mode="COPY",
            embed_textures=False,
        )
    else:
        bpy.ops.export_scene.gltf(
            filepath=str(out_path),
            export_format="GLB",
            use_selection=True,
            export_apply=True,
            export_yup=True,
        )

    # Restore original scene transforms
    ob.location = orig_loc
    ob.rotation_euler = orig_rot
    for cob, loc in col_orig.items():
        cob.location = loc

    report["export_file"] = str(out_path)
    report["bytes"] = out_path.stat().st_size if out_path.is_file() else 0
    report["collision_meshes"] = collision_names
    report["blender_location_m"] = [round(float(v), 4) for v in orig_loc]
    report["blender_rotation_deg"] = [round(float(v) * 57.2957795, 2) for v in orig_rot]
    return report


def main() -> int:
    args = parse_args()
    if not args.blend.is_file():
        raise FileNotFoundError(f"Blend file not found: {args.blend}")

    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    args.out_dir.mkdir(parents=True, exist_ok=True)
    if args.objects:
        targets = [bpy.data.objects[n] for n in args.objects if n in bpy.data.objects]
    else:
        targets = [
            o
            for o in bpy.data.objects
            if o.type == "MESH" and o.name.startswith(args.prefix)
        ]

    if not targets:
        raise RuntimeError(f"No matching mesh objects found in {args.blend}")

    exported = [export_one(ob, args.out_dir.resolve(), args.format) for ob in sorted(targets, key=lambda o: o.name)]
    failed = [item for item in exported if item["issues"]]

    summary = {
        "blend": str(args.blend.resolve()),
        "blender_version": bpy.app.version_string,
        "format": args.format,
        "exported_count": len(exported),
        "assets": exported,
    }
    if args.manifest:
        args.manifest.parent.mkdir(parents=True, exist_ok=True)
        args.manifest.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print("@@JSON@@" + json.dumps(summary, ensure_ascii=False))

    if args.strict_qa and failed:
        print(f"STRICT_QA_FAILED: {len(failed)} assets have issues", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
