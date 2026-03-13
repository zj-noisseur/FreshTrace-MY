import os
import glob
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from autogluon.timeseries import TimeSeriesDataFrame, TimeSeriesPredictor

app = FastAPI(
    title="PutraHack Poultry Forecast API",
    description="API for time-series forecasting of weekly ex-farm chicken prices using AutoGluon.",
    version="1.0.0"
)

# Constants
MODEL_BASE_DIR = "AutogluonModels"
DATA_FILE = "final_ml_dataset_weekly.csv"
FORECAST_HORIZON = 8  # Fixed 8-week horizon

def get_latest_model_path() -> str:
    """Finds the most recently created directory under AutogluonModels."""
    if not os.path.exists(MODEL_BASE_DIR):
        raise RuntimeError(f"Model directory '{MODEL_BASE_DIR}' not found.")
        
    # Find all subdirectories matching ag-* or model-*
    subdirs = [os.path.join(MODEL_BASE_DIR, d) for d in os.listdir(MODEL_BASE_DIR)]
    valid_dirs = [d for d in subdirs if os.path.isdir(d)]
    
    if not valid_dirs:
        raise RuntimeError(f"No models found inside '{MODEL_BASE_DIR}'.")
    
    # Sort by modification time to get the latest
    latest_model = max(valid_dirs, key=os.path.getmtime)
    return latest_model

# Load model globally (startup)
try:
    latest_model_path = get_latest_model_path()
    print(f"Loading latest AutoGluon model from: {latest_model_path}")
    predictor = TimeSeriesPredictor.load(latest_model_path)
except Exception as e:
    print(f"Warning: Failed to load predictor on startup. {e}")
    predictor = None


@app.get("/health")
def health_check():
    return {"status": "ok", "model_loaded": predictor is not None}

@app.get("/forecast")
def generate_forecast():
    """
    Triggers an 8-week forecast.
    Extracts the latest data, builds flat covariates for the horizon, and predicts it on the fly.
    """
    if predictor is None:
        raise HTTPException(status_code=500, detail="AutoGluon Predictor is not loaded.")

    if not os.path.exists(DATA_FILE):
        raise HTTPException(status_code=404, detail=f"Data file '{DATA_FILE}' not found.")

    try:
        # 1. Load the historical data
        df = pd.read_csv(DATA_FILE)
        
        # Ensure it's sorted and date formats are parsed
        df['date'] = pd.to_datetime(df['date'])
        
        # Add required item_id column for Autogluon
        if 'item_id' not in df.columns:
            df['item_id'] = 'broiler'
            
        df = df.sort_values(by=['item_id', 'date'])
        
        # Convert to AutoGluon TimeSeriesDataFrame
        ts_data = TimeSeriesDataFrame.from_data_frame(
            df,
            id_column="item_id",
            timestamp_column="date"
        )
        
        # 2. Extract last known covariates
        # We need to forward-fill (flat project) known covariates for the next 8 weeks
        # Define known covariates exactly as they were in training
        known_covariates = [
            'retail_price_rm', 'wholesale_price_rm', 'ex_farm_spread_rm',
            'corn_price_usd', 'soybean_price_usd', 'usd_myr_rate',
            'corn_price_myr', 'soybean_price_myr'
        ]
        
        future_covariates_list = []
        for item_id, group in df.groupby('item_id'):
            last_date = group['date'].max()
            last_covariates = group.iloc[-1][known_covariates].to_dict()
            
            # Generate next 8 weekly dates (aligned to Monday)
            future_dates = pd.date_range(start=last_date + pd.DateOffset(weeks=1), periods=FORECAST_HORIZON, freq='W-MON')
            
            for f_date in future_dates:
                row = {
                    'item_id': item_id,
                    'timestamp': f_date
                }
                row.update(last_covariates)
                future_covariates_list.append(row)
        
        # Build the known_covariates TimeSeriesDataFrame
        known_covariates_df = pd.DataFrame(future_covariates_list)
        known_covariates_ts = TimeSeriesDataFrame.from_data_frame(
            known_covariates_df,
            id_column="item_id",
            timestamp_column="timestamp"
        )
        
        # 3. Generate Predictions
        predictions = predictor.predict(ts_data, known_covariates=known_covariates_ts)
        
        # 4. Format Output (extract mean, 0.1, 0.9 quantiles)
        pred_reset = predictions.reset_index()
        pred_reset['date'] = pred_reset['timestamp'].dt.strftime('%Y-%m-%d')
        
        results = []
        for _, row in pred_reset.iterrows():
            result_dict = {
                "date": row["date"],
                "median_forecast": round(row.get("median", row.get("0.5", 0)), 2),
                "lower_10": round(row.get("0.1", 0), 2),
                "upper_90": round(row.get("0.9", 0), 2)
            }
            results.append(result_dict)
            
        return {
            "status": "success",
            "model_path": latest_model_path,
            "forecast_horizon_weeks": FORECAST_HORIZON,
            "forecasts": results
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    # uvicorn api:app --reload
    uvicorn.run(app, host="0.0.0.0", port=8000)
