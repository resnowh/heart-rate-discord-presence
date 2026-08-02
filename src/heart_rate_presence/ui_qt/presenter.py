"""Production presenter between the PySide6 view and the application core."""

from __future__ import annotations

import logging
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QApplication, QMessageBox

from heart_rate_presence.models import ConnectionState, HeartRateReading, ProviderState
from heart_rate_presence.providers.base import HeartRateProvider
from heart_rate_presence.runtime import HeartRateRuntime
from heart_rate_presence.services.heart_rate_service import HeartRateService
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
        "settings_title": "设置",
        "settings_body": "设置窗口将在下一阶段接入；当前配置来自用户配置文件。",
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
        "settings_title": "Settings",
        "settings_body": (
            "The settings window will be connected next. Current values come "
            "from the user configuration file."
        ),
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
        "settings_title": "設定",
        "settings_body": "設定画面は次の段階で接続します。現在はユーザー設定ファイルを使用します。",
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
    ) -> None:
        super().__init__()
        self._app = app
        self._runtime = runtime
        self._service: HeartRateService = runtime.service
        self._provider: HeartRateProvider = runtime.provider
        self._language = language if language in STATUS_TEXT else "en"
        self._mock_mode = mock_mode
        self._clear_presence_on_exit = clear_presence_on_exit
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
        if self._window is None:
            return
        text = STATUS_TEXT[self._language]
        QMessageBox.information(
            self._window,
            text["settings_title"],
            text["settings_body"],
        )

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
            self._language = language
            if self._manual_dialog is not None:
                self._manual_dialog.set_language(language)
            self._request_snapshot()

    def cycle_theme(self) -> None:
        self._theme_index = (self._theme_index + 1) % len(self._themes)
        apply_theme(self._app, self._themes[self._theme_index])

    def shutdown(self) -> None:
        if self._shutdown:
            return
        self._shutdown = True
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
