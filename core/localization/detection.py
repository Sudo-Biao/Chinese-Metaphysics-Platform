"""Privacy-preserving locale detection from edge country, browser and timezone signals."""

from __future__ import annotations

from typing import Any, Dict, Mapping, Optional

from .locales import CANONICAL_LOCALE, SUPPORTED_LOCALES

SUPPORTED_CODES = {item["code"] for item in SUPPORTED_LOCALES}

# Only countries with a sensible default among the currently supported locales
# are listed. Multilingual/unknown regions fall through to browser preferences.
COUNTRY_LOCALES = {
    **{code: "zh-CN" for code in ("CN",)},
    **{code: "zh-TW" for code in ("TW", "HK", "MO")},
    "JP": "ja-JP", "KR": "ko-KR",
    **{code: "en-US" for code in ("US", "GB", "AU", "NZ", "IE", "SG", "PH")},
    **{code: "es-ES" for code in ("ES", "MX", "AR", "CL", "CO", "PE", "VE", "EC", "GT", "CU", "BO", "DO", "HN", "PY", "SV", "NI", "CR", "PA", "UY", "PR")},
    **{code: "fr-FR" for code in ("FR", "MC", "SN", "CI", "CM")},
    **{code: "de-DE" for code in ("DE", "AT", "LI")},
    **{code: "pt-BR" for code in ("BR", "PT", "AO", "MZ")},
    **{code: "ru-RU" for code in ("RU", "BY", "KZ", "KG")},
    **{code: "ar-SA" for code in ("SA", "AE", "EG", "QA", "KW", "BH", "OM", "JO", "LB", "IQ", "SY", "YE", "MA", "DZ", "TN", "LY", "SD")},
    "IN": "hi-IN",
}

LANGUAGE_DEFAULTS = {
    "zh": "zh-CN", "en": "en-US", "ja": "ja-JP", "ko": "ko-KR",
    "es": "es-ES", "fr": "fr-FR", "de": "de-DE", "pt": "pt-BR",
    "ru": "ru-RU", "ar": "ar-SA", "hi": "hi-IN",
}

TIMEZONE_LOCALES = {
    "Asia/Shanghai": "zh-CN", "Asia/Chongqing": "zh-CN",
    "Asia/Taipei": "zh-TW", "Asia/Hong_Kong": "zh-TW", "Asia/Macau": "zh-TW",
    "Asia/Tokyo": "ja-JP", "Asia/Seoul": "ko-KR",
    "Europe/Madrid": "es-ES", "Europe/Paris": "fr-FR",
    "Europe/Berlin": "de-DE", "Europe/Vienna": "de-DE",
    "America/Sao_Paulo": "pt-BR", "Europe/Lisbon": "pt-BR",
    "Europe/Moscow": "ru-RU", "Asia/Kolkata": "hi-IN", "Asia/Calcutta": "hi-IN",
    "Asia/Riyadh": "ar-SA", "Asia/Dubai": "ar-SA", "Africa/Cairo": "ar-SA",
}

EDGE_COUNTRY_HEADERS = (
    "cf-ipcountry",                 # Cloudflare
    "x-vercel-ip-country",         # Vercel
    "cloudfront-viewer-country",   # AWS CloudFront
    "x-appengine-country",         # Google App Engine
    "x-country-code",              # Common reverse proxy convention
    "x-geo-country",               # Common GeoIP proxy convention
)


def _locale_from_language_tag(value: str | None) -> Optional[str]:
    raw = (value or "").strip().replace("_", "-")
    if not raw:
        return None
    for supported in SUPPORTED_CODES:
        if raw.lower() == supported.lower():
            return supported
    if raw.lower() in {"zh-tw", "zh-hk", "zh-mo", "zh-hant"}:
        return "zh-TW"
    if raw.lower() in {"zh-cn", "zh-sg", "zh-hans"}:
        return "zh-CN"
    return LANGUAGE_DEFAULTS.get(raw.split("-", 1)[0].lower())


def _locale_from_accept_language(value: str | None) -> Optional[str]:
    weighted = []
    for index, part in enumerate((value or "").split(",")):
        bits = [item.strip() for item in part.split(";")]
        tag = bits[0]
        quality = 1.0
        for bit in bits[1:]:
            if bit.startswith("q="):
                try:
                    quality = float(bit[2:])
                except ValueError:
                    quality = 0.0
        weighted.append((quality, -index, tag))
    for _, _, tag in sorted(weighted, reverse=True):
        locale = _locale_from_language_tag(tag)
        if locale:
            return locale
    return None


def detect_locale(
    headers: Mapping[str, str],
    browser_locale: str | None = None,
    timezone: str | None = None,
) -> Dict[str, Any]:
    lower_headers = {str(key).lower(): str(value) for key, value in headers.items()}
    for header in EDGE_COUNTRY_HEADERS:
        country = lower_headers.get(header, "").strip().upper()
        if country in {"", "XX", "T1", "A1", "A2"}:
            continue
        locale = COUNTRY_LOCALES.get(country)
        if locale:
            return {
                "locale": locale, "country_code": country,
                "source": f"edge:{header}", "confidence": 0.98,
                "is_ip_based": True,
            }

    locale = _locale_from_language_tag(browser_locale)
    if locale:
        return {
            "locale": locale, "country_code": None,
            "source": "browser", "confidence": 0.86,
            "is_ip_based": False,
        }

    locale = _locale_from_accept_language(lower_headers.get("accept-language"))
    if locale:
        return {
            "locale": locale, "country_code": None,
            "source": "accept-language", "confidence": 0.78,
            "is_ip_based": False,
        }

    locale = TIMEZONE_LOCALES.get((timezone or "").strip())
    if locale:
        return {
            "locale": locale, "country_code": None,
            "source": "timezone", "confidence": 0.64,
            "is_ip_based": False,
        }

    return {
        "locale": CANONICAL_LOCALE, "country_code": None,
        "source": "default", "confidence": 0.30,
        "is_ip_based": False,
    }
