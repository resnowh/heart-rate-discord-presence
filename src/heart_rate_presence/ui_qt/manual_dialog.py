"""Manual debug takeover window for the production Qt application."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent, QIntValidator
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QVBoxLayout,
)

from heart_rate_presence.ui_qt.contracts import MainWindowController

TEXT = {
    "zh-CN": {
        "title": "手动调试",
        "description": "临时覆盖 Discord 输出；设备监测仍在后台继续。",
        "heart_rate": "手动心率",
        "update": "更新 Discord",
        "close": "关闭并恢复设备",
        "ready": "默认值为 80 BPM。修改后点击更新或按 Enter。",
    },
    "en": {
        "title": "Manual debug",
        "description": (
            "Temporarily override Discord output; device monitoring continues."
        ),
        "heart_rate": "Manual heart rate",
        "update": "Update Discord",
        "close": "Close and restore device",
        "ready": "Default is 80 BPM. Click Update or press Enter to publish.",
    },
    "ja": {
        "title": "手動デバッグ",
        "description": "Discord 出力を一時的に上書きします。デバイス監視は継続します。",
        "heart_rate": "手動心拍数",
        "update": "Discord を更新",
        "close": "閉じてデバイスに戻す",
        "ready": "初期値は 80 BPM です。更新または Enter で送信します。",
    },
}


class ManualInputDialog(QDialog):
    """Collect an explicit manual BPM without containing routing logic."""

    def __init__(
        self,
        controller: MainWindowController,
        *,
        language: str,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._controller = controller
        self._language = language if language in TEXT else "en"
        self._closing = False
        self.setModal(False)
        self.setMinimumWidth(440)
        self._build()
        self.retranslate()

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        self.description_label = QLabel()
        self.description_label.setWordWrap(True)
        self.description_label.setObjectName("muted")
        layout.addWidget(self.description_label)

        self.heart_rate_label = QLabel()
        self.heart_rate_label.setStyleSheet("font-weight: 600;")
        layout.addWidget(self.heart_rate_label)

        value_row = QHBoxLayout()
        value_row.setSpacing(12)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 300)
        self.slider.setValue(80)
        self.slider.valueChanged.connect(self._sync_from_slider)
        value_row.addWidget(self.slider, stretch=1)

        self.value_input = QLineEdit("80")
        self.value_input.setValidator(QIntValidator(0, 300, self))
        self.value_input.setFixedWidth(72)
        self.value_input.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.value_input.textChanged.connect(self._sync_from_text)
        self.value_input.returnPressed.connect(self._submit)
        value_row.addWidget(self.value_input)
        value_row.addWidget(QLabel("BPM"))
        layout.addLayout(value_row)

        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        self.status_label.setObjectName("statusMessage")
        layout.addWidget(self.status_label)

        buttons = QHBoxLayout()
        buttons.addStretch()
        self.close_button = QPushButton()
        self.close_button.clicked.connect(self.close)
        buttons.addWidget(self.close_button)
        self.update_button = QPushButton(objectName="primary")
        self.update_button.clicked.connect(self._submit)
        buttons.addWidget(self.update_button)
        layout.addLayout(buttons)

    def set_language(self, language: str) -> None:
        if language in TEXT:
            self._language = language
            self.retranslate()

    def retranslate(self) -> None:
        text = TEXT[self._language]
        self.setWindowTitle(text["title"])
        self.description_label.setText(text["description"])
        self.heart_rate_label.setText(text["heart_rate"])
        self.update_button.setText(text["update"])
        self.close_button.setText(text["close"])
        if not self.status_label.text():
            self.status_label.setText(text["ready"])

    def show_result(self, message: str, *, ok: bool) -> None:
        self.status_label.setText(message)
        self.status_label.setProperty("resultOk", ok)
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)

    def closeEvent(self, event: QCloseEvent) -> None:
        if not self._closing:
            self._closing = True
            self._controller.close_manual_input()
        super().closeEvent(event)

    def _sync_from_slider(self, value: int) -> None:
        if self.value_input.text() != str(value):
            self.value_input.setText(str(value))

    def _sync_from_text(self, value: str) -> None:
        if value.isdigit() and 0 <= int(value) <= 300:
            self.slider.blockSignals(True)
            self.slider.setValue(int(value))
            self.slider.blockSignals(False)

    def _submit(self) -> None:
        self._controller.update_manual_input(self.value_input.text())

