import os
import glob
import pandas as pd
from fastapi import FastAPI, HTTPException, Form, Depends
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from autogluon.timeseries import TimeSeriesDataFrame, TimeSeriesPredictor       
from datetime import datetime, timedelta
from typing import Optional
from io import BytesIO
import uuid
import json
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet
import base64

# Simple SQLite Database Setup
from sqlalchemy import create_engine, Column, String, Float, Integer, Text
from sqlalchemy.orm import sessionmaker, declarative_base, Session

SQLALCHEMY_DATABASE_URL = "sqlite:///./contracts.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class DBContract(Base):
    __tablename__ = "contracts"
    id = Column(String, primary_key=True, index=True)
    seller_name = Column(String, index=True)
    buyer_name = Column(String)
    delivery_location = Column(String)
    qty = Column(Float)
    price = Column(Float)
    delivery_date = Column(String)
    payment_method = Column(String)
    status = Column(String) # DRAFT, PENDING_SIGNATURE, EXECUTED
    seller_signature = Column(Text) # Base64 string
    buyer_signature = Column(Text) # Base64 string

Base.metadata.create_all(bind=engine)

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Import our agentic backtesting news fetcher
from utils.news_fetcher import AgenticNewsFetcher
from utils.xai_evaluator import XaiEvaluator

app = FastAPI(
    title="PutraHack Poultry Forecast API",
    description="API for time-series forecasting of weekly ex-farm chicken prices using AutoGluon.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

try:
    from utils.contract import handle_form
    app.post("/submit-contract")(handle_form)
except ImportError as e:
    print(f"Warning: Failed to load contract endpoints. {e}")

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
    return {"message": "Welcome to PutraHack API. Visit /docs for the Swagger UI.", "endpoints": ["/health", "/forecast"]}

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
def generate_forecast(target_date: str = None):
    """
    Triggers an 8-week forecast.
    Extracts the latest data, builds flat covariates for the horizon, and predicts it on the fly.
    If target_date is provided, the data is sliced up to that date (Backtesting mode).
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
            
        if target_date:
            t_date = pd.to_datetime(target_date)
            df = df[df['date'] <= t_date]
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
def simulate_contract(target_date: str = None):
    """
    XAI Backtesting Engine: Phase 2 + Phase 1 integration.
    Slices the ML dataset at the target_date, runs an 8-week predictive forward contract,
    and gathers the agentic historical news context for XAI evaluation.
    """
    if predictor is None:
        raise HTTPException(status_code=500, detail="AutoGluon Predictor is not loaded.")

    try:
        import time
        start_time = time.time()
        
        df_all = pd.read_csv(DATA_FILE)
        df_all['date'] = pd.to_datetime(df_all['date'])
        
        if target_date is None:
            unique_dates = df_all['date'].sort_values().unique()
            if len(unique_dates) > FORECAST_HORIZON:
                target_date = pd.to_datetime(unique_dates[-FORECAST_HORIZON - 1]).strftime('%Y-%m-%d')
            else:
                target_date = pd.to_datetime(unique_dates[-1]).strftime('%Y-%m-%d')

        print(f"[{time.time()-start_time:.2f}s] Starting simulation for target_date {target_date}")

        # 1. Parse target date and load historical dataset
        t_date = pd.to_datetime(target_date)
        df = df_all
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

@app.post("/submit-contract")
async def handle_form(
    seller_name: str = Form(...),
    buyer_name: str = Form(...),
    delivery_location: str = Form(...),
    qty: float = Form(...),
    price: float = Form(...),
    delivery_date: str = Form(...),
    payment_method: str = Form(...)
):
    # Retrieve the registration date
    reg_date = datetime.now().strftime("%d %B %Y")
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    
    # Construct PDF contents
    elements = [
        Paragraph("<b>SALES AND PURCHASE AGREEMENT (FORWARD CONTRACT)</b>", styles['Title']),
        Spacer(1, 10),
        Paragraph(f"<b>Registration Date:</b> {reg_date}", styles['Normal']),
        Spacer(1, 20),
        
        Paragraph(f"<b>Seller Information:</b> {seller_name}", styles['Normal']),
        Paragraph(f"<b>Buyer Information:</b> {buyer_name}", styles['Normal']),
        Spacer(1, 15),
        
        Paragraph(f"<b>Delivery Location:</b> {delivery_location}", styles['Normal']),
        Paragraph(f"<b>Delivery Date:</b> {delivery_date}", styles['Normal']),
        Paragraph(f"<b>Agreed Quantity:</b> {qty} kg", styles['Normal']),
        Paragraph(f"<b>Locked Price:</b> RM {price} per kg", styles['Normal']),
        Paragraph(f"<b>Payment Method:</b> {payment_method}", styles['Normal']),
        
        Spacer(1, 30),
        Paragraph("<b>TERMS & CONDITIONS:</b>", styles['Normal']),
        Paragraph("1. This price is fixed to hedge against feed cost volatility (e.g. Corn imports).", styles['Normal']),
        Paragraph("2. This document serves as a record for Agriculture Value Chain Finance (AVCF).", styles['Normal']),
        
        Spacer(1, 50),
        Paragraph("__________________________&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;__________________________", styles['Normal']),
        Paragraph("Seller Signature&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Buyer Signature", styles['Normal'])
    ]
    
    doc.build(elements)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer, 
        media_type="application/pdf", 
        headers={"Content-Disposition": f"attachment; filename=Forward_Contract_{seller_name}.pdf"}
    )

# New Dynamic Contract Endpoints

class ContractCreateReq(BaseModel):
    seller_name: str
    buyer_name: str
    delivery_location: str
    qty: float
    price: float
    delivery_date: str
    payment_method: str

class SignatureReq(BaseModel):
    signature_data: str # base64 canvas image
    party: str # "seller" or "buyer"

import openai

class NewsSummaryReq(BaseModel):
    title: str
    content: str

@app.post("/api/summarize-news")
def summarize_news(req: NewsSummaryReq):
    try:
        from openai import OpenAI
        local_client = OpenAI(
            base_url="http://127.0.0.1:52625/v1",
            api_key="flm",
            timeout=30.0
        )
        # We prompt the Local LLM to give a dense short summary
        response = local_client.chat.completions.create(
            model="llama3.2:1b",
            messages=[
                {"role": "system", "content": "You are a concise agricultural market analyst. Summarize the provided news title and excerpt into a single short sentence (max 10-12 words). Make it punchy."},
                {"role": "user", "content": f"Title: {req.title}\n\nContent: {req.content}"}
            ],
            temperature=0.5,
            max_tokens=30
        )
        summary = response.choices[0].message.content.strip()
        return {"summary": summary}
    except Exception as e:
        # Fallback to truncated title if API fails
        return {"summary": req.title[:60] + "..." if len(req.title) > 60 else req.title}


@app.post("/api/contracts")
def create_contract(data: ContractCreateReq, db: Session = Depends(get_db)):
    contract_id = str(uuid.uuid4())
    db_contract = DBContract(
        id=contract_id,
        seller_name=data.seller_name,
        buyer_name=data.buyer_name,
        delivery_location=data.delivery_location,
        qty=data.qty,
        price=data.price,
        delivery_date=data.delivery_date,
        payment_method=data.payment_method,
        status="PENDING_SIGNATURE",
        seller_signature=None,
        buyer_signature=None
    )
    db.add(db_contract)
    db.commit()
    db.refresh(db_contract)
    return {"contract_id": contract_id, "status": "success"}

@app.get("/api/contracts")
def list_contracts(
    party_name: Optional[str] = None,
    role: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(DBContract)

    if party_name and role == "farmer":
        query = query.filter(DBContract.seller_name == party_name)
    elif party_name and role == "middleman":
        query = query.filter(DBContract.buyer_name == party_name)
    elif party_name:
        query = query.filter((DBContract.seller_name == party_name) | (DBContract.buyer_name == party_name))

    contracts = query.order_by(DBContract.delivery_date.desc()).all()
    return {
        "status": "success",
        "count": len(contracts),
        "contracts": contracts,
    }

@app.get("/api/dashboard/summary")
def dashboard_summary(
    persona_name: str,
    role: str,
    district: str,
    capacity_kg: float,
    target_date: Optional[str] = None,
    db: Session = Depends(get_db)
):
    try:
        forecast_payload = generate_forecast(target_date=target_date)
        forecasts = forecast_payload.get("forecasts", [])
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unable to build dashboard forecast: {e}")

    if not forecasts:
        raise HTTPException(status_code=500, detail="No forecast points were returned.")

    first_point = forecasts[0]
    base_date = pd.to_datetime(target_date) if target_date else datetime.now()
    next_lock_date = pd.to_datetime(first_point["date"])
    next_lock_days = max(0, (next_lock_date - pd.to_datetime(base_date)).days)

    expected_revenue = round(float(capacity_kg) * float(first_point["median_forecast"]), 2)

    # Aggregate contracts by persona role.
    contract_query = db.query(DBContract)
    if role == "farmer":
        contract_query = contract_query.filter(DBContract.seller_name == persona_name)
    elif role == "middleman":
        contract_query = contract_query.filter(DBContract.buyer_name == persona_name)
    else:
        contract_query = contract_query.filter((DBContract.seller_name == persona_name) | (DBContract.buyer_name == persona_name))

    contracts = contract_query.all()
    status_counts = {
        "draft": sum(1 for c in contracts if c.status == "DRAFT"),
        "pending_signature": sum(1 for c in contracts if c.status == "PENDING_SIGNATURE"),
        "executed": sum(1 for c in contracts if c.status == "EXECUTED"),
    }

    # District-level cooperative signal from enriched farm dataset.
    nearby_friends = 0
    farm_data_path = "data/chicken_farms_enriched.csv"
    if os.path.exists(farm_data_path):
        farms_df = pd.read_csv(farm_data_path)
        district_df = farms_df[farms_df["District"] == district]
        unique_farms = set(str(name) for name in district_df["Farm Name"].dropna().tolist())
        if persona_name in unique_farms:
            unique_farms.remove(persona_name)
        nearby_friends = len(unique_farms)

    return {
        "status": "success",
        "persona": {
            "name": persona_name,
            "role": role,
            "district": district,
            "capacity_kg": capacity_kg,
        },
        "market": {
            "locked_price": first_point["median_forecast"],
            "safe_range_low": first_point["lower_10"],
            "safe_range_high": first_point["upper_90"],
            "next_lock_date": first_point["date"],
            "next_lock_days": next_lock_days,
            "expected_revenue": expected_revenue,
        },
        "contracts": {
            "total": len(contracts),
            "active": status_counts["pending_signature"],
            "draft": status_counts["draft"],
            "executed": status_counts["executed"],
        },
        "cooperative": {
            "friends_nearby": nearby_friends,
        },
        "meta": {
            "target_date": target_date,
            "forecast_horizon_weeks": FORECAST_HORIZON,
            "model_path": MODEL_BASE_DIR,
        }
    }

@app.get("/api/contracts/{contract_id}")
def get_contract(contract_id: str, db: Session = Depends(get_db)):
    contract = db.query(DBContract).filter(DBContract.id == contract_id).first()
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    return contract

@app.post("/api/contracts/{contract_id}/sign")
def sign_contract(contract_id: str, req: SignatureReq, db: Session = Depends(get_db)):
    contract = db.query(DBContract).filter(DBContract.id == contract_id).first()
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    
    if req.party == "seller":
        contract.seller_signature = req.signature_data
    else:
        contract.buyer_signature = req.signature_data
        
    if contract.seller_signature and contract.buyer_signature:
        contract.status = "EXECUTED"
        
    db.commit()
    return {"status": "success", "contract_status": contract.status}

@app.get("/api/contracts/{contract_id}/download")
def download_signed_contract(contract_id: str, db: Session = Depends(get_db)):
    contract = db.query(DBContract).filter(DBContract.id == contract_id).first()
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
        
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()

    elements = [
        Paragraph("<b>SALES AND PURCHASE AGREEMENT (FORWARD CONTRACT)</b>", styles['Title']),
        Spacer(1, 10),
        Paragraph(f"<b>Contract ID:</b> {contract.id}", styles['Normal']),
        Spacer(1, 20),
        
        Paragraph(f"<b>Seller Information:</b> {contract.seller_name}", styles['Normal']),
        Paragraph(f"<b>Buyer Information:</b> {contract.buyer_name}", styles['Normal']),
        Spacer(1, 15),
        
        Paragraph(f"<b>Delivery Location:</b> {contract.delivery_location}", styles['Normal']),
        Paragraph(f"<b>Delivery Date:</b> {contract.delivery_date}", styles['Normal']),
        Paragraph(f"<b>Agreed Quantity:</b> {contract.qty} kg", styles['Normal']),
        Paragraph(f"<b>Locked Price:</b> RM {contract.price} per kg", styles['Normal']),
        Paragraph(f"<b>Payment Method:</b> {contract.payment_method}", styles['Normal']),
        
        Spacer(1, 30),
        Paragraph("<b>TERMS & CONDITIONS:</b>", styles['Normal']),
        Paragraph("1. This price is fixed to hedge against feed cost volatility.", styles['Normal']),
        Paragraph("2. This document serves as a record for Agriculture Value Chain Finance (AVCF).", styles['Normal']),
        Spacer(1, 50),
    ]
    
    # Process signatures
    # For now, we only handle placing a placeholder to indicate it was signed digitally if present
    elements.append(Paragraph("<b>--- SIGNATURES ---</b>", styles['Normal']))
    Spacer(1, 10)
    
    seller_sig_text = "Signed Digitally by Seller" if contract.seller_signature else "Pending Seller Signature"
    buyer_sig_text = "Signed Digitally by Buyer" if contract.buyer_signature else "Pending Buyer Signature"
    out = f"<b>Seller:</b> {seller_sig_text} &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; <b>Buyer:</b> {buyer_sig_text}"
    elements.append(Paragraph(out, styles['Normal']))
    
    doc.build(elements)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer, 
        media_type="application/pdf", 
        headers={"Content-Disposition": f"attachment; filename=Signed_Contract_{contract_id}.pdf"}
    )


@app.get("/api/cooperatives/perak")
def get_perak_cooperatives():
    csv_path = "data/chicken_farms_perak.csv"
    if not os.path.exists(csv_path):
        return {"error": "Dataset not found"}
        
    df = pd.read_csv(csv_path)
    # Filter out missing DUNs
    df = df[df['DUN'] != 'Not Found']
    
    grouped = df.groupby('DUN')
    
    coops = []
    
    # We will deterministically generate weights based on the name length to keep it feeling consistent across refreshes
    for dun, group in grouped:
        members = group['Farm Name'].tolist()
        
        # Simulate kg
        total_kg = len(members) * 8500
        
        coops.append({
            "name": f"{dun} Alliance",
            "members": members,
            "totalKg": total_kg,
            "distance": "Within Assembly",
            "district": dun,
            "parlimen": str(group.iloc[0]['Parlimen'])
        })
        
    # Sort them by totalKg desc
    coops = sorted(coops, key=lambda x: x["totalKg"], reverse=True)
    
    return {"coopBlocks": coops}

if __name__ == "__main__":
    import uvicorn
    # uvicorn api:app --reload
    uvicorn.run(app, host="0.0.0.0", port=8000)

