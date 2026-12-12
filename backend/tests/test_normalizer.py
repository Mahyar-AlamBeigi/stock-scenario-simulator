"""Unit tests for Persian/Arabic text normalization, accounting parser, and Codal validation."""

from decimal import Decimal

import pytest

from simulator.data.codal_validator import CodalValidationError, validate_codal_rows
from simulator.data.normalizer import normalize_persian_text, parse_accounting_decimal


def test_normalize_persian_text_digits_and_arabic_letters():
    raw = "شركت ملي صنايع مس ايران - فروش ۱۴۰۴ كاتد ي ۱۲۳٤٥"
    normalized = normalize_persian_text(raw)
    assert normalized == "شرکت ملی صنایع مس ایران - فروش 1404 کاتد ی 12345"


def test_parse_accounting_decimal_persian_digits_and_separators():
    assert parse_accounting_decimal("۶۵۰٬۰۰۰") == Decimal("650000")
    assert parse_accounting_decimal("١٢٬٣٤٥٫٦٧") == Decimal("12345.67")
    assert parse_accounting_decimal("  1,250,000 ریال ") == Decimal("1250000")


def test_parse_accounting_decimal_parenthesized_and_signed_negatives():
    assert parse_accounting_decimal("(1,234.56)") == Decimal("-1234.56")
    assert parse_accounting_decimal("(۱۲٬۵۰۰)") == Decimal("-12500")
    assert parse_accounting_decimal("−450.25") == Decimal("-450.25")
    assert parse_accounting_decimal("75,000-") == Decimal("-75000")
    assert parse_accounting_decimal("(0)") == Decimal("0")


@pytest.mark.parametrize(
    "bad_input",
    ["", "   ", "N/A", "--", "(-100)", "(100", "100)", "abc", float("nan"), float("inf"), True],
)
def test_parse_accounting_decimal_rejects_invalid_values(bad_input):
    with pytest.raises(ValueError):
        parse_accounting_decimal(bad_input)


def test_codal_validator_passes_exact_and_within_half_percent_tolerance():
    rows = validate_codal_rows(
        [
            {
                "product_name": "كاتد مس داخلي",
                "quantity_ton": "۱۰۰٬۰۰۰",
                "unit_price_irr": "۵٬۰۰۰٬۰۰۰٬۰۰۰",
                "reported_revenue_irr": "500,000,000,000,000",
            },
            {
                "product_name": "کنسانتره صادراتی",
                "quantity_ton": "10000",
                "unit_price_irr": "1000000",
                "reported_revenue_irr": "10040000000",  # ~0.4% diff (< 0.5%)
            },
        ]
    )
    assert len(rows) == 2
    assert rows[0].product_name == "کاتد مس داخلی"
    assert rows[0].quantity_ton == Decimal("100000")


def test_codal_validator_rejects_accounting_mismatch_above_tolerance():
    with pytest.raises(CodalValidationError):
        validate_codal_rows(
            [
                {
                    "product_name": "کاتد مس",
                    "quantity_ton": "1000",
                    "unit_price_irr": "5000000",
                    "reported_revenue_irr": "5100000000",  # ~1.96% mismatch > 0.5%
                }
            ]
        )


def test_codal_validator_rejects_zero_revenue_when_computed_positive():
    with pytest.raises(CodalValidationError):
        validate_codal_rows(
            [
                {
                    "product_name": "کاتد مس",
                    "quantity_ton": "100",
                    "unit_price_irr": "5000",
                    "reported_revenue_irr": "0",
                }
            ]
        )
