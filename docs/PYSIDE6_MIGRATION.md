# PySide6 UI Migration

## Decision and phase-one scope

The tested Python core remains the product foundation. The UI will migrate from
Tkinter to PySide6 in the same Python process. Discord RPC, providers,
configuration, localization, models, and `HeartRateService` will not be
rewritten. The legacy Tkinter UI remains available until the Qt replacement
passes its own acceptance tests.

Phase one delivers this audit, the migration plan, and an isolated static Qt
prototype. It does not change the default application entry point and does not
connect the prototype to Discord.

## Current coupling audit

The core dependency direction is healthy: providers and outputs feed
`HeartRateService`, and none imports a GUI framework. The reusable
`Translator`, configuration loader, models, provider contracts, output
contracts, and Discord adapters are framework-neutral.

The current Tkinter boundary has four coupling risks:

1. `app.py` imports Tkinter and constructs the concrete `MainWindow`, so the
   composition root is tied to Tkinter.
2. `ui/main_window.py` accepts the concrete `HeartRateService` instead of a
   narrow UI-facing interface.
3. The window owns `ThreadPoolExecutor`, Future polling, connection commands,
   result interpretation, and shutdown cleanup. These are controller concerns,
   not widget concerns.
4. Widget enablement reads `service.connection_state` directly. This makes view
   behavior depend on domain state representation and complicates UI tests.

There is no need to alter the provider, Discord, configuration, or validation
implementations. The migration should move orchestration out of the window,
not duplicate it in Qt.

## Target dependency direction

```text
PySide6 MainWindow
    -> MainWindowController protocol
    -> Qt presenter/controller
    -> HeartRateService
    -> HeartRateProvider + HeartRateOutput
```

The view renders an immutable `MainWindowState` and forwards user intent to a
controller. The production controller will execute blocking service work on a
Qt worker thread and return state changes to the GUI thread through queued Qt
signals. The static prototype uses a fake controller and never invokes Discord.

## Confirmed runtime behavior

- The production Qt composition integrates manual debug, standard BLE,
  HeartRate2OSC input, and Discord output. History, alert evaluation, general
  multi-output, and additional device families remain deferred.
- A session starts at `80 BPM`, publishes after Discord connects, and does not
  remember a changed manual value across restarts.
- Pause clears Presence but keeps RPC available. Reconnect never overrides a
  user pause; Resume republishes the current value.
- Reconnect delays are 2, 5, 10, 30, and 60 seconds, then once per minute. A
  confirmed invalid Client ID stops retries and directs the user to settings.
- Pending BPM updates collapse to the newest value. Pause, resume, clear,
  reconnect, and shutdown commands retain their order.

The UI separately represents the monitored provider reading and the value
currently sent to Discord. This lets a future real device continue monitoring
while manual debug output temporarily controls Presence.

## Manual debug mode

- Manual mode is an explicit action in the main window's data-source row.
- It saves the previous provider/output state, temporarily switches output to
  the session's manual value, and opens one modal secondary window.
- The dialog contains a synchronized `0–300 BPM` slider and numeric field.
  Dragging only edits the value; Apply or Enter publishes it.
- `0 BPM` remains displayed and published. It does not mean disconnected,
  paused, or missing data. Exact abnormal-reading copy is a TODO.
- Out-of-range values are rejected and restore the last valid UI value.
- The disabled main window remains visible and its monitored value keeps
  updating while the dialog is open.
- Closing the dialog restores the saved provider/output state.
- Manual debug readings never enter history or statistics.
- Emergency pause controls inside the dialog are a future TODO.

When no real device is configured, the monitored value is labeled as manual
input and the source says that no real device is configured; this is not a
disconnect warning.

## Source coordination boundary

A lightweight `SourceCoordinator` is the only component allowed to choose the
provider reading routed to outputs:

```text
providers -> SourceCoordinator -> HeartRateService -> outputs
```

The production path routes the selected BLE or HeartRate2OSC Provider while
retaining save/temporary-takeover/restore semantics for manual debug.

## Proposed directory structure

```text
src/heart_rate_presence/
├─ app.py                         # legacy Tkinter composition root, retained
├─ app_qt.py                      # future production Qt composition root
├─ ui/                            # legacy Tkinter UI, retained
└─ ui_qt/
   ├─ __init__.py
   ├─ contracts.py                # narrow UI-facing controller protocol
   ├─ view_state.py               # framework-neutral immutable view state
   ├─ main_window.py              # widgets and rendering only
   ├─ manual_input_dialog.py      # modal manual-debug controls
   ├─ theme.py                    # system/light/dark/high-contrast palettes
   ├─ tray.py                     # tray lifecycle and menu
   ├─ presenter.py                # future HeartRateService adapter
   ├─ worker.py                   # serialized background command worker
   └─ prototype.py                # phase-one static prototype entry point
```

`presenter.py` and `app_qt.py` are reserved for phase two and are not created in
phase one. This avoids suggesting that live core integration is complete.

## Dependencies

- Runtime optional dependency: `PySide6>=6.10,<7`.
- Phase-two test dependency: `pytest-qt>=4.5,<5` (planned, not added yet).
- Existing `pypresence`, pytest, Ruff, and PyInstaller dependencies remain.

PySide6 is optional during phase one so the legacy application and its tests do
not require Qt. Install the prototype with `pip install -e ".[qt]"`.

## Visual and accessibility rules

- Use a compact utility-window silhouette, clear typographic hierarchy, thin
  separators, and restrained surface elevation instead of large web-style
  cards.
- Prefer `Segoe UI Variable`, falling back to `Segoe UI`.
- Follow the system color scheme by default; also expose light, dark, and
  explicit high-contrast modes.
- Use text plus status indicators so meaning never depends on color alone.
- Keep keyboard focus visible and provide accessible names/tooltips for icon
  buttons.
- Rely on Qt 6 per-monitor DPI scaling and test at 100%, 150%, and 200%.
- Default to the Windows theme. A saved light, dark, or high-contrast choice
  persists, while active Windows high-contrast mode always takes priority.
- Runtime language changes update the window and tray. Discord adopts the
  language on the next permitted update rather than bypassing rate limits.
- Language selection now uses a globe icon button. Clicking it opens a
  secondary menu with direct choices for `简体中文`, `English`, and `日本語`;
  the active language is checked and selection is forwarded to the presenter.

## Settings and lifecycle

- Settings are an in-window page using Apply, Cancel, and Back. Language and
  theme may preview immediately; Cancel restores the previous values.
- Saving a Client ID or Mock-mode change clears and closes the old RPC session,
  then reconnects in the background. A paused session remains paused.
- Release builds contain the project's public Discord Application ID. Ordinary
  users do not configure one.
- Ordinary users cannot edit the Client ID. `--developer-mode` exposes a
  session-only Developer category for temporary numeric override, Restore
  Official ID, and development controls.
- Closing the main window minimizes to tray and shows a one-time explanation.
  Tray Exit clears Presence, closes resources, and exits without confirmation.
- The tray tooltip describes what Discord currently displays, including manual
  debug labeling.
- First launch has no blocking privacy wizard. Documentation states that Rich
  Presence can be visible to Discord friends, and Pause stays readily available.

## Threading model

One dedicated background worker serializes Discord connection, update, pause,
clear, reconnect, and shutdown. It returns immutable state through queued Qt
signals; it never edits widgets. Shutdown remains bounded and idempotent.

## Packaging recommendation

Keep the existing Tkinter PyInstaller build unchanged in phase one. For the Qt
application:

1. Start with a PyInstaller `onedir` build to make Qt plugin diagnostics and
   troubleshooting transparent.
2. Add an explicit Qt spec file and verify the Windows platform plugin, locale
   JSON files, tray behavior, and clean-machine startup.
3. Publish the complete `onedir` directory as a Windows x64 portable ZIP.
4. Do not produce an installer or `onefile` build for the approved portable
   milestone.

## Phases and acceptance criteria

### Phase 1 — audit and static prototype

- Existing 40 tests remain green.
- Default `python -m heart_rate_presence` still starts the legacy UI.
- The Qt prototype launches independently and performs no Discord RPC.
- It displays BPM, Discord status, source status, start/stop, and settings.
- Runtime Chinese/English switching and theme switching update the open window.
- High-DPI policy and a functional tray menu are present.

### Phase 2 — controller integration

- A production presenter implements the UI-facing controller protocol.
- A minimal `SourceCoordinator` implements manual-only routing.
- No blocking RPC call runs on the Qt GUI thread.
- Pause/resume, reconnect, update, clear, and shutdown use existing services
  through one serialized worker.
- Manual input uses the modal debug dialog and validated `0–300 BPM` range.
- The core range change is narrow and receives updated boundary tests.
- `pytest-qt` covers view-state rendering and user-intent routing.
- Discord-offline and Mock-mode acceptance tests pass.

### Phase 3 — settings and runtime behavior

- [Form slice completed] `QStackedWidget` replaces the settings message box with
  an in-window `SettingsPage`, immutable `SettingsState`, narrow
  `SettingsController`, category navigation, footer intent forwarding, and
  draft controls for Provider, Mock, GUI language, Discord language, and theme.
- [Form slice completed] Language and theme preview immediately; Cancel
  restores the base configuration, Back protects a dirty draft, and Apply
  runs on the background command worker.
- [Core transaction completed] Settings edit existing configuration without
  duplicating validation and transactionally hot-switch Provider, Mock, UI
  language, Discord language, and theme. Failure restores the prior runtime
  and configuration while preserving Pause before Provider startup.
- [Completed] OSC listen/relay controls use port-specific prebinding: an
  occupied candidate listen port fails before the old listener is released.
- Language changes update both UI and the next rate-limited Discord output.
- System/light/dark/high-contrast modes and tray lifecycle pass manual tests.
- Provider selection remains behind the provider interface.
- Portable `data` and `logs` paths, bounded rotation, saved-device selection,
  and legacy `%APPDATA%` migration pass automated and packaged tests.

### Phase 4 — packaging and cutover

The first independently named PyInstaller `onedir` test package has been built
and passed launch plus real BLE-to-Discord smoke acceptance. It intentionally
coexists with the legacy Tkinter one-file executable. Cutover remains pending
until the packaged controls checklist and physical disconnect/stale behavior
are manually confirmed.

- A clean Windows machine can run the packaged Qt application.
- High-DPI, tray, localization resources, logs, and Discord IPC are verified.
- The Qt entry point becomes default only after parity acceptance.
- Legacy Tkinter code is removed in a later, separately reviewed change.

The active contract for phases 3 and 4 is
[`CONFIGURABLE_PORTABLE_MVP.md`](CONFIGURABLE_PORTABLE_MVP.md). Automatic
updating is documented there but paused until this cutover is complete.
