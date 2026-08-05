"""Portable application paths and transactional legacy-data migration."""

from __future__ import annotations

import ctypes
import os
import shutil
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from heart_rate_presence.config import (
    APP_DIRECTORY_NAME,
    AppConfig,
    read_config_strict,
    save_config,
    with_official_client_id,
)


class PortableStorageError(RuntimeError):
    """Raised when portable storage cannot be prepared or migrated safely."""


class MigrationChoice(StrEnum):
    """Explicit legacy-data decisions offered at first portable startup."""

    MIGRATE = "migrate"
    FRESH = "fresh"


@dataclass(frozen=True, slots=True)
class PortableStorageLayout:
    """All application-owned paths for one portable installation."""

    root: Path
    data: Path
    logs: Path
    config: Path
    legacy: Path


def application_root() -> Path:
    """Return the executable folder, or project root during source development."""

    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def legacy_data_directory() -> Path:
    """Return the former per-user data location without creating it."""

    base = os.environ.get("APPDATA")
    if base:
        return Path(base) / APP_DIRECTORY_NAME
    return Path.home() / f".{APP_DIRECTORY_NAME}"


def storage_layout(
    root: Path | None = None,
    *,
    legacy: Path | None = None,
) -> PortableStorageLayout:
    """Resolve portable and legacy paths without mutating the filesystem."""

    resolved_root = (root or application_root()).resolve()
    data = resolved_root / "data"
    return PortableStorageLayout(
        root=resolved_root,
        data=data,
        logs=resolved_root / "logs",
        config=data / "config.json",
        legacy=(legacy or legacy_data_directory()).resolve(),
    )


def prepare_portable_storage(
    layout: PortableStorageLayout,
) -> PortableStorageLayout:
    """Create and prove both portable directories writable."""

    for directory in (layout.data, layout.logs):
        try:
            directory.mkdir(parents=True, exist_ok=True)
            descriptor, probe_name = tempfile.mkstemp(
                dir=directory,
                prefix=".write-test-",
                suffix=".tmp",
            )
            os.close(descriptor)
            Path(probe_name).unlink()
        except OSError as exc:
            raise PortableStorageError(
                f"Application directory is not writable: {directory}"
            ) from exc
    return layout


def migration_required(layout: PortableStorageLayout) -> bool:
    """Return whether a distinct legacy directory still needs a decision."""

    return layout.legacy != layout.data and layout.legacy.exists()


def migrate_legacy_data(
    layout: PortableStorageLayout,
    choice: MigrationChoice,
    *,
    recycle: Callable[[Path], None] | None = None,
) -> AppConfig:
    """Activate migrated/default config, then retire legacy data atomically."""

    if not migration_required(layout):
        return (
            read_config_strict(layout.config)
            if layout.config.exists()
            else AppConfig()
        )

    config_before = _read_optional(layout.config)
    backup_path = layout.config.with_name(f"{layout.config.name}.bak")
    backup_before = _read_optional(backup_path)
    copied_logs: list[Path] = []
    try:
        if choice is MigrationChoice.MIGRATE:
            legacy_config_path = layout.legacy / "config.json"
            config = (
                read_config_strict(legacy_config_path)
                if legacy_config_path.exists()
                else AppConfig()
            )
            copied_logs = _copy_legacy_logs(layout)
        elif choice is MigrationChoice.FRESH:
            config = AppConfig()
        else:
            raise PortableStorageError("Unknown migration choice")

        config = with_official_client_id(config)
        save_config(config, layout.config)
        read_config_strict(layout.config)
        (recycle or send_to_recycle_bin)(layout.legacy)
        return config
    except Exception as exc:
        _restore_optional(layout.config, config_before)
        _restore_optional(backup_path, backup_before)
        for path in copied_logs:
            path.unlink(missing_ok=True)
        if isinstance(exc, PortableStorageError):
            raise
        raise PortableStorageError(
            "Could not migrate legacy data; the old directory was preserved"
        ) from exc


def send_to_recycle_bin(path: Path) -> None:
    """Move one directory to the Windows Recycle Bin without deleting it."""

    if sys.platform != "win32":
        raise PortableStorageError("Recycle Bin migration requires Windows")

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [
            ("hwnd", ctypes.c_void_p),
            ("wFunc", ctypes.c_uint),
            ("pFrom", ctypes.c_wchar_p),
            ("pTo", ctypes.c_wchar_p),
            ("fFlags", ctypes.c_ushort),
            ("fAnyOperationsAborted", ctypes.c_int),
            ("hNameMappings", ctypes.c_void_p),
            ("lpszProgressTitle", ctypes.c_wchar_p),
        ]

    source = _recycle_source_buffer(path)
    operation = SHFILEOPSTRUCTW()
    operation.wFunc = 3  # FO_DELETE
    operation.pFrom = ctypes.cast(source, ctypes.c_wchar_p)
    operation.fFlags = (
        0x0040 | 0x0010 | 0x0004 | 0x0400
    )  # ALLOWUNDO | NOCONFIRM | SILENT | NOERRORUI
    result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(operation))
    if result != 0 or operation.fAnyOperationsAborted:
        raise PortableStorageError(
            f"Windows could not move the legacy directory to Recycle Bin: {result}"
        )


def _copy_legacy_logs(layout: PortableStorageLayout) -> list[Path]:
    source = layout.legacy / "logs"
    if not source.is_dir():
        return []
    copied: list[Path] = []
    for old_log in source.glob("heart-rate-presence.log*"):
        if not old_log.is_file():
            continue
        destination = layout.logs / f"legacy-{old_log.name}"
        suffix = 1
        while destination.exists():
            destination = layout.logs / f"legacy-{suffix}-{old_log.name}"
            suffix += 1
        shutil.copy2(old_log, destination)
        copied.append(destination)
    return copied


def _recycle_source_buffer(path: Path) -> ctypes.Array:
    """Create the double-null Unicode list required by SHFileOperationW."""

    return ctypes.create_unicode_buffer(f"{path.resolve()}\0\0")


def _read_optional(path: Path) -> bytes | None:
    return path.read_bytes() if path.exists() else None


def _restore_optional(path: Path, content: bytes | None) -> None:
    if content is None:
        path.unlink(missing_ok=True)
    else:
        path.write_bytes(content)
