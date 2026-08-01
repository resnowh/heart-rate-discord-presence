# Test Plan

## Automated tests

Automated tests use injected Mock/fake adapters and never require Discord.

Run:

```powershell
.\scripts\test.ps1
```

Coverage includes:

- Valid default-range boundaries: 30, 78, 240.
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

For each of `29`, `241`, empty, `abc`, and `78.5`:

1. attempt Update;
2. confirm a clear validation message appears;
3. confirm the current-display label does not change;
4. confirm no Mock update log or real Discord change occurs.
