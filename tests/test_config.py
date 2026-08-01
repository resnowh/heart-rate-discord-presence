import json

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
    assert loaded.minimum_bpm == 30
    assert loaded.maximum_bpm == 240
    assert loaded.discord_client_id == ""


def test_invalid_field_type_uses_safe_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"minimum_bpm": "30"}), encoding="utf-8")

    assert load_config(path) == AppConfig()
