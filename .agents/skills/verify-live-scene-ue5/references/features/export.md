## Sub-features

- Blender 源文件是可编辑的模型。
- 导出按名字前缀或指定对象选模型。
- FBX 和 GLB 是两种交接格式。
- 碰撞体决定玩家能否穿过模型。
- 严格检查用来拦住缺 UV 或缩放未应用的网格。

## How to get to it (user POV)

- 在 Blender 打开本次 .blend，选中要交付的模型。
- 在右侧大纲里看名字，默认选 SM_ 开头的网格。
- 另存测试副本，记下尺寸、原点和贴图。
- 把 $blend 指向副本，从 PowerShell 调用已安装的 Blender。
- 运行 `blender -b --python "$s/blender_export_ue5.py" -- --blend "$blend" --out-dir "$r/export" --manifest "$r/export.json" --strict-qa`。

## 怎么验证

- 重开源文件，确认网格可编辑，贴图能找到。
- 回读 export.json，逐个核对输出文件和对象名。
- 把导出文件导进空场景，量一条已知长度的边。
- 核对朝向、脚底原点、材质槽和碰撞体。
- 用 --objects 指定单件，确认未选物件没有混入。
- 涉及 GLB 时用 --format glb 换空目录再试。
- 用缺 UV 的测试网格跑严格检查，确认能识别失败。

## Gotchas

- Blender 控制台有报错时还要检查实际退出状态和清单。
- 空目录能排除上轮导出残留。
- 导出物存在也可能是错误的对象。
- 碰撞体是否挡门要进 UE 实走。
- 改了源文件要重新导出，别只看旧预览。
