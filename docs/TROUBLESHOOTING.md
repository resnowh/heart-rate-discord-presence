# Troubleshooting

## The application starts in Mock mode

This is expected when `mock_mode` is true or `discord_client_id` is empty.
Edit `data\config.json` beside the application and restart.

## Configuration is damaged

The application logs a warning and uses:

```json
{
  "discord_client_id": "",
  "mock_mode": true,
  "minimum_bpm": 0,
  "maximum_bpm": 300,
  "clear_presence_on_exit": true
}
```

Repair the JSON or replace it with `config.example.json`. The application does
not overwrite the damaged file automatically.

## Discord is not connected

1. Confirm the Discord desktop client is running; browser Discord is not
   sufficient.
2. Confirm the Application ID is valid and `mock_mode` is false.
3. Click Reconnect.
4. Inspect:
   `logs\heart-rate-presence.log` beside the application.
5. Restart Discord, then retry.

During development in the restricted Codex execution context, the installed
`pypresence 4.6.2` reached Windows pipe connection code but returned:

```text
PermissionError: [WinError 5] Access is denied
```

The service caught it and stayed disconnected. This evidence does not
distinguish Discord availability from sandbox IPC restrictions; repeat the
manual checklist from a normal interactive Windows session with a valid Client
ID before treating it as a library defect.

## `pypresence` cannot be imported

Mock mode still works because the real adapter import is lazy. Reinstall the
runtime dependency:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Do not implement raw Discord IPC as a quick workaround. If `pypresence`
remains incompatible:

1. save the full exception and Python/Discord versions;
2. keep the `DiscordPresenceClient` protocol unchanged;
3. continue using Mock mode;
4. evaluate another maintained local Rich Presence library behind a new
   adapter;
5. rerun adapter contract tests and the real checklist.

## Discord connects but activity is not visible

- Confirm the Application exists and the ID matches it.
- Application display name comes from the Developer Portal.
- Check Discord activity-visibility settings.
- No Rich Presence image asset is required.
- Another program using the same Application may replace the activity.

## Invalid BPM

The value must be a whole number in the configured inclusive range. The
default is 0–300. Empty values, text, decimals, and booleans are rejected
before the adapter is called.

## Logs are unavailable

The application keeps console logging where a console exists and records a
warning if it cannot create the log directory. Check that the complete
extracted application directory is writable. The packaged `--windowed` build
has no console, so fixing the `logs` directory is important for diagnosis.

## Build warnings

The 2026-08-01 PyInstaller build warned about detecting a Miniconda-based venv
and listed platform-conditional POSIX modules such as `pwd`, `grp`, `fcntl`,
and `termios`. The packaged GUI nevertheless launched and completed update,
clear, and shutdown in Mock mode.

The EXE is unsigned. Windows may show an unknown-publisher warning. Do not
disable SmartScreen globally; sign the release with the project owner's code
signing certificate instead.
