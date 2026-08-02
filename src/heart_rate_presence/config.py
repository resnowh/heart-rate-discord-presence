"""JSON configuration with safe defaults."""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, fields
from ipaddress import IPv4Address
from pathlib import Path
from typing import Any

LOGGER = logging.getLogger(__name__)
APP_DIRECTORY_NAME = "HeartRateDiscordPresence"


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
    selected_provider: str = "ble-standard"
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


def app_data_directory() -> Path:
    """Return the per-user Windows data directory without creating it."""

    base = os.environ.get("APPDATA")
    if base:
        return Path(base) / APP_DIRECTORY_NAME
    return Path.home() / f".{APP_DIRECTORY_NAME}"


def default_config_path() -> Path:
    return app_data_directory() / "config.json"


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
    if values["selected_provider"] not in {
        "manual",
        "ble-standard",
        "osc-heart-rate2osc",
    }:
        raise ValueError("selected_provider is not available")
    return AppConfig(**values)


def load_config(path: Path | None = None) -> AppConfig:
    """Load config, returning safe defaults for missing or invalid files."""

    config_path = path or default_config_path()
    if not config_path.exists():
        LOGGER.info("Configuration file not found; using safe defaults: %s", config_path)
        return AppConfig()

    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("configuration root must be a JSON object")
        return _coerce_config(raw)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, TypeError) as exc:
        LOGGER.warning(
            "Could not load configuration; using safe defaults: %s",
            exc,
        )
        return AppConfig()
