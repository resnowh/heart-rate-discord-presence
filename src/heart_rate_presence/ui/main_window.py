"""Main Tkinter window."""

from __future__ import annotations

import logging
import tkinter as tk
from concurrent.futures import Future, ThreadPoolExecutor
from tkinter import ttk
from typing import Any

from heart_rate_presence.localization import Translator
from heart_rate_presence.models import ConnectionState, ServiceResult
from heart_rate_presence.services.heart_rate_service import HeartRateService

LOGGER = logging.getLogger(__name__)
POLL_INTERVAL_MS = 50

STATE_KEYS = {
    ConnectionState.CONNECTING: "state.connecting",
    ConnectionState.CONNECTED: "state.connected",
    ConnectionState.DISCONNECTED: "state.disconnected",
    ConnectionState.MOCK: "state.mock",
}


class MainWindow:
    """Render the current GUI and marshal background results to Tk."""

    def __init__(
        self,
        root: tk.Tk,
        service: HeartRateService,
        *,
        translator: Translator | None = None,
        clear_presence_on_exit: bool = True,
    ) -> None:
        self._root = root
        self._service = service
        self._translator = translator or Translator("en")
        self._clear_presence_on_exit = clear_presence_on_exit
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="discord-rpc")
        self._future: Future[Any] | None = None
        self._operation = ""
        self._closing = False
        self._shutdown_submitted = False

        self._bpm_var = tk.StringVar(value="80")
        self._connection_var = tk.StringVar(
            value=self._discord_state(ConnectionState.CONNECTING)
        )
        self._current_var = tk.StringVar(
            value=self._translator.text("ui.current_none")
        )
        self._message_var = tk.StringVar(
            value=self._translator.text("ui.connecting")
        )

        self._configure_window()
        self._build_widgets()
        self._set_busy(True)
        self._submit("connect", self._service.connect)

    def _configure_window(self) -> None:
        self._root.title(self._translator.text("ui.window_title"))
        self._root.resizable(False, False)
        self._root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_widgets(self) -> None:
        outer = ttk.Frame(self._root, padding=24)
        outer.grid(row=0, column=0, sticky="nsew")
        outer.columnconfigure(0, weight=1)

        title = ttk.Label(
            outer,
            text=self._translator.text("ui.heading"),
            font=("Segoe UI", 16, "bold"),
        )
        title.grid(row=0, column=0, columnspan=3, pady=(0, 20))

        ttk.Label(outer, text=self._translator.text("ui.heart_rate")).grid(
            row=1,
            column=0,
            sticky="e",
            padx=(0, 8),
        )
        self._entry = ttk.Entry(
            outer,
            textvariable=self._bpm_var,
            width=8,
            justify="center",
            font=("Segoe UI", 12),
        )
        self._entry.grid(row=1, column=1)
        self._entry.bind("<Return>", self._on_enter)
        ttk.Label(outer, text="BPM").grid(row=1, column=2, sticky="w", padx=(8, 0))

        button_frame = ttk.Frame(outer)
        button_frame.grid(row=2, column=0, columnspan=3, pady=(18, 12))
        self._update_button = ttk.Button(
            button_frame,
            text=self._translator.text("ui.update"),
            command=self._on_update,
        )
        self._update_button.grid(row=0, column=0, padx=(0, 8))
        self._clear_button = ttk.Button(
            button_frame,
            text=self._translator.text("ui.clear"),
            command=self._on_clear,
        )
        self._clear_button.grid(row=0, column=1)

        status_frame = ttk.LabelFrame(
            outer,
            text=self._translator.text("ui.status"),
            padding=12,
        )
        status_frame.grid(row=3, column=0, columnspan=3, sticky="ew")
        self._connection_label = ttk.Label(
            status_frame,
            textvariable=self._connection_var,
        )
        self._connection_label.grid(row=0, column=0, sticky="w")
        self._retry_button = ttk.Button(
            status_frame,
            text=self._translator.text("ui.retry"),
            command=self._on_retry,
        )
        self._retry_button.grid(row=0, column=1, padx=(16, 0))
        ttk.Label(status_frame, textvariable=self._current_var).grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(6, 0),
        )

        self._message_label = tk.Label(
            outer,
            textvariable=self._message_var,
            anchor="w",
            justify="left",
            fg="#555555",
            font=("Segoe UI", 9),
        )
        self._message_label.grid(
            row=4,
            column=0,
            columnspan=3,
            sticky="ew",
            pady=(12, 0),
        )
        self._entry.focus_set()

    def _discord_state(self, state: ConnectionState) -> str:
        return self._translator.text(
            "ui.discord_state",
            state=self._translator.text(STATE_KEYS[state]),
        )

    def _submit(self, operation: str, callback: Any) -> None:
        if self._future is not None and not self._future.done():
            return
        self._operation = operation
        self._future = self._executor.submit(callback)
        self._root.after(POLL_INTERVAL_MS, self._poll_future)

    def _poll_future(self) -> None:
        future = self._future
        if future is None:
            return
        if not future.done():
            self._root.after(POLL_INTERVAL_MS, self._poll_future)
            return

        operation = self._operation
        self._future = None
        try:
            result = future.result()
        except Exception as exc:
            LOGGER.exception("Unexpected background operation failure")
            result = ServiceResult(
                False,
                self._translator.text("ui.unexpected_error", error=exc),
            )

        if self._closing:
            if operation == "shutdown":
                self._executor.shutdown(wait=False, cancel_futures=True)
                self._root.destroy()
            else:
                self._begin_shutdown()
            return

        if isinstance(result, ServiceResult):
            self._apply_result(operation, result)
        self._set_busy(False)

    def _apply_result(self, operation: str, result: ServiceResult) -> None:
        state = result.connection_state or self._service.connection_state
        self._connection_var.set(self._discord_state(state))
        self._message_var.set(result.message)
        self._message_label.configure(fg="#1d6b35" if result.ok else "#a32020")

        if operation == "update" and result.ok and result.bpm is not None:
            self._current_var.set(
                self._translator.text("ui.current_bpm", bpm=result.bpm)
            )
        elif operation == "clear" and result.ok:
            self._current_var.set(self._translator.text("ui.current_none"))

    def _set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        connected = self._service.connection_state in {
            ConnectionState.CONNECTED,
            ConnectionState.MOCK,
        }
        self._update_button.configure(
            state="normal" if connected and not busy else "disabled"
        )
        self._clear_button.configure(
            state="normal" if connected and not busy else "disabled"
        )
        self._retry_button.configure(
            state="normal" if not connected and not busy and not self._closing else "disabled"
        )
        self._entry.configure(
            state=state if not connected else ("disabled" if busy else "normal")
        )

    def _on_enter(self, _event: tk.Event[Any]) -> str:
        self._on_update()
        return "break"

    def _on_update(self) -> None:
        if self._closing:
            return
        raw_value = self._bpm_var.get()
        self._set_busy(True)
        self._message_var.set(self._translator.text("ui.updating"))
        self._message_label.configure(fg="#555555")
        self._submit("update", lambda: self._service.update_heart_rate(raw_value))

    def _on_clear(self) -> None:
        if self._closing:
            return
        self._set_busy(True)
        self._message_var.set(self._translator.text("ui.clearing"))
        self._message_label.configure(fg="#555555")
        self._submit("clear", self._service.clear)

    def _on_retry(self) -> None:
        if self._closing:
            return
        self._connection_var.set(self._discord_state(ConnectionState.CONNECTING))
        self._message_var.set(self._translator.text("ui.reconnecting"))
        self._message_label.configure(fg="#555555")
        self._set_busy(True)
        self._submit("connect", self._service.connect)

    def _on_close(self) -> None:
        if self._closing:
            return
        self._closing = True
        self._set_busy(True)
        self._message_var.set(self._translator.text("ui.closing"))
        self._message_label.configure(fg="#555555")
        if self._future is None:
            self._begin_shutdown()

    def _begin_shutdown(self) -> None:
        if self._shutdown_submitted:
            return
        self._shutdown_submitted = True
        self._submit(
            "shutdown",
            lambda: self._service.close(
                clear_presence=self._clear_presence_on_exit
            ),
        )
