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
the exact BLE UUIDs, authentication procedure, OSC destination port, packet
types, or reconnect behavior.

Do not copy or redistribute the proprietary compiled module or its bundled
assets. Interoperability should use observed external behavior and documented,
open-source protocols.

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

`OscHeartRateProvider` may support HeartRate2OSC and other local senders during
migration, but it must not be the only supported acquisition path.

It should:

- bind only to a configured local address and port;
- prefer loopback;
- use an independent configurable port, initially proposed as UDP `9011`;
- not default to VRChat ports `9000` or `9001`;
- parse only documented and tested address/type mappings;
- timestamp readings and report stale/disconnected state;
- release its socket independently of Discord and Tkinter.

The OSC address, argument type, packet frequency, disconnect behavior, and
HeartRate2OSC destination configuration require a controlled capture before
implementation. Captured samples should be sanitized and committed as test
fixtures.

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

- uses a captured, documented OSC contract;
- rejects malformed and out-of-range packets;
- releases its port on shutdown;
- tests run without VRCUtil, VRChat, a band, or Discord.
