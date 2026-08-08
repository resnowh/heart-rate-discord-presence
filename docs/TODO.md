# Current TODO

## Completed milestone: configurable portable PySide6 application

The Provider-to-Discord application core and VRCUtil coexistence chain are
working. The active priority is now the program body, not automatic updating.
The authoritative behavior contract is
[`CONFIGURABLE_PORTABLE_MVP.md`](CONFIGURABLE_PORTABLE_MVP.md).

Implementation order:

1. [Form slice completed 2026-08-03] Replaced the PySide6 Settings message-box
   placeholder with an in-window page, framework-neutral `SettingsState`,
   narrow `SettingsController`, category navigation, and
   Apply/Cancel/Back/Restore intent forwarding. Added draft controls for
   Provider, Mock mode, GUI language, Discord language, and theme. Language
   and theme preview immediately and Cancel restores their base values.
2. [Core completed 2026-08-03] Added UI-independent `ConfigStore` and
   `JsonConfigStore` boundaries with complete candidate serialization,
   reread/validation, atomic replacement, one immediately previous valid
   `config.json.bak`, temporary-file cleanup, and restoration of both live and
   backup bytes after failure. The current settings transaction now uses this
   store.
3. [Core completed 2026-08-03] Connected Provider, Mock mode, GUI language,
   Discord language, and theme to transactional persistence and runtime
   replacement. Candidate composition/start/save failures restore the prior
   configuration and runtime; closed OSC runtimes are rebuilt from the old
   configuration, and a user's Pause is active before a candidate Provider
   starts.
4. [Completed 2026-08-03] Added OSC listen port, raw-relay toggle, and VRChat
   relay-port controls. A changed listen port is reserved before the old
   listener is released; occupied ports leave the old runtime and
   configuration untouched. Matching listen/relay endpoints are rejected.
5. [Completed 2026-08-03] Persisted privacy-safe BLE device selection and
   added a one-round, cancelable 8-second manual scan control. Scan results
   only update the candidate list; the active device changes after explicit
   selection plus Apply.
6. [Completed 2026-08-03] Added localized system-tray lifecycle. Close
   defaults to minimize, the first explanation can be suppressed and restored
   from Behavior settings, double-click restores the window, and tray Exit
   performs normal application cleanup without a second confirmation.
7. [Completed 2026-08-08] Moved configuration and bounded rotating logs
   to `data` and `logs` beside the application. Added startup write probes,
   localized blocking errors, explicit `%APPDATA%` migrate/fresh choice,
   configuration validation, log copying, Recycle Bin retirement, and
   portable rollback on failure. Packaged Windows and downloaded-release
   first-run acceptance passed.
8. [Completed 2026-08-03] Added the build identity
   boundary, ordinary-user override removal, session-only `--developer-mode`,
   read-only official/current ID fields, immediate temporary switch/restore,
   ID-redacted logging, formal `-Release` build validation, and the public
   official Heart Rate Monitor Application ID.
9. [Release package completed 2026-08-03] PySide6 `onedir` builds cleanly and
   launches with Qt platform plugins, three locales, BLE dependencies,
   developer mode, portable logs, and first-run `data/config.json`. The test
   package contains 286 files and about 124.8 MB. Version `0.2.0`, official
   ID validation, fresh-package startup smoke acceptance, and a clean
   Windows x64 ZIP are complete.
10. [Completed 2026-08-05] The final packaged executable connected to the
    local Discord client, bound the HeartRate2OSC ingress port, parsed a
    protocol-conformant 80 BPM sample, and logged three real Rich Presence
    updates. The clean `0.2.0` ZIP remains the minimum deliverable.

Current verification baseline:

```text
2026-08-08
pytest: 199 passed
ruff: passed
git diff --check: passed
GitHub release: v0.2.0 published and download smoke-tested
```

Not in the active milestone:

- automatic-update implementation;
- installer, one-file executable, or registry integration;
- history, alerts, new device families, autostart, or multi-output.

## Completed milestone: physical-device core chain

1. [Completed] Update `HeartRateService._on_reading()` to validate and publish
   automatic Provider readings.
2. [Completed] Route automatic readings through `SourceCoordinator`.
3. [Core completed] Service tests cover automatic BLE-style readings, invalid
   range, manual-route isolation, output failure, Pause/Resume, and resuming
   with the latest monitored value. Provider disconnect propagation and
   bounded reconnect plus stale-reading timeout are implemented.
4. [Completed] Run a real Xiaomi Smart Band 10 NFC to Discord acceptance test.

Mock acceptance completed on 2026-08-01:

```text
real band -> production BLE Provider -> SourceCoordinator
-> HeartRateService -> Mock Discord output
updates: 11
observed BPM: 92–106
latest BPM: 106
```

Real Discord acceptance completed on 2026-08-01:

```text
duration: 30 seconds
Discord updates: 18
observed BPM: 87–94
latest BPM: 94
result: real BLE-to-Discord chain completed
```

The script connected through local Discord RPC, published every accepted
reading, then cleared and closed according to the local configuration. Visual
confirmation in the Discord profile remains a user-observed manual check.

First real-Discord attempt on 2026-08-01 reached `104 BPM` from the band but
failed during `pypresence.update()` with:

```text
RuntimeError: Cannot run the event loop while another loop is running
```

Cause: the BLE Provider callback runs on its asyncio thread while `pypresence`
requires all RPC operations to execute on one dedicated non-asyncio worker
thread.

The required `SerializedHeartRateOutput` fix is now implemented. It runs
connect, publish, clear, and close on one dedicated worker and propagates
adapter errors back to the service without terminating the worker. Targeted
verification passed:

```text
pytest: 32 passed
ruff: passed
```

The physical-band acceptance against real Discord passed after this fix.

Real acceptance command:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe scripts\run_ble_service_discord.py --seconds 30
```

Latest automated baseline:

```text
2026-08-01
pytest: 91 passed
ruff: passed
compileall: passed
git diff --check: passed
```

Exit condition:

```text
Xiaomi Smart Band 10 NFC
-> StandardBleHeartRateProvider
-> SourceCoordinator
-> HeartRateService
-> Discord Rich Presence
```

## Completed milestone: VRCUtil OSC coexistence

Controlled proxy experiment completed on 2026-08-01:

```text
VRCUtil / HeartRate2OSC -> 127.0.0.1:9011
-> capture + heart-rate decode + byte-identical relay
-> 127.0.0.1:9000

captured: 8 ingress / 8 forwarded
forwarding: matching byte lengths and SHA-256 digests
value path: /avatar/parameters/hrs/value, OSC float
connection path: /avatar/parameters/hrs/connection, OSC T/F
```

Implementation status:

1. [Completed] Shared `OscDatagramReceiver` owns one configurable UDP socket
   and isolates independent subscribers.
2. [Completed] HeartRate2OSC normalized-float codec and
   `OscHeartRateProvider`.
3. [Completed] Independent raw `OscPacketRelay` with injectable Mock sender.
4. [Completed] Twenty-five OSC tests covering BPM `0`, normalized values,
   malformed packets, bundles, disconnect, port occupation, consumer failure,
   and unrelated-address relay.
5. [Completed] Application configuration and `OscCompatibilityRuntime` start
   and stop receiver, Provider, Service/output, and relay with rollback.
6. [Completed] Select this runtime from the production Qt composition root when
   `selected_provider` is `osc-heart-rate2osc`; keep the current BLE path
   unchanged for `ble-standard`.
7. [Completed 2026-08-03] Exposed source selection and OSC values in the
   PySide6 in-window settings page.
8. [Completed 2026-08-03] Real band, VRCUtil, this application, Discord, and
   VRChat coexist successfully. The application received live BPM on `9011`,
   updated real Discord Presence, relayed HeartRate2OSC value/connection
   packets to `9000`, and the user confirmed VRChat received the relayed OSC.
9. [Completed 2026-08-03] Final in-VRChat manual acceptance completed while
   the Discord output path remained active.

The permanent implementation must not edit VRCUtil settings automatically.
The user explicitly enables compatibility mode and configures VRCUtil's global
OSC destination as `9011`. Port conflicts must be shown as errors.

## MVP UI and lifecycle

1. [Completed] Implement the serialized output worker and Qt presenter.
2. [Completed] Connect PySide6 status rendering to Provider, Service, and
   Discord state.
3. [Completed] Add the separate manual-debug takeover window.
4. [Completed] Implement BLE disconnect, one-minute reconnect, and the
   10-second stale-reading timeout.
5. [Completed 2026-08-08] The PyInstaller `onedir` package passed launch and
   live-chain checks. The user-facing `0.2.0` portable ZIP was published on
   GitHub and passed a fresh download, extraction, and first-start test.

Production Qt entry:

```powershell
.\scripts\run_qt_app.ps1
```

The production presenter automatically starts the verified BLE-to-Discord
composition, polls core state off the GUI thread, keeps acquisition active
while output is paused, and performs configured cleanup on application exit.
The settings button opens the completed in-window settings center. Category
controls, persistence, and transactional runtime switching are implemented.

Live Qt acceptance on 2026-08-01:

```text
process: responsive
Discord RPC: connected
BLE source: Xiaomi Smart Band 10
observed GUI-session BPM: 104–107
Presence updates: continuous
```

The application was intentionally left running for user inspection.

Final Qt integration regression:

```text
pytest: 73 passed in 0.17 s
ruff: passed
compileall: passed
git diff --check: passed
```

Final BLE lifecycle regression:

```text
pytest: 79 passed in 0.27 s
ruff: passed
compileall: passed
git diff --check: passed
```

Final stale-policy regression:

```text
pytest: 85 passed in 0.49 s
ruff: passed
compileall: passed
git diff --check: passed
```

Final manual-debug regression:

```text
pytest: 90 passed in 0.53 s
ruff: passed
compileall: passed
git diff --check: passed
```

PySide6 `onedir` test package built on 2026-08-01:

```text
directory: dist\HeartRateDiscordPresence-Qt-Test
files: 286
package bytes: 124,689,536
executable bytes: 3,056,192
SHA-256: F962719ECC9C4E978CC364D0107534FC4732FFC217794071226BA997295D7B9A
Authenticode: NotSigned
```

Packaged smoke acceptance passed:

- executable launched without a local Python command;
- Qt window remained responsive;
- local Discord RPC connected;
- the physical Xiaomi band published observed 76–77 BPM;
- the globe menu opened and Chinese, English, and Japanese took effect
  immediately without interrupting BLE acquisition or Discord RPC;
- PyInstaller analysis contains the manual dialog;
- Qt platform plugin, three language files, Bleak, and required Conda runtime
  DLLs passed the build script's file checks.

The packaged process was left running for the user to inspect Pause/Resume,
manual debug, language switching, tray, and normal Exit.

Language-menu source regression:

```text
pytest: 91 passed in 0.57 s
ruff: passed
compileall: passed
git diff --check: passed
```

The globe-menu build is now the current package and was left running for the
user to inspect.

BLE lifecycle behavior now implemented:

- scan at most three times, for up to 8 seconds each, with 2-second intervals;
- after a live connection drops, clear current BPM and Discord Presence;
- wait 60 seconds before one new bounded scan round;
- reconnect only the device identity confirmed during this process;
- stop scanning and report no available device after the bounded round fails.

The selected device identity is persisted across application restarts without
storing the raw BLE address.

Stale-reading behavior now implemented:

- every accepted automatic device reading resets a 10-second timer;
- BPM `0` is a valid reading and resets the timer like any other value;
- expiry clears current BPM, SourceCoordinator routing, and Presence;
- Qt shows a localized stale warning in Chinese, English, or Japanese;
- Resume and explicit Clear cannot republish the expired reading;
- a new valid device notification clears stale state and resumes normal output.

Manual debug behavior now implemented:

- a separate main-window entry opens a secondary, non-modal debug window;
- opening it immediately routes the default `80 BPM` manual reading;
- a synchronized slider and text field accept values from 0 through 300;
- only Update or Enter publishes a changed value;
- physical-device monitoring and stale evaluation continue in the background;
- closing the window restores the newest valid physical reading;
- if the physical reading disconnected or expired, closing clears Presence;
- manual values remain excluded from future physical history/statistics.

## Completed

- Language selection now uses a globe button with a direct secondary menu for
  `简体中文`, `English`, and `日本語`; the current language is checked.
- PySide6 static main-window prototype.
- Provider/Output and `HeartRateReading` boundaries.
- `SourceCoordinator` manual takeover model.
- Default manual value `80 BPM` and default range `0–300`.
- Xiaomi Smart Band 10 NFC standard BLE acquisition and Mock BLE tests.
- Automatic Provider-to-Service-to-Output routing with failure isolation.
- Core Pause/Resume behavior that keeps acquisition active while Presence is
  cleared.

## Paused automatic-update follow-up

The design interview covered source trust, user consent, rollback, and startup
health checks. Implementation is paused at the user's request until the program
body is complete.

Confirmed direction:

- official GitHub Releases is the fixed production source;
- ordinary users receive stable releases and cannot edit the source;
- developer mode may temporarily test prereleases or a test source;
- automatic checks occur after a 10-second startup delay and every 24 hours;
- users may postpone or skip a version; updates are never forced;
- download/verification run without stopping the live heart-rate chain;
- installation requires explicit restart confirmation;
- a repository-built offline updater replaces only application files and rolls
  back failed updates;
- a signed manifest and ZIP SHA-256 are both required;
- startup health has a 30-second local-only deadline;
- configuration migration begins only after the new version passes startup
  health.

Unresolved before this work resumes:

- custody and operational rotation of the release-signing private key.

See the complete paused design in
[`CONFIGURABLE_PORTABLE_MVP.md`](CONFIGURABLE_PORTABLE_MVP.md).

## Deferred after configurable portable MVP

- Additional device families and multiple simultaneous configured devices.
- History and statistics.
- Abnormal-reading evaluation and final Discord warning copy.
- Configurable Discord publishing frequency, up to one update per minute.
- Autostart, installer, Authenticode signing, and emergency controls in the
  manual dialog.
- Automatic updates, after the paused signing-key decision is resumed.
