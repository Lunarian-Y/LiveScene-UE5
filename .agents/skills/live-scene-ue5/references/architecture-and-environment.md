# Architecture & Real 3D Environment Design

## Responsibility
Guarantee that buildings, bridges, stairs, terrain, and connecting spaces read as authentic, solid three-dimensional architecture from every reachable viewpoint—Home, oblique, rear, aerial, low-angle, and close-up.

## Three-Tier Architectural Detail Hierarchy

1. **Primary Massing & Silhouette**:
   - Step volumes in plan and elevation so smaller roofs, eaves, porches, and bridges overlap major masses with clear parallax.
   - Verify the silhouette at Home with neutral grey materials before texturing.
2. **Secondary Structural Grammar (Real Geometry, Never Flat Decals)**:
   - **Wall thickness & openings**: Cut real doors, window reveals, archways, and colonnades with jambs, lintels, sills, and interior wall returns.
   - **Roof construction**: Build multi-tier eaves, upturned corners, ridge beams, hip rafters, exposed underside rafters/purlins, and corner finials so looking up under an eave looks structurally complete.
   - **Joinery & load paths**: Seat columns on stone plinths, carry roof loads through beams and brackets, seat bridge piers into terrain/waterbeds, and attach lanterns/railings via real brackets and posts.
   - **Stairs & thresholds**: Model real tread/riser steps with landings and side cheek walls matching the walkable grade.
3. **Tertiary Storytelling Props**:
   - Hanging lanterns, stone bollards, carved plaques/medallions (offset 8–20 mm proud of backing walls—never coplanar), iron hinges, drain pipes, benches, stepping stones.

## Grounding, Terrain & Transition Rules

- **No floating foundations**: Extend building plinths, retaining walls, and bridge abutments 30–100 cm *into* the terrain mesh so sloped ground never exposes hollow undersides.
- **Continuous paths**: Connect entryways, stairs, bridges, and courtyards into one continuous walkable route with clear vertical clearance (>= 220 cm headroom, >= 120 cm corridor width).
- **Waterfront & bank seams**: Shape terrain banks, shoreline boulders, and stone revetments together with the water level so water edges tuck naturally under stone/earth rather than terminating on a flat knife-edge plane.
- **Spatial depth & occlusion**: Use stepped ground terraces, framing foreground elements, midground architecture, and layered background hills/ridges so lateral movement produces strong parallax.

## Depth of Modeling vs. Exploration Bounds

- Model **every exterior face and accessible interior** reachable in Fly/Walk/Orbit modes (including rear facades, roof backs, bridge undersides, and visible interior bays behind openings).
- Completely sealed interiors outside permitted exploration bounds do not need full furnishing—only dark depth backing or parallax interior walls behind windows/doorways.

## Common Failure Modes & Acceptance Checks
- Inspect from **rear**, **45° oblique**, **low upward eave view**, and **ground-level bridge/stair approach**.
- Reject any build showing hovering plinths, z-fighting coplanar faces, single-sided missing backfaces, intersecting geometry without joinery, or raw untextured primitives.
