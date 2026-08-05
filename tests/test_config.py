import json

import pytest

from heart_rate_presence import config as config_module
from heart_rate_presence.config import (
    AppConfig,
    ConfigPersistenceError,
    JsonConfigStore,
    load_config,
    save_config,
    with_official_client_id,
)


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
    assert loaded.theme == "system"
    assert loaded.close_to_tray is True
    assert loaded.show_tray_close_notice is True
    assert loaded.selected_provider == "ble-standard"
    assert loaded.ble_device_id == ""
    assert loaded.ble_device_name == ""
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
                "theme": "dark",
                "selected_provider": "manual",
            }
        ),
        encoding="utf-8",
    )

    loaded = load_config(path)

    assert loaded.language == "ja"
    assert loaded.discord_output_language == "zh-CN"
    assert loaded.theme == "dark"


def test_invalid_theme_uses_safe_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"theme": "neon"}), encoding="utf-8")

    assert load_config(path) == AppConfig()


@pytest.mark.parametrize(
    "field",
    ("close_to_tray", "show_tray_close_notice"),
)
def test_invalid_tray_boolean_uses_safe_defaults(tmp_path, field):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({field: "true"}), encoding="utf-8")

    assert load_config(path) == AppConfig()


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


def test_saved_ble_device_identity_is_loaded(tmp_path):
    path = tmp_path / "config.json"
    device_id = "a" * 64
    path.write_text(
        json.dumps(
            {
                "ble_device_id": device_id,
                "ble_device_name": "Xiaomi Smart Band 10",
            }
        ),
        encoding="utf-8",
    )

    loaded = load_config(path)

    assert loaded.ble_device_id == device_id
    assert loaded.ble_device_name == "Xiaomi Smart Band 10"


def test_raw_ble_address_is_rejected_from_config(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps({"ble_device_id": "AA:BB:CC:DD:EE:FF"}),
        encoding="utf-8",
    )

    assert load_config(path) == AppConfig()


def test_matching_osc_listen_and_relay_endpoints_use_safe_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "osc_listen_port": 9011,
                "osc_relay_enabled": True,
                "osc_relay_port": 9011,
            }
        ),
        encoding="utf-8",
    )

    assert load_config(path) == AppConfig()


def test_save_config_round_trips_all_fields_without_creating_first_backup(tmp_path):
    path = tmp_path / "config.json"
    config = AppConfig(
        mock_mode=False,
        discord_client_id="123456",
        language="ja",
        discord_output_language="zh-CN",
        selected_provider="osc-heart-rate2osc",
        osc_compatibility_enabled=True,
        osc_listen_port=19011,
        osc_relay_enabled=False,
        osc_relay_port=19000,
    )

    assert save_config(config, path) == path
    assert load_config(path) == config
    assert not (tmp_path / "config.json.bak").exists()
    assert list(tmp_path.glob("*.tmp")) == []


def test_save_config_keeps_only_the_immediately_previous_valid_backup(tmp_path):
    path = tmp_path / "config.json"
    first = AppConfig(language="en")
    second = AppConfig(language="ja")
    third = AppConfig(language="zh-CN")

    save_config(first, path)
    save_config(second, path)
    assert load_config(tmp_path / "config.json.bak") == first

    save_config(third, path)

    assert load_config(path) == third
    assert load_config(tmp_path / "config.json.bak") == second
    assert len(list(tmp_path.glob("config.json.bak*"))) == 1


def test_invalid_live_config_does_not_replace_last_valid_backup(tmp_path):
    path = tmp_path / "config.json"
    backup_path = tmp_path / "config.json.bak"
    path.write_text("{broken", encoding="utf-8")
    previous = AppConfig(language="en")
    save_config(previous, backup_path)
    original_backup = backup_path.read_bytes()

    replacement = AppConfig(language="ja")
    save_config(replacement, path)

    assert load_config(path) == replacement
    assert backup_path.read_bytes() == original_backup


def test_candidate_validation_failure_preserves_live_and_backup(
    tmp_path,
    monkeypatch,
):
    path = tmp_path / "config.json"
    save_config(AppConfig(language="en"), path)
    save_config(AppConfig(language="ja"), path)
    original_live = path.read_bytes()
    backup_path = tmp_path / "config.json.bak"
    original_backup = backup_path.read_bytes()
    strict_reader = config_module.read_config_strict

    def reject_candidate(candidate):
        if candidate.suffix == ".tmp":
            raise ValueError("simulated candidate validation failure")
        return strict_reader(candidate)

    monkeypatch.setattr(config_module, "read_config_strict", reject_candidate)

    with pytest.raises(ConfigPersistenceError, match="prior files were restored"):
        save_config(AppConfig(language="zh-CN"), path)

    assert path.read_bytes() == original_live
    assert backup_path.read_bytes() == original_backup
    assert list(tmp_path.glob("*.tmp")) == []


def test_post_replace_validation_failure_restores_live_and_backup(
    tmp_path,
    monkeypatch,
):
    path = tmp_path / "config.json"
    save_config(AppConfig(language="en"), path)
    save_config(AppConfig(language="ja"), path)
    original_live = path.read_bytes()
    backup_path = tmp_path / "config.json.bak"
    original_backup = backup_path.read_bytes()
    strict_reader = config_module.read_config_strict
    live_reads = 0

    def fail_second_live_read(candidate):
        nonlocal live_reads
        if candidate == path:
            live_reads += 1
            if live_reads == 2:
                raise ValueError("simulated post-replace validation failure")
        return strict_reader(candidate)

    monkeypatch.setattr(config_module, "read_config_strict", fail_second_live_read)

    with pytest.raises(ConfigPersistenceError, match="prior files were restored"):
        save_config(AppConfig(language="zh-CN"), path)

    assert path.read_bytes() == original_live
    assert backup_path.read_bytes() == original_backup
    assert list(tmp_path.glob("*.tmp")) == []


def test_json_config_store_uses_one_explicit_path(tmp_path):
    path = tmp_path / "settings" / "config.json"
    store = JsonConfigStore(path)
    config = AppConfig(language="ja")

    assert store.path == path
    assert store.save(config) == path
    assert store.load() == with_official_client_id(config)


def test_save_config_wraps_directory_creation_failure(tmp_path):
    blocked_parent = tmp_path / "not-a-directory"
    blocked_parent.write_text("file", encoding="utf-8")

    with pytest.raises(ConfigPersistenceError, match="no files were changed"):
        save_config(AppConfig(), blocked_parent / "config.json")
