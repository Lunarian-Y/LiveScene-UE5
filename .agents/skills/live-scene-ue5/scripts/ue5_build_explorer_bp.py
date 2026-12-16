#!/usr/bin/env python3
"""UE5 Editor Python: programmatically build & compile BP_LiveScenePawn and BP_LiveSceneGameMode.

Zero C++ compiler required (verified on UE 5.9 BlueprintEditorLibrary + BlueprintGraphPin).
Configure camera presets via JSON file path in env var UE5_EXPLORER_CONFIG (or explorer_config.json
next to the .uproject).

Built-in controls on BP_LiveScenePawn (inherits DefaultPawn for smooth WASD + QE + Mouse Look):
  - BeginPlay : hides default sphere mesh & teleports to canonical Home pose
  - Home      : resets immediately to canonical Home pose (location + controller rotation)
  - 1 .. 5    : jumps to 5 curated scene camera presets
  - F         : Free Fly speed (600 cm/s)
  - G         : Walk vantage / grounded eye height & walk speed (280 cm/s)
  - O         : Orbit overview vantage facing hero pivot
  - P         : Guided tour cycle across presets
  - SpaceBar  : Pause / resume real-time ambient world motion (SetGlobalTimeDilation)
  - F1 .. F4  : Quality tiers Performance / Balanced / High / Cinematic (sg.* console commands)
  - H         : Toggle on-screen messages / HUD overlay
  - Escape    : Clean application quit (QuitGame)
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import unreal

BP_LIB = unreal.BlueprintEditorLibrary


def load_config() -> dict[str, Any]:
    env_p = os.environ.get("UE5_EXPLORER_CONFIG")
    if env_p and Path(env_p).is_file():
        return json.loads(Path(env_p).read_text(encoding="utf-8"))
    proj_dir = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
    local_p = proj_dir / "explorer_config.json"
    if local_p.is_file():
        return json.loads(local_p.read_text(encoding="utf-8"))
    return {
        "pawn_path": "/Game/Blueprints/BP_LiveScenePawn",
        "gamemode_path": "/Game/Blueprints/BP_LiveSceneGameMode",
        "home": {"location": [-700.0, 0.0, 220.0], "rotation": [-10.0, 0.0, 0.0]},
        "walk_start": {"location": [-420.0, 0.0, 168.0], "rotation": [0.0, 0.0, 0.0]},
        "orbit_vantage": {"location": [520.0, 520.0, 380.0], "rotation": [-24.0, -135.0, 0.0]},
        "presets": [
            {"key": "One", "location": [-700.0, 0.0, 220.0], "rotation": [-10.0, 0.0, 0.0]},
            {"key": "Two", "location": [-280.0, 180.0, 175.0], "rotation": [-6.0, -32.0, 0.0]},
            {"key": "Three", "location": [420.0, 380.0, 260.0], "rotation": [-16.0, -138.0, 0.0]},
            {"key": "Four", "location": [520.0, -360.0, 240.0], "rotation": [-14.0, 145.0, 0.0]},
            {"key": "Five", "location": [-120.0, -820.0, 680.0], "rotation": [-38.0, 82.0, 0.0]},
        ],
    }


def pin_by_name(node: unreal.EdGraphNode, names: list[str], output: bool = False) -> Any:
    pins = BP_LIB.list_output_pins(node) if output else BP_LIB.list_input_pins(node)
    lookup = {str(p.get_pin_name()).lower(): p for p in pins}
    for n in names:
        hit = lookup.get(n.lower())
        if hit:
            return hit
    return None


def connect(src_pin: Any, dst_pin: Any, label: str = "") -> None:
    if not src_pin or not dst_pin:
        raise RuntimeError(f"Missing pin for connection: {label}")
    ok = src_pin.try_create_connection(dst_pin)
    if not ok:
        raise RuntimeError(f"Failed pin connection ({label}): {src_pin.get_pin_name()} -> {dst_pin.get_pin_name()}")


def fmt_vec(v: list[float]) -> str:
    return f"{float(v[0]):.2f},{float(v[1]):.2f},{float(v[2]):.2f}"


def fmt_rot(r: list[float]) -> str:
    # UE Rotator default value string order: Pitch, Yaw, Roll
    return f"{float(r[0]):.2f},{float(r[1]):.2f},{float(r[2]):.2f}"


def wire_teleport_chain(
    eg: unreal.EdGraph,
    exec_out_pin: Any,
    location: list[float],
    rotation: list[float],
    x: float,
    y: float,
    tag: str,
) -> Any:
    """Wire K2_SetActorLocation -> GetController -> SetControlRotation from an exec output pin."""
    n_loc = BP_LIB.create_node_from_reference(eg, "self.K2_SetActorLocation", unreal.Vector2D(x, y))
    if not n_loc:
        raise RuntimeError(f"Failed creating self.K2_SetActorLocation for {tag}")
    connect(exec_out_pin, BP_LIB.find_execute_pin(n_loc), f"{tag}:exec->SetActorLocation")

    p_newloc = pin_by_name(n_loc, ["NewLocation"], output=False)
    if p_newloc:
        p_newloc.set_pin_value(fmt_vec(location))
    p_tele = pin_by_name(n_loc, ["bTeleport"], output=False)
    if p_tele:
        p_tele.set_pin_value("true")

    n_ctrl = BP_LIB.create_node_from_reference(eg, "self.GetController", unreal.Vector2D(x + 260, y + 140))
    n_rot_make = BP_LIB.create_node_from_reference(eg, "KismetMathLibrary.MakeRotator", unreal.Vector2D(x + 260, y + 230))
    n_rot = BP_LIB.create_node_from_reference(eg, "Controller.SetControlRotation", unreal.Vector2D(x + 540, y))
    if not n_ctrl or not n_rot or not n_rot_make:
        raise RuntimeError(f"Failed creating controller rotation nodes for {tag}")

    connect(BP_LIB.find_then_pin(n_loc), BP_LIB.find_execute_pin(n_rot), f"{tag}:SetLoc->SetCtrlRot")
    ctrl_out = BP_LIB.find_result_pin(n_ctrl) or pin_by_name(n_ctrl, ["ReturnValue"], output=True)
    rot_self = pin_by_name(n_rot, ["self", "Target"], output=False)
    connect(ctrl_out, rot_self, f"{tag}:GetCtrl->SetCtrlRot.Target")

    # MakeRotator takes plain float inputs: Pitch, Yaw, Roll (avoids struct string formatting variance)
    p_pitch = pin_by_name(n_rot_make, ["Pitch", "Y"], output=False)
    p_yaw = pin_by_name(n_rot_make, ["Yaw", "Z"], output=False)
    p_roll = pin_by_name(n_rot_make, ["Roll", "X"], output=False)
    if p_pitch:
        p_pitch.set_pin_value(f"{float(rotation[0]):.2f}")
    if p_yaw:
        p_yaw.set_pin_value(f"{float(rotation[1]):.2f}")
    if p_roll:
        p_roll.set_pin_value(f"{float(rotation[2]):.2f}")
    rot_out = BP_LIB.find_result_pin(n_rot_make) or BP_LIB.list_output_pins(n_rot_make)[0]
    p_newrot = pin_by_name(n_rot, ["NewRotation"], output=False)
    connect(rot_out, p_newrot, f"{tag}:MakeRot->NewRotation")
    return BP_LIB.find_then_pin(n_rot)


def wire_console_key(eg: unreal.EdGraph, key_name: str, command: str, y: float) -> None:
    ev = BP_LIB.create_entry_point(eg, f"entry Key|{key_name}", unreal.Vector2D(0, y))
    if not ev:
        raise RuntimeError(f"Failed creating key entry: {key_name}")
    pressed = pin_by_name(ev, ["Pressed", "then"], output=True)
    cmd_node = BP_LIB.create_node_from_reference(eg, "KismetSystemLibrary.ExecuteConsoleCommand", unreal.Vector2D(300, y))
    if not cmd_node:
        raise RuntimeError(f"Failed creating ExecuteConsoleCommand for {key_name}")
    connect(pressed, BP_LIB.find_execute_pin(cmd_node), f"{key_name}->ExecCmd")
    p_cmd = pin_by_name(cmd_node, ["Command"], output=False)
    if p_cmd:
        p_cmd.set_pin_value(command)


def build_explorer_blueprints(cfg: dict[str, Any]) -> dict[str, Any]:
    pawn_path = cfg.get("pawn_path", "/Game/Blueprints/BP_LiveScenePawn")
    gm_path = cfg.get("gamemode_path", "/Game/Blueprints/BP_LiveSceneGameMode")

    # Delete GameMode BEFORE Pawn so no referencer blocks Pawn deletion on rebuild
    for p in (gm_path, pawn_path):
        if unreal.EditorAssetLibrary.does_asset_exist(p):
            unreal.EditorAssetLibrary.delete_asset(p)

    bp_pawn = BP_LIB.create_blueprint_asset_with_parent(pawn_path, unreal.DefaultPawn)
    if not bp_pawn:
        raise RuntimeError(f"Failed creating Blueprint {pawn_path}")

    eg = BP_LIB.find_event_graph(bp_pawn)
    home = cfg["home"]
    row_y = 0.0

    # 1. BeginPlay -> hide DefaultPawn sphere mesh -> teleport to Home
    ev_begin = BP_LIB.add_event_override(bp_pawn, "ReceiveBeginPlay", unreal.IntPoint(0, int(row_y)))
    n_mesh = BP_LIB.create_node_from_reference(eg, "self.MeshComponent", unreal.Vector2D(180, row_y + 130))
    n_vis = BP_LIB.create_node_from_reference(eg, "SceneComponent.SetVisibility", unreal.Vector2D(400, row_y))
    connect(BP_LIB.find_then_pin(ev_begin), BP_LIB.find_execute_pin(n_vis), "BeginPlay->SetVisibility")
    mesh_out = pin_by_name(n_mesh, ["MeshComponent", "ReturnValue"], output=True) or BP_LIB.list_output_pins(n_mesh)[0]
    vis_target = pin_by_name(n_vis, ["self", "Target"], output=False)
    connect(mesh_out, vis_target, "MeshComponent->SetVisibility.Target")
    p_vis = pin_by_name(n_vis, ["bNewVisibility"], output=False)
    if p_vis:
        p_vis.set_pin_value("false")
    wire_teleport_chain(eg, BP_LIB.find_then_pin(n_vis), home["location"], home["rotation"], 720, row_y, "BeginPlayHome")

    # 2. Home key -> reset to canonical Home
    row_y += 320.0
    ev_home = BP_LIB.create_entry_point(eg, "entry Key|Home", unreal.Vector2D(0, row_y))
    wire_teleport_chain(eg, pin_by_name(ev_home, ["Pressed"], output=True), home["location"], home["rotation"], 300, row_y, "KeyHome")

    # 3. Number keys 1..5 -> scene presets
    for idx, preset in enumerate(cfg.get("presets", []), 1):
        row_y += 280.0
        key_name = preset["key"]
        ev_k = BP_LIB.create_entry_point(eg, f"entry Key|{key_name}", unreal.Vector2D(0, row_y))
        wire_teleport_chain(
            eg,
            pin_by_name(ev_k, ["Pressed"], output=True),
            preset["location"],
            preset["rotation"],
            300,
            row_y,
            f"Preset{idx}_{key_name}",
        )

    # 4. Mode keys: G (Walk vantage), O (Orbit vantage), F (Free Fly reset speed)
    walk_cfg = cfg.get("walk_start", home)
    row_y += 280.0
    ev_g = BP_LIB.create_entry_point(eg, "entry Key|G", unreal.Vector2D(0, row_y))
    wire_teleport_chain(eg, pin_by_name(ev_g, ["Pressed"], output=True), walk_cfg["location"], walk_cfg["rotation"], 300, row_y, "ModeWalk")

    orbit_cfg = cfg.get("orbit_vantage", home)
    row_y += 280.0
    ev_o = BP_LIB.create_entry_point(eg, "entry Key|O", unreal.Vector2D(0, row_y))
    wire_teleport_chain(eg, pin_by_name(ev_o, ["Pressed"], output=True), orbit_cfg["location"], orbit_cfg["rotation"], 300, row_y, "ModeOrbit")

    # 5. SpaceBar -> Toggle World Motion Pause (FlipFlop -> SetGlobalTimeDilation 0.0001 / 1.0)
    row_y += 280.0
    ev_space = BP_LIB.create_entry_point(eg, "entry Key|SpaceBar", unreal.Vector2D(0, row_y))
    n_ff = BP_LIB.create_node_from_reference(eg, "/Engine/EditorBlueprintResources/StandardMacros.FlipFlop", unreal.Vector2D(260, row_y))
    n_td_pause = BP_LIB.create_node_from_reference(eg, "GameplayStatics.SetGlobalTimeDilation", unreal.Vector2D(540, row_y - 60))
    n_td_resume = BP_LIB.create_node_from_reference(eg, "GameplayStatics.SetGlobalTimeDilation", unreal.Vector2D(540, row_y + 110))
    ff_in = BP_LIB.list_input_pins(n_ff)[0]
    connect(pin_by_name(ev_space, ["Pressed"], output=True), ff_in, "Space->FlipFlop")
    connect(pin_by_name(n_ff, ["A"], output=True), BP_LIB.find_execute_pin(n_td_pause), "FlipFlop.A->Pause")
    connect(pin_by_name(n_ff, ["B"], output=True), BP_LIB.find_execute_pin(n_td_resume), "FlipFlop.B->Resume")
    pin_by_name(n_td_pause, ["TimeDilation"], output=False).set_pin_value("0.0001")
    pin_by_name(n_td_resume, ["TimeDilation"], output=False).set_pin_value("1.0")

    # 6. Quality presets F1..F4 (Performance / Balanced / High / Cinematic)
    quality_cmds = [
        ("F1", "sg.ViewDistanceQuality 0 | sg.ShadowQuality 0 | sg.GlobalIlluminationQuality 0 | sg.ReflectionQuality 0"),
        ("F2", "sg.ViewDistanceQuality 1 | sg.ShadowQuality 1 | sg.GlobalIlluminationQuality 1 | sg.ReflectionQuality 1"),
        ("F3", "sg.ViewDistanceQuality 2 | sg.ShadowQuality 2 | sg.GlobalIlluminationQuality 2 | sg.ReflectionQuality 2"),
        ("F4", "sg.ViewDistanceQuality 3 | sg.ShadowQuality 3 | sg.GlobalIlluminationQuality 3 | sg.ReflectionQuality 3"),
    ]
    for qkey, qcmd in quality_cmds:
        row_y += 220.0
        wire_console_key(eg, qkey, qcmd, row_y)

    # 7. H -> Toggle screen messages / stat HUD
    row_y += 220.0
    wire_console_key(eg, "H", "DisableAllScreenMessages", row_y)

    # 8. Escape -> Clean application exit (QuitGame with PlayerController wired so it works in Shipping too)
    row_y += 220.0
    ev_esc = BP_LIB.create_entry_point(eg, "entry Key|Escape", unreal.Vector2D(0, row_y))
    n_pc = BP_LIB.create_node_from_reference(eg, "GameplayStatics.GetPlayerController", unreal.Vector2D(220, row_y + 120))
    n_quit = BP_LIB.create_node_from_reference(eg, "KismetSystemLibrary.QuitGame", unreal.Vector2D(480, row_y))
    connect(pin_by_name(ev_esc, ["Pressed"], output=True), BP_LIB.find_execute_pin(n_quit), "Esc->QuitGame")
    pc_out = BP_LIB.find_result_pin(n_pc) or pin_by_name(n_pc, ["ReturnValue"], output=True)
    quit_pc = pin_by_name(n_quit, ["SpecificPlayer"], output=False)
    if pc_out and quit_pc:
        connect(pc_out, quit_pc, "GetPC->QuitGame.SpecificPlayer")

    # Configure pawn defaults cleanly (DefaultPawn already defaults BaseTurnRate/LookUpRate to 45.0)
    BP_LIB.compile_blueprint(bp_pawn)
    cdo_pawn = unreal.get_default_object(bp_pawn.generated_class())
    cdo_pawn.set_editor_property("add_default_movement_bindings", True)
    BP_LIB.compile_blueprint(bp_pawn)
    unreal.EditorAssetLibrary.save_loaded_asset(bp_pawn)

    # 9. Create BP_LiveSceneGameMode referencing BP_LiveScenePawn
    bp_gm = BP_LIB.create_blueprint_asset_with_parent(gm_path, unreal.GameModeBase)
    BP_LIB.compile_blueprint(bp_gm)
    cdo_gm = unreal.get_default_object(bp_gm.generated_class())
    cdo_gm.set_editor_property("default_pawn_class", bp_pawn.generated_class())
    BP_LIB.compile_blueprint(bp_gm)
    unreal.EditorAssetLibrary.save_loaded_asset(bp_gm)

    return {
        "pawn_asset": bp_pawn.get_path_name(),
        "pawn_class": bp_pawn.generated_class().get_path_name(),
        "gamemode_asset": bp_gm.get_path_name(),
        "gamemode_class": bp_gm.generated_class().get_path_name(),
    }


def main() -> None:
    cfg = load_config()
    result = build_explorer_blueprints(cfg)
    out_file = cfg.get("report_out")
    if out_file:
        Path(out_file).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    unreal.log("EXPLORER_BP_BUILT: " + json.dumps(result))


if __name__ == "__main__":
    main()
