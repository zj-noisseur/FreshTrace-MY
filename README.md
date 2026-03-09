# FreshTrace MY

Safeguarding the nation's essential food supply chain with traceability and transparency.

## Project Setup

## Collaboration Workflow
### 0. Important run this first.
This fetches all the branches from the remote github repo.
```bash
git fetch origin
```

I created 3 distinct branches on remote which you can pull from and work directly on your local machine. Run the following code to check which branch you're currently in.
```bash
git branch
```

### 1. Switch to your desingated assigned branch
```bash
# git switch ruoqing
# git switch zhiqi
# git switch zijing
git switch <your-branch-name>
```


### 2. Stay updated
Before starting work, always pull the latest changes:
```powershell
git pull origin <your-branch-name>
```

### 3. Commit and Push
```powershell
git add .
git commit -m "Brief description of changes"
git push origin <your-branch-name>
```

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