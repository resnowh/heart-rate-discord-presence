"""Toolkit-independent application composition helpers."""

from __future__ import annotations

import logging

from heart_rate_presence.config import AppConfig
from heart_rate_presence.localization import (
    Translator,
    resolve_output_language,
    resolve_ui_language,
)
from heart_rate_presence.presence.base import DiscordPresenceClient
from heart_rate_presence.presence.discord_rpc import DiscordRpcPresenceClient
from heart_rate_presence.presence.mock import MockDiscordPresenceClient

LOGGER = logging.getLogger(__name__)


def configured_languages(config: AppConfig) -> tuple[str, str]:
    """Return resolved GUI and Discord output languages."""

    ui_language = resolve_ui_language(config.language)
    output_language = resolve_output_language(
        config.discord_output_language,
        ui_language,
    )
    return ui_language, output_language


def create_presence_client(config: AppConfig) -> tuple[DiscordPresenceClient, bool]:
    """Create the configured adapter and report the effective Mock mode."""

    effective_mock_mode = config.mock_mode or not config.discord_client_id.strip()
    if effective_mock_mode:
        if not config.mock_mode and not config.discord_client_id.strip():
            LOGGER.warning("Discord Client ID is missing; falling back to Mock mode")
        return MockDiscordPresenceClient(), True

    _, output_language = configured_languages(config)
    return (
        DiscordRpcPresenceClient(
            config.discord_client_id,
            translator=Translator(output_language),
        ),
        False,
    )

