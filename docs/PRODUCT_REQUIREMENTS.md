# Product Requirements

## Product statement

Heart Rate Discord Presence is a Windows desktop application that publishes
heart-rate readings through the local Discord desktop client's Rich Presence.
Input acquisition and output delivery are independent modules so future
versions can support multiple device families and multiple outputs without
depending on VRChat or VRCUtil.

## Released v0.1

v0.1 provides:

- manual integer BPM input;
- explicit update and clear actions;
- Discord Rich Presence through the local Discord desktop client;
- Real and Mock modes;
- input validation, safe error handling, configuration, logs, and packaging.

The released v0.1 accepted 30–240 BPM. The current phase-two core baseline uses
0–300 BPM. Invalid manual input is never
sent to Discord.

## Current development scope

The current development version includes the architectural refactor, the first
verified physical-device provider, and the optional VRCUtil compatibility
runtime:

1. shared `HeartRateReading`, Provider, Output, and `SourceCoordinator`
   contracts;
2. adapted manual and Discord implementations;
3. Simplified Chinese, English, and Japanese localization foundations;
4. `StandardBleHeartRateProvider` and Bleak transport;
5. verified Xiaomi Smart Band 10 NFC `0x180D / 0x2A37` acquisition;
6. automatic Provider-to-Service-to-Discord routing, disconnect handling,
   bounded reconnect, Pause/Resume, and stale-reading invalidation;
7. VRCUtil/HeartRate2OSC input with a byte-preserving VRChat OSC relay.

The direct BLE-to-Discord and VRCUtil-to-application-to-Discord/VRChat paths
have both passed live acceptance. The PySide6 settings page, persistent device
selection and portable-storage core are implemented; packaged migration
acceptance and public release packaging remain incomplete.

History storage, alert evaluation, arbitrary third-party plugins, and general
multi-output remain outside the current milestone.

## Input-source requirements

### Shared behavior

- Each source produces the same `HeartRateReading` model.
- Each reading identifies its source and capture time.
- Device-specific protocols remain inside their provider.
- Provider failures do not terminate the application or outputs.
- Manual input remains available as a first-class provider.
- Manual input is never selected automatically after a device disconnects.

### Device selection

Future device-enabled versions will:

1. show discovered devices in the GUI;
2. require the user to select a device and save that selection;
3. automatically choose the likely provider from advertised services and
   device information;
4. allow manual provider selection when automatic identification fails;
5. show a privacy-safe device category or user-defined nickname by default.

Bluetooth addresses, authentication material, and system device identifiers
must never appear in Discord output.

### Connection and scan policy

At startup:

```text
connect to the saved device
    -> if connection fails, scan up to three times
    -> each scan lasts at most 8 seconds
    -> wait 2 seconds between scans
    -> reconnect only when saved-device identity matches
    -> otherwise show "No available device found"
```

Other discovered devices are shown for manual confirmation and are never
automatically substituted for the saved device. The user can cancel scanning.

The same three-attempt policy applies after a runtime disconnect. No automatic
switch to a fallback provider or different device is allowed.

### Reconnection

- A disconnect immediately makes the current real-time reading unavailable.
- Reconnection attempts target only the selected saved device.
- Discord output resumes only after a new valid reading is received.
- The pre-disconnect BPM is never reused as a new reading.

## Discord output requirements

### Normal operation

- After the selected input connects and produces a valid reading, output starts
  automatically.
- Real devices show a privacy-safe source category or user nickname by default.
- Manual input is explicitly labeled as manual input.
- The user can choose whether source information is displayed.
- Exact device identifiers are never published.

### Pause

The main GUI provides a visible Pause Discord Output action.

- Pausing immediately clears this application's Rich Presence.
- Resuming publishes the latest currently valid reading.
- Pause state applies only to the current application run.
- Restarting the application restores automatic output behavior.

### Rate limiting

Providers may receive every available reading, while Discord publishing is
rate-limited independently. Unchanged BPM values are not repeatedly sent.

The publishing interval will become user-configurable in a later version.
Changing Discord output language does not bypass the current rate limit, but
it schedules one refresh at the next allowed update even if BPM is unchanged.

### Stale and disconnected states

- Ten seconds without a new reading marks the data as stale.
- Stale data stops real-time BPM publishing.
- A confirmed device disconnect removes the last BPM from Presence.
- While disconnected, Presence shows a localized device-disconnected /
  waiting-for-reconnection state.
- If optional history is enabled in a future version, disconnected Presence
  may show user-approved historical statistics.

## Localization requirements

Initial languages:

- Simplified Chinese (`zh-CN`);
- English (`en`);
- Japanese (`ja`).

Behavior:

- First launch follows the Windows display language when supported.
- The user can select and save the GUI language.
- Discord output follows the GUI language by default.
- Discord output language can be selected independently.
- GUI text changes immediately.
- Discord language changes on the next allowed output update.
- Missing translations fall back to English and are logged.
- Translation resources are separate from business logic.

Future custom Discord templates are planned but require another product review
before implementation.

## Future multi-output requirements

The architecture allows the same validated reading to be published to multiple
outputs, such as Discord, OSC, structured logs, or a local WebSocket.

This fan-out is deferred. When implemented:

- each output is independently enabled and stopped;
- one output failure does not block another output;
- outputs do not know how the reading was acquired;
- Discord remains usable without VRChat or VRCUtil.

## Future history requirements

History storage is not implemented in the next version.

When implemented:

- it is disabled by default;
- the user explicitly enables it;
- retention and deletion behavior must be documented;
- the user chooses whether statistics may appear in Discord;
- the application does not require a cloud account.

## Future heart-rate alert requirements

Alerting is not implemented in the next version.

Confirmed direction:

- distinguish malformed device data from a valid but threshold-crossing BPM;
- never publish malformed data as a real heart rate;
- make alerts independently configurable and disabled by default;
- use adjustable lower and upper thresholds;
- provide a Restore Defaults action with secondary confirmation;
- require a sustained threshold crossing before activating;
- require a sustained return to range before clearing.

Provisional defaults:

```text
lower threshold: 45 BPM
upper threshold: 160 BPM
activation duration: 30 seconds
recovery duration: 30 seconds
```

These are product notification settings, not medical diagnosis criteria.
Alert wording and Discord presentation remain TODO and require another review.

## Configuration migration

The portable-storage core stores its configuration under
`data\config.json` beside the packaged application. Existing
`%APPDATA%\HeartRateDiscordPresence` data remains import-compatible.

- On first portable start, the user chooses `Migrate old data` or
  `Use fresh configuration`.
- A successful migration validates the copied data before activating it.
- After either successful choice, the old directory is moved to the Windows
  Recycle Bin so no unmanaged legacy directory remains.
- Any failure leaves the old directory intact.
- Existing recognized settings are preserved; ordinary-user Client ID
  overrides are replaced by the release's official ID.
- Missing new fields use safe defaults.
- A migration that writes a changed configuration creates `config.json.bak`
  first.
- New JSON is written and validated before replacing the live file.
- Migration failure leaves the original configuration usable.
- Secrets, device authentication material, and Discord user tokens are not
  logged or committed.

## Security and privacy

- Discord user tokens and user-login automation are forbidden.
- Only Discord Rich Presence through the local client is used.
- Third-party executable Provider plugins are not loaded in the initial
  architecture.
- New device support is shipped as reviewed built-in providers.
- Nearby devices are not selected without user confirmation.
- VRChat and VRCUtil remain optional and are never required for Discord.

## Deferred features

The following are documented but must not appear as non-functional GUI
controls:

- device-specific authentication;
- automatic provider identification;
- OSC, log, and WebSocket outputs;
- history and statistics;
- heart-rate alerts;
- custom Discord text templates;
- arbitrary third-party Provider plugins.

Controls are added only when the corresponding feature works and has tests.

## Confirmed PySide6 phase-two requirements

The next UI remains a single Python process and retains the existing provider,
Discord, configuration, localization, model, and service structure. Tkinter
remains available until a separately reviewed Qt cutover.

### Main window and lifecycle

- Separately show monitored heart rate, Discord output, and provider state.
- Provide Pause/Resume, Settings, and Manual mode in the data-source row.
- Start at a session-only `80 BPM` and publish after Discord connects.
- Pause clears Presence but keeps RPC ready; reconnect preserves the pause.
- Closing minimizes to tray. Tray Exit cleans up and exits without confirmation.
- Support runtime Chinese/English, system/light/dark/high-contrast themes, high
  DPI, keyboard focus, and accessible names.

### Manual debugging

- Manual mode opens one modal dialog and temporarily controls Discord output.
- Use a synchronized slider and field with a hard `0–300 BPM` range.
- Apply or Enter publishes; dragging alone does not.
- `0 BPM` is valid and does not imply disconnect, pause, or missing data.
- Exact abnormal-reading warning text remains TODO.
- Out-of-range input is rejected without changing the last Presence.
- Closing restores the provider/output state saved on entry.
- Manual readings are excluded from history and statistics.

### Settings and Discord identity

- Release builds include the project's public Discord Application ID.
- Ordinary users cannot edit the Client ID.
- `--developer-mode` enables a session-only Developer category with read-only
  official/current IDs, temporary numeric override, and Restore Official ID.
- Settings are an in-window page with Apply/Cancel/Back and reversible
  language/theme previews.
- Data source, Mock mode, and OSC ports hot-switch transactionally.
- A failed switch retains or restores the last working runtime and
  configuration.
- A user Pause remains active across every settings transaction.
- Reconnect backoff is 2, 5, 10, 30, and 60 seconds, then once per minute.
- A confirmed invalid Client ID stops retries and directs the user to settings.

### Portable storage and distribution

- The public application is a Windows x64 PyInstaller `onedir` ZIP.
- ZIPs are for fresh extraction; there is no installer or single-file build.
- Configuration is stored in `data`; logs are stored in `logs`.
- The application never falls back to `%APPDATA%` or `%LOCALAPPDATA%` after the
  portable migration is delivered.
- An unwritable program directory causes a clear startup failure without
  requesting administrator privileges.
- Logs rotate at 2 MB with five historical files.
- The first planned public portable version is `0.2.0`.
- Automatic-update implementation is paused until the program body is
  complete. Its approved future contract is documented in
  `CONFIGURABLE_PORTABLE_MVP.md`.

These requirements exclude history implementation, alert evaluation,
additional device families, automatic-update implementation, and emergency
controls inside the manual dialog.
