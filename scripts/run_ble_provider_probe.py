"""Exercise the production BLE provider against a nearby band."""

from __future__ import annotations

import argparse
import time

from heart_rate_presence.providers.ble_standard import (
    StandardBleHeartRateProvider,
)
from heart_rate_presence.providers.bleak_transport import BleakHeartRateTransport


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=20.0)
    return parser.parse_args()


def main() -> int:
    args = _arguments()
    provider = StandardBleHeartRateProvider(
        BleakHeartRateTransport(
            scan_attempts=3,
            scan_seconds=5,
        )
    )
    readings = []

    def on_reading(reading) -> None:
        readings.append(reading)
        print(
            f"READING bpm={reading.bpm} "
            f"source={reading.source_id} name={reading.source_name!r}"
        )

    provider.start(on_reading)
    deadline = time.monotonic() + args.seconds
    try:
        while time.monotonic() < deadline:
            status = provider.get_status()
            if status.state.value == "error":
                print(f"PROVIDER_ERROR {status.message}")
                return 1
            time.sleep(0.1)
    finally:
        provider.stop()

    if not readings:
        print("PROVIDER_FAILED No readings received")
        return 2
    print(
        f"RESULT samples={len(readings)} latest={readings[-1].bpm} "
        f"minimum={min(reading.bpm for reading in readings)} "
        f"maximum={max(reading.bpm for reading in readings)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
