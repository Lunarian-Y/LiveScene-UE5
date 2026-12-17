# Project rules

- This repo develops the `live-scene-ue5` skill in `.agents/skills/live-scene-ue5/`.
- 本项目只交付 UE5 高画质 Windows 桌面版。需求梳理、流程图、制作和验收统一采用 Blender 资产 → Unreal Engine 5 → Windows 离线程序。无需询问平台选择，也不规划、推荐或预留浏览器版本。
- Put each new scene in its own folder under `scenes/<scene-name>/`. Do not write generated files anywhere else.
- Do not read, reuse or copy from existing folders in `scenes/` unless the user explicitly asks. Build each scene from the skill only.
- Do not modify files in `.agents/skills/` unless the user asks to improve the skill. Routine updates to the verification feature map below are authorized.

## 功能改动后的验证

每次改完功能，汇报前先读 [verify-live-scene-ue5](.agents/skills/verify-live-scene-ue5/SKILL.md) 和[地图](.agents/skills/verify-live-scene-ue5/references/features/README.md)里的对应页，按真实入口检查写入、状态变化及适用的重开回读。修复后复测，同步更新相关页和索引，再汇报证据和未验证项。界面提示、退出码或静态检查不能单独证明功能通过。
