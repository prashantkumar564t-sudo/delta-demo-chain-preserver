# MASTER DEMO DELTA EDGE SYNTHESIS (Stat Analyses #1–#6 & Microstructure Report)

- **Source Scope:** Strictly read-only synthesis of Demo Delta (`delta-demo-chain-preserver`) reports (`2026-12-01 11:31:01 IST` → `2026-12-03 16:31:00 IST`; `1,427,503` rows, `2,408` 1-minute snapshots, `885` contracts, `10` expiries rolling daily at `17:30 IST` / `12:00 UTC`).
- **Constraint:** Zero Real Delta data, zero strategy/PnL backtesting; pure empirical microstructure & volatility-surface reference.

---

## 1. Unified 6-Pillar Statistical Edge Matrix

| Pillar | Core Metric / Signal | `BTC` Empirical Finding | `ETH` Empirical Finding | Actionable Microstructure Takeaway |
|---|---|---|---|---|
| **Pillar 1: OI Flow, PCR & Max-Pain** ([Stat 01](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/reports/demo_stat_01_oi_maxpain_analysis.md)) | `1m` OI Chg%, `FULL_PCR`, `Max-Pain` vs Spot | `ATM` `1m` OI chg `10.43%–11.89%`; `FULL_PCR <= p10` predicts `-1.4612%` (`+60m`); `FINAL_3H` inside OI walls `12.3%–100.0%`. | `ATM` `1m` OI chg `1.58%–2.42%`; `FULL_PCR <= p10` predicts `-0.6514%` (`+60m`); `FINAL_3H` inside walls `0.0%–100.0%` (Dec 2–3 trended outside). | Extreme low `FULL_PCR` (`<= p10`) marks bearish/sell-off regimes; Max-Pain pinning fails during strong trend days (`Dec 3 FINAL_3H`: `|Spot-MP| = 4.49%` BTC). |
| **Pillar 2: Compression-to-Explosion & IV Lead-Lag** ([Stat 02](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/reports/demo_stat_02_compression_explosion.md)) | `S0/S1/S2` Markov, `TermSpread` & `ΔATM_IV` lead, Hourly Hazard | `S2` sticky (`60.7%–61.9%`); `TermSpread` leads `+15m` range at `-30m` (`+0.365`) & `-15m` (`+0.332`); `15m ΔATM_IV` leads `+0.207` at `-15m`. | `S0` `30-59m` squeeze raises `P(Fwd60 > 0.50%)` to `68.9%`; Calm `ΔATM_IV >= +2.0` lifts `P(Fwd60 > 0.50%)` from `70.2%` to **`94.3%` (`1.34x`)**. | Avoid `18:00–19:00 IST` (`100%` hazard), `09:00 IST` (`97.4%` BTC / `80.5%` ETH), `13:00–14:00 IST`; cleanest Calm windows are `05:00`, `15:00`, `17:00 IST`. |
| **Pillar 3: MFE vs MAE Path Geometry** ([Stat 03](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/reports/demo_stat_03_mfe_mae_geometry.md)) | `MFE_mark/exec` vs `MAE_mark/exec`, First-Passage `(-15%/-25% vs +50%/+75%)` | Calm `ATM` Mark Asym: `2.59x` (`+15m`) → `1.65x` (`+60m`) → `0.97x` (`+120m`); Exec `P(>0)` rises `25.1%` (`+15m`) → `69.9%` (`+60m`) → `86.0%` (`+120m`). | Calm `ATM` Mark Asym: `3.91x` (`+15m`) → `2.31x` (`+60m`) → `1.64x` (`+120m`); Exec `P(>0)` stays `2.1%` (`+15m`) → `43.7%` (`+60m`) → `65.6%` (`+120m`). | Market-order spread blocks `<30m` exits (`ETH` needs `>=120m` for positive median `MFE_exec` `+4.0%`); `ATM 2` `+120m` hits `60.8%` `P(-15% before +50%)` on `ETH` (`47.5%` `BTC`). |
| **Pillar 4: OBI & Quote-Drop Shocks** ([Stat 04](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/reports/demo_stat_04_orderbook_imbalance_shocks.md)) | `OBI p50`, `>=30%` 1m Depth-Drop Recovery, Spread-Wide Lift | `OBI p50` `0.326–0.339` (`2:1` bid-heavy); `ask_size` recovers `1.0m` (`77.6% <=5m`), `bid_size` slower (`p90 13m`); Severe drop lifts `+1m` wide **`3.28x`** (`46.51%`). | `OBI p50` `0.198–0.201` (`1.5:1` bid-heavy); `Volatile ATM 1` `CE_OBI - PE_OBI` `+15m` spot corr `+0.270`; shocks rare (`0%–0.83%`). | On `BTC`, any `>=30%` or `>=50%` 1m depth drop signals immediate `40.5%–46.5%` spread-widening risk (`12:00` & `16:00 IST` peak shock hours). |
| **Pillar 5: BTC vs ETH Cross-Asset Lead-Lag** ([Stat 05](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/reports/demo_stat_05_btc_eth_lead_lag.md)) | `0m` Coupling, Impulse `Beta`, `IV_Spread` Reversion, Spillover | `0m` spot corr `0.856` (`1m`) / `0.886` (`5m`); `ETH -> BTC` `0m` beta `0.969`; `BTC` wide/drop spills into `ETH` wide at **`1.91x–2.21x`** lift. | `BTC -> ETH` `0m` beta `0.890` (`99.5%` same-sign), `+1m..+5m` mild reversal; `IV_Spread >= p90` reverts `63.0%` at `+60m`. | Spot shocks price-in concurrently (`0m`); `BTC` spread widening (`91.42%` `ETH` wide at `+0m`) is a near-deterministic leading/coincident liquidity warning for `ETH`. |
| **Pillar 6: Convexity Kinks & Term Structure** ([Stat 06](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/reports/demo_stat_06_convexity_term_structure.md)) | `IV_Kink`, `Fly_Exec > 0`, `Term_Spread (0-DTE - 1-DTE)` | `Fly_Mark < 0` `1.27%–2.44%`, `Fly_Exec > 0` `30.2%–31.4%` (`ATM/ATM 1`); `|Kink| >= p95` reverts `64.6%–68.1%` (`+15m`); `18:00–20:00 IST` `100%` Backwardation (`+2.59` to `+4.77` vp), crushes `-1.98` vp at `+120m`. | `Fly_Mark < 0` `0.04%–2.75%`, `Fly_Exec > 0` `31.9%–34.6%` (`ATM/ATM 1`); `18:00–20:00 IST` `100%` Backwardation (`+2.95` to `+4.34` vp), crushes `-1.79` vp at `+120m`. | `17:30 IST` roll triggers `100%` `0-DTE` Backwardation (`18:00–20:00 IST`), which crushes ~`1.8–2.0` vol pts over `+120m`; `ATM/ATM 1` butterflies frequently show `Fly_Exec > 0` (`30%–35%`). |

---

## 2. Hour-by-Hour IST Execution & Hazard Map (`00:00–23:00 IST`, Pure Market-Order `ATM`, `ATM 1`, `ATM 2`)

*(Combines `Safe 25% p05` paired lots & median RT spread% from `demo_atm_ladder_hourly_liquidity.csv`, Calm explosion hazard% from `Stat 02`, `+60m` `ATM`/`ATM 1` Mark Asymmetry & `P(MFE_exec > 0)` from `Stat 03`, `>=30%` depth-drop frequency from `Stat 04`, and Backwardation% from `Stat 06`.)*

### 2.1 `BTC` Hourly IST Execution & Hazard Map

| IST Hr | `ATM` SafeL / RT% | `ATM 1` SafeL / RT% | `ATM 2` SafeL / RT% | Calm Haz% | `ATM` Asym (`P(Exec>0)`) | `ATM 1` Asym (`P(Exec>0)`) | Shock% | Backw% | Window Tier |
|---:|---|---|---|---:|---|---|---:|---:|---|
| `00:00` | 606L / 2.3% | 606L / 2.69% | 610L / 2.73% | 70.0% | 7.01x (72.5%) | 8.43x (71.7%) | 0.1% | 0.0% | `SELECTIVE CALM` |
| `01:00` | 633L / 2.48% | 633L / 2.66% | 635L / 2.71% | 41.7% | 0.62x (48.3%) | 0.64x (37.5%) | 0.1% | 0.0% | `MIXED / CAUTION` |
| `02:00` | 635L / 2.45% | 635L / 2.78% | 637L / 2.77% | 82.4% | 0.16x (44.2%) | 0.15x (35.8%) | 0.0% | 0.0% | `HIGH HAZARD` |
| `03:00` | 639L / 2.59% | 642L / 2.91% | 636L / 3.5% | 68.2% | 0.36x (50.8%) | 0.37x (53.3%) | 0.31% | 0.0% | `MIXED / CAUTION` |
| `04:00` | 646L / 2.62% | 649L / 2.99% | 648L / 3.72% | - | - | - | 0.0% | 13.3% | `MIXED / CAUTION` |
| `05:00` | 493L / 2.65% | 650L / 2.96% | 658L / 2.68% | 21.9% | 22.13x (84.3%) | 22.88x (78.6%) | 0.36% | 0.0% | `PRIME CALM DRIFT` |
| `06:00` | 626L / 2.83% | 630L / 3.23% | 644L / 3.34% | 44.9% | 5.57x (93.3%) | 5.05x (94.2%) | 0.1% | 0.0% | `PRIME CALM DRIFT` |
| `07:00` | 625L / 3.12% | 629L / 3.61% | 630L / 3.3% | 69.7% | 3.58x (86.7%) | 3.52x (83.3%) | 0.0% | 0.0% | `SELECTIVE CALM` |
| `08:00` | 610L / 3.37% | 621L / 3.94% | 632L / 3.6% | 33.8% | 3.21x (89.2%) | 4.38x (86.7%) | 0.42% | 0.0% | `PRIME CALM DRIFT` |
| `09:00` | 590L / 3.55% | 589L / 3.97% | 596L / 3.37% | 97.4% | 0.24x (39.3%) | 0.22x (40.2%) | 0.21% | 0.0% | `HIGH HAZARD` |
| `10:00` | 656L / 3.81% | 638L / 4.35% | 638L / 4.42% | - | - | - | 0.0% | 0.0% | `MIXED / CAUTION` |
| `11:00` | 518L / 4.43% | 524L / 5.91% | 524L / 8.39% | 54.0% | 3.01x (96.6%) | 3.07x (100.0%) | 0.45% | 0.0% | `SELECTIVE CALM` |
| `12:00` | 431L / 4.98% | 496L / 6.51% | 521L / 8.51% | 81.4% | 0.72x (65.0%) | 0.63x (67.2%) | 3.51% | 0.6% | `HIGH HAZARD` |
| `13:00` | 499L / 5.76% | 498L / 7.05% | 540L / 8.46% | 74.7% | 0.59x (71.7%) | 0.65x (74.4%) | 0.21% | 0.0% | `MIXED / CAUTION` |
| `14:00` | 581L / 6.19% | 583L / 7.38% | 592L / 7.9% | 93.9% | 0.11x (51.1%) | 0.1x (48.3%) | 0.42% | 0.0% | `HIGH HAZARD` |
| `15:00` | 423L / 7.19% | 521L / 9.66% | 521L / 19.22% | 30.7% | 5.48x (83.9%) | 2.51x (81.6%) | 0.77% | 6.7% | `PRIME CALM DRIFT` |
| `16:00` | 62L / 9.94% | 74L / 20.6% | 166L / 62.5% | - | 2.81x (50.0%) | 1.59x (50.0%) | 5.34% | 2.1% | `PRE-ROLL / SHOCK` |
| `17:00` | 311L / 1.55% | 46L / 1.92% | 267L / 2.11% | 23.6% | 32.01x (100.0%) | 15.21x (100.0%) | 1.39% | 56.4% | `PRE-ROLL / SHOCK` |
| `18:00` | 605L / 1.5% | 632L / 1.68% | 633L / 1.89% | 100.0% | 0.04x (16.7%) | 0.03x (15.0%) | 0.42% | 100.0% | `POST-ROLL BACKW (HAZ)` |
| `19:00` | 635L / 1.53% | 644L / 1.75% | 647L / 1.89% | 100.0% | 3.3x (91.7%) | 3.05x (95.0%) | 0.0% | 100.0% | `POST-ROLL BACKW (HAZ)` |
| `20:00` | 633L / 4.74% | 599L / 4.89% | 612L / 5.15% | 100.0% | 2.67x (98.3%) | 2.78x (95.0%) | 0.42% | 100.0% | `POST-ROLL BACKW (HAZ)` |
| `21:00` | 630L / 2.96% | 633L / 3.06% | 631L / 3.31% | - | 18.86x (100.0%) | 18.38x (91.7%) | 0.0% | 71.7% | `PRIME CALM DRIFT` |
| `22:00` | 575L / 2.92% | 621L / 3.21% | 631L / 3.57% | - | - | - | 0.0% | 0.0% | `MIXED / CAUTION` |
| `23:00` | 597L / 2.26% | 605L / 2.49% | 598L / 2.9% | 77.4% | 1.77x (77.4%) | 1.76x (82.3%) | 0.4% | 0.0% | `HIGH HAZARD` |

### 2.2 `ETH` Hourly IST Execution & Hazard Map

| IST Hr | `ATM` SafeL / RT% | `ATM 1` SafeL / RT% | `ATM 2` SafeL / RT% | Calm Haz% | `ATM` Asym (`P(Exec>0)`) | `ATM 1` Asym (`P(Exec>0)`) | Shock% | Backw% | Window Tier |
|---:|---|---|---|---:|---|---|---:|---:|---|
| `00:00` | 1093L / 5.26% | 1059L / 5.8% | 1059L / 6.47% | 38.8% | 62.78x (63.3%) | 71.17x (61.7%) | 0.1% | 0.8% | `PRIME CALM DRIFT` |
| `01:00` | 1093L / 5.57% | 1062L / 6.35% | 1062L / 7.17% | 38.3% | 4.36x (12.5%) | 4.87x (4.2%) | 0.0% | 0.0% | `PRIME CALM DRIFT` |
| `02:00` | 1067L / 5.82% | 852L / 6.43% | 1063L / 7.22% | 78.9% | 0.15x (24.2%) | 0.15x (24.2%) | 0.21% | 0.0% | `HIGH HAZARD` |
| `03:00` | 1067L / 5.95% | 1068L / 7.21% | 1070L / 8.82% | 66.7% | 0.44x (29.2%) | 0.44x (31.7%) | 0.21% | 0.0% | `MIXED / CAUTION` |
| `04:00` | 1070L / 6.51% | 1070L / 8.24% | 1073L / 9.98% | - | - | - | 0.0% | 33.3% | `MIXED / CAUTION` |
| `05:00` | 1080L / 6.19% | 1086L / 6.55% | 1086L / 8.17% | 36.2% | 87.55x (90.0%) | 112.71x (87.1%) | 0.0% | 27.1% | `PRIME CALM DRIFT` |
| `06:00` | 959L / 6.71% | 2L / 7.09% | 2L / 6.67% | 32.7% | 10.11x (60.0%) | 15.92x (49.2%) | 0.52% | 37.5% | `PRIME CALM DRIFT` |
| `07:00` | 1084L / 7.06% | 1086L / 7.98% | 1088L / 11.06% | 25.0% | 10.54x (61.7%) | 17.82x (61.7%) | 0.0% | 0.8% | `PRIME CALM DRIFT` |
| `08:00` | 1002L / 7.82% | 1077L / 8.93% | 1083L / 12.54% | 37.6% | 4.59x (64.2%) | 4.96x (61.7%) | 0.21% | 0.0% | `PRIME CALM DRIFT` |
| `09:00` | 1067L / 8.44% | 1073L / 9.2% | 1070L / 13.68% | 80.5% | 0.32x (16.1%) | 0.28x (6.3%) | 0.0% | 0.0% | `HIGH HAZARD` |
| `10:00` | 1067L / 9.75% | 1046L / 10.01% | 1023L / 14.29% | - | - | - | 0.0% | 0.0% | `MIXED / CAUTION` |
| `11:00` | 1073L / 9.51% | 263L / 14.21% | 1057L / 18.23% | 35.4% | 2.11x (60.9%) | 2.38x (47.1%) | 0.14% | 0.0% | `SELECTIVE CALM` |
| `12:00` | 846L / 10.64% | 1085L / 12.75% | 1083L / 17.55% | 70.3% | 0.64x (30.6%) | 0.64x (28.3%) | 0.0% | 0.0% | `MIXED / CAUTION` |
| `13:00` | 1024L / 11.61% | 1055L / 14.87% | 1026L / 17.41% | 100.0% | 0.52x (39.4%) | 0.53x (36.1%) | 0.14% | 10.0% | `HIGH HAZARD` |
| `14:00` | 1045L / 12.83% | 1054L / 15.07% | 1001L / 13.81% | 91.1% | 0.25x (12.2%) | 0.21x (7.8%) | 0.21% | 0.6% | `HIGH HAZARD` |
| `15:00` | 1058L / 16.45% | 1059L / 24.38% | 1059L / 23.4% | 7.7% | 10.87x (78.9%) | 11.53x (67.8%) | 0.0% | 0.0% | `PRIME CALM DRIFT` |
| `16:00` | 1050L / 18.53% | 1046L / 21.14% | 1049L / 32.73% | - | -17.89x (33.3%) | -50.99x (33.3%) | 0.13% | 0.0% | `MIXED / CAUTION` |
| `17:00` | 1077L / 4.51% | 1077L / 5.27% | 1077L / 6.63% | 67.3% | 0.25x (3.3%) | 0.12x (0.0%) | 0.47% | 56.4% | `MIXED / CAUTION` |
| `18:00` | 614L / 4.0% | 618L / 4.29% | 1072L / 5.35% | 100.0% | 0.24x (5.0%) | 0.26x (20.0%) | 0.42% | 100.0% | `POST-ROLL BACKW (HAZ)` |
| `19:00` | 606L / 4.64% | 1031L / 4.87% | 1080L / 5.79% | 100.0% | 0.64x (30.0%) | 0.55x (28.3%) | 0.42% | 100.0% | `POST-ROLL BACKW (HAZ)` |
| `20:00` | 514L / 7.5% | 224L / 7.59% | 958L / 8.81% | 100.0% | 3.79x (96.7%) | 2.91x (96.7%) | 0.83% | 100.0% | `POST-ROLL BACKW (HAZ)` |
| `21:00` | 1082L / 5.3% | 1081L / 5.79% | 995L / 6.99% | 100.0% | 1.23x (44.4%) | 1.19x (38.9%) | 0.0% | 95.0% | `HIGH HAZARD` |
| `22:00` | 884L / 5.08% | 1089L / 5.62% | 1089L / 6.81% | - | - | - | 0.0% | 100.0% | `MIXED / CAUTION` |
| `23:00` | 906L / 4.94% | 1072L / 5.69% | 1076L / 6.37% | 75.8% | 5.17x (48.4%) | 5.0x (56.5%) | 0.0% | 46.8% | `HIGH HAZARD` |

---

## 3. Exact Quantitative Pre-Trade Microstructure Gates

All thresholds below are derived directly from the verified Demo Delta empirical distributions (`Stat 01–06` & `DEMO_DELTA_QUANT_RESEARCH_REPORT.md`):

| Gate | Asset | Pass Condition (Green) | Caution / Throttle (Amber) | Block / Halt Condition (Red) | Empirical Basis |
|---|---|---|---|---|---|
| **1. Spot Regime (`r_15m`, `VR`)** | `BTC` | `r_15m <= 0.35%` (`Calm`, `VR(15)=0.462`) | `0.15% < r_15m <= 0.35%` (`S1` Normal Calm) | `r_15m > 0.35%` (`S2` Expansion; `60.7%–61.9%` sticky persistence) | `DEMO_REPORT §2.2`, `Stat 02 §1` |
| **1. Spot Regime (`r_15m`, `VR`)** | `ETH` | `r_15m <= 0.45%` (`Calm`, `VR(15)=0.544`) | `S0` streak `>= 30m` (`68.9%` `+60m` explosion) or `15m ΔATM_IV >= +2.0 vp` (`94.3%` breakout) | `r_15m > 0.45%` (`S2` Expansion) or `15m ΔATM_IV >= +2.0 vp` during Calm (`1.34x` lift) | `DEMO_REPORT §2.2`, `Stat 02 §1–2` |
| **2. Term Spread (`0-DTE - 1-DTE`)** | `BTC` | `Term_Spread <= 0` (`Contango`; `88.5%` of mins) | `0 < Term_Spread < +3.0 vp` (`0.03` dec) | `Term_Spread >= +3.0 vp` (`18:00–20:00 IST` roll shock; `TermSpread` leads `+15m` range `+0.365` at `-30m`) | `Stat 02 §2`, `Stat 06 §3–5` |
| **2. Term Spread (`0-DTE - 1-DTE`)** | `ETH` | `Term_Spread <= 0` (`Contango`; `83.1%` of mins) | `0 < Term_Spread < +3.0 vp` | `Term_Spread >= +3.0 vp` (`18:00–20:00 IST` `100%` Backwardation, `+2.95` to `+4.34 vp`) | `Stat 06 §3–5` |
| **3. 1m Depth-Drop Shock** | `BTC` | `1m Δask_size > -30%` AND `1m Δbid_size > -30%` | Moderate `30%–50%` drop: wait `>= 1m–3m` (`76.9%–77.6%` ask recovery) | Severe `>= 50%` 1m drop (`46.51%` `+1m` / `53.49%` `+15m` spread-widening = **`3.28x`** lift; `12:00` & `16:00 IST` peak) | `Stat 04 §4–6` |
| **3. 1m Depth-Drop Shock** | `ETH` | `1m Δask_size > -30%` AND `1m Δbid_size > -30%` | `bid_size` drop `>= 30%` (`1.0–3.0m` median recovery) | Any `>= 50%` drop or `bid_size` unrecovered after `5m` | `Stat 04 §4–6` |
| **4. L1 Lot Cap (`25% p05` Paired)** | `BTC` | `<= 502L` (`ATM`), `<= 488L` (`ATM 1`), `<= 521L` (`ATM 2`) (`0.001 BTC/lot`) | `10% p01` conservative floor: `120L` (`ATM`), `69L` (`ATM 1`), `115L` (`ATM 2`) | `> 50% p10` (`> 1,049L–1,079L`) or `15:00 IST` (`80.83%` quote availability) | `DEMO_REPORT §5`, `demo_atm_ladder` |
| **4. L1 Lot Cap (`25% p05` Paired)** | `ETH` | `<= 1,026L` (`ATM`), `<= 1,058L` (`ATM 1`), `<= 1,054L` (`ATM 2`) (`0.01 ETH/lot`) | `10% p01` conservative floor: `256L` (`ATM`), `409L` (`ATM 1`), `399L` (`ATM 2`); `ATM 2` RT spread `19.82%` | `> 2,115L–2,125L` or `< 60m` holding horizon on Market Orders (`ETH ATM` `+15m` `P(MFE_exec>0) = 2.1%`) | `DEMO_REPORT §5`, `Stat 03 §2` |
| **5. Cross-Asset `BTC -> ETH` Guard** | `ETH` | `BTC` `RT_Spread <= 1.5x` median AND `BTC` `1m` depth drop `< 30%` | `BTC` `>= 30%` depth drop (`78.95%–79.79%` `ETH` wide = **`1.91x–1.93x`** lift at `+0m/+1m`) | `BTC` `RT_Spread > 1.5x` median (`91.02%–91.42%` `ETH` wide = **`2.20x–2.21x`** lift at `+0m..+5m`) or `|BTC 5m| >= 0.30%` | `Stat 05 §2 & §6` |

---

## 4. Cross-Reference Index of Supporting Artifacts
- Main Research Report: [DEMO_DELTA_QUANT_RESEARCH_REPORT.md](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/reports/DEMO_DELTA_QUANT_RESEARCH_REPORT.md)
- Stat #1 (OI, PCR & Max-Pain): [demo_stat_01_oi_maxpain_analysis.md](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/reports/demo_stat_01_oi_maxpain_analysis.md)
- Stat #2 (Compression-Explosion & IV Lead-Lag): [demo_stat_02_compression_explosion.md](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/reports/demo_stat_02_compression_explosion.md)
- Stat #3 (MFE vs MAE Path Geometry): [demo_stat_03_mfe_mae_geometry.md](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/reports/demo_stat_03_mfe_mae_geometry.md)
- Stat #4 (OBI & Quote-Drop Shocks): [demo_stat_04_orderbook_imbalance_shocks.md](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/reports/demo_stat_04_orderbook_imbalance_shocks.md)
- Stat #5 (BTC vs ETH Lead-Lag & Spillover): [demo_stat_05_btc_eth_lead_lag.md](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/reports/demo_stat_05_btc_eth_lead_lag.md)
- Stat #6 (Convexity Kinks & Term Structure): [demo_stat_06_convexity_term_structure.md](file:///D:/00_WORKSPACE/01_PROJECTS/crypto_quant/delta-demo-chain-preserver/reports/demo_stat_06_convexity_term_structure.md)
