# Heart Rate Discord Presence — Development Plan

## Active milestone — configurable portable application

The original five-stage v0.1 plan below is retained as project history. The
current implementation priority is the configurable portable PySide6
application defined in
[`CONFIGURABLE_PORTABLE_MVP.md`](CONFIGURABLE_PORTABLE_MVP.md).

Implementation sequence:

1. introduce settings-state/controller boundaries and replace the PySide6
   placeholder with the in-window Settings page;
2. [Completed] implement validated atomic configuration write-back and runtime
   transaction orchestration for Provider, Mock, GUI/Discord language, and
   theme;
3. [Completed] OSC ports, BLE selection, tray behavior, and developer-mode
   settings;
4. [Core completed] move configuration/logging to the writable portable
   directory and implement safe `%APPDATA%` migration; packaged Windows
   acceptance remains;
5. [Onedir test build completed] cut the packaged UI over to PySide6, finish
   manual release acceptance, and build the `0.2.0` Windows x64 portable ZIP.

Automatic updates are not in this sequence. Their investigated design is
recorded for later work, but implementation is paused until the five steps
above pass.

## Objective

Deliver v0.1 of a Windows desktop application that accepts a manually entered
heart rate and publishes it through Discord Rich Presence using the local
Discord desktop client.

The application must remain usable without VRChat, VRCUtil, a heart-rate
device, a Discord Client ID, or a running Discord client.

## Scope

### Included in v0.1

- Manual integer BPM input with a configurable default range of 30–240.
- Tkinter/ttk desktop GUI.
- Explicit update and clear actions.
- Provider, service, and presence-adapter boundaries.
- Real Discord RPC mode through an optional `pypresence` adapter.
- Mock mode that records intended presence operations without Discord.
- JSON configuration under `%APPDATA%\HeartRateDiscordPresence`.
- Rotating application logs under
  `%APPDATA%\HeartRateDiscordPresence\logs`.
- Automated tests that never require a real Discord client.
- Reproducible PyInstaller build script for Windows.

### Explicit non-goals

- VRChat process detection or dependency.
- VRCUtil/HeartRate2OSC/OSC runtime integration.
- Heart-rate devices, history charts, system tray, autostart, accounts, or a
  database.
- Discord user tokens, user login automation, or modification of Discord's
  manual custom status.
- A custom implementation of Discord IPC.

## Environment Baseline — 2026-08-01

- Workspace: `D:\ProgramData\WorkSpace\心率监测`
- Existing workspace content: empty
- Git repository: no
- Python: CPython 3.13.9 from Miniconda
- pip: 25.2
- Git: 2.54.0.windows.1
- Tkinter: 8.6
- Windows `py` launcher: unavailable
- Initially installed: no `pytest`, `pypresence`, `PyInstaller`, or `ruff`
- pip environment: `PIP_NO_INDEX=1`, so dependency installation may require
  temporary explicit network access

`pypresence` is selected as the first real-RPC implementation because its
public `Presence` API exposes `connect`, `update`, `clear`, and `close`, and
its current package metadata declares Python 3.9 or newer. The adapter boundary
allows replacement without changing providers, services, or UI code.

## Project-root Decision

The current workspace is already a dedicated, empty project directory.
Therefore the repository files are placed directly in it instead of adding a
second `heart-rate-discord-presence` directory level. This avoids redundant
nesting while preserving the requested internal layout.

## Five Stages

### Stage 1 — Investigation and planning

1. Inventory the workspace without modifying existing content.
2. Record Python, pip, Git, Tkinter, test, RPC, lint, and packaging tools.
3. Review the selected RPC library's public API and compatibility metadata.
4. Record scope, risks, intended files, and validation gates.

Exit gate:

- This plan exists and can be read.
- No pre-existing user files have been overwritten.
- Missing external inputs have a non-blocking fallback.

### Stage 2 — Skeleton and core logic

1. Create packaging metadata, source layout, example configuration, scripts,
   and project guidance.
2. Implement configuration loading with safe defaults and warning logs.
3. Implement BPM model/validation.
4. Define provider and presence protocols.
5. Implement `ManualHeartRateProvider` and `MockDiscordPresenceClient`.
6. Implement `HeartRateService` using dependency injection.
7. Add core unit tests and run them.

Exit gate:

- Core tests pass without Discord.
- Invalid BPM values do not reach the presence adapter.
- Presence exceptions are converted to service results rather than crashing.

### Stage 3 — Discord adapter and GUI

1. Implement the optional `pypresence` adapter behind the protocol.
2. Implement asynchronous connection handling and safe cleanup.
3. Build the Tkinter/ttk window with input, update, clear, connection status,
   current display, and clear validation messages.
4. Support Enter as an explicit update action.
5. Verify startup in Mock mode and in Real mode with Discord unavailable.

Exit gate:

- The GUI starts from source in Mock mode.
- RPC connection work cannot block Tkinter's main thread.
- Closing the application attempts configured cleanup and releases resources.

### Stage 4 — Testing and packaging

1. Run the full pytest suite.
2. Run `ruff check` and Python bytecode compilation.
3. Execute source-launch smoke tests.
4. Add a PyInstaller spec or command script and attempt a Windows build.
5. Record the real-Discord manual acceptance checklist.

Exit gate:

- Automated tests and quality checks pass.
- A build is produced, or the exact blocking error and reproducible command are
  documented.

### Stage 5 — Documentation and delivery

1. Complete the user README and changelog.
2. Complete product, architecture, test, troubleshooting, and future VRCUtil
   design documents.
3. Verify documented commands against the actual project.
4. Produce a final file-change and test-result summary.

Exit gate:

- Source run, Mock demonstration, validation, clear behavior, automated tests,
  documentation, and reproducible Windows build flow are all present.

## Planned Dependency Policy

- Runtime dependencies remain minimal: `pypresence` only.
- Tkinter and logging come from the Python standard library.
- Development dependencies: `pytest`, `ruff`, and `pyinstaller`.
- The real RPC dependency is imported lazily so Mock mode works even when it is
  not installed.
- No OSC dependency is introduced in v0.1.

## Primary Risks and Mitigations

| Risk | Mitigation |
| --- | --- |
| Discord Client ID is unavailable | Default to Mock mode and use a placeholder configuration value. |
| Discord is not running | Catch adapter errors, report disconnected state, and keep the GUI usable. |
| `pypresence` is unavailable or incompatible | Keep the adapter optional, record the real error, and retain a fully tested Mock client. |
| Network package installation is disabled | Request narrowly scoped installation access only when required; preserve scripts regardless. |
| Python 3.13 packaging incompatibility | Test locally; document a Python 3.11/3.12 fallback if necessary. |
| RPC work freezes Tkinter | Perform connection and presence operations outside the GUI thread and marshal results back with `after`. |
| Shutdown races with RPC work | Make cleanup idempotent, bound worker shutdown, and log failures without blocking exit indefinitely. |

## External User Action

Only the final Real Mode acceptance requires an external action:

1. Create an Application in the Discord Developer Portal.
2. Name it `Heart Rate Monitor` if that is the desired displayed application
   name.
3. Copy its Application ID into the local `config.json`.

No Discord token is required or accepted. Rich Presence image assets are
optional.

## Post-v0.1 Device and Output Decoupling

The approved target architecture separates acquisition providers from output
modules through a shared `HeartRateReading` domain model. VRCUtil is an
optional compatibility source and is not part of the preferred direct-device
runtime.

### Migration sequence

1. Introduce `HeartRateReading`, provider lifecycle/status types, and the
   `HeartRateOutput` protocol while preserving current manual/Discord behavior.
2. Adapt the existing manual provider and Discord presence adapter to the new
   contracts.
3. Add built-in provider and output registries at the composition root.
4. Add per-source state and explicit user-selected-source behavior with no
   automatic fallback.
5. Add localization infrastructure for Simplified Chinese, English, and
   Japanese, including independent GUI and Discord language settings.
6. Preserve existing configuration and add a backed-up migration mechanism
   before any changed configuration is written.

The original architecture-only stopping point has been superseded by the
single-device MVP decision.

Completed:

1. implement and test `StandardBleHeartRateProvider`;
2. verify Xiaomi Smart Band 10 NFC standard BLE Heart Rate Service;
3. implement bounded scanning and direct `0x2A37` subscription.

Completed since this plan was first written:

1. [Completed] publish provider callback readings through `HeartRateService`;
2. [Completed] connect Provider, SourceCoordinator, Service, and Output in the
   production PySide6 composition;
3. [Completed] implement the serialized PySide6 worker/presenter path;
4. [Completed] test disconnect, stale data, reconnect, pause, and manual
   takeover;
5. [Completed] build and live-test the single-device PySide6 `onedir` package;
6. [Completed] implement and accept the VRCUtil/HeartRate2OSC-to-Discord path
   with transparent VRChat relay.

The active next work is the settings/portable sequence at the top of this
document. Later versions may add opt-in history, alerts, custom templates, more
device families, and automatic updates after separate reviews.

### Multi-device acceptance requirements

- More than one provider can be configured without provider-specific changes
  to Discord or other outputs.
- Every reading carries a stable source identity and timestamp.
- The UI shows the selected source and status.
- A failed provider does not stop the service or outputs.
- The application never auto-selects a different provider after failure.
- One failed output does not prevent other outputs from publishing.
- Cross-device averaging or merging is disabled by default.
- Automated tests use Mock transports and do not require physical devices.

### Frozen next-version acceptance requirements

- Existing manual input and Discord behavior remain functional.
- Manual readings are represented by `HeartRateReading`.
- The service depends on Provider and Output protocols, not concrete adapters.
- Simplified Chinese, English, and Japanese resources load successfully.
- Missing translation keys fall back to English.
- GUI and Discord output languages can be configured independently.
- Old configuration files load without losing the Discord Client ID.
- Configuration write-back creates and validates a backup-safe migration.
- No non-functional device, alert, history, or multi-output controls appear.

## PySide6 phase-two implementation plan

1. [Completed] Add a Qt-neutral `SourceCoordinator` and manual-only tests.
2. [Completed] Narrowly change the core manual hard range from `30–240` to
   `0–300` and update boundary tests without moving validation into the UI.
3. [Completed] Add one serialized Qt worker and a presenter that produces
   immutable view state.
4. [Completed] Implement the manual-debug window, Pause/Resume, reconnect
   behavior, tray lifecycle, and separate monitored/output displays.
5. [Partially completed] Implement in-window Settings with
   Apply/Cancel/Back, reversible language/theme previews, and transactional
   Provider/Mock/OSC switching. The launch-argument-only Developer category
   remains.
6. [Current] Add configuration, settings-controller, rollback, portable path,
   migration, and packaged acceptance tests.

Exit gates:

- the original 40 tests remain green;
- new tests cover `0`, `80`, `300`, out-of-range rejection, pause persistence,
  update coalescing, and reconnect classification;
- no blocking Discord operation runs on the Qt GUI thread;
- manual takeover saves and restores coordinator state;
- manual values never enter history-facing events;
- ordinary users do not configure the built-in Discord Application ID;
- Tkinter remains available until the later cutover.
