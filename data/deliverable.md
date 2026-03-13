**# Complete Deliverables for the Poultry Forward Contract Pricing Engine**  
**Project Name:** PutraHack – Agri Value Chain Forward Contract Generator  
**Focus:** Independent broiler farmers (file-thin / unbanked SMEs) in post-subsidy Malaysia (Nov 2023–present)  
**Core Objective:** Predict `ex_farm_price_rm` over 30–60-day horizons so farmers can lock in guaranteed selling prices at the start of a 35–42-day broiler cycle, hedge feed/currency risk, and generate bankable, Lembaga Hasil-stampable forward contracts.

---

## 1. Business & Risk-Management Outcomes (Synthesized from Gemini.md + ChatGPT.md + Grok.md + PDF Proposal)

- Reduce margin volatility for the 16 % independent farmers who face asymmetric price transmission and ex-farm swings.
- Enable “lock-in future price to counter volatile ex-farm price and corn price” (PDF p.7).
- Produce actionable **Forward Contract Advisory**:
  1. Optimal Forward Contract Day
  2. Recommended Credit Period
  3. Cooperative Buying Window (group aggregation)
- Output a printable/e-signable Sales & Purchase Agreement (SPA) that increases credit visibility for unbanked farmers (AVCF – Agriculture Value Chain Finance).

---

## 2. Detailed Model Specification (The Heart of the Engine)

### Primary Target Variable (What the model MUST predict)
**`ex_farm_price_rm`** (daily ex-farm price in RM/kg)  
**Horizon:** Multi-horizon (30 days, 42 days, 60 days) – exactly matches the broiler growth cycle + typical forward contract tenor.

#### Why `ex_farm_price_rm` is the ONLY optimal target (detailed rationale)
- The farmer’s **actual revenue** variable (Gemini.md). This is the price written on the contract he signs.
- PDF explicitly highlights **ex-farm pricing volatility** as the core pain point for SMEs (p.4 point 3 + DVS links). Retail prices stayed stable post-subsidy; ex-farm did not.
- Retail_price_rm is only the **ceiling** (market can bear), not the farmer’s receivable. Predicting retail then deriving ex-farm adds error.
- Grok.md & ChatGPT.md both confirm: the contract locks the **producer’s selling price**, not consumer price.
- Granger-causal drivers (feed costs + forex) flow directly into ex-farm margin → model learns the exact break-even economics.

**Secondary / Multi-output Targets (optional but recommended)**
- `wholesale_price_rm` (helps the model learn integrator margin layer)
- `ex_farm_spread_rm` (volatility signal → widens confidence intervals)

**Never train primarily on retail_price_rm** – it would solve the wrong problem for independent farmers.

### Feature Matrix (All 9 columns from the supplied dataset – perfect alignment)
| Category                  | Feature                     | Role                                      | Why Included |
|---------------------------|-----------------------------|-------------------------------------------|--------------|
| **Target**                | ex_farm_price_rm            | Primary forecast variable                 | Farmer’s locked revenue |
| **Macro Cost Drivers**    | corn_price_myr<br>soybean_price_myr<br>usd_myr_rate | Main biological + currency inputs         | Direct feed cost (primary energy & protein) |
| **Ceiling / Constraint**  | retail_price_rm<br>wholesale_price_rm | Market bearing capacity                   | Teaches asymmetric transmission & maximum consumer willingness |
| **Volatility Signal**     | ex_farm_spread_rm           | Daily farm-level risk                     | Widens prediction intervals on unstable days |
| **Explainability Anchors (RAG/LLM)** | corn_price_usd<br>soybean_price_usd | Global baselines (decoupled from MYR)    | LLM can query “Brazilian drought vs MYR depreciation” |

**Additional engineered features (minimal – let AutoGluon learn the rest):**
- 1–7 day lags of `ex_farm_price_rm`, `corn_price_myr`, `soybean_price_myr`
- Rolling 7-day ex_farm spread volatility
- No manual deseasonalising (AutoGluon handles daily seasonality natively)

### Training Strategy (Post-subsidy disciplined)
- **Data period:** Nov 2023 – present only (structural break after subsidy removal)
- **Frequency:** Daily (matches commodity & forex availability)
- **Library:** AutoGluon TimeSeries (`best_quality` preset) or ensemble (Prophet + DeepAR + TFT)
  - Automatic covariate handling
  - Built-in quantile regression (0.1, 0.5, 0.9)
- **Loss:** Quantile loss → produces 10th / 50th / 90th percentile forecasts for risk premium
- **Validation:** Backtest on last 6 months (MASE, sMAPE, directional accuracy, hedging effectiveness)
- **Next immediate steps (since stationarity & ACF/PACF not yet done):**
  1. ADF/KPSS stationarity test on `ex_farm_price_rm` and all feed series
  2. ACF/PACF to confirm lag structure (expect strong 1–7 day autocorrelation)
  3. Granger causality test (confirm corn_myr, soybean_myr, usd_myr_rate → ex_farm)
  4. Fit AutoGluon with the exact feature map above

This configuration satisfies **every document**:
- Gemini.md → exact feature mapping & target
- Grok.md → AutoGluon + post-2023 + 30/60/90-day horizons
- ChatGPT.md → feeds directly into Optimal Forward Contract Day / Credit Period / Cooperative Window
- PDF → “Forward contract generator” + “Input Cost Tracker” + Lembaga Hasil stampable output

---

## 3. Forward Contract Generator Outputs (What the farmer actually receives)

Farmer inputs: flock size (kg), target locking date, desired margin %.

The system returns (in one API response + PDF download):

1. **Locked Contract Price**  
   - Median forecast (`ex_farm_price_rm` at horizon) OR conservative 25th percentile for farmer protection.

2. **Risk Premium & Fan Chart**  
   - 10th–90th percentile bands (80 % confidence interval)  
   - Visual fan chart + probability statements.

3. **Optimal Forward Contract Day**  
   - Earliest date in next 14 days where expected margin (forecast – projected feed cost) is maximised AND volatility is narrowing.

4. **Recommended Credit Period**  
   - 14 / 21 / 30 days (based on forecasted cash-flow tightness).

5. **Cooperative Buying Window**  
   - “Aggregate with X other farmers → total Y tonnes → stronger bargaining power vs integrators”.

6. **Minimum Sustainable Price Floor**  
   - Forecast + 15–20 % farmer margin buffer calculated from current corn/soy costs.

7. **Full Sales & Purchase Agreement (SPA) Template** (Lembaga Hasil stampable)  
   - Pre-filled clauses: locked price, volume, dates, force-majeure on extreme feed spikes (>20 %), payment terms, e-sign block.

8. **LLM Market Context Summary** (one paragraph)  
   - “Corn_myr up 12 % due to USD/MYR weakening + Brazilian drought → ex-farm expected +0.45 RM/kg → lock now at RM 8.90 to secure 18 % margin.”

---

## 4. Full-Stack Deliverables (PDF p.9 specification)

**Backend (FastAPI)**
- `/forecast` endpoint (POST flock_size, target_date → returns JSON + PDF)
- `/contract/generate` (returns stampable SPA PDF)
- Weekly cron refresh of AutoGluon model on latest DVS + DOSM + commodity data
- Model registry + backtest dashboard

**Frontend (Lovable → React code)**
- Farmer dashboard: input flock size & date
- Interactive fan chart
- One-click “Generate & Download Contract” button
- Group aggregation matcher (future phase)

**Data Pipeline**
- Daily ingestion from DOSM Tableau + DVS PDF (as listed on PDF p.11)
- Real-time corn/soy USD + USD/MYR from public APIs

---

## 5. Success Metrics & Production Readiness
- Hedging effectiveness: ≥25 % reduction in realized price variance for locked volumes
- Backtest MASE < 0.15 on 60-day horizon
- Contract adoption target: first 100 independent farmers (credit visibility boost)
- Weekly refresh + LLM explainability

---

**Next Action (Immediate)**
1. Perform stationarity tests + ACF/PACF on the supplied dataset.
2. Train AutoGluon TimeSeries with `ex_farm_price_rm` as target + full covariate set.
3. Generate first 60-day forecast + sample contract for a 10,000 kg flock.

This specification is the **single optimal architecture** that turns the volatile ex-farm series into a bankable forward contract product exactly as requested in the PDF proposal and all three model documents. Ready for FastAPI implementation.