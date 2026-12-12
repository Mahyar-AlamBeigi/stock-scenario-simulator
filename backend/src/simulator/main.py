"""FastAPI application factory and lifespan initialization."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from simulator.api.routes import router as api_router
from simulator.config import Settings, get_settings
from simulator.data.providers import (
    BaselineSnapshotStore,
    CodalProvider,
    MarketDataService,
    TsetmcProvider,
)
from simulator.domain.schemas import BaselineRefreshRequest


def build_market_data_service(settings: Settings) -> MarketDataService:
    """Construct MarketDataService from runtime configuration."""
    snapshot_store = BaselineSnapshotStore(settings.baseline_path)
    tsetmc_provider = TsetmcProvider(
        closing_url_template=settings.tsetmc_endpoint_template,
        instrument_url_template=settings.tsetmc_instrument_endpoint_template,
        timeout_seconds=settings.http_timeout_seconds,
        max_retries=settings.http_max_retries,
    )
    codal_provider = CodalProvider(
        endpoint_url=settings.codal_endpoint_url,
        timeout_seconds=settings.http_timeout_seconds,
    )
    return MarketDataService(
        snapshot_store=snapshot_store,
        tsetmc_provider=tsetmc_provider,
        codal_provider=codal_provider,
        tsetmc_enabled=settings.tsetmc_enabled,
    )


def create_app(
    settings: Settings | None = None,
    market_data_service: MarketDataService | None = None,
) -> FastAPI:
    """Create configured FastAPI app with CORS and MarketDataService."""
    resolved_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        if not hasattr(application.state, "market_data_service"):
            application.state.market_data_service = (
                market_data_service or build_market_data_service(resolved_settings)
            )
        if market_data_service is None and resolved_settings.tsetmc_enabled:
            await application.state.market_data_service.refresh(
                BaselineRefreshRequest(use_live=True)
            )
        yield

    application = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        lifespan=lifespan,
    )

    if market_data_service is not None:
        application.state.market_data_service = market_data_service
    else:
        application.state.market_data_service = build_market_data_service(resolved_settings)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router, prefix=resolved_settings.api_prefix)

    @application.get("/health", include_in_schema=False)
    async def root_health_alias():
        baseline, data_source, _ = application.state.market_data_service.get_state()
        return {
            "status": "ok",
            "symbol": baseline.symbol,
            "isin": baseline.isin,
            "data_source": data_source,
            "as_of_timestamp": baseline.as_of_timestamp,
        }

    return application


app = create_app()
