import pandas as pd
import pdfplumber
import re
import glob
import os
import yfinance as yf

print("🚀 Starting the Master Poultry ETL Pipeline...\n")

# =====================================================================
# CONFIG: CUTOFF DATE (no forward-filling beyond this date)
# =====================================================================
CUTOFF_DATE = pd.to_datetime('2025-09-30')   # Earliest reliable end date (wholesale cutoff)
print(f"📅 Global cutoff applied: data will be truncated to {CUTOFF_DATE.date()}\n")

# =====================================================================
# PART 1: EXTRACT & CLEAN DVS Ex-Farm DATA (PDFs)
# =====================================================================
print("⏳ [1/4] Extracting DVS Ex-Farm Data from PDFs...")
pdf_files = glob.glob("AYAM_*.pdf") + glob.glob("data/AYAM_*.pdf")

if len(pdf_files) == 0:
    raise FileNotFoundError("ERROR: No PDF files found.")

print(f"   -> Found {len(pdf_files)} PDF files to scan.")

pattern = re.compile(
    r"(\d{1,2}\.\d{1,2}\.\d{4})\s*-\s*(\d{1,2}\.\d{1,2}\.?\d{4})\s+"  
    r"(\d+\.\d{2})\s+"                                               
    r"(\d+\.\d{2})\s+"                                               
    r"(\d+\.\d{2})"                                                  
)

extracted_data = []
for file in pdf_files:
    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                for match in pattern.findall(text):
                    start_date, end_date, min_price, max_price, purata = match
                    extracted_data.append({
                        'date': start_date,
                        'min_price': float(min_price),
                        'max_price': float(max_price),
                        'ex_farm_price_rm': float(purata)
                    })

print(f"   -> Regex successfully extracted {len(extracted_data)} weekly rows.")

df_ex_farm = pd.DataFrame(extracted_data)
df_ex_farm['date'] = pd.to_datetime(df_ex_farm['date'], format='%d.%m.%Y', errors='coerce')
df_ex_farm = df_ex_farm[df_ex_farm['date'] >= '2021-12-02']
df_ex_farm = df_ex_farm.dropna(subset=['date'])

df_ex_farm['ex_farm_spread_rm'] = df_ex_farm['max_price'] - df_ex_farm['min_price']
df_ex_farm = df_ex_farm.sort_values('date').set_index('date')

print("   -> Resampling weekly data into a continuous daily format...")
daily_ex_farm = df_ex_farm[['ex_farm_price_rm', 'ex_farm_spread_rm']].resample('D').ffill().reset_index()

# Apply cutoff early
daily_ex_farm = daily_ex_farm[daily_ex_farm['date'] <= CUTOFF_DATE]
print("✅ Part 1 Complete!\n")


# =====================================================================
# PART 2: EXTRACT & CLEAN DOSM MARKET DATA (CSVs)
# =====================================================================
print("⏳ [2/4] Processing DOSM Retail & Wholesale Market Data...")
retail = 'data/Retail_Chicken.csv'
wholesale = 'data/Wholesale_Chicken.csv'

df_retail = pd.read_csv(retail, sep='\t', encoding='utf-16')
df_wholesale = pd.read_csv(wholesale, sep='\t', encoding='utf-16')

dates_retail = df_retail.iloc[0, 3:].values
dates_wholesale = df_wholesale.iloc[0, 3:].values

df_retail_data = df_retail.iloc[1:].copy()
df_retail_data.columns = ['Item', 'State', 'Location'] + list(dates_retail)

df_wholesale_data = df_wholesale.iloc[1:].copy()
df_wholesale_data.columns = ['Item', 'State', 'Location'] + list(dates_wholesale)

print("   -> Melting wide columns into daily vertical format...")
df_retail_melted = pd.melt(df_retail_data, id_vars=['Item', 'State', 'Location'], var_name='date', value_name='retail_price_rm')
df_wholesale_melted = pd.melt(df_wholesale_data, id_vars=['Item', 'State', 'Location'], var_name='date', value_name='wholesale_price_rm')

df_retail_melted['date'] = pd.to_datetime(df_retail_melted['date'], format='%d/%m/%Y', errors='coerce')
df_wholesale_melted['date'] = pd.to_datetime(df_wholesale_melted['date'], format='%d/%m/%Y', errors='coerce')
df_retail_melted['retail_price_rm'] = pd.to_numeric(df_retail_melted['retail_price_rm'], errors='coerce')
df_wholesale_melted['wholesale_price_rm'] = pd.to_numeric(df_wholesale_melted['wholesale_price_rm'], errors='coerce')

print("   -> Aggregating localized prices into National Daily Averages...")
df_retail_daily = df_retail_melted.dropna(subset=['retail_price_rm', 'date']).groupby('date')['retail_price_rm'].mean().reset_index()
df_wholesale_daily = df_wholesale_melted.dropna(subset=['wholesale_price_rm', 'date']).groupby('date')['wholesale_price_rm'].mean().reset_index()

# Apply cutoff
df_retail_daily = df_retail_daily[df_retail_daily['date'] <= CUTOFF_DATE]
df_wholesale_daily = df_wholesale_daily[df_wholesale_daily['date'] <= CUTOFF_DATE]

print("✅ Part 2 Complete!\n")


# =====================================================================
# PART 3: FETCH FINANCIAL DATA (API)
# =====================================================================
print("⏳ [3/4] Fetching Global Financial Data via yfinance...")
tickers = {
    'corn_price_usd': 'ZC=F', 
    'soybean_price_usd': 'ZS=F', 
    'usd_myr_rate': 'MYR=X'
}

financial_dataframes = []
for col_name, ticker in tickers.items():
    print(f"   -> Downloading {ticker} ({col_name})...")
    df_finance = yf.Ticker(ticker).history(start='2021-11-25', end=CUTOFF_DATE + pd.Timedelta(days=1))
    df_finance = df_finance[['Close']].reset_index()
    df_finance = df_finance.rename(columns={'Date': 'date', 'Close': col_name})
    
    # Strip timezones and normalize
    df_finance['date'] = pd.to_datetime(df_finance['date']).dt.tz_localize(None).dt.normalize()
    
    # Truncate to cutoff
    df_finance = df_finance[df_finance['date'] <= CUTOFF_DATE]
    
    financial_dataframes.append(df_finance)
print("✅ Part 3 Complete!\n")


# =====================================================================
# PART 4: THE MASTER MERGE & FILL
# =====================================================================
print("⏳ [4/4] Executing the Master Merge...")

# 1. Merge DOSM Retail and Wholesale 
df_master = pd.merge(df_retail_daily, df_wholesale_daily, on='date', how='outer')

# 2. Merge DOSM Market data with the DVS Ex-Farm data
df_master = pd.merge(df_master, daily_ex_farm, on='date', how='outer')

# 3. Merge Financial Data using a Left Join 
for df_finance in financial_dataframes:
    df_master = pd.merge(df_master, df_finance, on='date', how='left')

# 4. Sort and Fill (ONLY gaps BEFORE cutoff — no extension beyond cutoff)
print("   -> Bridging weekend/holiday gaps (within cutoff only)...")
df_master = df_master.sort_values('date').reset_index(drop=True)

fill_cols = ['retail_price_rm', 'wholesale_price_rm', 'ex_farm_price_rm', 'ex_farm_spread_rm',
             'corn_price_usd', 'soybean_price_usd', 'usd_myr_rate']

# Forward-fill + back-fill, but only within the existing date range (no extrapolation)
for col in fill_cols:
    df_master[col] = df_master[col].ffill().bfill()   # bfill handles any leading NaNs

# Final hard cutoff enforcement
df_master = df_master[df_master['date'] <= CUTOFF_DATE]

# 5. FEATURE ENGINEERING: Calculate local feed costs
print("   -> Engineering MYR converted variables...")
df_master['corn_price_myr'] = df_master['corn_price_usd'] * df_master['usd_myr_rate']
df_master['soybean_price_myr'] = df_master['soybean_price_usd'] * df_master['usd_myr_rate']

# 6. Export Final Dataset
df_master.to_csv('final_ml_dataset.csv', index=False)
print(f"✅ Part 4 Complete! Matrix generated with {len(df_master)} days of historical data.\n")
print(f"   → Last date in dataset: {df_master['date'].max().date()}")
print(f"   → All data truncated at {CUTOFF_DATE.date()} — no artificial flat lines beyond this date.")

print("🎉 PIPELINE EXECUTION SUCCESSFUL!")
print("💾 File saved as 'final_ml_dataset.csv'. Ready for ML Training.")
print("\n--- Final Matrix Preview ---")
print(df_master.head().to_markdown())
print("\n--- Final Matrix Tail (last 5 rows) ---")
print(df_master.tail().to_markdown())