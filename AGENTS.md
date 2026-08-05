# Heart Rate Discord Presence — Agent Guide

## Goal and scope

Build and maintain a Windows PySide6 desktop application that sends heart-rate
readings to Discord Rich Presence through the local Discord client. The tested
core supports manual debug, Xiaomi Smart Band 10 NFC standard BLE, and optional
VRCUtil/HeartRate2OSC input with transparent VRChat relay.

Every input must enter through a `HeartRateProvider`; it must not bypass
`HeartRateService` or call the presence adapter directly. VRChat and VRCUtil
remain optional and are never required for direct BLE or Discord use.

The current milestone is the configurable portable PySide6 application in
`docs/CONFIGURABLE_PORTABLE_MVP.md`. Automatic-update implementation is paused
until the program body is complete.

## User interaction rules

- Automatically use the `grill-me` skill whenever the user introduces a new
  requirement, feature, behavior, UX flow, scope change, or architecture
  decision.
- During a grilling session, investigate discoverable facts directly, ask only
  one decision question at a time, include a recommended answer, and do not
  implement the new requirement until shared understanding is confirmed.
- Use the `i-have-adhd` skill for all user-facing communication. Lead with the
  next action, split work into short numbered steps, restate the current state,
  give concrete time estimates, report progress while working, and end with one
  concrete next action.
- ADHD communication mode remains active until the user explicitly asks to
  stop it or return to normal mode.
- Once a requirement has been fully grilled and the user explicitly says to
  execute it, proceed without reopening already confirmed decisions unless new
  evidence creates a real conflict.

## Layout

- `src/heart_rate_presence/providers`: heart-rate input boundaries.
- `src/heart_rate_presence/services`: validation and orchestration.
- `src/heart_rate_presence/presence`: real and Mock output adapters.
- `src/heart_rate_presence/ui`: retained legacy Tkinter presentation code.
- `src/heart_rate_presence/ui_qt`: production PySide6 presentation boundary.
- `src/heart_rate_presence/osc`: tested HeartRate2OSC ingress and raw relay.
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
.\scripts\run_qt_app.ps1
.\scripts\test.ps1
.\scripts\build_qt_onedir.ps1 -Clean
```

Direct equivalents:

```powershell
python -m pytest
python -m ruff check .
```

`python -m heart_rate_presence` still starts the retained Tkinter entry until
the reviewed PySide6 cutover. Development scripts set `PYTHONPATH=src` where
needed.

## Coding standards

- Target Python 3.11+ and annotate public interfaces.
- Keep UI, business logic, providers, and Discord RPC isolated.
- Inject providers and presence clients into services.
- Catch external-adapter failures at service or controller boundaries and log
  them with component loggers.
- Never perform blocking Discord IPC, BLE, or OSC work on either GUI thread.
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
- Implementing the paused automatic updater before the signing-key decision is
  resumed.

## Definition of done

A change is complete only when the relevant automated tests pass, Mock mode
still starts without Discord or `pypresence`, errors do not crash the GUI,
documentation matches behavior in every supported user-facing language, and
the Windows build command is reproducible.

The detailed language policy is in `docs/DOCUMENTATION_POLICY.md`.
