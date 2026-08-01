"""Production PySide6 application composition for BLE heart-rate output."""

from __future__ import annotations

import logging
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from heart_rate_presence.composition import (
    configured_languages,
    create_presence_client,
)
from heart_rate_presence.config import load_config
from heart_rate_presence.localization import Translator
from heart_rate_presence.logging_config import configure_logging
from heart_rate_presence.outputs.serialized import SerializedHeartRateOutput
from heart_rate_presence.providers.ble_standard import StandardBleHeartRateProvider
from heart_rate_presence.providers.bleak_transport import BleakHeartRateTransport
from heart_rate_presence.services.heart_rate_service import HeartRateService
from heart_rate_presence.ui_qt.main_window import MainWindow
from heart_rate_presence.ui_qt.presenter import QtMainPresenter
from heart_rate_presence.ui_qt.theme import ThemeMode, apply_theme
from heart_rate_presence.ui_qt.tray import create_tray

LOGGER = logging.getLogger(__name__)


def main() -> int:
    """Compose the verified BLE-to-Discord core with the Qt presentation."""

    configure_logging()
    config = load_config()
    ui_language, _ = configured_languages(config)
    raw_output, effective_mock_mode = create_presence_client(config)
    provider = StandardBleHeartRateProvider(BleakHeartRateTransport())
    output = SerializedHeartRateOutput(raw_output)
    service = HeartRateService(
        provider,
        output,
        minimum_bpm=config.minimum_bpm,
        maximum_bpm=config.maximum_bpm,
        mock_mode=effective_mock_mode,
        translator=Translator(ui_language),
    )

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("Heart Rate Discord Presence")
    app.setQuitOnLastWindowClosed(False)
    apply_theme(app, ThemeMode.SYSTEM)

    presenter = QtMainPresenter(
        app,
        service,
        provider,
        language=ui_language,
        mock_mode=effective_mock_mode,
        clear_presence_on_exit=config.clear_presence_on_exit,
    )
    window = MainWindow(presenter, language=ui_language)
    presenter.bind(window)
    tray = create_tray(app, window)
    app.aboutToQuit.connect(presenter.shutdown)
    app.aboutToQuit.connect(tray.hide)
    window.show()
    LOGGER.info(
        "Qt application started; provider=ble-standard mock_mode=%s language=%s",
        effective_mock_mode,
        ui_language,
    )
    exit_code = app.exec()
    LOGGER.info("Qt application stopped")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
