import json

import pytest

from heart_rate_presence.config import AppConfig, load_config


def test_missing_config_uses_safe_defaults(tmp_path):
    assert load_config(tmp_path / "missing.json") == AppConfig()


def test_damaged_config_uses_safe_defaults(tmp_path, caplog):
    path = tmp_path / "config.json"
    path.write_text("{broken", encoding="utf-8")

    assert load_config(path) == AppConfig()
    assert "using safe defaults" in caplog.text


def test_missing_fields_are_filled_from_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"mock_mode": False}), encoding="utf-8")

    loaded = load_config(path)

    assert loaded.mock_mode is False
    assert loaded.minimum_bpm == 0
    assert loaded.maximum_bpm == 300
    assert loaded.discord_client_id == ""
    assert loaded.language == "auto"
    assert loaded.discord_output_language == "follow_ui"
    assert loaded.selected_provider == "ble-standard"
    assert loaded.osc_compatibility_enabled is False
    assert loaded.osc_listen_host == "127.0.0.1"
    assert loaded.osc_listen_port == 9011
    assert loaded.osc_relay_enabled is True
    assert loaded.osc_relay_port == 9000


def test_invalid_field_type_uses_safe_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"minimum_bpm": "0"}), encoding="utf-8")

    assert load_config(path) == AppConfig()


def test_localization_fields_are_loaded(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "language": "ja",
                "discord_output_language": "zh-CN",
                "selected_provider": "manual",
            }
        ),
        encoding="utf-8",
    )

    loaded = load_config(path)

    assert loaded.language == "ja"
    assert loaded.discord_output_language == "zh-CN"


def test_unavailable_provider_uses_safe_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps({"selected_provider": "bluetooth"}),
        encoding="utf-8",
    )

    assert load_config(path) == AppConfig()


def test_osc_compatibility_configuration_is_loaded(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "selected_provider": "osc-heart-rate2osc",
                "osc_compatibility_enabled": True,
                "osc_listen_host": "127.0.0.2",
                "osc_listen_port": 19011,
                "osc_relay_enabled": False,
                "osc_relay_host": "127.0.0.3",
                "osc_relay_port": 19000,
                "osc_value_path": "/heart/value",
                "osc_connection_path": "/heart/connected",
            }
        ),
        encoding="utf-8",
    )

    loaded = load_config(path)

    assert loaded.selected_provider == "osc-heart-rate2osc"
    assert loaded.osc_compatibility_enabled is True
    assert loaded.osc_listen_host == "127.0.0.2"
    assert loaded.osc_listen_port == 19011
    assert loaded.osc_relay_enabled is False
    assert loaded.osc_relay_host == "127.0.0.3"
    assert loaded.osc_relay_port == 19000
    assert loaded.osc_value_path == "/heart/value"
    assert loaded.osc_connection_path == "/heart/connected"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("osc_compatibility_enabled", "true"),
        ("osc_listen_host", "0.0.0.0"),
        ("osc_listen_host", "localhost"),
        ("osc_listen_port", 0),
        ("osc_listen_port", True),
        ("osc_relay_enabled", 1),
        ("osc_relay_host", "192.168.1.2"),
        ("osc_relay_port", 65_536),
        ("osc_value_path", "heart/value"),
        ("osc_connection_path", ""),
    ],
)
def test_invalid_osc_configuration_uses_safe_defaults(tmp_path, field, value):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({field: value}), encoding="utf-8")

    assert load_config(path) == AppConfig()


def test_matching_osc_paths_use_safe_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "osc_value_path": "/heart",
                "osc_connection_path": "/heart",
            }
        ),
        encoding="utf-8",
    )

    assert load_config(path) == AppConfig()
