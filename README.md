# LiveScene UE5

**English** · [简体中文](README.zh-CN.md)

`live-scene-ue5` turns concept art and scene briefs into explorable 3D environments for **Windows desktop**.

**Blender assets → Unreal Engine 5 real-time rendering and navigation → offline Windows build**

## Featured scene · Celestial Symphony · The Astral Staff

![A crystal treble clef and a grand piano temple connected by five glowing lines winding through a violet starfield](docs/showcase/celestial-symphony/panorama.png)

**[Watch the 56-second continuous flight (MP4, 89 MB)](docs/showcase/celestial-symphony/flight.mp4)** · [View the in-game controls in Chinese](docs/showcase/celestial-symphony/guide.png)

A single flight connects the views from three concept paintings. Fly through the crystal treble clef and follow the five lines of the staff past floating gardens. Beyond the last bend, a staircase of piano keys leads into the concert hall. Look up to see a star chart on the underside of the grand piano’s open lid.

| Along the staff | At the piano temple |
| :---: | :---: |
| ![Gold and silver lines curve past a floating flower garden toward the temple](docs/showcase/celestial-symphony/staff.png) | ![Black and white piano steps lead to floating instruments beneath a celestial chart](docs/showcase/celestial-symphony/temple.png) |

Captured in **Unreal Engine 5.9 on Windows**. The screenshots come from the Shipping build and the uninterrupted flight from the Development build. Free flight includes 18 camera presets. Press `1`, `2` or `3` for the three views above, `F8` to look back from the hall, or `Home` to return to the panorama.

## Featured scene · Crystal Harp Sanctuary

![A harp-shaped sanctuary reflected in a frozen lake under the aurora](docs/showcase/crystal-harp-sanctuary/lake.png)

**[Watch the 26-second walkthrough (MP4)](docs/showcase/crystal-harp-sanctuary/route.mp4)** · [Open the in-game controls](docs/showcase/crystal-harp-sanctuary/guide.png)

Two concept paintings guided one continuous space. Cross the frozen lake and climb the steps. The strings that trace the harp's silhouette outside now frame the path between crystal columns.

| The central aisle | Looking up from the steps |
| :---: | :---: |
| ![Crystal columns, vaulted arches and a golden dais reflected in the floor](docs/showcase/crystal-harp-sanctuary/hall.png) | ![The harp strings and curved frame above the entrance](docs/showcase/crystal-harp-sanctuary/low.png) |

Captured in **Unreal Engine 5.9 · Windows Shipping**. The scene has ten camera presets and four ways to explore. Fly with `F`, walk with `G`, orbit with `O` or start the guided tour with `P`. Press `Tab` for the Chinese control guide and `H` for a clear view.

The repository includes the captures. The Windows build and editable projects stay in the local scene workspace.

## Repository Layout

```text
.
├── AGENTS.md                           # Workspace isolation & scene-building rules
├── .gitignore                          # Ignores all local scene projects and caches
├── docs/showcase/                      # Screenshots and walkthroughs for the README
├── scenes/                             # Each generated scene lives in scenes/<scene-name>/
├── .agents/skills/verify-live-scene-ue5/  # Verification steps by feature
└── .agents/skills/live-scene-ue5/
    ├── SKILL.md                        # Skill entry point, routing rules & 11-step pipeline
    ├── assets/                         # C++ runtime & project config templates
    ├── references/                     # 17 specialist guides (loaded on demand)
    ├── scripts/                        # UE5, Blender, packaging and QA tools
    └── tests/                          # Integrity checks and regression tests
```

## Quick Start

Open this repository with a skill-capable coding agent and invoke `/live-scene-ue5` (or `$live-scene-ue5`). Provide a reference concept image or clear scene brief specifying:
- Camera starting point, explorable areas, and close-up hero details
- Lighting mood / time of day and optional Tripo sculpture authorization
- Target PC, resolution and frame rate preferences, if known

### Cross-Project Use

Copy `.agents/skills/live-scene-ue5/` into another project's `.agents/skills/` directory (or into `~/.agents/skills/` for global use), keeping `SKILL.md`, `assets/`, `references/`, `scripts/`, and `tests/` intact.

## Production Guides

| Topic | Reference |
| --- | --- |
| Skill entry point & pipeline | [SKILL.md](.agents/skills/live-scene-ue5/SKILL.md) |
| How to verify changes | [Verification skill](.agents/skills/verify-live-scene-ue5/SKILL.md) · [Feature map](.agents/skills/verify-live-scene-ue5/references/features/README.md) |
| Environment, UE 5.x DDC & MSVC rules | [environment-and-compatibility.md](.agents/skills/live-scene-ue5/references/environment-and-compatibility.md) |
| Reference analysis & Home camera | [reference-analysis.md](.agents/skills/live-scene-ue5/references/reference-analysis.md) |
| Blender-to-UE5 asset pipeline | [blender-asset-pipeline.md](.agents/skills/live-scene-ue5/references/blender-asset-pipeline.md) |
| PBR materials, lighting & atmosphere | [materials-and-textures.md](.agents/skills/live-scene-ue5/references/materials-and-textures.md) · [lighting-and-atmosphere.md](.agents/skills/live-scene-ue5/references/lighting-and-atmosphere.md) |
| Navigation, performance & visual QA | [camera-and-navigation.md](.agents/skills/live-scene-ue5/references/camera-and-navigation.md) · [performance-and-scalability.md](.agents/skills/live-scene-ue5/references/performance-and-scalability.md) · [visual-qa.md](.agents/skills/live-scene-ue5/references/visual-qa.md) |
| Windows packaging & troubleshooting | [packaging-and-delivery.md](.agents/skills/live-scene-ue5/references/packaging-and-delivery.md) · [troubleshooting-and-recovery.md](.agents/skills/live-scene-ue5/references/troubleshooting-and-recovery.md) |

## Integrity and regression checks

Run these on Windows with Python, Pillow and psutil. For scene-local temporary files, follow the [verification setup](.agents/skills/verify-live-scene-ue5/SKILL.md).

```sh
python .agents/skills/live-scene-ue5/tests/test_skill_integrity.py
python .agents/skills/live-scene-ue5/tests/test_release_checks.py -v
```
