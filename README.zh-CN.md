# LiveScene UE5

[English](README.md) · **简体中文**

`live-scene-ue5` 将概念图和场景描述转化为可自由漫游的 **UE5 高画质 Windows 桌面场景**。

**Blender 资产制作 → Unreal Engine 5 实时渲染与漫游 → Windows 离线运行包**

## 作品展示 · 星空乐谱回廊

![紫色星空下，五条发光的谱线从水晶高音谱号蜿蜒通向三角钢琴形的神殿](docs/showcase/celestial-symphony/panorama.png)

**[观看 56 秒连续飞行实录（MP4，89 MB）](docs/showcase/celestial-symphony/flight.mp4)** · [查看游戏内中文操作指南](docs/showcase/celestial-symphony/guide.png)

一条航线串起了三张概念图里的景致。穿过水晶高音谱号，沿着五线谱飞过一座座浮空花园。转过最后一道弯，顺着黑白琴键铺成的阶梯飞入演奏厅。抬头望去，星盘就镶在三角钢琴掀起的琴盖内侧。

| 沿五线谱飞行 | 钢琴神殿入口 |
| :---: | :---: |
| ![金银相间的谱线绕过浮空花园，向远处的神殿延伸](docs/showcase/celestial-symphony/staff.png) | ![沿黑白琴键阶梯仰望，乐器悬浮在星盘下方](docs/showcase/celestial-symphony/temple.png) |

画面采自 **Unreal Engine 5.9 · Windows**。截图来自正式版（Shipping），连续飞行录像来自开发版（Development）。场景支持自由飞行，设有 18 个预设机位。按 `1`、`2`、`3` 分别切换到上面三幅画面的视角，按 `F8` 从演奏厅回望来路，按 `Home` 返回全景。

## 作品展示 · 冰晶竖琴殿

![极光下的冰晶竖琴殿，巨大的琴框和灯火倒映在冰湖上](docs/showcase/crystal-harp-sanctuary/lake.png)

**[观看 26 秒实机漫游（MP4）](docs/showcase/crystal-harp-sanctuary/route.mp4)** · [查看游戏内中文操作指南](docs/showcase/crystal-harp-sanctuary/guide.png)

两张概念图里的外景与内殿，连成了一段可以走完的路。从冰湖踏上长阶，远处勾勒出竖琴轮廓的琴弦，走近后便分列在晶柱与中轴步道两侧。

| 殿内中轴 | 阶前仰望 |
| :---: | :---: |
| ![冰面映出晶柱、拱顶和尽头的暖金色圆台](docs/showcase/crystal-harp-sanctuary/hall.png) | ![从台阶仰望琴弦与弯曲的琴框](docs/showcase/crystal-harp-sanctuary/low.png) |

画面采自 **Unreal Engine 5.9 · Windows 正式版（Shipping）**。场景设有十个预设机位和四种漫游模式。按 `F` 飞行、`G` 步行、`O` 环绕、`P` 自动导览。按 `Tab` 展开中文指南，按 `H` 隐藏界面。

仓库收录实机截图与录像。Windows 运行包和可编辑源工程保留在本机场景工作区。

## 目录结构

```text
.
├── AGENTS.md                           # 仓库隔离与场景开发规则
├── .gitignore                          # 完整忽略本机场景工程与缓存
├── docs/showcase/                      # README 展示用的实机截图和录像
├── scenes/                             # 每个独立场景存放在 scenes/<scene-name>/
├── .agents/skills/verify-live-scene-ue5/  # 按功能组织的验收步骤
└── .agents/skills/live-scene-ue5/
    ├── SKILL.md                        # 技能入口、触发路由与核心生产管线
    ├── assets/                         # C++ 运行时与工程配置模板
    ├── references/                     # 17 份按需加载的专业参考指南
    ├── scripts/                        # UE5/Blender/打包/性能与交付验收脚本
    └── tests/                          # 技能完整性检查和回归测试
```

## 快速开始

在支持技能的编程智能体中打开本仓库，调用 `/live-scene-ue5`（或 `$live-scene-ue5`）。附上概念参考图或场景文字说明，明确：
- 主视角构图、可探索区域与需要近距特写的主景细节
- 光影氛围（如明暗倾向、时段/天气）以及是否授权使用 Tripo 辅助生成复杂有机雕塑
- 目标电脑配置、分辨率和帧率偏好（如已知）

### 跨项目复用

将整个 `.agents/skills/live-scene-ue5/` 目录复制到目标项目的 `.agents/skills/`（或全局 `~/.agents/skills/`）中，并保留其中的 `SKILL.md`、`assets/`、`references/`、`scripts/` 与 `tests/`。

## 制作指南

| 想解决的问题 | 对应文档 |
| --- | --- |
| 技能触发规则与 11 步总流程 | [SKILL.md](.agents/skills/live-scene-ue5/SKILL.md) |
| 改动后如何验收 | [验证技能](.agents/skills/verify-live-scene-ue5/SKILL.md) · [功能地图](.agents/skills/verify-live-scene-ue5/references/features/README.md) |
| UE5/Blender 环境检测、DDC 与 MSVC 兼容 | [environment-and-compatibility.md](.agents/skills/live-scene-ue5/references/environment-and-compatibility.md) |
| 参考图量化测量与基准 Home 相机 | [reference-analysis.md](.agents/skills/live-scene-ue5/references/reference-analysis.md) |
| Blender 米制导出、UV 与碰撞代理 | [blender-asset-pipeline.md](.agents/skills/live-scene-ue5/references/blender-asset-pipeline.md) |
| PBR 材质、Lumen/VSM 光影与大气雾 | [materials-and-textures.md](.agents/skills/live-scene-ue5/references/materials-and-textures.md) · [lighting-and-atmosphere.md](.agents/skills/live-scene-ue5/references/lighting-and-atmosphere.md) |
| 漫游控制、性能剖析与多视角视觉 QA | [camera-and-navigation.md](.agents/skills/live-scene-ue5/references/camera-and-navigation.md) · [performance-and-scalability.md](.agents/skills/live-scene-ue5/references/performance-and-scalability.md) · [visual-qa.md](.agents/skills/live-scene-ue5/references/visual-qa.md) |
| Windows 离线打包与常见故障排查 | [packaging-and-delivery.md](.agents/skills/live-scene-ue5/references/packaging-and-delivery.md) · [troubleshooting-and-recovery.md](.agents/skills/live-scene-ue5/references/troubleshooting-and-recovery.md) |

## 技能自检与回归测试

在装有 Python、Pillow 和 psutil 的 Windows 上执行。按[验证技能](.agents/skills/verify-live-scene-ue5/SKILL.md)设置场景内的临时目录。

```sh
python .agents/skills/live-scene-ue5/tests/test_skill_integrity.py
python .agents/skills/live-scene-ue5/tests/test_release_checks.py -v
```
