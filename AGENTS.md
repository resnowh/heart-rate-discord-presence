# Heart Rate Discord Presence — Agent Guide

## Goal and scope

Build and maintain a small Windows desktop application that sends manually
entered BPM values to Discord Rich Presence through the local Discord client.
v0.1 must work fully in Mock mode and must not depend on VRChat, VRCUtil, OSC,
or heart-rate hardware.

Future VRCUtil/OSC work must enter through a new `HeartRateProvider`; it must
not bypass `HeartRateService` or call the presence adapter directly.

## Layout

- `src/heart_rate_presence/providers`: heart-rate input boundaries.
- `src/heart_rate_presence/services`: validation and orchestration.
- `src/heart_rate_presence/presence`: real and Mock output adapters.
- `src/heart_rate_presence/ui`: Tkinter-only presentation code.
- `tests`: Discord-independent automated tests.
- `docs`: requirements, architecture, plans, test instructions, and future
  integration design.
- `scripts`: PowerShell entry points for development, tests, and builds.
- `README.md`, `README.zh-CN.md`, and `README.ja.md`: synchronized
  user-facing documentation for every currently supported application
  language.

## Commands

From the project root:

```powershell
python -m pip install -r requirements-dev.txt
.\scripts\run_dev.ps1
.\scripts\test.ps1
.\scripts\build_windows.ps1
```

Direct equivalents:

```powershell
python -m heart_rate_presence
python -m pytest
python -m ruff check .
python -m PyInstaller --noconfirm --clean --onefile --windowed `
  --name HeartRateDiscordPresence --paths src `
  src/heart_rate_presence/__main__.py
```

Development commands set `PYTHONPATH=src` where needed.

## Coding standards

- Target Python 3.11+ and annotate public interfaces.
- Keep UI, business logic, providers, and Discord RPC isolated.
- Inject providers and presence clients into services.
- Catch external-adapter failures at service or controller boundaries and log
  them with component loggers.
- Never perform blocking Discord IPC on Tkinter's main thread.
- Use safe defaults for missing or damaged configuration.
- Add or update tests for behavior changes.
- Keep all localized README files synchronized for user-visible changes.
- Treat English `README.md` as canonical while using natural translations.
- When adding an application language, add its complete README translation and
  update every README language switcher in the same change.

## Prohibited

- Discord user tokens, self-bots, user-login automation, or modifying Discord's
  manual custom status.
- VRChat process detection or a runtime VRChat dependency.
- Implementing Discord IPC from scratch while an adapter library is viable.
- Adding OSC dependencies before the OSC protocol is verified.
- Logging credentials or configuration values that may become sensitive.
- Combining the entire application in one Python file.
- Claiming completion without running tests.

## Definition of done

A change is complete only when the relevant automated tests pass, Mock mode
still starts without Discord or `pypresence`, errors do not crash the GUI,
documentation matches behavior in every supported user-facing language, and
the Windows build command is reproducible.

The detailed language policy is in `docs/DOCUMENTATION_POLICY.md`.
