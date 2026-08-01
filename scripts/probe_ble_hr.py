"""Read-only BLE scan for heart-rate broadcasting devices."""

from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass

from bleak import BleakScanner
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData

HEART_RATE_SERVICE = "0000180d-0000-1000-8000-00805f9b34fb"


@dataclass(frozen=True, slots=True)
class ScanResult:
    name: str
    address_suffix: str
    rssi: int
    service_uuids: tuple[str, ...]
    service_data_uuids: tuple[str, ...]
    manufacturer_ids: tuple[int, ...]
    advertises_heart_rate: bool


def _address_suffix(address: str) -> str:
    compact = address.replace(":", "").replace("-", "")
    return compact[-4:] if compact else "unknown"


def _summarize(
    device: BLEDevice,
    advertisement: AdvertisementData,
) -> ScanResult:
    services = tuple(sorted(uuid.lower() for uuid in advertisement.service_uuids))
    name = advertisement.local_name or device.name or "(unnamed)"
    return ScanResult(
        name=name,
        address_suffix=_address_suffix(device.address),
        rssi=advertisement.rssi,
        service_uuids=services,
        service_data_uuids=tuple(sorted(advertisement.service_data)),
        manufacturer_ids=tuple(sorted(advertisement.manufacturer_data)),
        advertises_heart_rate=HEART_RATE_SERVICE in services,
    )


async def scan(timeout: float) -> list[ScanResult]:
    """Scan without connecting, pairing, or writing to a device."""

    discovered = await BleakScanner.discover(timeout=timeout, return_adv=True)
    results = [
        _summarize(device, advertisement)
        for device, advertisement in discovered.values()
    ]
    return sorted(
        results,
        key=lambda result: (
            not result.advertises_heart_rate,
            -result.rssi,
            result.name.lower(),
        ),
    )


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=15.0)
    return parser.parse_args()


def main() -> int:
    args = _arguments()
    results = asyncio.run(scan(args.seconds))
    print(f"Detected {len(results)} BLE device(s).")
    for result in results:
        marker = "HRS" if result.advertises_heart_rate else "---"
        services = ", ".join(result.service_uuids) or "(not advertised)"
        service_data = ", ".join(result.service_data_uuids) or "-"
        manufacturers = (
            ",".join(f"0x{company_id:04X}" for company_id in result.manufacturer_ids)
            or "-"
        )
        print(
            f"[{marker}] {result.name!r} "
            f"id=...{result.address_suffix} rssi={result.rssi} "
            f"services={services} service_data={service_data} "
            f"manufacturer={manufacturers}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
