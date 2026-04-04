import os
import glob
import json
from io import BytesIO
from pathlib import Path
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from autogluon.timeseries import TimeSeriesDataFrame, TimeSeriesPredictor
from datetime import datetime, timedelta
from typing import List, Optional
from uuid import uuid4

import psycopg2
from psycopg2.extras import Json, RealDictCursor
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

# Import our agentic backtesting news fetcher
try:
    from utils.news_fetcher import AgenticNewsFetcher
    from utils.xai_evaluator import XaiEvaluator
    from utils.cloud_ready.news_summarizer import summarize_news_blurb
except ImportError:
    AgenticNewsFetcher = None
    XaiEvaluator = None
    summarize_news_blurb = None

app = FastAPI(
    title="PutraHack Poultry Forecast API",
    description="API for time-series forecasting of weekly ex-farm chicken prices using AutoGluon.",
    version="1.0.0"
)

FARM_DATA_PATH = os.getenv("FARM_DATA_PATH", "src/data/farms.json")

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
KNOWN_COVARIATES = [
    "retail_price_rm",
    "wholesale_price_rm",
    "ex_farm_spread_rm",
    "corn_price_usd",
    "soybean_price_usd",
    "usd_myr_rate",
    "corn_price_myr",
    "soybean_price_myr",
]
SCENARIO_MULTIPLIERS = {
    "baseline": 1.0,
    "shock": 1.05,
    "recovery": 0.97,
}

CONTRACT_SEED_BLOCKS = [
    {
        "id": "block-a",
        "districts": ["Kerian", "Selama"],
        "target_volume": 50000,
        "current_volume": 35000,
        "desired_price": 4.20,
        "pickup_weeks": ["Week 42", "Week 43"],
        "status": "funding",
        "creator": "Leelim Poultry Enterprise",
        "terms": "Delivery to Ipoh collection point weekly.",
        "pledges": [
            {"farmer_name": "Leelim Poultry Enterprise", "amount": 15000, "pref_date": "Week 42"},
            {"farmer_name": "T&H Hightech Close House", "amount": 20000, "pref_date": "Week 43"},
        ],
        "bids": [],
        "markers": [{"lng": 100.46, "lat": 5.01}, {"lng": 100.69, "lat": 5.22}],
    },
    {
        "id": "block-b",
        "districts": ["Manjung"],
        "target_volume": 100000,
        "current_volume": 100000,
        "desired_price": 4.30,
        "pickup_weeks": ["Week 44"],
        "status": "bidding",
        "creator": "DLH Farm Sdn. Bhd",
        "terms": "Delivery direct to processing plant.",
        "pledges": [
            {"farmer_name": "DLH Farm Sdn. Bhd", "amount": 60000, "pref_date": "Week 44"},
            {"farmer_name": "Ng Kean Lee", "amount": 40000, "pref_date": "Week 44"},
        ],
        "bids": [
            {"middleman_name": "Best Broiler Traders Enterprise", "bid_price": 4.35, "status": "pending"},
            {"middleman_name": "Rahman Broiler Collection", "bid_price": 4.40, "status": "pending"},
        ],
        "markers": [{"lng": 100.66, "lat": 4.29}, {"lng": 100.69, "lat": 4.21}],
    },
    {
        "id": "block-c",
        "districts": ["Hilir Perak"],
        "target_volume": 40000,
        "current_volume": 40000,
        "desired_price": 4.40,
        "pickup_weeks": ["Week 45"],
        "status": "pending_signature",
        "creator": "Ng Kean Lee",
        "terms": "Standard Grade A Only, Farm-Gate Pickup",
        "pledges": [
            {"farmer_name": "Ng Kean Lee", "amount": 20000, "pref_date": "Week 45"},
            {"farmer_name": "T&H Hightech Close House", "amount": 20000, "pref_date": "Week 45"},
        ],
        "bids": [
            {"middleman_name": "Perak Independent Broiler Link Enterprise", "bid_price": 4.55, "status": "won"},
            {"middleman_name": "Heng Lim Trading", "bid_price": 4.45, "status": "lost"},
        ],
        "markers": [{"lng": 101.02, "lat": 4.00}, {"lng": 100.95, "lat": 3.98}],
    },
]

PERSONA_SEEDS = [
    {"name": "Leelim Poultry Enterprise", "role": "farmer", "district": "Kerian"},
    {"name": "Ng Kean Lee", "role": "farmer", "district": "Larut Dan Matang"},
    {"name": "DLH Farm Sdn. Bhd", "role": "farmer", "district": "Manjung"},
    {"name": "T&H Hightech Close House", "role": "farmer", "district": "Kerian"},
    {"name": "Rahman Broiler Collection", "role": "middleman", "district": "Kinta"},
    {"name": "Wong Ah Chai Poultry Trading", "role": "middleman", "district": "Kuala Kangsar"},
    {"name": "Siva Ayam Hidup Enterprise", "role": "middleman", "district": "Batang Padang"},
    {"name": "Perak Independent Broiler Link Enterprise", "role": "middleman", "district": "Larut Dan Matang"},
    {"name": "Best Broiler Traders Enterprise", "role": "middleman", "district": "Manjung"},
    {"name": "MK Broiler Aggregators Sdn Bhd", "role": "middleman", "district": "Batang Padang"},
    {"name": "Zaini Poultry Collection Enterprise", "role": "middleman", "district": "Kinta"},
    {"name": "Heng Lim Trading", "role": "middleman", "district": "Hilir Perak"},
]

# Load model globally (startup)
try:
    print(f"Loading latest AutoGluon model from: {MODEL_BASE_DIR}")
    predictor = TimeSeriesPredictor.load(MODEL_BASE_DIR)
except Exception as e:
    print(f"Warning: Failed to load predictor on startup. {e}")
    predictor = None


def _get_db_connection():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise HTTPException(status_code=500, detail="DATABASE_URL is not set.")
    return psycopg2.connect(db_url)


def _load_farm_addresses() -> dict:
    path = Path(FARM_DATA_PATH)
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except Exception:
        return {}

    addresses = {}
    for entry in data:
        if not isinstance(entry, dict):
            continue
        name = entry.get("Farm Name") or entry.get("FarmName") or entry.get("name") or entry.get("Name")
        address = (
            entry.get("Address")
            or entry.get("Farm Address")
            or entry.get("Location")
            or entry.get("Address 1")
        )
        if name:
            addresses[str(name).strip()] = str(address or "").strip()
    return addresses


def _get_contract_block_data(block_id: str) -> dict:
    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("select * from contract_blocks where id = %s", (block_id,))
                block = cur.fetchone()
                if not block:
                    raise HTTPException(status_code=404, detail="Block not found.")

                cur.execute("select * from contract_pledges where block_id = %s", (block_id,))
                pledges = cur.fetchall()

                cur.execute("select * from contract_bids where block_id = %s", (block_id,))
                bids = cur.fetchall()

                cur.execute(
                    """
                    select signer_name, role, signed_at
                    from contract_signatures
                    where block_id = %s
                    order by signed_at asc
                    """,
                    (block_id,),
                )
                signatures = cur.fetchall()
    finally:
        conn.close()

    return {
        "block": block,
        "pledges": pledges,
        "bids": bids,
        "signatures": signatures,
    }


def _build_contract_pdf(block: dict, pledges: list, bids: list, signatures: list) -> BytesIO:
    styles = getSampleStyleSheet()
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)

    winning_bid = next((bid for bid in bids if bid.get("status") == "won"), None)
    winning_price = winning_bid.get("bid_price") if winning_bid else None
    winning_middleman = winning_bid.get("middleman_name") if winning_bid else ""

    addresses = _load_farm_addresses()
    elements = [
        Paragraph("<b>COOPERATIVE CONTRACT SUMMARY</b>", styles["Title"]),
        Spacer(1, 10),
        Paragraph(f"<b>Contract ID:</b> {block.get('id')}", styles["Normal"]),
        Paragraph(f"<b>Status:</b> {block.get('status')}", styles["Normal"]),
        Paragraph(f"<b>Districts:</b> {', '.join(block.get('districts') or [])}", styles["Normal"]),
        Paragraph(f"<b>Pickup Weeks:</b> {', '.join(block.get('pickup_weeks') or [])}", styles["Normal"]),
        Spacer(1, 10),
        Paragraph(f"<b>Target Volume:</b> {block.get('target_volume')} kg", styles["Normal"]),
        Paragraph(f"<b>Current Volume:</b> {block.get('current_volume')} kg", styles["Normal"]),
        Paragraph(f"<b>Desired Price:</b> RM {block.get('desired_price')} / kg", styles["Normal"]),
        Paragraph(
            f"<b>Winning Price:</b> RM {winning_price} / kg" if winning_price is not None else "<b>Winning Price:</b> --",
            styles["Normal"],
        ),
        Paragraph(f"<b>Winning Buyer:</b> {winning_middleman or '--'}", styles["Normal"]),
        Spacer(1, 12),
        Paragraph(f"<b>Terms:</b> {block.get('terms')}", styles["Normal"]),
        Spacer(1, 16),
        Paragraph("<b>Participating Farmers</b>", styles["Heading3"]),
    ]

    farmer_rows = [["Farmer", "Pledged (kg)", "Address"]]
    for pledge in pledges:
        farmer_name = pledge.get("farmer_name")
        address = addresses.get(farmer_name, "Address unavailable")
        farmer_rows.append([
            farmer_name,
            str(pledge.get("amount")),
            address or "Address unavailable",
        ])
    farmer_table = Table(farmer_rows, colWidths=[180, 90, 250])
    farmer_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ]
        )
    )
    elements.append(farmer_table)
    elements.append(Spacer(1, 16))

    elements.append(Paragraph("<b>Signatures</b>", styles["Heading3"]))
    signature_rows = [["Signer", "Role", "Signed At"]]
    for signer in signatures:
        signed_at = signer.get("signed_at")
        signed_at_text = signed_at.strftime("%Y-%m-%d %H:%M") if signed_at else "--"
        signature_rows.append([
            signer.get("signer_name"),
            signer.get("role"),
            signed_at_text,
        ])
    signature_table = Table(signature_rows, colWidths=[220, 100, 200])
    signature_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ]
        )
    )
    elements.append(signature_table)

    doc.build(elements)
    buffer.seek(0)
    return buffer


def _init_contract_tables():
    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    create table if not exists personas (
                        id uuid primary key,
                        name text unique not null,
                        role text not null,
                        district text,
                        created_at timestamptz default now()
                    )
                    """
                )
                cur.execute(
                    """
                    create table if not exists contract_blocks (
                        id text primary key,
                        districts jsonb not null,
                        target_volume integer not null,
                        current_volume integer not null,
                        desired_price numeric not null,
                        pickup_weeks jsonb not null,
                        status text not null,
                        creator text not null,
                        terms text not null,
                        markers jsonb not null,
                        created_at timestamptz default now()
                    )
                    """
                )
                cur.execute(
                    """
                    create table if not exists contract_pledges (
                        id uuid primary key,
                        block_id text references contract_blocks(id) on delete cascade,
                        farmer_name text not null,
                        amount integer not null,
                        pref_date text not null,
                        created_at timestamptz default now()
                    )
                    """
                )
                cur.execute(
                    """
                    create table if not exists contract_bids (
                        id uuid primary key,
                        block_id text references contract_blocks(id) on delete cascade,
                        middleman_name text not null,
                        bid_price numeric not null,
                        status text not null,
                        created_at timestamptz default now()
                    )
                    """
                )
                cur.execute(
                    """
                    create table if not exists contract_signatures (
                        id uuid primary key,
                        block_id text references contract_blocks(id) on delete cascade,
                        signer_name text not null,
                        role text not null,
                        signed_at timestamptz default now()
                    )
                    """
                )
                cur.execute(
                    """
                    alter table contract_signatures
                    add column if not exists signature_data text
                    """
                )
                cur.execute(
                    """
                    create unique index if not exists contract_signatures_unique
                    on contract_signatures (block_id, signer_name)
                    """
                )
                cur.execute(
                    """
                    create index if not exists contract_signatures_block
                    on contract_signatures (block_id)
                    """
                )
                cur.execute(
                    """
                    create table if not exists market_insights_cache (
                        id uuid primary key,
                        target_date date not null,
                        mode text not null,
                        market_context_hash text not null,
                        market_context text not null,
                        summary text not null,
                        raw_payload jsonb,
                        created_at timestamptz default now()
                    )
                    """
                )
                cur.execute(
                    """
                    create unique index if not exists market_insights_cache_key
                    on market_insights_cache (target_date, mode, market_context_hash)
                    """
                )
                should_seed_personas = os.getenv("SEED_PERSONAS", "true").lower() == "true"
                if should_seed_personas:
                    cur.execute("select count(*) from personas")
                    has_personas = cur.fetchone()[0] > 0
                    if not has_personas:
                        for persona in PERSONA_SEEDS:
                            cur.execute(
                                """
                                insert into personas (id, name, role, district)
                                values (%s, %s, %s, %s)
                                """,
                                (uuid4(), persona["name"], persona["role"], persona["district"]),
                            )

                should_seed = os.getenv("SEED_CONTRACTS", "true").lower() == "true"
                if should_seed:
                    cur.execute("select count(*) from contract_blocks")
                    has_rows = cur.fetchone()[0] > 0
                    if not has_rows:
                        for block in CONTRACT_SEED_BLOCKS:
                            cur.execute(
                                """
                                insert into contract_blocks
                                    (id, districts, target_volume, current_volume, desired_price, pickup_weeks,
                                     status, creator, terms, markers)
                                values
                                    (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                                """
                                ,
                                (
                                    block["id"],
                                    Json(block["districts"]),
                                    block["target_volume"],
                                    block["current_volume"],
                                    block["desired_price"],
                                    Json(block["pickup_weeks"]),
                                    block["status"],
                                    block["creator"],
                                    block["terms"],
                                    Json(block["markers"]),
                                ),
                            )
                            for pledge in block.get("pledges", []):
                                cur.execute(
                                    """
                                    insert into contract_pledges
                                        (id, block_id, farmer_name, amount, pref_date)
                                    values
                                        (%s, %s, %s, %s, %s)
                                    """
                                    ,
                                    (
                                        uuid4(),
                                        block["id"],
                                        pledge["farmer_name"],
                                        pledge["amount"],
                                        pledge["pref_date"],
                                    ),
                                )
                            for bid in block.get("bids", []):
                                cur.execute(
                                    """
                                    insert into contract_bids
                                        (id, block_id, middleman_name, bid_price, status)
                                    values
                                        (%s, %s, %s, %s, %s)
                                    """
                                    ,
                                    (
                                        uuid4(),
                                        block["id"],
                                        bid["middleman_name"],
                                        bid["bid_price"],
                                        bid["status"],
                                    ),
                                )
    finally:
        conn.close()


@app.on_event("startup")
def _startup_contracts():
    try:
        _init_contract_tables()
    except HTTPException as exc:
        print(f"Contract storage disabled: {exc.detail}")
    except Exception as exc:
        print(f"Contract storage init failed: {exc}")


class PledgeInput(BaseModel):
    farmer_name: str
    amount: int
    pref_date: str


class BidInput(BaseModel):
    middleman_name: str
    bid_price: float
    status: Optional[str] = "pending"


class PersonaCreate(BaseModel):
    name: str
    role: str
    district: Optional[str] = None


class BlockCreate(BaseModel):
    districts: List[str]
    target_volume: int
    current_volume: int
    desired_price: float
    pickup_weeks: List[str]
    creator: str
    terms: str
    markers: List[dict]
    pledges: Optional[List[PledgeInput]] = None


class PledgeCreate(BaseModel):
    block_id: str
    farmer_name: str
    amount: int
    pref_date: str
    confirm_mismatch: Optional[bool] = False


class BidCreate(BaseModel):
    block_id: str
    middleman_name: str
    bid_price: float
    status: Optional[str] = "pending"
    confirm_mismatch: Optional[bool] = False


class SignatureCreate(BaseModel):
    block_id: str
    signer_name: str
    role: Optional[str] = None


class NewsSummaryRequest(BaseModel):
    title: str
    content: Optional[str] = ""


def _format_block(row: dict, pledges_by_block: dict, bids_by_block: dict) -> dict:
    block_id = row["id"]
    return {
        "id": block_id,
        "districts": row["districts"],
        "targetVolume": row["target_volume"],
        "currentVolume": row["current_volume"],
        "desiredPrice": float(row["desired_price"]),
        "pickupWeeks": row["pickup_weeks"],
        "status": row["status"],
        "creator": row["creator"],
        "terms": row["terms"],
        "markers": row["markers"],
        "pledges": pledges_by_block.get(block_id, []),
        "bids": bids_by_block.get(block_id, []),
    }


def _fetch_contract_blocks() -> List[dict]:
    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("select * from contract_blocks order by created_at desc")
                blocks = cur.fetchall()
                cur.execute("select * from contract_pledges")
                pledges = cur.fetchall()
                cur.execute("select * from contract_bids")
                bids = cur.fetchall()

        pledges_by_block = {}
        for pledge in pledges:
            pledges_by_block.setdefault(pledge["block_id"], []).append(
                {
                    "farmerName": pledge["farmer_name"],
                    "amount": pledge["amount"],
                    "prefDate": pledge["pref_date"],
                }
            )

        bids_by_block = {}
        for bid in bids:
            bids_by_block.setdefault(bid["block_id"], []).append(
                {
                    "middlemanName": bid["middleman_name"],
                    "bidPrice": float(bid["bid_price"]),
                    "status": bid["status"],
                }
            )

        return [_format_block(row, pledges_by_block, bids_by_block) for row in blocks]
    finally:
        conn.close()


def _require_persona(name: str, role: str) -> None:
    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "select 1 from personas where name = %s and role = %s",
                    (name, role),
                )
                if not cur.fetchone():
                    raise HTTPException(
                        status_code=400,
                        detail=f"Persona '{name}' with role '{role}' does not exist.",
                    )
    finally:
        conn.close()


def _ensure_persona_and_get_district(cur, name: str, role: str) -> Optional[str]:
    cur.execute(
        "select district from personas where name = %s and role = %s",
        (name, role),
    )
    row = cur.fetchone()
    if not row:
        raise HTTPException(
            status_code=400,
            detail=f"Persona '{name}' with role '{role}' does not exist.",
        )
    return row[0]


def _get_required_signers(cur, block_id: str) -> dict:
    cur.execute(
        "select status from contract_blocks where id = %s",
        (block_id,),
    )
    block_row = cur.fetchone()
    if not block_row:
        raise HTTPException(status_code=404, detail="Block not found.")
    if block_row[0] != "pending_signature":
        raise HTTPException(status_code=400, detail="Block is not pending signature.")

    cur.execute(
        "select farmer_name from contract_pledges where block_id = %s",
        (block_id,),
    )
    farmer_names = [row[0] for row in cur.fetchall()]

    cur.execute(
        "select middleman_name from contract_bids where block_id = %s and status = 'won'",
        (block_id,),
    )
    bidder_row = cur.fetchone()
    middleman_name = bidder_row[0] if bidder_row else None

    if not middleman_name:
        raise HTTPException(status_code=400, detail="Winning bidder not found for this block.")

    return {
        "farmer_names": sorted(set(farmer_names)),
        "middleman_name": middleman_name,
    }


@app.post("/api/summarize-news")
def summarize_news(payload: NewsSummaryRequest):
    if summarize_news_blurb is None:
        raise HTTPException(status_code=500, detail="News summarizer is unavailable.")
    summary = summarize_news_blurb(payload.title, payload.content or "")
    return {"summary": summary}


def _apply_feed_shock(covariates: dict, multiplier: float) -> dict:
    updated = covariates.copy()
    for key in ("corn_price_usd", "soybean_price_usd", "corn_price_myr", "soybean_price_myr"):
        if key in updated and pd.notna(updated[key]):
            updated[key] = updated[key] * multiplier
    return updated


def _compute_cop(corn_price_myr: float, soybean_price_myr: float) -> float:
    if pd.isna(corn_price_myr) or pd.isna(soybean_price_myr):
        return None
    corn_rm_kg = (corn_price_myr / 100) / 25.40
    soy_rm_kg = (soybean_price_myr / 100) / 27.22
    feed_kg_chicken = (corn_rm_kg * 1.6 * 0.60) + (soy_rm_kg * 1.6 * 0.20)
    total_cop = (feed_kg_chicken * 1.30) / 0.66
    return round(total_cop, 2)


def _build_future_covariates(past_df: pd.DataFrame, horizon: int, scenario: str) -> pd.DataFrame:
    multiplier = SCENARIO_MULTIPLIERS.get(scenario, 1.0)
    future_covariates_list = []
    for item_id, group in past_df.groupby("item_id"):
        last_date = group["date"].max()
        last_covariates = group.iloc[-1][KNOWN_COVARIATES].to_dict()
        last_covariates = _apply_feed_shock(last_covariates, multiplier)

        future_dates = pd.date_range(
            start=last_date + pd.DateOffset(weeks=1),
            periods=horizon,
            freq="W-MON",
        )

        for f_date in future_dates:
            row = {"item_id": item_id, "timestamp": f_date}
            row.update(last_covariates)
            row["cop"] = _compute_cop(row.get("corn_price_myr"), row.get("soybean_price_myr"))
            future_covariates_list.append(row)

    return pd.DataFrame(future_covariates_list)


def _build_known_covariates_ts(covariates_df: pd.DataFrame) -> TimeSeriesDataFrame:
    return TimeSeriesDataFrame.from_data_frame(
        covariates_df,
        id_column="item_id",
        timestamp_column="timestamp",
    )


def _compute_conformal_q(df: pd.DataFrame) -> float:
    hist_sigma = df["ex_farm_price_rm"].std()
    hist_floor = round(hist_sigma * 0.8, 4) if pd.notna(hist_sigma) else 0.0

    if df["date"].nunique() < FORECAST_HORIZON * 2:
        return hist_floor

    last_date = df["date"].max()
    cutoff = last_date - pd.DateOffset(weeks=FORECAST_HORIZON)
    train_df = df[df["date"] <= cutoff].sort_values(by=["item_id", "date"])
    actual_df = df[(df["date"] > cutoff) & (df["date"] <= last_date)].sort_values(by=["item_id", "date"])

    if train_df.empty or actual_df.empty:
        return hist_floor

    ts_train = TimeSeriesDataFrame.from_data_frame(
        train_df,
        id_column="item_id",
        timestamp_column="date",
    )

    covariates_df = actual_df[["item_id", "date"] + KNOWN_COVARIATES].rename(columns={"date": "timestamp"})
    known_covariates_ts = _build_known_covariates_ts(covariates_df)

    predictions = predictor.predict(
        ts_train,
        known_covariates=known_covariates_ts,
        model="TemporalFusionTransformer",
    )

    pred_reset = predictions.reset_index()
    pred_reset["date"] = pred_reset["timestamp"].dt.strftime("%Y-%m-%d")

    actual_copy = actual_df.copy()
    actual_copy["date"] = actual_copy["date"].dt.strftime("%Y-%m-%d")
    merged = pred_reset.merge(
        actual_copy[["item_id", "date", "ex_farm_price_rm"]],
        on=["item_id", "date"],
        how="inner",
    )

    if merged.empty:
        return hist_floor

    median_col = "median" if "median" in merged.columns else "0.5"
    if median_col not in merged.columns:
        return hist_floor

    residuals = (merged["ex_farm_price_rm"] - merged[median_col]).abs()
    q = residuals.quantile(0.9)
    q_value = float(round(q, 4)) if pd.notna(q) else 0.0
    return max(q_value, hist_floor)


def _format_forecast(predictions, covariates_df: pd.DataFrame, q: float, asymmetry_alert: bool):
    pred_reset = predictions.reset_index()
    pred_reset["date"] = pred_reset["timestamp"].dt.strftime("%Y-%m-%d")

    cop_by_date = {}
    if "cop" in covariates_df.columns:
        for _, row in covariates_df.iterrows():
            date_key = row["timestamp"].strftime("%Y-%m-%d")
            cop_by_date[date_key] = row.get("cop")

    results = []
    for _, row in pred_reset.iterrows():
        median_value = row.get("median", row.get("0.5", 0))
        lower_10 = row.get("0.1", 0)
        upper_90 = row.get("0.9", 0)
        cop_value = cop_by_date.get(row["date"])
        profitability_zone = None
        if cop_value is not None:
            if round(median_value, 2) < cop_value:
                profitability_zone = "CRITICAL"
            elif asymmetry_alert:
                profitability_zone = "SQUEEZED"
            elif round(median_value, 2) < (cop_value * 1.1):
                profitability_zone = "THIN"
            else:
                profitability_zone = "OPTIMAL"

        result_dict = {
            "date": row["date"],
            "median_forecast": round(median_value, 2),
            "lower_10": round(lower_10, 2),
            "upper_90": round(upper_90, 2),
            "risk_lower": round(median_value - q, 2),
            "risk_upper": round(median_value + q, 2),
            "cop": cop_value,
            "profitability_zone": profitability_zone,
        }
        results.append(result_dict)

    return results


def _apply_scenario_sensitivity(results: list, scenario_name: str) -> list:
    multiplier = 1.0
    if scenario_name == "shock":
        multiplier = 1.02
    elif scenario_name == "recovery":
        multiplier = 0.98

    if multiplier == 1.0:
        return results

    adjusted = []
    for row in results:
        row_copy = row.copy()
        if row_copy.get("median_forecast") is not None:
            row_copy["median_forecast"] = round(row_copy["median_forecast"] * multiplier, 2)
        adjusted.append(row_copy)
    return adjusted


def _compute_asymmetry_alert(df: pd.DataFrame) -> dict:
    if df.empty:
        return {"asymmetry_alert": False, "avg_spread": None, "current_spread": None}

    df_sorted = df.sort_values(by=["item_id", "date"])
    recent = df_sorted.tail(12).copy()
    if recent.empty:
        return {"asymmetry_alert": False, "avg_spread": None, "current_spread": None}

    recent["spread"] = recent["retail_price_rm"] - recent["ex_farm_price_rm"]
    avg_spread = recent["spread"].mean()
    current_spread = recent["spread"].iloc[-1]
    return {
        "asymmetry_alert": bool(current_spread > avg_spread) if pd.notna(avg_spread) else False,
        "avg_spread": round(avg_spread, 4) if pd.notna(avg_spread) else None,
        "current_spread": round(current_spread, 4) if pd.notna(current_spread) else None,
    }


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


@app.get("/contracts/blocks")
def list_contract_blocks():
    return {"blocks": _fetch_contract_blocks()}


@app.get("/personas")
def list_personas():
    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("select name, role, district, created_at from personas order by created_at desc")
                rows = cur.fetchall()
        return {"personas": rows}
    finally:
        conn.close()


@app.post("/personas")
def create_persona(payload: PersonaCreate):
    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    insert into personas (id, name, role, district)
                    values (%s, %s, %s, %s)
                    on conflict (name)
                    do update set role = excluded.role, district = excluded.district
                    returning name, role, district
                    """,
                    (uuid4(), payload.name, payload.role, payload.district),
                )
                row = cur.fetchone()
        return {"persona": row}
    finally:
        conn.close()


@app.post("/contracts/blocks")
def create_contract_block(payload: BlockCreate):
    try:
        block_id = f"block-{uuid4().hex[:8]}"
        pledges = payload.pledges or []
        current_volume = payload.current_volume
        if pledges:
            current_volume = sum(p.amount for p in pledges)
        status = "bidding" if current_volume >= payload.target_volume else "funding"

        conn = _get_db_connection()
        try:
            with conn:
                with conn.cursor() as cur:
                    creator_district = _ensure_persona_and_get_district(cur, payload.creator, "farmer")
                    cur.execute(
                        "select 1 from contract_blocks where creator = %s",
                        (payload.creator,),
                    )
                    if cur.fetchone():
                        raise HTTPException(
                            status_code=400,
                            detail=f"{payload.creator} already has a cooperative offer.",
                        )
                    districts = list(payload.districts or [])
                    if creator_district and creator_district not in districts:
                        districts.append(creator_district)
                    cur.execute(
                        """
                        insert into contract_blocks
                            (id, districts, target_volume, current_volume, desired_price, pickup_weeks,
                             status, creator, terms, markers)
                        values
                            (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """
                        ,
                        (
                            block_id,
                            Json(districts),
                            payload.target_volume,
                            current_volume,
                            payload.desired_price,
                            Json(payload.pickup_weeks),
                            status,
                            payload.creator,
                            payload.terms,
                            Json(payload.markers),
                        ),
                    )
                    for pledge in pledges:
                        cur.execute(
                            """
                            insert into contract_pledges
                                (id, block_id, farmer_name, amount, pref_date)
                            values
                                (%s, %s, %s, %s, %s)
                            """
                            ,
                            (
                                uuid4(),
                                block_id,
                                pledge.farmer_name,
                                pledge.amount,
                                pledge.pref_date,
                            ),
                        )
            return {"block_id": block_id}
        finally:
            conn.close()
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in create_contract_block: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/contracts/pledges")
def create_contract_pledge(payload: PledgeCreate):
    try:
        conn = _get_db_connection()
        try:
            with conn:
                with conn.cursor() as cur:
                    farmer_district = _ensure_persona_and_get_district(cur, payload.farmer_name, "farmer")
                    cur.execute(
                        "select target_volume, current_volume, districts from contract_blocks where id = %s",
                        (payload.block_id,),
                    )
                    row = cur.fetchone()
                    if not row:
                        raise HTTPException(status_code=404, detail="Block not found.")

                    target_volume, current_volume, districts = row
                    districts = list(districts or [])
                    if farmer_district and farmer_district not in districts and not payload.confirm_mismatch:
                        raise HTTPException(
                            status_code=409,
                            detail=(
                                f"Farmer district '{farmer_district}' is outside this block's districts. "
                                "Confirm to proceed."
                            ),
                        )
                    new_volume = current_volume + payload.amount
                    status = "bidding" if new_volume >= target_volume else "funding"
                    if farmer_district and farmer_district not in districts:
                        districts.append(farmer_district)
                        cur.execute(
                            "update contract_blocks set districts = %s where id = %s",
                            (Json(districts), payload.block_id),
                        )

                    cur.execute(
                        "update contract_blocks set current_volume = %s, status = %s where id = %s",
                        (new_volume, status, payload.block_id),
                    )
                    cur.execute(
                        """
                        insert into contract_pledges
                            (id, block_id, farmer_name, amount, pref_date)
                        values
                            (%s, %s, %s, %s, %s)
                        """
                        ,
                        (
                            str(uuid4()), # cast to str to be safe
                            payload.block_id,
                            payload.farmer_name,
                            payload.amount,
                            payload.pref_date,
                        ),
                    )
            return {"status": "ok"}
        finally:
            conn.close()
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in create_contract_pledge: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/contracts/bids")
def create_contract_bid(payload: BidCreate):
    try:
        conn = _get_db_connection()
        try:
            with conn:
                with conn.cursor() as cur:
                    _ensure_persona_and_get_district(cur, payload.middleman_name, "middleman")
                    cur.execute(
                        "select id, districts from contract_blocks where id = %s",
                        (payload.block_id,),
                    )
                    row = cur.fetchone()
                    if not row:
                        raise HTTPException(status_code=404, detail="Block not found.")

                    _, districts = row
                    middleman_district = _ensure_persona_and_get_district(cur, payload.middleman_name, "middleman")
                    districts = list(districts or [])
                    if middleman_district and middleman_district not in districts and not payload.confirm_mismatch:
                        raise HTTPException(
                            status_code=409,
                            detail=(
                                f"Middleman district '{middleman_district}' is outside this block's districts. "
                                "Confirm to proceed."
                            ),
                        )

                    cur.execute(
                        "select 1 from contract_bids where block_id = %s and middleman_name = %s",
                        (payload.block_id, payload.middleman_name),
                    )
                    if cur.fetchone():
                        raise HTTPException(
                            status_code=400,
                            detail=f"{payload.middleman_name} already placed a bid for this block.",
                        )

                    cur.execute(
                        """
                        insert into contract_bids
                            (id, block_id, middleman_name, bid_price, status)
                        values
                            (%s, %s, %s, %s, %s)
                        """
                        ,
                        (
                            str(uuid4()),
                            payload.block_id,
                            payload.middleman_name,
                            payload.bid_price,
                            payload.status or "pending",
                        ),
                    )
            return {"status": "ok"}
        finally:
            conn.close()
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in create_contract_bid: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/contracts/signatures")
def list_contract_signatures(block_id: str):
    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    select signer_name, role, signed_at
                    from contract_signatures
                    where block_id = %s
                    order by signed_at asc
                    """,
                    (block_id,),
                )
                rows = cur.fetchall()
        return {"signatures": rows}
    finally:
        conn.close()


@app.get("/contracts/signatures/status")
def get_signature_status(block_id: str, signer_name: str):
    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    select 1
                    from contract_signatures
                    where block_id = %s and signer_name = %s
                    """,
                    (block_id, signer_name),
                )
                has_signed = cur.fetchone() is not None
        return {"block_id": block_id, "signer_name": signer_name, "has_signed": has_signed}
    finally:
        conn.close()


@app.post("/contracts/signatures")
def create_contract_signature(payload: SignatureCreate):
    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                required = _get_required_signers(cur, payload.block_id)
                farmer_names = required["farmer_names"]
                middleman_name = required["middleman_name"]

                is_farmer = payload.signer_name in farmer_names
                is_middleman = payload.signer_name == middleman_name
                if not (is_farmer or is_middleman):
                    raise HTTPException(status_code=400, detail="Signer is not eligible for this block.")

                signer_role = (payload.role or "").lower()
                if not signer_role:
                    signer_role = "farmer" if is_farmer else "middleman"
                if signer_role not in {"farmer", "middleman"}:
                    raise HTTPException(status_code=400, detail="Role must be 'farmer' or 'middleman'.")
                if is_farmer and signer_role != "farmer":
                    raise HTTPException(status_code=400, detail="Signer role does not match farmer.")
                if is_middleman and signer_role != "middleman":
                    raise HTTPException(status_code=400, detail="Signer role does not match middleman.")

                cur.execute(
                    "select 1 from contract_signatures where block_id = %s and signer_name = %s",
                    (payload.block_id, payload.signer_name),
                )
                if cur.fetchone():
                    raise HTTPException(status_code=400, detail="Signature already recorded.")

                cur.execute(
                    """
                    insert into contract_signatures
                        (id, block_id, signer_name, role)
                    values
                        (%s, %s, %s, %s)
                    """,
                    (uuid4(), payload.block_id, payload.signer_name, signer_role),
                )
        return {"status": "ok"}
    finally:
        conn.close()


@app.post("/contracts/blocks/{block_id}/finalize")
def finalize_contract_block(block_id: str):
    conn = _get_db_connection()
    try:
        with conn:
            with conn.cursor() as cur:
                required = _get_required_signers(cur, block_id)
                required_signers = set(required["farmer_names"] + [required["middleman_name"]])

                cur.execute(
                    "select signer_name from contract_signatures where block_id = %s",
                    (block_id,),
                )
                signed_names = {row[0] for row in cur.fetchall()}

                missing = sorted(required_signers - signed_names)
                if missing:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Missing signatures: {', '.join(missing)}",
                    )

                cur.execute(
                    "delete from contract_signatures where block_id = %s",
                    (block_id,),
                )
                cur.execute(
                    "update contract_blocks set status = 'closed' where id = %s",
                    (block_id,),
                )
        return {"status": "ok"}
    finally:
        conn.close()


@app.get("/contracts/blocks/{block_id}/pdf")
def download_contract_pdf(block_id: str):
    data = _get_contract_block_data(block_id)
    block = data["block"]
    bids = data["bids"]
    pledges = data["pledges"]
    signatures = data["signatures"]

    winning_bid = next((bid for bid in bids if bid.get("status") == "won"), None)
    if not winning_bid:
        raise HTTPException(status_code=400, detail="Winning bid not found for this block.")

    buffer = _build_contract_pdf(block, pledges, bids, signatures)
    filename = f"contract_{block_id}.pdf"
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )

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
        
        conformal_q = _compute_conformal_q(df)
        asymmetry = _compute_asymmetry_alert(df)

        scenario_results = []
        for scenario_name in SCENARIO_MULTIPLIERS.keys():
            covariates_df = _build_future_covariates(df, FORECAST_HORIZON, scenario_name)
            known_covariates_ts = _build_known_covariates_ts(covariates_df)

            predictions = predictor.predict(
                ts_data,
                known_covariates=known_covariates_ts,
                model="TemporalFusionTransformer",
            )

            scenario_results.append({
                "scenario": scenario_name,
                "forecasts": _apply_scenario_sensitivity(
                    _format_forecast(predictions, covariates_df, conformal_q, asymmetry["asymmetry_alert"]),
                    scenario_name,
                ),
            })
            
        return {
            "status": "success",
            "model_path": MODEL_BASE_DIR,
            "forecast_horizon_weeks": FORECAST_HORIZON,
            "conformal_q": conformal_q,
            "asymmetry_alert": asymmetry["asymmetry_alert"],
            "asymmetry_avg_spread": asymmetry["avg_spread"],
            "asymmetry_current_spread": asymmetry["current_spread"],
            "scenario_forecasts": scenario_results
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
        conformal_q = _compute_conformal_q(past_df)
        asymmetry = _compute_asymmetry_alert(past_df)

        print(f"[{time.time()-start_time:.2f}s] Running AutoGluon Predictor (TemporalFusionTransformer)...")
        scenario_results = []
        baseline_forecast_results = []
        for scenario_name in SCENARIO_MULTIPLIERS.keys():
            covariates_df = _build_future_covariates(past_df, FORECAST_HORIZON, scenario_name)
            known_covariates_ts = _build_known_covariates_ts(covariates_df)
            predictions = predictor.predict(
                ts_data,
                known_covariates=known_covariates_ts,
                model="TemporalFusionTransformer",
            )
            formatted = _apply_scenario_sensitivity(
                _format_forecast(predictions, covariates_df, conformal_q, asymmetry["asymmetry_alert"]),
                scenario_name,
            )
            if scenario_name == "baseline":
                baseline_forecast_results = formatted
            scenario_results.append({
                "scenario": scenario_name,
                "forecasts": formatted,
            })
        print(f"[{time.time()-start_time:.2f}s] AutoGluon prediction completed.")
            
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
            model_forecast=baseline_forecast_results,
            ground_truth=ground_truth,
            style="paragraph"
        )
        strategic_evaluation_bullets = xai_agent.evaluate_contract(
            target_date=target_date,
            prior_news_summary=prior_summary_text,
            reality_news_summary=reality_summary_text,
            model_forecast=baseline_forecast_results,
            ground_truth=ground_truth,
            style="bullets"
        )
        print(f"[{time.time()-start_time:.2f}s] XaiEvaluator testing completed.")

        # Synthesize the final payload!
        return {
            "status": "success",
            "simulation_date": target_date,
            "dynamic_context_generated": dynamic_market_context,
            "agentic_prior_news": prior_news,
            "agentic_reality_news": reality_news,
            "model_forecast": baseline_forecast_results,
            "scenario_forecasts": scenario_results,
            "ground_truth_reality": ground_truth,
            "xai_strategic_evaluation": strategic_evaluation,
            "xai_strategic_evaluation_bullets": strategic_evaluation_bullets,
            "conformal_q": conformal_q,
            "asymmetry_alert": asymmetry["asymmetry_alert"],
            "asymmetry_avg_spread": asymmetry["avg_spread"],
            "asymmetry_current_spread": asymmetry["current_spread"],
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    # uvicorn api:app --reload
    uvicorn.run(app, host="0.0.0.0", port=8000)
