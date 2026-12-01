#!/usr/bin/env python3
"""15-Minute Lightweight Google Drive Options Chain Preserver Watcher.

Periodically queries Google Drive demo_option_chain via rclone lsjson.
- If no new .parquet files are present, exits immediately with code 0.
- If one or more unanalyzed .parquet files are found, safely acquires
  an execution lock and invokes check_drive_shifts.py.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOGS_DIR = PROJECT_ROOT / "logs"
STATE_FILE = LOGS_DIR / "drive_monitor_state.json"
WATCHER_LOG = LOGS_DIR / "drive_watcher.log"
LOCK_FILE = LOGS_DIR / "watch_drive.lock"
CHECKER_SCRIPT = PROJECT_ROOT / "scripts" / "check_drive_shifts.py"
DEFAULT_REMOTE_PATH = "gdrive:00_MASTER_WORKSPACE/demo_option_chain"

MAX_LOCK_AGE_SEC = 900  # 15 minutes max lock age before treating as stale
SUBPROCESS_FLAGS = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW

logger = logging.getLogger("watch_drive_15m")


def configure_logging(verbose: bool = False) -> None:
    """Configure minimal watcher logging."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    level = logging.DEBUG if verbose else logging.INFO

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)

    file_handler = logging.FileHandler(WATCHER_LOG, encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(level)
    root.handlers.clear()
    root.addHandler(console_handler)
    root.addHandler(file_handler)


def acquire_lock() -> bool:
    """Attempt to acquire a cooperative lock file to prevent overlapping runs."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    now = time.time()

    if LOCK_FILE.is_file():
        try:
            mtime = LOCK_FILE.stat().st_mtime
            age = now - mtime
            if age < MAX_LOCK_AGE_SEC:
                logger.warning(
                    "Active lock found (%s, age=%.1fs < %ds); skipping overlap.",
                    LOCK_FILE.name,
                    age,
                    MAX_LOCK_AGE_SEC,
                )
                return False
            logger.warning(
                "Stale lock found (%s, age=%.1fs >= %ds); breaking lock.",
                LOCK_FILE.name,
                age,
                MAX_LOCK_AGE_SEC,
            )
        except OSError:
            pass

    try:
        LOCK_FILE.write_text(
            f"pid={os.getpid()}\ntime={datetime.now(IST).isoformat()}\n",
            encoding="utf-8",
        )
        return True
    except OSError as exc:
        logger.warning("Could not write lock file: %s", exc)
        return False


def release_lock() -> None:
    """Release lock file cleanly."""
    try:
        if LOCK_FILE.is_file():
            LOCK_FILE.unlink(missing_ok=True)
    except OSError:
        pass


def get_known_filenames() -> set[str]:
    """Read processed filenames from drive_monitor_state.json."""
    if not STATE_FILE.is_file():
        return set()
    try:
        with STATE_FILE.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
            if isinstance(data, dict):
                processed = data.get("processed_files", {})
                if isinstance(processed, dict):
                    return set(processed.keys())
    except (json.JSONDecodeError, OSError) as exc:
        logger.debug("State file could not be read (%s); treating as empty.", exc)
    return set()


def scan_remote_for_new_files(
    remote_path: str = DEFAULT_REMOTE_PATH,
    timeout_sec: int = 30,
) -> list[str]:
    """List .parquet files in Google Drive and return any unanalyzed filenames."""
    known = get_known_filenames()

    cmd = [
        "rclone",
        "lsjson",
        remote_path,
        "--include",
        "*.parquet",
        "--files-only",
    ]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            check=False,
            creationflags=SUBPROCESS_FLAGS,
        )
    except subprocess.TimeoutExpired:
        logger.warning("rclone lsjson timed out after %ds; skipping check.", timeout_sec)
        return []
    except FileNotFoundError:
        logger.error("rclone executable not found in PATH.")
        return []

    if proc.returncode != 0:
        logger.warning(
            "rclone lsjson failed (code %d): %s",
            proc.returncode,
            proc.stderr.strip()[:200],
        )
        return []

    try:
        items = json.loads(proc.stdout)
        if not isinstance(items, list):
            return []
        remote_names = [
            str(item.get("Name"))
            for item in items
            if item.get("Name") and str(item.get("Name")).endswith(".parquet")
        ]
        new_files = [name for name in remote_names if name not in known]
        return new_files
    except json.JSONDecodeError:
        logger.warning("Failed to parse rclone output as JSON.")
        return []


def run_watcher(remote_path: str = DEFAULT_REMOTE_PATH) -> int:
    """Execute 15-minute watcher workflow."""
    if not acquire_lock():
        return 0

    try:
        logger.debug("Checking %s for new Parquet files...", remote_path)
        new_files = scan_remote_for_new_files(remote_path)

        if not new_files:
            logger.info("No new Parquet shift files pending on Google Drive (clean exit 0).")
            return 0

        logger.info(
            "Found %d new Parquet shift file(s): %s. Invoking check_drive_shifts.py...",
            len(new_files),
            ", ".join(new_files),
        )

        cmd = [sys.executable, str(CHECKER_SCRIPT), "--remote", remote_path]
        proc = subprocess.run(cmd, check=False, creationflags=SUBPROCESS_FLAGS)
        logger.info("check_drive_shifts.py finished with return code %d.", proc.returncode)
        return proc.returncode

    finally:
        release_lock()


def main() -> int:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="Lightweight 15-minute Google Drive Parquet shift watcher."
    )
    parser.add_argument(
        "--remote",
        default=DEFAULT_REMOTE_PATH,
        help=f"Google Drive rclone remote path (default: {DEFAULT_REMOTE_PATH})",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose DEBUG logging.",
    )

    args = parser.parse_args()
    configure_logging(verbose=args.verbose)

    return run_watcher(remote_path=args.remote)


if __name__ == "__main__":
    sys.exit(main())
