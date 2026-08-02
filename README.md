# Heart Rate Discord Presence

> Development status: Xiaomi Smart Band 10 NFC standard BLE acquisition has
> been verified end to end. The production PySide6 entry automatically connects
> the BLE Provider to Discord and supports live status plus Pause/Resume. The
> existing `dist` executable is still the legacy manual-input build and has not
> yet been replaced.

一个不依赖 VRChat、VRCUtil 或心率设备的 Windows 桌面程序。用户在
Tkinter 窗口中手动输入 BPM，程序通过本机 Discord 桌面客户端的 Rich
Presence 显示心率。

v0.1 不使用 Discord 用户 Token、不登录用户账户，也不修改 Discord 的手动
“自定义状态”。

## 功能

- 手动输入默认范围为 0–300 BPM（范围可配置）。
- 点击按钮或按 Enter 后更新，不随键盘输入自动发送。
- 清除当前 Rich Presence。
- Real Mode：通过 `pypresence` 连接本机 Discord RPC。
- Mock Mode：完全不连接 Discord，仅记录和展示本应发送的内容。
- Discord 未运行或连接失败时 GUI 继续可用并显示错误。
- 配置损坏时回退到安全默认值。
- 日志写入 `%APPDATA%\HeartRateDiscordPresence\logs`。

## 功能截图

> 截图占位：v0.1 主窗口包含 BPM 输入框、更新/清除按钮、Discord 连接状态、
> 当前显示内容和操作结果。发布版本可在此替换为项目实际截图。

## 安装与运行

要求 Windows 10/11 与 Python 3.11 或更新稳定版本。

```powershell
cd D:\ProgramData\WorkSpace\心率监测
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\scripts\run_dev.ps1
```

The command above starts the legacy Tkinter manual-input application. To run
the current Xiaomi Smart Band 10 NFC PySide6 application, install the Qt and
BLE extras and use:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[qt,ble]"
.\scripts\run_qt_app.ps1
```

The Qt application starts device monitoring and Discord output automatically.
Its main button pauses or resumes Discord output while BLE monitoring remains
active. The separate Manual Debug button opens a secondary window with a
0–300 BPM slider and text field. Opening it temporarily routes `80 BPM` to
Discord by default; closing it restores the latest valid device reading without
restarting BLE acquisition.

Use the `🌐` button to open the language menu and directly select `简体中文`,
`English`, or `日本語`.

### Build the PySide6 test package

```powershell
.\scripts\build_qt_onedir.ps1 -Clean
```

The runnable test package is generated at:

```text
dist\HeartRateDiscordPresence-Qt-Test\
└─ HeartRateDiscordPresence-Qt-Test.exe
```

Keep the complete directory together. The executable depends on the adjacent
`_internal` directory; copying only the EXE will not work. This test build is
not code-signed, so Windows may identify it as an unknown publisher.

本机没有 Windows `py` 启动器也没有关系，所有脚本使用 `python` 或项目
`.venv`。

## Mock Mode

Mock 是默认且最安全的首次运行模式。复制示例配置到用户配置目录：

```powershell
$ConfigDir = Join-Path $env:APPDATA "HeartRateDiscordPresence"
New-Item -ItemType Directory -Force -Path $ConfigDir
Copy-Item .\config.example.json (Join-Path $ConfigDir "config.json")
```

保持：

```json
{
  "discord_client_id": "",
  "mock_mode": true,
  "minimum_bpm": 0,
  "maximum_bpm": 300,
  "clear_presence_on_exit": true,
  "language": "auto",
  "discord_output_language": "follow_ui",
  "selected_provider": "ble-standard"
}
```

即使没有配置文件，程序也会使用以上安全默认值。若 `mock_mode` 为 `false`
但 Client ID 为空，程序仍会安全回退到 Mock Mode。

## VRCUtil / HeartRate2OSC 兼容模式

该模式必须由用户明确启用。程序不会自动修改 VRCUtil。编辑用户
`config.json`：

```json
{
  "selected_provider": "osc-heart-rate2osc",
  "osc_compatibility_enabled": true,
  "osc_listen_host": "127.0.0.1",
  "osc_listen_port": 9011,
  "osc_relay_enabled": true,
  "osc_relay_host": "127.0.0.1",
  "osc_relay_port": 9000,
  "osc_value_path": "/avatar/parameters/hrs/value",
  "osc_connection_path": "/avatar/parameters/hrs/connection"
}
```

然后在 VRCUtil 设置中手动把全局 OSC Send 端口从 `9000` 改为 `9011`。
本程序从 9011 获取 HeartRate2OSC 心率，同时把所有原始 OSC 包透明转发
到 VRChat 默认接收端口 9000。关闭兼容模式前，应先把 VRCUtil 端口恢复
为 9000。

当前设置仍通过 JSON 修改；PySide6 设置窗口入口属于下一阶段。

## 配置 Discord Application / Client ID

真实模式只需要 Discord Application ID，不需要也绝不能填写用户 Token。

1. 打开 [Discord Developer Portal](https://discord.com/developers/applications)。
2. 创建 Application。希望 Discord 显示 `Heart Rate Monitor` 时，就把
   Application 名称设为该名称。
3. 复制 **Application ID**（也称 Client ID）。
4. 编辑
   `%APPDATA%\HeartRateDiscordPresence\config.json`：

```json
{
  "discord_client_id": "在这里填写 Application ID",
  "mock_mode": false,
  "minimum_bpm": 0,
  "maximum_bpm": 300,
  "clear_presence_on_exit": true,
  "language": "auto",
  "discord_output_language": "follow_ui",
  "selected_provider": "ble-standard"
}
```

5. 启动 Discord 桌面客户端，再启动本程序。

Application 名称由 Discord Developer Portal 决定，不是程序的 `details`
字段。图片资源完全可选；没有任何图片配置也能正常显示：

```text
details: ❤️ 78 BPM
state: Manual heart-rate input
```

## 测试

自动测试不连接真实 Discord：

```powershell
.\scripts\test.ps1
```

也可以分别运行：

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
```

真实 Discord 验收见 [docs/TEST_PLAN.md](docs/TEST_PLAN.md)。

## 构建 EXE

```powershell
.\scripts\build_windows.ps1 -Clean
```

输出：

```text
dist\HeartRateDiscordPresence.exe
```

当前构建没有自定义图标，也没有代码签名。Windows 可能因此显示未知发布者；
这不影响本地功能，但正式分发前应使用项目所有者的代码签名证书签名。

## 常见问题

### 为什么显示 Mock 模式？

配置中的 `mock_mode` 为 `true`，或 Client ID 为空。按上面的 Real Mode 步骤
设置后重启程序。

### Discord 没运行会怎样？

连接会失败并显示“未连接”，但窗口不会崩溃。启动 Discord 后点击“重新连接”。

### 为什么 Discord 没显示状态？

确认使用桌面客户端、Client ID 来自正确 Application，并检查 Discord 中
“将当前活动显示为状态消息”相关设置。再查看日志：

```text
%APPDATA%\HeartRateDiscordPresence\logs\heart-rate-presence.log
```

更多情况见 [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)。

### 需要 VRChat 或 VRCUtil 吗？

不需要。v0.1 完全独立。未来 VRCUtil/OSC 只会作为新的输入 Provider；设计见
[docs/VRCUTIL_INTEGRATION.md](docs/VRCUTIL_INTEGRATION.md)。
