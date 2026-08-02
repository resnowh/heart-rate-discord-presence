# Heart Rate Discord Presence

**English** | [简体中文](README.zh-CN.md) | [日本語](README.ja.md)

A Windows desktop application that publishes live heart-rate data to Discord
Rich Presence through the local Discord desktop client.

The current PySide6 application supports direct standard BLE input, manual
debug input, and an optional VRCUtil/HeartRate2OSC compatibility path. It does
not use Discord user tokens, automate user login, or modify Discord's manual
custom status.

> Project status: active development. The source application and automated
> tests are functional. The current PyInstaller package is an unsigned test
> build rather than a stable public release.

## Features

- Windows 11-style PySide6 interface with light, dark, and system themes.
- Simplified Chinese, English, and Japanese UI at runtime.
- Independent Discord output language with a follow-UI option.
- Direct standard BLE Heart Rate Service input, verified with Xiaomi Smart
  Band 10 NFC.
- Optional VRCUtil/HeartRate2OSC input on local UDP.
- Transparent OSC relay so VRCUtil, this application, and VRChat can coexist.
- Separate manual-debug window with a `0–300` BPM slider and text input.
- Automatic Discord connection, live source status, and Pause/Resume.
- Mock Mode for development without Discord, VRCUtil, or hardware.
- Safe configuration fallback and rotating per-user logs.
- Core logic, Providers, UI, and Discord adapters remain independently
  testable.

## Data flow

Direct BLE mode:

```text
Heart-rate device
-> HeartRateProvider
-> HeartRateService
-> DiscordPresenceClient
-> local Discord desktop client
```

VRCUtil coexistence mode:

```text
Xiaomi Smart Band 10
-> VRCUtil / HeartRate2OSC
-> UDP 127.0.0.1:9011
-> Heart Rate Discord Presence
   -> Discord Rich Presence
   -> transparent OSC relay to VRChat on UDP 127.0.0.1:9000
```

The coexistence path has been manually validated with a real band, VRCUtil,
Discord, and a running VRChat session.

## Screenshot

> Screenshot placeholder: replace this block with the current PySide6 main
> window before a stable release.

## Requirements

- Windows 10 or Windows 11
- Python 3.11 or newer
- Discord desktop client for Real Mode
- Bluetooth hardware for direct BLE mode
- VRCUtil with HeartRate2OSC only when using compatibility mode

VRChat is not required for Discord output.

## Install and run from source

```powershell
git clone https://github.com/resnowh/heart-rate-discord-presence.git
cd heart-rate-discord-presence
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install -e ".[qt,ble]"
.\scripts\run_qt_app.ps1
```

The PySide6 application starts the selected Provider and Discord output
automatically. The main button pauses or resumes Discord output while device
monitoring continues.

The legacy Tkinter manual-input application remains available during the UI
migration:

```powershell
.\scripts\run_dev.ps1
```

## Configuration

User configuration is stored at:

```text
%APPDATA%\HeartRateDiscordPresence\config.json
```

Create it from the example:

```powershell
$ConfigDir = Join-Path $env:APPDATA "HeartRateDiscordPresence"
New-Item -ItemType Directory -Force -Path $ConfigDir
Copy-Item .\config.example.json (Join-Path $ConfigDir "config.json")
```

Safe defaults:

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

Invalid or damaged configuration falls back to safe defaults and records a
warning. Local `config.json` is ignored by Git.

## Discord Application ID

Real Mode uses a Discord Application ID, also called a Client ID. It is not a
password and does not grant access to a Discord account.

For a source build:

1. Open the [Discord Developer Portal](https://discord.com/developers/applications).
2. Create or select an application.
3. Copy its **Application ID**.
4. Set `discord_client_id` in the user configuration.
5. Set `mock_mode` to `false`.
6. Start the Discord desktop client, then start this application.

Do not enter a Discord user token anywhere in this project. A future official
distribution can ship with the project owner's Application ID so end users do
not need to create their own Discord application.

Discord image assets are optional. Presence works without them.

## Data source modes

### Direct BLE

Use:

```json
{
  "selected_provider": "ble-standard"
}
```

The current implementation uses the standard Bluetooth Heart Rate Service and
has been verified with Xiaomi Smart Band 10 NFC. A BLE device can normally be
owned by only one application at a time. Close VRCUtil before using direct BLE,
or use the compatibility mode below.

### VRCUtil / HeartRate2OSC compatibility

This mode must be explicitly enabled. The application never edits VRCUtil
settings automatically.

Set:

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

Then manually change VRCUtil's global OSC **Send** port from `9000` to `9011`.
This application receives HeartRate2OSC on `9011` and relays every original
OSC datagram to VRChat on `9000`.

When the compatibility application is not running, restore VRCUtil's Send port
to `9000` if VRChat still needs to receive VRCUtil directly.

Source selection and OSC settings currently use JSON. A PySide6 settings page
is planned.

### Manual debug

Use the **Manual Debug** button in the PySide6 main window. It opens a separate
window with a slider and text field, defaults to `80 BPM`, and temporarily
routes manual data to Discord. Physical-device monitoring continues in the
background. Closing the window restores the latest valid device state.

Manual debug data is not intended for health history or statistics.

## Language

The application currently supports:

- English
- Simplified Chinese
- Japanese

Use the globe button in the PySide6 window to change the UI language. Discord
output follows the UI by default and can be configured independently.

The repository README is maintained in the same languages:

- [English](README.md)
- [简体中文](README.zh-CN.md)
- [日本語](README.ja.md)

## Mock Mode

Mock Mode does not connect to Discord. It records and displays the Presence
that would have been sent.

```json
{
  "discord_client_id": "",
  "mock_mode": true
}
```

If `mock_mode` is `false` but the Application ID is empty, the application
safely falls back to Mock Mode.

## Logs and local data

```text
Configuration:
%APPDATA%\HeartRateDiscordPresence\config.json

Logs:
%APPDATA%\HeartRateDiscordPresence\logs\heart-rate-presence.log
```

The project stores no Discord token and has no account database or cloud
service.

## Test

Automated tests never require a real Discord client, BLE device, VRCUtil, or
VRChat:

```powershell
.\scripts\test.ps1
```

Direct commands:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
```

The current suite contains 141 tests. Manual acceptance instructions are in
[docs/TEST_PLAN.md](docs/TEST_PLAN.md).

## Build the Windows test package

Build the current PySide6 `onedir` package:

```powershell
.\scripts\build_qt_onedir.ps1 -Clean
```

Output:

```text
dist\HeartRateDiscordPresence-Qt-Test\
└─ HeartRateDiscordPresence-Qt-Test.exe
```

Keep the complete directory together. The executable depends on the adjacent
`_internal` directory. The test build is not code-signed, so Windows may show
an unknown-publisher warning.

The legacy Tkinter one-file build remains available through:

```powershell
.\scripts\build_windows.ps1 -Clean
```

## Troubleshooting

### Why does the application show Mock Mode?

`mock_mode` is enabled, or the Discord Application ID is empty. Update the
configuration and restart the application.

### What happens when Discord is not running?

The connection fails safely. The GUI remains usable and reports the
disconnected state.

### Why is Discord not showing the Presence?

Confirm that:

- the Discord desktop client is running;
- the configured Application ID is valid;
- Discord allows the current activity to be displayed;
- the application log does not contain an RPC connection error.

See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) for more cases.

### Does Discord output require VRChat or VRCUtil?

No. Direct BLE, manual debug, and Mock Mode are independent of VRChat and
VRCUtil. VRCUtil is an optional compatibility Provider.

## Project documentation

- [Product requirements](docs/PRODUCT_REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Development plan](docs/DEVELOPMENT_PLAN.md)
- [Test plan](docs/TEST_PLAN.md)
- [PySide6 migration](docs/PYSIDE6_MIGRATION.md)
- [VRCUtil integration](docs/VRCUTIL_INTEGRATION.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Current TODO](docs/TODO.md)
- [Documentation language policy](docs/DOCUMENTATION_POLICY.md)

## Known limitations

- The PySide6 settings page does not yet expose Provider and OSC configuration.
- The current PyInstaller output is a test package, not a signed installer.
- Direct BLE support is currently validated only with Xiaomi Smart Band 10
  NFC.
- Heart-rate alerts, history statistics, and medical-warning wording remain
  future work.

This application displays user-provided or device-provided heart-rate data. It
is not a medical device and does not provide diagnosis.

## License

[MIT](LICENSE)
