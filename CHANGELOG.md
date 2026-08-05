# Changelog

All notable changes to this project are documented here.

## [0.2.0] - 2026-08-03

### Added

- A UI-independent `ConfigStore`/`JsonConfigStore` boundary with complete JSON
  round-trip validation, atomic replacement, one previous valid backup,
  temporary cleanup, and byte-exact rollback after save failure.
- An in-window PySide6 Settings skeleton with framework-neutral state,
  controller-only intent forwarding, category navigation, runtime
  retranslation, and main-page replacement without configuration I/O.
- Settings draft controls for Provider, Mock mode, GUI language, Discord
  language, and theme, with reversible language/theme previews and dirty-draft
  protection.
- A toolkit-independent `RuntimeSettingsManager` that composes, starts, saves,
  commits, or rolls back complete runtime changes; preserves Pause before
  Provider startup; and rebuilds a closed prior OSC runtime when direct restart
  is unavailable.
- OSC Settings controls for the HeartRate2OSC listen port, raw-packet relay,
  and VRChat relay port, with candidate UDP prebinding before old-listener
  release and occupied-port rollback.
- Privacy-safe saved BLE-device selection plus a cancelable one-round,
  8-second manual scanner. Scanning leaves the active Provider connected and
  requires explicit selection plus Apply before switching devices.
- Localized PySide6 tray lifecycle with close-to-tray as the default,
  one-time suppressible close explanation, double-click restore, Behavior
  settings, and an explicit Exit path through normal application cleanup.
- Portable `data`/`logs` path resolution, startup write probes, 2 MB rotating
  logs with five backups, and transactional legacy `%APPDATA%` migration or
  fresh-start handling with Windows Recycle Bin retirement and rollback.
- A build-time official Discord Application ID boundary and hidden
  `--developer-mode` settings with read-only official/current IDs,
  session-only numeric override, immediate restore, persistence sanitization,
  and formal-release preflight rejection when the official ID is empty.
- Correct double-null Unicode buffering for Windows Recycle Bin operations on
  application and legacy paths containing Chinese characters.
- First-run materialization of a complete safe `data/config.json`, plus a
  successful fresh PySide6 onedir build and packaged startup smoke test with
  portable logs, developer mode, Qt plugins, and three locales.
- Complete English, Simplified Chinese, and Japanese README editions with a
  language switcher and a maintenance policy tied to application-supported
  languages.
- Technology-independent `HeartRateReading` model with source identity,
  timestamp, optional RR intervals, and optional battery percentage.
- Lifecycle contracts for heart-rate Providers and Outputs.
- Simplified Chinese, English, and Japanese JSON localization resources with
  English fallback.
- Independent GUI and Discord output language configuration.
- A framework-neutral `SourceCoordinator` with temporary manual takeover and
  normal-source restoration semantics.
- Read-only BLE probes and verified Xiaomi Smart Band 10 NFC standard Heart
  Rate Service findings.
- `StandardBleHeartRateProvider` with an injected transport boundary, standard
  8/16-bit Heart Rate Measurement parsing, and a Bleak transport.
- `SerializedHeartRateOutput`, which keeps the complete Discord RPC lifecycle
  on one dedicated worker thread when readings arrive from Bleak callbacks.
- A production PySide6 presenter and application entry that compose the
  verified BLE Provider, core service, serialized output, and Discord adapter
  without placing business logic in the window.
- Background Qt command and snapshot execution, runtime Chinese/English/Japanese
  switching, automatic startup, Pause/Resume, tray lifecycle, and safe cleanup.
- Bounded BLE discovery with three 8-second scans, 2-second intervals, and a
  60-second post-disconnect reconnect interval.
- Session-local device identity pinning, Provider status callbacks, immediate
  current-BPM/Presence clearing on disconnect, and new-reading-only recovery.
- A cancelable 10-second Service stale timer that treats BPM `0` as valid,
  invalidates expired output routes, clears Presence, and exposes localized Qt
  stale state without affecting manual debug input.
- A separate PySide6 manual-debug window with default 80 BPM, synchronized
  0–300 slider/text input, explicit Update/Enter publishing, continuous physical
  monitoring, and safe restoration or clearing when the window closes.
- A reproducible independently named PyInstaller PySide6 `onedir` test build
  with explicit language resources, Qt platform plugins, Bleak collection,
  Conda runtime DLL validation, and real packaged BLE-to-Discord smoke
  acceptance.
- A globe language button with a direct checked menu for Simplified Chinese,
  English, and Japanese, replacing the previous cycle-through text button.
- A controlled VRCUtil/HeartRate2OSC loopback experiment documenting the
  normalized OSC heart-rate codec, separate connection boolean, event-driven
  Debug behavior, and byte-identical `9011` to `9000` relay feasibility.
- A shared `OscDatagramReceiver`, HeartRate2OSC-compatible
  `OscHeartRateProvider`, and byte-preserving `OscPacketRelay`, with
  `python-osc` isolated behind the Provider adapter.
- Mock and loopback UDP tests for OSC decoding, bundles, BPM `0`, connection
  state, malformed input, port conflicts, subscriber isolation, and raw relay.
- Loopback-only OSC configuration fields plus `OscCompatibilityRuntime`, which
  composes Provider, Service/output, receiver, and optional relay with
  first-packet-safe startup ordering and complete rollback.
- A common `HeartRateRuntime` lifecycle selected by the production Qt
  composition root for standard BLE, manual, or explicitly enabled
  HeartRate2OSC input; Presenter shutdown now releases runtime-specific
  resources.
- Provider-aware Qt source naming so HeartRate2OSC mode is visible before its
  first reading.
- A real Xiaomi Smart Band 10 + VRCUtil/HeartRate2OSC coexistence acceptance:
  the Qt application received live BPM on port `9011`, updated Discord Rich
  Presence through the local client, and relayed value/connection OSC packets
  to port `9000` without taking a second Bluetooth connection to the band;
  follow-up user acceptance confirmed that a live VRChat session received the
  relayed OSC.
- Tests for the new domain model, provider lifecycle, output isolation,
  localization, source coordination, and backward-compatible configuration
  loading.

### Changed

- The PySide6 Settings button now opens the in-window page instead of a
  placeholder message box.
- The OSC package lazily exports its runtime to remove an import-order cycle
  exposed by the new isolated Qt tests.
- Documented the approved configurable portable `0.2.0` milestone, including
  in-window Settings, transactional hot switching, portable data/log storage,
  legacy-data cleanup, ZIP-only distribution, and the explicitly paused
  signed automatic-update design.
- Manual input now produces a domain reading instead of passing a bare integer
  through the core.
- `HeartRateService` depends on the generic output contract while the Discord
  adapter retains its v0.1 compatibility methods.
- Tkinter and Discord user-facing strings now come from UTF-8 localization
  resources, removing the previously corrupted visible text.
- PyInstaller configuration now includes localization JSON files.
- New sessions default to `80 BPM`; the default accepted range is now `0–300`.
- Xiaomi Smart Band 10 discovery uses advertised `0x180D` plus a normalized
  device-name match instead of Xiaomi vendor identifiers alone.
- Automatic Provider callbacks are validated, routed through
  `SourceCoordinator`, and published without duplicating manual updates.
- Streaming Providers can use `HeartRateService` without implementing manual
  `submit_bpm` or `clear` methods.
- Pause clears Presence while acquisition continues; Resume publishes the
  newest routed reading without manual updates implicitly resuming output.
- The production BLE Provider-to-Service path passed a physical-device Mock
  output acceptance run with 11 consecutive updates.
- The complete Xiaomi Smart Band 10 NFC-to-real-Discord core chain passed a
  30-second acceptance run with 18 updates in the observed 87–94 BPM range.
- Automated coverage now includes 91 passing tests across BLE parsing,
  Provider lifecycle, source routing, service publishing, Pause/Resume,
  localization, configuration, serialized output execution, Qt presentation
  state and manual dialog, disconnect/reconnect and stale behavior, device
  identity selection, and Discord adapters.

### Not included

- Production BLE-to-Discord composition, BLE reconnection policy, OSC output,
  history, alerting, runtime language controls, or third-party Provider plugins.

## [0.1.0] - 2026-08-01

### Added

- Manual BPM input GUI with explicit update, clear, retry, and status feedback.
- Provider/service/presence architecture with dependency injection.
- Mock mode and optional `pypresence` Real Mode adapter.
- Safe JSON configuration and rotating per-user logs.
- Non-blocking single-worker Discord operations and safe shutdown.
- Automated tests, ruff checks, PowerShell workflows, and PyInstaller build.
- Product, architecture, test, troubleshooting, and future VRCUtil design docs.

### Not included

- VRCUtil, HeartRate2OSC, OSC, VRChat detection, hardware input, charts, tray,
  autostart, accounts, or database.
