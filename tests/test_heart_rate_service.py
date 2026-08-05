from time import monotonic, sleep

import pytest

from heart_rate_presence.coordinators import InMemorySourceCoordinator
from heart_rate_presence.models import (
    ConnectionState,
    HeartRateReading,
    ProviderState,
    ProviderStatus,
)
from heart_rate_presence.presence.mock import MockDiscordPresenceClient
from heart_rate_presence.providers.manual import ManualHeartRateProvider
from heart_rate_presence.services.heart_rate_service import HeartRateService


@pytest.fixture
def service_parts():
    provider = ManualHeartRateProvider()
    presence = MockDiscordPresenceClient()
    service = HeartRateService(provider, presence, mock_mode=True)
    assert service.connect().ok
    return service, provider, presence


@pytest.mark.parametrize(("raw", "expected"), [(0, 0), ("80", 80), (300, 300)])
def test_valid_bpm_values_are_sent(service_parts, raw, expected):
    service, provider, presence = service_parts

    result = service.update_heart_rate(raw)

    assert result.ok is True
    assert result.bpm == expected
    assert result.reading is not None
    assert result.reading.bpm == expected
    assert result.reading.source_id == "manual"
    assert provider.get_latest() == result.reading
    assert service.latest_reading == result.reading
    assert presence.current_bpm == expected
    assert presence.updates == [expected]


@pytest.mark.parametrize("raw", [-1, 301, "", "words", "80.5", 80.5, None])
def test_invalid_bpm_values_are_not_sent(service_parts, raw):
    service, provider, presence = service_parts

    result = service.update_heart_rate(raw)

    assert result.ok is False
    assert provider.get_latest() is None
    assert presence.updates == []


def test_clear_resets_provider_and_presence(service_parts):
    service, provider, presence = service_parts
    assert service.update_heart_rate(78).ok

    result = service.clear()

    assert result.ok is True
    assert provider.get_latest() is None
    assert service.latest_reading is None
    assert presence.current_bpm is None


class FailingOutput:
    def start(self):
        return None

    def publish(self, reading):
        raise OSError("simulated RPC failure")

    def clear(self):
        raise OSError("simulated RPC failure")

    def stop(self):
        raise OSError("simulated RPC failure")


def test_output_exception_does_not_escape_service():
    provider = ManualHeartRateProvider()
    service = HeartRateService(provider, FailingOutput())
    assert service.connect().connection_state is ConnectionState.CONNECTED

    update_result = service.update_heart_rate(78)
    clear_result = service.clear()
    service.close()

    assert update_result.ok is False
    assert "simulated RPC failure" in update_result.message
    assert clear_result.ok is False
    assert service.connection_state is ConnectionState.DISCONNECTED


def test_connection_exception_does_not_escape_service():
    class ConnectionFailure(FailingOutput):
        def start(self):
            raise FileNotFoundError("Discord IPC not found")

    service = HeartRateService(ManualHeartRateProvider(), ConnectionFailure())

    result = service.connect()

    assert result.ok is False
    assert result.connection_state is ConnectionState.DISCONNECTED


class StreamingProvider:
    source_id = "ble-standard"

    def __init__(self):
        self.callback = None
        self.latest = None
        self.started = False

    def start(self, on_reading):
        self.callback = on_reading
        self.started = True

    def stop(self):
        self.started = False

    def get_latest(self):
        return self.latest

    def get_status(self):
        state = ProviderState.CONNECTED if self.started else ProviderState.STOPPED
        return ProviderStatus(self.source_id, state)

    def emit(self, bpm):
        reading = HeartRateReading.now(
            bpm,
            source_id=self.source_id,
            source_name="Xiaomi Smart Band 10",
        )
        self.latest = reading
        assert self.callback is not None
        self.callback(reading)
        return reading


def test_automatic_provider_reading_is_published():
    provider = StreamingProvider()
    presence = MockDiscordPresenceClient()
    service = HeartRateService(provider, presence, mock_mode=True)
    assert service.connect().ok

    reading = provider.emit(74)

    assert service.latest_reading == reading
    assert presence.updates == [74]
    assert presence.current_bpm == 74
    service.close()


def test_out_of_range_automatic_reading_is_rejected(caplog):
    provider = StreamingProvider()
    presence = MockDiscordPresenceClient()
    service = HeartRateService(provider, presence, mock_mode=True)
    assert service.connect().ok

    provider.emit(301)

    assert service.latest_reading is None
    assert presence.updates == []
    assert "Rejected out-of-range" in caplog.text
    service.close()


def test_automatic_output_failure_is_contained():
    provider = StreamingProvider()
    service = HeartRateService(provider, FailingOutput())
    assert service.connect().ok

    provider.emit(75)

    assert service.connection_state is ConnectionState.DISCONNECTED
    assert service.latest_reading is not None
    assert service.latest_reading.bpm == 75
    service.close()


def test_manual_update_is_rejected_for_streaming_provider():
    provider = StreamingProvider()
    presence = MockDiscordPresenceClient()
    service = HeartRateService(provider, presence, mock_mode=True)
    assert service.connect().ok

    result = service.update_heart_rate(80)

    assert result.ok is False
    assert "does not accept manual input" in result.message
    assert presence.updates == []
    service.close()


def test_manual_override_blocks_device_route_until_restored():
    provider = StreamingProvider()
    presence = MockDiscordPresenceClient()
    coordinator = InMemorySourceCoordinator(
        selected_source_id=provider.source_id
    )
    service = HeartRateService(
        provider,
        presence,
        coordinator=coordinator,
        mock_mode=True,
    )
    assert service.connect().ok
    coordinator.begin_manual_override(80)

    provider.emit(76)

    assert presence.updates == []
    assert coordinator.get_monitored_reading().bpm == 76

    coordinator.end_manual_override()
    provider.emit(77)

    assert presence.updates == [77]
    service.close()


def test_service_manual_takeover_keeps_device_monitoring_and_restores_latest():
    provider = StreamingProvider()
    presence = MockDiscordPresenceClient()
    service = HeartRateService(provider, presence, mock_mode=True)
    assert service.connect().ok
    provider.emit(70)

    begin_result = service.begin_manual_override()
    provider.emit(71)

    assert begin_result.ok is True
    assert begin_result.bpm == 80
    assert begin_result.reading is not None
    assert begin_result.reading.source_id == "manual"
    assert service.manual_override_active is True
    assert service.latest_reading is not None
    assert service.latest_reading.bpm == 71
    assert presence.updates == [70, 80]

    update_result = service.update_manual_override(90)
    end_result = service.end_manual_override()

    assert update_result.ok is True
    assert presence.updates == [70, 80, 90, 71]
    assert end_result.bpm == 71
    assert service.manual_override_active is False
    service.close()


def test_manual_takeover_survives_device_stale_then_closes_to_empty_output():
    provider = StreamingProvider()
    presence = MockDiscordPresenceClient()
    service = HeartRateService(
        provider,
        presence,
        mock_mode=True,
        stale_timeout_seconds=0.02,
    )
    assert service.connect().ok
    provider.emit(74)
    assert service.begin_manual_override(80).ok

    assert _wait_until(lambda: service.reading_stale)

    assert presence.current_bpm == 80
    assert presence.updates == [74, 80]
    end_result = service.end_manual_override()
    assert end_result.ok is True
    assert end_result.bpm is None
    assert presence.current_bpm is None
    assert presence.clear_count == 1
    service.close()


def test_invalid_manual_override_value_is_not_published():
    provider = StreamingProvider()
    presence = MockDiscordPresenceClient()
    service = HeartRateService(provider, presence, mock_mode=True)
    assert service.connect().ok

    result = service.begin_manual_override("301")

    assert result.ok is False
    assert service.manual_override_active is False
    assert presence.updates == []
    service.close()


def test_clear_works_for_provider_without_clear_method():
    provider = StreamingProvider()
    presence = MockDiscordPresenceClient()
    service = HeartRateService(provider, presence, mock_mode=True)
    assert service.connect().ok
    provider.emit(76)

    result = service.clear()

    assert result.ok is True
    assert service.latest_reading is None
    assert presence.current_bpm is None
    assert service.pause_output().ok
    resume_result = service.resume_output()
    assert resume_result.ok is True
    assert resume_result.bpm is None
    assert presence.updates == [76]
    service.close()


def test_pause_keeps_monitoring_and_resume_publishes_latest():
    provider = StreamingProvider()
    presence = MockDiscordPresenceClient()
    service = HeartRateService(provider, presence, mock_mode=True)
    assert service.connect().ok
    provider.emit(70)

    pause_result = service.pause_output()
    provider.emit(71)
    provider.emit(72)

    assert pause_result.ok is True
    assert service.output_paused is True
    assert service.latest_reading.bpm == 72
    assert presence.current_bpm is None
    assert presence.updates == [70]

    resume_result = service.resume_output()

    assert resume_result.ok is True
    assert resume_result.bpm == 72
    assert service.output_paused is False
    assert presence.current_bpm == 72
    assert presence.updates == [70, 72]
    service.close()


def test_initial_pause_prevents_publish_during_runtime_startup():
    provider = StreamingProvider()
    presence = MockDiscordPresenceClient()
    service = HeartRateService(
        provider,
        presence,
        mock_mode=True,
        initial_output_paused=True,
    )

    assert service.connect().ok
    reading = provider.emit(72)

    assert service.output_paused is True
    assert service.latest_reading == reading
    assert presence.updates == []
    service.close()


def test_manual_update_during_pause_does_not_resume_output(service_parts):
    service, provider, presence = service_parts
    assert service.update_heart_rate(80).ok
    assert service.pause_output().ok

    update_result = service.update_heart_rate(81)

    assert update_result.ok is True
    assert provider.get_latest().bpm == 81
    assert service.output_paused is True
    assert presence.current_bpm is None
    assert presence.updates == [80]

    assert service.resume_output().bpm == 81
    assert presence.updates == [80, 81]


def _wait_until(predicate, timeout=1.0):
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        if predicate():
            return True
        sleep(0.001)
    return False


def test_automatic_reading_becomes_stale_and_clears_presence():
    provider = StreamingProvider()
    presence = MockDiscordPresenceClient()
    service = HeartRateService(
        provider,
        presence,
        mock_mode=True,
        stale_timeout_seconds=0.02,
    )
    assert service.connect().ok

    provider.emit(0)

    assert presence.current_bpm == 0
    assert service.reading_stale is False
    assert _wait_until(lambda: service.reading_stale)
    assert service.latest_reading is None
    assert presence.current_bpm is None
    assert presence.clear_count == 1
    service.close()


def test_new_reading_resets_stale_timer():
    provider = StreamingProvider()
    presence = MockDiscordPresenceClient()
    service = HeartRateService(
        provider,
        presence,
        mock_mode=True,
        stale_timeout_seconds=0.08,
    )
    assert service.connect().ok
    provider.emit(70)
    sleep(0.04)

    provider.emit(71)
    sleep(0.05)

    assert service.reading_stale is False
    assert service.latest_reading is not None
    assert service.latest_reading.bpm == 71
    assert _wait_until(lambda: service.reading_stale)
    service.close()


def test_resume_after_stale_does_not_republish_expired_reading():
    provider = StreamingProvider()
    presence = MockDiscordPresenceClient()
    service = HeartRateService(
        provider,
        presence,
        mock_mode=True,
        stale_timeout_seconds=0.02,
    )
    assert service.connect().ok
    provider.emit(73)
    assert service.pause_output().ok
    assert _wait_until(lambda: service.reading_stale)

    result = service.resume_output()

    assert result.ok is True
    assert result.bpm is None
    assert presence.updates == [73]
    assert presence.current_bpm is None
    service.close()


def test_manual_input_does_not_expire_as_device_telemetry():
    provider = ManualHeartRateProvider()
    presence = MockDiscordPresenceClient()
    service = HeartRateService(
        provider,
        presence,
        mock_mode=True,
        stale_timeout_seconds=0.01,
    )
    assert service.connect().ok

    assert service.update_heart_rate(80).ok
    sleep(0.03)

    assert service.reading_stale is False
    assert service.latest_reading is not None
    assert service.latest_reading.bpm == 80
    assert presence.current_bpm == 80
    service.close()
