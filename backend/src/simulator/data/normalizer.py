"""Persian/Arabic text normalization and accounting number parser."""

import math
import re
from decimal import Decimal, InvalidOperation

_PERSIAN_AND_ARABIC_DIGITS = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)

_ARABIC_TO_PERSIAN_CHARS = str.maketrans(
    {
        "\u064a": "\u06cc",  # Arabic Yeh -> Persian Yeh
        "\u0649": "\u06cc",  # Alef Maksura -> Persian Yeh
        "\u0643": "\u06a9",  # Arabic Kaf -> Persian Kaf
    }
)

_CURRENCY_SUFFIX_RE = re.compile(
    r"(?:میلیارد\s*ریال|میلیون\s*ریال|تومان|ریال|IRR|USD)",
    flags=re.IGNORECASE,
)


def normalize_persian_text(text: str) -> str:
    """Normalize Arabic Yeh/Kaf, Persian/Arabic-Indic digits, and whitespace."""
    if not isinstance(text, str):
        raise TypeError("Expected str for text normalization")
    normalized = text.translate(_ARABIC_TO_PERSIAN_CHARS).translate(
        _PERSIAN_AND_ARABIC_DIGITS
    )
    normalized = normalized.replace("\u200c", " ").replace("\u00a0", " ")
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def parse_accounting_decimal(value: str | int | float | Decimal) -> Decimal:
    """Parse Persian/Arabic numerals, grouped separators, and parenthesized negatives."""
    if isinstance(value, bool):
        raise ValueError("Boolean is not a valid accounting number")
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("Non-finite Decimal value")
        return value
    if isinstance(value, int):
        return Decimal(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Non-finite float value")
        return Decimal(str(value))
    if not isinstance(value, str):
        raise ValueError(f"Unsupported accounting number type: {type(value).__name__}")

    cleaned = normalize_persian_text(value)
    cleaned = _CURRENCY_SUFFIX_RE.sub("", cleaned).strip()
    if not cleaned:
        raise ValueError("Empty accounting number string")

    is_negative = False
    if cleaned.startswith("(") and cleaned.endswith(")"):
        inner = cleaned[1:-1].strip()
        if not inner or inner.startswith("-") or inner.startswith("−"):
            raise ValueError(f"Malformed parenthesized negative number: {value!r}")
        is_negative = True
        cleaned = inner
    elif "(" in cleaned or ")" in cleaned:
        raise ValueError(f"Unbalanced parentheses in accounting number: {value!r}")

    cleaned = cleaned.replace("\u2212", "-")
    if cleaned.startswith("-"):
        if is_negative:
            raise ValueError(f"Double negative sign in accounting number: {value!r}")
        is_negative = True
        cleaned = cleaned[1:].strip()
    elif cleaned.endswith("-"):
        if is_negative:
            raise ValueError(f"Double negative sign in accounting number: {value!r}")
        is_negative = True
        cleaned = cleaned[:-1].strip()
    elif cleaned.startswith("+"):
        cleaned = cleaned[1:].strip()

    # Remove thousands separators and convert Arabic decimal separator.
    cleaned = (
        cleaned.replace(",", "")
        .replace("٬", "")
        .replace("٫", ".")
        .replace(" ", "")
        .replace("_", "")
    )

    if not cleaned or cleaned in {".", "-", "+"}:
        raise ValueError(f"Invalid accounting number: {value!r}")
    if not re.fullmatch(r"\d+(?:\.\d+)?", cleaned):
        raise ValueError(f"Invalid numeric syntax in accounting value: {value!r}")

    try:
        parsed = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"Failed to parse Decimal from {value!r}") from exc

    if not parsed.is_finite():
        raise ValueError(f"Non-finite Decimal parsed from {value!r}")

    return -parsed if is_negative and parsed != Decimal("0") else parsed
