"""Read-only GATT probe for a Xiaomi FC66 heart-rate broadcaster."""

from __future__ import annotations

import argparse
import asyncio

from bleak import BleakClient, BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData

XIAOMI_COMPANY_ID = 0x038F
XIAOMI_MEMBER_SERVICE = "0000fc66-0000-1000-8000-00805f9b34fb"
HEART_RATE_SERVICE = "0000180d-0000-1000-8000-00805f9b34fb"
HEART_RATE_MEASUREMENT = "00002a37-0000-1000-8000-00805f9b34fb"


def _is_candidate(advertisement: AdvertisementData) -> bool:
    services = {uuid.lower() for uuid in advertisement.service_data}
    advertised = {uuid.lower() for uuid in advertisement.service_uuids}
    return (
        XIAOMI_COMPANY_ID in advertisement.manufacturer_data
        and XIAOMI_MEMBER_SERVICE in services | advertised
    )


async def _find_candidate(timeout: float) -> BLEDevice:
    discovered = await BleakScanner.discover(timeout=timeout, return_adv=True)
    candidates = [
        device
        for device, advertisement in discovered.values()
        if _is_candidate(advertisement)
    ]
    if not candidates:
        raise RuntimeError("No Xiaomi FC66 candidate found")
    if len(candidates) > 1:
        raise RuntimeError(
            f"Found {len(candidates)} Xiaomi FC66 candidates; refusing ambiguous connection"
        )
    return candidates[0]


async def probe(scan_seconds: float, connection_timeout: float) -> int:
    """Connect, enumerate services, then disconnect without GATT writes."""

    device = await _find_candidate(scan_seconds)
    print(f"Connecting to Xiaomi FC66 candidate name={device.name!r}...")
    async with BleakClient(device, timeout=connection_timeout) as client:
        print(f"Connected={client.is_connected}")
        service_uuids: set[str] = set()
        characteristic_uuids: set[str] = set()
        for service in client.services:
            service_uuid = service.uuid.lower()
            service_uuids.add(service_uuid)
            print(f"SERVICE {service_uuid} {service.description}")
            for characteristic in service.characteristics:
                characteristic_uuid = characteristic.uuid.lower()
                characteristic_uuids.add(characteristic_uuid)
                properties = ",".join(characteristic.properties)
                print(
                    f"  CHAR {characteristic_uuid} "
                    f"properties={properties} {characteristic.description}"
                )

        has_hrs = HEART_RATE_SERVICE in service_uuids
        has_measurement = HEART_RATE_MEASUREMENT in characteristic_uuids
        print(f"RESULT heart_rate_service={has_hrs}")
        print(f"RESULT heart_rate_measurement={has_measurement}")
        return 0 if has_hrs and has_measurement else 2


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scan-seconds", type=float, default=15.0)
    parser.add_argument("--connection-timeout", type=float, default=15.0)
    return parser.parse_args()


def main() -> int:
    args = _arguments()
    try:
        return asyncio.run(probe(args.scan_seconds, args.connection_timeout))
    except Exception as exc:
        print(f"PROBE_FAILED {type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
