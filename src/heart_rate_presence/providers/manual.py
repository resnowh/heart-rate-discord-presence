"""Manual heart-rate input provider."""

from __future__ import annotations


class ManualHeartRateProvider:
    """In-memory holder for BPM values validated by the service."""

    def __init__(self) -> None:
        self._latest: int | None = None

    def get_latest(self) -> int | None:
        return self._latest

    def set_latest(self, bpm: int | None) -> None:
        self._latest = bpm
