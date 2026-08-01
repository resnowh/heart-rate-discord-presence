from heart_rate_presence.models import ProviderState
from heart_rate_presence.providers.manual import ManualHeartRateProvider


def test_manual_provider_starts_empty_and_holds_latest_reading():
    provider = ManualHeartRateProvider()
    received = []

    assert provider.get_latest() is None
    assert provider.get_status().state is ProviderState.STOPPED

    provider.start(received.append)
    reading = provider.submit_bpm(78)

    assert provider.get_latest() == reading
    assert reading.bpm == 78
    assert reading.source_id == "manual"
    assert received == [reading]
    assert provider.get_status().state is ProviderState.CONNECTED

    provider.clear()
    assert provider.get_latest() is None

    provider.stop()
    assert provider.get_status().state is ProviderState.STOPPED
