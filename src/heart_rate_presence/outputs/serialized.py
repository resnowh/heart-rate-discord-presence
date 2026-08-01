"""Serialize all operations for a thread-affine output adapter."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from queue import Queue
from threading import Event, RLock, Thread
from typing import Any

from heart_rate_presence.models import HeartRateReading
from heart_rate_presence.outputs.base import HeartRateOutput


@dataclass(slots=True)
class _Command:
    callback: Callable[..., Any]
    args: tuple[Any, ...] = ()
    done: Event = field(default_factory=Event)
    error: BaseException | None = None


class SerializedHeartRateOutput:
    """Run connect, publish, clear, and close on one dedicated thread."""

    def __init__(
        self,
        output: HeartRateOutput,
        *,
        operation_timeout: float = 10.0,
    ) -> None:
        if operation_timeout <= 0:
            raise ValueError("operation_timeout must be positive")
        self._output = output
        self._operation_timeout = operation_timeout
        self._commands: Queue[_Command | None] = Queue()
        self._thread: Thread | None = None
        self._lock = RLock()

    def start(self) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                raise RuntimeError("Serialized output is already started")
            self._commands = Queue()
            self._thread = Thread(
                target=self._run,
                name="heart-rate-output",
                daemon=True,
            )
            self._thread.start()
        try:
            self._call(self._output.start)
        except BaseException:
            self._shutdown_worker()
            raise

    def publish(self, reading: HeartRateReading) -> None:
        self._call(self._output.publish, reading)

    def clear(self) -> None:
        self._call(self._output.clear)

    def stop(self) -> None:
        with self._lock:
            thread = self._thread
        if thread is None:
            return
        error: BaseException | None = None
        try:
            self._call(self._output.stop)
        except BaseException as exc:
            error = exc
        finally:
            self._shutdown_worker()
        if error is not None:
            raise error

    def _call(self, callback: Callable[..., Any], *args: Any) -> None:
        with self._lock:
            thread = self._thread
        if thread is None or not thread.is_alive():
            raise RuntimeError("Serialized output is not started")
        command = _Command(callback=callback, args=args)
        self._commands.put(command)
        if not command.done.wait(timeout=self._operation_timeout):
            raise TimeoutError("Serialized output operation timed out")
        if command.error is not None:
            raise command.error

    def _run(self) -> None:
        while True:
            command = self._commands.get()
            if command is None:
                return
            try:
                command.callback(*command.args)
            except BaseException as exc:
                command.error = exc
            finally:
                command.done.set()

    def _shutdown_worker(self) -> None:
        with self._lock:
            thread, self._thread = self._thread, None
        if thread is None:
            return
        self._commands.put(None)
        thread.join(timeout=self._operation_timeout)
        if thread.is_alive():
            raise TimeoutError("Serialized output worker did not stop")
