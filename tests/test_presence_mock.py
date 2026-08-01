import pytest

from heart_rate_presence.presence.mock import MockDiscordPresenceClient


def test_mock_presence_records_update_and_clear():
    presence = MockDiscordPresenceClient()
    presence.connect()

    presence.update_heart_rate(78)
    assert presence.current_bpm == 78
    assert presence.updates == [78]

    presence.clear()
    assert presence.current_bpm is None
    assert presence.clear_count == 1


def test_mock_presence_requires_connection():
    presence = MockDiscordPresenceClient()

    with pytest.raises(RuntimeError, match="not connected"):
        presence.update_heart_rate(78)


def test_mock_presence_close_releases_connection():
    presence = MockDiscordPresenceClient()
    presence.connect()

    presence.close()

    assert presence.closed is True
    assert presence.connected is False
