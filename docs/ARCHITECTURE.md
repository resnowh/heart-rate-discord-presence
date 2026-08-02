# Architecture

## Architectural decision

Heart-rate acquisition and heart-rate consumption are independent plugin
boundaries. The core service knows neither device brands nor output
technologies.

```text
Input providers                    Core                     Outputs

ManualHeartRateProvider   ─┐
StandardBleProvider        │
XiaomiBandProvider         ├──> HeartRateReading ──> HeartRateService ─┬──> DiscordPresenceOutput
PulsoidProvider            │                                           ├──> OscOutput
HypeRateProvider          ─┘                                           ├──> LogOutput
                                                                       └──> WebSocketOutput
```

This is the target architecture for versions after v0.1. The current manual
provider and Discord adapter are the first implementations of these two
boundaries.

## Unified reading model

Every provider emits the same domain model:

```python
@dataclass(frozen=True, slots=True)
class HeartRateReading:
    bpm: int
    source_id: str
    timestamp: datetime
    connected: bool = True
    rr_intervals: tuple[float, ...] = ()
    battery_percent: int | None = None
```

Only `bpm`, `source_id`, and `timestamp` are required. Optional fields allow
capable devices to expose RR intervals and battery level without forcing all
providers to support them.

The domain model must not contain Tkinter widgets, Discord payloads, OSC
addresses, BLE handles, device authentication keys, or library-specific
objects.

## Input provider boundary

Providers acquire readings; they never update Discord, send OSC, or manipulate
the GUI.

The target lifecycle contract is:

```python
class HeartRateProvider(Protocol):
    @property
    def source_id(self) -> str: ...

    def start(self, on_reading: Callable[[HeartRateReading], None]) -> None: ...
    def stop(self) -> None: ...
    def get_status(self) -> ProviderStatus: ...
```

Provider implementations are independently startable and stoppable. A device
disconnect or provider exception must be reported as provider status and must
not terminate the service or other providers.

Providers:

- `ManualHeartRateProvider`: implemented in v0.1.
- `StandardBleHeartRateProvider`: standard BLE Heart Rate Service
  (`0x180D`) and Heart Rate Measurement characteristic (`0x2A37`), implemented
  for the verified Xiaomi Smart Band 10 NFC broadcast path.
- `XiaomiBandHeartRateProvider`: device-specific authentication and
  continuous measurement when standard BLE broadcast is unavailable.
- `OscHeartRateProvider`: optional compatibility input for existing local
  tools, including VRCUtil/HeartRate2OSC.
- `PulsoidHeartRateProvider` and `HypeRateHeartRateProvider`: optional remote
  sources; not required for direct BLE operation.

Adding a provider should normally require a new provider module, configuration
schema, and provider-specific tests, without changing Discord, OSC, or the GUI
business logic.

The standard BLE implementation separates lifecycle/parsing from the hardware
transport:

```text
StandardBleHeartRateProvider
    -> BleHeartRateTransport protocol
        -> BleakHeartRateTransport
        -> MockBleTransport in automated tests
```

`bleak` imports remain inside the production transport path so manual and Mock
modes do not require Bluetooth availability.

### OSC compatibility ingress

The implemented OSC compatibility core separates socket ownership, parsing,
and forwarding:

```text
                    +-> OscHeartRateProvider -> HeartRateService
OscDatagramReceiver |
                    +-> OscPacketRelay ------> configurable UDP destination
```

- `OscDatagramReceiver` owns the single UDP ingress socket and fans raw
  datagrams out to subscribers.
- `OscHeartRateProvider` subscribes to raw datagrams, uses `python-osc` only
  inside its adapter, decodes the configured HeartRate2OSC paths, and emits
  `HeartRateReading`.
- `OscPacketRelay` never parses or reconstructs packets. It forwards the
  original bytes, including unrelated or malformed packets, so other VRCUtil
  modules are not silently removed from the stream.
- Subscriber failures are isolated; one parser or relay failure does not stop
  delivery to other subscribers.

`OscCompatibilityRuntime` now owns the combined lifecycle. It registers the
Provider and optional relay before binding the receiver, avoiding a first-packet
loss window. Shutdown stops the Service/Provider/output before releasing the
receiver, relay subscription, and relay sender. Any startup failure rolls back
the components already started.

The Provider owns only its subscription and therefore cannot stop a receiver
that is still needed by the relay or another OSC Provider. The production Qt
composition root now selects this runtime when explicitly configured.

Configuration defaults keep this path disabled. When enabled, the current
configuration accepts only IPv4 loopback endpoints, defaults ingress to
`127.0.0.1:9011`, and defaults optional relay output to
`127.0.0.1:9000`. Selecting `osc-heart-rate2osc` and enabling compatibility
mode are both required before the factory creates the runtime.

HeartRate2OSC encodes its unsigned-byte BPM into VRChat's normalized float
space. `OscHeartRateProvider` decodes it as:

```text
bpm = round((osc_value + 1) * 127.5)
```

BPM `0` is valid. Provider connection state comes exclusively from the
separate configured OSC boolean path.

## Output boundary

Outputs consume validated readings; they never scan for devices or know how a
reading was acquired.

The target contract is:

```python
class HeartRateOutput(Protocol):
    def start(self) -> None: ...
    def publish(self, reading: HeartRateReading) -> None: ...
    def clear(self) -> None: ...
    def stop(self) -> None: ...
```

Planned outputs:

- `DiscordPresenceOutput`: current Discord Rich Presence behavior.
- `OscOutput`: optional configurable OSC publishing.
- `LogOutput`: optional structured telemetry without a database.
- `WebSocketOutput`: possible local interoperability output.

One output failure must not prevent other enabled outputs from receiving the
same reading. Each output owns its connection, retry, clear, and shutdown
behavior.

### Serialized output execution

`pypresence` owns an asyncio event loop internally and its complete lifecycle
must remain on one thread. BLE callbacks can arrive from a different asyncio
thread, so the real Discord adapter is wrapped by
`SerializedHeartRateOutput`:

```text
BLE callback / service call
    -> synchronous serialized request queue
    -> dedicated output worker thread
    -> Discord adapter start / publish / clear / stop
```

The wrapper preserves the `HeartRateOutput` contract, propagates operation
errors to `HeartRateService`, and makes stop idempotent. This is a core
thread-affinity boundary rather than GUI logic. At the current device rate,
calls are serialized without latest-value coalescing; coalescing remains a
future optimization for the Qt command worker.

## Service responsibilities

`HeartRateService` is the orchestration boundary. It owns:

- BPM parsing and inclusive range validation;
- provider lifecycle and status aggregation;
- latest accepted reading per source;
- active-source selection;
- stale-reading and timeout policy;
- fan-out to enabled outputs;
- isolation of provider and output failures.

The service contains no Tkinter widgets, BLE library imports, Discord RPC
imports, or OSC implementation details.

Smoothing is a policy applied after provider acquisition and before output
fan-out. It must not be hidden inside a device provider.

## Multi-device policy

The architecture supports multiple configured providers, but only one source
is selected at a time. The confirmed policy is:

1. keep the latest valid reading for every source;
2. connect and publish only the source explicitly selected by the user;
3. never switch automatically to a fallback provider or different device;
4. expose source identity and status in the UI;
5. never average readings from different people or devices by default.

Manual input remains available but is never selected automatically after a
device disconnects. Future policies that publish multiple sources or combine
sensors require a separate product decision and independent tests.

## Device identity and connection policy

Future device providers use a privacy-safe stable identity internally. On
startup the application first tries the saved device. If that fails, it scans
up to three times, with an 8-second maximum per scan and a 2-second interval.

Automatic reconnection is permitted only when the saved-device identity
matches. Same-model and other nearby devices require explicit user selection.
After all attempts fail, scanning stops and the GUI reports that no available
device was found.

A provider reconnect never republishes its pre-disconnect reading. Output can
resume only after a new valid `HeartRateReading`.

The current BLE implementation stores the confirmed Windows device identity
in memory for the lifetime of the Transport. Discovery performs at most three
8-second scans separated by 2 seconds. If a connected device drops, current
BPM is cleared immediately, Presence is cleared through the Provider status
callback, and the Provider waits 60 seconds before starting one new bounded
scan round. If the original identity is absent, a same-model device is not
selected and scanning stops after that round.

Persisting this privacy-safe identity across process restarts requires the
future device-selection settings flow and is not yet implemented.

## Registration and composition

Providers and outputs are selected through registries at the composition root,
not through brand-specific conditionals spread across the program.

```text
provider type in configuration
    -> ProviderRegistry
    -> provider factory

output type in configuration
    -> OutputRegistry
    -> output factory
```

Registration is an internal Python factory mechanism, not arbitrary third-party
code loading. External plugin execution is out of scope until a security and
versioning contract is designed.

`app.py` remains the composition root:

1. configure logging;
2. load and validate configuration;
3. construct registered providers and outputs;
4. construct `HeartRateService`;
5. construct the Tk root and window.

No dependency-injection framework is required.

## Threading and GUI rules

Blocking BLE, network, Discord, and OSC operations run outside the Tkinter main
thread. All widget updates return to the main thread through `after`.

Provider callbacks deliver domain readings to the service, not directly to the
GUI. Shutdown stops providers first, then clears/stops outputs, and must remain
idempotent.

For PySide6, one serialized worker replaces Tkinter Future polling:

```text
Qt view -> presenter -> command worker -> service/adapters
Qt view <- presenter <- immutable state <- queued Qt signal
```

Only the GUI thread edits widgets. Pending BPM commands may collapse to the
latest value, but control commands retain order.

## Source coordinator

`SourceCoordinator` separates provider monitoring from the reading routed to
outputs. It owns temporary manual takeover and restoration:

```text
ProviderRegistry
    -> normal provider
    -> SourceCoordinator
        -> temporary manual takeover
        -> restore saved state
    -> HeartRateService
    -> HeartRateOutput
```

Phase two implements only the manual path. The protocol reserves takeover and
restore semantics without implementing physical providers. It never merges or
averages readings, and manual debug readings do not enter history.

The production manual-debug path is now implemented:

```text
ManualInputDialog
    -> QtMainPresenter command executor
    -> HeartRateService begin / update / end override
    -> SourceCoordinator manual route
    -> Discord output

StandardBleHeartRateProvider
    -> HeartRateService monitored reading and stale timer (continues)
```

The dialog defaults to 80 BPM and accepts 0–300 through a synchronized slider
and text field. Opening begins takeover; only Update or Enter publishes later
changes. Closing ends takeover and publishes the newest non-stale physical
reading, or clears Presence when none exists. Physical readings remain visible
in the main window and manual debug values do not replace monitored state.

## PySide6 presentation boundary

The Qt window renders immutable view state and calls only a narrow controller.
It does not import concrete providers, Discord adapters, or the concrete
service. Monitored heart rate and Discord output remain separate fields so a
manual debug value cannot appear to be a physical-device reading.

Settings and the manual dialog call the presenter. Client ID or Mock changes
run as ordered clear, close, recompose, and reconnect operations. Language and
theme previews remain reversible until Save.

The production Qt composition is now:

```text
MainWindow
    -> QtMainPresenter
        -> HeartRateRuntime lifecycle
            +-> ServiceHeartRateRuntime
            |   +-> ManualHeartRateProvider or StandardBleHeartRateProvider
            +-> OscCompatibilityRuntime
                +-> OscHeartRateProvider + OscDatagramReceiver
                +-> optional OscPacketRelay
        -> background command executor -> HeartRateRuntime / HeartRateService
        -> background snapshot executor -> immutable MainWindowState
    -> SerializedHeartRateOutput
    -> Discord or Mock adapter
```

The presenter starts the selected runtime automatically, maps Provider and
Discord state without exposing adapters to widgets, and sends pause/resume
commands through the command executor. On shutdown it stops the runtime rather
than closing the Service directly, ensuring optional OSC sockets and relay
resources are released. A 200 ms snapshot timer schedules reads on a separate
executor so the Qt GUI thread never waits on BLE, OSC, or Discord locks.

## Localization boundary

UI and output messages use translation keys rather than embedded user-facing
strings. Translation resources initially cover `zh-CN`, `en`, and `ja`.

The GUI language and Discord output language are separate settings. Discord
follows the GUI by default. Missing translations fall back to English and are
logged.

Changing the GUI language rerenders widgets immediately. Changing the Discord
language marks the current Presence for refresh at the next rate-limit window;
it does not bypass publishing limits.

## Output state rules

Discord starts publishing automatically after the selected source produces a
new valid reading. A session-only pause action clears Presence immediately.

While paused, Provider readings continue through validation and source
coordination but are not published. Resume publishes the newest currently
routed reading. Changing a manual value while paused never resumes output.

An output failure changes the Discord connection state without discarding the
latest valid monitored reading; the UI must display monitored and published
state separately.

Ten seconds without a new reading marks the reading stale. A confirmed
disconnect removes BPM from Presence and publishes a localized disconnected
state. Reconnection requires a new reading before BPM output resumes.

Confirmed disconnect handling, new-reading gating, and the 10-second
no-notification stale timer are implemented. Each automatic reading replaces a
cancelable Service timer. Expiry clears the Service current value, invalidates
the SourceCoordinator route, and clears Presence. BPM `0` is treated as data,
not as a disconnect sentinel.

The Qt presenter reads the Service's stale-aware current value rather than the
Provider's last hardware cache. Localized disconnected Presence text remains
TODO; the current implementation clears Presence on disconnect or stale data.

Device category or a user-defined nickname may be shown, but Bluetooth
addresses, authentication data, and operating-system identifiers never cross
the output boundary.

## Current v0.1 mapping

The current implementation predates the full output abstraction:

```text
Tkinter MainWindow
    -> HeartRateService
        -> ManualHeartRateProvider
        -> DiscordPresenceClient
            -> MockDiscordPresenceClient
            -> DiscordRpcPresenceClient
```

`DiscordPresenceClient` is treated as the first output adapter. A later
refactor will introduce `HeartRateOutput` without changing visible v0.1
behavior.

## Configuration and logs

Configuration:

```text
%APPDATA%\HeartRateDiscordPresence\config.json
```

Logs:

```text
%APPDATA%\HeartRateDiscordPresence\logs\heart-rate-presence.log
```

Device authentication material, when required, must be separated from ordinary
settings, excluded from Git, and redacted from logs. Discord user tokens remain
forbidden.

## Dependency direction rules

- Providers may depend on domain models and provider-specific libraries.
- Outputs may depend on domain models and output-specific libraries.
- The service may depend only on domain models and provider/output protocols.
- The GUI may call the service and render service state.
- Providers and outputs must never import each other.
- VRChat and VRCUtil must never be required to use Discord output.

## Directory decision

The workspace is already a dedicated project root, so `src`, `tests`, `docs`,
and `scripts` live directly under it instead of inside another redundant
project-name directory.
