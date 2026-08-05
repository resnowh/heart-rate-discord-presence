"""Production PySide6 application composition for the selected Provider."""

from __future__ import annotations

import argparse
import logging
import sys

from PySide6.QtCore import QLocale, Qt
from PySide6.QtWidgets import QApplication

from heart_rate_presence.composition import (
    configured_languages,
    create_runtime_bundle,
)
from heart_rate_presence.config import AppConfig, JsonConfigStore
from heart_rate_presence.logging_config import configure_logging
from heart_rate_presence.portable_storage import (
    PortableStorageError,
    migrate_legacy_data,
    migration_required,
    prepare_portable_storage,
    storage_layout,
)
from heart_rate_presence.providers.ble_devices import BleakDeviceScanner
from heart_rate_presence.runtime_settings import RuntimeSettingsManager
from heart_rate_presence.ui_qt.main_window import MainWindow
from heart_rate_presence.ui_qt.migration_dialog import (
    choose_legacy_migration,
    show_storage_error,
)
from heart_rate_presence.ui_qt.presenter import QtMainPresenter
from heart_rate_presence.ui_qt.theme import ThemeMode, apply_theme
from heart_rate_presence.ui_qt.tray import create_tray

LOGGER = logging.getLogger(__name__)


def _arguments(argv: list[str]) -> tuple[argparse.Namespace, list[str]]:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--developer-mode", action="store_true")
    return parser.parse_known_args(argv)


def _load_or_create_config(store: JsonConfigStore) -> AppConfig:
    """Load portable configuration and materialize defaults on first start."""

    config = store.load()
    if not store.path.exists():
        store.save(config)
    return config


def main() -> int:
    """Compose the configured Provider-to-Discord core with Qt presentation."""

    arguments, qt_arguments = _arguments(sys.argv[1:])
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication([sys.argv[0], *qt_arguments])
    app.setApplicationName("Heart Rate Discord Presence")
    app.setQuitOnLastWindowClosed(False)
    locale_name = QLocale.system().name()
    startup_language = (
        "zh-CN"
        if locale_name.startswith("zh")
        else "ja"
        if locale_name.startswith("ja")
        else "en"
    )
    layout = storage_layout()
    try:
        prepare_portable_storage(layout)
    except PortableStorageError:
        show_storage_error(startup_language)
        return 2
    configure_logging(layout.logs)
    if migration_required(layout):
        choice = choose_legacy_migration(startup_language)
        if choice is None:
            return 1
        try:
            migrate_legacy_data(layout, choice)
        except PortableStorageError as exc:
            LOGGER.exception("Could not migrate legacy application data")
            show_storage_error(
                startup_language,
                detail=str(exc),
                migration=True,
            )
            return 3

    config_store = JsonConfigStore(layout.config)
    config = _load_or_create_config(config_store)
    ui_language, _ = configured_languages(config)
    bundle = create_runtime_bundle(config)
    settings_manager = RuntimeSettingsManager(
        config,
        bundle.runtime,
        effective_mock_mode=bundle.effective_mock_mode,
        store=config_store,
        runtime_factory=create_runtime_bundle,
    )
    apply_theme(app, ThemeMode(config.theme))

    presenter = QtMainPresenter(
        app,
        bundle.runtime,
        language=ui_language,
        mock_mode=bundle.effective_mock_mode,
        clear_presence_on_exit=config.clear_presence_on_exit,
        config=config,
        settings_manager=settings_manager,
        ble_scanner=BleakDeviceScanner(),
        developer_mode=arguments.developer_mode,
    )
    window = MainWindow(presenter, language=ui_language)
    presenter.bind(window)
    tray = create_tray(
        app,
        window,
        config=lambda: presenter.current_config,
        suppress_notice=presenter.suppress_tray_close_notice,
        language=ui_language,
    )
    window.set_close_handler(tray.handle_close)
    window.language_changed.connect(tray.retranslate)
    app.aboutToQuit.connect(presenter.shutdown)
    app.aboutToQuit.connect(tray.hide)
    window.show()
    LOGGER.info(
        "Qt application started; provider=%s mock_mode=%s language=%s developer_mode=%s",
        bundle.runtime.provider.source_id,
        bundle.effective_mock_mode,
        ui_language,
        arguments.developer_mode,
    )
    exit_code = app.exec()
    LOGGER.info("Qt application stopped")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
