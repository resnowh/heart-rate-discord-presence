"""Run the production BLE-to-Service chain with Mock Discord output."""

from __future__ import annotations

import argparse
import time

from heart_rate_presence.presence.mock import MockDiscordPresenceClient
from heart_rate_presence.providers.ble_standard import StandardBleHeartRateProvider
from heart_rate_presence.providers.bleak_transport import BleakHeartRateTransport
from heart_rate_presence.services.heart_rate_service import HeartRateService


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=20.0)
    return parser.parse_args()


def main() -> int:
    args = _arguments()
    provider = StandardBleHeartRateProvider(BleakHeartRateTransport())
    output = MockDiscordPresenceClient()
    service = HeartRateService(provider, output, mock_mode=True)
    result = service.connect()
    if not result.ok:
        print(f"CONNECT_FAILED {result.message}")
        return 1

    deadline = time.monotonic() + args.seconds
    try:
        while time.monotonic() < deadline:
            if service.latest_reading is not None:
                print(
                    f"CHAIN_READING bpm={service.latest_reading.bpm} "
                    f"mock_output={output.current_bpm}"
                )
            if provider.get_status().state.value == "error":
                print(f"PROVIDER_ERROR {provider.get_status().message}")
                return 2
            time.sleep(1)
    finally:
        service.close()

    if not output.updates:
        print("CHAIN_FAILED No Mock Discord updates received")
        return 3
    print(
        f"RESULT updates={len(output.updates)} latest={output.updates[-1]} "
        f"minimum={min(output.updates)} maximum={max(output.updates)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
