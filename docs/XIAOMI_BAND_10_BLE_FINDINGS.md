# Xiaomi Smart Band 10 NFC BLE Findings

## Result

Direct Windows BLE heart-rate acquisition is feasible without VRCUtil,
HeartRate2OSC, a Xiaomi account token, or the Xiaomi private protobuf protocol.

Verified on 2026-08-01 with the user's Xiaomi Smart Band 10 NFC:

```text
advertised name: Xiaomi Smart Band 10 3BBB
advertised service: 0x180D Heart Rate Service
measurement characteristic: 0x2A37 Heart Rate Measurement
characteristic property: notify
notification payload length: 2 bytes
20-second sample count: 14
observed BPM range: 69–72
```

The identifying suffix and Bluetooth address are not stored in project
configuration or logs.

## Protocol

The band uses the standard Bluetooth Heart Rate Profile while Heart Rate
Broadcast is enabled.

The first byte of a `0x2A37` notification contains flags. Bit 0 selects the BPM
field width:

- bit 0 clear: BPM is the next unsigned 8-bit value;
- bit 0 set: BPM is the next unsigned little-endian 16-bit value.

The verified device emitted the 8-bit, two-byte form. The production parser
must support both forms and reject truncated payloads.

## Discovery decision

Production discovery should prioritize:

1. advertised Heart Rate Service `0x180D`;
2. an exact or normalized Xiaomi Smart Band 10 name match;
3. a previously confirmed Windows device identity when available.

The Xiaomi manufacturer ID or member-service UUID alone is not sufficient.
During investigation, an unrelated Xiaomi audio device advertised Xiaomi member
service `0xFC66` but exposed media and telephone GATT services rather than the
Heart Rate Service.

Ambiguous matches must be shown to the user instead of being auto-selected.
Bluetooth addresses and other stable hardware identifiers must be redacted from
ordinary logs and never sent to Discord.

## Connection behavior

- Scan several times before reporting that no compatible device was found.
- Connect without Xiaomi authentication or GATT control writes.
- Subscribe to `0x2A37` notifications.
- Convert each valid notification to `HeartRateReading`.
- Stop publishing current BPM after disconnect or the configured stale timeout.
- Reconnect with bounded backoff up to one attempt per minute.
- Require a new notification before resuming Discord BPM output.

Whether VRCUtil and this application can hold simultaneous live subscriptions
was not established by this test. The product must not stop VRCUtil
automatically. A future coexistence test should report a clear connection-busy
state if the band permits only one central subscriber.

## Probe commands

```powershell
.\.venv\Scripts\python.exe scripts\probe_ble_hr.py --seconds 20
.\.venv\Scripts\python.exe scripts\probe_hr_notifications.py `
  --scan-seconds 10 --listen-seconds 20
```

Both probes are read-only: they do not pair, write characteristics, or modify
band settings.
