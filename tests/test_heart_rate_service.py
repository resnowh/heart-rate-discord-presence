import pytest

from heart_rate_presence.models import ConnectionState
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


@pytest.mark.parametrize(("raw", "expected"), [(30, 30), ("78", 78), (240, 240)])
def test_valid_bpm_values_are_sent(service_parts, raw, expected):
    service, provider, presence = service_parts

    result = service.update_heart_rate(raw)

    assert result.ok is True
    assert result.bpm == expected
    assert provider.get_latest() == expected
    assert presence.current_bpm == expected


@pytest.mark.parametrize("raw", [29, 241, "", "words", "78.5", 78.5, None])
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
    assert presence.current_bpm is None


class FailingPresence:
    def connect(self):
        return None

    def update_heart_rate(self, bpm):
        raise OSError("simulated RPC failure")

    def clear(self):
        raise OSError("simulated RPC failure")

    def close(self):
        raise OSError("simulated RPC failure")


def test_adapter_exception_does_not_escape_service():
    provider = ManualHeartRateProvider()
    service = HeartRateService(provider, FailingPresence())
    assert service.connect().connection_state is ConnectionState.CONNECTED

    update_result = service.update_heart_rate(78)
    clear_result = service.clear()
    service.close()

    assert update_result.ok is False
    assert "simulated RPC failure" in update_result.message
    assert clear_result.ok is False
    assert provider.get_latest() is None
    assert service.connection_state is ConnectionState.DISCONNECTED


def test_connection_exception_does_not_escape_service():
    class ConnectionFailure(FailingPresence):
        def connect(self):
            raise FileNotFoundError("Discord IPC not found")

    service = HeartRateService(ManualHeartRateProvider(), ConnectionFailure())

    result = service.connect()

    assert result.ok is False
    assert result.connection_state is ConnectionState.DISCONNECTED
