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
- `1_dvs.py`: Veterinary Department dashboard.
- `2_farm.py`: Farm management and source tracking.
- `3_distributor.py`: Distribution logistics and retailer dispatch.
- `4_retailer.py`: Retailer and restaurant end-point tracking.
