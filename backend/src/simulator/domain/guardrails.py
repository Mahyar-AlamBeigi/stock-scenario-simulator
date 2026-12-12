"""Statistical and historical sanity-check guardrails for simulation assumptions."""

from decimal import Decimal

from simulator.domain.schemas import (
    BaselineSnapshot,
    GuardrailWarning,
    PnlBreakdown,
    ScenarioInputs,
)


def evaluate_guardrails(
    inputs: ScenarioInputs,
    pnl: PnlBreakdown,
    baseline: BaselineSnapshot,
) -> list[GuardrailWarning]:
    """Evaluate non-blocking Persian warnings when assumptions breach historical bands."""
    bounds = baseline.historical_bounds
    warnings: list[GuardrailWarning] = []

    if pnl.net_income_b_irr <= Decimal("0"):
        warnings.append(
            GuardrailWarning(
                code="NEGATIVE_NET_INCOME",
                severity="critical",
                metric="net_income_b_irr",
                message_fa="در این ترکیب مفروضات، شرکت وارد زیان خالص می‌شود و نسبت P/E تحلیلی بی‌معنی است.",
                actual_value=pnl.net_income_b_irr,
                threshold_description_fa="سود خالص باید مثبت باشد",
            )
        )

    if pnl.gross_margin_pct > bounds.gross_margin_max_pct:
        warnings.append(
            GuardrailWarning(
                code="GROSS_MARGIN_ABOVE_HIST_MAX",
                severity="warning",
                metric="gross_margin_pct",
                message_fa=(
                    f"حاشیه سود ناخالص ({pnl.gross_margin_pct}%) از سقف تاریخی فملی "
                    f"({bounds.gross_margin_max_pct}%) فراتر رفته است؛ فرض خوش‌بینانه در هزینه یا قیمت فروش."
                ),
                actual_value=pnl.gross_margin_pct,
                threshold_description_fa=f"بازه تاریخی: {bounds.gross_margin_min_pct}% تا {bounds.gross_margin_max_pct}%",
            )
        )
    elif pnl.gross_margin_pct < bounds.gross_margin_min_pct and pnl.total_revenue_b_irr > Decimal("0"):
        warnings.append(
            GuardrailWarning(
                code="GROSS_MARGIN_BELOW_HIST_MIN",
                severity="warning",
                metric="gross_margin_pct",
                message_fa=(
                    f"حاشیه سود ناخالص ({pnl.gross_margin_pct}%) پایین‌تر از کف تاریخی "
                    f"({bounds.gross_margin_min_pct}%) است؛ فشار شدید بهای تمام‌شده یا حقوق دولتی."
                ),
                actual_value=pnl.gross_margin_pct,
                threshold_description_fa=f"بازه تاریخی: {bounds.gross_margin_min_pct}% تا {bounds.gross_margin_max_pct}%",
            )
        )

    if pnl.net_margin_pct > bounds.net_margin_max_pct:
        warnings.append(
            GuardrailWarning(
                code="NET_MARGIN_ABOVE_HIST_MAX",
                severity="warning",
                metric="net_margin_pct",
                message_fa=(
                    f"حاشیه سود خالص ({pnl.net_margin_pct}%) از سقف تاریخی "
                    f"({bounds.net_margin_max_pct}%) بیشتر است."
                ),
                actual_value=pnl.net_margin_pct,
                threshold_description_fa=f"بازه تاریخی: {bounds.net_margin_min_pct}% تا {bounds.net_margin_max_pct}%",
            )
        )

    if inputs.target_pe > bounds.pe_max:
        warnings.append(
            GuardrailWarning(
                code="PE_ABOVE_HIST_MAX",
                severity="warning",
                metric="target_pe",
                message_fa=(
                    f"نسبت P/E تحلیلی ({inputs.target_pe}) بالاتر از سقف تاریخی گروه فلزات اساسی "
                    f"({bounds.pe_max}) انتخاب شده است."
                ),
                actual_value=inputs.target_pe,
                threshold_description_fa=f"بازه تاریخی P/E: {bounds.pe_min} تا {bounds.pe_max}",
            )
        )
    elif inputs.target_pe < bounds.pe_min:
        warnings.append(
            GuardrailWarning(
                code="PE_BELOW_HIST_MIN",
                severity="warning",
                metric="target_pe",
                message_fa=(
                    f"نسبت P/E تحلیلی ({inputs.target_pe}) پایین‌تر از کف تاریخی "
                    f"({bounds.pe_min}) است (سناریوی انقباض شدید ضریب ارزشیابی)."
                ),
                actual_value=inputs.target_pe,
                threshold_description_fa=f"بازه تاریخی P/E: {bounds.pe_min} تا {bounds.pe_max}",
            )
        )

    if inputs.fx_rate_irr > bounds.fx_rate_max_irr:
        warnings.append(
            GuardrailWarning(
                code="FX_ABOVE_BAND",
                severity="warning",
                metric="fx_rate_irr",
                message_fa=(
                    f"نرخ دلار تسعیر ({int(inputs.fx_rate_irr):,} ریال) فراتر از محدوده متعارف تحلیلی "
                    f"({int(bounds.fx_rate_max_irr):,} ریال) است."
                ),
                actual_value=inputs.fx_rate_irr,
                threshold_description_fa=f"بازه متعارف: {int(bounds.fx_rate_min_irr):,} تا {int(bounds.fx_rate_max_irr):,} ریال",
            )
        )
    elif inputs.fx_rate_irr < bounds.fx_rate_min_irr:
        warnings.append(
            GuardrailWarning(
                code="FX_BELOW_BAND",
                severity="warning",
                metric="fx_rate_irr",
                message_fa=(
                    f"نرخ دلار تسعیر ({int(inputs.fx_rate_irr):,} ریال) کمتر از محدوده مبنای جاری است."
                ),
                actual_value=inputs.fx_rate_irr,
                threshold_description_fa=f"بازه متعارف: {int(bounds.fx_rate_min_irr):,} تا {int(bounds.fx_rate_max_irr):,} ریال",
            )
        )

    if inputs.lme_copper_usd > bounds.lme_copper_max_usd:
        warnings.append(
            GuardrailWarning(
                code="LME_ABOVE_HIST_BAND",
                severity="warning",
                metric="lme_copper_usd",
                message_fa=(
                    f"قیمت جهانی مس ({int(inputs.lme_copper_usd):,} دلار/تن) از سقف چرخه اخیر "
                    f"({int(bounds.lme_copper_max_usd):,} دلار) فراتر رفته است."
                ),
                actual_value=inputs.lme_copper_usd,
                threshold_description_fa=f"بازه متعارف: {int(bounds.lme_copper_min_usd):,} تا {int(bounds.lme_copper_max_usd):,} دلار",
            )
        )
    elif inputs.lme_copper_usd < bounds.lme_copper_min_usd:
        warnings.append(
            GuardrailWarning(
                code="LME_BELOW_HIST_BAND",
                severity="warning",
                metric="lme_copper_usd",
                message_fa=(
                    f"قیمت جهانی مس ({int(inputs.lme_copper_usd):,} دلار/تن) زیر کف چرخه تاریخی "
                    f"({int(bounds.lme_copper_min_usd):,} دلار) قرار دارد."
                ),
                actual_value=inputs.lme_copper_usd,
                threshold_description_fa=f"بازه متعارف: {int(bounds.lme_copper_min_usd):,} تا {int(bounds.lme_copper_max_usd):,} دلار",
            )
        )

    if inputs.cogs_inflation_pct < bounds.cogs_inflation_min_pct:
        warnings.append(
            GuardrailWarning(
                code="COGS_INFLATION_LOW",
                severity="warning",
                metric="cogs_inflation_pct",
                message_fa=(
                    f"نرخ رشد بهای تمام‌شده ({inputs.cogs_inflation_pct}%) کمتر از کف تاریخی "
                    f"({bounds.cogs_inflation_min_pct}%) فرض شده است."
                ),
                actual_value=inputs.cogs_inflation_pct,
                threshold_description_fa=f"بازه تورم هزینه: {bounds.cogs_inflation_min_pct}% تا {bounds.cogs_inflation_max_pct}%",
            )
        )
    elif inputs.cogs_inflation_pct > bounds.cogs_inflation_max_pct:
        warnings.append(
            GuardrailWarning(
                code="COGS_INFLATION_HIGH",
                severity="warning",
                metric="cogs_inflation_pct",
                message_fa=(
                    f"نرخ رشد بهای تمام‌شده ({inputs.cogs_inflation_pct}%) از سقف تاریخی "
                    f"({bounds.cogs_inflation_max_pct}%) فراتر رفته است."
                ),
                actual_value=inputs.cogs_inflation_pct,
                threshold_description_fa=f"بازه تورم هزینه: {bounds.cogs_inflation_min_pct}% تا {bounds.cogs_inflation_max_pct}%",
            )
        )

    if inputs.royalty_rate_pct > bounds.royalty_max_pct:
        warnings.append(
            GuardrailWarning(
                code="ROYALTY_ABOVE_HIST",
                severity="warning",
                metric="royalty_rate_pct",
                message_fa=(
                    f"نرخ مؤثر حقوق دولتی ({inputs.royalty_rate_pct}%) بیش از سقف تاریخی "
                    f"({bounds.royalty_max_pct}%) لحاظ شده است."
                ),
                actual_value=inputs.royalty_rate_pct,
                threshold_description_fa=f"بازه متعارف: {bounds.royalty_min_pct}% تا {bounds.royalty_max_pct}%",
            )
        )
    elif inputs.royalty_rate_pct < bounds.royalty_min_pct:
        warnings.append(
            GuardrailWarning(
                code="ROYALTY_BELOW_HIST",
                severity="warning",
                metric="royalty_rate_pct",
                message_fa=(
                    f"نرخ مؤثر حقوق دولتی ({inputs.royalty_rate_pct}%) کمتر از کف تاریخی "
                    f"({bounds.royalty_min_pct}%) فرض شده است."
                ),
                actual_value=inputs.royalty_rate_pct,
                threshold_description_fa=f"بازه متعارف: {bounds.royalty_min_pct}% تا {bounds.royalty_max_pct}%",
            )
        )

    return warnings
