# PROGRESS.md — `delta-demo-chain-preserver` Session Log

## 2026-11-29 — Step 0: Zero-Code-First Directory Initialization
- **Status:** Complete
- **Summary:**
  - Initialized clean project skeleton under `D:\00_WORKSPACE\01_PROJECTS\crypto_quant\delta-demo-chain-preserver`.
  - Created `.github/workflows/`, `src/`, `tests/`, `data/`, `.gitignore`, and blueprint placeholders.

## 2026-11-29 — Step 1: Read-Only Contract Check & 4-File Blueprint Lock
- **Status:** Complete (Awaiting User Review before Step 2)
- **Summary:**
  - Performed read-only contract inspection on `prashantkumar564t-sudo/delta-data-preserver` (verified OAuth Drive API v3 pattern) and `crypto_quant_delta-unified-collector` (verified Google Apps Script `doPost` `gzip` + `base64` JSON upload contract and `APPS_SCRIPT_URL` convention).
  - Populated and locked the 4 root blueprint files:
    - `GEMINI.md` — `uv`, `ruff`, `pytest`, `duckdb` validation, unauthenticated Demo GETs only, `try...finally` flush safety, no hardcoded secrets, and `PROGRESS.md` hygiene.
    - `SPEC.md` — `GET https://cdn-ind.testnet.deltaex.org/v2/tickers`, `BTC`/`ETH` `call_options` & `put_options` filter, 14-column schema, 4 shifts × `300 minutes` (`05:30`, `11:30`, `17:00`, `23:30 IST`), `demo_btc_eth_chain_YYYYMMDD_HHMM_IST.parquet` (Snappy), and `gzip` + `base64` Apps Script upload to `demo_option_chain`.
    - `RUNBOOK.md` — `uv` setup, local `--dry-run`, DuckDB verification, `ruff`/`pytest`/`rg` commands, GitHub Secrets setup, and troubleshooting.
    - `PROGRESS.md` — Updated with Step 0 and Step 1 completion.
- **Next Step:** Step 2 — User review of `SPEC.md` locked schema and upload contract, followed by `uv` project initialization, `src/` implementation, `tests/`, and `.github/workflows/` setup.

## 2026-11-29 — Step 2 & Step 3: `uv` Project, Core `src/`, Unit Tests & Live 2-Min Dry-Run
- **Status:** Complete (Awaiting Review before Step 4: `.github/workflows/` + `git push`)
- **Summary:**
  - Initialized `pyproject.toml` via `uv` (`>=3.11`) with `requests`, `pyarrow`, `duckdb`, `tzdata`, and dev tools `pytest`, `ruff`.
  - Implemented `.env.example`, `src/config.py`, `src/collector.py` (wall-clock 1-min aligned loop, unauthenticated `GET /v2/tickers`, BTC/ETH `call_options` & `put_options` filter, 14-column Snappy Parquet, `try...finally` flush + DuckDB validation), and `src/uploader.py` (`gzip` level 9 + ASCII `base64` `Code.gs` JSON POST with `--dry-run` skip).
  - Created `tests/test_collector_and_uploader.py` (5 unit & contract tests).
- **Verified Checks:**
  - `uv run ruff check --fix .` & `uv run ruff format --check .` -> **0 errors**.
  - `uv run pytest -v` -> **5 passed in 0.67s**.
  - Live 2-min dry-run (`uv run python -m src.collector --duration-minutes 2 --dry-run`):
    - Output: `data/demo_btc_eth_chain_20261129_1156_IST.parquet` (`75.13 KB`)
    - DuckDB summary: `1884` total rows, `3` distinct timestamps (`11:56:04`, `11:57:00`, `11:58:00 IST`), `1080` BTC rows, `804` ETH rows, `90.11 KB` b64 payload (upload skipped in dry-run).
  - Step 3 Read-Only DuckDB & Live API Audit:
    - **100% Expiry Coverage:** `18/18` `(underlying, expiry)` pairs (`9` BTC + `9` ETH, `2026-11-29` 0-DTE to `2027-02-26`) matched live `GET /v2/tickers` with `0` missing expiries.
    - **Null Integrity:** `0` nulls across all 10 core columns (`timestamp_ist`, `symbol`, `underlying`, `option_type`, `strike_price`, `expiry`, `mark_price`, `delta`, `iv`, `oi`); `best_bid`/`bid_size` (`450` nulls) and `best_ask`/`ask_size` (`447` nulls) occur only where quotes are empty on far-dated/illiquid strikes.
    - **Liquidity:** `2026-11-29` through `2026-12-25` show active two-sided books (`132/150` to `126/126` on BTC; `90/108` to `120/120` on ETH), while `2027-01-29` and `2027-02-26` have `0` two-sided books on Demo.
- **Next Step:** Step 4 — Create `.github/workflows/demo_chain_preserver.yml` (4 shifts × `300 minutes`), run secret scan (`rg`), and push to GitHub.

## 2026-11-29 — Step 4: Dispatch-Only Workflow & Google Apps Script Shift Dispatcher
- **Status:** Complete (Ready for `git push` & GitHub Secrets provisioning)
- **Summary:**
  - Created `.github/workflows/demo_chain_dispatch.yml` using **dispatch-only** `workflow_dispatch` (`duration_minutes` default `'300'`, `shift_label` default `'manual'`, `timeout-minutes: 345`, `concurrency.group: demo-chain-collector`, `cancel-in-progress: false`) with zero `schedule: cron` blocks.
  - Created `apps_script/trigger_shifts.gs` (`triggerGitHubShift()`, `testTwoMinuteSmokeRun()`, and `setupFourIstTriggers()`) reading `GITHUB_TOKEN`, `GITHUB_OWNER`, and `GITHUB_REPO` from `PropertiesService.getScriptProperties()` and registering 4 daily `Asia/Kolkata` triggers (`05:30`, `11:30`, `17:00`, `23:30 IST`).
  - Updated `SPEC.md` and `RUNBOOK.md` with dispatch-only architecture and step-by-step Apps Script setup.
- **Next Step:** Step 5 — User review, `git init` / `git commit` / `git push` to public GitHub repo, `gh secret set` provisioning, and `setupFourIstTriggers()` activation.

## 2026-11-29 — Step 5: Security Audit, Public GitHub Repo Push & Secrets Provisioning
- **Status:** Complete
- **Summary:**
  - Verified `.gitignore` blocks `.env`, `*.parquet`, `*.parquet.gz`, `.venv/`, `__pycache__/`, and key/credential files.
  - Initialized `git` on `main`, verified `git status --short` and `rg` secret scan (0 secrets or `.parquet` files staged).
  - Created **PUBLIC** GitHub repository `prashantkumar564t-sudo/delta-demo-chain-preserver` and pushed `main`.
  - Provisioned `APPS_SCRIPT_URL` and `APPS_SCRIPT_AUTH_TOKEN` via `gh secret set` stdin pipe (zero secret values printed).
- **Next Step:** Paste `apps_script/trigger_shifts.gs` into `script.google.com`, set Script Properties (`GITHUB_TOKEN`, `GITHUB_OWNER`, `GITHUB_REPO`), run `testTwoMinuteSmokeRun()`, verify `.parquet.gz` in Google Drive, and run `setupFourIstTriggers()`.

## 2026-11-29 — Step 6: `clasp` Deployment & End-to-End GitHub → Drive Smoke Verification
- **Status:** Complete (Pipeline Verified End-to-End; 1-time browser OAuth + `setupFourIstTriggers()` pending)
- **Summary:**
  - Configured `apps_script/appsscript.json` (`timeZone: "Asia/Kolkata"`, `exceptionLogging: "STACKDRIVER"`, `runtimeVersion: "V8"`) and added `.clasprc.json` to `.gitignore`.
  - Created & pushed standalone Apps Script project `Delta Demo Chain 4-Shift Dispatcher` via `clasp create` + `clasp push --force` (`scriptId: 1QrrKy13Z2pVdN38f0mF4xccfbxyqnrYEJ-tWizt5VEO6y8Afw_ZXEVbf`).
  - Triggered live 2-minute GitHub Actions smoke test (`run 46238601526` on `prashantkumar564t-sudo/delta-demo-chain-preserver`):
    - Status: **`completed / success`** in `1m56s` (`ruff` + `pytest` + 3 polls = `1884` rows: `1080` BTC + `804` ETH, DuckDB `PASS`, uploaded `88.88 KB` b64 -> `HTTP 200`).
    - Verified via `rclone` that `demo_option_chain/demo_btc_eth_chain_20261129_1304_IST.parquet` landed in `gdrive:00_MASTER_WORKSPACE/demo_option_chain/`.
- **Next Step:** Open the Apps Script URL, set Script Properties (`GITHUB_TOKEN`, `GITHUB_OWNER`, `GITHUB_REPO`), grant one-time OAuth consent, and run `setupFourIstTriggers()` once.

## 2026-11-29 — Step 7: Production Go-Live Verified (Apps Script → GitHub Actions → Google Drive)
- **Status:** LIVE IN PRODUCTION
- **Summary:**
  - Confirmed live Apps Script `HTTP 204` `workflow_dispatch` trigger at `13:48:51 IST` (`08:18:51 UTC`).
  - Verified GitHub Actions Run `46241998891` (`Demo Chain Dispatch Collector`) -> **`completed / success`** in `2m19s`.
  - Verified via `rclone lsl gdrive:00_MASTER_WORKSPACE/demo_option_chain` that both files are present in Google Drive:
    - `demo_btc_eth_chain_20261129_1349_IST.parquet` (`79,834` bytes, `2026-11-29 13:51:03`)
    - `demo_btc_eth_chain_20261129_1304_IST.parquet` (`75,790` bytes, `2026-11-29 13:06:03`)
- **Next Step:** 24x7 automated 4-shift collection (`05:30`, `11:30`, `17:00`, `23:30 IST` × `300 minutes`) is live; monitor `demo_option_chain` in Google Drive.

## 2026-11-29 — Step 8: Automated 15-Minute Google Drive Watcher & Audit Engine
- **Status:** Complete & Verified Live
- **Summary:**
  - Implemented [check_drive_shifts.py](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/scripts/check_drive_shifts.py):
    - Lists `.parquet` files in `gdrive:00_MASTER_WORKSPACE/demo_option_chain` via `rclone lsjson` with timeout handling.
    - Tracks state in `logs/drive_monitor_state.json` to prevent redundant downloads or analysis.
    - Downloads unseen files one-by-one to local temp (`%TEMP%\delta_chain_monitor_tmp`), executes in-memory DuckDB audit (schema, rows, distinct minutes, IST time range, BTC/ETH underlyings, 9 expiries, and 10 critical non-null columns).
    - Appends records to human-readable `logs/drive_monitor.log` and machine-readable `logs/drive_monitor.jsonl`.
    - **Immediately deletes local temporary `.parquet` files** in `try...finally` after audit, keeping Google Drive remote files 100% untouched.
  - Implemented [watch_drive_15m.py](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/scripts/watch_drive_15m.py):
    - Ultra-lightweight watcher with cooperative file locking (`logs/watch_drive.lock` with 15-minute stale guard).
    - Queries remote Drive filenames: if 0 new files are pending, exits cleanly with code `0` in `< 4s` without downloading or running heavy DuckDB analysis.
    - If new shift files are found, automatically invokes `check_drive_shifts.py`.
  - Registered Windows Scheduled Task **`DeltaDemoChainMonitor_15m`**:
    - Runs every `15` minutes (`PT15M`) silently in background via `.venv\Scripts\pythonw.exe`.
    - Verified live test via `Start-ScheduledTask`: `State: Ready`, `LastTaskResult: 0`, Next run scheduled.
  - **Audit Verification of Initial Dumps:**
    - `demo_btc_eth_chain_20261129_1304_IST.parquet` (`75,790` bytes): 1,884 rows, 3 minutes, 9 expiries, 0 critical nulls -> `PASS`.
    - `demo_btc_eth_chain_20261129_1349_IST.parquet` (`79,834` bytes): 1,884 rows, 3 minutes, 9 expiries, 0 critical nulls -> `PASS`.
- **Operational Rule:** `backtest` / `pihux-quant` remains strictly **ON HOLD**.

## 2026-12-03 — Step 9: Forensic RCA & GAS Shift-Dispatcher Hardening
- **Status:** Complete (Local patch verified; pending `clasp push` / Apps Script paste)
- **Summary:**
  - **Today's `17:00 IST` (`11:30 UTC`) Live Check:** Both `delta-demo-chain-preserver` (`47097353519`, `17:05:13 IST`) and `delta-liquidity-monitor` (`47097761426`, `17:07:45 IST`) fired cleanly and are `in_progress`.
  - **RCA — Failed Run `46541610283` (`2026-12-01 00:00:57Z`):** Failed in `17s` at `uv run ruff check .` due to `EXE001` (shebang on non-executable `scripts/check_drive_shifts.py` & `scripts/watch_drive_15m.py`), already resolved in subsequent commits.
  - **RCA — Missed `2026-12-02 17:00 IST` Shift:** `apps_script/trigger_shifts.gs` used a single-shot `UrlFetchApp.fetch` with zero retries on transient `5xx`/`429`/network errors and no tolerant shift-window fallback.
  - **Patch Applied:**
    - `apps_script/trigger_shifts.gs`: Added 3-attempt exponential-backoff HTTP retries (`MAX_DISPATCH_RETRIES = 3`, `2s`/`5s`), structured IST dispatch/error logging, `resolveShiftWindowIst()` + `dispatchCurrentIstShiftIfInWindow()` (`±35m` tolerant window), `GITHUB_PAT`/`GITHUB_TOKEN` + default owner/repo fallback, and `setupFourShiftTriggers()` alias.
    - `.github/workflows/demo_chain_dispatch.yml`: Added `inputs.*` fallback guard matching `delta_1m_4shift_collector.yml`.
- **Verified Checks:**
  - `uv run ruff check .` -> **All checks passed!**
  - `uv run pytest -v` -> **5 passed in 0.68s**.
