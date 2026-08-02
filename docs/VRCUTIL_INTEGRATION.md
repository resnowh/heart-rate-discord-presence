# VRCUtil, HeartRate2OSC, and Direct Device Integration

> Verified direction: Xiaomi Smart Band 10 NFC exposes the standard BLE Heart
> Rate Service while Heart Rate Broadcast is enabled. The preferred runtime is
> now direct `StandardBleHeartRateProvider`; see
> `XIAOMI_BAND_10_BLE_FINDINGS.md`. VRCUtil remains an optional compatibility
> input and is not required for the first hardware MVP.

## Decision

VRCUtil and HeartRate2OSC are optional compatibility sources, not runtime
dependencies of this project.

The final application must be able to acquire heart rate directly from
supported devices and publish it to Discord without VRCUtil or VRChat running.

```text
Preferred final path

BLE device -> device provider -> HeartRateService -> Discord / optional OSC

Optional compatibility path

VRCUtil / HeartRate2OSC -> local OSC -> OscHeartRateProvider
                                      -> HeartRateService
```

## Confirmed HeartRate2OSC characteristics

Read-only inspection of HeartRate2OSC 3.1.1 found:

- its `.vrcutilmodule` file is a ZIP module package;
- its runtime dependencies include `bleak` and `websockets`;
- it exposes Bluetooth, HypeRate, Pulsoid, and Debug input modes;
- it contains separate Bluetooth, HypeRate, and Pulsoid connector classes;
- its heart-rate value and connection OSC parameter paths are configurable;
- its core implementation is a compiled Cython `.pyd`, not distributed source.

These findings indicate that HeartRate2OSC performs acquisition inside the
module while VRCUtil acts primarily as its host and UI. They do not establish
the exact BLE UUIDs, authentication procedure, or reconnect behavior.

Do not copy or redistribute the proprietary compiled module or its bundled
assets. Interoperability should use observed external behavior and documented,
open-source protocols.

## Controlled OSC proxy experiment (2026-08-01)

A reversible loopback experiment was completed with VRCUtil 3.3.1 and
HeartRate2OSC 3.1.1 in Debug mode:

```text
VRCUtil / HeartRate2OSC
  -> UDP 127.0.0.1:9011
  -> temporary capture and raw relay
  -> UDP 127.0.0.1:9000
```

VRCUtil's original global OSC destination was `127.0.0.1:9000`. It was backed
up, temporarily changed to `9011`, and restored to `9000` after capture. The
Debug heart rate and connection state were also restored. The temporary relay
was stopped and both test ports were released.

The experiment captured eight ingress datagrams and eight relayed datagrams.
Each ingress datagram had a corresponding relay datagram with the same byte
length and SHA-256 digest. This verifies byte-for-byte forwarding for the
captured traffic.

Observed HeartRate2OSC contract using the configured default paths:

| Meaning | OSC address | OSC type | Example |
| --- | --- | --- | --- |
| Heart-rate value | `/avatar/parameters/hrs/value` | float (`f`) | 123 BPM -> `-0.035294119` |
| Connected | `/avatar/parameters/hrs/connection` | OSC True (`T`) | connected |
| Disconnected | `/avatar/parameters/hrs/connection` | OSC False (`F`) | disconnected |

The Debug value is an unsigned 8-bit value normalized to the VRChat float
parameter range:

```text
osc_value = (bpm / 255 * 2) - 1
bpm = round((osc_value + 1) * 127.5)
```

Captured checks included `109 BPM -> -0.145098045`, `123 BPM ->
-0.035294119`, and `0 BPM -> -1.0`. BPM `0` is therefore a real decoded value;
it must not be reinterpreted as disconnect. Connection state comes only from
the separate connection address.

In Debug mode, changing the slider emitted the value and current connection
state. Toggling connection emitted the connection state. No unchanged
heartbeat was observed during the short capture, so production code must use
an explicit stale timeout rather than assume a fixed packet frequency. Actual
Bluetooth-mode cadence remains to be measured with a live band.

The destination port is a VRCUtil-wide OSC setting, not a HeartRate2OSC-only
setting. Redirecting it to `9011` may therefore redirect packets from every
loaded VRCUtil module. A compatibility implementation must relay every
datagram unchanged, including unknown addresses, while independently parsing
only the configured heart-rate and connection addresses.

VRChat was not running during the controlled capture because the verification
receiver occupied port `9000`. The experiment proves local capture, decoding,
and byte-identical relay. A final acceptance test must still run the permanent
relay with VRChat receiving on `9000` and confirm avatar parameters visually.

## Direct provider strategy

Device support is implemented as providers:

1. `StandardBleHeartRateProvider` first attempts the Bluetooth SIG Heart Rate
   Service (`0x180D`) and Measurement characteristic (`0x2A37`).
2. `XiaomiBandHeartRateProvider` handles model-specific authentication and
   continuous measurement only when standard broadcast is insufficient.
3. Other device families receive separate providers when their protocol or
   lifecycle differs materially.

Provider-specific BLE handles, commands, authentication, retries, and packet
parsing remain inside the provider. Successful samples are converted to the
shared `HeartRateReading` model.

## Optional OSC compatibility provider

The OSC compatibility core is implemented and selectable by the production Qt
composition root, but it must not become the only supported acquisition path.
The provider and relay remain separate:

```text
OscDatagramReceiver
  +-> OscHeartRateProvider -> HeartRateService -> Discord
  +-> OscPacketRelay --------------------------> VRChat :9000
```

Only `OscDatagramReceiver` binds the ingress port. It distributes each received
datagram to the parser and relay so the two components never compete for the
same UDP endpoint. The relay forwards original bytes rather than re-encoding
parsed messages.

The current core:

- bind only to a configured local address and port;
- prefer loopback;
- use the verified independent configurable ingress port UDP `9011`;
- not default to VRChat ports `9000` or `9001`;
- decode HeartRate2OSC normalized floats with an explicit compatibility codec;
- keep the value and connection paths configurable;
- parse only documented and tested address/type mappings for heart-rate input;
- relay unknown OSC addresses unchanged when relay mode is enabled;
- timestamp readings and report stale/disconnected state;
- releases its socket independently of Discord and Tkinter.

Automated fixtures cover normalized values for BPM `0`, `109`, and `123`, both
connection booleans, malformed packets, OSC bundles, occupied ports, consumer
failure isolation, and unrelated or malformed datagrams that must still be
relayed. The configuration model and `OscCompatibilityRuntime` composition are
implemented with loopback-only validation and full startup rollback.

On 2026-08-03, a real Bluetooth-mode acceptance used a Xiaomi Smart Band 10,
VRCUtil 3.3.1 / HeartRate2OSC 3.1.1, the source PySide6 application, and the
local Discord client. The application received changing BPM values on
`127.0.0.1:9011`, displayed `VRCUtil HeartRate2OSC` as the active source,
updated real Discord Rich Presence, and relayed value plus connection packets
to a temporary receiver on `127.0.0.1:9000`. This verifies the coexistence
proxy without requiring a second Bluetooth connection to the band.

VRChat was not running during the initial application-side capture. In a
follow-up live session on the same day, the user confirmed that VRChat
successfully received the relayed OSC while the VRCUtil-to-application and
application-to-Discord paths remained active. The PySide6 settings UI remains
pending.

## Multiple devices

VRCUtil compatibility is one provider among many. It receives a unique
`source_id` and participates in the same explicit user-selection policy as
manual, standard BLE, Xiaomi, Pulsoid, and HypeRate providers.

The application must not silently merge or average readings from separate
devices. It must not automatically switch to another provider after a failure.
The selected source must be visible to the user.

## Port and VRChat policy

- Final operation does not depend on VRChat.
- The application does not detect, launch, or stop VRChat.
- Sending OSC to VRChat is an optional output function.
- Receiving OSC from VRCUtil is an optional input function.
- Input and output ports are configured separately.
- Do not silently occupy a port already in use.
- Only one application can normally bind a given local UDP endpoint.

## Security and privacy

- Bind local receivers to loopback by default.
- Do not log raw authentication keys, access tokens, device identifiers, or
  excessive biometric telemetry.
- Store device authentication material outside the repository.
- Never use Discord user tokens.
- Network-based providers must be opt-in and identify when data leaves the
  local machine.

## Acceptance gates

### Standard BLE provider

- discovers a compatible test device;
- parses 8-bit and 16-bit standard BPM notifications;
- handles disconnect and reconnect without blocking the GUI;
- has unit tests using synthetic notification packets;
- does not require VRCUtil, VRChat, OSC, or Discord.

### Xiaomi provider

- names the tested device models explicitly;
- documents authentication material and storage;
- uses protocol fixtures and Mock transport tests;
- fails safely on unsupported firmware or missing keys;
- does not depend on VRCUtil.

### VRCUtil/OSC compatibility provider

- [Implemented] uses a captured, documented OSC contract;
- [Implemented] decodes the normalized HeartRate2OSC float without treating
  BPM `0` as
  disconnect;
- [Implemented] obtains connection state only from the configured connection
  address;
- [Implemented] rejects malformed and out-of-range input values;
- [Implemented] can relay every ingress datagram byte-for-byte;
- [Implemented] reports occupied ports instead of silently falling back;
- [Implemented] releases its port on shutdown;
- [Implemented] tests run without VRCUtil, VRChat, a band, or Discord;
- [Implemented] exposes ingress/relay values and enable switches in JSON
  configuration;
- [Implemented] composes receiver, Provider, Service, and optional relay with
  rollback-safe lifecycle ordering;
- [Implemented] selects the OSC runtime from the production Qt composition
  root;
- [Pending] exposes source selection and OSC settings in the PySide6 UI;
- [Implemented] passes real band + VRCUtil + application + Discord
  coexistence and relays the expected packets to VRChat's port;
- [Manually accepted 2026-08-03] VRChat receives the relayed OSC in a live
  session.
