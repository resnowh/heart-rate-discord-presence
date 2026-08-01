from threading import Event

from heart_rate_presence.presence.mock import MockDiscordPresenceClient
from heart_rate_presence.providers.ble_standard import StandardBleHeartRateProvider
from heart_rate_presence.services.heart_rate_service import HeartRateService


class OneReadingTransport:
    def __init__(self, bpm):
        self.bpm = bpm
        self.delivered = Event()

    def run(
        self,
        *,
        on_connected,
        on_payload,
        on_disconnected,
        stop_event,
    ):
        on_connected("Xiaomi Smart Band 10 test")
        on_payload(bytes([0, self.bpm]))
        self.delivered.set()
        stop_event.wait(timeout=2)


class ReadingThenDisconnectTransport:
    def __init__(self, bpm):
        self.bpm = bpm
        self.disconnected = Event()

    def run(
        self,
        *,
        on_connected,
        on_payload,
        on_disconnected,
        stop_event,
    ):
        on_connected("Xiaomi Smart Band 10 test")
        on_payload(bytes([0, self.bpm]))
        on_disconnected("Device disconnected")
        self.disconnected.set()


def test_ble_provider_to_service_to_output_chain():
    transport = OneReadingTransport(73)
    provider = StandardBleHeartRateProvider(transport)
    presence = MockDiscordPresenceClient()
    service = HeartRateService(provider, presence, mock_mode=True)

    assert service.connect().ok
    assert transport.delivered.wait(timeout=1)

    assert service.latest_reading is not None
    assert service.latest_reading.bpm == 73
    assert service.latest_reading.source_id == "ble-standard"
    assert presence.current_bpm == 73
    assert presence.updates == [73]
    service.close()


def test_disconnect_clears_presence_and_does_not_keep_current_bpm():
    transport = ReadingThenDisconnectTransport(88)
    provider = StandardBleHeartRateProvider(transport)
    presence = MockDiscordPresenceClient()
    service = HeartRateService(provider, presence, mock_mode=True)

    assert service.connect().ok
    assert transport.disconnected.wait(timeout=1)

    assert service.latest_reading is None
    assert provider.get_latest() is None
    assert presence.current_bpm is None
    assert presence.updates == [88]
    assert presence.clear_count == 1
    service.close()
