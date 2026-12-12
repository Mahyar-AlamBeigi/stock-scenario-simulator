"""Hybrid data providers: TSETMC live adapter, Codal skeleton, and fail-closed snapshot fallback."""

import asyncio
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import httpx

from simulator.data.codal_validator import CodalSalesRow, CodalValidationError, validate_codal_rows
from simulator.data.normalizer import parse_accounting_decimal
from simulator.domain.schemas import (
    BaselineRefreshRequest,
    BaselineSnapshot,
    DataSourceKind,
)


class ProviderFetchError(RuntimeError):
    """Raised when a remote market data endpoint fails or returns invalid data."""


@dataclass(frozen=True)
class TsetmcQuote:
    """Normalized live quote and instrument metadata returned by TsetmcProvider."""

    market_price_irr: Decimal
    last_trade_price_irr: Decimal | None
    total_shares: Decimal | None
    ttm_eps_irr: Decimal | None
    sector_pe: Decimal | None
    as_of_timestamp: str


class BaselineSnapshotStore:
    """Loads and validates the local verified JSON baseline snapshot."""

    def __init__(self, snapshot_path: Path) -> None:
        self.snapshot_path = snapshot_path

    def load(self) -> BaselineSnapshot:
        """Load and strictly validate baseline JSON from disk."""
        if not self.snapshot_path.exists():
            raise FileNotFoundError(f"Baseline snapshot not found: {self.snapshot_path}")
        raw_text = self.snapshot_path.read_text(encoding="utf-8")
        raw_data = json.loads(raw_text)
        return BaselineSnapshot.model_validate(raw_data)


class TsetmcProvider:
    """Async httpx adapter with 4s timeout and retry logic for TSETMC market data."""

    def __init__(
        self,
        closing_url_template: str,
        instrument_url_template: str,
        timeout_seconds: float = 4.0,
        max_retries: int = 2,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.closing_url_template = closing_url_template
        self.instrument_url_template = instrument_url_template
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.transport = transport

    async def _get_json_with_retry(
        self,
        client: httpx.AsyncClient,
        url: str,
    ) -> dict[str, Any]:
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                response = await client.get(
                    url,
                    headers={
                        "Accept": "application/json",
                        "User-Agent": "Mozilla/5.0 (compatible; IranEquitySimulator/0.1)",
                    },
                )
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, dict):
                    raise ProviderFetchError("TSETMC returned non-object JSON payload")
                return payload
            except (httpx.HTTPError, ValueError, ProviderFetchError) as exc:
                last_error = exc
                if attempt < self.max_retries:
                    await asyncio.sleep(0.15 * (attempt + 1))
                    continue
                break
        raise ProviderFetchError(f"TSETMC request failed for {url}: {last_error}")

    @staticmethod
    def _extract_decimal(
        container: dict[str, Any],
        candidate_keys: tuple[str, ...],
        positive_only: bool = True,
    ) -> Decimal | None:
        for key in candidate_keys:
            if key in container and container[key] is not None:
                try:
                    parsed = parse_accounting_decimal(container[key])
                except ValueError:
                    continue
                if not positive_only or parsed > Decimal("0"):
                    return parsed
        return None

    async def fetch_quote(self, ins_code: str) -> TsetmcQuote:
        """Fetch closing price, last trade price, share count, and TTM EPS/sector P/E."""
        closing_url = self.closing_url_template.format(ins_code=ins_code)
        instrument_url = self.instrument_url_template.format(ins_code=ins_code)

        timeout = httpx.Timeout(self.timeout_seconds)
        async with httpx.AsyncClient(timeout=timeout, transport=self.transport) as client:
            closing_payload = await self._get_json_with_retry(client, closing_url)
            closing_info = closing_payload.get("closingPriceInfo", closing_payload)
            if not isinstance(closing_info, dict):
                raise ProviderFetchError("Malformed closingPriceInfo structure")

            closing_price = self._extract_decimal(
                closing_info,
                ("pClosing", "pDrCotVal", "last_price", "market_price_irr"),
            )
            if closing_price is None:
                raise ProviderFetchError("Missing or non-positive market price in TSETMC payload")

            last_trade_price = self._extract_decimal(closing_info, ("pDrCotVal",))
            total_shares = self._extract_decimal(closing_info, ("zTitad", "total_shares"))
            ttm_eps_irr: Decimal | None = None
            sector_pe: Decimal | None = None

            try:
                inst_payload = await self._get_json_with_retry(client, instrument_url)
                inst_info = inst_payload.get("instrumentInfo", inst_payload)
                if isinstance(inst_info, dict):
                    if total_shares is None:
                        total_shares = self._extract_decimal(inst_info, ("zTitad", "total_shares"))
                    eps_block = inst_info.get("eps")
                    if isinstance(eps_block, dict):
                        ttm_eps_irr = self._extract_decimal(
                            eps_block,
                            ("epsValue", "estimatedEPS"),
                            positive_only=False,
                        )
                        sector_pe = self._extract_decimal(eps_block, ("sectorPE",))
            except ProviderFetchError:
                pass

        return TsetmcQuote(
            market_price_irr=closing_price,
            last_trade_price_irr=last_trade_price,
            total_shares=total_shares,
            ttm_eps_irr=ttm_eps_irr,
            sector_pe=sector_pe,
            as_of_timestamp=datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        )


class CodalProvider:
    """Modular Codal parser & validator adapter with fail-closed accounting checks."""

    def __init__(
        self,
        endpoint_url: str | None = None,
        timeout_seconds: float = 4.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.endpoint_url = endpoint_url
        self.timeout_seconds = timeout_seconds
        self.transport = transport

    async def fetch_and_validate(
        self,
        fallback_rows: list[dict[str, Any]] | None = None,
    ) -> list[CodalSalesRow]:
        """Fetch live Codal rows if configured, otherwise validate snapshot reference rows."""
        if not self.endpoint_url:
            if not fallback_rows:
                raise CodalValidationError("No Codal endpoint configured and no reference rows")
            return validate_codal_rows(fallback_rows)

        timeout = httpx.Timeout(self.timeout_seconds)
        async with httpx.AsyncClient(timeout=timeout, transport=self.transport) as client:
            try:
                response = await client.get(self.endpoint_url)
                response.raise_for_status()
                payload = response.json()
            except (httpx.HTTPError, ValueError) as exc:
                raise ProviderFetchError(f"Codal fetch failed: {exc}") from exc

        rows = payload.get("rows", payload) if isinstance(payload, dict) else payload
        if not isinstance(rows, list):
            raise CodalValidationError("Malformed Codal response: expected list of rows")
        return validate_codal_rows(rows)


class MarketDataService:
    """Coordinates snapshot store, live providers, fail-closed fallback, and presenter overrides."""

    def __init__(
        self,
        snapshot_store: BaselineSnapshotStore,
        tsetmc_provider: TsetmcProvider,
        codal_provider: CodalProvider,
        tsetmc_enabled: bool = True,
    ) -> None:
        self.snapshot_store = snapshot_store
        self.tsetmc_provider = tsetmc_provider
        self.codal_provider = codal_provider
        self.tsetmc_enabled = tsetmc_enabled
        self._lock = asyncio.Lock()

        self._snapshot: BaselineSnapshot = self.snapshot_store.load()
        self._active_baseline: BaselineSnapshot = self._snapshot
        self._data_source: DataSourceKind = "baseline_snapshot"
        self._warnings: list[str] = []
        self._validate_snapshot_codal_rows()

    def _validate_snapshot_codal_rows(self) -> None:
        if self._snapshot.codal_reference_rows:
            try:
                raw_rows = [row.model_dump() for row in self._snapshot.codal_reference_rows]
                validate_codal_rows(raw_rows)
            except CodalValidationError as exc:
                self._warnings.append(
                    f"هشدار تطابق حسابداری ردیف‌های مرجع کدال: {exc}"
                )

    def get_state(self) -> tuple[BaselineSnapshot, DataSourceKind, list[str]]:
        """Return current active baseline snapshot, source badge, and warnings."""
        return self._active_baseline, self._data_source, list(self._warnings)

    async def refresh(
        self,
        request: BaselineRefreshRequest,
    ) -> tuple[BaselineSnapshot, DataSourceKind, list[str]]:
        """Attempt live TSETMC/Codal refresh or apply demo overrides; fail closed on errors."""
        async with self._lock:
            base_snapshot = self.snapshot_store.load()
            self._snapshot = base_snapshot
            warnings: list[str] = []

            if request.reset_to_snapshot:
                self._active_baseline = base_snapshot
                self._data_source = "baseline_snapshot"
                self._warnings = []
                self._validate_snapshot_codal_rows()
                return self._active_baseline, self._data_source, list(self._warnings)

            if (
                request.override_market_price_irr is not None
                or request.override_total_shares is not None
            ):
                updated_market = base_snapshot.market_data.model_copy(
                    update={
                        k: v
                        for k, v in {
                            "market_price_irr": request.override_market_price_irr,
                            "total_shares": request.override_total_shares,
                        }.items()
                        if v is not None
                    }
                )
                now_iso = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
                self._active_baseline = base_snapshot.model_copy(
                    update={
                        "market_data": updated_market,
                        "as_of_timestamp": now_iso,
                    }
                )
                self._data_source = "custom_override"
                self._warnings = [
                    "نمای بازار با مقادیر سفارشی ارائه‌دهنده (Demo Override) به‌روزرسانی شده است."
                ]
                return self._active_baseline, self._data_source, list(self._warnings)

            if not request.use_live or not self.tsetmc_enabled:
                self._active_baseline = base_snapshot
                self._data_source = "baseline_snapshot"
                if not self.tsetmc_enabled and request.use_live:
                    warnings.append(
                        "اتصال زنده TSETMC غیرفعال است؛ از اسنپ‌شات تأییدشده پایه استفاده می‌شود."
                    )
                self._warnings = warnings
                return self._active_baseline, self._data_source, list(self._warnings)

            # Attempt live TSETMC fetch; fail closed to snapshot on any error.
            try:
                quote = await self.tsetmc_provider.fetch_quote(base_snapshot.tsetmc_ins_code)
            except Exception as exc:
                self._active_baseline = base_snapshot
                self._data_source = "baseline_snapshot"
                warnings.append(
                    f"دریافت زنده از TSETMC ناموفق بود ({exc})؛ بازگشت ایمن به اسنپ‌شات پایه انجام شد."
                )
                self._warnings = warnings
                return self._active_baseline, self._data_source, list(self._warnings)

            # Optional live Codal validation check when configured.
            if self.codal_provider.endpoint_url:
                try:
                    await self.codal_provider.fetch_and_validate()
                except Exception as exc:
                    self._active_baseline = base_snapshot
                    self._data_source = "baseline_snapshot"
                    warnings.append(
                        f"اعتبارسنجی گزارش کدال ناموفق بود ({exc})؛ بازگشت ایمن به اسنپ‌شات پایه انجام شد."
                    )
                    self._warnings = warnings
                    return self._active_baseline, self._data_source, list(self._warnings)

            updated_market = base_snapshot.market_data.model_copy(
                update={
                    "market_price_irr": quote.market_price_irr,
                    "last_trade_price_irr": quote.last_trade_price_irr
                    or base_snapshot.market_data.last_trade_price_irr,
                    "total_shares": quote.total_shares or base_snapshot.market_data.total_shares,
                    "ttm_eps_irr": quote.ttm_eps_irr
                    if quote.ttm_eps_irr is not None
                    else base_snapshot.market_data.ttm_eps_irr,
                    "sector_pe": quote.sector_pe or base_snapshot.market_data.sector_pe,
                }
            )
            self._active_baseline = base_snapshot.model_copy(
                update={
                    "market_data": updated_market,
                    "as_of_timestamp": quote.as_of_timestamp,
                }
            )
            self._data_source = "live"
            self._warnings = warnings
            return self._active_baseline, self._data_source, list(self._warnings)
