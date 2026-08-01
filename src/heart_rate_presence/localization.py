"""Small JSON-backed localization service with English fallback."""

from __future__ import annotations

import json
import locale
import logging
from importlib.resources import files
from typing import Any

LOGGER = logging.getLogger(__name__)
SUPPORTED_LANGUAGES = ("zh-CN", "en", "ja")
FOLLOW_UI_LANGUAGE = "follow_ui"
AUTO_LANGUAGE = "auto"


def normalize_language(language: str | None) -> str:
    """Normalize a configured or operating-system language."""

    value = (language or "").replace("_", "-").lower()
    if value.startswith("zh") or "chinese" in value:
        return "zh-CN"
    if value.startswith("ja") or "japanese" in value:
        return "ja"
    return "en"


def resolve_ui_language(configured: str) -> str:
    """Resolve `auto` to the operating-system locale."""

    if configured != AUTO_LANGUAGE:
        return normalize_language(configured)
    return normalize_language(locale.getlocale()[0])


def resolve_output_language(configured: str, ui_language: str) -> str:
    """Resolve a Discord language that follows the GUI by default."""

    if configured == FOLLOW_UI_LANGUAGE:
        return ui_language
    return normalize_language(configured)


def _load_messages(language: str) -> dict[str, str]:
    resource = files("heart_rate_presence.locales").joinpath(f"{language}.json")
    raw = json.loads(resource.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or not all(
        isinstance(key, str) and isinstance(value, str)
        for key, value in raw.items()
    ):
        raise ValueError(f"Invalid localization resource: {language}")
    return raw


class Translator:
    """Translate stable message keys with an English fallback."""

    def __init__(self, language: str) -> None:
        self.language = normalize_language(language)
        self._fallback = _load_messages("en")
        self._messages = (
            self._fallback if self.language == "en" else _load_messages(self.language)
        )

    def text(self, key: str, **values: Any) -> str:
        template = self._messages.get(key)
        if template is None:
            template = self._fallback.get(key)
            LOGGER.warning(
                "Missing translation key=%s language=%s; using English fallback",
                key,
                self.language,
            )
        if template is None:
            LOGGER.warning("Unknown translation key=%s", key)
            return key
        try:
            return template.format(**values)
        except (KeyError, ValueError):
            LOGGER.exception(
                "Could not format translation key=%s language=%s",
                key,
                self.language,
            )
            return template
