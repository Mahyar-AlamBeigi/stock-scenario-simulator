"""Integration tests for FastAPI endpoints and fail-closed provider behavior."""

from decimal import Decimal
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from simulator.config import Settings
from simulator.data.providers import (
    BaselineSnapshotStore,
    CodalProvider,
    MarketDataService,
    TsetmcProvider,
)
from simulator.main import create_app

BASELINE_PATH = Path(__file__).resolve().parents[1] / "data" / "baseline_femeli.json"


def _make_app(
    tsetmc_transport: httpx.AsyncBaseTransport | None = None,
    codal_transport: httpx.AsyncBaseTransport | None = None,
    codal_url: str | None = None,
    tsetmc_enabled: bool = True,
):
    settings = Settings(
        baseline_path=BASELINE_PATH,
        tsetmc_enabled=tsetmc_enabled,
        codal_endpoint_url=codal_url,
        http_timeout_seconds=1.0,
        http_max_retries=0,
    )
    service = MarketDataService(
        snapshot_store=BaselineSnapshotStore(BASELINE_PATH),
        tsetmc_provider=TsetmcProvider(
            closing_url_template="https://mock.tsetmc.local/closing/{ins_code}",
            instrument_url_template="https://mock.tsetmc.local/inst/{ins_code}",
            timeout_seconds=1.0,
            max_retries=0,
            transport=tsetmc_transport,
        ),
        codal_provider=CodalProvider(
            endpoint_url=codal_url,
            timeout_seconds=1.0,
            transport=codal_transport,
        ),
        tsetmc_enabled=tsetmc_enabled,
    )
    return create_app(settings=settings, market_data_service=service)


def test_health_and_baseline_endpoints():
    app = _make_app(tsetmc_enabled=False)
    with TestClient(app) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"
        assert health.json()["symbol"] == "فملی"

        root_health = client.get("/health")
        assert root_health.status_code == 200
        assert root_health.json()["isin"] == "IRO1MSMI0001"

        baseline = client.get("/api/v1/symbols/femeli/baseline")
        assert baseline.status_code == 200
        data = baseline.json()
        assert data["symbol"] == "فملی"
        assert data["isin"] == "IRO1MSMI0001"
        assert data["data_source"] == "baseline_snapshot"
        assert Decimal(data["market_price_irr"]) == Decimal("28760")
        assert Decimal(data["total_shares"]) == Decimal("1440000000000")
        assert set(data["presets"].keys()) == {"bear", "base", "bull"}


def test_simulate_and_sensitivity_endpoints():
    app = _make_app(tsetmc_enabled=False)
    with TestClient(app) as client:
        payload = {
            "fx_rate_irr": "2200000",
            "lme_copper_usd": "12800",
            "total_sales_ton": "500000",
            "export_share_pct": "50",
            "cogs_inflation_pct": "32",
            "royalty_rate_pct": "6.5",
            "target_pe": "9.0",
        }
        sim_resp = client.post("/api/v1/simulate", json=payload)
        assert sim_resp.status_code == 200
        sim = sim_resp.json()
        assert Decimal(sim["scenario"]["total_revenue_b_irr"]) > Decimal(
            sim["baseline"]["total_revenue_b_irr"]
        )
        assert Decimal(sim["scenario"]["target_price_irr"]) > Decimal(
            sim["baseline"]["target_price_irr"]
        )
        assert len(sim["comparison_rows"]) == 11

        sens_resp = client.post("/api/v1/sensitivity", json={"inputs": payload})
        assert sens_resp.status_code == 200
        sens = sens_resp.json()
        assert len(sens["fx_values"]) == 5
        assert len(sens["lme_values"]) == 5
        center_cell = sens["cells"][sens["active_row_index"]][sens["active_col_index"]]
        assert center_cell["is_center"] is True
        assert center_cell["target_price_irr"] == sim["scenario"]["target_price_irr"]


def test_simulate_rejects_out_of_range_inputs():
    app = _make_app(tsetmc_enabled=False)
    with TestClient(app) as client:
        bad_payload = {
            "fx_rate_irr": "-100",
            "lme_copper_usd": "9400",
            "total_sales_ton": "310000",
            "export_share_pct": "150",
            "cogs_inflation_pct": "32",
            "royalty_rate_pct": "7",
            "target_pe": "7",
        }
        resp = client.post("/api/v1/simulate", json=bad_payload)
        assert resp.status_code == 422


def test_refresh_live_success_and_fail_closed_fallback():
    def live_handler(request: httpx.Request) -> httpx.Response:
        if "closing" in str(request.url):
            return httpx.Response(
                200,
                json={"closingPriceInfo": {"pClosing": 29100.0, "pDrCotVal": 29250.0}},
            )
        return httpx.Response(
            200,
            json={
                "instrumentInfo": {
                    "zTitad": 1440000000000.0,
                    "eps": {"epsValue": None, "estimatedEPS": "2083", "sectorPE": 12.46},
                }
            },
        )

    app = _make_app(tsetmc_transport=httpx.MockTransport(live_handler), tsetmc_enabled=True)
    with TestClient(app) as client:
        live_resp = client.post("/api/v1/baseline/refresh", json={"use_live": True})
        assert live_resp.status_code == 200
        live_data = live_resp.json()
        assert live_data["data_source"] == "live"
        assert Decimal(live_data["market_price_irr"]) == Decimal("29100")
        assert Decimal(live_data["last_trade_price_irr"]) == Decimal("29250")
        assert Decimal(live_data["total_shares"]) == Decimal("1440000000000")
        assert Decimal(live_data["ttm_eps_irr"]) == Decimal("2083")
        assert Decimal(live_data["sector_pe"]) == Decimal("12.46")
        assert live_data["warnings"] == []

        # Presenter override mode and reset back to baseline snapshot
        override_resp = client.post(
            "/api/v1/baseline/refresh",
            json={"override_market_price_irr": "30500"},
        )
        assert override_resp.status_code == 200
        assert override_resp.json()["data_source"] == "custom_override"
        assert Decimal(override_resp.json()["market_price_irr"]) == Decimal("30500")

        reset_resp = client.post(
            "/api/v1/baseline/refresh",
            json={"reset_to_snapshot": True},
        )
        assert reset_resp.status_code == 200
        assert reset_resp.json()["data_source"] == "baseline_snapshot"
        assert Decimal(reset_resp.json()["market_price_irr"]) == Decimal("28760")


def test_refresh_timeout_and_malformed_payload_fail_closed():
    def failing_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("TSETMC timed out", request=request)

    app = _make_app(tsetmc_transport=httpx.MockTransport(failing_handler), tsetmc_enabled=True)
    with TestClient(app) as client:
        resp = client.post("/api/v1/baseline/refresh", json={"use_live": True})
        assert resp.status_code == 200
        body = resp.json()
        assert body["data_source"] == "baseline_snapshot"
        assert Decimal(body["market_price_irr"]) == Decimal("28760")
        assert len(body["warnings"]) >= 1

    def malformed_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"unexpected": "garbage"})

    app_malformed = _make_app(
        tsetmc_transport=httpx.MockTransport(malformed_handler), tsetmc_enabled=True
    )
    with TestClient(app_malformed) as client:
        resp = client.post("/api/v1/baseline/refresh", json={"use_live": True})
        assert resp.status_code == 200
        body = resp.json()
        assert body["data_source"] == "baseline_snapshot"
        assert len(body["warnings"]) >= 1


def test_refresh_codal_accounting_mismatch_fails_closed():
    def live_tsetmc(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"closingPriceInfo": {"pDrCotVal": 6900, "zTitad": 800000000000}})

    def bad_codal(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "rows": [
                    {
                        "product_name": "کاتد مس",
                        "quantity_ton": "100",
                        "unit_price_irr": "5000",
                        "reported_revenue_irr": "900000",
                    }
                ]
            },
        )

    app = _make_app(
        tsetmc_transport=httpx.MockTransport(live_tsetmc),
        codal_transport=httpx.MockTransport(bad_codal),
        codal_url="https://mock.codal.local/rows",
        tsetmc_enabled=True,
    )
    with TestClient(app) as client:
        resp = client.post("/api/v1/baseline/refresh", json={"use_live": True})
        assert resp.status_code == 200
        body = resp.json()
        assert body["data_source"] == "baseline_snapshot"
        assert Decimal(body["market_price_irr"]) == Decimal("28760")
        assert any("کدال" in w for w in body["warnings"])
