# Dashboard Architecture Design

## Objective

Replace hardcoded dashboard values with realistic, pipeline-backed metrics while preserving low-latency UX and role-specific relevance.

This design aligns existing assets already present in the repository:

- Weekly ETL and model training pipeline
- FastAPI forecast and simulation endpoints
- Contract transaction database (SQLite)
- Frontend persona context and navigation flow

## Current State Assessment

### 1. Data Producers

- `utils/master_etl_week.py` builds `final_ml_dataset_weekly.csv`
- `eda/01_prod_week.py` trains model artifacts in `AutogluonModels/model-v1-weekly`

### 2. Inference APIs

- `GET /forecast` returns 8-week predicted median/lower/upper prices
- `GET /simulate_contract` returns prior-news context, model forecast, reality backtest, and strategic evaluation
- `GET /available_dates` returns valid temporal anchors for backtest simulation

### 3. Transaction APIs

- `POST /api/contracts` creates contracts
- `GET /api/contracts/{contract_id}` fetches contract details
- `POST /api/contracts/{contract_id}/sign` transitions signatures and status
- `GET /api/contracts/{contract_id}/download` downloads signed document

### 4. Frontend Data Flow

- `PersonaContext` stores target date and simulation payload
- `MarketInsights` already consumes simulation payload
- `Dashboard` currently hardcodes key KPIs

## Architecture Problem

The dashboard lacks a read model. It currently computes only persona capacity locally and hardcodes all market/contract KPIs. As a result:

- Metrics drift away from pipeline outputs
- Contract state is not represented accurately
- Persona switches do not reflect data truth consistently

## Target Architecture

### Layered Design

1. Data Pipeline Layer
- ETL and model training produce consistent weekly artifacts.

2. Inference Layer
- Forecast endpoints expose model outcomes at request time.

3. Transaction Layer
- Contract lifecycle state is stored in SQLite.

4. Read Model Layer
- New dashboard summary endpoint aggregates model + contracts + local district signals.

5. Presentation Layer
- Dashboard reads only from read model payload and persona context inputs.

## Implemented Read Model

New endpoint:

- `GET /api/dashboard/summary`

Inputs:

- `persona_name`
- `role`
- `district`
- `capacity_kg`
- `target_date` (optional)

Output domains:

- `market`
  - `locked_price`
  - `safe_range_low`
  - `safe_range_high`
  - `next_lock_date`
  - `next_lock_days`
  - `expected_revenue`
- `contracts`
  - `total`
  - `active` (PENDING_SIGNATURE)
  - `draft`
  - `executed`
- `cooperative`
  - `friends_nearby` (district-level count from enriched farm data)
- `meta`
  - model path, horizon, target date

## Why This Works

- Uses existing forecast machinery instead of duplicate business logic in frontend.
- Preserves role-aware contract filtering (farmer as seller, middleman as buyer).
- Keeps dashboard payload compact and directly renderable.
- Avoids forcing the dashboard to parse full simulation outputs.

## Frontend Integration Strategy

Dashboard now:

1. Builds query from active persona + selected backtest date.
2. Fetches `/api/dashboard/summary`.
3. Renders KPI cards and quick-summary values from returned payload.
4. Falls back safely if request fails.

This keeps presentation simple while making the numbers defensible and auditable.

## Data Contracts and Ownership

- Backend owns metric derivation and aggregation rules.
- Frontend owns display formatting only.
- Persona context supplies query parameters (who, where, when), not computed KPIs.

## Risks and Mitigations

### Risk 1: Forecast endpoint latency impacts dashboard load

Mitigation:

- Keep response lightweight.
- Optionally cache summary per `(persona_name, target_date)` for short TTL.

### Risk 2: Missing model or dataset

Mitigation:

- API returns explicit HTTP errors; frontend keeps graceful fallback values.

### Risk 3: Contract status semantics drift

Mitigation:

- Centralize status mapping in backend summary endpoint.

## Recommended Next Steps

1. Add `/api/contracts` filtering and pagination in UI-level table components.
2. Introduce summary caching to reduce repeated forecast compute.
3. Add explicit `last_pipeline_run_at` and `dataset_version` metadata from pipeline outputs.
4. Persist Contract Builder blocks/bids to backend to unify operational and legal contract views.
5. Add OpenAPI schema examples for dashboard endpoint to enforce client contract stability.

## File Changes Implemented

- Backend: `api.py`
  - Added `GET /api/dashboard/summary`
  - Added `GET /api/contracts` list endpoint with optional role/party filtering
  - Normalized imports for dependency injection types

- Frontend: `prk-agrichain/src/pages/Dashboard.tsx`
  - Replaced hardcoded KPI values with live summary fetch
  - Added typed dashboard summary interface
  - Added loading/fallback behavior for resilient rendering

This architecture gives immediate realism gains while staying compatible with current pipelines and avoiding a disruptive rewrite.