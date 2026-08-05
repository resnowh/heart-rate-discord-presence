import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QApplication, QMainWindow

from heart_rate_presence.config import AppConfig
from heart_rate_presence.ui_qt.tray import TrayController


def _tray(config: AppConfig, suppressed: list[bool]):
    app = QApplication.instance() or QApplication([])
    window = QMainWindow()
    controller = TrayController(
        app,
        window,
        config=lambda: config,
        suppress_notice=lambda: suppressed.append(True),
        language="en",
    )
    return app, window, controller


def test_close_minimizes_without_interrupting_runtime_when_notice_is_hidden():
    app, window, tray = _tray(
        AppConfig(show_tray_close_notice=False),
        [],
    )
    window.show()
    event = QCloseEvent()

    tray.handle_close(event)
    app.processEvents()

    assert not event.isAccepted()
    assert not window.isVisible()


def test_close_notice_can_suppress_future_notice_without_forcing_exit():
    suppressed = []
    app, window, tray = _tray(AppConfig(), suppressed)
    tray.confirm_close_to_tray = lambda: ("minimize", True)
    event = QCloseEvent()

    tray.handle_close(event)
    app.processEvents()

    assert not event.isAccepted()
    assert suppressed == [True]


def test_close_can_exit_and_tray_actions_retranslate():
    _app, _window, tray = _tray(AppConfig(), [])
    tray.confirm_close_to_tray = lambda: ("exit", False)
    event = QCloseEvent()

    tray.handle_close(event)
    assert event.isAccepted()

    tray.retranslate("ja")
    assert tray.show_action.text() == "メイン画面を表示"
    assert tray.exit_action.text() == "終了"
