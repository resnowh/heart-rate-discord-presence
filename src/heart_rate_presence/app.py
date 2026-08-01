"""Application composition root."""

from __future__ import annotations

import logging
import tkinter as tk

from heart_rate_presence.config import AppConfig, load_config
from heart_rate_presence.logging_config import configure_logging
from heart_rate_presence.presence.base import DiscordPresenceClient
from heart_rate_presence.presence.discord_rpc import DiscordRpcPresenceClient
from heart_rate_presence.presence.mock import MockDiscordPresenceClient
from heart_rate_presence.providers.manual import ManualHeartRateProvider
from heart_rate_presence.services.heart_rate_service import HeartRateService
from heart_rate_presence.ui.main_window import MainWindow

LOGGER = logging.getLogger(__name__)


def create_presence_client(config: AppConfig) -> tuple[DiscordPresenceClient, bool]:
    """Create the configured adapter and report the effective Mock mode."""

    effective_mock_mode = config.mock_mode or not config.discord_client_id.strip()
    if effective_mock_mode:
        if not config.mock_mode and not config.discord_client_id.strip():
            LOGGER.warning("Discord Client ID is missing; falling back to Mock mode")
        return MockDiscordPresenceClient(), True
    return DiscordRpcPresenceClient(config.discord_client_id), False


def run() -> None:
    """Load configuration, compose dependencies, and run Tkinter."""

    configure_logging()
    config = load_config()
    presence, effective_mock_mode = create_presence_client(config)
    provider = ManualHeartRateProvider()
    service = HeartRateService(
        provider,
        presence,
        minimum_bpm=config.minimum_bpm,
        maximum_bpm=config.maximum_bpm,
        mock_mode=effective_mock_mode,
    )

    root = tk.Tk()
    MainWindow(
        root,
        service,
        clear_presence_on_exit=config.clear_presence_on_exit,
    )
    LOGGER.info("Application started; mock_mode=%s", effective_mock_mode)
    root.mainloop()
    LOGGER.info("Application stopped")
