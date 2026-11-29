"""Unit and contract tests for delta-demo-chain-preserver."""

from __future__ import annotations

import base64
import gzip
import json
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.collector import (
    PARQUET_SCHEMA,
    SCHEMA_COLUMNS,
    deduplicate_rows,
    fetch_demo_tickers,
    normalize_option_rows,
    run_collection,
    validate_parquet_with_duckdb,
    write_parquet,
)
from src.config import Settings
from src.uploader import build_upload_payload, upload_parquet


def _sample_tickers() -> list[dict[str, Any]]:
    """Return representative mixed Demo API tickers."""
    return [
        {
            "symbol": "P-BTC-80000-251226",
            "contract_type": "put_options",
            "underlying_asset_symbol": "BTC",
            "strike_price": "80000",
            "mark_price": "20512.74",
            "oi": "0.11",
            "quotes": {
                "best_bid": "20250",
                "best_ask": "20470",
                "bid_size": "145",
                "ask_size": "68",
                "mark_iv": "0.4132",
            },
            "greeks": {"delta": "-0.9955"},
        },
        {
            "symbol": "C-ETH-3500-251226",
            "contract_type": "call_options",
            "underlying_asset_symbol": "ETH",
            "strike_price": "3500",
            "mark_price": "120.5",
            "oi": "12.5",
            "quotes": {
                "best_bid": "118.0",
                "best_ask": "122.0",
                "bid_size": "50",
                "ask_size": "40",
                "mark_iv": "0.55",
            },
            "greeks": {"delta": "0.42"},
        },
        {
            "symbol": "BTCUSD",
            "contract_type": "perpetual_futures",
            "underlying_asset_symbol": "BTC",
            "strike_price": None,
        },
        {
            "symbol": "C-SOL-200-251226",
            "contract_type": "call_options",
            "underlying_asset_symbol": "SOL",
            "strike_price": "200",
        },
    ]


def _make_settings(tmp_path: Path) -> Settings:
    """Create isolated Settings for tests."""
    return Settings(
        demo_tickers_url="https://cdn-ind.testnet.deltaex.org/v2/tickers",
        apps_script_url="https://example.invalid/exec",
        apps_script_auth_token="test-token",
        demo_chain_folder_id="folder-123",
        subfolder="demo_option_chain",
        data_dir=tmp_path,
        request_timeout_sec=5,
        max_retries=2,
        retry_backoff_sec=0.01,
    )


def test_normalize_option_rows_filters_and_maps_14_columns() -> None:
    """Only BTC/ETH call_options & put_options should be mapped to the 14-col schema."""
    ts = "2026-11-29T12:00:00+05:30"
    rows = normalize_option_rows(_sample_tickers(), timestamp_ist=ts)
    assert len(rows) == 2
    assert tuple(rows[0].keys()) == SCHEMA_COLUMNS
    assert rows[0]["symbol"] == "P-BTC-80000-251226"
    assert rows[0]["underlying"] == "BTC"
    assert rows[0]["option_type"] == "put_options"
    assert rows[0]["strike_price"] == 80000.0
    assert rows[0]["expiry"] == "2026-12-25"
    assert rows[0]["iv"] == 0.4132
    assert rows[1]["underlying"] == "ETH"
    assert rows[1]["option_type"] == "call_options"


def test_fetch_demo_tickers_sends_unauthenticated_get(tmp_path: Path) -> None:
    """fetch_demo_tickers must never send Authorization or API key headers."""
    settings = _make_settings(tmp_path)
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"result": _sample_tickers()}

    with patch("src.collector.requests.get", return_value=mock_resp) as mock_get:
        result = fetch_demo_tickers(settings)

    assert len(result) == 4
    called_headers = mock_get.call_args.kwargs["headers"]
    lower_keys = {k.lower() for k in called_headers}
    assert "authorization" not in lower_keys
    assert "api-key" not in lower_keys
    assert "signature" not in lower_keys


def test_try_finally_flushes_and_validates_on_interruption(tmp_path: Path) -> None:
    """Buffered rows from poll 1 must flush to Snappy Parquet even if sleep interrupts."""
    settings = _make_settings(tmp_path)

    with (
        patch("src.collector.fetch_demo_tickers", return_value=_sample_tickers()),
        patch(
            "src.collector.time.sleep", side_effect=RuntimeError("Simulated interrupt")
        ),
        pytest.raises(RuntimeError, match="Simulated interrupt"),
    ):
        run_collection(duration_minutes=5, dry_run=True, settings=settings)

    parquet_files = list(tmp_path.glob("demo_btc_eth_chain_*_IST.parquet"))
    assert len(parquet_files) == 1
    stats = validate_parquet_with_duckdb(parquet_files[0])
    assert stats["rows"] == 2
    assert stats["btc_rows"] == 1
    assert stats["eth_rows"] == 1


def test_duckdb_validation_rejects_null_key(tmp_path: Path) -> None:
    """DuckDB validation must reject Parquet files with null primary key fields."""
    bad_path = tmp_path / "bad.parquet"
    table = pa.table(
        {
            "timestamp_ist": ["2026-11-29T12:00:00+05:30"],
            "symbol": [None],
            "underlying": ["BTC"],
            "option_type": ["call_options"],
            "strike_price": [90000.0],
            "expiry": ["2026-12-25"],
            "mark_price": [100.0],
            "best_bid": [99.0],
            "best_ask": [101.0],
            "bid_size": [1.0],
            "ask_size": [1.0],
            "delta": [0.5],
            "iv": [0.5],
            "oi": [10.0],
        },
        schema=pa.schema(
            [
                pa.field(
                    f.name,
                    f.type,
                    nullable=True,
                )
                for f in PARQUET_SCHEMA
            ]
        ),
    )
    pq.write_table(table, bad_path, compression="snappy")

    with pytest.raises(ValueError, match="Null constraint violated"):
        validate_parquet_with_duckdb(bad_path)


def test_uploader_gzip_base64_and_dry_run(tmp_path: Path) -> None:
    """Uploader must build valid gzip+base64 Code.gs JSON and skip POST in dry-run."""
    settings = _make_settings(tmp_path)
    rows = deduplicate_rows(
        normalize_option_rows(_sample_tickers(), "2026-11-29T12:00:00+05:30")
    )
    parquet_path = write_parquet(
        rows, tmp_path / "demo_btc_eth_chain_20261129_1200_IST.parquet"
    )

    payload = build_upload_payload(parquet_path, row_count=2, settings=settings)
    assert payload["auth_token"] == "test-token"
    assert payload["folderId"] == "folder-123"
    assert payload["summary"]["validation_status"] == "PASS"
    file_entry = payload["files"][0]
    assert file_entry["subfolder"] == "demo_option_chain"
    assert file_entry["filename"] == "demo_btc_eth_chain_20261129_1200_IST.parquet.gz"

    decompressed = gzip.decompress(base64.b64decode(file_entry["data_b64"]))
    assert decompressed == parquet_path.read_bytes()

    with patch("src.uploader.requests.post") as mock_post:
        dry_res = upload_parquet(
            parquet_path, row_count=2, settings=settings, dry_run=True
        )
        assert dry_res["status"] == "DRY_RUN_SKIPPED"
        mock_post.assert_not_called()

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"status": "OK"}
        mock_post.return_value = mock_resp

        live_res = upload_parquet(
            parquet_path, row_count=2, settings=settings, dry_run=False
        )
        assert live_res["status"] == "UPLOADED"
        assert mock_post.call_count == 1
        sent_json = json.loads(mock_post.call_args.kwargs["data"])
        assert sent_json["files"][0]["subfolder"] == "demo_option_chain"
