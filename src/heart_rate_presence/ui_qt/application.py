"""Production PySide6 application composition for the selected Provider."""

from __future__ import annotations

import logging
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from heart_rate_presence.composition import (
    configured_languages,
    create_heart_rate_runtime,
    create_presence_client,
)
from heart_rate_presence.config import load_config
from heart_rate_presence.localization import Translator
from heart_rate_presence.logging_config import configure_logging
from heart_rate_presence.outputs.serialized import SerializedHeartRateOutput
from heart_rate_presence.ui_qt.main_window import MainWindow
from heart_rate_presence.ui_qt.presenter import QtMainPresenter
from heart_rate_presence.ui_qt.theme import ThemeMode, apply_theme
from heart_rate_presence.ui_qt.tray import create_tray

LOGGER = logging.getLogger(__name__)


def main() -> int:
    """Compose the configured Provider-to-Discord core with Qt presentation."""

    configure_logging()
    config = load_config()
    ui_language, _ = configured_languages(config)
    raw_output, effective_mock_mode = create_presence_client(config)
    output = SerializedHeartRateOutput(raw_output)
    runtime = create_heart_rate_runtime(
        config,
        output,
        effective_mock_mode=effective_mock_mode,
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
        runtime,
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
        "Qt application started; provider=%s mock_mode=%s language=%s",
        runtime.provider.source_id,
        effective_mock_mode,
        ui_language,
    )
    exit_code = app.exec()
    LOGGER.info("Qt application stopped")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
