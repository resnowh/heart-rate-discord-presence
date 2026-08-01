"""Framework-neutral state rendered by the Qt main window."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class StatusTone(StrEnum):
    """Semantic status tone; labels remain the primary status signal."""

    NEUTRAL = "neutral"
    SUCCESS = "success"
    WARNING = "warning"


@dataclass(frozen=True, slots=True)
class MainWindowState:
    """Complete display state for one main-window render."""

    bpm: int | None
    discord_status: str
    discord_tone: StatusTone
    source_status: str
    source_tone: StatusTone
    source_name: str
    is_running: bool
    status_message: str

