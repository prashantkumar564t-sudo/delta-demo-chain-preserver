"""Google Apps Script Web App uploader (gzip + base64 JSON POST)."""

from __future__ import annotations

import base64
import gzip
import json
import logging
import platform
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import requests

from src.config import IST, Settings

logger = logging.getLogger("delta_demo_chain.uploader")


def build_upload_payload(
    parquet_path: Path,
    row_count: int,
    settings: Settings,
    host_env: str | None = None,
) -> dict[str, Any]:
    """Compress a Parquet file with gzip (level 9), base64 encode, and build Code.gs JSON."""
    raw_bytes = parquet_path.read_bytes()
    gzip_bytes = gzip.compress(raw_bytes, compresslevel=9)
    data_b64 = base64.b64encode(gzip_bytes).decode("ascii")

    timestamp_ist = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST")
    resolved_host = host_env or f"{platform.system()} ({platform.machine()})"

    payload: dict[str, Any] = {
        "folderId": settings.demo_chain_folder_id,
        "timestamp_ist": timestamp_ist,
        "host_env": resolved_host,
        "summary": {
            "rows": row_count,
            "total_rows": row_count,
            "validation_status": "PASS",
        },
        "files": [
            {
                "subfolder": settings.subfolder,
                "filename": f"{parquet_path.name}.gz",
                "encoding": "gzip+base64",
                "data_b64": data_b64,
            }
        ],
    }
    if settings.apps_script_auth_token:
        payload["auth_token"] = settings.apps_script_auth_token
    return payload


def upload_parquet(
    parquet_path: Path,
    row_count: int,
    settings: Settings,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Upload validated Parquet artifact to Google Drive via Apps Script Web App."""
    if not parquet_path.is_file():
        raise FileNotFoundError(f"Parquet file not found for upload: {parquet_path}")

    payload = build_upload_payload(
        parquet_path=parquet_path,
        row_count=row_count,
        settings=settings,
    )
    b64_kb = round(len(payload["files"][0]["data_b64"]) / 1024.0, 2)

    if dry_run:
        logger.info(
            "Dry-run active: skipping Apps Script upload for %s (payload_b64=%.2f KB)",
            parquet_path.name,
            b64_kb,
        )
        return {
            "status": "DRY_RUN_SKIPPED",
            "filename": payload["files"][0]["filename"],
            "subfolder": settings.subfolder,
            "payload_b64_kb": b64_kb,
        }

    if not settings.apps_script_url:
        raise ValueError(
            "APPS_SCRIPT_URL is not configured. Set it in .env or GitHub Secrets."
        )

    headers: dict[str, str] = {"Content-Type": "application/json"}
    if settings.apps_script_auth_token:
        headers["X-Auth-Token"] = settings.apps_script_auth_token

    last_error: Exception | None = None
    for attempt in range(1, settings.max_retries + 1):
        try:
            resp = requests.post(
                settings.apps_script_url,
                data=json.dumps(payload),
                headers=headers,
                timeout=max(settings.request_timeout_sec, 60),
                allow_redirects=True,
            )
            if resp.status_code in {429, 500, 502, 503, 504}:
                raise requests.HTTPError(
                    f"Transient HTTP {resp.status_code}: {resp.text[:200]}",
                    response=resp,
                )
            resp.raise_for_status()
            try:
                body = resp.json()
            except ValueError:
                body = {"raw_text": resp.text[:300]}
            logger.info(
                "Uploaded %s (%.2f KB b64) -> HTTP %d",
                payload["files"][0]["filename"],
                b64_kb,
                resp.status_code,
            )
            return {
                "status": "UPLOADED",
                "http_status": resp.status_code,
                "filename": payload["files"][0]["filename"],
                "response": body,
            }
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            logger.warning(
                "Upload attempt %d/%d failed: %s",
                attempt,
                settings.max_retries,
                exc,
            )
            if attempt < settings.max_retries:
                time.sleep(settings.retry_backoff_sec * attempt)

    raise RuntimeError(f"Apps Script upload failed after retries: {last_error}")
