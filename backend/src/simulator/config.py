"""Application configuration loaded via Pydantic Settings."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BASELINE_PATH = BACKEND_ROOT / "data" / "baseline_femeli.json"


class Settings(BaseSettings):
    """Runtime settings for the simulator backend."""

    app_name: str = "شبیه‌ساز سناریوی سهام | فملی"
    app_version: str = "0.1.0"
    api_prefix: str = "/api/v1"
    baseline_path: Path = DEFAULT_BASELINE_PATH

    tsetmc_enabled: bool = True
    tsetmc_endpoint_template: str = (
        "https://cdn.tsetmc.com/api/ClosingPrice/GetClosingPriceInfo/{ins_code}"
    )
    tsetmc_instrument_endpoint_template: str = (
        "https://cdn.tsetmc.com/api/Instrument/GetInstrumentInfo/{ins_code}"
    )
    codal_endpoint_url: str | None = None

    http_timeout_seconds: float = 4.0
    http_max_retries: int = 2
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]

    model_config = SettingsConfigDict(
        env_prefix="SIMULATOR_",
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
