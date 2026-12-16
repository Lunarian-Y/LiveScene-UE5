# Blender to UE5 Asset Pipeline

## Responsibility
Define the deterministic contract between Blender 5.2+ editable source files and Unreal Engine 5 imported assets, covering coordinates, scale, normals, collision, format selection, and safe partial re-imports.

## Coordinate & Unit Contract

| Property | Blender Authoring Standard | UE5 Imported Result |
| --- | --- | --- |
| Units | Metric (`1.0 unit = 1 meter`) | Centimeters (`100 UU = 1 meter`) |
| Up Axis | `+Z` | `+Z` |
| Hero Front | `-Y` (architecture & props) | Converted cleanly via FBX (`axis_forward='-Z'`, `axis_up='Y'`) |
| Pivot / Origin | Bottom-center `(0, 0, 0)` on ground contact | Exact `(0, 0, 0)` placement on terrain/plinths |
| Scale / Rotation | Applied (`1.0, 1.0, 1.0`) before export | Zero 100× scale spikes or inverted bounds |
| Normal Map | Blender bakes OpenGL (`Y+`) by default | UE5 expects **DirectX (`Y-`)**; either bake DirectX OR enable `flip_green_channel=True` on `Texture2D` (never both!) |

## Format Decision: FBX vs. GLB (Interchange) vs. USD

Empirically verified on **Blender 5.2.2 LTS -> UE 5.9.0**:

| Format | Verified Behavior on UE 5.9 | Recommended Use |
| --- | --- | --- |
| **FBX (Primary)** | Exact `1m -> 100cm` bounds, flat predictable `/Game/Assets/Meshes/SM_*` path, bundles `UCX_*` collision, triangulated tangents, battle-tested for static & skeletal meshes | **Default** for Hero/Secondary static meshes, modular kits, skeletal rigs, and partial re-imports |
| **GLB / glTF 2.0** | Exact `1m -> 100cm` bounds via Interchange, but creates nested subfolders (`/<Name>/StaticMeshes/<Name>`) plus auto-generated Interchange materials/textures | Useful for quick lookdev transfer or multi-asset packs when Interchange subfolder layout is desired |
| **USD** | Supported via `InterchangeOpenUSD` / `USDImporter` | Large multi-DCC layout interchange only; unnecessary overhead for single-scene Windows builds |

## Naming Conventions

- Static Meshes: `SM_<Category>_<AssetName>` (ASCII, no spaces)
- Skeletal Meshes: `SK_<AssetName>`
- Collision Proxies (in same `.blend` & FBX):
  - `UCX_<MeshName>_00`, `UCX_<MeshName>_01` (convex hulls, <= 255 verts, non-overlapping)
  - `UBX_` (boxes), `USP_` (spheres), `UCP_` (capsules)
- Attachment Sockets: Empties named `SOCKET_<Name>`
- Textures: `T_<Surface>_BC` (Base Color), `T_<Surface>_ORM` (R=AO, G=Roughness, B=Metallic), `T_<Surface>_N` (Normal), `T_<Surface>_E` (Emissive)
- Materials: `M_<MasterName>`, `MI_<SurfaceName>`

## Export & Partial Re-Import Workflow

1. **Pre-export audit in Blender**:
   - Apply transforms, triangulate on export (`use_triangles=True`, `use_tspace=True`), smoothing `FACE`.
   - Run `blender-asset-qa` (`qa_check.py`) when available to catch z-fighting, flipped normals, detached parts, and missing UVs.
   - Pack textures (`bpy.ops.file.pack_all()`) and save `.blend` in `Source/Blender/`.
2. **Export via script**:
   ```powershell
   & "<blender.exe>" --background --factory-startup --python-exit-code 1 `
     --python .agents/skills/live-scene-ue5/scripts/blender_export_ue5.py -- `
     --blend scenes/<scene>/Source/Blender/hero.blend `
     --out-dir scenes/<scene>/Source/Exports `
     --format fbx --strict-qa --manifest scenes/<scene>/Source/Exports/manifest.json
   ```
3. **Partial asset modification & re-import**:
   - Edit ONLY the owning `.blend` (or pass `--objects SM_ChangedAsset` to `blender_export_ue5.py`).
   - Run `scripts/ue5_import_and_materials.py` with a targeted job JSON listing only the updated FBX/texture (`replace_existing=True`).
   - UE5 updates the existing `/Game/Assets/Meshes/SM_ChangedAsset` in-place, preserving all placed Actor transforms and material overrides in the level.

## Collision Strategy for Walkable Architecture
- Simple props / rocks: `auto_generate_collision=True` or authored `UCX_*` hulls.
- Walkable bridges, stairs, pavilions, and courtyards with open doorways: set `complex_as_simple=True` (`CTF_USE_COMPLEX_AS_SIMPLE`) in the import job OR author clean `UBX_`/`UCX_` slabs leaving doorways open so the Walk pawn never collides with an invisible convex hull blocking an archway!

## Common Failure Modes
- **Invisible wall across doorways**: Auto convex collision wraps an entire pavilion. Fix by setting `complex_as_simple=True` on walkable architecture or authoring per-wall `UBX_*` colliders.
- **100× tiny or giant mesh**: Exported without `apply_scale_options='FBX_SCALE_UNITS'` or with scene `scale_length != 1.0`.
- **Inverted lighting on bevels/bricks**: Double-flipped normal green channel (baked DirectX AND ticked `flip_green_channel=True`). Verify with grazing sunlight on a brick or relief test.
