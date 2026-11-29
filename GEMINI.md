# GEMINI.md — `delta-demo-chain-preserver` Engineering Rules

## 1. Environment & Tooling Discipline
- **Python & Package Management:** Python 3.12+ managed strictly via `uv` (`uv sync`, `uv add`, `uv run`). Never use global `pip install`.
- **Strict Type Hints:** All functions, methods, and data structures must include full Python type annotations (`from __future__ import annotations` where helpful).
- **Code Quality Gates:** Run `uv run ruff check --fix`, `uv run ruff format`, and `uv run pytest` after every code change until exit code `0`.
- **Schema & Data Validation:** Every generated Parquet file must be validated with `duckdb` (readable Snappy Parquet, non-zero rows, exact 14-column schema, zero nulls on required key columns) before upload.

## 2. API & Collection Boundaries
- **Unauthenticated Public Demo GETs Only:** Poll strictly `GET https://cdn-ind.testnet.deltaex.org/v2/tickers`.
- **Zero Trading / Auth Scope:** Never configure Delta Exchange API keys, never call authenticated/private endpoints, and never place or simulate orders.
- **Filter Discipline:** Persist only `call_options` and `put_options` contracts for `BTC` and `ETH` underlyings.
- **Fault-Tolerant Polling:** Use bounded HTTP timeouts, exponential backoff on transient 429/5xx/network errors, and structured ISO `+05:30` (IST) telemetry logging—never swallow exceptions silently.

## 3. Data & Storage Boundaries
- **Local Output Format:** Write Snappy-compressed `.parquet` files to `data/demo_btc_eth_chain_YYYYMMDD_HHMM_IST.parquet`.
- **Mandatory `try...finally` Flush Safety:** The collector loop must wrap polling in `try...finally` so buffered rows are always flushed to Parquet, validated via DuckDB, and uploaded (unless `--dry-run`) even on `SIGINT`, `SIGTERM`, timeout, or unexpected runtime error.
- **Cloud Sync Transport:** Compress the validated Parquet artifact with `gzip`, encode as ASCII `base64`, and POST JSON to the Google Apps Script Web App (`APPS_SCRIPT_URL`) targeting the `demo_option_chain` Drive folder.
- **Git Boundary:** Never commit `.parquet`, `.csv`, `.db`, `.sqlite`, or `.env` files to Git.

## 4. Security & Secrets Hygiene
- **Zero Hardcoded Secrets:** Never hardcode Apps Script Web App URLs, auth tokens, Drive folder IDs, or Telegram bot tokens in source code, workflows, tests, or documentation.
- **Environment & GitHub Secrets:** Load secrets strictly from `.env` (local) or GitHub Repository Secrets (`APPS_SCRIPT_URL`, `APPS_SCRIPT_AUTH_TOKEN`, `DEMO_CHAIN_FOLDER_ID`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`).
- **Pre-Commit Audit:** Run `rg` secret checks before any commit/push.

## 5. Session Hygiene
- **Mandatory `PROGRESS.md` Updates:** Update `PROGRESS.md` at the end of every working session with completed milestones, verified test/lint/DuckDB outputs, and the next concrete step.
