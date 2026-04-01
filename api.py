import pathlib
import sys
import os
import glob
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from autogluon.timeseries import TimeSeriesDataFrame, TimeSeriesPredictor
from datetime import datetime, timedelta

if sys.platform != 'win32':
    pathlib.WindowsPath = pathlib.PosixPath

# Import our agentic backtesting news fetcher
try:
    from utils.news_fetcher import AgenticNewsFetcher
    from utils.xai_evaluator import XaiEvaluator
except ImportError:
    AgenticNewsFetcher = None
    XaiEvaluator = None

app = FastAPI(
    title="PutraHack Poultry Forecast API",
    description="API for time-series forecasting of weekly ex-farm chicken prices using AutoGluon.",
    version="1.0.0"
)

# Configure CORS to allow requests from Lovable and other frontends
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development; restrict in production
    allow_credentials=True,
    allow_methods=["*"],  # Allow all HTTP methods
    allow_headers=["*"],  # Allow all headers
)

# Constants
MODEL_BASE_DIR = "AutogluonModels/model-v1-weekly"
DATA_FILE = "final_ml_dataset_weekly.csv"
FORECAST_HORIZON = 8  # Fixed 8-week horizon

# Load model globally (startup)
try:
    print(f"Loading latest AutoGluon model from: {MODEL_BASE_DIR}")
    predictor = TimeSeriesPredictor.load(MODEL_BASE_DIR)
except Exception as e:
    print(f"Warning: Failed to load predictor on startup. {e}")
    predictor = None


@app.get("/")
def read_root():
    return {"message": "Welcome to PutraHack API. Visit /docs for the Swagger UI.", "endpoints": ["/health", "/available_dates", "/forecast"]}

@app.get("/health")
def health_check():
    return {"status": "ok", "model_loaded": predictor is not None}

@app.get("/available_dates")
def get_available_dates():
    """
    Returns a list of available dates for backtesting, ensuring there is an 8-week runway.
    """
    if not os.path.exists(DATA_FILE):
        raise HTTPException(status_code=404, detail="Data file not found.")
    
    df = pd.read_csv(DATA_FILE)
    df['date'] = pd.to_datetime(df['date'])
    unique_dates = df['date'].sort_values().unique()
    
    # We require an 8-week runway, so we drop the last 8 dates
    if len(unique_dates) > FORECAST_HORIZON:
        valid_dates = unique_dates[:-FORECAST_HORIZON]
    else:
        valid_dates = []
    
    return {
        "dates": [pd.to_datetime(d).strftime('%Y-%m-%d') for d in valid_dates]
    }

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
        
        # 3. Generate Predictions (Using TemporalFusionTransformer to avoid slow HF/meta tensor issues)
        predictions = predictor.predict(
            ts_data, 
            known_covariates=known_covariates_ts,
            model="TemporalFusionTransformer" # ~20x faster and ignores Chronos bugs
        )
        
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
            "model_path": MODEL_BASE_DIR,
            "forecast_horizon_weeks": FORECAST_HORIZON,
            "forecasts": results
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/simulate_contract")
def simulate_contract(target_date: str):
    """
    XAI Backtesting Engine: Phase 2 + Phase 1 integration.
    Slices the ML dataset at the target_date, runs an 8-week predictive forward contract, 
    and gathers the agentic historical news context for XAI evaluation.
    """
    if predictor is None:
        raise HTTPException(status_code=500, detail="AutoGluon Predictor is not loaded.")
    if AgenticNewsFetcher is None:
        raise HTTPException(status_code=500, detail="AgenticNewsFetcher module could not be loaded.")
        
    try:
        import time
        start_time = time.time()
        print(f"[{time.time()-start_time:.2f}s] Starting simulation for target_date {target_date}")
        
        # 1. Parse target date and load historical dataset
        t_date = pd.to_datetime(target_date)
        df = pd.read_csv(DATA_FILE)
        df['date'] = pd.to_datetime(df['date'])
        
        if 'item_id' not in df.columns:
            df['item_id'] = 'broiler'
            
        # 2. Strict Temporal Truncation (The "Prior" State)
        # We physically slice off all knowledge of the future beyond the target_date
        past_df = df[df['date'] <= t_date].sort_values(by=['item_id', 'date'])
        
        if past_df.empty:
            raise HTTPException(status_code=400, detail=f"No data available on or before {target_date}.")
            
        print(f"[{time.time()-start_time:.2f}s] Data loaded and truncated.")
        
        # 3. Calculate dynamic market trend context for the LLM prompt based ONLY on the past data
        last_4_weeks = past_df.tail(4)
        corn_start, corn_end = last_4_weeks['corn_price_usd'].iloc[0], last_4_weeks['corn_price_usd'].iloc[-1]
        chicken_start, chicken_end = last_4_weeks['ex_farm_price_rm'].iloc[0], last_4_weeks['ex_farm_price_rm'].iloc[-1]
        
        corn_trend = f"{((corn_end - corn_start)/corn_start)*100:.1f}%" if corn_start else "0%"
        chicken_trend = f"{((chicken_end - chicken_start)/chicken_start)*100:.1f}%" if chicken_start else "0%"
        
        dynamic_market_context = (
            f"Over the 4 weeks leading up to {target_date}, global corn prices moved by {corn_trend} "
            f"while local ex-farm chicken prices moved by {chicken_trend}. The final logged chicken price was RM {chicken_end:.2f}."
        )
        
        # 4. Agentic RAG: Generate news based on the actual sliced reality!
        print(f"[{time.time()-start_time:.2f}s] Initiating AgenticNewsFetcher...")
        agent = AgenticNewsFetcher()
        prior_news = agent.get_agentic_context(
            target_date=target_date,
            mode="prior",
            market_context=dynamic_market_context
        )
        print(f"[{time.time()-start_time:.2f}s] AgenticNewsFetcher completed.")
        
        # 5. Extract covariates and run the simulation forecast for the next 8 weeks
        print(f"[{time.time()-start_time:.2f}s] Preparing covariates for AutoGluon...")
        ts_data = TimeSeriesDataFrame.from_data_frame(
            past_df,
            id_column="item_id",
            timestamp_column="date"
        )
        
        known_covariates = [
            'retail_price_rm', 'wholesale_price_rm', 'ex_farm_spread_rm',
            'corn_price_usd', 'soybean_price_usd', 'usd_myr_rate',
            'corn_price_myr', 'soybean_price_myr'
        ]
        future_covariates_list = []
        for item_id, group in past_df.groupby('item_id'):
            last_date = group['date'].max()
            last_covariates = group.iloc[-1][known_covariates].to_dict()
            future_dates = pd.date_range(start=last_date + pd.DateOffset(weeks=1), periods=FORECAST_HORIZON, freq='W-MON')
            for f_date in future_dates:
                row = {'item_id': item_id, 'timestamp': f_date}
                row.update(last_covariates)
                future_covariates_list.append(row)

        known_covariates_ts = TimeSeriesDataFrame.from_data_frame(
            pd.DataFrame(future_covariates_list),
            id_column="item_id",
            timestamp_column="timestamp"
        )
        
        print(f"[{time.time()-start_time:.2f}s] Running AutoGluon Predictor (TemporalFusionTransformer)...")
        predictions = predictor.predict(
            ts_data,
            known_covariates=known_covariates_ts,
            model="TemporalFusionTransformer"
        )
        print(f"[{time.time()-start_time:.2f}s] AutoGluon prediction completed.")
        
        # 6. Format the 8-week prediction output
        pred_reset = predictions.reset_index()
        pred_reset['date'] = pred_reset['timestamp'].dt.strftime('%Y-%m-%d')
        
        forecast_results = []
        for _, row in pred_reset.iterrows():
            forecast_results.append({
                "date": row["date"],
                "median_forecast": round(row.get("median", row.get("0.5", 0)), 2),
                "lower_10": round(row.get("0.1", 0), 2),
                "upper_90": round(row.get("0.9", 0), 2)
            })
            
        # 7. Ground Truth extraction (Reality check from the future data we hid from the model!)
        future_df = df[(df['date'] > t_date) & (df['date'] <= t_date + pd.DateOffset(weeks=FORECAST_HORIZON))]
        ground_truth = []
        if not future_df.empty:
            for _, row in future_df.iterrows():
                ground_truth.append({
                    "date": row['date'].strftime('%Y-%m-%d'),
                    "actual_price": round(row['ex_farm_price_rm'], 2)
                })

        # 8. Phase 3: Explainable AI - Evaluate model performance against reality + news
        # We fetch the "reality" news (the exact 8-week forward runway) to explain the variance!
        future_trend_context = "Actual 8-week trend: " + \
            (f"Started at RM {ground_truth[0]['actual_price']} and ended at RM {ground_truth[-1]['actual_price']}." if ground_truth else "Unknown.")
            
        print(f"[{time.time()-start_time:.2f}s] Fetching 'reality' news for the 8-week forward horizon...")
        reality_news = agent.get_agentic_context(
            target_date=target_date, 
            mode="reality", 
            market_context=future_trend_context
        )
        
        print(f"[{time.time()-start_time:.2f}s] Initiating XaiEvaluator...")
        xai_agent = XaiEvaluator()
        
        # We pass the prior news as what the model "knew", and the reality news as what actually "happened"
        prior_summary_text = prior_news.get("llm_summary", "No prior macro summary available.")
        reality_summary_text = reality_news.get("llm_summary", "No reality macro summary available.")
        
        strategic_evaluation = xai_agent.evaluate_contract(
            target_date=target_date,
            prior_news_summary=prior_summary_text,
            reality_news_summary=reality_summary_text,
            model_forecast=forecast_results,
            ground_truth=ground_truth
        )
        print(f"[{time.time()-start_time:.2f}s] XaiEvaluator testing completed.")

        # Synthesize the final payload!
        return {
            "status": "success",
            "simulation_date": target_date,
            "dynamic_context_generated": dynamic_market_context,
            "agentic_prior_news": prior_news,
            "agentic_reality_news": reality_news,
            "model_forecast": forecast_results,
            "ground_truth_reality": ground_truth,
            "xai_strategic_evaluation": strategic_evaluation
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    # uvicorn api:app --reload
    uvicorn.run(app, host="0.0.0.0", port=8000)
