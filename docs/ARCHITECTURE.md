# Architecture

## Overview

The project uses a ports-and-adapters shape so input acquisition, validation,
Discord IPC, and Tkinter can change independently.

```text
Tkinter MainWindow
    │ explicit Update / Clear
    ▼
HeartRateService
    ├── MutableHeartRateProvider
    │       └── ManualHeartRateProvider (v0.1)
    └── DiscordPresenceClient
            ├── MockDiscordPresenceClient
            └── DiscordRpcPresenceClient
                    └── pypresence → local Discord desktop IPC
```

## Components

### Provider

`HeartRateProvider.get_latest()` is the stable read boundary. The v0.1 manual
provider also implements `set_latest()` so the service can store a validated
user value. Future OSC/VRCUtil providers must implement this boundary instead
of calling Discord directly.

### Service

`HeartRateService` owns:

- BPM parsing and inclusive range validation.
- The latest accepted reading.
- Presence connect/update/clear/close orchestration.
- Connection state.
- External-adapter exception isolation.

The service contains no Tkinter widgets and no `pypresence` import. A reentrant
lock protects state because GUI controller operations run on a background
worker.

Future timeout, smoothing, and scheduled-update policies belong here or in
small collaborating policy objects, not in the UI or provider.

### Presence adapter

The `DiscordPresenceClient` protocol exposes:

```python
connect()
update_heart_rate(bpm)
clear()
close()
```

`DiscordRpcPresenceClient` translates that protocol to `pypresence`. Its import
is lazy, so Mock mode works if the library is absent. No image fields are sent.
`MockDiscordPresenceClient` records updates and is the automatic fallback when
the Client ID is missing.

### GUI

`MainWindow` owns presentation and user events only. A single-worker
`ThreadPoolExecutor` serializes connect/update/clear/close calls. Tkinter polls
the `Future` with `after`; only that main-thread poll updates widgets.

The single worker prevents overlapping RPC operations. Shutdown waits
asynchronously for an active operation, then performs idempotent service
cleanup.

### Configuration and logs

Configuration is loaded from:

```text
%APPDATA%\HeartRateDiscordPresence\config.json
```

Missing, partial, or invalid configuration produces safe defaults. The example
is in the repository, while local `config.json` is ignored.

Rotating logs use:

```text
%APPDATA%\HeartRateDiscordPresence\logs\heart-rate-presence.log
```

Each line contains timestamp, level, component logger, and event. Exceptions
include tracebacks. No Token exists to log.

## Composition

`app.py` is the composition root:

1. configure logging;
2. load config;
3. select Real or effective Mock adapter;
4. construct provider and service;
5. construct the Tk root and window.

No dependency container or framework is needed for this project size.

## Directory adjustment

The requested example showed a `heart-rate-discord-presence` parent folder.
The supplied workspace was already a dedicated, empty directory, so project
files are placed directly in that root. The internal `src`, `tests`, `docs`,
and `scripts` separation is unchanged. This avoids redundant nesting.

## Extension rule

An OSC implementation may add `providers/osc.py`, configuration fields, and
service polling. It must not add OSC knowledge to `MainWindow` or
`DiscordRpcPresenceClient`.
