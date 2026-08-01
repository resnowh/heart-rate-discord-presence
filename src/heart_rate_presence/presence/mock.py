"""In-memory presence adapter for development and tests."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from heart_rate_presence.models import HeartRateReading

LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class MockDiscordPresenceClient:
    """Record operations instead of connecting to Discord."""

    connected: bool = False
    current_bpm: int | None = None
    updates: list[int] = field(default_factory=list)
    readings: list[HeartRateReading] = field(default_factory=list)
    clear_count: int = 0
    closed: bool = False

    def start(self) -> None:
        self.connect()

    def connect(self) -> None:
        self.connected = True
        self.closed = False
        LOGGER.info("Mock Discord presence connected")

    def publish(self, reading: HeartRateReading) -> None:
        if not self.connected:
            raise RuntimeError("Mock presence is not connected")
        self.current_bpm = reading.bpm
        self.updates.append(reading.bpm)
        self.readings.append(reading)
        LOGGER.info(
            "Mock presence update: bpm=%d source_id=%s",
            reading.bpm,
            reading.source_id,
        )

    def update_heart_rate(self, bpm: int) -> None:
        self.publish(
            HeartRateReading.now(
                bpm,
                source_id="manual",
                source_name="Manual input",
            )
        )

    def clear(self) -> None:
        if not self.connected:
            raise RuntimeError("Mock presence is not connected")
        self.current_bpm = None
        self.clear_count += 1
        LOGGER.info("Mock presence cleared")

    def stop(self) -> None:
        self.close()

    def close(self) -> None:
        self.connected = False
        self.closed = True
        LOGGER.info("Mock Discord presence closed")
