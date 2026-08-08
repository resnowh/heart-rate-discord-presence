# Heart Rate Discord Presence

[English](README.md) | **简体中文** | [日本語](README.ja.md)

一个 Windows 桌面程序，通过本机 Discord 桌面客户端的 Rich Presence
显示实时心率。

当前 PySide6 程序支持标准 BLE 直接输入、手动调试输入，以及可选的
VRCUtil/HeartRate2OSC 兼容链路。程序不使用 Discord 用户 Token，不模拟
用户登录，也不修改 Discord 的手动“自定义状态”。

> 项目状态：正在开发。源码程序和自动测试已经可以使用；当前 PyInstaller
> 包是未签名的测试构建，不是稳定公开版本。

## 功能

- 参考 Windows 11 的 PySide6 界面，支持浅色、深色和跟随系统主题。
- 运行时支持简体中文、英文和日文。
- Discord 输出语言可以跟随界面，也可以独立配置。
- 支持标准 BLE Heart Rate Service，已使用小米手环 10 NFC 验证。
- 支持通过本机 UDP 接收 VRCUtil/HeartRate2OSC。
- 透明转发 OSC，使 VRCUtil、本程序和 VRChat 可以同时运行。
- 独立手动调试窗口，提供 `0–300` BPM 滑块和文本输入框。
- 自动连接 Discord，显示实时数据源状态，并支持暂停/恢复输出。
- Mock 模式不需要 Discord、VRCUtil 或心率设备。
- 配置损坏时安全回退，并写入按用户保存的轮转日志。
- 核心逻辑、Provider、界面和 Discord 适配器可以独立测试。

## 数据流

直接 BLE 模式：

```text
心率设备
-> HeartRateProvider
-> HeartRateService
-> DiscordPresenceClient
-> 本机 Discord 桌面客户端
```

VRCUtil 共存模式：

```text
小米手环 10
-> VRCUtil / HeartRate2OSC
-> UDP 127.0.0.1:9011
-> Heart Rate Discord Presence
   -> Discord Rich Presence
   -> 透明转发 OSC 到 VRChat UDP 127.0.0.1:9000
```

该共存链路已经使用真实手环、VRCUtil、Discord 和运行中的 VRChat
完成手动验收。

## 截图

> 截图占位：稳定版本发布前，请替换为当前 PySide6 主窗口截图。

## 系统要求

- Windows 10 或 Windows 11
- Python 3.11 或更新版本
- Real 模式需要 Discord 桌面客户端
- 直接 BLE 模式需要蓝牙硬件
- 只有兼容模式需要 VRCUtil 和 HeartRate2OSC

向 Discord 输出不依赖 VRChat。

## 从源码安装与运行

```powershell
git clone https://github.com/resnowh/heart-rate-discord-presence.git
cd heart-rate-discord-presence
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install -e ".[qt,ble]"
.\scripts\run_qt_app.ps1
```

PySide6 程序启动后会自动启动选定的 Provider，并开始 Discord 输出。主按钮
只暂停或恢复 Discord 输出，设备监测仍会继续。

界面迁移期间，旧 Tkinter 手动输入程序仍然保留：

```powershell
.\scripts\run_dev.ps1
```

## 配置

用户配置保存在：

```text
<程序目录>\data\config.json
```

从示例创建配置：

```powershell
$ConfigDir = Join-Path (Get-Location) "data"
New-Item -ItemType Directory -Force -Path $ConfigDir
Copy-Item .\config.example.json (Join-Path $ConfigDir "config.json")
```

安全默认值：

```json
{
  "discord_client_id": "",
  "mock_mode": true,
  "minimum_bpm": 0,
  "maximum_bpm": 300,
  "clear_presence_on_exit": true,
  "language": "auto",
  "discord_output_language": "follow_ui",
  "theme": "system",
  "selected_provider": "ble-standard",
  "osc_compatibility_enabled": false,
  "osc_listen_host": "127.0.0.1",
  "osc_listen_port": 9011,
  "osc_relay_enabled": true,
  "osc_relay_host": "127.0.0.1",
  "osc_relay_port": 9000,
  "osc_value_path": "/avatar/parameters/hrs/value",
  "osc_connection_path": "/avatar/parameters/hrs/connection"
}
```

配置无效或损坏时，程序会回退到安全默认值并记录警告。本地
`config.json` 已被 Git 忽略。

## Discord Application ID

Real 模式使用 Discord Application ID，也称 Client ID。它不是密码，也不能
用于访问 Discord 账户。

正式发行版和当前源码都内置统一的公开官方 Application ID，普通用户不能
配置或替换。没有 Discord 时仍可使用 Mock 模式测试。

开发者可以仅为本次进程测试其他数字 ID：

```powershell
.\.venv\Scripts\python.exe -m heart_rate_presence.ui_qt.application --developer-mode
```

“开发者”设置页会显示官方和当前 ID，可立即使用临时覆盖或恢复官方 ID。
临时覆盖永远不会写入 `config.json`。`build_identity.py` 中的官方 ID 缺失或
无效时，正式发行构建会被阻止。

不得在本项目的任何位置填写 Discord 用户 Token。

Discord 图片资源不是必需的，没有图片也可以正常显示 Presence。

## 数据源模式

### 直接 BLE

使用：

```json
{
  "selected_provider": "ble-standard"
}
```

当前实现使用标准 Bluetooth Heart Rate Service，并已通过小米手环 10 NFC
验证。一个 BLE 设备通常同一时间只能由一个程序占用。使用直接 BLE 时请关闭
VRCUtil；需要共存时请使用下面的兼容模式。

### VRCUtil / HeartRate2OSC 兼容模式

该模式必须明确启用。程序不会自动修改 VRCUtil 设置。

配置：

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

然后在 VRCUtil 中手动把全局 OSC **Send** 端口从 `9000` 改为 `9011`。
本程序从 `9011` 接收 HeartRate2OSC，并把所有原始 OSC 数据包转发到
VRChat 的 `9000` 端口。

兼容程序未运行时，如果仍需让 VRChat 直接接收 VRCUtil，请把 VRCUtil 的
Send 端口恢复为 `9000`。

PySide6 设置页现在可以保存并热切换数据源、Mock 模式、界面语言、Discord
语言和主题。语言与主题可以即时预览并通过“取消”恢复；运行时构建、启动或配置
保存失败时会恢复旧配置和旧运行时。OSC 页面可以设置 HeartRate2OSC 监听端口、
原始包转发开关和 VRChat 转发端口。

直接 BLE 设置支持一轮最长 8 秒、可取消的手动扫描。扫描不会断开当前连接；
发现的手环只有在用户选择并成功点击“应用”后才会切换。配置只保存隐私安全的
设备标识摘要，不保存原始蓝牙地址。

默认点击主窗口关闭按钮会最小化到系统托盘，心率监测和 Discord 输出会继续。
首次关闭时会显示说明，可选择下次不再提示；“程序行为”设置可以恢复提示或改为
关闭时退出。双击托盘图标可恢复窗口，选择“退出”会执行正常清理并结束程序。

### 手动调试

点击 PySide6 主窗口中的“手动调试”。二级窗口提供滑块和文本框，默认值为
`80 BPM`，并临时把手动数据输出到 Discord。物理设备监测会在后台继续。
关闭窗口后恢复最新的有效设备状态。

手动调试数据不用于心率历史或统计。

## 语言

程序当前支持：

- English
- 简体中文
- 日本語

点击 PySide6 窗口中的地球按钮可以切换界面语言。Discord 输出默认跟随界面，
也可以独立配置。

仓库 README 同样维护以下语言：

- [English](README.md)
- [简体中文](README.zh-CN.md)
- [日本語](README.ja.md)

## Mock 模式

Mock 模式不会连接 Discord，只记录和显示本来将要发送的 Presence。

```json
{
  "discord_client_id": "",
  "mock_mode": true
}
```

如果 `mock_mode` 为 `false` 但 Application ID 为空，程序仍会安全回退到
Mock 模式。

## 日志与本地数据

```text
配置：
<程序目录>\data\config.json

日志：
<程序目录>\logs\heart-rate-presence.log
```

首次启动时，如果检测到 `%APPDATA%\HeartRateDiscordPresence`，程序会要求选择
“迁移旧数据”或“使用全新配置”。成功后旧目录会进入 Windows 回收站；失败时会
恢复便携目录的修改并保留旧目录。

本项目不保存 Discord Token，也没有账户数据库或云端服务。

## 测试

自动测试不需要真实 Discord 客户端、BLE 设备、VRCUtil 或 VRChat：

```powershell
.\scripts\test.ps1
```

也可以直接运行：

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
```

当前共有 141 项测试。手动验收步骤见
[docs/TEST_PLAN.md](docs/TEST_PLAN.md)。

## 构建 Windows 测试包

构建当前 PySide6 `onedir` 包：

```powershell
.\scripts\build_qt_onedir.ps1 -Clean
```

输出：

```text
dist\HeartRateDiscordPresence-Qt-Test\
└─ HeartRateDiscordPresence-Qt-Test.exe
```

请保留整个目录。EXE 依赖相邻的 `_internal` 目录。测试构建没有代码签名，
Windows 可能显示“未知发布者”警告。

旧 Tkinter 单文件构建仍可使用：

```powershell
.\scripts\build_windows.ps1 -Clean
```

## 常见问题

### 为什么显示 Mock 模式？

`mock_mode` 已启用，或者 Discord Application ID 为空。修改配置后重启程序。

### Discord 没有运行会怎样？

连接会安全失败。GUI 不会崩溃，并会显示未连接状态。

### 为什么 Discord 没有显示 Presence？

请确认：

- Discord 桌面客户端正在运行；
- 配置的 Application ID 有效；
- Discord 允许显示当前活动；
- 程序日志中没有 RPC 连接错误。

更多情况见 [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)。

### Discord 输出需要 VRChat 或 VRCUtil 吗？

不需要。直接 BLE、手动调试和 Mock 模式均不依赖 VRChat 或 VRCUtil。
VRCUtil 只是一个可选兼容 Provider。

## 下一里程碑

`0.2.0` 已完成可配置便携 PySide6 程序：主窗口内设置、保存 BLE 设备、
事务式切换数据源/Mock/OSC、软件目录内的 `data` 和 `logs`，以及 Windows
x64 便携 ZIP。

下一个功能里程碑尚未选择。自动更新仍暂停，等待单独确认签名密钥方案。
其他候选项记录在当前 TODO 中，包括历史统计、心率警告和更多设备系列。

## 项目文档

- [产品需求](docs/PRODUCT_REQUIREMENTS.md)
- [架构](docs/ARCHITECTURE.md)
- [开发计划](docs/DEVELOPMENT_PLAN.md)
- [可配置便携版 MVP](docs/CONFIGURABLE_PORTABLE_MVP.md)
- [测试计划](docs/TEST_PLAN.md)
- [PySide6 迁移](docs/PYSIDE6_MIGRATION.md)
- [VRCUtil 集成](docs/VRCUTIL_INTEGRATION.md)
- [故障排查](docs/TROUBLESHOOTING.md)
- [当前 TODO](docs/TODO.md)
- [文档语言维护规则](docs/DOCUMENTATION_POLICY.md)

以上技术文档目前以英文为规范版本。

## 已知限制

- 当前 OSC 页面保持回环地址和 OSC 参数路径固定，只开放监听/转发端口及转发
  开关。
- 当前正式版是未签名便携 ZIP，不是已签名安装程序。
- 直接 BLE 目前只使用小米手环 10 NFC 完成验证。
- 心率警告、历史统计和医疗警告文案仍属于后续工作。

本程序只显示用户输入或设备提供的心率数据，不是医疗设备，也不提供诊断。

## 许可证

[MIT](LICENSE)
