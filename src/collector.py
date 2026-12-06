"""Unauthenticated Delta Exchange Demo BTC/ETH Options Chain Collector."""

from __future__ import annotations

import argparse
import logging
import signal
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
import requests

from src.config import (
    ALLOWED_CONTRACT_TYPES,
    ALLOWED_UNDERLYINGS,
    DEMO_PERPETUAL_SYMBOLS,
    IST,
    PERP_CONTRACT_TYPE,
    Settings,
    get_settings,
)
from src.uploader import upload_parquet

SCHEMA_COLUMNS: tuple[str, ...] = (
    "timestamp_ist",
    "symbol",
    "underlying",
    "option_type",
    "strike_price",
    "expiry",
    "mark_price",
    "best_bid",
    "best_ask",
    "bid_size",
    "ask_size",
    "delta",
    "iv",
    "oi",
)

NON_NULL_COLUMNS: tuple[str, ...] = (
    "timestamp_ist",
    "symbol",
    "underlying",
    "option_type",
    "strike_price",
)

PARQUET_SCHEMA = pa.schema(
    [
        pa.field("timestamp_ist", pa.string(), nullable=False),
        pa.field("symbol", pa.string(), nullable=False),
        pa.field("underlying", pa.string(), nullable=False),
        pa.field("option_type", pa.string(), nullable=False),
        pa.field("strike_price", pa.float64(), nullable=False),
        pa.field("expiry", pa.string(), nullable=True),
        pa.field("mark_price", pa.float64(), nullable=True),
        pa.field("best_bid", pa.float64(), nullable=True),
        pa.field("best_ask", pa.float64(), nullable=True),
        pa.field("bid_size", pa.float64(), nullable=True),
        pa.field("ask_size", pa.float64(), nullable=True),
        pa.field("delta", pa.float64(), nullable=True),
        pa.field("iv", pa.float64(), nullable=True),
        pa.field("oi", pa.float64(), nullable=True),
    ]
)

PERP_SCHEMA_COLUMNS: tuple[str, ...] = (
    "timestamp_ist",
    "symbol",
    "underlying",
    "mark_price",
    "spot_price",
    "best_bid",
    "best_ask",
    "bid_size",
    "ask_size",
    "funding_rate",
    "oi",
)

PERP_NON_NULL_COLUMNS: tuple[str, ...] = (
    "timestamp_ist",
    "symbol",
    "underlying",
)

PERP_PARQUET_SCHEMA = pa.schema(
    [
        pa.field("timestamp_ist", pa.string(), nullable=False),
        pa.field("symbol", pa.string(), nullable=False),
        pa.field("underlying", pa.string(), nullable=False),
        pa.field("mark_price", pa.float64(), nullable=True),
        pa.field("spot_price", pa.float64(), nullable=True),
        pa.field("best_bid", pa.float64(), nullable=True),
        pa.field("best_ask", pa.float64(), nullable=True),
        pa.field("bid_size", pa.float64(), nullable=True),
        pa.field("ask_size", pa.float64(), nullable=True),
        pa.field("funding_rate", pa.float64(), nullable=True),
        pa.field("oi", pa.float64(), nullable=True),
    ]
)

logger = logging.getLogger("delta_demo_chain.collector")


def configure_logging() -> None:
    """Configure structured ISO +05:30 IST logging."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
        force=True,
    )


def _to_float(value: Any) -> float | None:
    """Safely convert numeric/string ticker fields to float or None."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _extract_expiry(ticker: dict[str, Any], symbol: str) -> str | None:
    """Extract expiry from ticker fields or symbol suffix (DDMMYY -> YYYY-MM-DD)."""
    for key in ("expiry", "settlement_time"):
        raw = ticker.get(key)
        if raw:
            return str(raw)

    parts = symbol.split("-")
    if len(parts) >= 4 and len(parts[-1]) == 6 and parts[-1].isdigit():
        dd, mm, yy = parts[-1][:2], parts[-1][2:4], parts[-1][4:6]
        return f"20{yy}-{mm}-{dd}"
    return None


def fetch_demo_tickers(settings: Settings) -> list[dict[str, Any]]:
    """Call unauthenticated public Delta Demo /v2/tickers with bounded retries."""
    headers = {
        "Accept": "application/json",
        "User-Agent": "DeltaDemoChainPreserver/1.0",
    }
    last_error: Exception | None = None
    for attempt in range(1, settings.max_retries + 1):
        try:
            resp = requests.get(
                settings.demo_tickers_url,
                headers=headers,
                timeout=settings.request_timeout_sec,
            )
            if resp.status_code in {429, 500, 502, 503, 504}:
                raise requests.HTTPError(
                    f"Transient HTTP {resp.status_code}", response=resp
                )
            resp.raise_for_status()
            payload = resp.json()
            result = payload.get("result")
            if not isinstance(result, list):
                raise TypeError(
                    "Unexpected /v2/tickers response: missing 'result' list"
                )
            return result
        except (requests.RequestException, ValueError, TypeError) as exc:
            last_error = exc
            logger.warning(
                "Ticker fetch attempt %d/%d failed: %s",
                attempt,
                settings.max_retries,
                exc,
            )
            if attempt < settings.max_retries:
                time.sleep(settings.retry_backoff_sec * attempt)

    raise RuntimeError(f"Failed to fetch Demo tickers after retries: {last_error}")


def normalize_option_rows(
    tickers: list[dict[str, Any]],
    timestamp_ist: str,
) -> list[dict[str, Any]]:
    """Filter BTC/ETH call_options & put_options and map to the 14-column schema."""
    rows: list[dict[str, Any]] = []
    for item in tickers:
        contract_type = item.get("contract_type")
        underlying = item.get("underlying_asset_symbol")
        if (
            contract_type not in ALLOWED_CONTRACT_TYPES
            or underlying not in ALLOWED_UNDERLYINGS
        ):
            continue

        symbol = str(item.get("symbol", "")).strip()
        strike_price = _to_float(item.get("strike_price"))
        if not symbol or strike_price is None:
            continue

        quotes = item.get("quotes") or {}
        greeks = item.get("greeks") or {}

        iv_val = _to_float(
            quotes.get("mark_iv")
            or greeks.get("mark_iv")
            or item.get("mark_vol")
            or item.get("iv")
        )
        oi_val = _to_float(
            item.get("oi") if item.get("oi") is not None else item.get("open_interest")
        )

        rows.append(
            {
                "timestamp_ist": timestamp_ist,
                "symbol": symbol,
                "underlying": str(underlying),
                "option_type": str(contract_type),
                "strike_price": strike_price,
                "expiry": _extract_expiry(item, symbol),
                "mark_price": _to_float(item.get("mark_price")),
                "best_bid": _to_float(quotes.get("best_bid")),
                "best_ask": _to_float(quotes.get("best_ask")),
                "bid_size": _to_float(quotes.get("bid_size")),
                "ask_size": _to_float(quotes.get("ask_size")),
                "delta": _to_float(greeks.get("delta")),
                "iv": iv_val,
                "oi": oi_val,
            }
        )
    return rows


def normalize_perp_rows(
    tickers: list[dict[str, Any]],
    timestamp_ist: str,
) -> list[dict[str, Any]]:
    """Filter target Demo perpetual_futures contracts and map to the 11-column schema."""
    allowed_perps = frozenset(DEMO_PERPETUAL_SYMBOLS)
    rows: list[dict[str, Any]] = []
    for item in tickers:
        if item.get("contract_type") != PERP_CONTRACT_TYPE:
            continue
        symbol = str(item.get("symbol", "")).strip()
        if symbol not in allowed_perps:
            continue

        quotes = item.get("quotes") or {}
        underlying = str(item.get("underlying_asset_symbol") or symbol.replace("USD", "")).strip()
        oi_val = _to_float(
            item.get("oi") if item.get("oi") is not None else item.get("open_interest")
        )
        rows.append(
            {
                "timestamp_ist": timestamp_ist,
                "symbol": symbol,
                "underlying": underlying,
                "mark_price": _to_float(item.get("mark_price")),
                "spot_price": _to_float(item.get("spot_price")),
                "best_bid": _to_float(quotes.get("best_bid")),
                "best_ask": _to_float(quotes.get("best_ask")),
                "bid_size": _to_float(quotes.get("bid_size")),
                "ask_size": _to_float(quotes.get("ask_size")),
                "funding_rate": _to_float(item.get("funding_rate")),
                "oi": oi_val,
            }
        )
    return rows


def deduplicate_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate buffered rows by (timestamp_ist, symbol) preserving order."""
    seen: set[tuple[str, str]] = set()
    deduped: list[dict[str, Any]] = []
    for row in rows:
        key = (str(row["timestamp_ist"]), str(row["symbol"]))
        if key not in seen:
            seen.add(key)
            deduped.append(row)
    return deduped


def write_parquet(rows: list[dict[str, Any]], output_path: Path) -> Path:
    """Write rows to a Snappy-compressed Parquet file using the locked 14-column schema."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    columns = {col: [row[col] for row in rows] for col in SCHEMA_COLUMNS}
    table = pa.table(columns, schema=PARQUET_SCHEMA)
    pq.write_table(table, output_path, compression="snappy")
    return output_path


def write_perp_parquet(rows: list[dict[str, Any]], output_path: Path) -> Path:
    """Write Demo perpetual snapshot rows to an isolated Snappy-compressed Parquet file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    columns = {col: [row[col] for row in rows] for col in PERP_SCHEMA_COLUMNS}
    table = pa.table(columns, schema=PERP_PARQUET_SCHEMA)
    pq.write_table(table, output_path, compression="snappy")
    return output_path


def validate_parquet_with_duckdb(parquet_path: Path) -> dict[str, Any]:
    """Validate Parquet readability, row count > 0, 14-column schema, and non-null keys."""
    if not parquet_path.is_file():
        raise FileNotFoundError(f"Parquet file missing: {parquet_path}")

    path_literal = str(parquet_path).replace("'", "''")
    con = duckdb.connect(database=":memory:")
    try:
        desc_rows = con.execute(
            f"DESCRIBE SELECT * FROM read_parquet('{path_literal}')"
        ).fetchall()
        actual_cols = tuple(r[0] for r in desc_rows)
        if actual_cols != SCHEMA_COLUMNS:
            raise ValueError(
                f"Schema mismatch: expected {SCHEMA_COLUMNS}, got {actual_cols}"
            )

        null_checks = ", ".join(
            f"SUM(CASE WHEN {col} IS NULL THEN 1 ELSE 0 END)"
            for col in NON_NULL_COLUMNS
        )
        stats_row = con.execute(
            f"SELECT COUNT(*), COUNT(DISTINCT timestamp_ist), "
            f"SUM(CASE WHEN underlying = 'BTC' THEN 1 ELSE 0 END), "
            f"SUM(CASE WHEN underlying = 'ETH' THEN 1 ELSE 0 END), "
            f"SUM(CASE WHEN underlying = 'XAUT' THEN 1 ELSE 0 END), "
            f"{null_checks} "
            f"FROM read_parquet('{path_literal}')"
        ).fetchone()
        if stats_row is None:
            raise ValueError("DuckDB validation query returned no stats.")

        row_count = int(stats_row[0])
        if row_count <= 0:
            raise ValueError(f"Parquet file has 0 rows: {parquet_path}")

        for idx, col in enumerate(NON_NULL_COLUMNS):
            null_count = int(stats_row[5 + idx])
            if null_count > 0:
                raise ValueError(
                    f"Null constraint violated on '{col}': {null_count} nulls"
                )

        return {
            "rows": row_count,
            "distinct_timestamps": int(stats_row[1]),
            "btc_rows": int(stats_row[2]),
            "eth_rows": int(stats_row[3]),
            "xaut_rows": int(stats_row[4]),
        }
    finally:
        con.close()


def validate_perp_parquet_with_duckdb(parquet_path: Path) -> dict[str, Any]:
    """Validate isolated Demo perpetual Parquet readability, schema, keys, and positive prices."""
    if not parquet_path.is_file():
        raise FileNotFoundError(f"Perp Parquet file missing: {parquet_path}")

    path_literal = str(parquet_path).replace("'", "''")
    con = duckdb.connect(database=":memory:")
    try:
        desc_rows = con.execute(
            f"DESCRIBE SELECT * FROM read_parquet('{path_literal}')"
        ).fetchall()
        actual_cols = tuple(r[0] for r in desc_rows)
        if actual_cols != PERP_SCHEMA_COLUMNS:
            raise ValueError(
                f"Perp schema mismatch: expected {PERP_SCHEMA_COLUMNS}, got {actual_cols}"
            )

        null_checks = ", ".join(
            f"SUM(CASE WHEN {col} IS NULL THEN 1 ELSE 0 END)"
            for col in PERP_NON_NULL_COLUMNS
        )
        stats_row = con.execute(
            f"SELECT COUNT(*), COUNT(DISTINCT timestamp_ist), COUNT(DISTINCT symbol), "
            f"SUM(CASE WHEN mark_price IS NULL OR mark_price <= 0 THEN 1 ELSE 0 END), "
            f"{null_checks} "
            f"FROM read_parquet('{path_literal}')"
        ).fetchone()
        if stats_row is None:
            raise ValueError("DuckDB perp validation query returned no stats.")

        row_count = int(stats_row[0])
        if row_count <= 0:
            raise ValueError(f"Perp Parquet file has 0 rows: {parquet_path}")

        bad_prices = int(stats_row[3])
        if bad_prices > 0:
            raise ValueError(f"Invalid non-positive/null mark_price count: {bad_prices}")

        for idx, col in enumerate(PERP_NON_NULL_COLUMNS):
            null_count = int(stats_row[4 + idx])
            if null_count > 0:
                raise ValueError(
                    f"Perp null constraint violated on '{col}': {null_count} nulls"
                )

        return {
            "rows": row_count,
            "distinct_timestamps": int(stats_row[1]),
            "distinct_symbols": int(stats_row[2]),
        }
    finally:
        con.close()


def run_collection(
    duration_minutes: int = 300,
    dry_run: bool = False,
    settings: Settings | None = None,
) -> dict[str, Any]:
    """Run wall-clock 1-minute aligned polling loop with try...finally flush safety."""
    cfg = settings or get_settings()
    shift_start = datetime.now(IST)
    end_time = shift_start + timedelta(minutes=duration_minutes)
    filename = f"demo_btc_eth_chain_{shift_start.strftime('%Y%m%d_%H%M')}_IST.parquet"
    output_path = cfg.data_dir / filename
    perp_filename = f"demo_perp_1m_{shift_start.strftime('%Y%m%d_%H%M')}_IST.parquet"
    perp_output_path = cfg.data_dir / perp_filename

    buffer: list[dict[str, Any]] = []
    perp_buffer: list[dict[str, Any]] = []
    stop_requested = False

    def _handle_signal(signum: int, _frame: Any) -> None:
        nonlocal stop_requested
        logger.warning("Signal %d received; stopping loop for safe flush.", signum)
        stop_requested = True

    signal.signal(signal.SIGINT, _handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_signal)

    logger.info(
        "Starting Demo Chain Collector | duration=%d min | dry_run=%s | output=%s",
        duration_minutes,
        dry_run,
        output_path,
    )

    result: dict[str, Any] = {
        "status": "EMPTY",
        "rows": 0,
        "output_path": str(output_path),
    }
    try:
        while not stop_requested:
            poll_dt = datetime.now(IST)
            poll_iso = poll_dt.isoformat(timespec="seconds")
            try:
                tickers = fetch_demo_tickers(cfg)
                rows = normalize_option_rows(tickers, timestamp_ist=poll_iso)
                perp_rows = normalize_perp_rows(tickers, timestamp_ist=poll_iso)
                buffer.extend(rows)
                perp_buffer.extend(perp_rows)
                logger.info(
                    "Poll @ %s | fetched=%d options (%d perps) | buffered=%d opts",
                    poll_iso,
                    len(rows),
                    len(perp_rows),
                    len(buffer),
                )
            except Exception:
                logger.exception("Poll failed at %s; continuing shift.", poll_iso)

            now = datetime.now(IST)
            next_minute = now.replace(second=0, microsecond=0) + timedelta(minutes=1)
            if next_minute >= end_time or stop_requested:
                break

            sleep_sec = max(0.0, (next_minute - now).total_seconds())
            logger.info("Sleeping %.1fs until next wall-clock minute...", sleep_sec)
            while sleep_sec > 0 and not stop_requested:
                chunk = min(sleep_sec, 1.0)
                time.sleep(chunk)
                sleep_sec -= chunk
    finally:
        logger.info("Entering finally flush block (%d raw rows buffered).", len(buffer))
        deduped = deduplicate_rows(buffer)
        if not deduped:
            logger.error("No rows collected; skipping Parquet write and upload.")
        else:
            write_parquet(deduped, output_path)
            stats = validate_parquet_with_duckdb(output_path)
            logger.info("DuckDB validation PASS: %s", stats)

            upload_result = upload_parquet(
                parquet_path=output_path,
                row_count=stats["rows"],
                settings=cfg,
                dry_run=dry_run,
            )
            result = {
                "status": "PASS",
                "output_path": str(output_path),
                "validation": stats,
                "upload": upload_result,
            }

        deduped_perp = deduplicate_rows(perp_buffer)
        if deduped_perp:
            write_perp_parquet(deduped_perp, perp_output_path)
            perp_stats = validate_perp_parquet_with_duckdb(perp_output_path)
            logger.info("DuckDB perp validation PASS: %s", perp_stats)
            perp_upload_result = upload_parquet(
                parquet_path=perp_output_path,
                row_count=perp_stats["rows"],
                settings=cfg,
                dry_run=dry_run,
            )
            result["perp_output_path"] = str(perp_output_path)
            result["perp_validation"] = perp_stats
            result["perp_upload"] = perp_upload_result
    return result


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments for collector execution."""
    parser = argparse.ArgumentParser(
        description="Delta Exchange Demo BTC/ETH Options Chain Collector"
    )
    parser.add_argument(
        "--duration-minutes",
        type=int,
        default=300,
        help="Shift duration in minutes (default: 300)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Write & validate Parquet locally without uploading to Apps Script",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    configure_logging()
    args = parse_args(argv)
    if args.duration_minutes <= 0:
        logger.error("--duration-minutes must be > 0")
        return 2

    result = run_collection(
        duration_minutes=args.duration_minutes,
        dry_run=args.dry_run,
    )
    return 0 if result.get("status") == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
