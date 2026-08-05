"""JSON configuration with safe defaults."""

from __future__ import annotations

import json
import logging
import os
import tempfile
from dataclasses import dataclass, fields, replace
from ipaddress import IPv4Address
from pathlib import Path
from typing import Any, Protocol

from heart_rate_presence.build_identity import official_discord_client_id

LOGGER = logging.getLogger(__name__)
APP_DIRECTORY_NAME = "HeartRateDiscordPresence"


class ConfigPersistenceError(RuntimeError):
    """Raised when a configuration transaction cannot complete safely."""


@dataclass(frozen=True, slots=True)
class AppConfig:
    """Validated application configuration."""

    discord_client_id: str = ""
    mock_mode: bool = True
    minimum_bpm: int = 0
    maximum_bpm: int = 300
    clear_presence_on_exit: bool = True
    language: str = "auto"
    discord_output_language: str = "follow_ui"
    theme: str = "system"
    close_to_tray: bool = True
    show_tray_close_notice: bool = True
    selected_provider: str = "ble-standard"
    ble_device_id: str = ""
    ble_device_name: str = ""
    osc_compatibility_enabled: bool = False
    osc_listen_host: str = "127.0.0.1"
    osc_listen_port: int = 9011
    osc_relay_enabled: bool = True
    osc_relay_host: str = "127.0.0.1"
    osc_relay_port: int = 9000
    osc_value_path: str = "/avatar/parameters/hrs/value"
    osc_connection_path: str = "/avatar/parameters/hrs/connection"

    def __post_init__(self) -> None:
        if isinstance(self.minimum_bpm, bool) or not isinstance(self.minimum_bpm, int):
            raise ValueError("minimum_bpm must be an integer")
        if isinstance(self.maximum_bpm, bool) or not isinstance(self.maximum_bpm, int):
            raise ValueError("maximum_bpm must be an integer")
        if self.minimum_bpm >= self.maximum_bpm:
            raise ValueError("minimum_bpm must be less than maximum_bpm")
        for field_name, value in (
            ("close_to_tray", self.close_to_tray),
            ("show_tray_close_notice", self.show_tray_close_notice),
            ("osc_compatibility_enabled", self.osc_compatibility_enabled),
            ("osc_relay_enabled", self.osc_relay_enabled),
        ):
            if not isinstance(value, bool):
                raise ValueError(f"{field_name} must be a boolean")
        for field_name, value in (
            ("osc_listen_port", self.osc_listen_port),
            ("osc_relay_port", self.osc_relay_port),
        ):
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{field_name} must be an integer")
            if not 1 <= value <= 65_535:
                raise ValueError(f"{field_name} must be between 1 and 65535")
        for field_name, value in (
            ("osc_listen_host", self.osc_listen_host),
            ("osc_relay_host", self.osc_relay_host),
        ):
            if not isinstance(value, str):
                raise ValueError(f"{field_name} must be a string")
            try:
                address = IPv4Address(value)
            except ValueError as exc:
                raise ValueError(
                    f"{field_name} must be an IPv4 loopback address"
                ) from exc
            if not address.is_loopback:
                raise ValueError(f"{field_name} must be an IPv4 loopback address")
        for field_name, value in (
            ("osc_value_path", self.osc_value_path),
            ("osc_connection_path", self.osc_connection_path),
        ):
            if not isinstance(value, str) or not value.startswith("/"):
                raise ValueError(f"{field_name} must be an OSC address")
        if self.osc_value_path == self.osc_connection_path:
            raise ValueError("OSC value and connection paths must be different")


def validate_config(config: AppConfig) -> None:
    """Validate cross-field rules that settings drafts may temporarily violate."""

    if config.ble_device_id and (
        len(config.ble_device_id) != 64
        or any(
            character not in "0123456789abcdef"
            for character in config.ble_device_id
        )
    ):
        raise ValueError("ble_device_id must be a lowercase SHA-256 value")
    if len(config.ble_device_name) > 80:
        raise ValueError("ble_device_name is too long")
    if (
        config.osc_relay_enabled
        and config.osc_listen_host == config.osc_relay_host
        and config.osc_listen_port == config.osc_relay_port
    ):
        raise ValueError("OSC listen and relay endpoints must be different")


def with_official_client_id(config: AppConfig) -> AppConfig:
    """Discard persisted user overrides and apply the public build identity."""

    return replace(
        config,
        discord_client_id=official_discord_client_id(),
    )


def app_data_directory() -> Path:
    """Return the per-user Windows data directory without creating it."""

    base = os.environ.get("APPDATA")
    if base:
        return Path(base) / APP_DIRECTORY_NAME
    return Path.home() / f".{APP_DIRECTORY_NAME}"


def default_config_path() -> Path:
    from heart_rate_presence.portable_storage import storage_layout

    return storage_layout().config


def _coerce_config(raw: dict[str, Any]) -> AppConfig:
    defaults = AppConfig()
    expected = {field.name for field in fields(AppConfig)}
    values = {name: raw.get(name, getattr(defaults, name)) for name in expected}

    if not isinstance(values["discord_client_id"], str):
        raise ValueError("discord_client_id must be a string")
    if not isinstance(values["mock_mode"], bool):
        raise ValueError("mock_mode must be a boolean")
    if not isinstance(values["clear_presence_on_exit"], bool):
        raise ValueError("clear_presence_on_exit must be a boolean")
    if not isinstance(values["close_to_tray"], bool):
        raise ValueError("close_to_tray must be a boolean")
    if not isinstance(values["show_tray_close_notice"], bool):
        raise ValueError("show_tray_close_notice must be a boolean")
    if values["language"] not in {"auto", "zh-CN", "en", "ja"}:
        raise ValueError("language must be auto, zh-CN, en, or ja")
    if values["discord_output_language"] not in {
        "follow_ui",
        "zh-CN",
        "en",
        "ja",
    }:
        raise ValueError(
            "discord_output_language must be follow_ui, zh-CN, en, or ja"
        )
    if values["theme"] not in {"system", "light", "dark"}:
        raise ValueError("theme must be system, light, or dark")
    if values["selected_provider"] not in {
        "manual",
        "ble-standard",
        "osc-heart-rate2osc",
    }:
        raise ValueError("selected_provider is not available")
    if not isinstance(values["ble_device_id"], str):
        raise ValueError("ble_device_id must be a string")
    if not isinstance(values["ble_device_name"], str):
        raise ValueError("ble_device_name must be a string")
    config = AppConfig(**values)
    validate_config(config)
    return config


def read_config_strict(path: Path) -> AppConfig:
    """Read one configuration and raise when any content is invalid."""

    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("configuration root must be a JSON object")
    return _coerce_config(raw)


def load_config(path: Path | None = None) -> AppConfig:
    """Load config, returning safe defaults for missing or invalid files."""

    config_path = path or default_config_path()
    if not config_path.exists():
        LOGGER.info("Configuration file not found; using safe defaults: %s", config_path)
        return AppConfig()

    try:
        return read_config_strict(config_path)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError) as exc:
        LOGGER.warning(
            "Could not load configuration; using safe defaults: %s",
            exc,
        )
        return AppConfig()


def _config_bytes(config: AppConfig) -> bytes:
    payload = {field.name: getattr(config, field.name) for field in fields(config)}
    text = json.dumps(
        payload,
        ensure_ascii=False,
        indent=2,
    )
    return f"{text}\n".encode()


def _write_temporary_file(destination: Path, data: bytes, label: str) -> Path:
    descriptor, temporary_name = tempfile.mkstemp(
        dir=destination.parent,
        prefix=f".{destination.name}.",
        suffix=f".{label}.tmp",
    )
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        return temporary_path
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise


def _restore_file(path: Path, original: bytes | None) -> None:
    if original is None:
        path.unlink(missing_ok=True)
        return
    if path.exists() and path.read_bytes() == original:
        return
    temporary = _write_temporary_file(path, original, "rollback")
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def save_config(config: AppConfig, path: Path | None = None) -> Path:
    """Validate and atomically save one configuration with one backup."""

    validate_config(config)
    config_path = path or default_config_path()
    backup_path = config_path.with_name(f"{config_path.name}.bak")
    original_config: bytes | None = None
    original_backup: bytes | None = None
    originals_captured = False
    candidate_path: Path | None = None
    backup_candidate_path: Path | None = None
    try:
        config_path.parent.mkdir(parents=True, exist_ok=True)
        original_config = config_path.read_bytes() if config_path.exists() else None
        original_backup = backup_path.read_bytes() if backup_path.exists() else None
        originals_captured = True

        current_valid = None
        if original_config is not None:
            try:
                current_valid = read_config_strict(config_path)
            except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError):
                LOGGER.warning(
                    "Existing configuration is invalid; preserving the last valid backup"
                )

        candidate_path = _write_temporary_file(
            config_path,
            _config_bytes(config),
            "candidate",
        )
        if read_config_strict(candidate_path) != config:
            raise ValueError("candidate configuration did not round-trip")

        if current_valid is not None and original_config is not None:
            backup_candidate_path = _write_temporary_file(
                backup_path,
                original_config,
                "candidate",
            )
            if read_config_strict(backup_candidate_path) != current_valid:
                raise ValueError("backup configuration did not round-trip")
            os.replace(backup_candidate_path, backup_path)
            backup_candidate_path = None

        os.replace(candidate_path, config_path)
        candidate_path = None
        if read_config_strict(config_path) != config:
            raise ValueError("saved configuration did not round-trip")
        LOGGER.info("Configuration saved successfully")
        return config_path
    except Exception as exc:
        if originals_captured:
            try:
                _restore_file(config_path, original_config)
                _restore_file(backup_path, original_backup)
            except Exception as rollback_exc:
                LOGGER.exception("Configuration save and rollback both failed")
                raise ConfigPersistenceError(
                    "Could not save configuration and could not restore prior files"
                ) from rollback_exc
        message = (
            "Could not save configuration; prior files were restored"
            if originals_captured
            else "Could not save configuration; no files were changed"
        )
        raise ConfigPersistenceError(message) from exc
    finally:
        if candidate_path is not None:
            candidate_path.unlink(missing_ok=True)
        if backup_candidate_path is not None:
            backup_candidate_path.unlink(missing_ok=True)


class ConfigStore(Protocol):
    """UI-independent configuration persistence boundary."""

    @property
    def path(self) -> Path:
        """Return the active configuration path."""

    def load(self) -> AppConfig:
        """Load validated configuration with safe fallback."""

    def save(self, config: AppConfig) -> Path:
        """Persist one validated configuration transaction."""


class JsonConfigStore:
    """JSON implementation of the configuration persistence boundary."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path or default_config_path()

    @property
    def path(self) -> Path:
        return self._path

    def load(self) -> AppConfig:
        return with_official_client_id(load_config(self._path))

    def save(self, config: AppConfig) -> Path:
        return save_config(with_official_client_id(config), self._path)
