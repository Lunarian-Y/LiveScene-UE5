# LiveScene UE5

**English** · [简体中文](README.zh-CN.md)

`live-scene-ue5` is an agent skill for building, refining, optimizing, packaging, and verifying real-time explorable 3D environments in **Unreal Engine 5** delivered as offline standalone **Windows `.exe`** builds plus full editable **UE5 + Blender** source projects.

## Repository Layout

```text
.
├── AGENTS.md                           # Workspace isolation & scene-building rules
├── .gitignore                          # Excludes generated scenes/ and Python caches
├── scenes/                             # Each generated scene lives in scenes/<scene-name>/
└── .agents/skills/live-scene-ue5/
    ├── SKILL.md                        # Skill entry point, routing rules & 11-step pipeline
    ├── assets/                         # C++ runtime & project config templates
    ├── references/                     # 17 specialist guides (loaded on demand)
    ├── scripts/                        # Verified UE5/Blender/packaging/QA automation scripts
    └── tests/                          # Skill integrity & trigger-routing tests
```

## Quick Start

Open this repository with a skill-capable coding agent and invoke `/live-scene-ue5` (or `$live-scene-ue5`). Provide a reference concept image or clear scene brief specifying:
- Camera starting point, explorable areas, and close-up hero details
- Lighting mood / time of day and optional Tripo sculpture authorization
- Required deliverables (standalone `Windows/<Project>.exe`, editable UE5 + Blender sources, comparison screenshots)

### Cross-Project Use

Copy `.agents/skills/live-scene-ue5/` into another project's `.agents/skills/` directory (or into `~/.agents/skills/` for global use), keeping `SKILL.md`, `assets/`, `references/`, `scripts/`, and `tests/` intact.

## Production Guides

| Topic | Reference |
| --- | --- |
| Skill entry point & pipeline | [SKILL.md](.agents/skills/live-scene-ue5/SKILL.md) |
| Environment, UE 5.x DDC & MSVC rules | [environment-and-compatibility.md](.agents/skills/live-scene-ue5/references/environment-and-compatibility.md) |
| Reference analysis & Home camera | [reference-analysis.md](.agents/skills/live-scene-ue5/references/reference-analysis.md) |
| Blender-to-UE5 asset pipeline | [blender-asset-pipeline.md](.agents/skills/live-scene-ue5/references/blender-asset-pipeline.md) |
| PBR materials, lighting & atmosphere | [materials-and-textures.md](.agents/skills/live-scene-ue5/references/materials-and-textures.md) · [lighting-and-atmosphere.md](.agents/skills/live-scene-ue5/references/lighting-and-atmosphere.md) |
| Navigation, performance & visual QA | [camera-and-navigation.md](.agents/skills/live-scene-ue5/references/camera-and-navigation.md) · [performance-and-scalability.md](.agents/skills/live-scene-ue5/references/performance-and-scalability.md) · [visual-qa.md](.agents/skills/live-scene-ue5/references/visual-qa.md) |
| Windows packaging & troubleshooting | [packaging-and-delivery.md](.agents/skills/live-scene-ue5/references/packaging-and-delivery.md) · [troubleshooting-and-recovery.md](.agents/skills/live-scene-ue5/references/troubleshooting-and-recovery.md) |

## Integrity Self-Check

```sh
python .agents/skills/live-scene-ue5/tests/test_skill_integrity.py
```
