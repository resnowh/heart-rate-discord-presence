from threading import Event
from time import monotonic, sleep

import pytest

from heart_rate_presence.models import ProviderState
from heart_rate_presence.providers.ble_standard import (
    StandardBleHeartRateProvider,
    parse_heart_rate_measurement,
)


class MockBleTransport:
    def __init__(
        self,
        *,
        payloads=(),
        disconnect_message: str | None = None,
        failure: Exception | None = None,
    ):
        self.payloads = payloads
        self.disconnect_message = disconnect_message
        self.failure = failure
        self.started = Event()

    def run(
        self,
        *,
        on_connected,
        on_payload,
        on_disconnected,
        stop_event,
    ):
        if self.failure is not None:
            self.started.set()
            raise self.failure
        on_connected("Xiaomi Smart Band 10 test")
        for payload in self.payloads:
            on_payload(payload)
        if self.disconnect_message is not None:
            on_disconnected(self.disconnect_message)
        self.started.set()
        stop_event.wait(timeout=2)


class ReconnectingBleTransport:
    def __init__(self):
        self.calls = 0
        self.reconnected = Event()

    def run(
        self,
        *,
        on_connected,
        on_payload,
        on_disconnected,
        stop_event,
    ):
        self.calls += 1
        on_connected("Xiaomi Smart Band 10 test")
        if self.calls == 1:
            on_payload(bytes([0, 76]))
            on_disconnected("Device disconnected")
            return
        on_payload(bytes([0, 82]))
        self.reconnected.set()
        stop_event.wait(timeout=2)


def wait_for_state(provider, expected, timeout=1.0):
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        if provider.get_status().state is expected:
            return True
        sleep(0.001)
    return False


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (bytes([0x00, 80]), 80),
        (bytes([0x01, 0x2C, 0x01]), 300),
        (bytes([0x10, 72, 0x00, 0x00]), 72),
    ],
)
def test_parse_heart_rate_measurement(payload, expected):
    assert parse_heart_rate_measurement(payload) == expected


@pytest.mark.parametrize("payload", [b"", b"\x00", b"\x01\x2c"])
def test_parse_heart_rate_measurement_rejects_truncated_payload(payload):
    with pytest.raises(ValueError, match="short|truncated"):
        parse_heart_rate_measurement(payload)


def test_provider_emits_readings_and_holds_latest():
    transport = MockBleTransport(payloads=[bytes([0, 79]), bytes([0, 80])])
    provider = StandardBleHeartRateProvider(transport)
    readings = []

    provider.start(readings.append)
    assert transport.started.wait(timeout=1)

    assert [reading.bpm for reading in readings] == [79, 80]
    assert all(reading.source_id == "ble-standard" for reading in readings)
    assert provider.get_latest() == readings[-1]
    assert provider.get_status().state is ProviderState.CONNECTED

    provider.stop()
    assert provider.get_status().state is ProviderState.STOPPED


def test_provider_ignores_malformed_payload(caplog):
    transport = MockBleTransport(payloads=[b"\x01"])
    provider = StandardBleHeartRateProvider(transport)
    readings = []

    provider.start(readings.append)
    assert transport.started.wait(timeout=1)

    assert readings == []
    assert provider.get_latest() is None
    assert "Rejected malformed" in caplog.text
    provider.stop()


def test_provider_reports_disconnect_and_clears_current_reading():
    transport = MockBleTransport(
        payloads=[bytes([0, 76])],
        disconnect_message="Device disconnected",
    )
    provider = StandardBleHeartRateProvider(transport)
    readings = []

    provider.start(readings.append)
    assert transport.started.wait(timeout=1)

    status = provider.get_status()
    assert status.state is ProviderState.DISCONNECTED
    assert status.message == "Device disconnected"
    assert provider.get_latest() is None
    provider.stop()


def test_provider_reconnects_after_disconnect_and_requires_new_reading():
    transport = ReconnectingBleTransport()
    provider = StandardBleHeartRateProvider(
        transport,
        reconnect_interval=0.01,
    )
    readings = []
    statuses = []
    provider.set_status_callback(statuses.append)

    provider.start(readings.append)
    assert transport.reconnected.wait(timeout=1)

    assert transport.calls == 2
    assert [reading.bpm for reading in readings] == [76, 82]
    assert provider.get_latest() == readings[-1]
    assert any(status.state is ProviderState.DISCONNECTED for status in statuses)
    assert any(status.state is ProviderState.STARTING for status in statuses)
    assert provider.get_status().state is ProviderState.CONNECTED
    provider.stop()


def test_provider_contains_transport_failure():
    transport = MockBleTransport(failure=OSError("Bluetooth unavailable"))
    provider = StandardBleHeartRateProvider(transport)

    provider.start(lambda _reading: None)
    assert transport.started.wait(timeout=1)

    status = provider.get_status()
    assert wait_for_state(provider, ProviderState.ERROR)
    status = provider.get_status()
    assert "Bluetooth unavailable" in status.message
    provider.stop()


def test_provider_rejects_duplicate_start():
    transport = MockBleTransport()
    provider = StandardBleHeartRateProvider(transport)

    provider.start(lambda _reading: None)
    assert transport.started.wait(timeout=1)

    with pytest.raises(RuntimeError, match="already started"):
        provider.start(lambda _reading: None)
    provider.stop()
