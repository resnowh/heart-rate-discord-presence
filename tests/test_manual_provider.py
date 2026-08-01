from heart_rate_presence.providers.manual import ManualHeartRateProvider


def test_manual_provider_starts_empty_and_holds_latest_value():
    provider = ManualHeartRateProvider()

    assert provider.get_latest() is None
    provider.set_latest(78)
    assert provider.get_latest() == 78
    provider.set_latest(None)
    assert provider.get_latest() is None
