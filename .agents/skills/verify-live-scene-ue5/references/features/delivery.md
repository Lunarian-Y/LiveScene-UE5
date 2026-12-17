## Sub-features

- 打包把工程变成 Windows 独立程序。
- 暂存目录用来隔开新包和上次可用包。
- 目录检查核对程序、依赖、源码、截图和说明。
- 离线验收检查程序能独立运行。
- 源码验收检查交付副本还能编辑。

## How to get to it (user POV)

- 在测试场景里记录旧包的路径和哈希。
- 运行 `python "$s/package_windows.py" --uproject "$u" --out-dir "$r/Windows_Dev" --config Development --log-out "$r/package-dev.log"`。
- 交付 Shipping 时改用专用 Windows 目录和独立日志。核对 promoted、runtime_checks 和 previous_build。
- 运行 `python "$s/verify_delivery.py" --delivery-dir "$r" --out "$r/delivery.json"`。
- 用户解压后打开 README.md，再双击 Windows 下的程序。

## 怎么验证

- 回读 delivery.json，逐项查失败原因和 primary_exe。
- 用 `Get-FileHash $exe -Algorithm SHA256` 核对 primary_exe_sha256。
- 核对实际资源包和依赖，离线从交付副本启动。
- 确认加载目标地图，试移动、Home、退出和重启。
- 从 Source/Unreal 和 Source/Blender 重开源码，查缺失引用。
- 打开 Review/Screenshots 的图片，对照同版成品。
- 改打包流程时在隔离副本制造打包失败，确认旧包哈希不变且能启动。
- 有 ZIP 时，逐项核对解压后的运行文件、说明与原件。若调试符号只留在本机，验证解压目录可独立启动。模拟目标被占用，检查旧 ZIP、哈希清单与资产记录均可用。

## Gotchas

- 旧版曾放过空文件。分别将程序、资源包、源文件、截图、说明替换为空文件，确认每个反例单独失败。
- 稳定版本留存 runtime_sha256 字典。给 verify_delivery.py 追加 --hashes 和该字典的 JSON 文件路径，单改一个 PAK 字节应失败。旧版哈希不能用于批准新版。
- 文件检查通过后还要重开源工程、运行成品并记录联网条件。采样时没发现连接无法证明断网运行。
- 主程序哈希不覆盖资源包，资源变化要单独对比。
- 输出目录必须是专用子目录，不能给场景根目录。
- 编辑器里能运行，仍可能在独立包里黑屏。
