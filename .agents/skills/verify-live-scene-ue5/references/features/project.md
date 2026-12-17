## Sub-features

- 建项创建工程、默认地图配置和输入设置。
- 默认地图是启动时要加载的关卡。
- 蓝图与可选 C++ 模板共用建项入口。
- PROGRESS.md 记进度和下一步。
- ASSET_MANIFEST.json 记资源和路径。

## How to get to it (user POV)

- 用户从对话要求新建 UE5 场景，或明确指定要继续的场景。
- 新建测试用空目录，工程名用无空格的英文。
- 运行 `python "$s/init_ue5_project.py" --scene-dir "$r" --project-name Probe --default-map /Game/Maps/L_Probe`。
- 打开 Source/Unreal，找到 Probe.uproject。
- 继续时先读指定场景根目录的进度和清单。

## 怎么验证

- 用新进程解析工程 JSON，核对 EngineAssociation。
- 打开 Config/DefaultEngine.ini，确认默认地图写入 L_Probe。
- 核对 DefaultGame、DefaultInput、DefaultScalability 三份 ini。
- 回读清单和进度，对照工程名、地图和磁盘路径。
- 在测试配置末尾加一行注释，原命令再跑一次。
- 应拒绝重复创建，注释和原文件内容都保留。
- 改 C++ 模板时用另一新目录加 --with-cpp，核对源码并编译。
- 续做时核实最后成功的包仍在，再从未完成的一步往下做。
- 核对本轮需求、最后验收记录和资源包哈希。区分重新打包、重导资产、重建控制器和重新建模，检查所选入口没有覆盖无关的手工修改。

## Gotchas

- 写入地图路径不会创建关卡，建好关卡后才测启动。
- 不要在用户工程上用 --force 测覆盖。
- 路径有空格时，缓存目录少引号曾导致路径被截断。
- 模板里的待填内容不能当作实际进度。
