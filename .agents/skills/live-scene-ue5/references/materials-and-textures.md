# PBR Materials & Texture System (UE5)

## Responsibility
Ensure physically plausible, VRAM-disciplined PBR materials in Unreal Engine 5 with verified Blender-to-UE5 channel mapping, normal convention accuracy, and material-type craft standards.

## Channel & Color Space Contract

| Map | Suffix | Color Space | UE5 Compression | Notes |
| --- | --- | --- | --- | --- |
| Base Color | `_BC` | **sRGB** (`srgb=True`) | `TC_Default` (DXT1/BC7) | Dielectric albedo generally 0.04–0.85 sRGB; avoid pure black (`<0.02`) or pure white (`>0.90`) |
| ORM (Packed) | `_ORM` | **Linear** (`srgb=False`) | `TC_MASKS` | **R = Ambient Occlusion**, **G = Roughness**, **B = Metallic** |
| Normal | `_N` | **Linear** (`srgb=False`) | `TC_NORMALMAP` (BC5) | UE5 expects **DirectX (`Y-`)**. If exported from Blender as OpenGL (`Y+`), set `flip_green_channel=True` once—never double-flip |
| Emissive | `_E` | **sRGB** (`srgb=True`) | `TC_Default` | Multiply by scalar `EmissiveStrength`; verify non-bloomed detail legibility |
| Opacity / Mask | `_A` or BC Alpha | **Linear** (`srgb=False`) | `TC_Alpha` / `TC_Masks` | Use `BLEND_Masked` for foliage/cutouts; reserve `BLEND_Translucent` for real glass/water |

## Architecture: Master Materials + Material Instances

- Build a small set of clean Master Materials (`M_LiveScene_PBR`, `M_LiveScene_Foliage`, `M_LiveScene_Water`, `M_LiveScene_Glass`) and drive all scene surfaces via lightweight **`MaterialInstanceConstant`** (`MI_*`) assets.
- Expose `UVTiling`, `BaseColorTint`, `RoughnessScale`, `MetallicScale`, `EmissiveColor`, `EmissiveStrength`, and optional `DetailNormal` / `MacroVariation` parameters so lookdev tweaks require zero shader recompilation.
- Evaluate advanced UE5 techniques by asset need:
  - **World-Aligned Texture / Triplanar**: cliffs, retaining walls, large rock faces without visible UV seams.
  - **Vertex Painting / Height Lerp**: moss on stone steps, damp waterline darkened rock, weathered plaster bases.
  - **Decals**: localized stains, moss patches, carved inscriptions (keep decal draw overlap bounded).
  - **Trim Sheets**: repetitive timber beams, eaves, moldings, iron hardware.
  - **Virtual Texturing & Texture Streaming**: keep `r.Streaming.PoolSize` matched to GPU VRAM (e.g. 2000–3000 MB on an 8 GB VRAM GPU).

## Texel Density & Resolution Discipline

- Do **not** blindly set every texture to 4K/8K. Allocate by nearest camera distance and screen coverage:
  - Hero macro centerpiece: 2K–4K (4K–8K only if verified within VRAM budget).
  - Architecture walls/roofs/stone paving (tiling): 1K–2K tiled cleanly with macro variation.
  - Small props / background elements: 512–1K.

## Material Surface Craft Recipes

| Surface | Required Physical Cues | Typical Roughness / Metallic |
| --- | --- | --- |
| **Rock & Cliff** | Multi-scale fracture strata, chiseled/weathered faces, crevice grime, moss in upward/shaded pockets, darker glossy damp zones near water | Roughness `0.50–0.95` (wet `0.15–0.30`), Metallic `0.0` |
| **Wood & Timber** | Grain aligned strictly along beam/plank length, plank seams, end-grain contrast, subtle sun fading, worn edges, iron fastener stains | Raw weathered `0.55–0.92`; lacquered/painted `0.25–0.45` (chipped wood `0.80+`), Metallic `0.0` |
| **Architecture (Plaster/Tile/Stone)** | Per-tile shade variation, rain-drip streaks beneath eaves, subtle mortar/trowel micro-roughness, edge wear, distinct beam vs. wall roughness | Plaster `0.62–0.95`; glazed/slate tile `0.28–0.75`; bronze/iron hardware Metallic `0.85–1.0` dropping to `0.0` on rust/patina |
| **Stylized Projects** | Preserve the user's requested stylized value grouping, brush stroke scale, and color harmony—never force photorealistic noise onto stylized art | Match target art direction |

## Pass Gate
- All Texture2Ds have verified `srgb`, `compression_settings`, and `flip_green_channel` flags; Master Materials compile cleanly with `--gpu`; close-up screenshots confirm proper normal bevel lighting, zero UV stretching, and believable roughness breakup.
