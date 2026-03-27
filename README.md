# FreshTrace MY

Safeguarding the nation's essential food supply chain with traceability and transparency.

A cloud-ready backend system powered by Google Gemini LLM, designed for Coolify deployment with automated contract analysis, market intelligence, and supply chain optimization.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Git
- Virtual environment (venv, conda, etc.)

### 1. Clone and Setup Environment

```bash
# Clone repository
git clone https://github.com/zj-noisseur/FreshTrace-MY.git
cd FreshTrace-MY

# Switch to backend branch (Coolify-ready)
git switch backend

# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\activate  # Windows
source .venv/bin/activate  # macOS/Linux
```

### 2. Configure Environment Variables

The repository includes `.env` with required API keys:

```bash
# Keys already present in .env (team/private repo):
GOOGLE_MAPS_API_KEY       # Google Maps API
MAPBOX_API_KEY            # Mapbox for visualization
GEMINI_API_KEY            # Google Gemini LLM (cloud-ready)
FIRECRAWL_API_KEY         # Web scraping for news
NEWSAPI_AI_KEY            # News aggregation API
```

For new team members: Copy `.env.example` and fill in your keys:
```bash
cp .env.example .env
# Edit .env with your API credentials
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the Backend API

```bash
# Development server
python api.py

# Or with uvicorn (recommended)
uvicorn api:app --reload --port 3000
```

The API will be available at `http://localhost:3000`

---

## 📁 Project Structure

### Backend Core
- **`api.py`** - FastAPI application with contract and dashboard endpoints
- **`utils/`** - Utility modules for data processing and ETL:
  - **`cloud_ready/`** - Cloud-deployed modules using Google Gemini:
    - `news_fetcher.py` - Agentic news aggregation with Firecrawl
    - `news_summarizer.py` - AI-powered news summarization
    - `xai_evaluator.py` - Contract XAI analysis and evaluation
  - `master_etl_week.py` - Weekly data ETL pipeline
  - `master_etl.py` - Full ETL workflow
  - Supporting modules: `farms.py`, `enrich_farms.py`, `map.py`, etc.

### Data & Models
- **`data/`** - Raw datasets:
  - Farm location and enrichment data
  - Wholesale/retail pricing data
  - GeoJSON for Malaysia district maps
- **`models/`** - AutoGluon ML models (weekly forecasting):
  - `model-v1-weekly/` - Active production model
  - `ag-20260313_110340/` - Training checkpoints
- **`src/data/`** - Configuration and reference data:
  - `farms.json` - Farm metadata
  - Enriched farm datasets

### Configuration & Documentation
- **`requirements.txt`** - Python dependencies
- **`.env`** - Environment variables (API keys)
- **`.env.example`** - Environment template
- **`PIPELINE_GUIDE.md`** - XAI backtest and evaluation guide
- **`DASHBOARD_ARCHITECTURE_DESIGN.md`** - System architecture documentation

---

## 🌳 Git Branching Strategy

### Backend Branch (Coolify-Ready)
**`backend`** - Production-ready backend for Coolify deployment
- Contains only Python backend code
- Cloud-ready Gemini implementations
- Cleaned of dev/test artifacts
- Environment files included for team setup
- **Status**: Ready for Coolify deployment

### Development Branches
- **`workspace`** - Main development branch
- **`etl`** - ETL pipeline development
- **`local`** - Docker/local deployment configurations
- **`production`** - Production tracking branch
- **`master`** - Archive/legacy branch

### Workflow

**For Backend Development:**
```bash
# Work on development
git checkout workspace
git pull origin workspace
# ... make changes ...
git add .
git commit -m "feature: description"
git push origin workspace

# Merge to backend when ready for deployment
git checkout backend
git pull origin backend
git merge workspace
git push origin backend
```

**For Fresh Clones:**
```bash
git fetch origin          # Get all branches
git checkout backend      # Switch to backend branch
git pull origin backend   # Get latest
```

---

## ✨ Key Features

### 🤖 Cloud-Ready AI Pipeline
- **Google Gemini Integration** - Agentic contract analysis and document understanding
- **Automated Summarization** - News/document processing via Firecrawl
- **XAI Evaluation** - Explainable AI contract risk assessment

### 📊 Data Processing
- **Weekly ETL** - Automated data aggregation and transformation
- **Market Intelligence** - Wholesale/retail price analysis
- **Farm Enrichment** - Location-based data augmentation with Mapbox

### 🎯 ML Forecasting
- **AutoGluon Models** - Ensemble forecasting for supply chain demand
- **Weekly Models** - Production-ready weekly price/demand predictions
- **Temporal Analysis** - Time series with multiple model architectures

---

## 🔧 Development

### Running Tests
```bash
pytest test_*.py -v
```

### Data Pipeline
```bash
# Weekly ETL run
python utils/master_etl_week.py

# Full ETL rebuild
python utils/master_etl.py
```

### API Documentation
Once API is running:
- **Interactive Docs**: http://localhost:3000/docs
- **ReDoc**: http://localhost:3000/redoc

---

## 🚀 Deployment (Coolify)

The `backend` branch is configured for Coolify deployment:

1. **Environment Setup** - Use `.env` or set vars in Coolify dashboard
2. **Dependencies** - `pip install -r requirements.txt`
3. **Start Command** - `uvicorn api:app --host 0.0.0.0 --port 3000`
4. **Port** - Expose port 3000

**Coolify Deployment Checklist:**
- ✅ Clone `backend` branch
- ✅ Set environment variables in Coolify
- ✅ Configure uvicorn startup
- ✅ Map port 8000
- ✅ Verify API health: `/health` endpoint

---

## 📝 License & Attribution

FreshTrace MY - Food Supply Chain Transparency Initiative

---

## 🤝 Team

**Active Development**: Backend/AI pipeline development
**Deployment**: Coolify hosted on private infrastructure
**Status**: Production-ready for MVPv1