"""Presentation-only in-window PySide6 settings skeleton."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from heart_rate_presence.ui_qt.contracts import SettingsController
from heart_rate_presence.ui_qt.settings_state import (
    SettingsCategory,
    SettingsNotice,
    SettingsState,
)

TEXT = {
    "zh-CN": {
        "title": "设置",
        "subtitle": "在此页面调整程序选项",
        "back": "返回",
        "restore": "恢复默认",
        "cancel": "取消",
        "apply": "应用",
        "data_source": "数据源",
        "discord": "Discord",
        "osc": "OSC 兼容",
        "appearance": "外观与语言",
        "behavior": "程序行为",
        "developer": "开发者",
        "placeholder": "该分类的设置控件将在下一步接入。",
        "source_label": "当前数据源",
        "source_ble": "小米手环 10 / 标准 BLE",
        "source_osc": "VRCUtil / HeartRate2OSC",
        "source_help": "选择要监测的心率来源。点击应用后保存并安全切换连接。",
        "ble_device": "已选择设备",
        "ble_no_device": "未保存设备",
        "ble_scan": "扫描设备",
        "ble_stop_scan": "停止扫描",
        "mock_label": "Mock 模式",
        "mock_help": "不连接真实 Discord，只显示本来会发送的内容。",
        "discord_language": "Discord 输出语言",
        "ui_language": "界面语言",
        "theme_label": "主题",
        "close_to_tray": "关闭主窗口时最小化到系统托盘",
        "show_tray_notice": "下次关闭时显示托盘说明",
        "behavior_help": "托盘退出会安全清理 Discord 状态并结束程序。",
        "developer_badge": "开发者模式",
        "official_client_id": "官方 Client ID",
        "current_client_id": "当前 Client ID",
        "modify_client_id": "修改 Client ID",
        "confirm_client_id": "确认",
        "restore_official_id": "恢复官方 Client ID",
        "developer_help": "仅本次运行有效，不会保存到配置文件。",
        "osc_help": "监听 HeartRate2OSC，并可把原始数据包转发给 VRChat。",
        "osc_listen_port": "监听端口",
        "osc_relay_enabled": "转发原始 OSC 数据",
        "osc_relay_port": "VRChat 转发端口",
        "auto": "跟随系统",
        "follow_ui": "跟随界面",
        "light": "浅色",
        "dark": "深色",
        "dirty": "有尚未应用的更改",
        "no_changes": "当前没有需要应用的更改。",
        "defaults_unavailable": "该分类暂时没有可恢复的设置。",
        "apply_pending": "运行时热切换将在下一步接入；当前草稿尚未保存。",
        "applying": "正在应用设置…",
        "apply_succeeded": "设置已应用并保存。",
        "apply_failed": "无法应用设置：{detail}",
        "unsaved_changes": "存在尚未应用的更改。请使用应用或取消。",
        "ble_scan_complete": "扫描完成。请选择设备，然后点击应用。",
        "ble_scan_empty": "未找到可用设备。",
        "ble_scan_cancelled": "扫描已取消。",
        "ble_scan_failed": "扫描失败：{detail}",
        "developer_id_invalid": "Client ID 必须是 15–25 位数字。",
    },
    "en": {
        "title": "Settings",
        "subtitle": "Adjust application options on this page",
        "back": "Back",
        "restore": "Restore defaults",
        "cancel": "Cancel",
        "apply": "Apply",
        "data_source": "Data source",
        "discord": "Discord",
        "osc": "OSC compatibility",
        "appearance": "Appearance and language",
        "behavior": "App behavior",
        "developer": "Developer",
        "placeholder": "Controls for this category will be connected next.",
        "source_label": "Current data source",
        "source_ble": "Xiaomi Smart Band 10 / standard BLE",
        "source_osc": "VRCUtil / HeartRate2OSC",
        "source_help": (
            "Choose the monitored heart-rate source. Apply saves the choice "
            "and switches the connection safely."
        ),
        "ble_device": "Selected device",
        "ble_no_device": "No saved device",
        "ble_scan": "Scan for devices",
        "ble_stop_scan": "Stop scan",
        "mock_label": "Mock mode",
        "mock_help": "Do not connect to real Discord; preview intended output only.",
        "discord_language": "Discord output language",
        "ui_language": "Interface language",
        "theme_label": "Theme",
        "close_to_tray": "Minimize to the system tray when closing",
        "show_tray_notice": "Show the tray explanation on next close",
        "behavior_help": (
            "Tray Exit safely clears Discord status and ends the application."
        ),
        "developer_badge": "DEVELOPER MODE",
        "official_client_id": "Official Client ID",
        "current_client_id": "Current Client ID",
        "modify_client_id": "Modify Client ID",
        "confirm_client_id": "Confirm",
        "restore_official_id": "Restore official Client ID",
        "developer_help": "Session-only. The override is never saved to configuration.",
        "osc_help": (
            "Listen for HeartRate2OSC and optionally relay original packets "
            "to VRChat."
        ),
        "osc_listen_port": "Listen port",
        "osc_relay_enabled": "Relay original OSC packets",
        "osc_relay_port": "VRChat relay port",
        "auto": "Follow system",
        "follow_ui": "Follow interface",
        "light": "Light",
        "dark": "Dark",
        "dirty": "There are unapplied changes",
        "no_changes": "There are no changes to apply.",
        "defaults_unavailable": "This category has no restorable settings yet.",
        "apply_pending": (
            "Runtime hot switching will be connected next; this draft was not saved."
        ),
        "applying": "Applying settings…",
        "apply_succeeded": "Settings were applied and saved.",
        "apply_failed": "Could not apply settings: {detail}",
        "unsaved_changes": "There are unapplied changes. Use Apply or Cancel.",
        "ble_scan_complete": "Scan complete. Select a device, then Apply.",
        "ble_scan_empty": "No available device was found.",
        "ble_scan_cancelled": "Scan cancelled.",
        "ble_scan_failed": "Scan failed: {detail}",
        "developer_id_invalid": "Client ID must contain 15–25 digits.",
    },
    "ja": {
        "title": "設定",
        "subtitle": "このページでアプリのオプションを調整します",
        "back": "戻る",
        "restore": "既定値に戻す",
        "cancel": "キャンセル",
        "apply": "適用",
        "data_source": "データソース",
        "discord": "Discord",
        "osc": "OSC 互換",
        "appearance": "外観と言語",
        "behavior": "アプリの動作",
        "developer": "開発者",
        "placeholder": "このカテゴリの設定項目は次の段階で接続します。",
        "source_label": "現在のデータソース",
        "source_ble": "Xiaomi Smart Band 10 / 標準 BLE",
        "source_osc": "VRCUtil / HeartRate2OSC",
        "source_help": (
            "監視する心拍数の入力元を選択します。適用すると設定を保存し、"
            "接続を安全に切り替えます。"
        ),
        "ble_device": "選択したデバイス",
        "ble_no_device": "保存済みデバイスなし",
        "ble_scan": "デバイスをスキャン",
        "ble_stop_scan": "スキャンを停止",
        "mock_label": "Mock モード",
        "mock_help": "実際の Discord には接続せず、送信予定の内容だけを表示します。",
        "discord_language": "Discord 出力言語",
        "ui_language": "表示言語",
        "theme_label": "テーマ",
        "close_to_tray": "閉じるときにシステムトレイへ最小化",
        "show_tray_notice": "次回閉じるときにトレイの説明を表示",
        "behavior_help": "トレイの終了は Discord 状態を安全に消去して終了します。",
        "developer_badge": "開発者モード",
        "official_client_id": "公式 Client ID",
        "current_client_id": "現在の Client ID",
        "modify_client_id": "Client ID を変更",
        "confirm_client_id": "確認",
        "restore_official_id": "公式 Client ID に戻す",
        "developer_help": "この実行中のみ有効で、設定ファイルには保存されません。",
        "osc_help": (
            "HeartRate2OSC を受信し、必要に応じて元のパケットを VRChat "
            "へ転送します。"
        ),
        "osc_listen_port": "受信ポート",
        "osc_relay_enabled": "元の OSC パケットを転送",
        "osc_relay_port": "VRChat 転送ポート",
        "auto": "システムに従う",
        "follow_ui": "画面表示に従う",
        "light": "ライト",
        "dark": "ダーク",
        "dirty": "未適用の変更があります",
        "no_changes": "適用する変更はありません。",
        "defaults_unavailable": "このカテゴリには、まだ復元可能な設定がありません。",
        "apply_pending": "実行時の切り替えは次の段階で接続します。この下書きは保存されていません。",
        "applying": "設定を適用しています…",
        "apply_succeeded": "設定を適用して保存しました。",
        "apply_failed": "設定を適用できませんでした: {detail}",
        "unsaved_changes": "未適用の変更があります。適用またはキャンセルを選択してください。",
        "ble_scan_complete": "スキャンが完了しました。デバイスを選択して適用してください。",
        "ble_scan_empty": "利用可能なデバイスが見つかりませんでした。",
        "ble_scan_cancelled": "スキャンをキャンセルしました。",
        "ble_scan_failed": "スキャンに失敗しました: {detail}",
        "developer_id_invalid": "Client ID は 15～25 桁の数字で入力してください。",
    },
}

CATEGORY_ORDER = (
    SettingsCategory.DATA_SOURCE,
    SettingsCategory.DISCORD,
    SettingsCategory.OSC,
    SettingsCategory.APPEARANCE,
    SettingsCategory.BEHAVIOR,
    SettingsCategory.DEVELOPER,
)


class SettingsPage(QWidget):
    """Render settings navigation and forward intent to a controller."""

    def __init__(
        self,
        controller: SettingsController,
        *,
        language: str = "zh-CN",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._controller = controller
        self._language = language if language in TEXT else "en"
        self._state = SettingsState()
        self._rendering = False
        self.setObjectName("settingsPage")
        self._build()
        self.render(self._state)

    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 24, 28, 24)
        outer.setSpacing(18)

        header = QHBoxLayout()
        header.setSpacing(12)
        self.back_button = QPushButton()
        self.back_button.setObjectName("settingsBack")
        self.back_button.clicked.connect(self._controller.back_from_settings)
        header.addWidget(self.back_button)

        title_column = QVBoxLayout()
        title_column.setSpacing(2)
        self.title_label = QLabel()
        self.title_label.setStyleSheet("font-size: 22px; font-weight: 600;")
        self.subtitle_label = QLabel(objectName="subtitle")
        title_column.addWidget(self.title_label)
        title_column.addWidget(self.subtitle_label)
        header.addLayout(title_column)
        header.addStretch()
        outer.addLayout(header)

        body = QHBoxLayout()
        body.setSpacing(18)
        navigation = QFrame(objectName="settingsNavigation")
        navigation.setFixedWidth(174)
        navigation_layout = QVBoxLayout(navigation)
        navigation_layout.setContentsMargins(6, 6, 6, 6)
        navigation_layout.setSpacing(4)
        self.category_buttons: dict[SettingsCategory, QPushButton] = {}

        self.category_stack = QStackedWidget()
        self.category_stack.setObjectName("settingsCategoryStack")
        self.category_pages: dict[SettingsCategory, QWidget] = {}
        self.category_headings: dict[SettingsCategory, QLabel] = {}
        self.category_placeholders: dict[SettingsCategory, QLabel] = {}
        self.category_layouts: dict[SettingsCategory, QVBoxLayout] = {}
        for category in CATEGORY_ORDER:
            button = QPushButton()
            button.setObjectName("settingsNavButton")
            button.setCheckable(True)
            button.clicked.connect(
                lambda _checked=False, selected=category: (
                    self._controller.select_settings_category(selected.value)
                )
            )
            navigation_layout.addWidget(button)
            self.category_buttons[category] = button

            page = QWidget()
            page_layout = QVBoxLayout(page)
            page_layout.setContentsMargins(22, 18, 22, 18)
            page_layout.setSpacing(10)
            heading = QLabel()
            heading.setObjectName("settingsCategoryTitle")
            heading.setStyleSheet("font-size: 18px; font-weight: 600;")
            placeholder = QLabel(objectName="muted")
            placeholder.setWordWrap(True)
            page_layout.addWidget(heading)
            page_layout.addWidget(placeholder)
            page_layout.addStretch()
            self.category_stack.addWidget(page)
            self.category_pages[category] = page
            self.category_headings[category] = heading
            self.category_placeholders[category] = placeholder
            self.category_layouts[category] = page_layout

        navigation_layout.addStretch()
        self._build_form_controls()
        body.addWidget(navigation)
        body.addWidget(self.category_stack, stretch=1)
        outer.addLayout(body, stretch=1)

        self.notice_label = QLabel(objectName="statusMessage")
        self.notice_label.setWordWrap(True)
        outer.addWidget(self.notice_label)

        footer = QHBoxLayout()
        footer.setSpacing(10)
        self.restore_button = QPushButton()
        self.restore_button.clicked.connect(self._controller.restore_settings_defaults)
        footer.addWidget(self.restore_button)
        footer.addStretch()
        self.cancel_button = QPushButton()
        self.cancel_button.clicked.connect(self._controller.cancel_settings)
        footer.addWidget(self.cancel_button)
        self.apply_button = QPushButton(objectName="primary")
        self.apply_button.clicked.connect(self._controller.apply_settings)
        footer.addWidget(self.apply_button)
        outer.addLayout(footer)

    def _build_form_controls(self) -> None:
        self.source_combo = QComboBox()
        for value in ("ble-standard", "osc-heart-rate2osc"):
            self.source_combo.addItem("", value)
        self.source_combo.currentIndexChanged.connect(
            lambda: self._forward_combo("selected_provider", self.source_combo)
        )
        self.source_label = QLabel()
        self.ble_device_combo = QComboBox()
        self.ble_device_combo.currentIndexChanged.connect(
            lambda: self._forward_combo("ble_device_id", self.ble_device_combo)
        )
        self.ble_device_label = QLabel()
        self.ble_scan_button = QPushButton()
        self.ble_scan_button.clicked.connect(self._toggle_ble_scan)
        source_form = QFormLayout()
        source_form.addRow(self.source_label, self.source_combo)
        source_form.addRow(self.ble_device_label, self.ble_device_combo)
        source_form.addRow(self.ble_scan_button)
        self.category_layouts[SettingsCategory.DATA_SOURCE].insertLayout(2, source_form)

        self.mock_checkbox = QCheckBox()
        self.mock_checkbox.toggled.connect(
            lambda checked: self._forward_value("mock_mode", checked)
        )
        self.discord_language_combo = QComboBox()
        for value in ("follow_ui", "zh-CN", "en", "ja"):
            self.discord_language_combo.addItem("", value)
        self.discord_language_combo.currentIndexChanged.connect(
            lambda: self._forward_combo(
                "discord_output_language",
                self.discord_language_combo,
            )
        )
        self.discord_language_label = QLabel()
        discord_form = QFormLayout()
        discord_form.addRow(self.mock_checkbox)
        discord_form.addRow(
            self.discord_language_label,
            self.discord_language_combo,
        )
        self.category_layouts[SettingsCategory.DISCORD].insertLayout(2, discord_form)

        self.ui_language_combo = QComboBox()
        for value in ("auto", "zh-CN", "en", "ja"):
            self.ui_language_combo.addItem("", value)
        self.ui_language_combo.currentIndexChanged.connect(
            lambda: self._forward_combo("language", self.ui_language_combo)
        )
        self.theme_combo = QComboBox()
        for value in ("system", "light", "dark"):
            self.theme_combo.addItem("", value)
        self.theme_combo.currentIndexChanged.connect(
            lambda: self._forward_combo("theme", self.theme_combo)
        )
        self.ui_language_label = QLabel()
        self.theme_label = QLabel()
        appearance_form = QFormLayout()
        appearance_form.addRow(self.ui_language_label, self.ui_language_combo)
        appearance_form.addRow(self.theme_label, self.theme_combo)
        self.category_layouts[SettingsCategory.APPEARANCE].insertLayout(
            2,
            appearance_form,
        )

        self.close_to_tray_checkbox = QCheckBox()
        self.close_to_tray_checkbox.toggled.connect(
            lambda checked: self._forward_value("close_to_tray", checked)
        )
        self.show_tray_notice_checkbox = QCheckBox()
        self.show_tray_notice_checkbox.toggled.connect(
            lambda checked: self._forward_value(
                "show_tray_close_notice",
                checked,
            )
        )
        behavior_form = QFormLayout()
        behavior_form.addRow(self.close_to_tray_checkbox)
        behavior_form.addRow(self.show_tray_notice_checkbox)
        self.category_layouts[SettingsCategory.BEHAVIOR].insertLayout(
            2,
            behavior_form,
        )

        self.developer_badge = QLabel()
        self.developer_badge.setStyleSheet(
            "color: #b45309; font-weight: 700; letter-spacing: 0.5px;"
        )
        self.official_client_id = QLineEdit()
        self.official_client_id.setReadOnly(True)
        self.current_client_id = QLineEdit()
        self.current_client_id.setReadOnly(True)
        self.developer_client_id_input = QLineEdit()
        self.developer_client_id_input.setMaxLength(25)
        self.developer_client_id_input.textChanged.connect(
            lambda value: self._forward_value(
                "developer_client_id_input",
                value,
            )
        )
        self.confirm_client_id_button = QPushButton()
        self.confirm_client_id_button.clicked.connect(
            self._controller.confirm_developer_client_id
        )
        self.restore_official_id_button = QPushButton()
        self.restore_official_id_button.clicked.connect(
            self._controller.restore_official_client_id
        )
        developer_input_row = QHBoxLayout()
        developer_input_row.addWidget(self.developer_client_id_input, stretch=1)
        developer_input_row.addWidget(self.confirm_client_id_button)
        developer_form = QFormLayout()
        developer_form.addRow(self.developer_badge)
        self.official_client_id_label = QLabel()
        self.current_client_id_label = QLabel()
        self.modify_client_id_label = QLabel()
        developer_form.addRow(
            self.official_client_id_label,
            self.official_client_id,
        )
        developer_form.addRow(
            self.current_client_id_label,
            self.current_client_id,
        )
        developer_form.addRow(
            self.modify_client_id_label,
            developer_input_row,
        )
        developer_form.addRow(self.restore_official_id_button)
        self.category_layouts[SettingsCategory.DEVELOPER].insertLayout(
            2,
            developer_form,
        )

        self._source_form = source_form
        self._discord_form = discord_form
        self._appearance_form = appearance_form

        self.osc_listen_port = QSpinBox()
        self.osc_listen_port.setRange(1, 65_535)
        self.osc_listen_port.valueChanged.connect(
            lambda value: self._forward_value("osc_listen_port", value)
        )
        self.osc_relay_checkbox = QCheckBox()
        self.osc_relay_checkbox.toggled.connect(
            lambda checked: self._forward_value("osc_relay_enabled", checked)
        )
        self.osc_relay_port = QSpinBox()
        self.osc_relay_port.setRange(1, 65_535)
        self.osc_relay_port.valueChanged.connect(
            lambda value: self._forward_value("osc_relay_port", value)
        )
        self.osc_listen_port_label = QLabel()
        self.osc_relay_port_label = QLabel()
        osc_form = QFormLayout()
        osc_form.addRow(self.osc_listen_port_label, self.osc_listen_port)
        osc_form.addRow(self.osc_relay_checkbox)
        osc_form.addRow(self.osc_relay_port_label, self.osc_relay_port)
        self.category_layouts[SettingsCategory.OSC].insertLayout(2, osc_form)

    def _forward_combo(self, field: str, combo: QComboBox) -> None:
        self._forward_value(field, combo.currentData())

    def _forward_value(self, field: str, value: object) -> None:
        if not self._rendering:
            self._controller.update_setting(field, value)

    def render(self, state: SettingsState) -> None:
        """Render one immutable state without performing settings work."""

        self._state = state
        self._rendering = True
        developer_button = self.category_buttons[SettingsCategory.DEVELOPER]
        developer_page = self.category_pages[SettingsCategory.DEVELOPER]
        developer_button.setVisible(state.developer_mode)
        developer_page.setVisible(state.developer_mode)

        selected = state.selected_category
        if selected is SettingsCategory.DEVELOPER and not state.developer_mode:
            selected = SettingsCategory.DATA_SOURCE
        for category, button in self.category_buttons.items():
            button.setChecked(category is selected)
        self.category_stack.setCurrentWidget(self.category_pages[selected])
        self.source_combo.setCurrentIndex(
            self.source_combo.findData(state.selected_provider)
        )
        self.ble_device_combo.clear()
        self.ble_device_combo.addItem("", "")
        for option in state.ble_devices:
            self.ble_device_combo.addItem(option.label, option.device_id)
        self.ble_device_combo.setCurrentIndex(
            max(0, self.ble_device_combo.findData(state.ble_device_id))
        )
        self.mock_checkbox.setChecked(state.mock_mode)
        self.discord_language_combo.setCurrentIndex(
            self.discord_language_combo.findData(state.discord_output_language)
        )
        self.ui_language_combo.setCurrentIndex(
            self.ui_language_combo.findData(state.language)
        )
        self.theme_combo.setCurrentIndex(self.theme_combo.findData(state.theme))
        self.close_to_tray_checkbox.setChecked(state.close_to_tray)
        self.show_tray_notice_checkbox.setChecked(state.show_tray_close_notice)
        self.official_client_id.setText(state.official_client_id)
        self.current_client_id.setText(state.current_client_id)
        self.developer_client_id_input.setText(state.developer_client_id_input)
        self.osc_listen_port.setValue(state.osc_listen_port)
        self.osc_relay_checkbox.setChecked(state.osc_relay_enabled)
        self.osc_relay_port.setValue(state.osc_relay_port)
        self._rendering = False
        self.retranslate()

    def set_language(self, language: str) -> None:
        self._language = language if language in TEXT else "en"
        self.retranslate()

    def retranslate(self) -> None:
        strings = TEXT[self._language]
        self.title_label.setText(strings["title"])
        self.subtitle_label.setText(strings["subtitle"])
        self.back_button.setText(strings["back"])
        self.restore_button.setText(strings["restore"])
        self.cancel_button.setText(strings["cancel"])
        self.apply_button.setText(strings["apply"])

        for category, button in self.category_buttons.items():
            label = strings[category.value]
            button.setText(label)
            button.setAccessibleName(label)
            self.category_headings[category].setText(label)
            self.category_placeholders[category].setText(strings["placeholder"])

        self.category_placeholders[SettingsCategory.DATA_SOURCE].setText(
            strings["source_help"]
        )
        self.mock_checkbox.setText(strings["mock_label"])
        self.mock_checkbox.setToolTip(strings["mock_help"])
        self.source_label.setText(strings["source_label"])
        self.ble_device_label.setText(strings["ble_device"])
        self.ble_device_combo.setItemText(0, strings["ble_no_device"])
        self.ble_scan_button.setText(
            strings["ble_stop_scan"]
            if self._state.ble_scan_running
            else strings["ble_scan"]
        )
        ble_enabled = self._state.selected_provider == "ble-standard"
        self.ble_device_combo.setEnabled(ble_enabled)
        self.ble_scan_button.setEnabled(ble_enabled)
        self.discord_language_label.setText(strings["discord_language"])
        self.ui_language_label.setText(strings["ui_language"])
        self.theme_label.setText(strings["theme_label"])
        self.close_to_tray_checkbox.setText(strings["close_to_tray"])
        self.show_tray_notice_checkbox.setText(strings["show_tray_notice"])
        self.show_tray_notice_checkbox.setEnabled(self._state.close_to_tray)
        self.category_placeholders[SettingsCategory.BEHAVIOR].setText(
            strings["behavior_help"]
        )
        self.developer_badge.setText(strings["developer_badge"])
        self.official_client_id_label.setText(strings["official_client_id"])
        self.current_client_id_label.setText(strings["current_client_id"])
        self.modify_client_id_label.setText(strings["modify_client_id"])
        self.confirm_client_id_button.setText(strings["confirm_client_id"])
        self.restore_official_id_button.setText(strings["restore_official_id"])
        self.category_placeholders[SettingsCategory.DEVELOPER].setText(
            strings["developer_help"]
        )
        self.osc_listen_port_label.setText(strings["osc_listen_port"])
        self.osc_relay_checkbox.setText(strings["osc_relay_enabled"])
        self.osc_relay_port_label.setText(strings["osc_relay_port"])
        self.category_placeholders[SettingsCategory.OSC].setText(
            strings["osc_help"]
        )
        self._set_item_texts(
            self.source_combo,
            {
                "ble-standard": strings["source_ble"],
                "osc-heart-rate2osc": strings["source_osc"],
            },
        )
        language_labels = {
            "auto": strings["auto"],
            "follow_ui": strings["follow_ui"],
            "zh-CN": "简体中文",
            "en": "English",
            "ja": "日本語",
        }
        self._set_item_texts(self.ui_language_combo, language_labels)
        self._set_item_texts(self.discord_language_combo, language_labels)
        self._set_item_texts(
            self.theme_combo,
            {
                "system": strings["auto"],
                "light": strings["light"],
                "dark": strings["dark"],
            },
        )
        self.subtitle_label.setText(
            f"{strings['subtitle']} · {strings['dirty']}"
            if self._state.dirty
            else strings["subtitle"]
        )

        notice = {
            SettingsNotice.NONE: "",
            SettingsNotice.NO_CHANGES: strings["no_changes"],
            SettingsNotice.DEFAULTS_UNAVAILABLE: strings["defaults_unavailable"],
            SettingsNotice.APPLY_PENDING: strings["apply_pending"],
            SettingsNotice.APPLYING: strings["applying"],
            SettingsNotice.APPLY_SUCCEEDED: strings["apply_succeeded"],
            SettingsNotice.APPLY_FAILED: strings["apply_failed"].format(
                detail=self._state.notice_detail
            ),
            SettingsNotice.UNSAVED_CHANGES: strings["unsaved_changes"],
            SettingsNotice.BLE_SCAN_COMPLETE: strings["ble_scan_complete"],
            SettingsNotice.BLE_SCAN_EMPTY: strings["ble_scan_empty"],
            SettingsNotice.BLE_SCAN_CANCELLED: strings["ble_scan_cancelled"],
            SettingsNotice.BLE_SCAN_FAILED: strings["ble_scan_failed"].format(
                detail=self._state.notice_detail
            ),
            SettingsNotice.DEVELOPER_ID_INVALID: strings["developer_id_invalid"],
        }[self._state.notice]
        self.notice_label.setText(notice)
        self.notice_label.setVisible(bool(notice))
        self.apply_button.setDefault(True)
        self.category_stack.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    @staticmethod
    def _set_item_texts(combo: QComboBox, labels: dict[str, str]) -> None:
        for index in range(combo.count()):
            value = combo.itemData(index)
            combo.setItemText(index, labels.get(value, str(value)))

    def _toggle_ble_scan(self) -> None:
        if self._state.ble_scan_running:
            self._controller.cancel_ble_scan()
        else:
            self._controller.start_ble_scan()
