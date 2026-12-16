# Multi-Angle Visual QA & Iterative Revision

## Responsibility
Close the visual feedback loop: every meaningful build change must be launched, screenshotted, visually inspected by opening the PNG images directly, compared against reference/baseline, and fixed at its owning source until defects are eliminated.

## Mandatory Closed Loop
```
Real Runtime Build -> Capture Screenshots -> Open & Inspect PNGs (read_file)
  -> Compare vs. Reference / Baseline -> Log Defects + Owning Source
  -> Fix in Blender / UE5 Source -> Re-export / Rebuild -> Re-verify View + Adjacent View
```
**Never generate screenshots without opening and inspecting them.**

## 14-View Inspection Matrix

Select all views applicable to the scene:

1. **Home Establishing View** (exact concept aspect & FOV)
2. **Hero Building Front** (straight-on proportion & openings)
3. **Left Oblique (3/4)** (depth overlap & side returns)
4. **Right Oblique (3/4)** (shadow side & roof layering)
5. **Rear Elevation** (complete back modeling—no hollow shells)
6. **High Aerial / Bird's-Eye** (overall layout, rooflines, terrain continuity)
7. **Low Ground Upward** (eave undersides, rafters, brackets, tower/pavilion scale)
8. **Approach & Entry Route** (stairs, thresholds, corridor clearance)
9. **Hero Macro Close-Up** (sculpture/prop geometry, bevels, PBR texture sharpness)
10. **Structural Junctions** (column-to-plinth, beam-to-roof, bridge pier contact)
11. **Terrain & Foundation Contact** (seated footings—zero floating corners)
12. **Water & Shoreline** (if present: grazing reflection, depth tint, wet bank seam)
13. **Foliage & Motion Close-Up** (if present: branch attachment, 3D leaves, no floating plants)
14. **Traversal Key Turns** (verify zero clipping, camera penetration, or sudden LOD pops)

## Defect Checklist (Inspect Every Still)
- Concept fidelity & main silhouette proportion
- Spatial completeness (rear/underside geometry)
- Material accuracy & texel crispness (no UV stretching or blurry streaming stalls)
- Interpenetration / clipping / floating props or foundations
- Inverted normals or coplanar z-fighting flicker
- Lighting leaks, missing contact shadows, blown highlights, crushed unreadable shadows
- Distant aliasing shimmer, TSR motion ghosting, harsh LOD popping, or UI/debug overlay leakage

## Temporal Accumulation & Regression Discipline

- UE5 Lumen + TSR accumulate temporally across frames. Allow **3–6 seconds of warmup** at a stationary camera before capturing a clean still, and capture screenshots in a **dedicated clean run** (no `CsvProfiler frame:` or `Stat` debug overlays).
- On HiDPI Windows displays, ensure DPI awareness (`SetProcessDpiAwarenessContext(-4)`) when capturing windows or use UE5's native `Shot` / `HighResShot` output so captures match exact client dimensions.
- Establish baseline frame-to-frame variance before setting automated pixel-diff thresholds.

## Real-Time vs. Offline Render Separation
- **Movie Render Queue (MRQ)** or Path Tracer stills may be delivered only as clearly labeled supplementary showcase renders.
- **Visual QA acceptance MUST use actual real-time runtime screenshots** from the packaged Windows executable (or identical real-time viewport config during intermediate passes).
