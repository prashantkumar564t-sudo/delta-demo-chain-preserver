# RUNBOOK.md — Operational Commands & Workflow Guide

## 1. Environment Setup (`uv`)
```powershell
# 1. Initialize / sync virtual environment and dependencies (Python 3.12+)
uv sync

# 2. Create local .env from template (never commit .env)
Copy-Item .env.example .env
```

Required / optional environment variables in `.env`:
- `APPS_SCRIPT_URL` — Google Apps Script Web App deployment URL (required for cloud upload)
- `APPS_SCRIPT_AUTH_TOKEN` — Shared token if enabled on Apps Script `doPost` (optional)
- `DEMO_CHAIN_FOLDER_ID` — Target Google Drive `demo_option_chain` folder ID (optional if routed by `subfolder`)
- `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` — Optional run telemetry alerts

---

## 2. Local Dry-Run & Collector Execution
```powershell
# Short 1-minute local dry-run (writes Snappy Parquet to data/, skips Drive upload)
uv run python -m src.main --duration-minutes 1 --poll-interval-sec 15 --dry-run

# Validate generated Parquet file with DuckDB
uv run python -c "import duckdb; print(duckdb.sql(\"SELECT COUNT(*) AS rows, COUNT(DISTINCT symbol) AS symbols FROM read_parquet('data/demo_btc_eth_chain_*.parquet')\").fetchall())"

# Full run with Apps Script Drive upload
uv run python -m src.main --duration-minutes 5 --poll-interval-sec 30
```

---

## 3. Linting, Formatting, Security & Testing
```powershell
# Lint & auto-fix
uv run ruff check --fix .

# Format check
uv run ruff format --check .

# Run full pytest suite
uv run pytest -v

# Pre-commit secret scan (must return 0 matches)
rg -n "(script\.google\.com/macros/s/|AIza|ghp_|xoxb-|bot[0-9]{8,}:)" .
```

---

## 4. GitHub Public Repo & Secrets Setup
Public repositories get free unlimited GitHub Actions minutes. Configure secrets via `gh` CLI (never paste secrets into YAML or code):

```powershell
# Configure required repository secrets
gh secret set APPS_SCRIPT_URL
gh secret set APPS_SCRIPT_AUTH_TOKEN   # if used by your Apps Script receiver
gh secret set DEMO_CHAIN_FOLDER_ID     # target demo_option_chain folder ID

# Verify stored secret names (values remain masked)
gh secret list

# Trigger a manual 2-minute smoke test on GitHub Actions
gh workflow run demo_chain_dispatch.yml -f duration_minutes=2 -f shift_label=smoke_test
```

---

## 5. Google Apps Script 4-Shift Dispatcher Setup (`trigger_shifts.gs`)
To avoid GitHub Actions `schedule: cron` delays, dispatch shifts via Google Apps Script:

1. Open the deployed Apps Script project directly: [Delta Demo Chain 4-Shift Dispatcher](https://script.google.com/d/1QrrKy13Z2pVdN38f0mF4xccfbxyqnrYEJ-tWizt5VEO6y8Afw_ZXEVbf/edit) (already pushed via `clasp` with `Asia/Kolkata` timezone).
2. Open **Project Settings (gear icon) → Script Properties → Add script property** and set:
   - `GITHUB_TOKEN`: Fine-grained GitHub PAT with **Actions (Read & Write)** permission on `delta-demo-chain-preserver`.
   - `GITHUB_OWNER`: Your GitHub username (e.g., `prashantkumar564t-sudo`).
   - `GITHUB_REPO`: `delta-demo-chain-preserver`.
4. In the editor toolbar, select **`setupFourIstTriggers`** and click **Run** once (authorize time-driven trigger permissions when prompted).
5. Verify under **Triggers (alarm icon)** that 4 daily `Asia/Kolkata` triggers exist at `05:30`, `11:30`, `17:00`, and `23:30 IST`.
6. Optional: Select **`testTwoMinuteSmokeRun`** and click **Run** to trigger a 2-minute end-to-end smoke test on GitHub Actions (verify HTTP `204` in Execution Logs).

---

## 6. Local 15-Minute Google Drive Watcher & Automated Audit
To monitor new shift dumps landing in Google Drive without manual inspection, a background watcher runs on Windows:

### 6.1 Scripts & Log Locations
- **Watcher Entrypoint:** [scripts/watch_drive_15m.py](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/scripts/watch_drive_15m.py)
- **Audit Engine:** [scripts/check_drive_shifts.py](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/scripts/check_drive_shifts.py)
- **State Tracker:** `logs/drive_monitor_state.json`
- **Audit Logs:** `logs/drive_monitor.log` & `logs/drive_monitor.jsonl`
- **Watcher Log:** `logs/drive_watcher.log`

### 6.2 Manual CLI Usage
```powershell
# Fast check (clean exit 0 in < 4s if no new files)
uv run python scripts/watch_drive_15m.py

# Force re-audit of all Google Drive files
uv run python scripts/check_drive_shifts.py --force

# Dry-run audit check
uv run python scripts/check_drive_shifts.py --dry-run
```

### 6.3 Windows Scheduled Task (`DeltaDemoChainMonitor_15m`)
The watcher is registered in Windows Task Scheduler:
```powershell
# Inspect task status and next run time
Get-ScheduledTask -TaskName "DeltaDemoChainMonitor_15m" | Get-ScheduledTaskInfo

# Trigger manual run of scheduled task
Start-ScheduledTask -TaskName "DeltaDemoChainMonitor_15m"
```

---

## 7. Troubleshooting
- **Apps Script 302 / HTML Response:** `script.google.com` redirects POSTs or returns an HTML login page if deployment access is not set to **"Anyone"**. Ensure the Web App is deployed as *Execute as: Me* and *Who has access: Anyone*.
- **Empty Parquet / 0 Rows:** Verify `GET https://cdn-ind.testnet.deltaex.org/v2/tickers` is reachable and returns `call_options` / `put_options` for `BTC` and `ETH`.
- **Shift Interrupted / Timeout:** Check `try...finally` flush logs; partial Parquet files are still written to `data/` and uploaded before job exit.
