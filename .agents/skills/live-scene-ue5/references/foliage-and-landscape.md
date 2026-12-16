# Foliage, Landscape & Biome Scattering

## Responsibility
Build believable terrain transitions and natural, three-dimensional vegetation in UE5 without paper-card, balloon-canopy, floating-plant, or VSM performance traps.

## Terrain & Landscape Options

Choose based on scene scale:
- **Small-to-medium hero dioramas / courtyards (< 150 m)**: Sculpted high-control Blender terrain meshes with baked slope/moss masks and exact building/stair/bank seating (`complex_as_simple` or clean collision). Zero landscape-grid stair-stepping around stone foundations.
- **Large outdoor worlds (> 150 m)**: UE5 native **Landscape** driven by 16-bit heightmaps + slope/height splat layers, blended with Blender hero cliff meshes where overhangs or crisp rocky strata are needed.

## True 3D Botanical Foliage Standard

Avoid the three classic real-time foliage traps:
1. **Crossed flat alpha cards** (look razor-thin and jagged at close range).
2. **Opaque inner spheres ("balloons")** inside leaf clusters (expose faceted blobs and z-clipping stripes).
3. **Uniform identical spheres/clones** (destroy organic realism immediately).

Instead:
- Author **multi-generation woody skeletons** in Blender (fluted root flare -> gnarled trunk -> primary boughs -> forked secondary limbs -> twigs) with continuous bark UVs.
- Build **cupped 3D leaf sprigs / blossom clusters** with varied pitch, scale, and irregular canopy gaps so sunlight creates dappled shadows on walls and walkways.
- Use **hybrid custom normals** (blending local leaf normal with outward crown normal) + subtle subsurface/two-sided foliage shading (`MSM_TwoSidedFoliage`) so leaves catch crisp raking highlights while reading softly volumetric.
- Keep foreground trees framing—never obstructing—the Home establishing sightline.

## UE5 Instancing, Foliage & PCG

- Use **Instanced Static Meshes / Hierarchical ISM (HISM)**, **Foliage Tool**, or **PCG** (verified available in UE 5.9) for repeated shrubs, grass tufts, pebbles, and background woodland.
- Vary per-instance yaw (`0–360°`), gentle tilt (`±4–8°`), and scale (`0.82–1.22`), grounded slightly into terrain (`-2 to -8 cm` sink) so zero roots or flower stems hover on slopes.
- Guard VSM performance: set `WorldPositionOffsetDisableDistance` on wind-swaying foliage so distant trees stop invalidating Virtual Shadow Map pages every frame.

## Pass Gate
- Inspect close-up ground & branch junctions, canopy silhouette against sky, dappled ground shadows, and mid/far LOD transitions. Confirm zero hovering plants, zero tree-through-masonry clipping, and stable frame time when looking across dense foliage.
