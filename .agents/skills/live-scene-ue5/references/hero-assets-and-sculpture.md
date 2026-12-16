# Hero Assets, Sculptures & Tripo Integration

## Responsibility
Allocate geometry, texture, and review effort by visual importance (Hero / Secondary / Background), govern optional Tripo 3D generation safely, and enforce isolated + in-scene multi-angle sculpture inspection.

## Asset Importance Tiers

| Tier | Examples | Geometry & UV Budget | Texture Target | Inspection Depth |
| --- | --- | --- | --- | --- |
| **Hero** | Centerpiece pavilion, guardian statue, carved relief, ornate bridge, focal tree | Dense silhouette geometry, beveled edges, custom normals, dedicated 0..1 UV or UDIM | 2K–4K PBR (up to 4K–8K only if macro-inspected) | Isolated neutral clay + final material + raking light + in-scene Home & macro |
| **Secondary** | Retaining walls, railings, lanterns, boulders, secondary trees, piers | Clean bevels/silhouettes, shared trim/tiling materials | 1K–2K PBR (shared Material Instances) | Multi-angle junction & lighting check in-scene |
| **Background** | Distant ridges, horizon architecture, far treeline masses | Low-to-mid silhouette meshes or HLOD/instanced proxies | 512–1K or macro-blended landscape | Silhouette & atmospheric depth from Home and aerial |

## Priority Order of Visual Craft
1. Main silhouette & negative space
2. Structural proportion & load path
3. Spatial depth & parallax
4. Close-up geometric form (bevels, undercuts, layered overlaps)
5. Physically believable PBR material response
6. Micro-surface grain & weathering

## Optional Tripo Workflow (Consent-Gated)

Use `tripo-cn` **only** when a complex organic hero asset (animal, mythical creature, ornate statue, intricate prop) genuinely benefits from AI mesh generation—never force architectural or hard-surface props through Tripo.

1. **Mandatory user consent**: Before uploading any image or spending any credits, call `tripo_plan`, present the exact tool steps and credit cost to the user, and wait for explicit approval. Never silently re-roll a disappointing result.
2. **Mandatory Blender cleanup pass** (never import raw Tripo meshes straight into UE5 without audit):
   - Verify anatomy, proportions, gesture, and silhouette against the brief.
   - Fix scale (1 unit = 1 m), orientation (`-Y` forward), and pivot (bottom-center mounting contact).
   - Decimate/retopologize bloated or messy triangles; remove floating debris, non-manifold holes, and inverted normals.
   - Inspect texture seams, bake or repack PBR channels (BaseColor sRGB, ORM linear, DirectX Normal), and verify animation/rigging readiness if animated.
   - Save cleaned `.blend` in `Source/Blender/` before exporting FBX to UE5.

## Standalone & In-Scene Sculpture/Relief QA

Before accepting any hero statue, guardian beast, or carved relief:
1. Render/inspect in **neutral clay** (matte mid-grey, roughness ~0.55) from front, left, right, back, 3/4, top, and bottom to expose lumpy topology, weak silhouette, or flat planes hidden by dark albedo.
2. For **reliefs and carvings**, add **grazing raking light** (10–20° off surface plane) to verify true geometric depth, crisp edges, negative space, and shadow separation.
3. Inspect in **final PBR material** (especially metals with emissive disabled) under realistic skylight/environment reflections.
4. Inspect the **mounting joint** (pedestal/plinth/bracket contact) and re-check the hero inside the full UE5 scene at Home and closest permitted camera distance.
