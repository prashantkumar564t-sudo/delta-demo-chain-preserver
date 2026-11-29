# SPEC.md — Delta Demo Chain Preserver Specification

## 1. Objective & Scope
`delta-demo-chain-preserver` is a zero-authentication, 24x7 options chain snapshot collector for **Delta Exchange India Testnet (Demo)**. It polls BTC and ETH options tickers across 4 daily 300-minute shifts on GitHub Actions, writes Snappy-compressed Parquet datasets, validates them with DuckDB, and uploads them (`gzip` + `base64`) via Google Apps Script Web App into the `demo_option_chain` Google Drive folder.

---

## 2. Target Endpoint & Data Schema

### 2.1 Market Data Endpoint
- **Method & URL:** `GET https://cdn-ind.testnet.deltaex.org/v2/tickers`
- **Authentication:** None (public unauthenticated GET; zero API keys required).
- **Contract Filter:**
  - `contract_type` in `{"call_options", "put_options"}`
  - `underlying_asset_symbol` (or underlying prefix) in `{"BTC", "ETH"}`

### 2.2 Locked 14-Column Parquet Schema
Every polled snapshot row must conform to the following exact column order and DuckDB/PyArrow types:

| # | Column | Type | Source / Transformation | Nullable |
|---|---|---|---|---|
| 1 | `timestamp_ist` | `VARCHAR` | Dynamic poll timestamp in `Asia/Kolkata` (`+05:30` ISO-8601) | No |
| 2 | `symbol` | `VARCHAR` | `ticker["symbol"]` (e.g., `C-BTC-95000-291126`) | No |
| 3 | `underlying` | `VARCHAR` | `"BTC"` or `"ETH"` | No |
| 4 | `option_type` | `VARCHAR` | `"call_options"` or `"put_options"` (`contract_type`) | No |
| 5 | `strike_price` | `DOUBLE` | `float(ticker["strike_price"])` | No |
| 6 | `expiry` | `VARCHAR` | Settlement/expiry timestamp or date string from ticker | Yes |
| 7 | `mark_price` | `DOUBLE` | `float(ticker["mark_price"])` | Yes |
| 8 | `best_bid` | `DOUBLE` | `float(quotes["best_bid"])` | Yes |
| 9 | `best_ask` | `DOUBLE` | `float(quotes["best_ask"])` | Yes |
| 10 | `bid_size` | `DOUBLE` | `float(quotes["bid_size"])` | Yes |
| 11 | `ask_size` | `DOUBLE` | `float(quotes["ask_size"])` | Yes |
| 12 | `delta` | `DOUBLE` | `float(greeks["delta"])` | Yes |
| 13 | `iv` | `DOUBLE` | `float(greeks["mark_iv"] or ticker["mark_iv"] or quotes["bid_iv"])` | Yes |
| 14 | `oi` | `DOUBLE` | `float(ticker["oi"] or ticker["open_interest"])` | Yes |

---

## 3. 4-Shift Execution Schedule (Apps Script Dispatch-Only)
To eliminate GitHub Actions `schedule: cron` delays while staying within the 360-minute job limit, `.github/workflows/demo_chain_dispatch.yml` uses **only `workflow_dispatch`** (`timeout-minutes: 345`, `concurrency.group: demo-chain-collector`, `cancel-in-progress: false`).

Collection is triggered by `apps_script/trigger_shifts.gs` across **4 shifts × `300 minutes` (5 hours)** in `Asia/Kolkata`:

| Shift | Target Start (IST) | Apps Script Handler | Duration |
|---|---|---|---|
| Shift 1 (Morning) | `05:30 IST` | `triggerShift0530Ist` | `300 minutes` |
| Shift 2 (Midday) | `11:30 IST` | `triggerShift1130Ist` | `300 minutes` |
| Shift 3 (Evening) | `17:00 IST` | `triggerShift1700Ist` | `300 minutes` |
| Shift 4 (Night) | `23:30 IST` | `triggerShift2330Ist` | `300 minutes` |

- **Manual Trigger:** `workflow_dispatch` with optional `duration_minutes` input (default `'300'`; use `'2'` for smoke tests) and `shift_label` (default `'manual'`).
- **Flush Guarantee:** `try...finally` block guarantees local Snappy Parquet write + DuckDB check + upload even on early stop or exception.

---

## 4. Storage & Cloud Sync Architecture

### 4.1 Local Artifact Naming
- **Directory:** `data/` (gitignored except `data/.gitkeep`)
- **Filename:** `demo_btc_eth_chain_YYYYMMDD_HHMM_IST.parquet` (timestamped at shift start in `Asia/Kolkata`)
- **Compression:** `snappy`

### 4.2 Google Apps Script Web App Upload Contract
*(Contract aligned with `crypto_quant` Apps Script `doPost` bridge; note that `delta-data-preserver` used direct Drive API v3 OAuth `multipart/related` instead of Apps Script.)*

- **Endpoint Env Var:** `APPS_SCRIPT_URL` (HTTPS POST, follows 302 redirect from `script.google.com`)
- **Optional Auth / Routing Env Vars:**
  - `APPS_SCRIPT_AUTH_TOKEN` (sent via `X-Auth-Token` header and `auth_token` field if configured)
  - `DEMO_CHAIN_FOLDER_ID` (optional explicit Drive folder ID for `demo_option_chain`)
- **Payload Encoding:** Read `.parquet` bytes -> `gzip.compress(..., compresslevel=9)` -> `base64.b64encode(...).decode("ascii")`.
- **JSON Request Body:**
```json
{
  "auth_token": "<optional APPS_SCRIPT_AUTH_TOKEN>",
  "folderId": "<optional DEMO_CHAIN_FOLDER_ID>",
  "subfolder": "demo_option_chain",
  "filename": "demo_btc_eth_chain_YYYYMMDD_HHMM_IST.parquet.gz",
  "encoding": "gzip+base64",
  "data_b64": "<ascii-base64-gzip-bytes>",
  "timestamp_ist": "YYYY-MM-DD HH:MM:SS IST",
  "summary": {
    "rows": 12345,
    "validation_status": "PASS"
  }
}
```
- **Target Drive Folder:** `demo_option_chain`

---

## 5. Acceptance & Verification Gates
1. **DuckDB Integrity Check:** `SELECT COUNT(*) FROM read_parquet('<file>')` > 0; all 14 columns present; 0 nulls in `timestamp_ist`, `symbol`, `underlying`, `option_type`, `strike_price`.
2. **Code Quality:** `uv run ruff check` and `uv run ruff format --check` pass with 0 issues.
3. **Unit & Contract Tests:** `uv run pytest` passes with mocked Demo API responses, `try...finally` flush verification, DuckDB schema assertions, and `gzip` + `base64` upload payload verification.
