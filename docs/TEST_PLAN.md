# Test Plan

## Automated tests

Latest development result on 2026-08-01:

```text
91 passed
```

Automated tests use injected Mock/fake adapters and never require Discord.

Run:

```powershell
.\scripts\test.ps1
```

BLE Provider automated coverage includes:

- 8-bit and 16-bit standard Heart Rate Measurement parsing;
- truncated-payload rejection;
- reading delivery and latest-reading state;
- disconnect state without publishing fabricated data;
- contained transport failure;
- duplicate-start protection and clean stop.
- Provider-to-Service-to-Output callback integration;
- Pause with continued acquisition and Resume with the latest reading;
- output-failure isolation while retaining the monitored reading.

### Xiaomi Smart Band 10 NFC production-provider smoke — 2026-08-01

```text
provider: StandardBleHeartRateProvider
transport: BleakHeartRateTransport
duration: 20 seconds
samples: 8
observed BPM: 63–68
latest BPM: 63
source_id: ble-standard
source_name: Xiaomi Smart Band 10
```

The smoke test performed standard scanning, connection, `0x2A37` subscription,
notification parsing, and clean disconnect through the production classes.

### Physical-device core-chain Mock acceptance — 2026-08-01

```text
Xiaomi Smart Band 10 NFC
-> StandardBleHeartRateProvider
-> InMemorySourceCoordinator
-> HeartRateService
-> MockDiscordPresenceClient

duration: 20 seconds
Mock output updates: 11
observed BPM: 92–106
latest BPM: 106
```

This validates the production acquisition and service path without requiring a
Discord process. Real Discord acceptance remains the next external-output gate.

### First real-Discord attempt — blocked

The band produced `104 BPM`, but publishing exposed an event-loop/thread
affinity defect: `pypresence.update()` was called from the Bleak asyncio thread.
The attempt is not accepted.

`SerializedHeartRateOutput` has since been implemented. Its targeted
verification covers same-worker lifecycle execution, exception propagation,
pre-start rejection, and idempotent stop:

```text
pytest: 32 passed
ruff: passed
```

The physical-band-to-real-Discord test passed after the fix.

### Physical-device real-Discord acceptance — passed 2026-08-01

```text
Xiaomi Smart Band 10 NFC
-> StandardBleHeartRateProvider
-> InMemorySourceCoordinator
-> HeartRateService
-> SerializedHeartRateOutput
-> DiscordRpcPresenceClient

duration: 30 seconds
Discord updates: 18
observed BPM: 87–94
latest BPM: 94
result: real BLE-to-Discord chain completed
```

The console evidence confirms local Discord RPC accepted the updates and the
process shut down normally. Visibility in the user's Discord profile remains a
separate manual visual check.

Final regression after the serialized-output fix:

```text
pytest: 69 passed in 0.13 s
ruff: passed
compileall: passed
git diff --check: passed
```

The first sandboxed pytest invocation could not traverse its temporary
directory and reported six setup errors. Re-running the unchanged suite with
normal local filesystem access passed all tests; this was an execution
environment restriction, not a product failure.

### Production PySide6 live acceptance — 2026-08-01

The production Qt entry was launched with the user's real configuration. The
process remained responsive, connected to local Discord RPC, acquired Xiaomi
Smart Band 10 readings, and published observed values from 104 to 107 BPM.

The application was left running for visual inspection. Automated presenter
tests independently cover connected, scanning, paused-monitoring, localized,
and error view-state mappings.

Final regression after Qt production integration:

```text
pytest: 73 passed in 0.17 s
ruff: passed
compileall: passed
git diff --check: passed
```

### BLE lifecycle automated acceptance

Automated tests verify:

- current BPM and Presence are cleared on confirmed disconnect;
- Provider status reaches disconnected without treating BPM `0` as disconnect;
- a reconnect waits for the configured interval and publishes only a new
  notification;
- an initial ambiguous scan is rejected;
- reconnect selects only the previously confirmed device identity;
- another same-model device is not selected when the original is absent.

Production timing defaults are three 8-second scans, 2-second scan intervals,
and a 60-second reconnect interval. Tests inject shorter timing without changing
production defaults.

Final lifecycle regression:

```text
pytest: 79 passed in 0.27 s
ruff: passed
compileall: passed
git diff --check: passed
```

A physical disconnect/reconnect run was not forced while the user's active Qt
session was publishing. It remains a manual acceptance item before packaging.

### Stale-reading automated acceptance

Automated tests verify:

- automatic device readings expire after an injected timeout;
- BPM `0` remains visible until the normal timeout;
- a newer reading cancels and replaces the previous timer;
- expiry clears current BPM, Presence, and the output route;
- Resume after expiry cannot republish the old reading;
- manual debug input does not expire as device telemetry;
- Qt renders a distinct localized stale warning.

Production stale timeout is 10 seconds. Tests use millisecond-scale injected
timeouts while exercising the same Timer and Service paths.

Final stale-policy regression:

```text
pytest: 85 passed in 0.49 s
ruff: passed
compileall: passed
git diff --check: passed
```

Physical confirmation of a 10-second notification gap remains part of the
manual lifecycle acceptance after restarting the Qt application with this
revision.

### Manual debug takeover automated acceptance

Automated tests verify:

- opening takeover publishes the default 80 BPM with manual source identity;
- device readings continue updating monitored state without reaching Discord;
- updating the debug value publishes only the explicit latest value;
- closing restores the newest valid physical reading;
- a physical stale timeout does not clear active manual output;
- closing after physical stale clears Presence instead of restoring old BPM;
- invalid manual values are not published;
- slider/text synchronization covers both 0 and 300;
- closing the dialog emits exactly one restore command.

Final manual-debug regression:

```text
pytest: 90 passed in 0.53 s
ruff: passed
compileall: passed
git diff --check: passed
```

### PySide6 onedir package acceptance — 2026-08-01

```text
path: dist\HeartRateDiscordPresence-Qt-Test
files: 286
size: 124,689,536 bytes
exe size: 3,056,192 bytes
SHA-256: F962719ECC9C4E978CC364D0107534FC4732FFC217794071226BA997295D7B9A
Authenticode: NotSigned
```

Verified automatically or through process/log evidence:

- required Qt platform plugin is present;
- `zh-CN`, `en`, and `ja` JSON resources are present;
- required Conda runtime DLLs are present;
- packaged process started and remained responsive;
- Discord RPC connected;
- real Xiaomi Smart Band 10 NFC readings from 76 to 77 BPM reached Presence;
- the globe menu opened and direct Chinese, English, and Japanese switching
  took effect immediately while BLE acquisition and Discord stayed connected;
- PyInstaller analysis includes `heart_rate_presence.ui_qt.manual_dialog`;
- final pytest result is 91 passed in 0.57 seconds.

User-visible Pause/Resume, manual dialog, runtime language switching, tray, and
normal Exit remain the final hands-on packaged controls checklist.

### Language menu automated acceptance

The Qt view test verifies that the main-window language control:

- displays a globe symbol instead of a cycling language label;
- exposes direct menu actions for Simplified Chinese, English, and Japanese;
- checks the active language;
- forwards exactly the selected language to the controller;
- immediately retranslates the main window.

Language-menu regression result:

```text
pytest: 91 passed in 0.57 s
ruff: passed
compileall: passed
git diff --check: passed
```

Coverage includes:

- Valid default-range boundaries: 0, 80, 300.
- Invalid values: 29, 241, empty, text, decimal string, float, and `None`.
- Manual provider storage/clear.
- Mock connect/update/clear/close.
- Missing, damaged, partial, and wrong-type configuration.
- Service connection/update/clear/close adapter failures.
- Empty Client ID fallback to Mock.
- Real adapter payload translation and partial-connect cleanup.

## Executed v0.1 verification — 2026-08-01

| Check | Result |
| --- | --- |
| `pytest` | 29 passed in 0.07 s |
| `ruff check .` | All checks passed |
| `compileall src tests` | Passed |
| Hidden source GUI smoke | Mock connected; updated 78; cleared; closed |
| Logging smoke | Timestamp/level/component/event written |
| Real adapter failure isolation | `[WinError 5]` returned as disconnected result; no crash |
| PyInstaller 6.21.0 build | Passed on Python 3.13.9 / Windows 11 |
| Packaged GUI smoke | Launched; updated 78; cleared; closed normally |

Built artifact:

```text
dist\HeartRateDiscordPresence.exe
size: 12,921,507 bytes
SHA256: AF3F18A546D97B693718F60B93088BCB96A381DEF939632AB9A3E42057D4F7A9
Authenticode: NotSigned
```

The hash applies to the build made on 2026-08-01 and changes after rebuilding.

## Real Discord manual acceptance

This checklist requires the user's own Discord Application ID:

1. Start the Discord desktop client.
2. Configure a valid Application/Client ID and set `mock_mode` to `false`.
3. Start Heart Rate Discord Presence and confirm `Discord：已连接`.
4. Enter 78 and click Update.
5. Open the Discord profile/activity view and confirm `❤️ 78 BPM` with state
   `Manual heart-rate input`.
6. Change to 90 and confirm the displayed activity changes.
7. Click Clear and confirm the activity disappears.
8. Close and restart Discord, click Reconnect if needed, and confirm update and
   clear still behave correctly.
9. Close this application and confirm the activity clears when
   `clear_presence_on_exit` is true.

Record the Discord version, Application ID suffix only (never a Token), and
relevant log exception if any step fails.

## Manual invalid-input acceptance

For each of `-1`, `301`, empty, `abc`, and `80.5`:

1. attempt Update;
2. confirm a clear validation message appears;
3. confirm the current-display label does not change;
4. confirm no Mock update log or real Discord change occurs.

## Next-version automated acceptance

The architectural refactor must add tests for:

### Shared reading model

- A manual BPM becomes a `HeartRateReading` with source ID and timestamp.
- Optional battery and RR fields can be absent.
- Stale state is reached after 10 seconds without a new reading.
- A pre-disconnect reading is not treated as new after reconnection.

### Provider and output isolation

- A provider exception does not terminate the service.
- An output exception does not corrupt the latest accepted reading.
- Manual input remains explicitly labeled as manual.
- No provider is selected automatically after the selected provider fails.
- Output pause clears Presence and resume republishes only a valid current
  reading.

### Localization

- `zh-CN`, `en`, and `ja` resource sets load.
- Missing keys fall back to English and produce a warning log.
- GUI and Discord output languages can differ.
- A Discord language change schedules a refresh at the next permitted update.
- An unchanged BPM does not prevent the scheduled language refresh.

### Configuration migration

- Current v0.1 configuration loads with new defaults.
- Existing Discord Client ID and recognized settings are preserved.
- A successful write-back creates `config.json.bak`.
- Invalid generated JSON never replaces the live configuration.
- A failed migration leaves the original configuration readable.

### Configurable portable milestone

These tests are required before the planned `0.2.0` portable release:

- [Automated] Settings renders through a controller contract and contains no
  Provider, Discord, OSC, or persistence business logic.
- [Automated] The main window replaces its live page with Settings and returns
  without creating a second top-level window.
- [Automated] Category and footer controls forward intent to the controller.
- [Automated] Developer navigation is hidden by default and Settings
  retranslates at runtime.
- [Automated] Form rendering does not emit change intent; explicit Provider,
  Mock, and language edits are forwarded through the controller.
- [Automated] Presenter maintains separate base and draft configurations,
  previews language/theme, protects dirty Back navigation, and restores
  previews on Cancel without configuration I/O.
- [Automated] Runtime Apply covers non-runtime saves, successful replacement,
  Pause-before-start, composition failure, startup failure/exception, save
  failure, and reconstruction of a closed prior runtime.
- [Automated] Presenter commits a successful asynchronous Apply and keeps a
  failed candidate editable with the failure detail.
- [Automated] OSC Receiver preparation reserves a UDP port without receiving,
  start reuses the reservation, and occupied preparation leaves no live
  receiver.
- [Automated] A changed OSC listen port is prepared before old-runtime stop;
  preparation failure leaves old runtime/configuration untouched, while a
  same-port non-endpoint change skips conflicting prebind.
- [Automated] Matching OSC listen and relay endpoints are rejected before any
  runtime change.
- Apply validates and remains on Settings; Cancel restores language/theme
  preview; Back follows the confirmed three-choice unsaved-change flow.
- Source, Mock, and OSC hot switches preserve a user Pause.
- Runtime preparation failure restores the old runtime and configuration.
- A successfully initialized but offline Provider remains selected instead of
  rolling back.
- A new OSC port is bound before the old listener is released; occupied-port
  failure retains the old port.
- Disabling Mock sends only the newest valid reading after real Discord
  reconnects.
- A manual BLE scan runs once for at most 8 seconds, is cancelable, and never
  changes the current device without selection plus Apply.
- Only the saved privacy-safe device identity is eligible for automatic
  reconnect after restart.
- [Automated 2026-08-03] BLE scan filtering, deduplication, cancellation,
  privacy-safe identity normalization, saved-device configuration, and
  Settings controller routing pass without physical Bluetooth hardware.
- [Automated 2026-08-03] Close-to-tray, direct close-to-exit, close-notice
  suppression, presentation-only persistence, and English/Japanese tray-menu
  retranslation pass with Qt's offscreen platform.
- [Automated 2026-08-03] Portable path creation, write probes, valid legacy
  migration, fresh-start selection, invalid legacy rejection, log copying,
  Recycle Bin failure rollback, and preservation of the legacy directory pass
  entirely in temporary directories with an injected recycler.
- A source checkout without an official Discord Application ID uses Mock;
  formal release packaging rejects an empty official ID.
- `--developer-mode` overrides are session-only and logs never contain the full
  Client ID.
- [Automated 2026-08-03] Build-identity validation, persisted override
  replacement, developer argument removal before Qt parsing, hidden Developer
  navigation, numeric validation, session runtime application, and Unicode
  double-null Recycle Bin source buffering pass without Discord or filesystem
  deletion.
- [Automated] Configuration writes validate a complete temporary file, retain
  only the immediately previous valid `.bak`, and restore the prior live and
  backup bytes after candidate or post-replacement failure.
- [Automated] A damaged live configuration does not replace the last valid
  backup; directory-creation errors are reported without changing files.
- Runtime restoration after an Apply failure remains pending with hot-switch
  orchestration.
- The portable build creates only `data` and `logs` in its own writable
  directory.
- An unwritable directory fails clearly without `%APPDATA%`,
  `%LOCALAPPDATA%`, or elevation fallback.
- Legacy `%APPDATA%` migration validates before activation and retires the old
  directory through the Recycle Bin only after success.

Latest full automated regression:

```text
2026-08-03
pytest: 199 passed in 1.56 s
```

### PySide6 portable onedir smoke acceptance — 2026-08-03

```text
build: passed
files: 286
package bytes: 124,781,784
EXE bytes: 3,148,318
window title: 心率状态
first-run data/config.json: created and JSON-valid
first-run logs/heart-rate-presence.log: created
developer-mode startup: passed
post-test package data/logs cleanup: passed
```

The `bleak.backends.corebluetooth`/`objc` collection warning is a macOS-only
backend warning and does not remove the packaged Windows WinRT backend. Qt's
Windows platform plugin and all three locale resources were present.

### PySide6 0.2.0 release smoke acceptance — 2026-08-03

```text
release identity validation: passed
official Discord Application ID persisted on first run: passed
build: passed
files: 286
package bytes: 124,781,807
EXE bytes: 3,148,341
process remained running after five seconds: passed
first-run data/config.json: created and JSON-valid
first-run logs/heart-rate-presence.log: created
post-test package data/logs cleanup: passed
pytest: 199 passed in 1.56 s
ruff: passed
archive: HeartRateDiscordPresence-0.2.0-windows-x64.zip
archive bytes: 49,965,696
archive SHA-256: 05720B0E59DA17F633E81E3E50E9ADDD530A94A82ED87CD236CEDF7F7933E8B0
```

### Packaged HeartRate2OSC-to-Discord acceptance — 2026-08-05

The final `0.2.0` onedir executable was started with the production Discord
Application ID, Real Mode, and the HeartRate2OSC provider listening on
`127.0.0.1:9011`.

```text
local Discord Rich Presence IPC connection: passed
OSC receiver bind on UDP 9011: passed
HeartRate2OSC-compatible connection packet: accepted
HeartRate2OSC-compatible 80 BPM packet: accepted
Discord Presence update: passed (three logged updates)
logged source_id: osc-heart-rate2osc
application remained responsive: passed
```

No live VRCUtil packet arrived during the 35-second final-package observation,
so a local protocol-conformant packet was used to verify the packaged parsing
and Discord-output path. The earlier physical-band coexistence acceptance
continues to cover the real VRCUtil and Xiaomi Smart Band path.

- Fresh configuration also retires detected legacy data; any failure leaves
  the old directory intact.
- Logs rotate at 2 MB with five historical files.

### Paused automatic-update acceptance

Automatic updating is not part of the active milestone. When work resumes, its
tests must cover the signed-manifest and ZIP-hash trust chain, fixed official
source, stable/developer channels, skip/postpone behavior, offline updater
boundaries, program-file-only replacement, rollback, 30-second local health
handshake, and post-health configuration migration.

Do not add an updater control or claim update support until these tests and the
remaining signing-private-key custody decision are complete.

### Scope protection

- No BLE hardware, VRCUtil, VRChat, history, alert, or third-party plugin is
  required for automated tests.
- No non-functional controls for deferred features appear in the GUI.
- Automated tests require no device, VRCUtil, VRChat, or Discord process.

### OSC compatibility core

The OSC tests use generated protocol messages, Mock subscribers/senders, and
an ephemeral loopback UDP port. They cover:

- HeartRate2OSC normalized values for BPM `0`, `109`, and `123`;
- separate OSC boolean connection and disconnection messages;
- OSC bundles, unrelated addresses, malformed packets, and invalid values;
- disconnect clearing and reconnect recovery with the newest pending value;
- one receiver distributing to multiple isolated consumers;
- explicit occupied-port failure;
- byte-preserving relay of unknown and malformed datagrams;
- contained relay transport failures and idempotent cleanup.

These tests do not require VRCUtil or VRChat. Live coexistence is a separate
manual acceptance step, recorded below as completed on 2026-08-03.

Six runtime integration tests additionally cover:

- explicit opt-in and HeartRate2OSC Provider selection;
- real loopback UDP through Provider, Service, and Mock Discord output;
- one ingress shared by Provider parsing and byte-preserving relay;
- occupied-port rollback without leaving Discord output connected;
- duplicate-start rejection and idempotent shutdown.

Six composition tests cover the production Qt selection boundary:

- `ble-standard` remains the safe default;
- manual Provider remains available for legacy/debug use;
- explicit OSC selection creates `OscCompatibilityRuntime`;
- OSC selection without the enable switch is rejected;
- the basic Service runtime delegates start and stop correctly;
- Presenter shutdown uses the runtime boundary rather than bypassing it.

### Live VRCUtil coexistence acceptance — 2026-08-03

The compatibility path was exercised with a real Xiaomi Smart Band 10,
VRCUtil 3.3.1 / HeartRate2OSC 3.1.1, the source PySide6 application, and the
local Discord desktop client:

1. Back up both user configuration files.
2. Set VRCUtil's global OSC Send port to `9011`.
3. Select `osc-heart-rate2osc`, explicitly enable compatibility mode, listen
   on `127.0.0.1:9011`, and relay to `127.0.0.1:9000`.
4. Confirm the Qt UI reports `VRCUtil HeartRate2OSC · receiving` and displays
   changing live BPM values.
5. Confirm the Discord adapter connects and logs successful Rich Presence
   updates from source `osc-heart-rate2osc`.
6. Bind a temporary loopback receiver to port `9000` and confirm relayed
   `/avatar/parameters/hrs/value` float packets and
   `/avatar/parameters/hrs/connection` true packets arrive.

Observed BPM values changed across the sample, including `84` through `74`,
and the application continued updating Discord while VRCUtil retained the
band connection. The application owned UDP `127.0.0.1:9011`; the temporary
receiver captured two value and two connection packets on port `9000`.

VRChat was not running during the initial application-side acceptance.
Afterwards, the user entered a live VRChat session without changing the proxy
topology and confirmed that VRChat successfully received the relayed OSC
output. The complete coexistence path is therefore manually accepted:

```text
Xiaomi Smart Band 10
-> VRCUtil / HeartRate2OSC
-> application ingress on UDP 9011
-> Discord Rich Presence
-> application relay to VRChat on UDP 9000
```

This final VRChat observation is a user-confirmed manual acceptance, not an
automated assertion of a particular avatar parameter or visual asset.

## Future device acceptance

These tests are specified now but remain deferred until physical device
providers are implemented.

### Saved-device behavior

1. Save device A and restart the application.
2. Confirm only device A is automatically connected.
3. Make device A unavailable while a same-model device B is visible.
4. Confirm the application does not connect to device B.
5. Confirm device B is offered only for manual user selection.

### Scan policy

1. Make the saved device unavailable.
2. Confirm at most three scans occur.
3. Confirm each scan is bounded to 8 seconds.
4. Confirm a 2-second interval occurs between attempts.
5. Confirm the final GUI state reports no available device and scanning stops.

### Disconnect and reconnect

1. Publish a valid BPM from the selected device.
2. Disconnect the device.
3. Confirm Discord no longer shows the previous BPM.
4. Confirm Discord and GUI show a localized disconnected state.
5. Reconnect and confirm BPM output resumes only after a new valid reading.

## Future alert acceptance

Alerting remains TODO. Before implementation, tests must cover:

- alerts disabled by default;
- valid readings crossing the provisional 45/160 thresholds;
- a 30-second sustained crossing before activation;
- a 30-second sustained recovery before clearing;
- malformed packets never presented as physiological alerts;
- Restore Defaults and threshold edits require secondary confirmation;
- alert wording is approved separately in all supported languages.
