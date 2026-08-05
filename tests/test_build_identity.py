from heart_rate_presence import build_identity
from heart_rate_presence.config import (
    AppConfig,
    JsonConfigStore,
    read_config_strict,
    with_official_client_id,
)
from heart_rate_presence.ui_qt.application import (
    _arguments,
    _load_or_create_config,
)


def test_source_checkout_without_official_id_returns_empty(monkeypatch):
    monkeypatch.setattr(build_identity, "OFFICIAL_DISCORD_CLIENT_ID", "")

    assert build_identity.official_discord_client_id() == ""


def test_invalid_official_id_is_rejected(monkeypatch):
    monkeypatch.setattr(build_identity, "OFFICIAL_DISCORD_CLIENT_ID", "not-an-id")

    assert build_identity.official_discord_client_id() == ""


def test_config_store_replaces_user_override_with_official_id(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        build_identity,
        "OFFICIAL_DISCORD_CLIENT_ID",
        "123456789012345678",
    )
    store = JsonConfigStore(tmp_path / "config.json")

    store.save(AppConfig(discord_client_id="999999999999999999"))

    assert read_config_strict(store.path).discord_client_id == "123456789012345678"
    assert store.load().discord_client_id == "123456789012345678"


def test_developer_mode_argument_is_removed_from_qt_arguments():
    arguments, remaining = _arguments(
        ["--developer-mode", "-platform", "offscreen"]
    )

    assert arguments.developer_mode is True
    assert remaining == ["-platform", "offscreen"]


def test_first_start_materializes_safe_portable_config(tmp_path):
    store = JsonConfigStore(tmp_path / "data" / "config.json")

    config = _load_or_create_config(store)

    expected = with_official_client_id(AppConfig())

    assert config == expected
    assert store.path.exists()
    assert read_config_strict(store.path) == expected
