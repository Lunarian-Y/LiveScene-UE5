---
name: verify-live-scene-ue5
description: 在本仓库改动 live-scene-ue5 的功能、脚本、模板或场景行为后，或用户要求验收、回归、维护功能地图时使用。按实际入口核对落盘、运行状态和重开结果，再更新对应地图并汇报。
---

# UE5 功能验证

1. 改完先从[功能地图](references/features/README.md)找受影响的页，跨区就读多页。新功能没有页时先补一页。只检查与改动有关的路径，全量回归按索引顺序走。
2. 先记录待测版本、输入、要观察的变化和失败条件。测试目录、实验副本和上次可用成品要分开。对照素材时核对资源包的哈希，启动器可能跨版本不变。
3. 按页走真实入口。命令行保留同次调用、退出码及独立回读，交互录下操作到稳定结果。涉及保存就退出重开，临时操作检查切换和恢复。用已知坏输入确认检查能发现问题。
4. 失败先修再复测。同步更新受影响页的叫法、入口、通过条件和已证实的坑，增删页同步索引。地图仍准确时注明已核对，不堆测试流水账。
5. 最后汇报测的版本、操作前后差异、证据位置、更新了哪页和未验证项。缺工具或权限时写清卡在哪一步，不能把部分通过报成全部通过。

## 证据标准

沿用 [poteto 的验证原则](https://github.com/poteto/verification-skill-example/blob/main/.cursor/skills/verify-atlas/SKILL.md#proof-bar)，按 UE5 制作环节区分证据。

| 问题 | 如何确认 |
| --- | --- |
| 可编辑项目保存成功了吗 | 关闭后用新进程打开，检查有效关卡、材质、碰撞、GameMode、Pawn、HUD 和所用资源 |
| 交互真的生效了吗 | 在打包程序里用键鼠触发，连续记录操作到稳定结果。核对镜头路径、界面和退出后的游戏子进程 |
| 这是本次实测吗 | 同次启动日志、CSV、截图和输入时间能相互对应。确认采样覆盖场景，记录有效窗口和被排除的样本 |
| 交付副本能独立运行吗 | 核对文件清单后解压到空目录，直接启动、操作、退出、重开。没有断网实测时单列说明 |

按改动覆盖成功、取消、错误、空输入和持久化路径。全量回归最后做[跨区检查](references/features/multi-surface-journeys.md)。报告分别列出通过、失败和未实测，附可复查的相对路径。

## 开跑前检查

在仓库根目录用 PowerShell。只使用本次新建或用户明确指定的场景，禁止搜索旧场景。下例为新测试目录，后续各页沿用变量。

```powershell
$d = '.agents/skills/live-scene-ue5'
$s = "$d/scripts"
$r = "scenes/verify-$([guid]::NewGuid().ToString('N').Substring(0,8))"
New-Item -ItemType Directory -Path $r -ErrorAction Stop
$env:PYTHONPYCACHEPREFIX = (Resolve-Path $r).Path + '/pycache'
python "$d/tests/test_skill_integrity.py"
if ($LASTEXITCODE) { throw 'Skill integrity failed' }
```

改打包、采集或交付脚本时，在同一 PowerShell 测试进程里将 `$env:TEMP` 和 `$env:TMP` 指向本轮测试目录的绝对路径，再运行 `python "$d/tests/test_release_checks.py" -v`。这些用例检查已知错误，仍须测试真实工程。

核对当前改动、脚本路径和测试对象。使用 UE 或 Blender 时按[环境页](references/features/setup.md)检查版本。运行成品前确认它来自本轮构建，记录包路径、时间和哈希，排除旧进程和旧报告。只关闭自己启动的进程。
各页的 `$u`、`$blend`、`$exe` 分别设为本次实际的工程、Blender 源文件和打包程序路径。命令后立即看 `$LASTEXITCODE`。
