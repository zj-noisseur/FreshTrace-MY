# Poultry Price Forecasting Project - File Usage Guide

This project has evolved from using interpolated daily data to a more robust, mathematically sound **Weekly Aggregation** structure to handle "staircase" real-world agricultural prices.

If you are running the project, making updates, or explaining the infrastructure, **always use the files located in the "WEEKLY Pipeline" below.**

---

## 🚀 The Core Production Pipeline (Most Up-To-Date)

### 1. Data Processing (ETL)
*   🟢 **`utils/master_etl_week.py`**
    *   **What it is:** The official Master ETL script. 
    *   **What it does:** Scrapes Ex-Farm PDF data, loads DOSM Retail/Wholesale CSVs, fetches global financial covariates (Corn, Soy, USD) from Yahoo Finance, and aggregates everything into clean **weekly** averages to prevent artificial flat-lining.
    *   **Output:** Creates `final_ml_dataset_weekly.csv` (The official source of truth).

### 2. Model Training & Backtesting
*   🟢 **`eda/01_prod_week.py`**
    *   **What it is:** The final AutoGluon TimeSeries predictor script.
    *   **What it does:** Consumes the weekly dataset, carves out an 8-week holdout set, trains the `WeightedEnsemble` model (driven by TemporalFusionTransformer), and outputs a rigorous MASE backtest using flat-forward covariate projection.
    *   **Output:** Generates the raw models stored inside the `/AutogluonModels/` directory and outputs the test metrics to `8week_backtest_exfarm.csv`.

### 3. The Live API Endpoint
*   🟢 **`api.py`**
    *   **What it is:** The production FastAPI application.
    *   **What it does:** Loads the most recently generated AutoGluon model on startup. When hit via GET/POST on `/forecast`, it dynamically forward-fills the latest covariates and returns a live 8-week JSON forecast for the frontend.

---

## 🛑 Deprecated or Intermediate Files (Do Not Use for V1)

*These files were used during initial Exploratory Data Analysis (EDA) and early model prototyping, but suffer from the "daily forward-fill staircase limitation". They should be kept for historical reference but not used in production.*

*   ❌ `utils/master_etl_day.py` (Old Daily ETL logic)
*   ❌ `eda/stationary.py` (Early ADF and stationary testing script)
*   ❌ `eda/01_production.py` & `eda/01_prod.py` (Old Daily AutoGluon runners, forecasting 60 days)
*   ❌ `eda/02_backtest.py` (Old manual model loading test for daily data)
*   ❌ `final_ml_dataset.csv` (The old daily dataset. Do not feed this into the API)
*   ❌ `60day_backtest_exfarm.csv` (Old daily prediction results)

---

## 🏃 Quick Start / How to Run

1. **Rebuild the Data Pipeline:**
   ```bash
   python utils/master_etl_week.py
   ```
2. **Retrain the AutoGluon Predictors:**
   ```bash
   python eda/01_prod_week.py
   ```
3. **Launch the API Server:**
   ```bash
   uvicorn api:app --reload
   ```
   *Then access `http://127.0.0.1:8000/forecast` to see the live AI predictions.*