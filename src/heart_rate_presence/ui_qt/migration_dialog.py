"""Localized startup dialogs for portable storage."""

from __future__ import annotations

from PySide6.QtWidgets import QMessageBox, QWidget

from heart_rate_presence.portable_storage import MigrationChoice

TEXT = {
    "zh-CN": {
        "title": "发现旧版数据",
        "message": "发现旧配置和日志。请选择迁移旧数据或使用全新配置。",
        "migrate": "迁移旧数据",
        "fresh": "使用全新配置",
        "storage_error": "无法使用程序目录",
        "move_app": "程序目录不可写。请把解压后的完整目录移动到可写位置。",
        "migration_error": "迁移失败",
    },
    "en": {
        "title": "Old data found",
        "message": (
            "Old configuration and logs were found. Migrate them or use a "
            "fresh configuration."
        ),
        "migrate": "Migrate old data",
        "fresh": "Use fresh configuration",
        "storage_error": "Application directory unavailable",
        "move_app": (
            "The application directory is not writable. Move the complete "
            "extracted folder to a writable location."
        ),
        "migration_error": "Migration failed",
    },
    "ja": {
        "title": "旧データが見つかりました",
        "message": "旧設定とログを移行するか、新しい設定を使用してください。",
        "migrate": "旧データを移行",
        "fresh": "新しい設定を使用",
        "storage_error": "アプリのフォルダーを使用できません",
        "move_app": (
            "アプリのフォルダーに書き込めません。展開したフォルダー全体を"
            "書き込み可能な場所へ移動してください。"
        ),
        "migration_error": "移行に失敗しました",
    },
}


def choose_legacy_migration(
    language: str,
    parent: QWidget | None = None,
) -> MigrationChoice | None:
    """Ask for one explicit first-start migration decision."""

    strings = TEXT.get(language, TEXT["en"])
    dialog = QMessageBox(parent)
    dialog.setWindowTitle(strings["title"])
    dialog.setText(strings["message"])
    dialog.setIcon(QMessageBox.Icon.Question)
    migrate_button = dialog.addButton(
        strings["migrate"],
        QMessageBox.ButtonRole.AcceptRole,
    )
    fresh_button = dialog.addButton(
        strings["fresh"],
        QMessageBox.ButtonRole.DestructiveRole,
    )
    dialog.setDefaultButton(migrate_button)
    dialog.exec()
    clicked = dialog.clickedButton()
    if clicked is migrate_button:
        return MigrationChoice.MIGRATE
    if clicked is fresh_button:
        return MigrationChoice.FRESH
    return None


def show_storage_error(
    language: str,
    *,
    detail: str = "",
    migration: bool = False,
) -> None:
    """Show a localized startup-blocking storage error."""

    strings = TEXT.get(language, TEXT["en"])
    title = strings["migration_error"] if migration else strings["storage_error"]
    message = detail if migration and detail else strings["move_app"]
    QMessageBox.critical(None, title, message)
