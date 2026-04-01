# Backend Modifications Summary

## Overview
This document summarizes the backend changes applied to support scenario-based risk assessment, conformal calibration, COP analysis, and asymmetry alerts.

## File Changes

### api.py
- Added shared constants for known covariates and scenario multipliers.
- Added helper functions:
  - Scenario covariate generation for baseline, shock, and recovery projections.
  - Conformal calibration based on recent residuals.
  - COP (Cost of Production) computation and per-week metadata.
  - Asymmetry (spread) alert logic using recent retail vs ex-farm spread.
- Updated `/forecast` endpoint to:
  - Generate scenario forecasts (baseline, shock, recovery).
  - Return conformal risk corridor values (`risk_lower`, `risk_upper`).
  - Include COP and `margin_health` flags per forecast week.
  - Provide asymmetry alert metadata.
- Updated `/simulate_contract` endpoint to:
  - Generate scenario forecasts alongside baseline output.
  - Use baseline forecasts for XAI evaluation.
  - Return conformal calibration and asymmetry alert metadata.

## New Response Fields
- `scenario_forecasts`: Scenario outputs with weekly forecasts.
- `risk_lower`, `risk_upper`: Conformal corridor around the median forecast.
- `cop`: Cost of Production estimate per week.
- `margin_health`: Flag indicating median forecast below COP.
- `conformal_q`: Calibration residual quantile used for the corridor.
- `asymmetry_alert`, `asymmetry_avg_spread`, `asymmetry_current_spread`: Spread monitoring outputs.
