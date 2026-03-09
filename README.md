# FreshTrace MY

Safeguarding the nation's essential food supply chain with traceability and transparency.

## Project Setup

### 1. Create and Activate Virtual Environment

**Windows:**
```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install Dependencies

Once the environment is activated, install the required packages:

```bash
pip install streamlit pandas pydeck h3 duckdb
```

### 3. Run the Application

Start the Streamlit server:

```bash
streamlit run app.py
```

## Project Structure

- `app.py`: Main entry point and navigation setup.
- `farm.py`: Farm management and source tracking dashboard.
- `retailer_gpo.py`: Retailer Group Purchasing Organization (GPO) optimization.
- `retailer_market.py`: Retailer market intelligence and pricing analytics.
- `farm.csv`: Dataset containing farm location and production data.
- `foodlicences.csv`: Dataset for licensed food premises and retailers.
