"""Application logging setup."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from heart_rate_presence.config import app_data_directory

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"


def default_log_directory() -> Path:
    return app_data_directory() / "logs"


def configure_logging(log_directory: Path | None = None) -> Path | None:
    """Configure console and rotating file logging.

    Returns the log file path, or ``None`` when the file handler could not be
    created. Logging remains available through stderr in that case.
    """

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    formatter = logging.Formatter(LOG_FORMAT)

    if not any(getattr(handler, "_hrdp_console", False) for handler in root_logger.handlers):
        console = logging.StreamHandler()
        console.setFormatter(formatter)
        console._hrdp_console = True  # type: ignore[attr-defined]
        root_logger.addHandler(console)

    directory = log_directory or default_log_directory()
    log_path = directory / "heart-rate-presence.log"
    try:
        directory.mkdir(parents=True, exist_ok=True)
        resolved = str(log_path.resolve())
        file_exists = any(
            isinstance(handler, RotatingFileHandler)
            and getattr(handler, "baseFilename", None) == resolved
            for handler in root_logger.handlers
        )
        if not file_exists:
            file_handler = RotatingFileHandler(
                log_path,
                maxBytes=1_000_000,
                backupCount=3,
                encoding="utf-8",
            )
            file_handler.setFormatter(formatter)
            root_logger.addHandler(file_handler)
        return log_path
    except OSError as exc:
        logging.getLogger(__name__).warning("File logging unavailable: %s", exc)
        return None
