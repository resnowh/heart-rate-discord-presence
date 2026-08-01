"""Shared domain models."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum


class ConnectionState(StrEnum):
    """User-visible state of the selected presence client."""

    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    MOCK = "mock"


class ProviderState(StrEnum):
    """Lifecycle state of a heart-rate input provider."""

    STOPPED = "stopped"
    STARTING = "starting"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class ProviderStatus:
    """Provider state exposed to the service and GUI."""

    source_id: str
    state: ProviderState
    message: str = ""


@dataclass(frozen=True, slots=True)
class HeartRateReading:
    """Technology-independent heart-rate sample."""

    bpm: int
    source_id: str
    timestamp: datetime
    source_name: str | None = None
    connected: bool = True
    rr_intervals: tuple[float, ...] = ()
    battery_percent: int | None = None

    def __post_init__(self) -> None:
        if isinstance(self.bpm, bool) or not isinstance(self.bpm, int):
            raise TypeError("bpm must be an integer")
        if not self.source_id.strip():
            raise ValueError("source_id must not be empty")
        if self.timestamp.tzinfo is None:
            raise ValueError("timestamp must be timezone-aware")
        if self.battery_percent is not None and not 0 <= self.battery_percent <= 100:
            raise ValueError("battery_percent must be between 0 and 100")

    @classmethod
    def now(
        cls,
        bpm: int,
        *,
        source_id: str,
        source_name: str | None = None,
    ) -> HeartRateReading:
        """Create a reading timestamped in UTC."""

        return cls(
            bpm=bpm,
            source_id=source_id,
            source_name=source_name,
            timestamp=datetime.now(UTC),
        )


@dataclass(frozen=True, slots=True)
class ServiceResult:
    """Result returned across the service/UI boundary."""

    ok: bool
    message: str
    bpm: int | None = None
    reading: HeartRateReading | None = None
    connection_state: ConnectionState | None = None
