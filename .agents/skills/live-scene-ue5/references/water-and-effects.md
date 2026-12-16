# Water Systems & Real-Time Effects

## Responsibility
Deliver physically convincing water surfaces, shorelines, waterfalls, and subtle atmospheric particle effects (Niagara) that stay coherent with the scene lighting, reflections, and performance budget.

## Choosing the Right Water Route in UE5

| Route | Best For | Pros | Limitations / Caution |
| --- | --- | --- | --- |
| **Custom Authored Water Mesh + UE5 Material** (`M_LiveScene_Water`) | Ponds, canals, moats, terraced streams, architectural reflecting pools | Exact shape control from Blender, zero Landscape dependency, fast cook & predictable reflections, works cleanly in headless automation | Requires authored shore blending/foam masks and custom waterfall meshes |
| **UE5 `Water` Plugin** (Experimental, verified present in UE 5.9) | Large oceans, spline rivers, lakes integrated with UE5 Landscape | Built-in Gerstner waves, buoyancy, landscape carving | Experimental status; requires Landscape actor and extra setup for tight architectural banks |

## Water Visual Craft Checklist

1. **Shoreline & bank contact**: Tuck the water mesh cleanly beneath terrain banks, stepping stones, and bridge piers. Add darkened wet-rock zones (`20–40 cm` above waterline with low roughness `0.15–0.28`) so water feels physically wet rather than intersecting dry stone.
2. **Optical balance**:
   - Low roughness (`0.03–0.08`) and Fresnel reflection: look steeper down -> see deeper/darker absorption and submerged stones; look at grazing angles -> reflect sky, pavilion, and foliage cleanly.
   - Drive subtle multi-direction normal ripples using dual scrolling panners (`MaterialExpressionTime` + `MaterialExpressionPanner`) at non-commensurate speeds/tilings so no obvious grid repetition appears.
3. **Streams & waterfalls (when present)**:
   - Model acceleration over the lip, main falling sheet, thinner side streams, plunge-pool foam rings, and Niagara mist/spray at the impact base.
   - Align flow direction strictly along the channel—verify from a fixed camera that water does not slide sideways.
4. **Floating objects (when present)**:
   - Drive surface wave height and floating prop bob/pitch from matching phase/amplitude math so boats or lily pads never lift clear of or sink through the water.

## Real-Time Effects (Niagara & Ambient FX)

- Use **Niagara** (verified available in UE 5.9) for subtle, physically justified atmosphere: drifting petals/leaves, dust motes in sunbeams, waterfall mist, hearth/incense smoke, or warm lantern fireflies.
- Bound particle spawn counts, overdraw area, and GPU simulation bounds so close-up views through translucent sprites never stall GPU frame time.

## Pass Gate
- Inspect low-angle grazing reflection view, high-angle depth view, and close-up shoreline/pier contact. Confirm animated ripples move smoothly, reflections align with sky/architecture, shore has zero harsh gap, and frame time stays within budget when looking across water.
