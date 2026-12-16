#!/usr/bin/env python3
"""Initialize a clean live-scene-ue5 workspace and UE5 project structure.

Creates the standard directory layout, UE5 .uproject, verified Config/*.ini files
(including quoted local FileSystem DDC and non-ZenStore packaging defaults),
PROGRESS.md, and ASSET_MANIFEST.json. Never overwrites existing projects unless --force.
"""
from __future__ import annotations

import argparse
import json
import shutil
import uuid
from datetime import datetime
from pathlib import Path

from env_check import detect_blender, detect_vs_and_sdk, discover_ue_roots, inspect_ue_install


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def init_scene(
    scene_dir: Path,
    project_name: str,
    default_map: str,
    game_mode: str,
    engine_assoc: str,
    with_cpp: bool,
    force: bool,
) -> dict:
    scene_dir = scene_dir.resolve()
    unreal_dir = scene_dir / "Source" / "Unreal"
    uproject = unreal_dir / f"{project_name}.uproject"
    if uproject.exists() and not force:
        raise FileExistsError(f"Project already exists: {uproject}. Pass --force to reinitialize config.")

    for rel in [
        "Source/Unreal/Config",
        "Source/Unreal/Content/Maps",
        "Source/Unreal/Content/Assets/Meshes",
        "Source/Unreal/Content/Assets/Textures",
        "Source/Unreal/Content/Materials",
        "Source/Unreal/Content/Blueprints",
        "Source/Blender",
        "Source/Textures",
        "Source/Scripts",
        "Review/Screenshots",
        "Review/Performance",
        "Windows",
    ]:
        (scene_dir / rel).mkdir(parents=True, exist_ok=True)

    plugins = [
        {"Name": "PythonScriptPlugin", "Enabled": True, "TargetAllowList": ["Editor"]},
        {"Name": "EditorScriptingUtilities", "Enabled": True, "TargetAllowList": ["Editor"]},
        {"Name": "ModelingToolsEditorMode", "Enabled": True, "TargetAllowList": ["Editor"]},
        {"Name": "EnhancedInput", "Enabled": True},
        {"Name": "Niagara", "Enabled": True},
    ]

    uproj_data: dict = {
        "FileVersion": 3,
        "EngineAssociation": engine_assoc,
        "Category": "",
        "Description": f"live-scene-ue5 project: {project_name}",
        "Plugins": plugins,
    }
    if with_cpp:
        uproj_data["Modules"] = [{"Name": project_name, "Type": "Runtime", "LoadingPhase": "Default"}]

    write_text(uproject, json.dumps(uproj_data, indent=2) + "\n")

    default_engine = f"""[/Script/EngineSettings.GameMapsSettings]
EditorStartupMap={default_map}
GameDefaultMap={default_map}
GlobalDefaultGameMode={game_mode}

[/Script/Engine.RendererSettings]
r.AllowStaticLighting=False
r.GenerateMeshDistanceFields=True
r.Shadow.Virtual.Enable=1
r.DynamicGlobalIlluminationMethod=1
r.ReflectionMethod=1
r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange=True
r.AntiAliasingMethod=4

[/Script/WindowsTargetPlatform.WindowsTargetSettings]
DefaultGraphicsRHI=DefaultGraphicsRHI_DX12
-D3D12TargetedShaderFormats=PCD3D_SM5
+D3D12TargetedShaderFormats=PCD3D_SM6
-D3D11TargetedShaderFormats=PCD3D_SM5
Compiler=Default

[/Script/UdpMessaging.UdpMessagingSettings]
EnableTransport=False

[DerivedDataCacheGraphs]
Installed=(ProjectPak, InstalledProjectPak, EnginePak=InstalledEnginePak, EnterprisePak, Local(DeprecationWarning=false))
Default=(ProjectPak, EnginePak, Local(DeprecationWarning=false))

[DerivedDataCacheStores]
Local=(Type=FileSystem, UnusedFileAge=34, PromptIfMissing=false, Path="%GAMEDIR%DerivedDataCache", EnvPathOverride=UE-LocalDataCachePath, CommandLineOverride=LocalDataCachePath, DeprecationWarning=false)
"""
    write_text(unreal_dir / "Config" / "DefaultEngine.ini", default_engine)

    project_id = uuid.uuid4().hex.upper()
    default_game = f"""[/Script/EngineSettings.GeneralProjectSettings]
ProjectID={project_id}
ProjectName={project_name}
CompanyName=LiveSceneUE5

[/Script/UnrealEd.ProjectPackagingSettings]
bUseZenStore=False
bUseIoStore=False
bCookAll=False
+MapsToCook=(FilePath="{default_map}")
"""
    write_text(unreal_dir / "Config" / "DefaultGame.ini", default_game)

    default_input = """[/Script/Engine.InputSettings]
bEnableMouseSmoothing=False
bCaptureMouseOnLaunch=True
DefaultViewportMouseCaptureMode=CapturePermanently_IncludingInitialMouseDown
+AxisMappings=(AxisName="MoveForward",Scale=1.000000,Key=W)
+AxisMappings=(AxisName="MoveForward",Scale=-1.000000,Key=S)
+AxisMappings=(AxisName="MoveRight",Scale=1.000000,Key=D)
+AxisMappings=(AxisName="MoveRight",Scale=-1.000000,Key=A)
+AxisMappings=(AxisName="MoveUp",Scale=1.000000,Key=E)
+AxisMappings=(AxisName="MoveUp",Scale=-1.000000,Key=Q)
+AxisMappings=(AxisName="Turn",Scale=1.000000,Key=MouseX)
+AxisMappings=(AxisName="LookUp",Scale=-1.000000,Key=MouseY)
+AxisMappings=(AxisName="SpeedWheel",Scale=1.000000,Key=MouseWheelAxis)
+ActionMappings=(ActionName="Sprint",Key=LeftShift)
+ActionMappings=(ActionName="ResetHome",Key=Home)
+ActionMappings=(ActionName="ModeFly",Key=F)
+ActionMappings=(ActionName="ModeWalk",Key=G)
+ActionMappings=(ActionName="ModeOrbit",Key=O)
+ActionMappings=(ActionName="ModeTour",Key=P)
+ActionMappings=(ActionName="ToggleHUD",Key=H)
+ActionMappings=(ActionName="TogglePause",Key=SpaceBar)
+ActionMappings=(ActionName="QuitApp",Key=Escape)
"""
    write_text(unreal_dir / "Config" / "DefaultInput.ini", default_input)

    skill_root = Path(__file__).resolve().parents[1]
    tmpl_dir = skill_root / "assets" / "project_templates"
    scalability_src = tmpl_dir / "DefaultScalability.ini"
    if scalability_src.is_file():
        shutil.copy2(scalability_src, unreal_dir / "Config" / "DefaultScalability.ini")

    if with_cpp:
        cpp_src = skill_root / "assets" / "cpp_runtime_template"
        mod_dir = unreal_dir / "Source" / project_name
        mod_dir.mkdir(parents=True, exist_ok=True)
        if cpp_src.is_dir():
            for item in cpp_src.iterdir():
                if item.is_file():
                    shutil.copy2(item, mod_dir / item.name)

    blenders = detect_blender()
    blender_ver = blenders[0]["version"] if blenders else "not_detected"
    manifest_path = scene_dir / "ASSET_MANIFEST.json"
    if not manifest_path.exists() or force:
        manifest = {
            "schema_version": "1.0",
            "scene_name": scene_dir.name,
            "project_name": project_name,
            "engine_version": engine_assoc,
            "blender_version": blender_ver,
            "runtime_mode": "cpp" if with_cpp else "blueprint_only",
            "coordinate_contract": {
                "blender_units": "meters",
                "ue_units": "centimeters",
                "scale_factor": 100.0,
                "hero_forward_blender": "-Y",
                "normal_format_ue": "DirectX (Y-)",
            },
            "home_camera": {
                "location_cm": [-600.0, 0.0, 220.0],
                "rotation_deg": [-10.0, 0.0, 0.0],
                "fov_deg": 60.0,
                "aspect_ratio": 1.7778,
                "exposure_mode": "clamped_manual",
                "reset_semantics": "camera_only",
            },
            "assets": [],
            "materials": [],
            "levels": [default_map],
            "last_good_build": {},
        }
        write_text(manifest_path, json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")

    progress_path = scene_dir / "PROGRESS.md"
    if not progress_path.exists() or force:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        progress_src = tmpl_dir / "PROGRESS.template.md"
        if progress_src.is_file():
            txt = progress_src.read_text(encoding="utf-8")
            txt = (
                txt.replace("<scene-name>", scene_dir.name)
                .replace("<e.g. 5.9.0>", engine_assoc)
                .replace("<e.g. 5.2.2 LTS>", blender_ver)
                .replace("<Blueprint-only | C++ Runtime Module>", "C++ Runtime Module" if with_cpp else "Blueprint-only")
                .replace("<YYYY-MM-DD HH:MM>", now)
                .replace("<ProjectName>", project_name)
                .replace("/Game/Maps/L_Main", default_map)
            )
            write_text(progress_path, txt)

    return {
        "scene_dir": str(scene_dir),
        "uproject": str(uproject),
        "engine_association": engine_assoc,
        "default_map": default_map,
        "runtime_mode": "cpp" if with_cpp else "blueprint_only",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene-dir", type=Path, required=True, help="Target scene root directory")
    parser.add_argument("--project-name", required=True, help="ASCII Unreal project name (no spaces)")
    parser.add_argument("--default-map", default="/Game/Maps/L_Main", help="UE map package path")
    parser.add_argument("--game-mode", default="/Script/Engine.GameModeBase", help="Default GameMode class path")
    parser.add_argument("--engine", help="EngineAssociation string (auto-detected if omitted)")
    parser.add_argument("--with-cpp", action="store_true", help="Copy optional C++ runtime module template")
    parser.add_argument("--force", action="store_true", help="Overwrite existing config files")
    args = parser.parse_args()

    engine_assoc = args.engine
    if not engine_assoc:
        vs = detect_vs_and_sdk()
        roots = discover_ue_roots()
        if roots:
            info = inspect_ue_install(sorted(roots, key=lambda r: r.name)[-1], vs["msvc_versions"])
            parts = info["version"].split(".")
            engine_assoc = f"{parts[0]}.{parts[1]}" if len(parts) >= 2 else "5.9"
        else:
            engine_assoc = "5.9"

    res = init_scene(
        scene_dir=args.scene_dir,
        project_name=args.project_name,
        default_map=args.default_map,
        game_mode=args.game_mode,
        engine_assoc=engine_assoc,
        with_cpp=args.with_cpp,
        force=args.force,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
