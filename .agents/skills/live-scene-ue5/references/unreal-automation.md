# Unreal Engine 5 Automation Architecture

## Responsibility
Establish clean boundaries between System Python, Blender Python, UE5 Editor Python, UE5 Blueprints, and UE5 C++ so every build step is reproducible, non-destructive, and valid in packaged Windows builds.

## Five-Layer Responsibility Split

| Runtime Layer | What It Owns | Hard Boundary |
| --- | --- | --- |
| **1. System Python** | Environment discovery (`env_check.py`), orchestration (`ue5_runner.py`), texture generation (`PIL`/`numpy`), UAT packaging (`package_windows.py`), Win32 input & perf verification (`ue5_capture_and_perf.py`), delivery checks | Never hand-craft fake `.uasset` or `.umap` binary files |
| **2. Blender Python (`bpy`)** | Parametric/procedural & refined modeling, UV unwrap, baking, QA checks, `.blend` saving, FBX/GLB export | Owns source geometry, never UE5 level assembly |
| **3. UE5 Editor Python (`unreal`)** | Batch/partial asset import, Texture2D flags, Master Material & Material Instance creation, level spawning/lighting/saving, Blueprint creation/wiring/compilation | **Editor-only!** Never exists in packaged Windows builds (`TargetAllowList: ["Editor"]`) |
| **4. UE5 Runtime Blueprints** | Packaged explorer pawn (`BP_LiveScenePawn`), `BP_LiveSceneGameMode`, camera presets, mode switching, input handling, quality/pause/quit controls | Must compile cleanly with zero errors before cooking |
| **5. UE5 Runtime C++ (Optional)** | High-frequency custom runtime systems or complex pawn controllers (`assets/cpp_runtime_template/`) | Only use when `env_check.py` confirms a UE-compatible MSVC + Windows SDK toolchain |

## Verified UE 5.9 Editor Python APIs

Empirically verified on UE 5.9.0 (Python 3.13.17):

- **Subsystems**:
  - `unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)` — `new_level`, `load_level`, `save_current_level`
  - `unreal.get_editor_subsystem(unreal.EditorActorSubsystem)` — `spawn_actor_from_object`, `spawn_actor_from_class`, `get_all_level_actors`, `destroy_actor`
  - `unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)` — LOD counts, vertex counts, collision setup
  - `unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)` — **EngineSubsystem** (not EditorSubsystem!) for Blueprint component manipulation
- **Assets & Materials**:
  - `unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])` — automated FBX/GLB/PNG import with `replace_existing=True`
  - `unreal.EditorAssetLibrary` — `load_asset`, `does_asset_exist`, `delete_asset`, `save_loaded_asset`, `save_directory`
  - `unreal.MaterialEditingLibrary` — `create_material_expression`, `connect_material_expressions`, `connect_material_property`, `recompile_material`, `set_material_instance_parent`, `set_material_instance_*_parameter_value`
- **Programmatic Blueprint Authoring (UE 5.9)**:
  - `unreal.BlueprintEditorLibrary`: `create_blueprint_asset_with_parent`, `add_member_variable`, `add_event_override(bp, name, unreal.IntPoint(x, y))`, `create_entry_point`, `create_node_from_reference(graph, ref, unreal.Vector2D(x, y))`, `find_references_for_palette_entry`, `find_event_graph`, `find_execute_pin`, `find_then_pin`, `find_input_pin`, `find_output_pin`, `list_all_pins`, `compile_blueprint`
  - `unreal.BlueprintGraphPin`: `try_create_connection(other)`, `set_pin_value(val)`, `get_pin_name()`, `break_pin_links()`
  - `unreal.BlueprintDslToolset` (when `BlueprintToolsets` plugin is loaded): transactional `Read`/`Write`/`Edit`/`Docs`/`Schema` DSL for Blueprint graphs.

## Executing UE5 Editor Python Safely

Always invoke via `scripts/ue5_runner.py`:

```powershell
# Fast headless data/BP/level operations (no material compile):
python .agents/skills/live-scene-ue5/scripts/ue5_runner.py `
  --uproject scenes/<scene>/Source/Unreal/<Proj>.uproject `
  --script scenes/<scene>/Source/Scripts/build_level.py `
  --ddc scenes/<scene>/Source/Unreal/DerivedDataCache

# GPU offscreen operations (REQUIRED for MaterialEditingLibrary.recompile_material):
python .agents/skills/live-scene-ue5/scripts/ue5_runner.py --gpu `
  --uproject scenes/<scene>/Source/Unreal/<Proj>.uproject `
  --script .agents/skills/live-scene-ue5/scripts/ue5_import_and_materials.py
```

## Idempotency & Safety Rules
- Split rebuilds into repackaging, asset reimport, controller regeneration and procedural remodeling. Run only the requested path. A package-only run needs the existing Unreal project and its packaging toolchain. Protect hand-edited Blender data from regeneration.
- Before reimport, record the effective map override, project default, Pawn, HUD and texture references. Preserve these through assembly. For a new controller, save the assets first, then select them deliberately. Reopen in a fresh editor process and verify the class paths, atlas references, collision count and relevant material assignments. Investigate unexpected differences between the level override and project default.
- Connect typed Blueprint pins before assigning wildcard constants. Check connection and value-setting results. Send scalability commands as sequential nodes and inspect each applied group in a Development log.
- Save levels after all overrides. A copy saved before the last material edit can still load the previous look. Emit a task-specific success marker after saving, then verify the saved asset from a new process. Check only the current job log.
- Make level-assembly scripts idempotent: delete or update tagged/labeled actors rather than duplicating actors on every re-run.
- Check `exit_code == 0` AND inspect `diagnostics.errors` in `ue5_runner.py` output. UE5 sometimes exits `0` despite asset warnings; treat `LogPython: Error` and `Fatal error` as hard failures.
- Keep `PythonScriptPlugin` and `EditorScriptingUtilities` scoped to `"TargetAllowList": ["Editor"]` in `.uproject` so packaging does not pull editor-only Python binaries into `Windows/`.
