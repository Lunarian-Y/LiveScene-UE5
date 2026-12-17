# Reference Analysis & Canonical Home Camera

## Responsibility
Extract measurable composition, perspective, scale, and lighting cues from user-provided concept art, separate measurements from estimates, and lock one reusable **Home** camera definition shared between Blender, UE5 blockout, visual QA, and final runtime reset.

## When to Use
- Mode A (single or multi-image concept art).
- Mode B (text-driven) to establish a disciplined establishing shot before modeling.

## Concept Art Analysis Checklist

Inspect the primary reference image directly with `read_file` and record in `PROGRESS.md` / `ASSET_MANIFEST.json`:

| Category | Measured Directly from Image | Inferred / Estimated (Mark Clearly) |
| --- | --- | --- |
| Framing | Exact pixel width × height, aspect ratio (e.g. `16:9`, `2.35:1`, `4:3`) | Intended display crop vs. letterbox policy |
| Camera & Perspective | Horizon Y-fraction, primary vanishing points, vertical convergence | Camera elevation (cm), horizontal/vertical FOV, focal length |
| Subject & Landmarks | Subject screen height/width ratio, bounding box percentages, landmark screen coordinates | Real-world building heights, road width, bridge span (meters/cm) |
| Depth Layers | Foreground frame elements, midground hero, far background silhouettes & negative spaces | Intervening distances and hidden rear/side layout |
| Light & Atmosphere | Primary shadow angle, sunlit vs. shaded planes, key/fill contrast ratio, fog tint & falloff | Sun azimuth/elevation, skylight tint, fog density, time of day |
| Narrative & Palette | Dominant/accent color families, saturation ceiling, focal storytelling props | Material roughness/wear cues and secondary detailing |

## Blender ↔ UE5 Camera & FOV Conversion

Do **not** copy raw camera FOV numbers blindly between Blender and UE5:

- **Blender** `camera.lens` (mm) + `sensor_width` (default 36 mm) with `sensor_fit = 'AUTO'` defines horizontal FOV for landscape frames:
  - `HFOV_deg = 2 * atan(sensor_width / (2 * focal_length_mm)) * (180 / pi)`
  - `VFOV_deg = 2 * atan(tan(HFOV_rad / 2) / aspect) * (180 / pi)`
- **UE5 `CameraComponent`** (`FieldOfView`) uses **Horizontal FOV (degrees)** by default when `AspectRatioAxisConstraint` is `AspectRatio_MaintainXFOV` (UE default for widescreen), whereas `CineCameraComponent` uses physical `CurrentFocalLength` + `Filmback.SensorWidth` / `SensorHeight`.
- **Rule**: Prefer matching physical focal length + filmback (`36 mm × 20.25 mm` for `16:9`) or explicitly compute `HFOV` from the reference aspect ratio and verify `AspectRatioAxisConstraint` in `DefaultEngine.ini`.

## Canonical Home Camera Definition

Store one authoritative Home definition in `ASSET_MANIFEST.json` and mirror it into `BP_LiveScenePawn` / `HomeCamera` actor:

```json
"home_camera": {
  "location_cm": [-720.0, -40.0, 215.0],
  "rotation_deg": [-8.0, 0.0, 0.0],
  "fov_deg": 55.0,
  "aspect_ratio": 1.7778,
  "exposure_mode": "manual_or_clamped",
  "sun_rotation_deg": [-34.0, 38.0, 0.0],
  "time_of_day": "late_afternoon",
  "reset_semantics": "camera_only"
}
```

- Always ask or explicitly document whether `Home` resets **camera only** or **camera + world time/animation**. Never change existing reset semantics silently during a revision.
- Resolve impossible painterly perspective in favor of **recognizable silhouette + physically walkable 3D space**.

## Reconciling an exterior and an interior

1. Match each camera independently. Write down its aspect ratio, horizontal or vertical FOV convention, eye height and normalized landmark positions. Check framing after a window resize.
2. Put the entrance threshold, stair landing, column spacing and central focal point on the same metric plan. Use a person or stair rise as a scale estimate. Label unseen backs, foundations and side routes as inferred.
3. When an exterior motif blocks the interior path, test a second geometry arrangement before detailing. For example, split suspended strings into layers on either side of the entrance. Compare silhouette, door clearance, sight line to the focal point and the reverse view.
4. Walk from the first camera to the second without a preset jump, turn around and retrace the route. Inspect the side and underside during the transition. Keep a continuous capture plus clean stills from both matched views.

## Visual Comparison Deliverables (When Reference Exists)

1. Side-by-side Reference vs. UE5 Home screenshot at identical aspect ratio (UI hidden).
2. Grayscale value-hierarchy check (downscaled to verify light/dark grouping, eave shadow contrast, and atmospheric separation).
3. Landmark position deviation note and silhouette overlay when alignment is critical.
4. High-zoom detail crops of hero architecture, sculpture, and junctions.

## Prohibited Shortcuts
- Never project the concept art onto a background plane/skybox to fake 3D architecture.
- Never replace walkable buildings with flat perspective cards or pre-rendered video loops.
- Distant sky domes, volumetric clouds, and verified far-horizon backdrops are allowed only beyond the explorable zone.

## Pass Gate
- Reference measurements vs. estimates documented; Home camera parameters locked; blockout Home screenshot matches main silhouette, horizon, and framing before detailing begins.
