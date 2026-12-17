---
name: live-scene-ue5
description: Plan, build, refine, optimize, package or verify high-fidelity explorable 3D scenes for Unreal Engine 5 (UE5) on Windows desktop only. Use for scene briefs, concept art, free-roam environments, UE5 assets, lighting, performance and offline Windows builds. In this project, scene requests without a named platform default to UE5. Exclude web-only requests, standalone Blender edits and general engine Q&A.
---

# Live Scene UE5

**One runtime target: high-fidelity Windows desktop.** Use this same pipeline in briefs, diagrams, implementation and acceptance:

**Blender assets → Unreal Engine 5 rendering and navigation → offline Windows build (`.exe` with its runtime files).**

Include editable UE5 and Blender sources and review evidence with the build. A tool list, a previous workflow or an explicit exclusion of Three.js does not add a delivery target. Never offer, reserve, build or test a browser edition. Skip platform selection. For a brief or prompt rewrite, return the requested text without starting production.

## When to Use vs. Not Use

| User Request | Route To |
| --- | --- |
| UE5 / Unreal Engine 3D scene from concept art, text, or existing assets | **`live-scene-ue5`** |
| Standalone Windows desktop 3D showcase (`.exe`) with free roam & high fidelity | **`live-scene-ue5`** |
| Refine an asset, lighting, materials, camera, or performance in an existing UE5 project | **`live-scene-ue5`** |
| Audit, fix, cook, package, or verify offline launch of an existing UE5 project | **`live-scene-ue5`** |
| Explorable scene with no platform specified or mixed tool references | `live-scene-ue5` for Windows only |
| Browser-only scene | Outside this project's scope |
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

For a new scene, follow the stages below. For a continuation, read the named scene's current brief, progress, asset manifest and latest acceptance record first. Identify the last working package by its payload hashes and the active map, Pawn and HUD by reopening the project. Resume at the first unverified change. Keep experiments in a copy and preserve hand edits. Use only affected stages for targeted work.

1. **Parse brief & run environment check**: Run `scripts/env_check.py` to detect hardware, UE5 version, plugins, Blender version, and MSVC/WinSDK compatibility against UE's `Windows_SDK.json`.
2. **Analyze references**. Open every original. For paired exterior and interior views, establish one connected plan with separate cameras, shared landmarks and a traversable route. Record measured framing, inferred depth, occlusion conflicts and the Home reset behavior.
3. **Bootstrap project & checkpoint**: Run `scripts/init_ue5_project.py` to create the workspace layout, `.uproject`, verified `Config/*.ini` (including quoted scene-local FileSystem DDC and `bUseZenStore=False` for reliable offline Cook), `PROGRESS.md`, and `ASSET_MANIFEST.json`.
4. **Prototype risky links early**: Verify Blender-to-UE5 import scale (`1m -> 100cm`), normal green channel, material compilation (`-RenderOffScreen`, never `-NullRHI`), Blueprint compilation, and packaging before bulk asset work.
5. **Blockout & traversal test**: Validate silhouette, projected subject size at Home, and walkable clearances before surface detailing.
6. **Author & export Blender assets**: Build Hero -> Secondary -> Background assets in metric scale (`-Y` forward, bottom-center pivot), run Blender QA, pack `.blend`, and export via `scripts/blender_export_ue5.py`.
7. **Import, shade & assemble in UE5**: Run `scripts/ue5_import_and_materials.py` (GPU mode) to import assets, configure sRGB/ORM/DirectX normals, wire Master Materials & Material Instances, and assemble the level with Movable Lumen/VSM lights, SkyAtmosphere, Volumetric Fog, foliage, water, and staggered ambient motion.
8. **Build navigation**. Keep a working custom controller. For a new one, extend the Blueprint scaffold or use the C++ template with a compatible toolchain. Implement the requested modes and contextual guide in the game. [Verify actual movement, transitions and HUD state](references/camera-and-navigation.md) before advertising controls.
9. **Multi-angle visual QA & iteration**: Capture and inspect Home, front, left/right oblique, rear, aerial, low-angle, close-up hero, junctions, water/foliage, and traversal views. Fix root causes in the owning source and re-verify.
10. **Profile and compare**. Use a Development build, timestamps and [matched routes](references/performance-and-scalability.md). Validate the applied settings, camera and coverage before calculating steady-state statistics. Keep the baseline when quality or measurement uncertainty outweighs a candidate's gain.
11. **Reopen check, Windows packaging & offline delivery test**: Reopen the `.uproject` and `.blend` sources, package via `scripts/package_windows.py` (Development for diagnostics; Shipping for final delivery when applicable), verify the delivery layout with `scripts/verify_delivery.py`, and launch the packaged `.exe` offline with real keyboard/mouse input checks.

## Automation and evidence

Use a fresh output path per run. Check the command result and reopen the written files. Before cooking, compare the saved level's effective GameMode, Pawn and HUD with the intended versions. After cooking, test the exact package to be delivered. Record what was tested separately for Development, Shipping, archive extraction and physical offline operation.

- `scripts/env_check.py`: Auto-detects OS, CPU/GPU/VRAM/RAM/Disk, Blender, UE5 installations, plugins, and MSVC/WinSDK compatibility.
- `scripts/ue5_runner.py`: Safe `UnrealEditor-Cmd.exe` runner converting `-ExecutePythonScript` to forward slashes (prevents UE `\r`/`\u` escape bugs), routing scene-local DDC, and extracting structured log errors.
- `scripts/init_ue5_project.py`: Scaffolds scene folders, `.uproject`, verified `DefaultEngine/Game/Input/Scalability.ini`, `PROGRESS.md`, and `ASSET_MANIFEST.json`.
- `scripts/blender_export_ue5.py`: Headless Blender asset audit + standardized metric-to-cm FBX/GLB exporter with `UCX_*` collision bundling and manifest output.
- `scripts/ue5_import_and_materials.py`: UE5 Editor Python batch/partial importer, texture channel configurator, PBR & Water Master Material builder, and Material Instance updater.
- `scripts/ue5_build_explorer_bp.py` creates a DefaultPawn and GameMode at unused asset paths. G and O jump to viewpoints. Implement grounded walking, continuous orbit, tour, manual handoff and help separately.
- `scripts/package_windows.py` stages a Windows build, checks diagnostics and runtime files, and retains the preceding directory in `previous_build`.
- `scripts/ue5_capture_and_perf.py` exercises Win32 input and captures screenshots. Use `--profile` separately to obtain a startup CSV from the same launch. Inspect motion and framing yourself.
- `scripts/verify_delivery.py` checks files and reports SHA-256 for the runtime. Use `--hashes` with a previously verified inventory to detect changed files. Follow with the [standalone acceptance checks](references/packaging-and-delivery.md).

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
