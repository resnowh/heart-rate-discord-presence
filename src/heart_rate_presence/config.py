"""JSON configuration with safe defaults."""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, fields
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
    selected_provider: str = "manual"

    def __post_init__(self) -> None:
        if isinstance(self.minimum_bpm, bool) or not isinstance(self.minimum_bpm, int):
            raise ValueError("minimum_bpm must be an integer")
        if isinstance(self.maximum_bpm, bool) or not isinstance(self.maximum_bpm, int):
            raise ValueError("maximum_bpm must be an integer")
        if self.minimum_bpm >= self.maximum_bpm:
            raise ValueError("minimum_bpm must be less than maximum_bpm")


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
    if values["selected_provider"] != "manual":
        raise ValueError("only the manual provider is available in this version")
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
