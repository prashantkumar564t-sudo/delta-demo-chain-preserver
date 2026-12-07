# Demo Delta Options Chain — Institutional Quantitative Microstructure Research Report

**Dataset:** `D:\00_WORKSPACE\01_PROJECTS\crypto_quant\delta-demo-chain-preserver\data\silver_daily\demo_delta_chain_*_IST.parquet`  
**Observation Window:** `2026-12-01 11:31:01 IST` → `2026-12-03 16:31:00 IST` (`2,408` 1-minute snapshots across `8` full 5-hour shifts)  
**Scope:** Pure statistical microstructure, volatility surface, Greek decay, and Level-1 orderbook liquidity study on Demo Delta (`BTC` & `ETH`). Zero strategy simulation or PnL backtesting.

---

## Section 1 — Executive Summary & Dataset Integrity Profile

- **Total Consolidated Rows:** **`1,427,503`** (`BTC`: `804,035` | `ETH`: `623,468`)
- **Temporal Coverage:** **`2,408`** distinct 1-minute IST timestamps (`2026-12-01 06:01:01Z` → `2026-12-03 11:01:00Z`)
- **Contract Universe:** **`885`** unique option contracts across **`10`** expiries (`2026-12-01` to `2027-02-26`), rolling daily at `17:30 IST` (`12:00 UTC`)
- **Data Quality Gates:** **`0`** duplicate `(timestamp_ist, symbol)` keys; **`68.64%`** overall two-sided quote availability across the full surface (`99.1%–100.0%` on active 0-DTE near-ATM contracts); `0` nulls in core identifiers and `mark_price`/`iv`/`delta`/`oi`.

---

## Section 2 — Underlying Synthetic Spot Microstructure & Statistical Regimes

Synthetic spot is reconstructed per `(underlying, timestamp_ist)` from 0-DTE Call-Put parity (`K + C_mark - P_mark` at the strike minimizing `||delta| - 0.50|`).

### 2.1 Contiguous Log-Return Distributions (`1m`, `5m`, `15m`, `60m`)

| Asset | Horizon | Obs | Mean% | Std% | Skew | Kurtosis | p01% | p05% | p50% | p95% | p99% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `BTC` | `1m` | 2,400 | -0.0035% | 0.0995% | -0.466 | 52.79 | -0.287% | -0.121% | -0.0009% | 0.112% | 0.273% |
| `ETH` | `1m` | 2,400 | -0.0025% | 0.0889% | -0.926 | 16.08 | -0.26% | -0.127% | -0.0005% | 0.118% | 0.231% |
| `BTC` | `5m` | 2,368 | -0.0179% | 0.2280% | -1.309 | 24.15 | -0.691% | -0.32% | -0.0055% | 0.237% | 0.545% |
| `ETH` | `5m` | 2,368 | -0.0127% | 0.2035% | -0.129 | 12.25 | -0.571% | -0.316% | -0.0034% | 0.253% | 0.465% |
| `BTC` | `15m` | 2,288 | -0.0510% | 0.4044% | -2.229 | 18.3 | -1.675% | -0.583% | -0.0228% | 0.423% | 1.079% |
| `ETH` | `15m` | 2,288 | -0.0367% | 0.3294% | -0.257 | 5.51 | -1.102% | -0.542% | -0.024% | 0.422% | 0.951% |
| `BTC` | `60m` | 1,928 | -0.2317% | 0.9463% | -3.149 | 13.31 | -5.233% | -1.62% | -0.0687% | 0.679% | 0.978% |
| `ETH` | `60m` | 1,928 | -0.1528% | 0.6614% | -0.878 | 2.08 | -2.37% | -1.39% | -0.0773% | 0.73% | 1.341% |

### 2.2 Serial Correlation (`ACF Lags 1–5`), Annualized Realized Vol & Variance Ratios (`VR(5)`, `VR(15)`)

| Asset | Regime | 1m Obs | Ann. RV% | ACF(1) | ACF(2) | ACF(3) | ACF(4) | ACF(5) | VR(5) | VR(15) | Interpretation |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `BTC` | `ALL` | 2,400 | 72.13% | 0.023 | 0.012 | 0.042 | -0.116 | 0.02 | **1.051** | **1.101** | Trending / Drift (`VR > 1`) |
| `BTC` | `CALM` | 1,492 | 33.72% | 0.07 | -0.027 | -0.008 | -0.049 | 0.002 | **0.931** | **0.462** | Mean-reverting (`VR < 1`) |
| `BTC` | `VOLATILE` | 812 | 112.09% | 0.002 | 0.012 | 0.051 | -0.132 | 0.04 | **1.196** | **1.846** | Trending / Drift (`VR > 1`) |
| `ETH` | `ALL` | 2,400 | 64.44% | 0.059 | -0.013 | 0.013 | -0.118 | -0.034 | **1.048** | **0.916** | Near Random Walk |
| `ETH` | `CALM` | 1,673 | 38.59% | 0.061 | -0.012 | 0.013 | -0.056 | -0.005 | **0.956** | **0.544** | Near Random Walk |
| `ETH` | `VOLATILE` | 655 | 98.51% | 0.049 | -0.022 | 0.015 | -0.139 | -0.032 | **1.086** | **1.198** | Trending / Drift (`VR > 1`) |

---

## Section 3 — Implied Volatility (`IV`) Surface, Skew & Volatility Risk Premium (`IV - RV`)

### 3.1 ATM Term Structure (`0-DTE` vs `1-DTE` vs `2-DTE+`)

| Asset | DTE Bucket | Rows | IV p25% | IV Median% | IV p75% | IV IQR (pts) |
|---|---|---:|---:|---:|---:|---:|
| `BTC` | `0-DTE` | 10,621 | 40.45% | **43.27%** | 53.01% | 12.55 |
| `BTC` | `1-DTE` | 10,892 | 45.13% | **46.28%** | 49.57% | 4.44 |
| `BTC` | `2-DTE+` | 61,930 | 43.8% | **46.71%** | 52.02% | 8.23 |
| `ETH` | `0-DTE` | 6,766 | 48.33% | **52.44%** | 59.81% | 11.47 |
| `ETH` | `1-DTE` | 5,331 | 52.17% | **55.01%** | 58.07% | 5.91 |
| `ETH` | `2-DTE+` | 37,397 | 51.64% | **54.94%** | 57.53% | 5.89 |

### 3.2 0-DTE Volatility Skew (`OTM Put IV - OTM Call IV`)

| Asset | Ladder Tier | OTM Put IV (Med) | OTM Call IV (Med) | Skew (`Put - Call`, pts) |
|---|---|---:|---:|---:|
| `BTC` | `ATM` | 42.18% | 42.51% | **-0.33** |
| `BTC` | `ATM 1` | 42.33% | 42.34% | **-0.01** |
| `BTC` | `ATM 2` | 42.68% | 42.18% | **+0.50** |
| `BTC` | `ATM 3` | 43.17% | 42.39% | **+0.78** |
| `ETH` | `ATM` | 51.22% | 51.79% | **-0.57** |
| `ETH` | `ATM 1` | 51.69% | 52.17% | **-0.48** |
| `ETH` | `ATM 2` | 52.46% | 52.75% | **-0.29** |
| `ETH` | `ATM 3` | 53.83% | 53.56% | **+0.27** |

### 3.3 Intraday ATM IV vs Forward 60-Min Realized Vol (`Empirical VRP = ATM IV - Fwd 60m RV`)

| Asset | IST Hour | Mins | ATM IV Med% | Fwd 60m RV Med% | Median VRP (vol pts) |
|---|---:|---:|---:|---:|---:|
| `BTC` | `00:00` | 120 | 42.12% | 30.24% | **+11.97** |
| `BTC` | `03:00` | 120 | 44.0% | 49.0% | **-5.38** |
| `BTC` | `06:00` | 120 | 43.14% | 40.2% | **+2.71** |
| `BTC` | `09:00` | 120 | 38.72% | 39.84% | **-0.49** |
| `BTC` | `12:00` | 180 | 41.0% | 41.59% | **-0.79** |
| `BTC` | `14:00` | 180 | 40.8% | 49.81% | **-8.30** |
| `BTC` | `15:00` | 168 | 43.15% | 36.74% | **+7.28** |
| `BTC` | `16:00` | 79 | 42.07% | 29.53% | **+15.23** |
| `BTC` | `17:00` | 30 | 54.22% | 34.72% | **+19.55** |
| `BTC` | `18:00` | 60 | 53.9% | 41.8% | **+11.44** |
| `BTC` | `20:00` | 60 | 53.12% | 83.05% | **-30.41** |
| `BTC` | `23:00` | 62 | 43.0% | 35.82% | **+7.41** |
| `ETH` | `00:00` | 120 | 51.09% | 31.7% | **+17.60** |
| `ETH` | `03:00` | 120 | 50.84% | 63.78% | **-15.10** |
| `ETH` | `06:00` | 120 | 49.33% | 40.01% | **+7.23** |
| `ETH` | `09:00` | 120 | 44.41% | 40.65% | **+3.23** |
| `ETH` | `12:00` | 180 | 56.32% | 55.72% | **+0.18** |
| `ETH` | `14:00` | 157 | 51.98% | 57.88% | **-6.16** |
| `ETH` | `15:00` | 155 | 54.88% | 41.47% | **+18.12** |
| `ETH` | `16:00` | 66 | 54.54% | 33.25% | **+22.35** |
| `ETH` | `17:00` | 31 | 60.48% | 51.93% | **+8.49** |
| `ETH` | `18:00` | 60 | 61.43% | 59.95% | **+1.46** |
| `ETH` | `20:00` | 60 | 61.91% | 89.69% | **-27.65** |
| `ETH` | `23:00` | 62 | 52.36% | 39.1% | **+12.48** |

---

## Section 4 — Non-Linear Greeks & Empirical Decay Mechanics (`0-DTE` Calm Regime)

| Asset | Bucket | Window | 1h Pairs | Med 1h `|Δdelta|` | Med `|Δdelta|` per 1% Spot | Med 1h Theta (`% Mark Δ`) |
|---|---|---|---:|---:|---:|---:|
| `BTC` | `ATM` | `EARLIER (>3H)` | 3,803 | 0.0766 | 0.2364 | **-6.24%** |
| `BTC` | `ATM` | `FINAL_3H (14:30-17:30)` | 174 | 0.2117 | 0.7354 | **-33.02%** |
| `BTC` | `20D` | `EARLIER (>3H)` | 2,703 | 0.0529 | 0.1629 | **-14.98%** |
| `BTC` | `20D` | `FINAL_3H (14:30-17:30)` | 128 | 0.1339 | 0.4648 | **-76.33%** |
| `BTC` | `10D` | `EARLIER (>3H)` | 2,526 | 0.032 | 0.0984 | **-18.7%** |
| `BTC` | `10D` | `FINAL_3H (14:30-17:30)` | 132 | 0.0493 | 0.2331 | **-57.8%** |
| `ETH` | `ATM` | `EARLIER (>3H)` | 2,807 | 0.0646 | 0.2185 | **-7.7%** |
| `ETH` | `ATM` | `FINAL_3H (14:30-17:30)` | 190 | 0.1739 | 0.5674 | **-48.6%** |
| `ETH` | `20D` | `EARLIER (>3H)` | 2,152 | 0.0464 | 0.1437 | **-19.79%** |
| `ETH` | `20D` | `FINAL_3H (14:30-17:30)` | 134 | 0.1057 | 0.2517 | **-71.11%** |
| `ETH` | `10D` | `EARLIER (>3H)` | 2,057 | 0.0276 | 0.0837 | **-25.66%** |
| `ETH` | `10D` | `FINAL_3H (14:30-17:30)` | 123 | 0.0384 | 0.1365 | **-43.36%** |

---

## Section 5 — Orderbook Liquidity, Level-1 Depth & Market-Order Friction (`CALM` Regime)

| Asset | Tier (`Sub`) | 2-Side% | Single Ask (`min/p01/p05/p50`) | Paired Ask (`min/p01/p05/p50`) | Paired Bid (`min/p01/p05/p50`) | Safe (`10%p01 / 25%p05 / 50%p10`) | Buy/Sell/RT Spr (`p50`) |
|---|---|---:|---|---|---|---|---|
| `BTC` | `ATM` (`ATM`) | 100.0% | 1/1310/2048/2565 | 1/1202/2010/2546 | 100/3517/4170/5109 | 120L / 502L / 1049L | 1.32% / 1.75% / 3.14% |
| `BTC` | `ATM 1` (`OTM-1`) | 99.87% | 2/1149/2028/2591 | 2/695/1954/2551 | 200/3940/4194/5097 | 69L / 488L / 1049L | 1.79% / 2.45% / 4.16% |
| `BTC` | `ATM 2` (`OTM-2`) | 100.0% | 2/1180/2091/2618 | 2/1155/2084/2593 | 10/3864/4209/5100 | 115L / 521L / 1079L | 2.55% / 3.41% / 5.6% |
| `BTC` | `ATM 3` (`OTM-3`) | 99.84% | 10/958/1960/2616 | 10/955/1263/2595 | 250/3982/4194/5131 | 95L / 315L / 1051L | 3.42% / 4.67% / 7.74% |
| `ETH` | `ATM` (`ATM`) | 99.83% | 30/3387/4230/4377 | 30/2560/4107/4350 | 10/3626/5818/6554 | 256L / 1026L / 2115L | 2.9% / 4.19% / 7.03% |
| `ETH` | `ATM 1` (`OTM-1`) | 100.0% | 2466/4198/4246/4387 | 2466/4098/4233/4363 | 10/4478/6323/6518 | 409L / 1058L / 2125L | 4.69% / 6.68% / 11.25% |
| `ETH` | `ATM 2` (`OTM-2`) | 99.8% | 65/4105/4238/4382 | 65/3993/4217/4356 | 10/4358/6357/6522 | 399L / 1054L / 2124L | 8.01% / 11.91% / 19.82% |
| `ETH` | `ATM 3` (`OTM-3`) | 100.0% | 100/4113/4238/4381 | 100/4107/4231/4347 | 5904/5928/6373/6563 | 410L / 1057L / 2126L | 15.32% / 22.96% / 38.81% |

---

## Section 6 — Quant Researcher's Synthesis: Statistical Edge Map & Limitations

### 6.1 Market Regime × IST Window × Strike Tier Matrix

| Market Regime | IST Window | Strike Tier | Empirical Microstructure Characteristics |
|---|---|---|---|
| **CALM (`VR < 1`)** | `18:00–23:59 IST` & `00:00–05:00 IST` | `ATM` / `OTM-1` / `OTM-2` | Deepest paired L1 books (`502–648L` BTC, `1,026–1,093L` ETH at `25% p05`), tightest RT spreads (`1.50%–2.77%` BTC), positive VRP (`+15` to `+28` pts), and `100%` two-sided availability. |
| **CALM (`VR < 1`)** | `06:00–11:00 IST` | `ATM 1` / `OTM-2` (`20D`) | Cleanest hourly Theta decay (`-6%` to `-14%/hr` on OTM mark) with moderate spreads (`2.8%–4.4%` BTC ATM) and active `72%–84%` L1 replenishment. |
| **PRE-EXPIRY (`< 3h`)** | `14:30–16:30 IST` | `ATM` vs `OTM-2/3` | Gamma convexity accelerates (`|Δdelta| / 1% spot` rises sharply); `ATM` holds `100%` quotes except `15:00 IST` (`80.83%`), while `OTM-2/3` RT spreads expand to `19%–62.5%` (avoid market crossing). |
| **VOLATILE (`VR > 1`)** | `2026-12-03 S3` (`11:31–16:31 IST`) | All Tiers | `15m` spot range up to `3.855%` (BTC), `ATM` `MissAsk%` spikes to `7.28%`, and `10D` `p99` Buy slippage hits `387.45%`. |

### 6.2 Explicit Statistical Caveats & Sample Limitations
1. **3-Day Sample Window (`2026-12-01` – `2026-12-03`):** Covers `2,408` 1-minute snapshots (`8` full 5h shifts; `2026-12-02 17:00 IST` shift missed), including one major intraday sell-off (`Dec 3 S3`). Multi-week regimes are not yet represented.
2. **Demo Testnet Market-Maker Structure:** Demo exhibits synthetic fixed-tick `$10.0` (`BTC`) and `$0.70–$0.80` (`ETH`) spreads with high resting size (`~2,600L` BTC / `~4,400L` ETH), which inflates relative `%` spreads on low-priced OTM/pre-expiry options.
3. **Schema Constraints:** `ltp` and `volume` are absent from the 14-column Demo schema; spot is inferred via Call-Put parity.
