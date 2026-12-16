# Interruption Recovery & Troubleshooting

## Responsibility
Make long multi-stage UE5 scene builds resilient to context compaction, session restarts, editor crashes, and cook/packaging failures—and document verified fixes for real UE5/Windows failure modes.

## Checkpoint & Context Recovery Protocol

Every scene maintains two concise, always-current files in the scene root:
- `PROGRESS.md` (human + agent recovery state: latest user request, completed stages, last known good build, exact commands, open issues, failed attempts, next step)
- `ASSET_MANIFEST.json` (machine-readable inventory: Home camera, coordinate contract, asset paths, materials, levels, last good build SHA-256)

**When resuming after an interruption or context reset**:
1. Read `PROGRESS.md` and `ASSET_MANIFEST.json` first.
2. Verify ground truth on disk (`.uproject`, `.blend`, `Content/`, `Windows/`, latest logs)—never trust stale memory over files on disk.
3. Resume from the exact unfinished stage. **Never** wipe or restart from scratch when working assets/builds already exist.
4. Preserve the last known good `Windows/` build (handled automatically by `scripts/package_windows.py`'s staged promotion).

## Verified UE 5.x + Windows Fault Playbook

| Symptom / Error | Root Cause | Verified Fix |
| --- | --- | --- |
| `Could not load Python file '...\real-time...\ue5...'` (`\r` or `å` garbage in path) | UE5 `-ExecutePythonScript=` parses `\` as C/Python escape sequences | Always pass POSIX forward slashes (`C:/...`); use `scripts/ue5_runner.py` |
| `ZenLocal: Readiness check failed ... Unable to use cache graph 'Installed'` | Local ZenServer (`[::1]:8558`) unreachable or timed out | Add `[DerivedDataCacheGraphs]` + quoted `[DerivedDataCacheStores] Local=(..., Path="%GAMEDIR%DerivedDataCache")` in `DefaultEngine.ini` |
| `LogZenStore: Warning: Zen project creation FAILED` during Cook | UE 5.9 defaults `bUseZenStore=True` in `BaseGame.ini` | Set `bUseZenStore=False` and `bUseIoStore=False` under `[/Script/UnrealEd.ProjectPackagingSettings]` in `DefaultGame.ini` |
| Folder truncated at space (e.g. `C:\Users\...\real-time`) | Unquoted `%GAMEDIR%` path in `DefaultEngine.ini` DDC store | Always wrap `Path="%GAMEDIR%DerivedDataCache"` in double quotes |
| `Cannot compile material ... this editor has no renderer` | Called `MaterialEditingLibrary.recompile_material()` under `-NullRHI` | Pass `--gpu` (`-RenderOffScreen`) to `scripts/ue5_runner.py` |
| Packaged scene renders completely black | `r.AllowStaticLighting=False` with `Stationary`/`Static` lights | Set every `DirectionalLight`, `SkyLight`, `PointLight`, `SpotLight` to `ComponentMobility.MOVABLE` and `atmosphere_sun_light=True` on Sun |
| `Visual Studio is installed, but is out of date` (Exit 6) | Installed MSVC (e.g. `14.40.33807`) is in UE's `BannedVisualCppVersions` | Use the verified zero-compiler **Blueprint runtime route**, or request user approval to update VS 2022 to `17.14+` (`MSVC 14.44.35211+`) |
| `You must install or update .NET to run this application` | Calling `UnrealBuildTool.exe` directly instead of `RunUAT.bat`/`Build.bat` | Always call `RunUAT.bat` or `Build.bat` so UE uses its bundled `Engine/Binaries/ThirdParty/DotNet/10.0` |
| `csv.Error: field larger than field limit` when parsing CsvProfiler | UE5 CSV header/metadata lines exceed Python's 128 KB default | Set `csv.field_size_limit(64 * 1024 * 1024)` (built into `scripts/ue5_capture_and_perf.py`) |
| Window screenshot crops/shifts on Windows 11 | Process not DPI-aware (`125%`/`150%` display scaling) | Call `SetProcessDpiAwarenessContext(-4)` and capture client rect or use UE5 `Shot`/`HighResShot` |
| `add_event_override() ... Cannot nativize 'Vector2D' as 'IntPoint'` | UE 5.9 `BlueprintEditorLibrary.add_event_override` expects `unreal.IntPoint` (while `create_node_from_reference` expects `unreal.Vector2D`) | Match exact struct type per API signature |
| Walk mode blocked by invisible wall at doorway/bridge | Auto-generated convex hull wraps open architecture | Set `complex_as_simple=True` (`CTF_USE_COMPLEX_AS_SIMPLE`) on walkable architectural meshes or author open `UBX_*` colliders |
| `Couldn't save package, filename is too long (>= 260)` during Cook | Deep workspace path + long Engine plugin asset paths (e.g. `Landmass`) exceed Windows `MAX_PATH` | Pass `-CookOutputDir=<scene>/_c/Windows` (must end with `/Windows` so both Cook and Stage resolve the exact same directory and include the Global Shader Library — built into `scripts/package_windows.py`) |
| `Failed to compile Material for platform PCD3D_SM6` on newly generated Master Material | `MaterialExpressionTextureSampleParameter2D` had no default `Texture2D` assigned before `recompile_material()` | Always assign a valid default `Texture2D` (or `/Engine/EngineResources/DefaultTexture` / `DefaultNormal`) on every texture parameter node |
| `Scalability.ini can only set ECVF_Scalability console variables` (handled ensure during Cook) | Putting non-scalability CVars like `r.DynamicGlobalIlluminationMethod` or `r.ReflectionMethod` in `DefaultScalability.ini` | Keep `r.DynamicGlobalIlluminationMethod` and `r.ReflectionMethod` in `DefaultEngine.ini` (`[/Script/Engine.RendererSettings]`); only place `ECVF_Scalability` CVars in `DefaultScalability.ini` |
| `...has no code, but is being treated as a code-based project because: <Plugin> is disabled` | Disabling a default-enabled runtime plugin (e.g. `UdpMessaging`/`TcpMessaging`) in `.uproject` forces UAT to expect custom compiled C++ binaries | Keep default runtime plugins enabled in `.uproject` for zero-compiler Blueprint builds; disable UDP transport via INI (`[/Script/UdpMessaging.UdpMessagingSettings] EnableTransport=False`) and ship `Shipping` builds |
| Red screen warning `Lumen is enabled, but has no ray tracing data` | `r.GenerateMeshDistanceFields` not enabled in `DefaultEngine.ini` | Set `r.GenerateMeshDistanceFields=True` under `[/Script/Engine.RendererSettings]` (built into `scripts/init_ue5_project.py`) |
| Warm amber lights turn cool cyan-blue when spawned via UE5 Python | `unreal.Color(255, 175, 86, 255)` uses C++ `FColor` positional order `(b, g, r, a)` | Always construct `unreal.Color` with explicit keyword arguments: `unreal.Color(r=255, g=175, b=86, a=255)` |
| On-screen warning about competing `DirectionalLight` actors when using Key + Rim lights | Both directional lights default to identical forward shading priority | Set `forward_shading_priority=1` on the primary Key `DirectionalLight` and `0` on the Rim `DirectionalLight` |
| Packaging with `--out-dir <scene>` risks wiping `Source/` or leaving stale `_c/` warnings | `package_windows.py` atomically replaces `--out-dir` with staged `Windows/` | Always pass `--out-dir <scene>/Windows` (enforced by safety guard in `scripts/package_windows.py`, which also auto-cleans `_c/`) |
| Automated window capture records IDE overlay or HiDPI black right/bottom margins | `ImageGrab` captures desktop foreground, or Win32 `PrintWindow` includes HiDPI logical padding | Use `PrintWindow(hwnd, hdc, 3)` (`PW_CLIENTONLY \| PW_RENDERFULLCONTENT`) and auto-trim non-black bounding boxes to exact 16:9 |
| Translucent mist planes render as opaque white rectangles | `MaterialExpressionDepthFade` pin name mismatch fails silently in Editor Python | Connect a radial-feathered soft-mask texture directly to `MP_OPACITY` on translucent unlit planes |
