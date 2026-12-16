# LiveScene UE5

[English](README.md) · **简体中文**

`live-scene-ue5` 是面向编程智能体的 **Unreal Engine 5 实时 3D 场景制作技能**：以 **Blender** 负责可编辑资产建模与导出、以 **UE5** 负责材质/Lumen 光影/大气/漫游控制与离线打包，最终交付双击可独立运行的 **Windows `.exe`** 及完整的 **UE5 + Blender 源码工程**。

## 目录结构

```text
.
├── AGENTS.md                           # 仓库隔离与场景开发规则
├── .gitignore                          # 忽略生成的 scenes/ 与 Python 缓存
├── scenes/                             # 每个独立场景存放在 scenes/<scene-name>/
└── .agents/skills/live-scene-ue5/
    ├── SKILL.md                        # 技能入口、触发路由与核心生产管线
    ├── assets/                         # C++ 运行时与工程配置模板
    ├── references/                     # 17 份按需加载的专业参考指南
    ├── scripts/                        # UE5/Blender/打包/性能与交付验收脚本
    └── tests/                          # 技能完整性与触发路由自检测试
```

## 快速开始

在支持技能的编程智能体中打开本仓库，调用 `/live-scene-ue5`（或 `$live-scene-ue5`）。附上概念参考图或场景文字说明，明确：
- 主视角构图、可探索区域与需要近距特写的主景细节
- 光影氛围（如明暗倾向、时段/天气）以及是否授权使用 Tripo 辅助生成复杂有机雕塑
- 期望交付物（离线 `Windows/<Project>.exe`、可编辑 UE5/Blender 工程、多视角与原画对比图）

### 跨项目复用

将整个 `.agents/skills/live-scene-ue5/` 目录复制到目标项目的 `.agents/skills/`（或全局 `~/.agents/skills/`）中，并保留其中的 `SKILL.md`、`assets/`、`references/`、`scripts/` 与 `tests/`。

## 制作指南

| 想解决的问题 | 对应文档 |
| --- | --- |
| 技能触发规则与 11 步总流程 | [SKILL.md](.agents/skills/live-scene-ue5/SKILL.md) |
| UE5/Blender 环境检测、DDC 与 MSVC 兼容 | [environment-and-compatibility.md](.agents/skills/live-scene-ue5/references/environment-and-compatibility.md) |
| 参考图量化测量与基准 Home 相机 | [reference-analysis.md](.agents/skills/live-scene-ue5/references/reference-analysis.md) |
| Blender 米制导出、UV 与碰撞代理 | [blender-asset-pipeline.md](.agents/skills/live-scene-ue5/references/blender-asset-pipeline.md) |
| PBR 材质、Lumen/VSM 光影与大气雾 | [materials-and-textures.md](.agents/skills/live-scene-ue5/references/materials-and-textures.md) · [lighting-and-atmosphere.md](.agents/skills/live-scene-ue5/references/lighting-and-atmosphere.md) |
| 漫游控制、性能剖析与多视角视觉 QA | [camera-and-navigation.md](.agents/skills/live-scene-ue5/references/camera-and-navigation.md) · [performance-and-scalability.md](.agents/skills/live-scene-ue5/references/performance-and-scalability.md) · [visual-qa.md](.agents/skills/live-scene-ue5/references/visual-qa.md) |
| Windows 离线打包与常见故障排查 | [packaging-and-delivery.md](.agents/skills/live-scene-ue5/references/packaging-and-delivery.md) · [troubleshooting-and-recovery.md](.agents/skills/live-scene-ue5/references/troubleshooting-and-recovery.md) |

## 技能完整性自检

```sh
python .agents/skills/live-scene-ue5/tests/test_skill_integrity.py
```
