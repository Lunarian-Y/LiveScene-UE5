#!/usr/bin/env python3
"""UE5 Editor Python: batch asset import, PBR texture config, Master Material & MI builder.

Executed inside UnrealEditor-Cmd.exe via:
  -ExecutePythonScript=<posix/path/to/ue5_import_and_materials.py>

Pass job JSON path via environment variable UE5_IMPORT_JOB (or place import_job.json
next to the .uproject). Supports idempotent re-import of individual modified assets.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import unreal


def load_job() -> tuple[dict[str, Any], Path]:
    env_path = os.environ.get("UE5_IMPORT_JOB")
    if env_path:
        p = Path(env_path)
        return json.loads(p.read_text(encoding="utf-8")), p
    proj_dir = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
    p = proj_dir / "import_job.json"
    return json.loads(p.read_text(encoding="utf-8")), p


def import_file(src: str, dest: str, is_fbx: bool = False, enable_nanite: bool = False, auto_collision: bool = True) -> list[str]:
    task = unreal.AssetImportTask()
    task.filename = Path(src).resolve().as_posix()
    task.destination_path = dest
    task.automated = True
    task.save = True
    task.replace_existing = True
    if is_fbx:
        opts = unreal.FbxImportUI()
        opts.import_mesh = True
        opts.import_materials = False
        opts.import_textures = False
        opts.automated_import_should_detect_type = False
        opts.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
        opts.static_mesh_import_data.combine_meshes = False
        opts.static_mesh_import_data.auto_generate_collision = auto_collision
        opts.static_mesh_import_data.import_uniform_scale = 1.0
        if hasattr(opts.static_mesh_import_data, "build_nanite"):
            opts.static_mesh_import_data.build_nanite = enable_nanite
        task.options = opts
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return list(task.imported_object_paths)


def configure_texture(asset_path: str, role: str, flip_green: bool = False) -> None:
    tex = unreal.EditorAssetLibrary.load_asset(asset_path)
    if not isinstance(tex, unreal.Texture2D):
        return
    if role == "base_color" or role == "emissive":
        tex.set_editor_property("srgb", True)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
    elif role == "orm" or role == "mask":
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    elif role == "normal":
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("flip_green_channel", flip_green)
    unreal.EditorAssetLibrary.save_loaded_asset(tex)


def ensure_opaque_master(
    pkg_path: str = "/Game/Materials/M_LiveScene_PBR",
    default_bc: unreal.Texture2D | None = None,
    default_orm: unreal.Texture2D | None = None,
    default_normal: unreal.Texture2D | None = None,
    force_rebuild: bool = False,
) -> unreal.Material:
    if force_rebuild and unreal.EditorAssetLibrary.does_asset_exist(pkg_path):
        unreal.EditorAssetLibrary.delete_asset(pkg_path)
    existing = unreal.EditorAssetLibrary.load_asset(pkg_path)
    if isinstance(existing, unreal.Material):
        return existing

    fallback_bc = default_bc or unreal.EditorAssetLibrary.load_asset("/Engine/EngineResources/DefaultTexture")
    fallback_n = default_normal or unreal.EditorAssetLibrary.load_asset("/Engine/EngineMaterials/DefaultNormal")
    fallback_orm = default_orm or fallback_bc

    folder, name = pkg_path.rsplit("/", 1)
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, folder, unreal.Material, unreal.MaterialFactoryNew()
    )
    mel = unreal.MaterialEditingLibrary

    # UV tiling parameter
    tc = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -900, 0)
    tile = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -900, 120)
    tile.set_editor_property("parameter_name", "UVTiling")
    tile.set_editor_property("default_value", 1.0)
    uv_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -700, 40)
    mel.connect_material_expressions(tc, "", uv_mul, "A")
    mel.connect_material_expressions(tile, "", uv_mul, "B")

    # BaseColor * Tint
    t_bc = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -480, -260)
    t_bc.set_editor_property("parameter_name", "BaseColorMap")
    if fallback_bc:
        t_bc.texture = fallback_bc
    mel.connect_material_expressions(uv_mul, "", t_bc, "UVs")
    tint = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -480, -440)
    tint.set_editor_property("parameter_name", "BaseColorTint")
    tint.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    bc_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -200, -300)
    mel.connect_material_expressions(t_bc, "RGB", bc_mul, "A")
    mel.connect_material_expressions(tint, "RGB", bc_mul, "B")
    mel.connect_material_property(bc_mul, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # ORM (R=AO, G=Roughness, B=Metallic) with RoughnessScale & MetallicScale
    t_orm = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -480, 60)
    t_orm.set_editor_property("parameter_name", "ORMMap")
    t_orm.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_MASKS
    if fallback_orm:
        t_orm.texture = fallback_orm
    mel.connect_material_expressions(uv_mul, "", t_orm, "UVs")

    r_scale = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -480, 260)
    r_scale.set_editor_property("parameter_name", "RoughnessScale")
    r_scale.set_editor_property("default_value", 1.0)
    r_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -220, 120)
    mel.connect_material_expressions(t_orm, "G", r_mul, "A")
    mel.connect_material_expressions(r_scale, "", r_mul, "B")

    m_scale = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -480, 360)
    m_scale.set_editor_property("parameter_name", "MetallicScale")
    m_scale.set_editor_property("default_value", 1.0)
    m_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -220, 240)
    mel.connect_material_expressions(t_orm, "B", m_mul, "A")
    mel.connect_material_expressions(m_scale, "", m_mul, "B")

    mel.connect_material_property(t_orm, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(r_mul, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(m_mul, "", unreal.MaterialProperty.MP_METALLIC)

    # NormalMap
    t_nrm = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -480, 500)
    t_nrm.set_editor_property("parameter_name", "NormalMap")
    t_nrm.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
    if fallback_n:
        t_nrm.texture = fallback_n
    mel.connect_material_expressions(uv_mul, "", t_nrm, "UVs")
    mel.connect_material_property(t_nrm, "RGB", unreal.MaterialProperty.MP_NORMAL)

    # Emissive
    em_col = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -480, 740)
    em_col.set_editor_property("parameter_name", "EmissiveColor")
    em_col.set_editor_property("default_value", unreal.LinearColor(0.0, 0.0, 0.0, 1.0))
    em_str = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -480, 920)
    em_str.set_editor_property("parameter_name", "EmissiveStrength")
    em_str.set_editor_property("default_value", 0.0)
    em_mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -220, 800)
    mel.connect_material_expressions(em_col, "RGB", em_mul, "A")
    mel.connect_material_expressions(em_str, "", em_mul, "B")
    mel.connect_material_property(em_mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    return mat


def ensure_water_master(
    pkg_path: str = "/Game/Materials/M_LiveScene_Water",
    default_normal: unreal.Texture2D | None = None,
    force_rebuild: bool = False,
) -> unreal.Material:
    if force_rebuild and unreal.EditorAssetLibrary.does_asset_exist(pkg_path):
        unreal.EditorAssetLibrary.delete_asset(pkg_path)
    existing = unreal.EditorAssetLibrary.load_asset(pkg_path)
    if isinstance(existing, unreal.Material):
        return existing

    fallback_n = default_normal or unreal.EditorAssetLibrary.load_asset("/Engine/EngineMaterials/DefaultNormal")
    folder, name = pkg_path.rsplit("/", 1)
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, folder, unreal.Material, unreal.MaterialFactoryNew()
    )
    mel = unreal.MaterialEditingLibrary

    col = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -400, -240)
    col.set_editor_property("parameter_name", "WaterColor")
    col.set_editor_property("default_value", unreal.LinearColor(0.04, 0.14, 0.16, 1.0))
    mel.connect_material_property(col, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    rough = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -400, -60)
    rough.set_editor_property("parameter_name", "WaterRoughness")
    rough.set_editor_property("default_value", 0.05)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    spec = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -400, 40)
    spec.set_editor_property("parameter_name", "WaterSpecular")
    spec.set_editor_property("default_value", 0.85)
    mel.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)

    # Animated dual-panner normal ripples driven by UE real-time Time
    time_node = mel.create_material_expression(mat, unreal.MaterialExpressionTime, -1000, 260)
    tc1 = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1000, 140)
    tc1.set_editor_property("u_tiling", 6.0)
    tc1.set_editor_property("v_tiling", 6.0)
    pan1 = mel.create_material_expression(mat, unreal.MaterialExpressionPanner, -760, 180)
    pan1.set_editor_property("speed_x", 0.04)
    pan1.set_editor_property("speed_y", 0.025)
    mel.connect_material_expressions(tc1, "", pan1, "Coordinate")
    mel.connect_material_expressions(time_node, "", pan1, "Time")

    n1 = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -520, 180)
    n1.set_editor_property("parameter_name", "RippleNormalMap")
    n1.sampler_type = unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL
    if fallback_n:
        n1.texture = fallback_n
    mel.connect_material_expressions(pan1, "", n1, "UVs")
    mel.connect_material_property(n1, "RGB", unreal.MaterialProperty.MP_NORMAL)

    mel.recompile_material(mat)
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    return mat


def upsert_material_instance(spec: dict[str, Any], masters: dict[str, unreal.Material]) -> str:
    pkg_path = spec["asset_path"]
    parent_key = spec.get("master", "pbr")
    parent = masters[parent_key]

    mi = unreal.EditorAssetLibrary.load_asset(pkg_path)
    if not isinstance(mi, unreal.MaterialInstanceConstant):
        folder, name = pkg_path.rsplit("/", 1)
        mi = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew()
        )
    mel = unreal.MaterialEditingLibrary
    mel.set_material_instance_parent(mi, parent)

    for k, tex_path in spec.get("textures", {}).items():
        tex = unreal.EditorAssetLibrary.load_asset(tex_path)
        if tex:
            mel.set_material_instance_texture_parameter_value(mi, k, tex)
    for k, val in spec.get("scalars", {}).items():
        mel.set_material_instance_scalar_parameter_value(mi, k, float(val))
    for k, rgba in spec.get("vectors", {}).items():
        c = unreal.LinearColor(float(rgba[0]), float(rgba[1]), float(rgba[2]), float(rgba[3]) if len(rgba) > 3 else 1.0)
        mel.set_material_instance_vector_parameter_value(mi, k, c)

    unreal.EditorAssetLibrary.save_loaded_asset(mi)
    return mi.get_path_name()


def configure_mesh_collision(mesh_path: str, complex_as_simple: bool) -> None:
    sm = unreal.EditorAssetLibrary.load_asset(mesh_path)
    if not isinstance(sm, unreal.StaticMesh):
        return
    if complex_as_simple:
        body = sm.get_editor_property("body_setup")
        if body:
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    unreal.EditorAssetLibrary.save_loaded_asset(sm)


def main() -> None:
    job, job_path = load_job()
    report: dict[str, Any] = {"textures": [], "materials": [], "meshes": []}

    default_bc = None
    default_orm = None
    default_n = None
    for item in job.get("textures", []):
        paths = import_file(item["source"], item["dest_folder"], is_fbx=False)
        role = item.get("role", "base_color")
        for p in paths:
            configure_texture(p, role, flip_green=bool(item.get("flip_green", False)))
            tex_obj = unreal.EditorAssetLibrary.load_asset(p)
            if role == "base_color" and default_bc is None:
                default_bc = tex_obj
            elif role == "orm" and default_orm is None:
                default_orm = tex_obj
            elif role == "normal" and default_n is None:
                default_n = tex_obj
        report["textures"].append({"source": item["source"], "imported": paths})

    rebuild_masters = bool(job.get("rebuild_masters", False))
    masters = {
        "pbr": ensure_opaque_master(
            job.get("pbr_master", "/Game/Materials/M_LiveScene_PBR"),
            default_bc=default_bc,
            default_orm=default_orm,
            default_normal=default_n,
            force_rebuild=rebuild_masters,
        ),
        "water": ensure_water_master(
            job.get("water_master", "/Game/Materials/M_LiveScene_Water"),
            default_normal=default_n,
            force_rebuild=rebuild_masters,
        ),
    }

    for mi_spec in job.get("material_instances", []):
        report["materials"].append(upsert_material_instance(mi_spec, masters))

    for mesh_item in job.get("meshes", []):
        src = mesh_item["source"]
        is_fbx = src.lower().endswith(".fbx")
        paths = import_file(
            src,
            mesh_item["dest_folder"],
            is_fbx=is_fbx,
            enable_nanite=bool(mesh_item.get("nanite", False)),
            auto_collision=bool(mesh_item.get("auto_collision", True)),
        )
        for p in paths:
            sm = unreal.EditorAssetLibrary.load_asset(p)
            if not isinstance(sm, unreal.StaticMesh):
                continue
            for slot_idx, mat_path in mesh_item.get("material_slots", {}).items():
                mat_asset = unreal.EditorAssetLibrary.load_asset(mat_path)
                if mat_asset:
                    sm.set_material(int(slot_idx), mat_asset)
            if mesh_item.get("complex_as_simple", False):
                configure_mesh_collision(p, True)
            else:
                unreal.EditorAssetLibrary.save_loaded_asset(sm)
            bounds = sm.get_bounding_box()
            size = bounds.max - bounds.min
            report["meshes"].append(
                {
                    "asset": p,
                    "size_cm": [round(size.x, 2), round(size.y, 2), round(size.z, 2)],
                }
            )

    out_path = Path(job.get("report_out", str(job_path.with_name("import_report.json"))))
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    unreal.log("UE5_IMPORT_REPORT: " + str(out_path))


if __name__ == "__main__":
    main()
