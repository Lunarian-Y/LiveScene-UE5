# Production Workflow (Modes A–G & 21 Stages)

## Responsibility
Provide a repeatable, gated production sequence from initial brief to offline Windows delivery, with explicit stage inputs, outputs, pass criteria, and failure recovery.

## Mode Selection Matrix

| Mode | Goal | Required Stages | Typically Omitted (Document Reason) |
| --- | --- | --- | --- |
| **A** | Concept-art new scene | All 1–21 | None (skip Tripo if no organic sculpture needed) |
| **B** | Text-driven original scene | 1–2, 4–21 (lightweight Stage 3 mood sheet) | Reference overlay comparison |
| **C** | Assemble user models/materials | 1–2, 4–5, 10–21 | Blender hero modeling (audit & fix supplied assets only) |
| **D** | Targeted UE5 refinement | 1–2, reproduce defect, targeted edit, 15–16, 18–21 | Full blockout/rebuild |
| **E** | Performance optimization | 1–2, baseline capture, bottleneck fix, 15–21 | Asset redesign unless poly/draw-call bound |
| **F** | Project audit, fix & package | 1–2, 18–21 (+ targeted defect fix) | Modeling & lookdev |
| **G** | Asset migration (user-named) | 1–2, 4–5, asset conversion, 10–21 | Unrelated scene stages |

## 21-Stage Execution Gate Table

| Stage | Input | Action | Output | Pass Gate | On Failure |
| --- | --- | --- | --- | --- | --- |
| 1. Requirements | User prompt, refs, constraints | Record mode, exploration bounds, target hardware and reset semantics for the high-fidelity Windows desktop build | Brief summary in `PROGRESS.md` | One UE5 runtime target, bounded scope | Clarify unresolved scene constraints before irreversible work |
| 2. Environment | Local machine | Run `scripts/env_check.py` | `env_report.json` | UE5 + Blender + GPU/VRAM + runtime mode verified | Report missing tools; execute offline-safe subset |
| 3. Reference Analysis | Concept art / style refs | Measure aspect, horizon, massing, light, palette | Reference table in `PROGRESS.md` | Measurements separated from estimates | Clarify primary reference if images conflict |
| 4. Spatial Layout | Reference / brief | Define metric dimensions, walkway widths, eye height (168 cm), clearances | Scale plan & `ASSET_MANIFEST.json` | Human scale & traversal clearances coherent | Adjust proportions before modeling |
| 5. Tech Prototype | Target UE5 + Blender | Test 1 mesh export/import, PBR material compile, BP compile, packaging | Verified pipeline notes | Zero silent scale/normal/DDC/cook errors | Switch route (e.g. FBX over GLB, BP over C++) |
| 6. Blockout & Traversal | Scale plan | Place neutral greybox in UE5; check Home & walk/fly routes | Blockout screenshots | Silhouette & sightlines pass at Home & rear | Fix massing before adding detail |
| 7. Architecture & Terrain | Approved blockout | Model real openings, wall depth, roofs, stairs, bridges, terrain contact in Blender | Packed `.blend` + exported FBX | Passes Blender QA; zero floating/gaps | Fix geometry in Blender source |
| 8. Hero Assets | Hero list | Detailed modeling/sculpting (optional Tripo with user consent -> Blender cleanup) | Hero `.blend` + neutral/final renders | Passes isolated & in-scene multi-angle QA | Refine silhouette/anatomy before texturing |
| 9. Secondary & Dressing | Main structures | Add structural fittings, railings, lanterns, rocks, props, framing details | Dressing `.blend` + exports | Supports narrative without blocking Home or paths | Prune clutter blocking sightlines |
| 10. Materials & Textures | UV'd meshes | Author PBR textures (BC/ORM/Normal); wire Master Materials & Material Instances | Compiled `M_*` / `MI_*` | Correct sRGB/linear/DirectX normal, no UV stretch | Fix UV/normal green channel & re-import |
| 11. Lighting & Atmosphere | Lit level | Configure Movable Sun, SkyLight, SkyAtmosphere, Fog, Clouds, PostProcess exposure | Balanced lighting pass | Readable shadows, no clipped highlights, aerial depth | Isolate lights one by one; clamp exposure |
| 12. Foliage, Water & FX | Environment | Add 3D botanical trees/foliage, water surface/ripples/shore, Niagara/ambient FX | Dynamic environment elements | No card/balloon trees; clean shore contact | Replace flat cards; adjust water normals/foam |
| 13. Motion & Animation | Dynamic elements | Drive wind, ripples, drifting particles, animated props with varied rhythms | Real-time motion in level | Smooth loops, distinct frequencies, no clipping | Desynchronize phases; verify shadow stability |
| 14. Camera & Navigation | Assembled level | Wire the active Pawn, mode transitions and requested HUD | Compiled controller and bindings | Input moves the camera as advertised and hints follow mode changes | Check focus, possession, typed pins and collision |
| 15. Multi-Angle Visual QA | Running build | Open the actual stills and watch the connecting route | `Review/Screenshots/*.png` + notes | Framing, geometry, materials and lighting hold up during movement | Log defects with view and owning source |
| 16. Iterative Revision | QA defect list | Edit owning Blender/UE5 source, re-export/re-import, rebuild, re-inspect | Updated stills & diff notes | Reported view + adjacent view both pass | Roll back regression; isolate single change |
| 17. Performance & Tuning | Clean visual build | Run `scripts/ue5_capture_and_perf.py`; profile GPU/CPU/VRAM; optimize bottleneck | `Review/Performance/*.json` | Meets hardware-appropriate FPS/frame-time targets | Offer explicit quality-vs-FPS tradeoffs |
| 18. Reopen & Integrity | Edited project | Reopen changed sources and compare asset counts, dimensions, materials, collision, controller and HUD | Fresh readback | Map and effective runtime classes match the intended version | Fix the owning source or generator before cooking |
| 19. Windows Packaging | Verified project | Run `scripts/package_windows.py` (Development, then Shipping when applicable) | Staged `Windows/<Project>.exe` | Exit 0, zero cook errors, `.pak` intact | Inspect cook log; never overwrite last good build |
| 20. Delivery Verification | Runtime, sources, launch instructions and screenshots | Run `scripts/verify_delivery.py`, check hashes, then launch and retest after extraction | File report and runtime capture | Record each [delivery check](packaging-and-delivery.md) independently | Fix the failing layer and retest the actual copy |
| 21. Final Handoff | Verified package | Write `README.md`, `Review/验收报告.md`, update `PROGRESS.md` | Complete delivery directory | Every reported artifact exists & verified | Mark any unverified items explicitly |

## Mode D/E/F Protection Rules
- Always reproduce the reported issue on the existing build before editing anything.
- Record a git status / backup snapshot of modified source files.
- Never overwrite unrelated assets, cameras, or input bindings.
