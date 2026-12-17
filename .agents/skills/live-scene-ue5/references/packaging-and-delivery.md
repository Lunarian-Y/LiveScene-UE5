# Windows Standalone Packaging & Offline Delivery

## Responsibility
Package a self-contained, offline-runnable Windows `.exe` via Unreal Automation Tool (`RunUAT.bat BuildCookRun`), assemble the complete editable source + review package, and verify every launch requirement from the actual delivery directory.

## Verified UE 5.9 Windows Packaging Pipeline

1. **Pre-package config audit** (`Config/DefaultEngine.ini` & `Config/DefaultGame.ini`):
   - `GameDefaultMap` points to the exact production map (e.g. `/Game/Maps/L_Main`).
   - `GlobalDefaultGameMode` points to the compiled runtime GameMode (e.g. `/Game/Blueprints/BP_LiveSceneGameMode.BP_LiveSceneGameMode_C`).
   - `bUseZenStore=False` and `bUseIoStore=False` in `DefaultGame.ini` when offline local cooking without ZenServer is desired.
   - `+MapsToCook=(FilePath="/Game/Maps/L_Main")` explicitly lists all maps (plus any dynamically loaded assets via `DirectoriesToAlwaysCook`).
   - Editor-only plugins (`PythonScriptPlugin`, `EditorScriptingUtilities`, `ModelingToolsEditorMode`) have `"TargetAllowList": ["Editor"]` in `.uproject`.
   - Project-local FileSystem DDC path is quoted: `Path="%GAMEDIR%DerivedDataCache"`.
2. **Package with staged protection**:
   ```powershell
   # Development build (diagnostics, CsvProfiler, Shot/Stat verification):
   python .agents/skills/live-scene-ue5/scripts/package_windows.py `
     --uproject scenes/<scene>/Source/Unreal/<Proj>.uproject `
     --out-dir scenes/<scene>/Windows_Dev `
     --config Development `
     --log-out scenes/<scene>/Review/package_dev.log

   # Shipping build (lean final user delivery, no dev overlays/cheats):
   python .agents/skills/live-scene-ue5/scripts/package_windows.py `
     --uproject scenes/<scene>/Source/Unreal/<Proj>.uproject `
     --out-dir scenes/<scene>/Windows `
     --config Shipping `
     --log-out scenes/<scene>/Review/package_shipping.log
   ```
   Pass `--build-cpp` **only** for C++ projects on machines where `env_check.py` confirmed a valid MSVC toolchain.

## Standard Delivery Folder Layout

```text
<ProjectName>/
├── Windows/
│   ├── <ProjectName>.exe        # Primary offline launcher
│   ├── Engine/                  # Required UE5 runtime dependencies
│   └── <ProjectName>/           # Cooked .pak, config, binaries
├── Source/
│   ├── Unreal/                  # <ProjectName>.uproject, Config/, Content/, [Source/], [Plugins/]
│   ├── Blender/                 # Packed editable .blend master files
│   ├── Textures/                # Authoritative PNG/EXR source textures
│   └── Scripts/                 # Reproducible Blender & UE5 automation scripts
├── Review/
│   ├── Screenshots/             # Real-time runtime stills from packaged build
│   ├── Performance/             # CsvProfiler JSON/CSV reports & hardware notes
│   └── 验收报告.md               # Honest QA & performance acceptance report
├── ASSET_MANIFEST.json
├── PROGRESS.md
└── README.md                    # Exact launch path, controls, hardware notes
```

- Strip regenerable caches (`Intermediate/`, `DerivedDataCache/`, `Saved/Logs/`, `Saved/Cooked/`) when archiving source distributions, while keeping every required `.uproject`, `Config/`, `Content/`, `.blend`, texture, and runtime dependency in `Windows/`.
- **Never** deliver a bare `.exe` detached from its `Engine/` and `<ProjectName>/Content/Paks/` sibling folders.

## Publish and compare a candidate

- Use a dedicated destination. The packager checks the launcher, game binary, PAK, engine DLLs and UAT diagnostics. It retains a preceding directory as `previous_build`. Keep the validated copy until the replacement has passed a cold launch and relaunch. If the rename fails, check the restored path and hash before retrying.
- Write launch instructions and capture actual runtime PNGs before checking the delivery tree. With Python and Pillow installed, run the following from the repository root, with `$r` set to the scene directory and `$s` to the skill scripts directory.

```powershell
python "$s/verify_delivery.py" --delivery-dir "$r" --out "$r/Review/candidate.json"
if ($LASTEXITCODE) { throw 'Inspect candidate.json' }
$report = Get-Content "$r/Review/candidate.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$report.runtime_sha256 | ConvertTo-Json | Set-Content "$r/Review/candidate-hashes.json" -Encoding UTF8
```

- After independent launch and inspection, retain this inventory with its build. Recheck that same build with `--hashes "$r/Review/candidate-hashes.json"`. Compare the full set of relative filenames and digests. A shared launcher can have identical bytes across different scenes.
- For a runtime ZIP, stream files in chunks, keep local PDBs and Saved data out, and include the README. Read the archive back before replacing the previous ZIP. Check all extracted files against the verified inventory and compare the README separately. Test that extraction from a clean directory can launch. Keep editable sources available separately.
- A successful file check establishes structure and basic signatures. It cannot verify map contents, valid cooked assets, or offline behavior. Mark offline operation untested unless exercised without connectivity. Do not change system network settings without permission.

## 10-Point Offline Delivery Acceptance Gate

Run `scripts/verify_delivery.py` and launch `Windows/<ProjectName>.exe` directly from the delivery folder:
1. Launches cleanly from the delivery directory (or freshly extracted archive).
2. Runs **without** opening UE5 Editor.
3. Loads directly into the production map (no blank/template map).
4. Starts at the exact canonical **Home** camera pose and FOV.
5. All meshes, PBR materials, textures, and lighting render intact (no missing checkerboards, no black scene).
6. Environmental motion (water ripples, foliage sway, ambient FX) runs smoothly.
7. Real keyboard & mouse navigation (`WASD`, mouse look, `F/G/O/P`, `1-5`, `Home`) works cleanly.
8. Quality switching, motion pause, HUD toggle, and `Esc` exit work cleanly.
9. Runs fully **offline** with zero external network dependencies.
10. Reopening `Source/Unreal/<ProjectName>.uproject` and `Source/Blender/*.blend` succeeds cleanly for future edits.
