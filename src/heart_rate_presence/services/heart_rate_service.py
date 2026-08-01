"""Heart-rate validation and presence orchestration."""

from __future__ import annotations

import logging
from threading import RLock

from heart_rate_presence.models import ConnectionState, ServiceResult
from heart_rate_presence.presence.base import DiscordPresenceClient
from heart_rate_presence.providers.base import MutableHeartRateProvider

LOGGER = logging.getLogger(__name__)


class HeartRateService:
    """Validate input and coordinate a provider with a presence adapter."""

    def __init__(
        self,
        provider: MutableHeartRateProvider,
        presence: DiscordPresenceClient,
        *,
        minimum_bpm: int = 30,
        maximum_bpm: int = 240,
        mock_mode: bool = False,
    ) -> None:
        if minimum_bpm >= maximum_bpm:
            raise ValueError("minimum_bpm must be less than maximum_bpm")
        self._provider = provider
        self._presence = presence
        self._minimum_bpm = minimum_bpm
        self._maximum_bpm = maximum_bpm
        self._mock_mode = mock_mode
        self._connection_state = ConnectionState.DISCONNECTED
        self._lock = RLock()

    @property
    def connection_state(self) -> ConnectionState:
        with self._lock:
            return self._connection_state

    def connect(self) -> ServiceResult:
        with self._lock:
            self._connection_state = ConnectionState.CONNECTING
            try:
                self._presence.connect()
            except Exception as exc:  # external adapter boundary
                self._connection_state = ConnectionState.DISCONNECTED
                LOGGER.exception("Presence connection failed")
                return ServiceResult(
                    False,
                    f"Discord connection failed: {exc}",
                    connection_state=self._connection_state,
                )

            self._connection_state = (
                ConnectionState.MOCK if self._mock_mode else ConnectionState.CONNECTED
            )
            return ServiceResult(
                True,
                "Mock mode ready" if self._mock_mode else "Discord connected",
                connection_state=self._connection_state,
            )

    def validate_bpm(self, raw_value: object) -> int:
        if raw_value is None:
            raise ValueError("Heart rate is required.")
        if isinstance(raw_value, bool):
            raise ValueError("Heart rate must be a whole number.")

        if isinstance(raw_value, int):
            bpm = raw_value
        elif isinstance(raw_value, str):
            value = raw_value.strip()
            if not value:
                raise ValueError("Heart rate is required.")
            try:
                bpm = int(value)
            except ValueError as exc:
                raise ValueError("Heart rate must be a whole number.") from exc
        else:
            raise ValueError("Heart rate must be a whole number.")

        if not self._minimum_bpm <= bpm <= self._maximum_bpm:
            raise ValueError(
                f"Heart rate must be between {self._minimum_bpm} and "
                f"{self._maximum_bpm} BPM."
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
                    "Discord presence is not connected.",
                    connection_state=self._connection_state,
                )
            try:
                self._presence.update_heart_rate(bpm)
            except Exception as exc:  # external adapter boundary
                self._connection_state = ConnectionState.DISCONNECTED
                LOGGER.exception("Presence update failed")
                return ServiceResult(
                    False,
                    f"Could not update Discord presence: {exc}",
                    connection_state=self._connection_state,
                )
            self._provider.set_latest(bpm)
            return ServiceResult(
                True,
                f"Presence updated to {bpm} BPM.",
                bpm=bpm,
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
                    "Discord presence is not connected.",
                    connection_state=self._connection_state,
                )
            try:
                self._presence.clear()
            except Exception as exc:  # external adapter boundary
                self._connection_state = ConnectionState.DISCONNECTED
                LOGGER.exception("Presence clear failed")
                return ServiceResult(
                    False,
                    f"Could not clear Discord presence: {exc}",
                    connection_state=self._connection_state,
                )
            self._provider.set_latest(None)
            return ServiceResult(
                True,
                "Discord presence cleared.",
                connection_state=self._connection_state,
            )

    def close(self, *, clear_presence: bool = True) -> None:
        with self._lock:
            if clear_presence and self._connection_state in {
                ConnectionState.CONNECTED,
                ConnectionState.MOCK,
            }:
                try:
                    self._presence.clear()
                except Exception:
                    LOGGER.exception("Presence cleanup failed during shutdown")
            try:
                self._presence.close()
            except Exception:
                LOGGER.exception("Presence close failed during shutdown")
            finally:
                self._connection_state = ConnectionState.DISCONNECTED
