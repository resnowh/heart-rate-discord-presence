from heart_rate_presence.app import configured_languages, create_presence_client
from heart_rate_presence.config import AppConfig
from heart_rate_presence.presence.discord_rpc import DiscordRpcPresenceClient
from heart_rate_presence.presence.mock import MockDiscordPresenceClient


def test_mock_mode_selects_mock_presence():
    presence, effective_mock = create_presence_client(AppConfig(mock_mode=True))

    assert isinstance(presence, MockDiscordPresenceClient)
    assert effective_mock is True


def test_missing_client_id_falls_back_to_mock():
    presence, effective_mock = create_presence_client(
        AppConfig(mock_mode=False, discord_client_id="")
    )

    assert isinstance(presence, MockDiscordPresenceClient)
    assert effective_mock is True


def test_real_mode_selects_rpc_adapter():
    presence, effective_mock = create_presence_client(
        AppConfig(mock_mode=False, discord_client_id="123")
    )

    assert isinstance(presence, DiscordRpcPresenceClient)
    assert effective_mock is False


def test_gui_and_discord_languages_can_differ():
    config = AppConfig(
        language="ja",
        discord_output_language="zh-CN",
    )

    assert configured_languages(config) == ("ja", "zh-CN")
