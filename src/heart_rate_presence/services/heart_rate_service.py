"""Heart-rate validation and output orchestration."""

from __future__ import annotations

import logging
from threading import RLock, Timer

from heart_rate_presence.coordinators import (
    InMemorySourceCoordinator,
    SourceCoordinator,
)
from heart_rate_presence.localization import Translator
from heart_rate_presence.models import (
    ConnectionState,
    HeartRateReading,
    ProviderState,
    ProviderStatus,
    ServiceResult,
)
from heart_rate_presence.outputs.base import HeartRateOutput
from heart_rate_presence.providers.base import HeartRateProvider

LOGGER = logging.getLogger(__name__)


class HeartRateService:
    """Validate input and coordinate one selected provider with one output."""

    def __init__(
        self,
        provider: HeartRateProvider,
        presence: HeartRateOutput,
        *,
        coordinator: SourceCoordinator | None = None,
        minimum_bpm: int = 0,
        maximum_bpm: int = 300,
        mock_mode: bool = False,
        translator: Translator | None = None,
        stale_timeout_seconds: float = 10.0,
        initial_output_paused: bool = False,
    ) -> None:
        if minimum_bpm >= maximum_bpm:
            raise ValueError("minimum_bpm must be less than maximum_bpm")
        if stale_timeout_seconds <= 0:
            raise ValueError("stale_timeout_seconds must be positive")
        self._provider = provider
        self._output = presence
        self._coordinator = coordinator or InMemorySourceCoordinator(
            selected_source_id=provider.source_id
        )
        self._minimum_bpm = minimum_bpm
        self._maximum_bpm = maximum_bpm
        self._mock_mode = mock_mode
        self._translator = translator or Translator("en")
        self._stale_timeout_seconds = stale_timeout_seconds
        self._connection_state = ConnectionState.DISCONNECTED
        self._latest_reading: HeartRateReading | None = None
        self._manual_submission_active = False
        self._output_paused = initial_output_paused
        self._reading_stale = False
        self._stale_generation = 0
        self._stale_timer: Timer | None = None
        self._lock = RLock()

    @property
    def connection_state(self) -> ConnectionState:
        with self._lock:
            return self._connection_state

    @property
    def latest_reading(self) -> HeartRateReading | None:
        with self._lock:
            return self._latest_reading

    @property
    def output_paused(self) -> bool:
        with self._lock:
            return self._output_paused

    @property
    def reading_stale(self) -> bool:
        with self._lock:
            return self._reading_stale

    @property
    def manual_override_active(self) -> bool:
        return self._coordinator.manual_override_active

    def connect(self) -> ServiceResult:
        with self._lock:
            self._connection_state = ConnectionState.CONNECTING
            try:
                self._output.start()
                self._connection_state = (
                    ConnectionState.MOCK
                    if self._mock_mode
                    else ConnectionState.CONNECTED
                )
                set_status_callback = getattr(
                    self._provider,
                    "set_status_callback",
                    None,
                )
                if callable(set_status_callback):
                    set_status_callback(self._on_provider_status)
                self._provider.start(self._on_reading)
            except Exception as exc:
                try:
                    self._provider.stop()
                except Exception:
                    LOGGER.exception("Provider cleanup failed after connection error")
                try:
                    self._output.stop()
                except Exception:
                    LOGGER.exception("Output cleanup failed after connection error")
                self._connection_state = ConnectionState.DISCONNECTED
                LOGGER.exception("Service connection failed")
                return ServiceResult(
                    False,
                    self._translator.text("service.connection_failed", error=exc),
                    connection_state=self._connection_state,
                )

            return ServiceResult(
                True,
                self._translator.text(
                    "service.mock_ready" if self._mock_mode else "service.connected"
                ),
                connection_state=self._connection_state,
            )

    def validate_bpm(self, raw_value: object) -> int:
        if raw_value is None:
            raise ValueError(self._translator.text("service.required"))
        if isinstance(raw_value, bool):
            raise ValueError(self._translator.text("service.whole_number"))

        if isinstance(raw_value, int):
            bpm = raw_value
        elif isinstance(raw_value, str):
            value = raw_value.strip()
            if not value:
                raise ValueError(self._translator.text("service.required"))
            try:
                bpm = int(value)
            except ValueError as exc:
                raise ValueError(self._translator.text("service.whole_number")) from exc
        else:
            raise ValueError(self._translator.text("service.whole_number"))

        if not self._minimum_bpm <= bpm <= self._maximum_bpm:
            raise ValueError(
                self._translator.text(
                    "service.out_of_range",
                    minimum=self._minimum_bpm,
                    maximum=self._maximum_bpm,
                )
            )
        return bpm

    def update_heart_rate(self, raw_value: object) -> ServiceResult:
        try:
            bpm = self.validate_bpm(raw_value)
        except ValueError as exc:
            return ServiceResult(False, str(exc), connection_state=self.connection_state)

        with self._lock:
            if self._connection_state not in {
                ConnectionState.CONNECTED,
                ConnectionState.MOCK,
            }:
                return ServiceResult(
                    False,
                    self._translator.text("service.not_connected"),
                    connection_state=self._connection_state,
                )
            submit_bpm = getattr(self._provider, "submit_bpm", None)
            if not callable(submit_bpm):
                return ServiceResult(
                    False,
                    self._translator.text("service.manual_unavailable"),
                    connection_state=self._connection_state,
                )
            try:
                self._manual_submission_active = True
                reading = submit_bpm(bpm)
                if not self._output_paused:
                    self._output.publish(reading)
            except Exception as exc:
                self._connection_state = ConnectionState.DISCONNECTED
                LOGGER.exception("Output update failed")
                return ServiceResult(
                    False,
                    self._translator.text("service.update_failed", error=exc),
                    connection_state=self._connection_state,
                )
            finally:
                self._manual_submission_active = False
            self._latest_reading = reading
            return ServiceResult(
                True,
                self._translator.text("service.updated", bpm=bpm),
                bpm=bpm,
                reading=reading,
                connection_state=self._connection_state,
            )

    def begin_manual_override(self, raw_value: object = 80) -> ServiceResult:
        """Temporarily route a manual debug value while monitoring continues."""

        try:
            bpm = self.validate_bpm(raw_value)
        except ValueError as exc:
            return ServiceResult(False, str(exc), connection_state=self.connection_state)
        with self._lock:
            if self._connection_state not in {
                ConnectionState.CONNECTED,
                ConnectionState.MOCK,
            }:
                return ServiceResult(
                    False,
                    self._translator.text("service.not_connected"),
                    connection_state=self._connection_state,
                )
            try:
                self._coordinator.begin_manual_override(bpm)
                reading = self._coordinator.get_output_reading()
            except Exception as exc:
                LOGGER.exception("Could not begin manual override")
                return ServiceResult(
                    False,
                    str(exc),
                    connection_state=self._connection_state,
                )
            try:
                if reading is not None and not self._output_paused:
                    self._output.publish(reading)
            except Exception as exc:
                self._coordinator.end_manual_override()
                self._connection_state = ConnectionState.DISCONNECTED
                LOGGER.exception("Could not publish initial manual override")
                return ServiceResult(
                    False,
                    str(exc),
                    connection_state=self._connection_state,
                )
            return ServiceResult(
                True,
                self._translator.text("service.updated", bpm=bpm),
                bpm=bpm,
                reading=reading,
                connection_state=self._connection_state,
            )

    def update_manual_override(self, raw_value: object) -> ServiceResult:
        """Publish the newest manual debug value without affecting monitoring."""

        try:
            bpm = self.validate_bpm(raw_value)
        except ValueError as exc:
            return ServiceResult(False, str(exc), connection_state=self.connection_state)
        with self._lock:
            if self._connection_state not in {
                ConnectionState.CONNECTED,
                ConnectionState.MOCK,
            }:
                return ServiceResult(
                    False,
                    self._translator.text("service.not_connected"),
                    connection_state=self._connection_state,
                )
            if not self._coordinator.manual_override_active:
                return ServiceResult(
                    False,
                    "Manual override is not active",
                    connection_state=self._connection_state,
                )
            try:
                self._coordinator.update_manual_override(bpm)
                reading = self._coordinator.get_output_reading()
            except Exception as exc:
                LOGGER.exception("Could not update manual override")
                return ServiceResult(
                    False,
                    str(exc),
                    connection_state=self._connection_state,
                )
            try:
                if reading is not None and not self._output_paused:
                    self._output.publish(reading)
            except Exception as exc:
                self._connection_state = ConnectionState.DISCONNECTED
                LOGGER.exception("Could not publish manual override")
                return ServiceResult(
                    False,
                    str(exc),
                    connection_state=self._connection_state,
                )
            return ServiceResult(
                True,
                self._translator.text("service.updated", bpm=bpm),
                bpm=bpm,
                reading=reading,
                connection_state=self._connection_state,
            )

    def end_manual_override(self) -> ServiceResult:
        """Restore the original device route without restarting acquisition."""

        with self._lock:
            if not self._coordinator.manual_override_active:
                return ServiceResult(
                    True,
                    self._translator.text("service.resumed"),
                    connection_state=self._connection_state,
                )
            try:
                self._coordinator.end_manual_override()
                reading = self._coordinator.get_output_reading()
            except Exception as exc:
                LOGGER.exception("Could not end manual override")
                return ServiceResult(
                    False,
                    str(exc),
                    connection_state=self._connection_state,
                )
            try:
                if not self._output_paused:
                    if reading is None:
                        self._output.clear()
                    else:
                        self._output.publish(reading)
            except Exception as exc:
                self._connection_state = ConnectionState.DISCONNECTED
                LOGGER.exception("Could not restore output after manual override")
                return ServiceResult(
                    False,
                    str(exc),
                    connection_state=self._connection_state,
                )
            return ServiceResult(
                True,
                self._translator.text("service.resumed"),
                bpm=reading.bpm if reading is not None else None,
                reading=reading,
                connection_state=self._connection_state,
            )

    def pause_output(self) -> ServiceResult:
        """Clear Presence and suppress publishing while acquisition continues."""

        with self._lock:
            if self._connection_state not in {
                ConnectionState.CONNECTED,
                ConnectionState.MOCK,
            }:
                return ServiceResult(
                    False,
                    self._translator.text("service.not_connected"),
                    connection_state=self._connection_state,
                )
            try:
                self._output.clear()
            except Exception as exc:
                self._connection_state = ConnectionState.DISCONNECTED
                LOGGER.exception("Output pause failed")
                return ServiceResult(
                    False,
                    self._translator.text("service.clear_failed", error=exc),
                    connection_state=self._connection_state,
                )
            self._output_paused = True
            return ServiceResult(
                True,
                self._translator.text("service.paused"),
                connection_state=self._connection_state,
            )

    def resume_output(self) -> ServiceResult:
        """Resume and publish the newest routed reading, when available."""

        with self._lock:
            if self._connection_state not in {
                ConnectionState.CONNECTED,
                ConnectionState.MOCK,
            }:
                return ServiceResult(
                    False,
                    self._translator.text("service.not_connected"),
                    connection_state=self._connection_state,
                )
            reading = self._coordinator.get_output_reading()
            try:
                if reading is not None:
                    self._output.publish(reading)
            except Exception as exc:
                self._connection_state = ConnectionState.DISCONNECTED
                LOGGER.exception("Output resume failed")
                return ServiceResult(
                    False,
                    self._translator.text("service.update_failed", error=exc),
                    connection_state=self._connection_state,
                )
            self._output_paused = False
            if reading is not None:
                self._latest_reading = reading
            return ServiceResult(
                True,
                self._translator.text("service.resumed"),
                bpm=reading.bpm if reading is not None else None,
                reading=reading,
                connection_state=self._connection_state,
            )

    def clear(self) -> ServiceResult:
        with self._lock:
            if self._connection_state not in {
                ConnectionState.CONNECTED,
                ConnectionState.MOCK,
            }:
                return ServiceResult(
                    False,
                    self._translator.text("service.not_connected"),
                    connection_state=self._connection_state,
                )
            try:
                self._output.clear()
            except Exception as exc:
                self._connection_state = ConnectionState.DISCONNECTED
                LOGGER.exception("Output clear failed")
                return ServiceResult(
                    False,
                    self._translator.text("service.clear_failed", error=exc),
                    connection_state=self._connection_state,
                )
            clear_provider = getattr(self._provider, "clear", None)
            if callable(clear_provider):
                clear_provider()
            self._coordinator.clear_source(self._provider.source_id)
            self._latest_reading = None
            self._reading_stale = False
            self._cancel_stale_timer_locked()
            return ServiceResult(
                True,
                self._translator.text("service.cleared"),
                connection_state=self._connection_state,
            )

    def close(self, *, clear_presence: bool = True) -> None:
        with self._lock:
            self._cancel_stale_timer_locked()
            if clear_presence and self._connection_state in {
                ConnectionState.CONNECTED,
                ConnectionState.MOCK,
            }:
                try:
                    self._output.clear()
                except Exception:
                    LOGGER.exception("Output cleanup failed during shutdown")
            try:
                self._provider.stop()
            except Exception:
                LOGGER.exception("Provider stop failed during shutdown")
            try:
                self._output.stop()
            except Exception:
                LOGGER.exception("Output stop failed during shutdown")
            finally:
                set_status_callback = getattr(
                    self._provider,
                    "set_status_callback",
                    None,
                )
                if callable(set_status_callback):
                    set_status_callback(None)
                self._connection_state = ConnectionState.DISCONNECTED

    def _on_reading(self, reading: HeartRateReading) -> None:
        """Validate and route an automatic Provider reading to the output."""

        LOGGER.debug(
            "Received heart-rate reading: source_id=%s bpm=%d",
            reading.source_id,
            reading.bpm,
        )
        try:
            self.validate_bpm(reading.bpm)
        except ValueError:
            LOGGER.warning(
                "Rejected out-of-range provider reading: source_id=%s bpm=%d",
                reading.source_id,
                reading.bpm,
            )
            return

        with self._lock:
            self._coordinator.register_reading(reading)
            if self._manual_submission_active:
                return
            if self._connection_state not in {
                ConnectionState.CONNECTED,
                ConnectionState.MOCK,
            }:
                return
            self._latest_reading = reading
            self._reading_stale = False
            self._schedule_stale_timer_locked(reading)
            routed_reading = self._coordinator.get_output_reading()
            if routed_reading is not reading:
                return
            if self._output_paused:
                return
            try:
                self._output.publish(reading)
            except Exception:
                self._connection_state = ConnectionState.DISCONNECTED
                LOGGER.exception(
                    "Automatic provider output failed: source_id=%s",
                    reading.source_id,
                )
                return

    def _on_provider_status(self, status: ProviderStatus) -> None:
        """Clear current output when the selected device disconnects."""

        if status.state not in {ProviderState.DISCONNECTED, ProviderState.ERROR}:
            return
        with self._lock:
            self._latest_reading = None
            self._reading_stale = False
            self._cancel_stale_timer_locked()
            self._coordinator.clear_source(status.source_id)
            if self._coordinator.manual_override_active:
                return
            if self._output_paused or self._connection_state not in {
                ConnectionState.CONNECTED,
                ConnectionState.MOCK,
            }:
                return
            try:
                self._output.clear()
            except Exception:
                self._connection_state = ConnectionState.DISCONNECTED
                LOGGER.exception(
                    "Could not clear output after provider disconnect: source_id=%s",
                    status.source_id,
                )

    def _schedule_stale_timer_locked(self, reading: HeartRateReading) -> None:
        self._cancel_stale_timer_locked()
        self._stale_generation += 1
        generation = self._stale_generation
        timer = Timer(
            self._stale_timeout_seconds,
            self._expire_reading,
            args=(reading.source_id, generation),
        )
        timer.daemon = True
        self._stale_timer = timer
        timer.start()

    def _cancel_stale_timer_locked(self) -> None:
        timer, self._stale_timer = self._stale_timer, None
        self._stale_generation += 1
        if timer is not None:
            timer.cancel()

    def _expire_reading(self, source_id: str, generation: int) -> None:
        with self._lock:
            if generation != self._stale_generation:
                return
            self._stale_timer = None
            self._latest_reading = None
            self._reading_stale = True
            self._coordinator.clear_source(source_id)
            if self._coordinator.manual_override_active:
                return
            if self._output_paused or self._connection_state not in {
                ConnectionState.CONNECTED,
                ConnectionState.MOCK,
            }:
                return
            try:
                self._output.clear()
            except Exception:
                self._connection_state = ConnectionState.DISCONNECTED
                LOGGER.exception(
                    "Could not clear stale output: source_id=%s",
                    source_id,
                )
