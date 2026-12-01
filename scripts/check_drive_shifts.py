#!/usr/bin/env python3
"""Monitor, audit, and log new Parquet shift files in Google Drive demo_option_chain.

This utility inspects Google Drive via rclone lsjson, identifies newly uploaded
option chain Parquet files, downloads them one at a time to a local temp folder,
performs a strict DuckDB data quality audit, logs the summary, and immediately
removes the local temporary file while leaving the Google Drive file untouched.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import logging
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOGS_DIR = PROJECT_ROOT / "logs"
STATE_FILE = LOGS_DIR / "drive_monitor_state.json"
LOG_FILE = LOGS_DIR / "drive_monitor.log"
JSONL_FILE = LOGS_DIR / "drive_monitor.jsonl"
DEFAULT_REMOTE_PATH = "gdrive:00_MASTER_WORKSPACE/demo_option_chain"
DEFAULT_TEMP_DIR = Path(tempfile.gettempdir()) / "delta_chain_monitor_tmp"
SUBPROCESS_FLAGS = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW

CRITICAL_COLUMNS: tuple[str, ...] = (
    "timestamp_ist",
    "symbol",
    "underlying",
    "option_type",
    "strike_price",
    "expiry",
    "mark_price",
    "delta",
    "iv",
    "oi",
)

logger = logging.getLogger("check_drive_shifts")


def configure_logging(verbose: bool = False) -> None:
    """Set up console and file logging."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    level = logging.DEBUG if verbose else logging.INFO

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)

    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(console_handler)
    root.addHandler(file_handler)


def load_state() -> dict[str, Any]:
    """Load monitor state tracking previously analyzed files."""
    if not STATE_FILE.is_file():
        return {"version": 1, "last_run_ist": None, "processed_files": {}}
    try:
        with STATE_FILE.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
            if not isinstance(data, dict):
                return {"version": 1, "last_run_ist": None, "processed_files": {}}
            data.setdefault("processed_files", {})
            return data
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Failed to parse %s: %s; starting fresh.", STATE_FILE, exc)
        return {"version": 1, "last_run_ist": None, "processed_files": {}}


def save_state(state: dict[str, Any]) -> None:
    """Atomically persist state JSON."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = STATE_FILE.with_suffix(".json.tmp")
    with tmp_path.open("w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2, ensure_ascii=False)
    tmp_path.replace(STATE_FILE)


def list_remote_parquet_files(
    remote_path: str = DEFAULT_REMOTE_PATH,
    timeout_sec: int = 35,
) -> list[dict[str, Any]]:
    """List .parquet files in Google Drive using rclone lsjson."""
    cmd = [
        "rclone",
        "lsjson",
        remote_path,
        "--include",
        "*.parquet",
        "--files-only",
    ]
    logger.debug("Executing: %s", " ".join(cmd))
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
            creationflags=SUBPROCESS_FLAGS,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"rclone lsjson timed out after {timeout_sec}s for {remote_path}"
        ) from exc
    except FileNotFoundError as exc:
        raise RuntimeError(
            "rclone binary not found in PATH. Ensure rclone is installed."
        ) from exc

    if proc.returncode != 0:
        err_msg = proc.stderr.strip() or f"exit code {proc.returncode}"
        raise RuntimeError(f"rclone lsjson failed on {remote_path}: {err_msg}")

    try:
        items = json.loads(proc.stdout)
        if not isinstance(items, list):
            return []
        items.sort(key=lambda x: str(x.get("Name", "")))
        return items
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Failed to parse rclone output as JSON: {proc.stdout}") from exc


def download_single_parquet(
    remote_path: str,
    filename: str,
    target_path: Path,
    timeout_sec: int = 120,
) -> Path:
    """Download one Parquet file from Google Drive to local target using rclone copyto."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    remote_file = f"{remote_path.rstrip('/')}/{filename}"
    cmd = [
        "rclone",
        "copyto",
        remote_file,
        str(target_path),
    ]
    logger.debug("Downloading %s -> %s", remote_file, target_path)
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
            creationflags=SUBPROCESS_FLAGS,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"Download timed out after {timeout_sec}s for {filename}"
        ) from exc

    if proc.returncode != 0:
        err_msg = proc.stderr.strip() or f"exit code {proc.returncode}"
        raise RuntimeError(f"Failed to download {filename}: {err_msg}")

    if not target_path.is_file() or target_path.stat().st_size == 0:
        raise RuntimeError(f"Downloaded file missing or empty: {target_path}")

    return target_path


def analyze_parquet_file(fpath: Path) -> dict[str, Any]:
    """Execute read-only DuckDB audit against the local Parquet file."""
    import duckdb

    fsize = fpath.stat().st_size
    fsize_kb = round(fsize / 1024.0, 2)
    fsize_mb = round(fsize / (1024.0 * 1024.0), 4)

    con = duckdb.connect(database=":memory:")
    safe_path = str(fpath).replace("\\", "/")

    try:
        schema_rows = con.execute(
            f"DESCRIBE SELECT * FROM read_parquet('{safe_path}')"
        ).fetchall()
        cols = [r[0] for r in schema_rows]

        overview = con.execute(f"""
            SELECT 
                COUNT(*) as total_rows,
                COUNT(DISTINCT timestamp_ist) as distinct_minutes,
                MIN(timestamp_ist) as start_ist,
                MAX(timestamp_ist) as end_ist,
                SUM(CASE WHEN underlying = 'BTC' THEN 1 ELSE 0 END) as btc_rows,
                SUM(CASE WHEN underlying = 'ETH' THEN 1 ELSE 0 END) as eth_rows
            FROM read_parquet('{safe_path}')
        """).fetchone()

        if overview is None or overview[0] == 0:
            raise ValueError(f"Parquet file {fpath.name} contains 0 rows.")

        total_rows = int(overview[0])
        distinct_minutes = int(overview[1])
        start_ist = str(overview[2])
        end_ist = str(overview[3])
        btc_rows = int(overview[4])
        eth_rows = int(overview[5])

        expiry_rows = con.execute(f"""
            SELECT DISTINCT expiry FROM read_parquet('{safe_path}') ORDER BY expiry
        """).fetchall()
        expiry_list = [r[0] for r in expiry_rows if r[0] is not None]

        null_exprs = ", ".join(
            f"SUM(CASE WHEN {col} IS NULL THEN 1 ELSE 0 END)"
            for col in CRITICAL_COLUMNS
            if col in cols
        )
        null_query = f"SELECT {null_exprs} FROM read_parquet('{safe_path}')"
        null_res = con.execute(null_query).fetchone()

        null_summary: dict[str, int] = {}
        if null_res is not None:
            active_crit = [c for c in CRITICAL_COLUMNS if c in cols]
            for idx, col in enumerate(active_crit):
                null_summary[col] = int(null_res[idx])

        total_critical_nulls = sum(null_summary.values())
        validation_status = "PASS" if total_critical_nulls == 0 else "FAIL_NULLS"

        return {
            "filename": fpath.name,
            "size_bytes": fsize,
            "size_kb": fsize_kb,
            "size_mb": fsize_mb,
            "total_rows": total_rows,
            "distinct_minutes": distinct_minutes,
            "start_ist": start_ist,
            "end_ist": end_ist,
            "underlying_counts": {
                "BTC": btc_rows,
                "ETH": eth_rows,
            },
            "distinct_expiries_count": len(expiry_list),
            "expiries": expiry_list,
            "columns_count": len(cols),
            "critical_nulls": null_summary,
            "validation_status": validation_status,
        }
    finally:
        con.close()


def append_audit_records(analysis: dict[str, Any]) -> None:
    """Append analysis to human-readable log and machine-readable JSONL."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    analyzed_at = datetime.now(IST).isoformat(timespec="seconds")
    analysis_record = {
        "analyzed_at_ist": analyzed_at,
        **analysis,
    }

    with JSONL_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(analysis_record, ensure_ascii=False) + "\n")

    log_lines = [
        "=" * 70,
        f"AUDIT ENTRY: {analysis['filename']} | Status: {analysis['validation_status']}",
        f"Analyzed At IST: {analyzed_at}",
        f"Size: {analysis['size_bytes']:,} bytes ({analysis['size_kb']} KB / {analysis['size_mb']} MB)",
        f"Rows: {analysis['total_rows']:,} | Distinct Minutes: {analysis['distinct_minutes']}",
        f"Span IST: {analysis['start_ist']} -> {analysis['end_ist']}",
        f"Underlyings: BTC={analysis['underlying_counts']['BTC']:,}, ETH={analysis['underlying_counts']['ETH']:,}",
        f"Distinct Expiries ({analysis['distinct_expiries_count']}): {analysis['expiries']}",
        f"Critical Column Nulls: {analysis['critical_nulls']}",
        "=" * 70,
    ]
    with LOG_FILE.open("a", encoding="utf-8") as handle:
        handle.write("\n".join(log_lines) + "\n")


def run_drive_check(
    remote_path: str = DEFAULT_REMOTE_PATH,
    dry_run: bool = False,
    force: bool = False,
    limit: int | None = None,
    temp_dir: Path = DEFAULT_TEMP_DIR,
) -> dict[str, Any]:
    """Scan Google Drive, find unanalyzed files, process & clean up."""
    state = load_state()
    processed_files = state.get("processed_files", {})

    logger.info("Listing Parquet files in %s...", remote_path)
    remote_files = list_remote_parquet_files(remote_path)
    logger.info("Found %d total Parquet files on Google Drive.", len(remote_files))

    pending_files: list[dict[str, Any]] = []
    for item in remote_files:
        fname = item.get("Name") or item.get("Path")
        if not fname:
            continue
        if force or fname not in processed_files:
            pending_files.append(item)

    if limit is not None and limit > 0:
        pending_files = pending_files[:limit]

    logger.info("Pending files to analyze: %d", len(pending_files))

    summary = {
        "remote_path": remote_path,
        "total_remote_files": len(remote_files),
        "pending_count": len(pending_files),
        "dry_run": dry_run,
        "analyzed": [],
    }

    if dry_run:
        logger.info("[DRY-RUN] The following %d files would be audited:", len(pending_files))
        for item in pending_files:
            fname = item.get("Name")
            fsize = item.get("Size", 0)
            logger.info(" - %s (%s bytes)", fname, f"{fsize:,}")
        return summary

    if not pending_files:
        logger.info("All Google Drive Parquet files are already up-to-date in state.")
        state["last_run_ist"] = datetime.now(IST).isoformat(timespec="seconds")
        save_state(state)
        return summary

    temp_dir.mkdir(parents=True, exist_ok=True)

    for idx, item in enumerate(pending_files, 1):
        fname = str(item.get("Name"))
        local_target = temp_dir / fname
        logger.info(
            "[%d/%d] Processing %s (size: %s bytes)...",
            idx,
            len(pending_files),
            fname,
            f"{item.get('Size', 0):,}",
        )

        try:
            download_single_parquet(
                remote_path=remote_path,
                filename=fname,
                target_path=local_target,
            )
            analysis = analyze_parquet_file(local_target)
            append_audit_records(analysis)

            processed_files[fname] = {
                "analyzed_at_ist": datetime.now(IST).isoformat(timespec="seconds"),
                "size_bytes": analysis["size_bytes"],
                "total_rows": analysis["total_rows"],
                "distinct_minutes": analysis["distinct_minutes"],
                "validation_status": analysis["validation_status"],
            }
            summary["analyzed"].append(fname)
            logger.info(
                "Successfully analyzed %s: %d rows, status=%s",
                fname,
                analysis["total_rows"],
                analysis["validation_status"],
            )
        except (RuntimeError, ValueError, OSError):
            logger.exception("Failed to analyze %s", fname)
        finally:
            if local_target.is_file():
                try:
                    local_target.unlink()
                    logger.debug("Removed local temporary file: %s", local_target)
                except OSError as err:
                    logger.warning("Could not delete temp file %s: %s", local_target, err)

    state["processed_files"] = processed_files
    state["last_run_ist"] = datetime.now(IST).isoformat(timespec="seconds")
    save_state(state)

    with contextlib.suppress(OSError):
        if temp_dir.is_dir() and not any(temp_dir.iterdir()):
            temp_dir.rmdir()

    logger.info(
        "Drive check complete. %d files analyzed. State updated at %s.",
        len(summary["analyzed"]),
        STATE_FILE,
    )
    return summary


def main() -> int:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="Check, audit, and log new Delta Demo Parquet files from Google Drive."
    )
    parser.add_argument(
        "--remote",
        default=DEFAULT_REMOTE_PATH,
        help=f"Google Drive rclone remote path (default: {DEFAULT_REMOTE_PATH})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List pending files without downloading or writing logs.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-audit files even if already marked processed in state file.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit maximum number of files to audit in this run.",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable DEBUG level logging.",
    )

    args = parser.parse_args()
    configure_logging(verbose=args.verbose)

    try:
        run_drive_check(
            remote_path=args.remote,
            dry_run=args.dry_run,
            force=args.force,
            limit=args.limit,
        )
        return 0
    except (RuntimeError, ValueError, OSError) as exc:
        logger.error("check_drive_shifts failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
