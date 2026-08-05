"""Presentation-only PySide6 main window."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from heart_rate_presence.ui_qt.contracts import MainWindowController
from heart_rate_presence.ui_qt.settings_page import SettingsPage
from heart_rate_presence.ui_qt.settings_state import SettingsState
from heart_rate_presence.ui_qt.view_state import MainWindowState, StatusTone

TEXT = {
    "zh-CN": {
        "title": "心率状态",
        "subtitle": "Heart Rate Discord Presence",
        "current": "当前心率",
        "discord": "Discord",
        "source": "数据源",
        "start": "开始输出",
        "stop": "暂停输出",
        "settings": "设置",
        "manual": "手动调试",
        "theme": "切换主题",
        "language": "语言",
    },
    "en": {
        "title": "Heart rate status",
        "subtitle": "Heart Rate Discord Presence",
        "current": "CURRENT HEART RATE",
        "discord": "Discord",
        "source": "Data source",
        "start": "Start output",
        "stop": "Pause output",
        "settings": "Settings",
        "manual": "Manual debug",
        "theme": "Change theme",
        "language": "Language",
    },
    "ja": {
        "title": "心拍数ステータス",
        "subtitle": "Heart Rate Discord Presence",
        "current": "現在の心拍数",
        "discord": "Discord",
        "source": "データソース",
        "start": "出力を開始",
        "stop": "出力を一時停止",
        "settings": "設定",
        "manual": "手動デバッグ",
        "theme": "テーマを変更",
        "language": "言語",
    },
}


class MainWindow(QMainWindow):
    """Render state and forward commands through a narrow controller."""

    language_changed = Signal(str)

    def __init__(
        self,
        controller: MainWindowController,
        *,
        language: str = "zh-CN",
    ) -> None:
        super().__init__()
        self._controller = controller
        self._language = language if language in TEXT else "en"
        self._state: MainWindowState | None = None
        self._close_handler: Callable[[QCloseEvent], None] | None = None
        self.setObjectName("mainWindow")
        self.setMinimumSize(520, 430)
        self.resize(560, 450)
        self._build()
        self.retranslate()

    def _build(self) -> None:
        central = QWidget(objectName="central")
        self.setCentralWidget(central)
        central_layout = QVBoxLayout(central)
        central_layout.setContentsMargins(0, 0, 0, 0)
        self.page_stack = QStackedWidget()
        self.page_stack.setObjectName("mainPageStack")
        central_layout.addWidget(self.page_stack)

        self.main_page = QWidget(objectName="mainPage")
        outer = QVBoxLayout(self.main_page)
        outer.setContentsMargins(28, 24, 28, 24)
        outer.setSpacing(16)

        header = QHBoxLayout()
        header.setSpacing(12)
        title_column = QVBoxLayout()
        title_column.setSpacing(2)
        self.title_label = QLabel()
        self.title_label.setStyleSheet("font-size: 22px; font-weight: 600;")
        self.subtitle_label = QLabel(objectName="subtitle")
        title_column.addWidget(self.title_label)
        title_column.addWidget(self.subtitle_label)
        header.addLayout(title_column)
        header.addStretch()
        self.language_button = QToolButton()
        self.language_button.setText("🌐")
        self.language_button.setPopupMode(
            QToolButton.ToolButtonPopupMode.InstantPopup
        )
        language_menu = QMenu(self.language_button)
        self._language_actions = {}
        for code, label in (
            ("zh-CN", "简体中文"),
            ("en", "English"),
            ("ja", "日本語"),
        ):
            action = language_menu.addAction(label)
            action.setCheckable(True)
            action.triggered.connect(
                lambda _checked=False, selected=code: self._select_language(
                    selected
                )
            )
            self._language_actions[code] = action
        self.language_button.setMenu(language_menu)
        header.addWidget(self.language_button)
        self.theme_button = QToolButton()
        self.theme_button.setText("◐")
        self.theme_button.clicked.connect(self._controller.cycle_theme)
        header.addWidget(self.theme_button)
        self.settings_button = QToolButton()
        self.settings_button.setText("⚙")
        self.settings_button.clicked.connect(self._controller.open_settings)
        header.addWidget(self.settings_button)
        outer.addLayout(header)

        hero = QFrame(objectName="hero")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(2, 8, 2, 10)
        hero_layout.setSpacing(2)
        self.current_label = QLabel(objectName="sectionTitle")
        hero_layout.addWidget(self.current_label)
        rate_row = QHBoxLayout()
        rate_row.setSpacing(8)
        self.heart_rate_label = QLabel("—", objectName="heartRate")
        rate_row.addWidget(self.heart_rate_label)
        self.unit_label = QLabel("BPM", objectName="bpmUnit")
        rate_row.addWidget(self.unit_label, alignment=Qt.AlignmentFlag.AlignBottom)
        rate_row.addStretch()
        hero_layout.addLayout(rate_row)
        outer.addWidget(hero)

        status_panel = QFrame(objectName="statusPanel")
        status_layout = QVBoxLayout(status_panel)
        status_layout.setContentsMargins(18, 8, 18, 8)
        status_layout.setSpacing(0)
        self.discord_name = QLabel()
        self.discord_value = QLabel()
        status_layout.addLayout(self._status_row(self.discord_name, self.discord_value))
        status_layout.addWidget(self._separator())
        self.source_name = QLabel()
        self.source_value = QLabel()
        status_layout.addLayout(self._status_row(self.source_name, self.source_value))
        outer.addWidget(status_panel)

        self.status_message = QLabel(objectName="statusMessage")
        self.status_message.setWordWrap(True)
        outer.addWidget(self.status_message)
        outer.addStretch()

        commands = QHBoxLayout()
        commands.setSpacing(10)
        self.manual_button = QPushButton()
        self.manual_button.clicked.connect(self._controller.open_manual_input)
        commands.addWidget(self.manual_button)
        self.primary_button = QPushButton(objectName="primary")
        self.primary_button.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        self.primary_button.clicked.connect(self._toggle_output)
        commands.addWidget(self.primary_button)
        outer.addLayout(commands)

        self.settings_page = SettingsPage(
            self._controller,
            language=self._language,
        )
        self.page_stack.addWidget(self.main_page)
        self.page_stack.addWidget(self.settings_page)
        self.page_stack.setCurrentWidget(self.main_page)

    @staticmethod
    def _status_row(name: QLabel, value: QLabel) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setContentsMargins(0, 11, 0, 11)
        name.setStyleSheet("font-weight: 600;")
        row.addWidget(name)
        row.addStretch()
        row.addWidget(value)
        return row

    @staticmethod
    def _separator() -> QFrame:
        line = QFrame(objectName="separator")
        line.setFixedHeight(1)
        return line

    def render(self, state: MainWindowState) -> None:
        """Render a complete immutable state without invoking domain logic."""

        self._state = state
        self.heart_rate_label.setText("—" if state.bpm is None else str(state.bpm))
        self.discord_value.setText(
            f"{self._status_mark(state.discord_tone)} {state.discord_status}"
        )
        self.source_value.setText(
            f"{self._status_mark(state.source_tone)} {state.source_name} · {state.source_status}"
        )
        self.status_message.setText(state.status_message)
        self.retranslate()

    def show_settings(self, state: SettingsState) -> None:
        """Render settings and replace the main content page."""

        self.settings_page.render(state)
        self.page_stack.setCurrentWidget(self.settings_page)

    def render_settings(self, state: SettingsState) -> None:
        """Update settings state without changing the current page."""

        self.settings_page.render(state)

    def show_main_page(self) -> None:
        """Return to the live heart-rate page."""

        self.page_stack.setCurrentWidget(self.main_page)

    def set_language(self, language: str) -> None:
        """Apply one presentation language without invoking the controller."""

        if language not in TEXT or language == self._language:
            return
        self._language = language
        self.retranslate()
        self.language_changed.emit(language)

    def set_close_handler(
        self,
        handler: Callable[[QCloseEvent], None],
    ) -> None:
        """Install the application-owned tray/exit close policy."""

        self._close_handler = handler

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._close_handler is None:
            super().closeEvent(event)
            return
        self._close_handler(event)

    def retranslate(self) -> None:
        strings = TEXT[self._language]
        self.setWindowTitle(strings["title"])
        self.title_label.setText(strings["title"])
        self.subtitle_label.setText(strings["subtitle"])
        self.current_label.setText(strings["current"])
        self.discord_name.setText(strings["discord"])
        self.source_name.setText(strings["source"])
        self.language_button.setText("🌐")
        self.language_button.setToolTip(strings["language"])
        self.language_button.setAccessibleName(strings["language"])
        for language, action in self._language_actions.items():
            action.setChecked(language == self._language)
        self.settings_button.setToolTip(strings["settings"])
        self.settings_button.setAccessibleName(strings["settings"])
        self.theme_button.setToolTip(strings["theme"])
        self.theme_button.setAccessibleName(strings["theme"])
        self.manual_button.setText(strings["manual"])
        running = self._state.is_running if self._state else False
        self.primary_button.setText(strings["stop"] if running else strings["start"])
        self.settings_page.set_language(self._language)

    @staticmethod
    def _status_mark(tone: StatusTone) -> str:
        return {
            StatusTone.SUCCESS: "●",
            StatusTone.WARNING: "▲",
            StatusTone.NEUTRAL: "○",
        }[tone]

    def _toggle_output(self) -> None:
        if self._state and self._state.is_running:
            self._controller.stop_output()
        else:
            self._controller.start_output()

    def _select_language(self, language: str) -> None:
        if language not in TEXT or language == self._language:
            return
        self.set_language(language)
        self._controller.set_language(language)
