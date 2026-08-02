import socket
from time import monotonic, sleep

import pytest
from pythonosc.osc_message_builder import OscMessageBuilder

from heart_rate_presence.composition import create_osc_compatibility_runtime
from heart_rate_presence.config import AppConfig
from heart_rate_presence.localization import Translator
from heart_rate_presence.osc.receiver import OscDatagramReceiver
from heart_rate_presence.osc.relay import OscPacketRelay
from heart_rate_presence.osc.runtime import OscCompatibilityRuntime
from heart_rate_presence.presence.mock import MockDiscordPresenceClient
from heart_rate_presence.providers.osc_heart_rate import (
    DEFAULT_CONNECTION_PATH,
    DEFAULT_VALUE_PATH,
    OscHeartRateProvider,
)
from heart_rate_presence.services.heart_rate_service import HeartRateService


class MockDatagramSender:
    def __init__(self):
        self.sent = []
        self.closed = False

    def sendto(self, datagram, destination):
        self.sent.append((datagram, destination))

    def close(self):
        self.closed = True


def osc_datagram(address, value, arg_type=None):
    builder = OscMessageBuilder(address=address)
    builder.add_arg(value, arg_type=arg_type)
    return builder.build().dgram


def available_udp_port():
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_socket.bind(("127.0.0.1", 0))
    port = udp_socket.getsockname()[1]
    udp_socket.close()
    return port


def wait_until(predicate, timeout=1.0):
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        if predicate():
            return True
        sleep(0.001)
    return False


def test_factory_runtime_routes_udp_heart_rate_to_service_and_mock_output():
    listen_port = available_udp_port()
    config = AppConfig(
        selected_provider="osc-heart-rate2osc",
        osc_compatibility_enabled=True,
        osc_listen_port=listen_port,
        osc_relay_enabled=False,
    )
    output = MockDiscordPresenceClient()
    runtime = create_osc_compatibility_runtime(
        config,
        output,
        effective_mock_mode=True,
        translator=Translator("en"),
    )

    assert runtime.start().ok
    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sender.sendto(
        osc_datagram(DEFAULT_VALUE_PATH, -0.035294119, "f"),
        ("127.0.0.1", listen_port),
    )
    sender.sendto(
        osc_datagram(DEFAULT_CONNECTION_PATH, True),
        ("127.0.0.1", listen_port),
    )

    assert wait_until(lambda: output.current_bpm == 123)
    assert runtime.service.latest_reading is not None
    assert runtime.service.latest_reading.bpm == 123
    assert runtime.service.latest_reading.source_id == "osc-heart-rate2osc"

    sender.close()
    runtime.stop()
    assert output.closed
    assert not runtime.receiver.is_running
    assert not runtime.is_started


def test_runtime_shares_ingress_between_provider_and_raw_relay():
    receiver = OscDatagramReceiver(listen_port=0)
    provider = OscHeartRateProvider(receiver)
    output = MockDiscordPresenceClient()
    service = HeartRateService(provider, output, mock_mode=True)
    relay_sender = MockDatagramSender()
    relay = OscPacketRelay(
        destination_port=19000,
        sender=relay_sender,
    )
    runtime = OscCompatibilityRuntime(
        receiver,
        provider,
        service,
        relay=relay,
    )

    assert runtime.start().ok
    endpoint = receiver.local_endpoint
    assert endpoint is not None
    packets = [
        osc_datagram("/unrelated/module/value", 42),
        osc_datagram(DEFAULT_VALUE_PATH, -0.145098, "f"),
        osc_datagram(DEFAULT_CONNECTION_PATH, True),
    ]
    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    for packet in packets:
        sender.sendto(packet, endpoint)

    assert wait_until(lambda: output.current_bpm == 109)
    assert wait_until(lambda: len(relay_sender.sent) == len(packets))
    assert [packet for packet, _destination in relay_sender.sent] == packets
    assert all(
        destination == ("127.0.0.1", 19000)
        for _packet, destination in relay_sender.sent
    )

    sender.close()
    runtime.stop()
    assert relay_sender.closed


def test_runtime_reports_port_conflict_without_connecting_output():
    blocker = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    blocker.bind(("127.0.0.1", 0))
    listen_port = blocker.getsockname()[1]
    config = AppConfig(
        selected_provider="osc-heart-rate2osc",
        osc_compatibility_enabled=True,
        osc_listen_port=listen_port,
        osc_relay_enabled=False,
    )
    output = MockDiscordPresenceClient()
    runtime = create_osc_compatibility_runtime(
        config,
        output,
        effective_mock_mode=True,
        translator=Translator("en"),
    )

    result = runtime.start()

    assert not result.ok
    assert "Could not start OSC receiver" in result.message
    assert not output.connected
    assert not runtime.receiver.is_running
    runtime.stop()
    runtime.stop()
    blocker.close()


@pytest.mark.parametrize(
    "config",
    [
        AppConfig(
            selected_provider="osc-heart-rate2osc",
            osc_compatibility_enabled=False,
        ),
        AppConfig(
            selected_provider="ble-standard",
            osc_compatibility_enabled=True,
        ),
    ],
)
def test_factory_requires_explicit_osc_enable_and_provider_selection(config):
    with pytest.raises(ValueError, match="OSC compatibility"):
        create_osc_compatibility_runtime(
            config,
            MockDiscordPresenceClient(),
            effective_mock_mode=True,
            translator=Translator("en"),
        )


def test_runtime_rejects_duplicate_start():
    receiver = OscDatagramReceiver(listen_port=0)
    provider = OscHeartRateProvider(receiver)
    service = HeartRateService(
        provider,
        MockDiscordPresenceClient(),
        mock_mode=True,
    )
    runtime = OscCompatibilityRuntime(receiver, provider, service)

    assert runtime.start().ok
    duplicate = runtime.start()

    assert not duplicate.ok
    assert "already started" in duplicate.message
    runtime.stop()
