# Future VRCUtil / OSC Integration Design

## Status

Design only. v0.1 contains no OSC dependency, listener, router, VRCUtil code,
or VRChat process detection.

## Required invariants

1. Final application operation must not depend on VRChat running.
2. VRCUtil/HeartRate2OSC is a future heart-rate input source, not an output
   dependency and not part of Discord communication.
3. The new source must implement `HeartRateProvider` and feed
   `HeartRateService`.
4. Discord remains behind `DiscordPresenceClient`.

Future flow:

```text
Mi Band heart-rate broadcast
    ↓
VRCUtil / HeartRate2OSC
    ↓ local OSC or another verified interface
OscHeartRateProvider
    ↓
HeartRateService
    ↓
DiscordPresenceClient
```

## Port policy

Prefer an independent configurable UDP input port, initially proposed as
`9011`.

Do not default to VRChat's commonly used `9000` or `9001` ports. Sharing those
ports can cause bind conflicts and would couple this application to an
unrelated VRChat OSC topology. The final port must remain configurable.

## Unknowns that require evidence

Do not implement against guesses. A later investigation must capture and
confirm:

- OSC address path or paths.
- BPM argument type (`int32`, float, string, or other).
- Packet frequency and duplicate behavior.
- HeartRate2OSC destination host/port configuration.
- Behavior when the band disconnects, stops broadcasting, or reports zero.
- Whether VRCUtil can emit independently of VRChat.
- Whether more than one destination can be configured.

Use loopback packet capture, VRCUtil module configuration, and representative
data samples. Do not label metadata or UI text as a captured OSC contract.

## Proposed provider behavior

`OscHeartRateProvider` should:

- bind only to the configured local address and UDP port;
- parse only the verified address/type contract;
- expose the latest valid integer BPM;
- timestamp readings for service-level stale-data handling;
- reject malformed and out-of-range packets without updating Presence;
- stop and release its socket independently of Discord and Tkinter.

The service may later add:

- configurable stale timeout;
- optional smoothing;
- rate-limited automatic Presence updates;
- explicit “source disconnected/stale” state.

These are future features and are intentionally absent from v0.1.

## Security and coexistence

- Default bind should be loopback, not all network interfaces.
- Never forward Discord credentials; none are used.
- Do not detect or launch VRChat.
- Do not silently occupy an existing port.
- Log packet validation outcomes without dumping excessive personal telemetry.

## Future acceptance gate

Implementation can begin only after the OSC contract is captured and written
as test fixtures. Unit tests should feed recorded/sanitized packets without
requiring VRCUtil, the band, VRChat, or Discord.
