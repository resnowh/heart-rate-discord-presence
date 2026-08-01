import logging

from heart_rate_presence.localization import (
    Translator,
    normalize_language,
    resolve_output_language,
)


def test_supported_language_normalization():
    assert normalize_language("zh_CN") == "zh-CN"
    assert normalize_language("Chinese (Simplified)_China") == "zh-CN"
    assert normalize_language("ja_JP") == "ja"
    assert normalize_language("Japanese_Japan") == "ja"
    assert normalize_language("en_US") == "en"


def test_all_languages_render_manual_source():
    assert Translator("zh-CN").text("presence.source_manual") == "手动输入"
    assert Translator("en").text("presence.source_manual") == "Manual input"
    assert Translator("ja").text("presence.source_manual") == "手動入力"


def test_missing_translation_falls_back_to_english(caplog):
    translator = Translator("ja")
    translator._messages.pop("presence.source_manual")

    with caplog.at_level(logging.WARNING):
        text = translator.text("presence.source_manual")

    assert text == "Manual input"
    assert "using English fallback" in caplog.text


def test_discord_language_can_follow_or_differ_from_ui():
    assert resolve_output_language("follow_ui", "ja") == "ja"
    assert resolve_output_language("zh-CN", "ja") == "zh-CN"
