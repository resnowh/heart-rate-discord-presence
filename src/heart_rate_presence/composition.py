"""Toolkit-independent application composition helpers."""

from __future__ import annotations

import logging

from heart_rate_presence.config import AppConfig
from heart_rate_presence.localization import (
    Translator,
    resolve_output_language,
    resolve_ui_language,
)
from heart_rate_presence.osc.receiver import OscDatagramReceiver
from heart_rate_presence.osc.relay import OscPacketRelay
from heart_rate_presence.osc.runtime import OscCompatibilityRuntime
from heart_rate_presence.outputs.base import HeartRateOutput
from heart_rate_presence.outputs.serialized import SerializedHeartRateOutput
from heart_rate_presence.presence.base import DiscordPresenceClient
from heart_rate_presence.presence.discord_rpc import DiscordRpcPresenceClient
from heart_rate_presence.presence.mock import MockDiscordPresenceClient
from heart_rate_presence.providers.base import HeartRateProvider
from heart_rate_presence.providers.ble_standard import (
    BleHeartRateTransport,
    StandardBleHeartRateProvider,
)
from heart_rate_presence.providers.manual import ManualHeartRateProvider
from heart_rate_presence.providers.osc_heart_rate import OscHeartRateProvider
from heart_rate_presence.runtime import (
    HeartRateRuntime,
    RuntimeBundle,
    ServiceHeartRateRuntime,
)
from heart_rate_presence.services.heart_rate_service import HeartRateService

LOGGER = logging.getLogger(__name__)


def configured_languages(config: AppConfig) -> tuple[str, str]:
    """Return resolved GUI and Discord output languages."""

    ui_language = resolve_ui_language(config.language)
    output_language = resolve_output_language(
        config.discord_output_language,
        ui_language,
    )
    return ui_language, output_language


def create_presence_client(config: AppConfig) -> tuple[DiscordPresenceClient, bool]:
    """Create the configured adapter and report the effective Mock mode."""

    effective_mock_mode = config.mock_mode or not config.discord_client_id.strip()
    if effective_mock_mode:
        if not config.mock_mode and not config.discord_client_id.strip():
            LOGGER.warning("Discord Client ID is missing; falling back to Mock mode")
        return MockDiscordPresenceClient(), True

    _, output_language = configured_languages(config)
    return (
        DiscordRpcPresenceClient(
            config.discord_client_id,
            translator=Translator(output_language),
        ),
        False,
    )


def create_osc_compatibility_runtime(
    config: AppConfig,
    output: HeartRateOutput,
    *,
    effective_mock_mode: bool,
    translator: Translator,
    initial_output_paused: bool = False,
) -> OscCompatibilityRuntime:
    """Compose the opt-in HeartRate2OSC input and transparent relay runtime."""

    if not config.osc_compatibility_enabled:
        raise ValueError("OSC compatibility mode is not enabled")
    if config.selected_provider != "osc-heart-rate2osc":
        raise ValueError("OSC compatibility requires the HeartRate2OSC provider")

    receiver = OscDatagramReceiver(
        listen_host=config.osc_listen_host,
        listen_port=config.osc_listen_port,
    )
    provider = OscHeartRateProvider(
        receiver,
        value_path=config.osc_value_path,
        connection_path=config.osc_connection_path,
    )
    relay = (
        OscPacketRelay(
            destination_host=config.osc_relay_host,
            destination_port=config.osc_relay_port,
        )
        if config.osc_relay_enabled
        else None
    )
    service = HeartRateService(
        provider,
        output,
        minimum_bpm=config.minimum_bpm,
        maximum_bpm=config.maximum_bpm,
        mock_mode=effective_mock_mode,
        translator=translator,
        initial_output_paused=initial_output_paused,
    )
    return OscCompatibilityRuntime(
        receiver,
        provider,
        service,
        relay=relay,
    )


def create_heart_rate_runtime(
    config: AppConfig,
    output: HeartRateOutput,
    *,
    effective_mock_mode: bool,
    translator: Translator,
    ble_transport: BleHeartRateTransport | None = None,
    initial_output_paused: bool = False,
) -> HeartRateRuntime:
    """Compose the runtime selected by configuration without involving the UI."""

    if config.selected_provider == "osc-heart-rate2osc":
        return create_osc_compatibility_runtime(
            config,
            output,
            effective_mock_mode=effective_mock_mode,
            translator=translator,
            initial_output_paused=initial_output_paused,
        )

    provider: HeartRateProvider
    if config.selected_provider == "ble-standard":
        if ble_transport is None:
            from heart_rate_presence.providers.bleak_transport import (
                BleakHeartRateTransport,
            )

            ble_transport = BleakHeartRateTransport(
                preferred_device_id=config.ble_device_id,
            )
        provider = StandardBleHeartRateProvider(ble_transport)
    elif config.selected_provider == "manual":
        provider = ManualHeartRateProvider()
    else:
        raise ValueError(f"Unsupported provider: {config.selected_provider}")

    service = HeartRateService(
        provider,
        output,
        minimum_bpm=config.minimum_bpm,
        maximum_bpm=config.maximum_bpm,
        mock_mode=effective_mock_mode,
        translator=translator,
        initial_output_paused=initial_output_paused,
    )
    return ServiceHeartRateRuntime(provider, service)


def create_runtime_bundle(
    config: AppConfig,
    *,
    initial_output_paused: bool = False,
    ble_transport: BleHeartRateTransport | None = None,
) -> RuntimeBundle:
    """Compose one complete replaceable Provider-to-output runtime."""

    raw_output, effective_mock_mode = create_presence_client(config)
    output = SerializedHeartRateOutput(raw_output)
    ui_language, _ = configured_languages(config)
    runtime = create_heart_rate_runtime(
        config,
        output,
        effective_mock_mode=effective_mock_mode,
        translator=Translator(ui_language),
        ble_transport=ble_transport,
        initial_output_paused=initial_output_paused,
    )
    return RuntimeBundle(
        runtime=runtime,
        effective_mock_mode=effective_mock_mode,
    )

