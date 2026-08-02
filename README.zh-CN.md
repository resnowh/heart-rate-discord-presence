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
%APPDATA%\HeartRateDiscordPresence\config.json
```

从示例创建配置：

```powershell
$ConfigDir = Join-Path $env:APPDATA "HeartRateDiscordPresence"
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

源码版本的配置步骤：

1. 打开 [Discord Developer Portal](https://discord.com/developers/applications)。
2. 创建或选择一个 Application。
3. 复制 **Application ID**。
4. 在用户配置中填写 `discord_client_id`。
5. 将 `mock_mode` 设为 `false`。
6. 先启动 Discord 桌面客户端，再启动本程序。

不得在本项目的任何位置填写 Discord 用户 Token。未来正式发行版可以附带
项目所有者的 Application ID，普通用户不需要各自创建 Discord Application。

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

目前需要通过 JSON 选择数据源和设置 OSC。PySide6 设置页面仍在规划中。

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
%APPDATA%\HeartRateDiscordPresence\config.json

日志：
%APPDATA%\HeartRateDiscordPresence\logs\heart-rate-presence.log
```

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

## 项目文档

- [产品需求](docs/PRODUCT_REQUIREMENTS.md)
- [架构](docs/ARCHITECTURE.md)
- [开发计划](docs/DEVELOPMENT_PLAN.md)
- [测试计划](docs/TEST_PLAN.md)
- [PySide6 迁移](docs/PYSIDE6_MIGRATION.md)
- [VRCUtil 集成](docs/VRCUTIL_INTEGRATION.md)
- [故障排查](docs/TROUBLESHOOTING.md)
- [当前 TODO](docs/TODO.md)
- [文档语言维护规则](docs/DOCUMENTATION_POLICY.md)

以上技术文档目前以英文为规范版本。

## 已知限制

- PySide6 设置页面尚未提供 Provider 和 OSC 配置。
- 当前 PyInstaller 输出是测试包，不是已签名安装程序。
- 直接 BLE 目前只使用小米手环 10 NFC 完成验证。
- 心率警告、历史统计和医疗警告文案仍属于后续工作。

本程序只显示用户输入或设备提供的心率数据，不是医疗设备，也不提供诊断。

## 许可证

[MIT](LICENSE)
