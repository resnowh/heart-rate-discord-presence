# Heart Rate Discord Presence — Development Plan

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
