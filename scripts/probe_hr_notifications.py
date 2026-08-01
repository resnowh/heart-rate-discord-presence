"""Subscribe read-only to a standard BLE Heart Rate Measurement."""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import Buffer

from bleak import BleakClient, BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData

HEART_RATE_SERVICE = "0000180d-0000-1000-8000-00805f9b34fb"
HEART_RATE_MEASUREMENT = "00002a37-0000-1000-8000-00805f9b34fb"


def parse_heart_rate(payload: bytes) -> int:
    """Parse the BPM field defined by the Bluetooth Heart Rate Profile."""

    if len(payload) < 2:
        raise ValueError("Heart-rate payload is too short")
    is_uint16 = bool(payload[0] & 0x01)
    required = 3 if is_uint16 else 2
    if len(payload) < required:
        raise ValueError("Heart-rate payload is truncated")
    return int.from_bytes(payload[1:required], byteorder="little")


async def _find_band(timeout: float) -> BLEDevice:
    discovered = await BleakScanner.discover(timeout=timeout, return_adv=True)
    candidates: list[tuple[BLEDevice, AdvertisementData]] = [
        (device, advertisement)
        for device, advertisement in discovered.values()
        if HEART_RATE_SERVICE
        in {uuid.lower() for uuid in advertisement.service_uuids}
        and "xiaomi smart band 10"
        in (advertisement.local_name or device.name or "").lower()
    ]
    if not candidates:
        raise RuntimeError("Xiaomi Smart Band 10 heart-rate broadcaster not found")
    if len(candidates) > 1:
        raise RuntimeError(
            f"Found {len(candidates)} matching bands; refusing ambiguous connection"
        )
    return candidates[0][0]


async def probe(scan_seconds: float, listen_seconds: float) -> int:
    """Connect and subscribe without pairing or characteristic writes."""

    device = await _find_band(scan_seconds)
    print(f"Connecting to {device.name!r}...")
    received: list[int] = []

    def on_measurement(_sender: object, data: Buffer) -> None:
        payload = bytes(data)
        bpm = parse_heart_rate(payload)
        received.append(bpm)
        print(f"HEART_RATE bpm={bpm} payload_length={len(payload)}")

    async with BleakClient(device) as client:
        measurement = client.services.get_characteristic(HEART_RATE_MEASUREMENT)
        if measurement is None:
            raise RuntimeError("Heart Rate Measurement 0x2A37 not found")
        print(
            f"Subscribed characteristic={measurement.uuid} "
            f"properties={','.join(measurement.properties)}"
        )
        await client.start_notify(measurement, on_measurement)
        await asyncio.sleep(listen_seconds)
        await client.stop_notify(measurement)

    if not received:
        raise RuntimeError("No heart-rate notifications received")
    print(
        f"RESULT samples={len(received)} "
        f"minimum={min(received)} maximum={max(received)} latest={received[-1]}"
    )
    return 0


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scan-seconds", type=float, default=10.0)
    parser.add_argument("--listen-seconds", type=float, default=20.0)
    return parser.parse_args()


def main() -> int:
    args = _arguments()
    try:
        return asyncio.run(probe(args.scan_seconds, args.listen_seconds))
    except Exception as exc:
        print(f"PROBE_FAILED {type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
