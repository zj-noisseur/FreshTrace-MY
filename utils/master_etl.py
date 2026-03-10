import pandas as pd
import pdfplumber
import re
import glob
import os

# =====================================================================
# PART 1: EXTRACT & CLEAN DVS EX-FARM DATA (PDFs)
# =====================================================================
print("--- Starting DVS Ex-Farm Extraction ---")
pdf_files = glob.glob("AYAM_*.pdf") + glob.glob("data/AYAM_*.pdf")

if len(pdf_files) == 0:
    raise FileNotFoundError("ERROR: No PDF files found.")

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
                        'date': start_date, # Naming this 'date' immediately to match DOSM
                        'min_price': float(min_price),
                        'max_price': float(max_price),
                        'ex_farm_price_rm': float(purata)
                    })

df_ex_farm = pd.DataFrame(extracted_data)

# Clean dates and filter
df_ex_farm['date'] = pd.to_datetime(df_ex_farm['date'], format='%d.%m.%Y', errors='coerce')
df_ex_farm = df_ex_farm[df_ex_farm['date'] >= '2021-12-02']
df_ex_farm = df_ex_farm.dropna(subset=['date'])

# Feature Engineering
df_ex_farm['ex_farm_spread_rm'] = df_ex_farm['max_price'] - df_ex_farm['min_price']

# Sort, Resample to Daily, and Forward Fill the weekly gaps
df_ex_farm = df_ex_farm.sort_values('date').set_index('date')
daily_ex_farm = df_ex_farm[['ex_farm_price_rm', 'ex_farm_spread_rm']].resample('D').ffill().reset_index()


# =====================================================================
# PART 2: EXTRACT & CLEAN DOSM MARKET DATA (CSVs)
# =====================================================================
print("--- Starting DOSM Retail/Wholesale Extraction ---")
retail = 'data/Retail_Chicken.csv'
wholesale = 'data/Wholesale_Chicken.csv'

df_retail = pd.read_csv(retail, sep='\t', encoding='utf-16')
df_wholesale = pd.read_csv(wholesale, sep='\t', encoding='utf-16')

# Extract dates and isolate data
dates_retail = df_retail.iloc[0, 3:].values
dates_wholesale = df_wholesale.iloc[0, 3:].values

df_retail_data = df_retail.iloc[1:].copy()
df_retail_data.columns = ['Item', 'State', 'Location'] + list(dates_retail)

df_wholesale_data = df_wholesale.iloc[1:].copy()
df_wholesale_data.columns = ['Item', 'State', 'Location'] + list(dates_wholesale)

# Melt to long format
df_retail_melted = pd.melt(df_retail_data, id_vars=['Item', 'State', 'Location'], var_name='date', value_name='retail_price_rm')
df_wholesale_melted = pd.melt(df_wholesale_data, id_vars=['Item', 'State', 'Location'], var_name='date', value_name='wholesale_price_rm')

# Convert types safely
df_retail_melted['date'] = pd.to_datetime(df_retail_melted['date'], format='%d/%m/%Y', errors='coerce')
df_wholesale_melted['date'] = pd.to_datetime(df_wholesale_melted['date'], format='%d/%m/%Y', errors='coerce')
df_retail_melted['retail_price_rm'] = pd.to_numeric(df_retail_melted['retail_price_rm'], errors='coerce')
df_wholesale_melted['wholesale_price_rm'] = pd.to_numeric(df_wholesale_melted['wholesale_price_rm'], errors='coerce')

# Aggregate to National Daily Average
df_retail_daily = df_retail_melted.dropna(subset=['retail_price_rm', 'date']).groupby('date')['retail_price_rm'].mean().reset_index()
df_wholesale_daily = df_wholesale_melted.dropna(subset=['wholesale_price_rm', 'date']).groupby('date')['wholesale_price_rm'].mean().reset_index()


# =====================================================================
# PART 3: THE MASTER MERGE & FILL
# =====================================================================
print("--- Merging Dataframes ---")

# 1. Merge DOSM Retail and Wholesale first
df_market = pd.merge(df_retail_daily, df_wholesale_daily, on='date', how='outer')

# 2. Merge the DOSM Market data with the DVS Ex-Farm data
master_df = pd.merge(df_market, daily_ex_farm, on='date', how='outer')

# 3. Sort Chronologically (CRITICAL before filling)
master_df = master_df.sort_values('date').reset_index(drop=True)

# 4. Fill the NaNs
# ffill() pushes the last known valid price forward (for weekends/holidays).
# bfill() pulls the next known price backward (covers missing data at the very start of the timeline).
for col in ['retail_price_rm', 'wholesale_price_rm', 'ex_farm_price_rm', 'ex_farm_spread_rm']:
    master_df[col] = master_df[col].ffill().bfill()

# 5. Save the final, unified dataset
master_df.to_csv('master_market_data.csv', index=False)

print("✅ Pipeline Complete! Output saved to 'master_market_data.csv'")
print("\n--- Final Master Data Preview ---")
print(master_df.head().to_markdown())