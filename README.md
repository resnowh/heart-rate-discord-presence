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
<application directory>\data\config.json
```

Create it from the example:

```powershell
$ConfigDir = Join-Path (Get-Location) "data"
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

Invalid or damaged configuration falls back to safe defaults and records a
warning. Local `config.json` is ignored by Git.

## Discord Application ID

Real Mode uses a Discord Application ID, also called a Client ID. It is not a
password and does not grant access to a Discord account.

Formal releases and this source tree bundle the project's public official
Application ID, so ordinary users do not configure or replace it. Mock Mode
remains available for testing without Discord.

Developers can test another numeric ID for the current process only:

```powershell
.\.venv\Scripts\python.exe -m heart_rate_presence.ui_qt.application --developer-mode
```

The Developer settings page shows the official and current IDs, accepts a
temporary override, and can restore the official ID immediately. Overrides
are never written to `config.json`. A formal release build is blocked if the
official ID in `build_identity.py` is missing or invalid.

Do not enter a Discord user token anywhere in this project.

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

The PySide6 Settings page now saves and hot-switches Provider, Mock mode, UI
language, Discord language, and theme. Language and theme can be previewed and
canceled. Failed runtime composition, startup, or configuration saving restores
the prior configuration and runtime. The OSC page configures the HeartRate2OSC
listen port, raw-packet relay, and VRChat relay port.

For direct BLE, Settings can run one cancelable scan lasting at most 8 seconds.
The current connection remains active while scanning. A discovered band is
used only after it is selected and **Apply** succeeds. The saved identity is a
privacy-safe digest; the raw Bluetooth address is not written to configuration.

Closing the main window minimizes the application to the system tray by
default, so monitoring and Discord output continue. The first close explains
this behavior and can be suppressed; Behavior settings can restore the
explanation or change close to exit. Double-click the tray icon to restore the
window, or choose **Exit** for normal cleanup and shutdown.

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
<application directory>\data\config.json

Logs:
<application directory>\logs\heart-rate-presence.log
```

On first start, an existing `%APPDATA%\HeartRateDiscordPresence` directory
triggers a choice between migrating old data and using fresh defaults. After a
successful choice, the old directory is moved to the Windows Recycle Bin. A
failure restores portable files and leaves the old directory intact.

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

## Next milestone

The next release focuses on the program body: an in-window PySide6 settings
center, saved BLE-device selection, transactional source/Mock/OSC switching,
portable `data` and `logs` directories, and a Windows x64 portable ZIP.

These are approved plans, not current behavior. Current builds still use the
configuration paths documented above. Automatic updating has been designed but
its implementation is paused until the configurable portable application is
complete.

## Project documentation

- [Product requirements](docs/PRODUCT_REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Development plan](docs/DEVELOPMENT_PLAN.md)
- [Configurable portable MVP](docs/CONFIGURABLE_PORTABLE_MVP.md)
- [Test plan](docs/TEST_PLAN.md)
- [PySide6 migration](docs/PYSIDE6_MIGRATION.md)
- [VRCUtil integration](docs/VRCUTIL_INTEGRATION.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Current TODO](docs/TODO.md)
- [Documentation language policy](docs/DOCUMENTATION_POLICY.md)

## Known limitations

- The current OSC page keeps loopback hosts and OSC address paths fixed; only
  listen/relay ports and relay enablement are exposed.
- The current PyInstaller output is a test package, not a signed installer.
- Direct BLE support is currently validated only with Xiaomi Smart Band 10
  NFC.
- Heart-rate alerts, history statistics, and medical-warning wording remain
  future work.

This application displays user-provided or device-provided heart-rate data. It
is not a medical device and does not provide diagnosis.

## License

[MIT](LICENSE)
