# Environment & Compatibility

## Responsibility
Detect actual hardware, Blender, Unreal Engine 5 installations, plugins, and Visual Studio / Windows SDK toolchains before starting production. Never hardcode absolute install paths or assume plugins exist.

## When to Use
- At the start of every new scene or machine migration (Stage 2).
- Whenever UE5 Editor, UAT Cook, or C++ UBT fails with toolchain, DDC, or plugin errors.

## Execution Steps

1. Run the reusable environment detector:
   ```powershell
   python .agents/skills/live-scene-ue5/scripts/env_check.py --require-ue --require-blender --out scenes/<scene>/env_report.json
   ```
2. Record the verified facts in `PROGRESS.md`:
   - OS version, CPU, GPU model, driver version, **dedicated VRAM** (`nvidia-smi` MiB, not WMI's 4 GB capped `AdapterRAM`), system RAM, free disk space.
   - Exact UE5 version from `Engine/Build/Build.version` (major.minor.patch + changelist) and installation root.
   - Available binaries: `UnrealEditor.exe`, `UnrealEditor-Cmd.exe`, `RunUAT.bat`, `Build.bat`, `UnrealGame.exe`, `UnrealGame-Win64-Shipping.exe`.
   - Verified plugins (`PythonScriptPlugin`, `EditorScriptingUtilities`, `EnhancedInput`, `Water`, `PCG`, `Niagara`, `Interchange`, `MovieRenderPipeline`, `ModelingToolsEditorMode`, `BlueprintToolsets`, `DLSS`).
   - Exact Blender path and version.
3. Choose the runtime build route based on `cpp_toolchain_compat`:
   - **`blueprint_only_zero_compiler`**: Uses precompiled `UnrealGame.exe` / `UnrealGame-Win64-Shipping.exe` + programmatically built Blueprints (`scripts/ue5_build_explorer_bp.py`). Works even if Visual Studio is missing or out of date.
   - **`cpp_or_blueprint`**: Available when installed MSVC passes `Engine/Config/Windows/Windows_SDK.json` (`>= MinimumVisualCppVersion` and not in `BannedVisualCppVersions`) and Windows SDK is `>= MinVersion`.

## Verified UE 5.9 + Windows Rules (Empirically Tested)

1. **Forward slashes in `-ExecutePythonScript=`**: UE5's Python script path parser interprets Windows backslashes (`\r`, `\u`, `\t`) as escape characters (for example `\real-time` -> CR, `\ue5` -> Unicode `\u00e5`). Always pass POSIX forward slashes (`C:/Users/.../script.py`), which `scripts/ue5_runner.py` enforces automatically.
2. **Chinese & space paths**: Verified working on `C:\Users\尹思源\real-time running 3D scene\...` when:
   - CLI paths are properly quoted.
   - `DefaultEngine.ini` quotes `%GAMEDIR%`: `Path="%GAMEDIR%DerivedDataCache"` (unquoted paths truncate at the first space!).
3. **UE 5.9 ZenServer / DDC fallback**: If Local ZenServer (`http://[::1]:8558`) is unreachable or times out, configure a project-local FileSystem DDC in `Config/DefaultEngine.ini`:
   ```ini
   [DerivedDataCacheGraphs]
   Installed=(ProjectPak, InstalledProjectPak, EnginePak=InstalledEnginePak, EnterprisePak, Local(DeprecationWarning=false))
   Default=(ProjectPak, EnginePak, Local(DeprecationWarning=false))

   [DerivedDataCacheStores]
   Local=(Type=FileSystem, UnusedFileAge=34, PromptIfMissing=false, Path="%GAMEDIR%DerivedDataCache", EnvPathOverride=UE-LocalDataCachePath, CommandLineOverride=LocalDataCachePath, DeprecationWarning=false)
   ```
   And set `bUseZenStore=False` and `bUseIoStore=False` under `[/Script/UnrealEd.ProjectPackagingSettings]` in `Config/DefaultGame.ini` so `RunUAT BuildCookRun` cooks to `Saved/Cooked/Windows` and packs `.pak` offline without ZenServer.
4. **Bundled .NET runtime**: Do not invoke `UnrealBuildTool.exe` directly when system `.NET` is older than UE's required version (UE 5.9 requires `.NET 10.0`). Always invoke `RunUAT.bat` or `Build.bat`, which automatically use `Engine/Binaries/ThirdParty/DotNet/`.
5. **MSVC version gating**: UE 5.9 bans MSVC `14.40.0–14.43.99999` (VS 2022 17.10–17.13) and requires VS 2022 `17.14+` (`14.44.35211+`) or VS 2026 (`14.50.35723+`). Never bypass or edit `Engine/Config/Windows/Windows_SDK.json`. If C++ compilation is required on an outdated VS machine, inform the user and request permission before updating Visual Studio.
6. **Material compilation requires GPU RHI**: `MaterialEditingLibrary.recompile_material()` fails under `-NullRHI`. Always pass `--gpu` (`-RenderOffScreen`) to `scripts/ue5_runner.py` when creating/compiling materials or capturing editor renders.

## Reference Baseline Hardware vs. Adaptive Scaling

- Initial reference laptop verified: Intel Core i7-13620H, NVIDIA GeForce RTX 4060 Laptop GPU (8188 MiB VRAM), 16 GB RAM, Windows 11.
- Adapt texture pools, screen percentage, shadow resolution, and Lumen/VSM defaults automatically to whatever GPU/VRAM `env_check.py` reports on future machines.

## Failure Modes & Acceptance
- **Missing UE5 or Blender**: Complete non-dependent stages (reference analysis, Blender-only assets, specs), report exact install requirements, and mark UE5-dependent steps as unverified.
- **Pass gate**: `env_report.json` written with exit code 0, UE5 version & plugins confirmed, runtime route (`blueprint_only_zero_compiler` vs. `cpp_or_blueprint`) selected and logged.
