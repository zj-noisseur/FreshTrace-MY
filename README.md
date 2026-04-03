# AgriChain

Safeguarding the nation's essential food supply chain with traceability and transparency.

A cloud-ready backend system powered by Google Gemini LLM, designed for automated contract analysis, market intelligence, and supply chain optimization.

---

## 🚀 Quick Start

These instructions are for local setup only. For the running application, visit:
https://agrichain-dcsion3.lovable.app/

### Prerequisites
- Python 3.10+
- Git
- Virtual environment (venv, conda, etc.)

### 1. Clone and Setup Environment

```bash
# Clone repository
git clone https://github.com/zj-noisseur/AgriChain.git
cd AgriChain

# Master contains the backend-only bundle
git switch master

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

For new team members: Copy `backend/.env.example` and fill in your keys:
```bash
cp backend/.env.example .env
# Edit .env with your API credentials
```

### 3. Install Dependencies

```bash
pip install -r backend/requirements.txt
```

### 4. Run the Backend API

```bash
# Development server
python backend/api.py

# Or with uvicorn (recommended)
uvicorn backend.api:app --reload --port 3000
```

The API will be available at `http://localhost:3000`

### 5. Run the Frontend (Vite)

```bash
cd frontend
npm install
npm run dev
```

The app will be available at `http://localhost:5173`.

---

## 📁 Project Structure

### Backend Core
- **`backend/api.py`** - FastAPI application with contract and dashboard endpoints
- **`backend/utils/`** - Utility modules for data processing and ETL:
  - **`cloud_ready/`** - Cloud-deployed modules using Google Gemini:
    - `news_fetcher.py` - Agentic news aggregation with Firecrawl
    - `news_summarizer.py` - AI-powered news summarization
    - `xai_evaluator.py` - Contract XAI analysis and evaluation
  - `master_etl_week.py` - Weekly data ETL pipeline
  - `master_etl.py` - Full ETL workflow
  - Supporting modules: `farms.py`, `enrich_farms.py`, `map.py`, etc.

### Data & Models
- **`backend/final_ml_dataset_weekly.csv`** - Weekly dataset used by the predictor
- **`backend/AutogluonModels/`** - AutoGluon model artifacts

### Configuration
- **`backend/requirements.txt`** - Python dependencies
- **`.env`** - Environment variables (API keys)
- **`backend/.env.example`** - Environment template

### Frontend
- **`frontend/`** - Vite + React UI
- **`frontend/package.json`** - Frontend dependencies

---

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
python backend/utils/master_etl_week.py

# Full ETL rebuild
python backend/utils/master_etl.py
```

### API Documentation
Once API is running:
- **Interactive Docs**: http://localhost:3000/docs
- **ReDoc**: http://localhost:3000/redoc

---

## 🚀 Deployment

1. **Environment Setup** - Use `.env` or set vars in your deployment environment
2. **Dependencies** - `pip install -r backend/requirements.txt`
3. **Start Command** - `uvicorn backend.api:app --host 0.0.0.0 --port 3000`
4. **Port** - Expose port 3000

---

## 🧭 Architecture

```mermaid
flowchart LR
  subgraph Frontend[Vite + React Frontend]
    UI[AgriChain UI]
  end

  subgraph Backend[FastAPI Backend]
    API[api.py]
    Personas[Personas + Contracts]
    Sim[Simulation Engine]
    XAI[XAI Evaluator]
    News[Agentic News Fetcher]
    Models[AutoGluon Models]
  end

  subgraph Data[Data Stores]
    DB[(Postgres)]
    Dataset[(final_ml_dataset_weekly.csv)]
    ModelStore[(AutogluonModels/)]
  end

  UI -->|REST| API
  API --> DB
  API --> Personas
  API --> Sim
  Sim --> Models
  Sim --> Dataset
  Sim --> XAI
  XAI --> News
  Models --> ModelStore
```

---

## 📝 License & Attribution

AgriChain - Food Supply Chain Transparency Initiative

---

## 🤝 Team

Meet the team DCSION3

- Tan Zhi Qi
- Wong Ruo Qing
- Yong Zi Jing