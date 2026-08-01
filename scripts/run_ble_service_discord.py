"""Run Xiaomi Smart Band 10 heart rate through the real Discord adapter."""

from __future__ import annotations

import argparse
import time

from heart_rate_presence.config import load_config
from heart_rate_presence.localization import (
    Translator,
    resolve_output_language,
    resolve_ui_language,
)
from heart_rate_presence.outputs.serialized import SerializedHeartRateOutput
from heart_rate_presence.presence.discord_rpc import DiscordRpcPresenceClient
from heart_rate_presence.providers.ble_standard import StandardBleHeartRateProvider
from heart_rate_presence.providers.bleak_transport import BleakHeartRateTransport
from heart_rate_presence.services.heart_rate_service import HeartRateService


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=30.0)
    return parser.parse_args()


def main() -> int:
    args = _arguments()
    config = load_config()
    if config.mock_mode:
        print("CONFIG_ERROR Mock mode is enabled")
        return 1
    if not config.discord_client_id.strip():
        print("CONFIG_ERROR Discord Client ID is missing")
        return 1

    ui_language = resolve_ui_language(config.language)
    output_language = resolve_output_language(
        config.discord_output_language,
        ui_language,
    )
    provider = StandardBleHeartRateProvider(BleakHeartRateTransport())
    output = SerializedHeartRateOutput(
        DiscordRpcPresenceClient(
            config.discord_client_id,
            translator=Translator(output_language),
        )
    )
    service = HeartRateService(
        provider,
        output,
        minimum_bpm=config.minimum_bpm,
        maximum_bpm=config.maximum_bpm,
        translator=Translator(ui_language),
    )
    result = service.connect()
    if not result.ok:
        print(f"CONNECT_FAILED {result.message}")
        return 2

    print("CONNECTED Discord RPC and BLE acquisition started")
    deadline = time.monotonic() + args.seconds
    previous_timestamp = None
    try:
        while time.monotonic() < deadline:
            reading = service.latest_reading
            if reading is not None and reading.timestamp != previous_timestamp:
                previous_timestamp = reading.timestamp
                print(
                    f"DISCORD_UPDATE bpm={reading.bpm} "
                    f"source={reading.source_id}"
                )
            if service.connection_state.value == "disconnected":
                print("CHAIN_FAILED Discord output disconnected")
                return 3
            provider_status = provider.get_status()
            if provider_status.state.value == "error":
                print(f"CHAIN_FAILED BLE provider error: {provider_status.message}")
                return 4
            time.sleep(0.1)
    finally:
        service.close(clear_presence=config.clear_presence_on_exit)

    if previous_timestamp is None:
        print("CHAIN_FAILED No heart-rate reading reached Discord")
        return 5
    print("RESULT Real BLE-to-Discord chain completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
