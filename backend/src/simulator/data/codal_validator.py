"""Accounting identity validator for Codal production and sales rows."""

from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from simulator.data.normalizer import normalize_persian_text, parse_accounting_decimal

DEFAULT_ACCOUNTING_TOLERANCE = Decimal("0.005")  # 0.5%


class CodalValidationError(ValueError):
    """Raised when a Codal payload fails structural or accounting validation."""


class CodalSalesRow(BaseModel):
    """Validated Codal sales line verifying quantity * unit_price ≈ reported_revenue."""

    model_config = ConfigDict(extra="ignore")

    product_name: str = Field(min_length=1)
    quantity_ton: Decimal = Field(ge=Decimal("0"))
    unit_price_irr: Decimal = Field(ge=Decimal("0"))
    reported_revenue_irr: Decimal = Field(ge=Decimal("0"))
    tolerance_ratio: Decimal = Field(
        default=DEFAULT_ACCOUNTING_TOLERANCE,
        gt=Decimal("0"),
        le=Decimal("0.1"),
        exclude=True,
    )

    @field_validator("product_name", mode="before")
    @classmethod
    def normalize_name(cls, value: Any) -> str:
        """Normalize Persian/Arabic characters in product descriptions."""
        if not isinstance(value, str):
            raise ValueError("product_name must be a string")
        normalized = normalize_persian_text(value)
        if not normalized:
            raise ValueError("product_name cannot be empty")
        return normalized

    @field_validator(
        "quantity_ton",
        "unit_price_irr",
        "reported_revenue_irr",
        mode="before",
    )
    @classmethod
    def parse_numeric_fields(cls, value: Any) -> Decimal:
        """Normalize Persian/Arabic digits, commas, and accounting negatives."""
        return parse_accounting_decimal(value)

    @model_validator(mode="after")
    def verify_accounting_identity(self) -> "CodalSalesRow":
        """Ensure quantity * unit_price matches reported_revenue within tolerance."""
        computed_revenue = self.quantity_ton * self.unit_price_irr
        if self.reported_revenue_irr == Decimal("0"):
            if computed_revenue > Decimal("0"):
                raise ValueError(
                    f"Accounting mismatch for '{self.product_name}': "
                    f"computed {computed_revenue} vs reported 0"
                )
            return self

        relative_diff = abs(computed_revenue - self.reported_revenue_irr) / abs(
            self.reported_revenue_irr
        )
        if relative_diff > self.tolerance_ratio:
            pct_diff = (relative_diff * Decimal("100")).quantize(Decimal("0.01"))
            tol_pct = (self.tolerance_ratio * Decimal("100")).quantize(Decimal("0.01"))
            raise ValueError(
                f"Accounting mismatch for '{self.product_name}': "
                f"diff {pct_diff}% exceeds tolerance {tol_pct}%"
            )
        return self


def validate_codal_rows(
    raw_rows: list[dict[str, Any]],
    tolerance_ratio: Decimal = DEFAULT_ACCOUNTING_TOLERANCE,
) -> list[CodalSalesRow]:
    """Parse and validate a list of raw Codal rows, raising CodalValidationError on failure."""
    if not raw_rows:
        raise CodalValidationError("Codal payload contains no sales rows")

    validated: list[CodalSalesRow] = []
    for idx, raw_row in enumerate(raw_rows):
        if not isinstance(raw_row, dict):
            raise CodalValidationError(f"Row {idx} is not a mapping")
        payload = {**raw_row, "tolerance_ratio": tolerance_ratio}
        try:
            validated.append(CodalSalesRow.model_validate(payload))
        except Exception as exc:
            raise CodalValidationError(f"Row {idx} failed Codal validation: {exc}") from exc
    return validated
