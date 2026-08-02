import math

import pytest
from pythonosc.osc_bundle_builder import IMMEDIATELY, OscBundleBuilder
from pythonosc.osc_message_builder import OscMessageBuilder

from heart_rate_presence.models import ProviderState
from heart_rate_presence.providers.osc_heart_rate import (
    DEFAULT_CONNECTION_PATH,
    DEFAULT_VALUE_PATH,
    OscHeartRateProvider,
    decode_heart_rate2osc_value,
)


class MockOscDatagramSource:
    def __init__(self, failure: Exception | None = None):
        self.handlers = []
        self.failure = failure

    def subscribe(self, handler):
        if self.failure is not None:
            raise self.failure
        self.handlers.append(handler)

        def unsubscribe():
            if handler in self.handlers:
                self.handlers.remove(handler)

        return unsubscribe

    def emit(self, datagram):
        for handler in tuple(self.handlers):
            handler(datagram, ("127.0.0.1", 45678))


def osc_message(address, value, arg_type=None):
    builder = OscMessageBuilder(address=address)
    builder.add_arg(value, arg_type=arg_type)
    return builder.build()


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (-1.0, 0),
        (-0.14509804546833038, 109),
        (-0.03529411926865578, 123),
        (1.0, 255),
    ],
)
def test_decode_heart_rate2osc_normalized_float(value, expected):
    assert decode_heart_rate2osc_value(value) == expected


@pytest.mark.parametrize(
    "value",
    [True, "0", None, math.nan, math.inf, -1.01, 1.01],
)
def test_decode_heart_rate2osc_rejects_invalid_values(value):
    with pytest.raises(ValueError):
        decode_heart_rate2osc_value(value)


def test_provider_waits_for_connection_then_emits_pending_and_live_values():
    source = MockOscDatagramSource()
    provider = OscHeartRateProvider(source)
    readings = []
    statuses = []
    provider.set_status_callback(statuses.append)

    provider.start(readings.append)
    source.emit(osc_message(DEFAULT_VALUE_PATH, -0.145098, "f").dgram)

    assert readings == []
    assert provider.get_latest() is None
    assert provider.get_status().state is ProviderState.STARTING

    source.emit(osc_message(DEFAULT_CONNECTION_PATH, True).dgram)
    source.emit(osc_message(DEFAULT_VALUE_PATH, -0.035294119, "f").dgram)

    assert [reading.bpm for reading in readings] == [109, 123]
    assert provider.get_latest() == readings[-1]
    assert provider.get_status().state is ProviderState.CONNECTED
    assert statuses[-1].state is ProviderState.CONNECTED

    provider.stop()
    assert source.handlers == []
    assert provider.get_status().state is ProviderState.STOPPED


def test_provider_treats_zero_as_a_valid_reading_not_disconnect():
    source = MockOscDatagramSource()
    provider = OscHeartRateProvider(source)
    readings = []
    provider.start(readings.append)

    source.emit(osc_message(DEFAULT_VALUE_PATH, -1.0, "f").dgram)
    source.emit(osc_message(DEFAULT_CONNECTION_PATH, True).dgram)

    assert [reading.bpm for reading in readings] == [0]
    assert provider.get_status().state is ProviderState.CONNECTED


def test_provider_disconnect_clears_latest_and_reconnect_emits_newest_pending():
    source = MockOscDatagramSource()
    provider = OscHeartRateProvider(source)
    readings = []
    provider.start(readings.append)
    source.emit(osc_message(DEFAULT_VALUE_PATH, -0.2, "f").dgram)
    source.emit(osc_message(DEFAULT_CONNECTION_PATH, True).dgram)
    source.emit(osc_message(DEFAULT_CONNECTION_PATH, False).dgram)

    assert provider.get_status().state is ProviderState.DISCONNECTED
    assert provider.get_latest() is None

    source.emit(osc_message(DEFAULT_VALUE_PATH, 0.0, "f").dgram)
    assert len(readings) == 1
    source.emit(osc_message(DEFAULT_CONNECTION_PATH, True).dgram)

    assert [reading.bpm for reading in readings] == [102, 128]
    assert provider.get_latest() == readings[-1]


def test_provider_parses_bundle_and_ignores_unrelated_address():
    source = MockOscDatagramSource()
    provider = OscHeartRateProvider(source)
    readings = []
    provider.start(readings.append)

    bundle = OscBundleBuilder(IMMEDIATELY)
    bundle.add_content(osc_message("/unrelated/module/value", 99))
    bundle.add_content(osc_message(DEFAULT_VALUE_PATH, -0.035294119, "f"))
    bundle.add_content(osc_message(DEFAULT_CONNECTION_PATH, True))
    source.emit(bundle.build().dgram)

    assert [reading.bpm for reading in readings] == [123]


def test_provider_rejects_malformed_packets_and_wrong_argument_types(caplog):
    source = MockOscDatagramSource()
    provider = OscHeartRateProvider(source)
    readings = []
    provider.start(readings.append)

    source.emit(b"not osc")
    source.emit(osc_message(DEFAULT_VALUE_PATH, "123").dgram)
    source.emit(osc_message(DEFAULT_CONNECTION_PATH, 1).dgram)

    assert readings == []
    assert provider.get_status().state is ProviderState.STARTING
    assert "Rejected" in caplog.text


def test_provider_contains_subscription_failure():
    source = MockOscDatagramSource(OSError("OSC source unavailable"))
    provider = OscHeartRateProvider(source)

    provider.start(lambda _reading: None)

    assert provider.get_status().state is ProviderState.ERROR
    assert "OSC source unavailable" in provider.get_status().message


def test_provider_rejects_duplicate_start():
    source = MockOscDatagramSource()
    provider = OscHeartRateProvider(source)
    provider.start(lambda _reading: None)

    with pytest.raises(RuntimeError, match="already started"):
        provider.start(lambda _reading: None)

    provider.stop()
