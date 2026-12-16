# Lighting, Sky, Atmosphere & UE5 Rendering Features

## Responsibility
Deliver coherent, physically grounded real-time lighting and atmospheric depth while choosing UE5 rendering features (Nanite, Lumen, VSM, TSR, Volumetric Fog/Clouds) based on verified hardware capability and empirical visual/performance tradeoffs.

## Critical UE5 Movable Lighting Rule
When `r.AllowStaticLighting=False` (standard UE5 Lumen + VSM workflow):
- **Every `DirectionalLight`, `SkyLight`, `PointLight`, `SpotLight`, and `RectLight` MUST be `ComponentMobility.MOVABLE`.**
- Stationary or Static lights with static lighting disabled and unbuilt lightmaps will render **completely black** in packaged builds!
- Set `atmosphere_sun_light = True` on the primary `DirectionalLight` and `real_time_capture = True` on the `SkyLight` so sky scattering, clouds, indirect bounce, and reflections automatically stay directionally coherent.

## UE5 Rendering Feature Decision Matrix

Evaluate per project and hardware (never blindly enable every expensive feature):

| Feature | Best Used For | Hardware / Cost | Known Limitations | Verified Fallback |
| --- | --- | --- | --- | --- |
| **Nanite** | Dense static opaque architecture, cliffs, statues | DX12 SM6 GPU; low draw-call cost for high-poly opaque | Does not support translucent materials; thin foliage cards need `Preserve Area` or traditional LODs | Standard Static Mesh + auto/authored LOD0–LOD3 |
| **Lumen GI & Reflections** | Dynamic exterior/interior bounce light, eave fill, mirror/water reflections | DX12 SM6; Software RT works on mid-tier GPUs (RTX 4060 8 GB); Hardware RT higher VRAM/GPU cost | Can exhibit temporal boil in thin foliage or small bright emissives; needs clean mesh SDFs / two-sided thickness | Lower `ScreenProbeGather.DownsampleFactor`, SSR + Reflection Captures on Performance tier |
| **Virtual Shadow Maps (VSM)** | Crisp sun & local shadows matching fine architecture | High resolution; moderate VRAM/cache cost | Animated foliage WPO invalidates VSM pages every frame (major GPU spike!) | Disable WPO shadow invalidation at distance (`WorldPositionOffsetDisableDistance`) or use Cascaded Shadow Maps on low tier |
| **TSR / DLSS** | Temporal antialiasing & upscaling | TSR built-in everywhere; DLSS requires NVIDIA RTX + verified installed plugin | Aggressive motion vectors or thin subpixel geometry can ghost | Tune `r.TSR.*` / keep native 100% ScreenPercentage for reference benchmarks; never claim DLSS unless plugin verified |
| **Volumetric Clouds & Fog** | Layered aerial perspective, golden-hour shafts, valley mist | Moderate-to-high pixel shader cost | Over-dense fog washes out foreground contrast | Height-based `ExponentialHeightFog` (non-volumetric) on Performance tier |

## Exposure & Color Management Discipline

- Place an unbound **`PostProcessVolume`** (`unbound = True`) in every level.
- Clamp or fix exposure (`AutoExposureMinBrightness` / `AutoExposureMaxBrightness` tightly bounded, e.g. `0.8–1.5`, or `Manual` exposure) so walking under eaves or panning toward sky never causes jarring brightness drift or invalidates version-to-version screenshot comparisons.
- Use ACES filmic tone mapping (UE5 default) and verify dark shadow legibility, eave underside bounce, and non-clipped bright stone/water highlights.

## Lighting Verification Checklist
1. Single coherent sun azimuth/elevation shared by `DirectionalLight`, `SkyAtmosphere`, `VolumetricCloud`, water specular, and foliage translucency.
2. Check eave undersides and doorways for readable indirect fill (Lumen bounce + SkyLight) without light leaks through thin walls.
3. Check contact shadows where plinths, columns, boulders, and stairs meet ground.
4. Verify atmospheric perspective separates foreground, midground, and distant ridges without washing out foreground darks.
5. Check moving camera stability for shadow flicker, reflection popping, and TSR ghosting.
