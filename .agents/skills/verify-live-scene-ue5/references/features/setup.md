## Sub-features

- 本项目的场景需求默认使用 live-scene-ue5，只面向高画质 Windows 桌面版。
- 环境报告列出引擎、Blender 和硬件。
- 工具链指编译 C++ 要用的编译器和 Windows SDK。
- 蓝图路线可在没有兼容编译器时使用。
- 测试脚本检查文件、命令入口和模拟分流。

## How to get to it (user POV)

- 在本仓库的新对话里提出 UE5 Windows 场景需求。
- 分别试未指定平台、混列工具、明确排除网页版、仅要网页、单独改模型和只问概念。
- 用只读请求确认选了哪个 Skill，避免直接开工。
- 要查本机环境，从仓库根目录打开 PowerShell。
- 沿用验证 Skill 的变量，报告放在本次测试目录。

## 怎么验证

- 运行 `python "$s/env_check.py" --require-ue --require-blender --out "$r/env.json"`。
- 只用一种工具时只保留对应的必需参数。
- 用 `Get-Content -Raw -Encoding utf8 "$r/env.json" | ConvertFrom-Json` 回读。
- 核对 unreal_engines 和 blender 中的路径，实际打开所选版本。
- 逐个看目标引擎的 cpp_toolchain_compat，再决定能否编译。
- 必需的 UE 缺失应返回 2，仅缺必需的 Blender 应返回 3。
- 改入口时对照 tests/trigger_routing_cases.json 看真实选择。让新会话只整理制作流程图与交付清单，检查结果仅有 Blender 资产 → UE5 → Windows 离线包，且没有启动制作。
- 仅要网页的请求在项目范围外。混列工具或排除网页版时，不能追加可选网页方案。

## Gotchas

- 完整性测试用关键词模拟分流，不能证明新对话实际选对了。
- 命令能显示帮助，不代表能处理文件。
- 没加必需参数时空列表也可能正常退出。
- 有多个引擎时，总体推荐可能来自别的版本。
- 装过 Visual Studio 也可能遇到引擎禁用的编译器版本。
