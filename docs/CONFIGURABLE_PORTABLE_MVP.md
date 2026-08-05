# Configurable Portable MVP

## Status

This document is the approved implementation contract for the next application
milestone. It describes planned behavior that is not yet fully implemented.
The existing tested Provider, Discord, OSC, configuration, localization, and
service core must be preserved.

The active implementation priority is the application itself:

1. complete the PySide6 settings center;
2. support transactional runtime reconfiguration;
3. move configuration and logs into the portable application directory;
4. make PySide6 the default packaged UI after parity acceptance;
5. publish a portable Windows ZIP.

Automatic updating has been investigated and specified below, but its
implementation is explicitly paused until the program body is complete.

## Scope boundary

Included in the configurable portable MVP:

- PySide6 settings as an in-window page;
- explicit BLE or VRCUtil/HeartRate2OSC source selection;
- saved BLE device selection and manual scanning;
- hot switching for source, Mock mode, OSC ports, language, and theme;
- an official bundled Discord Application ID with developer-only override;
- portable configuration and bounded logs;
- configuration backup, validation, and legacy-data migration;
- tray close behavior and the existing manual-debug workflow;
- a reproducible portable `onedir` ZIP build.

Still deferred:

- history and statistics;
- heart-rate alert evaluation and final warning copy;
- additional device families and simultaneous devices;
- configurable Discord publishing frequency;
- autostart;
- emergency controls inside the manual-debug window;
- installer and automatic-update implementation.

## Settings center

Settings replace the main content area rather than opening a separate window.
While Settings is visible, the main heart-rate page is not visible.

The page uses category navigation on the left, controls on the right, and
actions at the bottom:

```text
[Back]                         [Restore Defaults] [Cancel] [Apply]
```

Behavior:

- `Apply` validates, saves, and hot-applies the pending changes while remaining
  on the Settings page.
- `Cancel` discards pending changes, restores any language/theme preview, and
  returns to the main page.
- `Back` returns immediately when nothing changed.
- With unsaved changes, `Back` offers `Discard`, `Continue editing`, or
  `Apply and return`.
- `Restore Defaults` affects only the current category, requires secondary
  confirmation, changes only the form, and still requires `Apply`.
- Success uses a short in-page banner.
- Failure keeps Settings open and focuses the invalid or failed control.

### Language and theme

GUI language choices:

- follow the system;
- Simplified Chinese (`zh-CN`);
- English (`en`);
- Japanese (`ja`).

Discord output language choices:

- follow the GUI;
- Simplified Chinese;
- English;
- Japanese.

GUI language and theme preview immediately. Cancel restores the previous
values. Discord output language is committed by Apply and changes on the next
allowed Discord update; it never bypasses rate limiting. Missing translations
fall back to English.

Theme choices are System, Light, and Dark. Active Windows high-contrast mode
always overrides the custom theme.

### Window and tray behavior

The Behavior category lets the user choose whether the main-window close button
minimizes to the tray or exits. Minimize to tray is the default.

When close would minimize, the explanation is:

```text
The app is still running and continues monitoring in the system tray.
[ ] Do not show again
[Exit] [Minimize to tray]
```

The default action is `Minimize to tray`. If the checkbox is not selected, the
explanation appears again on a later close. Settings provides a way to restore
the explanation after it has been suppressed.

Tray `Exit` immediately performs bounded safe cleanup and exits without another
confirmation. Autostart is not part of this milestone.

### Developer mode and Discord identity

Developer mode is enabled only for the current run with:

```powershell
HeartRateDiscordPresence.exe --developer-mode
```

Ordinary users do not see or edit a Client ID. Release builds contain the
project's public official Discord Application ID.

Developer mode shows an orange badge and a Developer category:

```text
Official Client ID: [read-only]
Current Client ID:  [read-only]

Modify Client ID:   [input] [Confirm]
[Restore official Client ID]
```

Developer overrides are session-only and are never saved. Confirm validates
and hot-switches Discord; failure retains the previous working ID. Restoring
the official ID switches immediately. Logs record developer-mode entry and ID
switch events without recording the full ID. Discord user tokens remain
forbidden.

A source checkout may have an empty official ID and must fall back to Mock
Mode. A formal release build must fail when the official ID is empty.

## Transactional runtime changes

Implementation status: Provider, Mock mode, GUI language, Discord language,
theme, OSC listen/relay ports, and relay enablement now use the shared runtime
transaction. A changed listen port is bound before the old listener is
released.

### Data source

The normal source is chosen explicitly:

- standard BLE;
- VRCUtil/HeartRate2OSC.

There is no automatic fallback or switching between these sources. Manual
debug remains a temporary main-page tool and is not a normal source option.

On source Apply:

1. temporarily suspend Discord publishing unless the user already paused it;
2. stop and release the old Provider;
3. initialize the selected Provider;
4. save the new selection;
5. resume only after the first new valid reading.

Initialization, resource-release, invalid-configuration, or internal switch
errors roll back to the old Provider and configuration. A successfully
initialized but offline Provider is not a switch failure: it remains selected
and follows its normal bounded connection/scan behavior.

The user's Pause state survives all runtime switching. Pause is session-only
and is not persisted across application restarts.

### BLE selection and scanning

With no saved device, the first BLE use starts one discovery flow, displays
compatible devices, and requires the user to choose and save one.

The saved value is a privacy-safe identity. On later starts, only the saved
device is eligible for automatic reconnection. A same-model device is never
substituted automatically.

Settings also provide a manual scan button:

- one click starts exactly one scan lasting at most 8 seconds;
- the button becomes `Stop Scan`;
- results update the device list only;
- scanning never changes or disconnects the current device;
- a new device takes effect only after selection and Apply.

When the saved device is absent, the normal Provider performs at most three
bounded scans and then displays that no available device was found.

### Mock mode

Enabling Mock Mode disconnects real Discord while the Provider continues
collecting. The UI displays the Presence that would have been sent.

Disabling Mock Mode reconnects real Discord. Success sends only the newest
valid reading and never replays a backlog. Failure keeps Mock Mode active and
shows the reason.

### OSC ports

An OSC listener-port change is transactional:

1. attempt to bind the new loopback port without closing the old listener;
2. if binding fails, retain the old listener and configuration;
3. after binding succeeds, close the old listener and commit the new port;
4. clear old real-time Discord heart rate while waiting;
5. resume after the first valid packet on the new port.

The application never edits VRCUtil automatically. After a successful port
change, it tells the user which VRCUtil Send port to configure.

## Portable storage

The public ZIP uses:

```text
HeartRateDiscordPresence\
├─ HeartRateDiscordPresence.exe
├─ _internal\
├─ data\                         # created on first run
│  ├─ config.json
│  └─ config.json.bak
└─ logs\                         # created on first run
```

The application does not use `%APPDATA%` or `%LOCALAPPDATA%` after the portable
storage milestone is implemented.

The program directory must be writable. If it is not writable, startup stops
with a localized explanation telling the user to move the extracted directory
to a writable location. The application does not request elevation and does
not silently fall back to a system data directory.

Configuration writes are transactional:

1. validate the complete configuration;
2. write a temporary file;
3. reread and validate the temporary file;
4. copy the current valid file to `config.json.bak`;
5. atomically replace `config.json`;
6. apply the runtime transaction;
7. restore the prior file/runtime state if Apply fails.

Only `config.json` and the latest `config.json.bak` persist.

Logs use rotating files:

- 2 MB per file;
- five historical files plus the active file;
- approximately 12 MB maximum total;
- the oldest log is removed automatically.

### Existing `%APPDATA%` migration

On first portable start, detection of
`%APPDATA%\HeartRateDiscordPresence` presents:

```text
Found old configuration and logs
[Migrate old data] [Use fresh configuration]
```

`Migrate old data` copies, validates, and activates the old data. Only after
successful validation is the old directory moved to the Windows Recycle Bin.

`Use fresh configuration` creates safe defaults and moves the old directory to
the Recycle Bin.

There is no permanent “keep the old directory” option. Any copy, validation,
configuration, or Recycle Bin failure leaves the old directory intact and
reports the failure.

## Packaging

The public artifact is a portable Windows x64 ZIP containing the complete
PyInstaller `onedir` application. It is intended for a fresh extraction.

There is no installer, registry modification, administrator requirement,
single-file executable, or uninstall entry. Uninstalling means exiting the
application and deleting its directory.

The first release for this milestone is planned as `0.2.0` directly, without a
Beta version. Lack of Authenticode signing does not block `0.2.0`; documentation
must warn that Windows can show an unknown-publisher prompt and direct users to
the official GitHub release.

## Paused automatic-update design

Automatic updating is a high-priority follow-up, not part of the active program
body implementation.

The approved design is:

- the production source is fixed to the official
  `resnowh/heart-rate-discord-presence` GitHub Releases feed;
- ordinary users cannot change the update source;
- developer mode may temporarily select a test source through a launch
  argument, but the value is not saved;
- ordinary users receive stable releases only;
- developer mode may opt into prereleases;
- startup checks once after a 10-second delay and then every 24 hours;
- Settings provides `Check now`;
- automatic check failures are logged quietly, while manual failures are shown;
- updates can be postponed or skipped per version and are never forced;
- the main page uses a dismissible banner, Settings contains an About and
  Updates category, and the tray may show a menu state without a Windows
  notification;
- downloading and verification do not stop acquisition or Discord output;
- installation requires an explicit restart confirmation;
- choosing `Later` never installs automatically on exit;
- a verified staged package may remain under `.update` until confirmed;
- a repository-built `HeartRateDiscordPresenceUpdater.exe` performs local
  replacement, rollback, and restart but never downloads files;
- the updater replaces only the executable and `_internal`;
- `data` and `logs` are never replacement targets;
- one temporary program backup is retained during update and removed after a
  successful health check;
- the new version has 30 seconds to load Qt/localization, read configuration,
  and signal startup success;
- Discord, BLE, VRCUtil, and VRChat availability are excluded from the health
  check;
- configuration migration occurs only after startup health succeeds and is
  performed by the main application, not the updater;
- the signed release manifest is verified before the ZIP SHA-256;
- verification failure keeps the old version running;
- Authenticode signing remains a later high-priority improvement.

The signing-private-key custody decision remains unresolved because automatic
update work was paused before that question was approved. No signing key,
update dependency, updater executable, or update UI should be implemented until
the user resumes this design review.

## Acceptance gates

The configurable portable MVP is complete only when:

- all existing tests remain green;
- Settings never embeds Provider, Discord, or OSC business logic;
- every hot switch is tested for success, rollback, and Pause preservation;
- device selection persists without exposing private identifiers;
- the portable directory is the only new configuration/log location;
- old `%APPDATA%` data migrates safely and leaves no unmanaged directory;
- an unwritable program directory fails clearly;
- log and configuration bounds are verified;
- the packaged PySide6 application passes clean-machine launch, high-DPI,
  localization, tray, BLE, OSC coexistence, Mock, and Discord acceptance;
- all three user README languages describe the delivered behavior accurately.
