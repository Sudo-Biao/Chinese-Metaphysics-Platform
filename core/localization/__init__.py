"""Multilingual boundary services for the Chinese canonical domain core."""

from .locales import (
    CANONICAL_LOCALE,
    GLOSSARY_VERSION,
    SUPPORTED_LOCALES,
    get_locale,
    normalize_locale,
)
from .service import LocalizationService, get_localization_service
from .detection import detect_locale

__all__ = [
    "CANONICAL_LOCALE",
    "GLOSSARY_VERSION",
    "SUPPORTED_LOCALES",
    "get_locale",
    "normalize_locale",
    "LocalizationService",
    "get_localization_service",
    "detect_locale",
]
