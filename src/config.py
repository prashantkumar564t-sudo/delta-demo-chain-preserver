"""Configuration loader and constants for delta-demo-chain-preserver."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = BASE_DIR / "data"
DEFAULT_DEMO_TICKERS_URL = "https://cdn-ind.testnet.deltaex.org/v2/tickers"
DEFAULT_SUBFOLDER = "demo_option_chain"

ALLOWED_CONTRACT_TYPES = frozenset({"call_options", "put_options"})
ALLOWED_UNDERLYINGS = frozenset({"BTC", "ETH", "XAUT"})
PERP_CONTRACT_TYPE = "perpetual_futures"
DEMO_PERPETUAL_SYMBOLS: tuple[str, ...] = ("BTCUSD", "ETHUSD", "PAXGUSD", "XAUTUSD")


def load_env_file(env_path: Path | None = None) -> None:
    """Load key=value pairs from .env into os.environ without overwriting existing keys."""
    target = env_path or (BASE_DIR / ".env")
    if not target.is_file():
        return

    with target.open("r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            clean_key = key.strip()
            clean_val = val.strip().strip('"').strip("'")
            if clean_key:
                os.environ.setdefault(clean_key, clean_val)


@dataclass(frozen=True)
class Settings:
    """Runtime configuration loaded from environment variables."""

    demo_tickers_url: str
    apps_script_url: str
    apps_script_auth_token: str
    demo_chain_folder_id: str
    subfolder: str
    data_dir: Path
    request_timeout_sec: int = 15
    max_retries: int = 3
    retry_backoff_sec: float = 2.0


def get_settings(env_path: Path | None = None) -> Settings:
    """Load .env if present and return immutable Settings."""
    load_env_file(env_path)
    return Settings(
        demo_tickers_url=os.getenv("DEMO_TICKERS_URL", DEFAULT_DEMO_TICKERS_URL),
        apps_script_url=os.getenv("APPS_SCRIPT_URL", "").strip(),
        apps_script_auth_token=os.getenv("APPS_SCRIPT_AUTH_TOKEN", "").strip(),
        demo_chain_folder_id=os.getenv("DEMO_CHAIN_FOLDER_ID", "").strip(),
        subfolder=os.getenv("SUBFOLDER", DEFAULT_SUBFOLDER).strip()
        or DEFAULT_SUBFOLDER,
        data_dir=Path(os.getenv("DATA_DIR", str(DEFAULT_DATA_DIR))),
    )
