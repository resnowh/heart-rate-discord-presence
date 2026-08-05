"""Production presenter between the PySide6 view and the application core."""

from __future__ import annotations

import logging
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, replace
from threading import Event

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QApplication

from heart_rate_presence.build_identity import official_discord_client_id
from heart_rate_presence.config import AppConfig
from heart_rate_presence.localization import resolve_ui_language
from heart_rate_presence.models import ConnectionState, HeartRateReading, ProviderState
from heart_rate_presence.providers.base import HeartRateProvider
from heart_rate_presence.providers.ble_devices import (
    BleDeviceOption,
    BleDeviceScanner,
    BleDeviceScanResult,
)
from heart_rate_presence.runtime import HeartRateRuntime
from heart_rate_presence.runtime_settings import (
    RuntimeSettingsManager,
    RuntimeSettingsResult,
)
from heart_rate_presence.services.heart_rate_service import HeartRateService
from heart_rate_presence.ui_qt.settings_state import (
    SettingsCategory,
    SettingsNotice,
    SettingsState,
)
from heart_rate_presence.ui_qt.theme import ThemeMode, apply_theme
from heart_rate_presence.ui_qt.view_state import MainWindowState, StatusTone

LOGGER = logging.getLogger(__name__)

PROVIDER_SOURCE_NAMES = {
    "ble-standard": "Xiaomi Smart Band 10",
    "osc-heart-rate2osc": "VRCUtil HeartRate2OSC",
    "manual": "Manual input",
}

STATUS_TEXT = {
    "zh-CN": {
        "connected": "已连接",
        "connecting": "连接中",
        "disconnected": "未连接",
        "mock": "Mock 模式",
        "receiving": "正在接收",
        "scanning": "正在扫描",
        "source_disconnected": "已断开",
        "source_error": "设备错误",
        "stopped": "未启动",
        "running": "正在将设备心率发送到 Discord。",
        "paused": "Discord 输出已暂停；设备监测仍在继续。",
        "waiting": "等待手环发送第一条心率数据。",
        "stale": "心率数据已过期；等待设备发送新数据。",
        "source_stale": "数据已过期",
        "manual": "正在向 Discord 输出手动调试心率；设备监测仍在继续。",
        "connect_failed": "启动失败：{message}",
    },
    "en": {
        "connected": "Connected",
        "connecting": "Connecting",
        "disconnected": "Disconnected",
        "mock": "Mock mode",
        "receiving": "Receiving",
        "scanning": "Scanning",
        "source_disconnected": "Disconnected",
        "source_error": "Device error",
        "stopped": "Stopped",
        "running": "Sending device heart rate to Discord.",
        "paused": "Discord output is paused; device monitoring continues.",
        "waiting": "Waiting for the first heart-rate reading from the band.",
        "stale": "Heart-rate data is stale; waiting for a new device reading.",
        "source_stale": "Data stale",
        "manual": (
            "Sending manual debug heart rate to Discord; device monitoring continues."
        ),
        "connect_failed": "Startup failed: {message}",
    },
    "ja": {
        "connected": "接続済み",
        "connecting": "接続中",
        "disconnected": "未接続",
        "mock": "Mock モード",
        "receiving": "受信中",
        "scanning": "スキャン中",
        "source_disconnected": "切断済み",
        "source_error": "デバイスエラー",
        "stopped": "停止",
        "running": "デバイスの心拍数を Discord に送信しています。",
        "paused": "Discord 出力は一時停止中です。デバイス監視は継続します。",
        "waiting": "バンドから最初の心拍数を待っています。",
        "stale": "心拍数データが期限切れです。新しいデータを待っています。",
        "source_stale": "データ期限切れ",
        "manual": "手動デバッグ心拍数を Discord に送信中です。デバイス監視は継続します。",
        "connect_failed": "起動に失敗しました: {message}",
    },
}


@dataclass(frozen=True, slots=True)
class RuntimeSnapshot:
    """Thread-safe values needed to render one UI state."""

    connection_state: ConnectionState
    provider_state: ProviderState
    reading: HeartRateReading | None
    output_paused: bool
    reading_stale: bool = False
    manual_override_active: bool = False
    provider_message: str = ""
    provider_source_id: str = ""


def compose_main_window_state(
    snapshot: RuntimeSnapshot,
    *,
    language: str,
    mock_mode: bool,
    error_message: str = "",
) -> MainWindowState:
    """Map core state to presentation state without performing I/O."""

    text = STATUS_TEXT.get(language, STATUS_TEXT["en"])
    connection_key = (
        "mock"
        if snapshot.connection_state is ConnectionState.MOCK
        else snapshot.connection_state.value
    )
    discord_status = text[connection_key]
    discord_tone = (
        StatusTone.SUCCESS
        if snapshot.connection_state in {ConnectionState.CONNECTED, ConnectionState.MOCK}
        and not snapshot.output_paused
        else StatusTone.WARNING
        if snapshot.connection_state is ConnectionState.CONNECTING
        else StatusTone.NEUTRAL
    )

    provider_status = {
        ProviderState.CONNECTED: text["receiving"],
        ProviderState.STARTING: text["scanning"],
        ProviderState.DISCONNECTED: text["source_disconnected"],
        ProviderState.ERROR: text["source_error"],
        ProviderState.STOPPED: text["stopped"],
    }[snapshot.provider_state]
    provider_tone = (
        StatusTone.SUCCESS
        if snapshot.provider_state is ProviderState.CONNECTED
        else StatusTone.WARNING
        if snapshot.provider_state in {ProviderState.STARTING, ProviderState.ERROR}
        else StatusTone.NEUTRAL
    )
    if snapshot.reading_stale:
        provider_status = text["source_stale"]
        provider_tone = StatusTone.WARNING

    is_connected = snapshot.connection_state in {
        ConnectionState.CONNECTED,
        ConnectionState.MOCK,
    }
    is_running = is_connected and not snapshot.output_paused
    if error_message:
        status_message = text["connect_failed"].format(message=error_message)
    elif snapshot.output_paused:
        status_message = text["paused"]
    elif snapshot.manual_override_active:
        status_message = text["manual"]
    elif snapshot.reading_stale:
        status_message = text["stale"]
    elif snapshot.reading is None:
        status_message = text["waiting"]
    else:
        status_message = text["running"]

    return MainWindowState(
        bpm=snapshot.reading.bpm if snapshot.reading is not None else None,
        discord_status=discord_status,
        discord_tone=discord_tone,
        source_status=provider_status,
        source_tone=provider_tone,
        source_name=(
            snapshot.reading.source_name
            if snapshot.reading is not None and snapshot.reading.source_name
            else PROVIDER_SOURCE_NAMES.get(
                snapshot.provider_source_id,
                snapshot.provider_source_id or "Heart-rate source",
            )
        ),
        is_running=is_running,
        status_message=status_message,
    )


class QtMainPresenter(QObject):
    """Run core commands off the GUI thread and render immutable snapshots."""

    _command_finished = Signal(object)
    _snapshot_ready = Signal(object)

    def __init__(
        self,
        app: QApplication,
        runtime: HeartRateRuntime,
        *,
        language: str,
        mock_mode: bool,
        clear_presence_on_exit: bool,
        config: AppConfig | None = None,
        settings_manager: RuntimeSettingsManager | None = None,
        ble_scanner: BleDeviceScanner | None = None,
        developer_mode: bool = False,
    ) -> None:
        super().__init__()
        self._app = app
        self._runtime = runtime
        self._service: HeartRateService = runtime.service
        self._provider: HeartRateProvider = runtime.provider
        self._language = language if language in STATUS_TEXT else "en"
        self._mock_mode = mock_mode
        self._clear_presence_on_exit = clear_presence_on_exit
        self._settings_manager = settings_manager
        self._ble_scanner = ble_scanner
        self._developer_mode = developer_mode
        self._ble_scan_stop_event: Event | None = None
        self._window = None
        self._command_executor = ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="qt-command",
        )
        self._status_executor = ThreadPoolExecutor(
            max_workers=1,
            thread_name_prefix="qt-status",
        )
        self._pending_command_count = 0
        self._snapshot_pending = False
        self._shutdown = False
        self._last_error = ""
        self._settings_base_config = (
            settings_manager.config
            if settings_manager is not None
            else config
            or AppConfig(language=language, mock_mode=mock_mode)
        )
        self._settings_draft_config = self._settings_base_config
        self._ble_devices = self._initial_ble_devices(
            self._settings_base_config
        )
        self._settings_state = self._settings_state_from_config(
            self._settings_draft_config
        )
        self._manual_dialog = None
        self._manual_begin_pending = False
        self._themes = (
            ThemeMode.SYSTEM,
            ThemeMode.LIGHT,
            ThemeMode.DARK,
            ThemeMode.HIGH_CONTRAST,
        )
        self._theme_index = 0
        self._timer = QTimer(self)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._request_snapshot)
        self._command_finished.connect(self._on_command_finished)
        self._snapshot_ready.connect(self._on_snapshot_ready)

    def bind(self, window: object) -> None:
        self._window = window
        self._timer.start()
        self._request_snapshot()
        self.start_output()

    def start_output(self) -> None:
        if self._pending_command_count or self._shutdown:
            return
        if self._service.output_paused:
            self._submit_command(self._service.resume_output)
        elif self._service.connection_state not in {
            ConnectionState.CONNECTED,
            ConnectionState.MOCK,
            ConnectionState.CONNECTING,
        }:
            self._submit_command(self._runtime.start)

    def stop_output(self) -> None:
        if self._pending_command_count or self._shutdown:
            return
        self._submit_command(self._service.pause_output)

    def open_settings(self) -> None:
        if self._window is None or self._shutdown:
            return
        self._settings_draft_config = self._settings_base_config
        self._merge_current_ble_device()
        self._settings_state = self._settings_state_from_config(
            self._settings_draft_config,
            selected_category=self._settings_state.selected_category,
        )
        self._window.show_settings(self._settings_state)

    def select_settings_category(self, category: str) -> None:
        try:
            selected = SettingsCategory(category)
        except ValueError:
            return
        if selected is SettingsCategory.DEVELOPER and not self._settings_state.developer_mode:
            return
        self._settings_state = replace(
            self._settings_state,
            selected_category=selected,
            notice=SettingsNotice.NONE,
        )
        self._render_settings()

    def update_setting(self, field: str, value: object) -> None:
        replacements: dict[str, object]
        if field == "selected_provider" and value in {
            "ble-standard",
            "osc-heart-rate2osc",
        }:
            replacements = {
                field: value,
                "osc_compatibility_enabled": value == "osc-heart-rate2osc",
            }
        elif field == "mock_mode" and isinstance(value, bool):
            replacements = {field: value}
        elif field == "language" and value in {"auto", "zh-CN", "en", "ja"}:
            replacements = {field: value}
        elif field == "discord_output_language" and value in {
            "follow_ui",
            "zh-CN",
            "en",
            "ja",
        }:
            replacements = {field: value}
        elif field == "theme" and value in {"system", "light", "dark"}:
            replacements = {field: value}
        elif field in {"close_to_tray", "show_tray_close_notice"} and isinstance(
            value,
            bool,
        ):
            replacements = {field: value}
        elif field in {"osc_listen_port", "osc_relay_port"} and (
            isinstance(value, int)
            and not isinstance(value, bool)
            and 1 <= value <= 65_535
        ):
            replacements = {field: value}
        elif field == "osc_relay_enabled" and isinstance(value, bool):
            replacements = {field: value}
        elif field == "ble_device_id" and isinstance(value, str):
            option = next(
                (
                    device
                    for device in self._ble_devices
                    if device.device_id == value
                ),
                None,
            )
            if value and option is None:
                LOGGER.warning("Ignored unknown BLE device selection")
                return
            replacements = {
                "ble_device_id": value,
                "ble_device_name": option.label if option is not None else "",
            }
        elif field == "developer_client_id_input" and self._developer_mode:
            if not isinstance(value, str):
                return
            self._settings_state = replace(
                self._settings_state,
                developer_client_id_input=value.strip(),
                notice=SettingsNotice.NONE,
            )
            self._render_settings()
            return
        else:
            LOGGER.warning("Ignored invalid settings draft field=%s", field)
            return

        self._settings_draft_config = replace(
            self._settings_draft_config,
            **replacements,
        )
        if field == "language":
            self._apply_ui_language(
                resolve_ui_language(self._settings_draft_config.language)
            )
        elif field == "theme":
            apply_theme(self._app, ThemeMode(self._settings_draft_config.theme))
        self._settings_state = self._settings_state_from_config(
            self._settings_draft_config,
            selected_category=self._settings_state.selected_category,
        )
        self._render_settings()

    def apply_settings(self) -> None:
        if self._pending_command_count:
            return
        if self._settings_draft_config == self._settings_base_config:
            notice = SettingsNotice.NO_CHANGES
        elif self._settings_manager is None:
            notice = SettingsNotice.APPLY_PENDING
        else:
            self._settings_state = replace(
                self._settings_state,
                notice=SettingsNotice.APPLYING,
                notice_detail="",
            )
            self._render_settings()
            self._submit_command(
                lambda: self._settings_manager.apply(
                    self._settings_draft_config
                ),
                action="settings_apply",
            )
            return
        self._settings_state = self._settings_state_from_config(
            self._settings_draft_config,
            selected_category=self._settings_state.selected_category,
            notice=notice,
        )
        self._render_settings()

    def cancel_settings(self) -> None:
        self.cancel_ble_scan()
        self._restore_settings_preview()
        self._settings_draft_config = self._settings_base_config
        self._settings_state = self._settings_state_from_config(
            self._settings_base_config,
            selected_category=self._settings_state.selected_category,
        )
        if self._window is not None:
            self.cancel_ble_scan()
            self._window.show_main_page()

    def back_from_settings(self) -> None:
        if self._settings_draft_config != self._settings_base_config:
            self._settings_state = replace(
                self._settings_state,
                notice=SettingsNotice.UNSAVED_CHANGES,
            )
            self._render_settings()
            return
        if self._window is not None:
            self._window.show_main_page()

    def restore_settings_defaults(self) -> None:
        defaults = AppConfig()
        category = self._settings_state.selected_category
        if category is SettingsCategory.DATA_SOURCE:
            self.update_setting("selected_provider", defaults.selected_provider)
            self.update_setting("ble_device_id", defaults.ble_device_id)
        elif category is SettingsCategory.DISCORD:
            self.update_setting("mock_mode", defaults.mock_mode)
            self.update_setting(
                "discord_output_language",
                defaults.discord_output_language,
            )
        elif category is SettingsCategory.APPEARANCE:
            self.update_setting("language", defaults.language)
            self.update_setting("theme", defaults.theme)
        elif category is SettingsCategory.OSC:
            self.update_setting("osc_listen_port", defaults.osc_listen_port)
            self.update_setting(
                "osc_relay_enabled",
                defaults.osc_relay_enabled,
            )
            self.update_setting("osc_relay_port", defaults.osc_relay_port)
        elif category is SettingsCategory.BEHAVIOR:
            self.update_setting("close_to_tray", defaults.close_to_tray)
            self.update_setting(
                "show_tray_close_notice",
                defaults.show_tray_close_notice,
            )
        else:
            self._settings_state = replace(
                self._settings_state,
                notice=SettingsNotice.DEFAULTS_UNAVAILABLE,
            )
            self._render_settings()

    def start_ble_scan(self) -> None:
        if (
            self._ble_scanner is None
            or self._ble_scan_stop_event is not None
            or self._pending_command_count
            or self._shutdown
        ):
            return
        stop_event = Event()
        self._ble_scan_stop_event = stop_event
        self._settings_state = replace(
            self._settings_state,
            ble_scan_running=True,
            notice=SettingsNotice.NONE,
            notice_detail="",
        )
        self._render_settings()
        self._submit_command(
            lambda: self._ble_scanner.scan(
                stop_event,
                timeout_seconds=8.0,
            ),
            action="ble_scan",
        )

    def cancel_ble_scan(self) -> None:
        if self._ble_scan_stop_event is not None:
            self._ble_scan_stop_event.set()

    def confirm_developer_client_id(self) -> None:
        """Hot-switch to one numeric session-only developer ID."""

        value = self._settings_state.developer_client_id_input
        if (
            not self._developer_mode
            or not value.isdigit()
            or not 15 <= len(value) <= 25
        ):
            self._settings_state = replace(
                self._settings_state,
                notice=SettingsNotice.DEVELOPER_ID_INVALID,
            )
            self._render_settings()
            return
        LOGGER.info("Applying session-only developer Discord Client ID")
        self._apply_developer_client_id(value)

    def restore_official_client_id(self) -> None:
        """Hot-switch back to the build's official public ID."""

        if not self._developer_mode:
            return
        LOGGER.info("Restoring official Discord Client ID")
        self._apply_developer_client_id(official_discord_client_id())

    def open_manual_input(self) -> None:
        if self._shutdown:
            return
        if self._manual_dialog is None:
            from heart_rate_presence.ui_qt.manual_dialog import ManualInputDialog

            self._manual_dialog = ManualInputDialog(
                self,
                language=self._language,
                parent=self._window,
            )
            self._manual_dialog.finished.connect(self._manual_dialog_finished)
        self._manual_dialog.show()
        self._manual_dialog.raise_()
        self._manual_dialog.activateWindow()
        if (
            not self._service.manual_override_active
            and not self._manual_begin_pending
        ):
            self._manual_begin_pending = True
            self._submit_command(
                lambda: self._service.begin_manual_override(80),
                action="manual_begin",
            )

    def update_manual_input(self, raw_value: object) -> None:
        if self._shutdown or self._pending_command_count:
            return
        self._submit_command(
            lambda: self._service.update_manual_override(raw_value),
            action="manual_update",
        )

    def close_manual_input(self) -> None:
        if self._shutdown:
            return
        self._submit_command(
            self._service.end_manual_override,
            action="manual_end",
        )

    def set_language(self, language: str) -> None:
        if language in STATUS_TEXT:
            self._apply_ui_language(language)

    def cycle_theme(self) -> None:
        self._theme_index = (self._theme_index + 1) % len(self._themes)
        apply_theme(self._app, self._themes[self._theme_index])

    @property
    def current_config(self) -> AppConfig:
        """Return the last successfully persisted complete configuration."""

        return self._settings_base_config

    def suppress_tray_close_notice(self) -> None:
        """Persist the user's request not to show the close explanation again."""

        if (
            self._shutdown
            or not self._settings_base_config.show_tray_close_notice
            or self._settings_manager is None
        ):
            return
        candidate = replace(
            self._settings_base_config,
            show_tray_close_notice=False,
        )
        self._submit_command(
            lambda: self._settings_manager.apply(candidate),
            action="tray_notice_suppressed",
        )

    def shutdown(self) -> None:
        if self._shutdown:
            return
        self._shutdown = True
        if self._ble_scan_stop_event is not None:
            self._ble_scan_stop_event.set()
        self._timer.stop()
        self._runtime.stop(clear_presence=self._clear_presence_on_exit)
        self._command_executor.shutdown(wait=False, cancel_futures=True)
        self._status_executor.shutdown(wait=False, cancel_futures=True)

    def _submit_command(
        self,
        callback: Callable[[], object],
        *,
        action: str = "",
    ) -> None:
        self._pending_command_count += 1
        future = self._command_executor.submit(callback)
        future.add_done_callback(
            lambda completed: self._emit_command_result(completed, action)
        )

    def _emit_command_result(self, future: Future[object], action: str) -> None:
        try:
            self._command_finished.emit((action, future.result()))
        except Exception as exc:
            LOGGER.exception("Qt presenter command failed")
            self._command_finished.emit((action, exc))

    def _on_command_finished(self, payload: object) -> None:
        action, result = payload
        self._pending_command_count = max(0, self._pending_command_count - 1)
        if action == "ble_scan":
            self._finish_ble_scan(result)
            return
        if action == "settings_apply" and isinstance(
            result,
            RuntimeSettingsResult,
        ):
            self._finish_settings_apply(result)
            return
        if action == "tray_notice_suppressed" and isinstance(
            result,
            RuntimeSettingsResult,
        ):
            if result.ok:
                self._settings_base_config = result.config
                self._settings_draft_config = result.config
                self._settings_state = self._settings_state_from_config(
                    result.config,
                    selected_category=self._settings_state.selected_category,
                )
            else:
                LOGGER.warning(
                    "Could not persist tray close notice preference: %s",
                    result.message,
                )
            return
        if action == "manual_begin":
            self._manual_begin_pending = False
        if isinstance(result, Exception):
            self._last_error = str(result)
        elif not getattr(result, "ok", True):
            self._last_error = str(getattr(result, "message", result))
        else:
            self._last_error = ""
        if action.startswith("manual_") and self._manual_dialog is not None:
            self._manual_dialog.show_result(
                str(getattr(result, "message", result)),
                ok=bool(getattr(result, "ok", False)),
            )
        self._request_snapshot()

    def _request_snapshot(self) -> None:
        if self._snapshot_pending or self._shutdown:
            return
        self._snapshot_pending = True
        future = self._status_executor.submit(self._capture_snapshot)
        future.add_done_callback(self._emit_snapshot)

    def _render_settings(self) -> None:
        if self._window is not None:
            self._window.render_settings(self._settings_state)

    def _settings_state_from_config(
        self,
        config: AppConfig,
        *,
        selected_category: SettingsCategory = SettingsCategory.DATA_SOURCE,
        notice: SettingsNotice = SettingsNotice.NONE,
    ) -> SettingsState:
        return SettingsState(
            selected_category=selected_category,
            dirty=config != self._settings_base_config,
            developer_mode=self._developer_mode,
            notice=notice,
            selected_provider=config.selected_provider,
            mock_mode=config.mock_mode,
            language=config.language,
            discord_output_language=config.discord_output_language,
            theme=config.theme,
            close_to_tray=config.close_to_tray,
            show_tray_close_notice=config.show_tray_close_notice,
            official_client_id=official_discord_client_id(),
            current_client_id=config.discord_client_id,
            developer_client_id_input=(
                self._settings_state.developer_client_id_input
                if hasattr(self, "_settings_state")
                else ""
            ),
            osc_listen_port=config.osc_listen_port,
            osc_relay_enabled=config.osc_relay_enabled,
            osc_relay_port=config.osc_relay_port,
            ble_device_id=config.ble_device_id,
            ble_devices=self._ble_devices,
            ble_scan_running=self._ble_scan_stop_event is not None,
        )

    def _apply_developer_client_id(self, client_id: str) -> None:
        if self._pending_command_count or self._settings_manager is None:
            return
        candidate = replace(
            self._settings_base_config,
            discord_client_id=client_id,
        )
        self._settings_draft_config = candidate
        self._settings_state = self._settings_state_from_config(
            candidate,
            selected_category=SettingsCategory.DEVELOPER,
            notice=SettingsNotice.APPLYING,
        )
        self._render_settings()
        self._submit_command(
            lambda: self._settings_manager.apply(candidate),
            action="settings_apply",
        )

    @staticmethod
    def _initial_ble_devices(config: AppConfig) -> tuple[BleDeviceOption, ...]:
        if not config.ble_device_id:
            return ()
        return (
            BleDeviceOption(
                config.ble_device_id,
                config.ble_device_name or "Xiaomi Smart Band 10",
            ),
        )

    def _merge_current_ble_device(self) -> None:
        get_device = getattr(self._provider, "get_ble_device", None)
        if not callable(get_device):
            return
        option = get_device()
        if isinstance(option, BleDeviceOption):
            self._merge_ble_devices((option,))

    def _merge_ble_devices(
        self,
        devices: tuple[BleDeviceOption, ...],
    ) -> None:
        merged = {device.device_id: device for device in self._ble_devices}
        merged.update({device.device_id: device for device in devices})
        self._ble_devices = tuple(
            sorted(merged.values(), key=lambda item: item.device_id)
        )

    def _finish_ble_scan(self, result: object) -> None:
        self._ble_scan_stop_event = None
        if isinstance(result, Exception):
            notice = SettingsNotice.BLE_SCAN_FAILED
            detail = str(result)
        elif isinstance(result, BleDeviceScanResult):
            self._merge_ble_devices(result.devices)
            if result.cancelled:
                notice = SettingsNotice.BLE_SCAN_CANCELLED
            elif result.devices:
                notice = SettingsNotice.BLE_SCAN_COMPLETE
            else:
                notice = SettingsNotice.BLE_SCAN_EMPTY
            detail = ""
        else:
            notice = SettingsNotice.BLE_SCAN_FAILED
            detail = "Invalid scanner result"
        self._settings_state = self._settings_state_from_config(
            self._settings_draft_config,
            selected_category=self._settings_state.selected_category,
            notice=notice,
        )
        self._settings_state = replace(
            self._settings_state,
            notice_detail=detail,
        )
        self._render_settings()

    def _finish_settings_apply(self, result: RuntimeSettingsResult) -> None:
        if result.ok:
            self._runtime = result.runtime
            self._service = result.runtime.service
            self._provider = result.runtime.provider
            self._mock_mode = result.effective_mock_mode
            self._settings_base_config = result.config
            self._settings_draft_config = result.config
            self._settings_state = self._settings_state_from_config(
                result.config,
                selected_category=self._settings_state.selected_category,
                notice=SettingsNotice.APPLY_SUCCEEDED,
            )
            self._apply_ui_language(resolve_ui_language(result.config.language))
            apply_theme(self._app, ThemeMode(result.config.theme))
            self._last_error = ""
        else:
            self._settings_state = replace(
                self._settings_state,
                notice=SettingsNotice.APPLY_FAILED,
                notice_detail=result.message,
            )
        self._render_settings()
        self._request_snapshot()

    def _apply_ui_language(self, language: str) -> None:
        if language not in STATUS_TEXT:
            return
        self._language = language
        if self._window is not None:
            self._window.set_language(language)
        if self._manual_dialog is not None:
            self._manual_dialog.set_language(language)
        self._request_snapshot()

    def _restore_settings_preview(self) -> None:
        self._apply_ui_language(
            resolve_ui_language(self._settings_base_config.language)
        )
        apply_theme(self._app, ThemeMode(self._settings_base_config.theme))

    def _capture_snapshot(self) -> RuntimeSnapshot:
        provider_status = self._provider.get_status()
        return RuntimeSnapshot(
            connection_state=self._service.connection_state,
            provider_state=provider_status.state,
            reading=self._service.latest_reading,
            output_paused=self._service.output_paused,
            reading_stale=self._service.reading_stale,
            manual_override_active=self._service.manual_override_active,
            provider_message=provider_status.message,
            provider_source_id=self._provider.source_id,
        )

    def _emit_snapshot(self, future: Future[RuntimeSnapshot]) -> None:
        try:
            self._snapshot_ready.emit(future.result())
        except Exception as exc:
            LOGGER.exception("Qt presenter snapshot failed")
            self._snapshot_ready.emit(exc)

    def _on_snapshot_ready(self, snapshot: object) -> None:
        self._snapshot_pending = False
        if isinstance(snapshot, Exception):
            self._last_error = str(snapshot)
            return
        if self._window is not None:
            self._window.render(
                compose_main_window_state(
                    snapshot,
                    language=self._language,
                    mock_mode=self._mock_mode,
                    error_message=self._last_error,
                )
            )

    def _manual_dialog_finished(self) -> None:
        self._manual_dialog = None
