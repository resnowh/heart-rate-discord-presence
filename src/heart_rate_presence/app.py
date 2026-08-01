"""Application composition root."""

from __future__ import annotations

import logging
import tkinter as tk

from heart_rate_presence.composition import (
    configured_languages,
    create_presence_client,
)
from heart_rate_presence.config import load_config
from heart_rate_presence.localization import Translator
from heart_rate_presence.logging_config import configure_logging
from heart_rate_presence.providers.manual import ManualHeartRateProvider
from heart_rate_presence.services.heart_rate_service import HeartRateService
from heart_rate_presence.ui.main_window import MainWindow

LOGGER = logging.getLogger(__name__)

def run() -> None:
    """Load configuration, compose dependencies, and run Tkinter."""

    configure_logging()
    config = load_config()
    ui_language, _ = configured_languages(config)
    ui_translator = Translator(ui_language)
    presence, effective_mock_mode = create_presence_client(config)
    provider = ManualHeartRateProvider()
    service = HeartRateService(
        provider,
        presence,
        minimum_bpm=config.minimum_bpm,
        maximum_bpm=config.maximum_bpm,
        mock_mode=effective_mock_mode,
        translator=ui_translator,
    )

    root = tk.Tk()
    MainWindow(
        root,
        service,
        translator=ui_translator,
        clear_presence_on_exit=config.clear_presence_on_exit,
    )
    LOGGER.info(
        "Application started; mock_mode=%s ui_language=%s",
        effective_mock_mode,
        ui_language,
    )
    root.mainloop()
    LOGGER.info("Application stopped")
