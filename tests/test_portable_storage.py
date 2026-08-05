import shutil

import pytest

from heart_rate_presence.config import (
    AppConfig,
    read_config_strict,
    save_config,
    with_official_client_id,
)
from heart_rate_presence.portable_storage import (
    MigrationChoice,
    PortableStorageError,
    _recycle_source_buffer,
    migrate_legacy_data,
    migration_required,
    prepare_portable_storage,
    storage_layout,
)


def test_prepare_portable_storage_creates_only_data_and_logs(tmp_path):
    layout = storage_layout(tmp_path / "app", legacy=tmp_path / "legacy")

    prepare_portable_storage(layout)

    assert layout.data.is_dir()
    assert layout.logs.is_dir()
    assert sorted(path.name for path in layout.root.iterdir()) == ["data", "logs"]


def test_recycle_source_uses_double_null_unicode_buffer(tmp_path):
    path = tmp_path / "心率旧数据"

    buffer = _recycle_source_buffer(path)
    content = "".join(buffer)

    assert str(path.resolve()) in content
    assert content.endswith("\0\0\0")


def test_migrate_valid_legacy_config_and_logs_then_recycles_old_directory(
    tmp_path,
):
    layout = storage_layout(tmp_path / "app", legacy=tmp_path / "legacy")
    prepare_portable_storage(layout)
    old_config = AppConfig(language="ja", mock_mode=False)
    save_config(old_config, layout.legacy / "config.json")
    old_logs = layout.legacy / "logs"
    old_logs.mkdir()
    (old_logs / "heart-rate-presence.log").write_text("legacy", encoding="utf-8")
    recycled = []

    def recycle(path):
        recycled.append(path)
        shutil.rmtree(path)

    result = migrate_legacy_data(
        layout,
        MigrationChoice.MIGRATE,
        recycle=recycle,
    )

    expected = with_official_client_id(old_config)
    assert result == expected
    assert read_config_strict(layout.config) == expected
    assert (layout.logs / "legacy-heart-rate-presence.log").read_text(
        encoding="utf-8"
    ) == "legacy"
    assert recycled == [layout.legacy]
    assert not layout.legacy.exists()


def test_fresh_choice_writes_defaults_and_recycles_legacy(tmp_path):
    layout = storage_layout(tmp_path / "app", legacy=tmp_path / "legacy")
    prepare_portable_storage(layout)
    save_config(AppConfig(language="ja"), layout.legacy / "config.json")

    result = migrate_legacy_data(
        layout,
        MigrationChoice.FRESH,
        recycle=shutil.rmtree,
    )

    expected = with_official_client_id(AppConfig())
    assert result == expected
    assert read_config_strict(layout.config) == expected
    assert not layout.legacy.exists()


def test_recycle_failure_restores_portable_files_and_preserves_legacy(tmp_path):
    layout = storage_layout(tmp_path / "app", legacy=tmp_path / "legacy")
    prepare_portable_storage(layout)
    current = AppConfig(language="en")
    save_config(current, layout.config)
    config_before = layout.config.read_bytes()
    save_config(AppConfig(language="ja"), layout.legacy / "config.json")
    old_logs = layout.legacy / "logs"
    old_logs.mkdir()
    (old_logs / "heart-rate-presence.log").write_text("legacy", encoding="utf-8")

    def fail_recycle(_path):
        raise OSError("recycle unavailable")

    with pytest.raises(PortableStorageError, match="old directory was preserved"):
        migrate_legacy_data(
            layout,
            MigrationChoice.MIGRATE,
            recycle=fail_recycle,
        )

    assert layout.config.read_bytes() == config_before
    assert layout.legacy.exists()
    assert not list(layout.logs.glob("legacy-*"))
    assert migration_required(layout)


def test_invalid_legacy_config_does_not_touch_portable_or_legacy(tmp_path):
    layout = storage_layout(tmp_path / "app", legacy=tmp_path / "legacy")
    prepare_portable_storage(layout)
    layout.legacy.mkdir()
    (layout.legacy / "config.json").write_text("{broken", encoding="utf-8")

    with pytest.raises(PortableStorageError):
        migrate_legacy_data(
            layout,
            MigrationChoice.MIGRATE,
            recycle=lambda _path: None,
        )

    assert not layout.config.exists()
    assert layout.legacy.exists()
