---
name: live-scene-ue5
description: Build, refine, optimize, package, or verify high-quality real-time explorable 3D scenes in Unreal Engine 5 for standalone Windows delivery, using Blender for editable source assets, optional Tripo for complex organic hero models, UE5 Editor Python for automation, and Blueprint/C++ for runtime navigation. Trigger when the user asks for an Unreal Engine or UE5 3D scene, high-fidelity Windows native 3D showcase/exe, UE5 environment creation from concept art or text, UE5 asset/lighting refinement, UE5 performance optimization, or UE5 Windows packaging and offline delivery verification. Do NOT trigger for HTML/Three.js/WebGL browser scenes (use live-scene), standalone Blender-only edits (use blender-*), or pure conceptual UE5 Q&A with no build, edit, or verification task.
---

# Live Scene UE5

Autonomously design, build, refine, optimize, package, and verify high-quality real-time 3D environments in **Unreal Engine 5** delivered as an offline standalone **Windows `.exe`** plus full editable **UE5 + Blender** source projects.

## When to Use vs. Not Use

| User Request | Route To |
| --- | --- |
| UE5 / Unreal Engine 3D scene from concept art, text, or existing assets | **`live-scene-ue5`** |
| Standalone Windows desktop 3D showcase (`.exe`) with free roam & high fidelity | **`live-scene-ue5`** |
| Refine an asset, lighting, materials, camera, or performance in an existing UE5 project | **`live-scene-ue5`** |
| Audit, fix, cook, package, or verify offline launch of an existing UE5 project | **`live-scene-ue5`** |
| Browser / WebGL / Three.js / single-file HTML 3D scene | `live-scene` (do not route here) |
| Pure Blender modeling/sculpting/export with no UE5 scene assembly | `blender-core` / `blender-*` |
| Pure conceptual UE5 API or workflow Q&A with no project execution | Answer directly |

## Supported Production Modes

Identify the mode before touching files:

- **A — Reference-Driven New Scene**: Single or multi-image concept art is the primary visual authority.
- **B — Text-Driven Original Scene**: Establish art direction, scale metrics, and lighting mood explicitly.
- **C — Asset Assembly**: Assemble user-supplied meshes/textures into a coherent UE5 world.
- **D — Targeted Refinement**: Reproduce the reported defect on the current build first, locate the owning source file, and protect unrelated work.
- **E — Performance Optimization**: Capture an apples-to-apples baseline before editing; never silently drop resolution, features, or key assets.
- **F — Audit, Fix & Windows Packaging**: Diagnose cook/package/runtime faults and verify offline `.exe` launch.
- **G — Cross-Project Asset Migration**: Only when the user explicitly names a source project.

## Core Execution & Quality Principles

1. **Workspace isolation**: In this repository, keep all generated files, caches, screenshots, logs, and packaged builds inside `scenes/<scene-name>/`. Never read or copy other folders in `scenes/` unless explicitly instructed. Never modify `.agents/skills/` unless the user explicitly asks to improve the skill.
2. **Real 3D space**: Every explorable area must hold up from front, oblique, side, back, aerial, low-angle, and close-up inspection. Model real wall thickness, window/door openings, eave undersides, foundations, bridge piers, and terrain transitions. Never deliver raw primitives or flat background cutouts as hero architecture.
3. **Single source of truth**:
   - **Blender** owns editable hero/secondary geometry, UVs, collision proxies (`UCX_*`), baking, and skeletal/keyframe sources (saved as packed `.blend`).
   - **Tripo** (optional, requires explicit user confirmation before any upload or credit spend) assists complex organic hero sculptures, always followed by Blender inspection and cleanup.
   - **UE5** owns level assembly, Landscape/Foliage/PCG, Master Materials & Material Instances, Lumen/VSM lighting, Sky/Atmosphere/Volumetric Fog, Water/Niagara, runtime Blueprint/C++ explorer controls, and Windows packaging.
4. **Honest verification**: Never fabricate command outputs, APIs, plugins, or metrics. Editor success is not standalone delivery success. Code without errors is not visual QA. Always open and inspect actual runtime screenshots before claiming completion.
5. **Respect authorization boundaries**: Never push Git, publish publicly, upload private assets, install large system software, or execute billed Tripo calls without explicit user consent.
6. **Default priority order** (when unspecified by user): (1) Runnable program & core requirements -> (2) Concept fidelity & hero visual quality -> (3) 3D spatial integrity -> (4) Close-up asset craft -> (5) Lighting, PBR materials & motion -> (6) Runtime frame-time stability -> (7) Package size & load time.

## High-Level Production Pipeline

Run stages in order; document explicitly why any stage is omitted for smaller modes (D/E/F):

1. **Parse brief & run environment check**: Run `scripts/env_check.py` to detect hardware, UE5 version, plugins, Blender version, and MSVC/WinSDK compatibility against UE's `Windows_SDK.json`.
2. **Analyze reference & establish Home camera**: Measure aspect ratio, horizon, vanishing points, landmark framing, and light direction. Save one canonical **Home** camera definition and clarify whether `Home` resets camera only or also world time.
3. **Bootstrap project & checkpoint**: Run `scripts/init_ue5_project.py` to create the workspace layout, `.uproject`, verified `Config/*.ini` (including quoted scene-local FileSystem DDC and `bUseZenStore=False` for reliable offline Cook), `PROGRESS.md`, and `ASSET_MANIFEST.json`.
4. **Prototype risky links early**: Verify Blender-to-UE5 import scale (`1m -> 100cm`), normal green channel, material compilation (`-RenderOffScreen`, never `-NullRHI`), Blueprint compilation, and packaging before bulk asset work.
5. **Blockout & traversal test**: Validate silhouette, projected subject size at Home, and walkable clearances before surface detailing.
6. **Author & export Blender assets**: Build Hero -> Secondary -> Background assets in metric scale (`-Y` forward, bottom-center pivot), run Blender QA, pack `.blend`, and export via `scripts/blender_export_ue5.py`.
7. **Import, shade & assemble in UE5**: Run `scripts/ue5_import_and_materials.py` (GPU mode) to import assets, configure sRGB/ORM/DirectX normals, wire Master Materials & Material Instances, and assemble the level with Movable Lumen/VSM lights, SkyAtmosphere, Volumetric Fog, foliage, water, and staggered ambient motion.
8. **Build runtime explorer controls**: Run `scripts/ue5_build_explorer_bp.py` (zero-compiler Blueprint route) or compile the optional C++ runtime module (`assets/cpp_runtime_template/`) when a UE-compatible Visual Studio toolchain is verified.
9. **Multi-angle visual QA & iteration**: Capture and inspect Home, front, left/right oblique, rear, aerial, low-angle, close-up hero, junctions, water/foliage, and traversal views. Fix root causes in the owning source and re-verify.
10. **Performance profiling & optimization**: Measure Development build with `scripts/ue5_capture_and_perf.py` (warmed CsvProfiler mean FPS, mean/P95/P99 ms, hitches, VRAM, RAM) across Home, hero close-up, complex/water views, and traversal. Preserve quality parity on comparisons.
11. **Reopen check, Windows packaging & offline delivery test**: Reopen the `.uproject` and `.blend` sources, package via `scripts/package_windows.py` (Development for diagnostics; Shipping for final delivery when applicable), verify the delivery layout with `scripts/verify_delivery.py`, and launch the packaged `.exe` offline with real keyboard/mouse input checks.

## Verified Automation Scripts

All scripts live in `scripts/` and support parameterized paths, Chinese/space UTF-8 paths, and non-zero failure exit codes:

- `scripts/env_check.py`: Auto-detects OS, CPU/GPU/VRAM/RAM/Disk, Blender, UE5 installations, plugins, and MSVC/WinSDK compatibility.
- `scripts/ue5_runner.py`: Safe `UnrealEditor-Cmd.exe` runner converting `-ExecutePythonScript` to forward slashes (prevents UE `\r`/`\u` escape bugs), routing scene-local DDC, and extracting structured log errors.
- `scripts/init_ue5_project.py`: Scaffolds scene folders, `.uproject`, verified `DefaultEngine/Game/Input/Scalability.ini`, `PROGRESS.md`, and `ASSET_MANIFEST.json`.
- `scripts/blender_export_ue5.py`: Headless Blender asset audit + standardized metric-to-cm FBX/GLB exporter with `UCX_*` collision bundling and manifest output.
- `scripts/ue5_import_and_materials.py`: UE5 Editor Python batch/partial importer, texture channel configurator, PBR & Water Master Material builder, and Material Instance updater.
- `scripts/ue5_build_explorer_bp.py`: UE5 Editor Python programmatic Blueprint generator & compiler for `BP_LiveScenePawn` and `BP_LiveSceneGameMode` (Fly/Walk/Orbit/Tour, Presets `1-5`, `Home`, Speed/Sprint, Quality `F1-F4`, Pause `Space`, HUD `H`, `Esc` quit).
- `scripts/package_windows.py`: `RunUAT.bat BuildCookRun` packager with staged promotion (protects last known good `Windows/` build).
- `scripts/ue5_capture_and_perf.py`: Launches packaged `.exe`, drives real Win32 keyboard/mouse `SendInput`, captures DPI-aware screenshots, and parses UE5 CsvProfiler + VRAM/RAM metrics.
- `scripts/verify_delivery.py`: Audits final `Windows/`, `Source/`, `Review/`, `README.md`, `.pak` integrity, and SHA-256 manifest.

## Specialist References (Load On Demand)

Read only the references needed for the current stage:

- **Setup & Toolchains**: [environment-and-compatibility.md](references/environment-and-compatibility.md) — UE5/Blender discovery, UE 5.9 DDC/ZenStore/MSVC rules, Chinese & space path handling.
- **Visual Direction**: [reference-analysis.md](references/reference-analysis.md) — Concept art measurement vs. estimation, Blender-to-UE5 FOV conversion, canonical Home camera definition.
- **End-to-End Stages**: [production-workflow.md](references/production-workflow.md) — All 21 stages with inputs, actions, outputs, pass gates, and failure handling across Modes A–G.
- **Blender Handoff**: [blender-asset-pipeline.md](references/blender-asset-pipeline.md) — Coordinate contract, FBX vs. GLB/Interchange tradeoffs, `UCX_*` collision, re-import safety, Blender QA.
- **UE5 Automation**: [unreal-automation.md](references/unreal-automation.md) — Responsibility split across System/Blender/UE5 Editor Python, Blueprint Graph/DSL API, and C++ runtime.
- **3D Architecture**: [architecture-and-environment.md](references/architecture-and-environment.md) — Structural depth hierarchy, real openings, terrain seating, bridges, and multi-layer parallax.
- **Hero Craft**: [hero-assets-and-sculpture.md](references/hero-assets-and-sculpture.md) — Hero/Secondary/Background tiering, Tripo consent & Blender cleanup, neutral-clay & raking-light sculpture QA.
- **PBR Materials**: [materials-and-textures.md](references/materials-and-textures.md) — DirectX vs. OpenGL normals, ORM packing, texel density budgets, surface recipes (rock, wood, architecture, stylized).
- **Lighting & Atmosphere**: [lighting-and-atmosphere.md](references/lighting-and-atmosphere.md) — Movable Lumen/VSM rules, SkyAtmosphere, Volumetric Fog/Clouds, exposure discipline, Nanite/Lumen fallbacks.
- **Foliage & Terrain**: [foliage-and-landscape.md](references/foliage-and-landscape.md) — Landscape/Foliage/PCG, true 3D botanical kits vs. card/balloon traps, slope/altitude biome scattering.
- **Water & FX**: [water-and-effects.md](references/water-and-effects.md) — Water System vs. custom shader water, ripples/refraction/foam/waterfalls, Niagara spray/ambient FX.
- **Motion & Animation**: [animation-and-motion.md](references/animation-and-motion.md) — Physical motion sources, phase/frequency desynchronization, shader wind, Skeletal/Sequencer/Geometry Cache.
- **Camera & Navigation**: [camera-and-navigation.md](references/camera-and-navigation.md) — Fly/Walk/Orbit/Tour controls, collision & stair traversal, Home reset semantics, real Win32 input testing.
- **Performance & Scalability**: [performance-and-scalability.md](references/performance-and-scalability.md) — Hardware-adaptive targets, 4 quality tiers, CsvProfiler/Insights/VRAM measurement, honest A/B methodology.
- **Visual QA**: [visual-qa.md](references/visual-qa.md) — 14-view checklist, reference comparison overlays, temporal AA/Lumen tolerance, MRQ vs. real-time distinction.
- **Packaging & Delivery**: [packaging-and-delivery.md](references/packaging-and-delivery.md) — Development vs. Shipping RunUAT builds, delivery folder standard, 10-point offline launch acceptance.
- **Recovery & Troubleshooting**: [troubleshooting-and-recovery.md](references/troubleshooting-and-recovery.md) — `PROGRESS.md` checkpoint recovery, known UE5/Windows faults, rollback protection.
