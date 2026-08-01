# Product Requirements — v0.1

## Product statement

Heart Rate Discord Presence lets a Windows user manually publish a current
heart rate through Discord Rich Presence without running VRChat, VRCUtil, or
heart-rate hardware.

## User scenario

1. The user launches the application.
2. The application connects to the local Discord desktop client, or clearly
   enters Mock/disconnected state.
3. The user enters a whole-number BPM.
4. The user clicks Update or presses Enter.
5. The application validates the value and publishes:
   `details="❤️ <BPM> BPM"` and
   `state="Manual heart-rate input"`.
6. The user can clear this application's Rich Presence.

## Functional scope

- Manual provider only.
- Configurable inclusive BPM range, default 30–240.
- Explicit update and clear actions.
- Connection, operation, validation, and current-display feedback.
- Real and Mock adapters.
- Safe application shutdown and optional clear-on-exit.
- Per-user JSON configuration and rotating logs.

## Validation requirements

- Accept 30, 78, and 240 with default configuration.
- Reject 29, 241, empty input, text, decimal strings, and non-integer values.
- Never call the presence adapter for invalid input.
- Only update the current-display label after a successful adapter update.

## Reliability requirements

- Discord IPC must not run on Tkinter's main thread.
- Discord being unavailable must not crash the process.
- All Tkinter changes must occur on Tkinter's main thread.
- Missing/damaged configuration must use safe defaults.
- Mock mode must run without importing or connecting to Discord IPC.
- Shutdown cleanup failures must be logged, not allowed to trap the window
  indefinitely.

## Security and privacy

- No Discord user Token is accepted, stored, or logged.
- No user-login automation or self-bot behavior.
- No change to Discord's manual custom status.
- No network account, telemetry, database, or sensitive credential storage.
- Client ID remains configuration, separate from source.

## Non-goals

- VRChat process detection.
- OSC, VRCUtil, or HeartRate2OSC runtime support.
- Heart-rate hardware support.
- History/charting, tray UI, autostart, accounts, or database.
- A custom Discord IPC protocol implementation.

## Acceptance criteria

- Source and packaged EXE start in Mock mode.
- 78 BPM can be updated and cleared from the GUI.
- Invalid values show a clear error and are not sent.
- A failed RPC connection leaves the service disconnected without crashing.
- Automated tests pass without Discord.
- Logging, configuration, documentation, and build flow are reproducible.
