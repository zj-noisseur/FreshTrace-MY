import pdfplumber
import pandas as pd
import re
import glob
import os

# 1. Look for the PDFs in the current directory AND the data/ directory
pdf_files = glob.glob("AYAM_*.pdf") + glob.glob("data/AYAM_*.pdf")

# SAFETY CHECK 1: Did we find the files?
if len(pdf_files) == 0:
    raise FileNotFoundError("ERROR: Python could not find any files starting with 'AYAM_'. Please check your folder path!")
else:
    print(f"✅ Found {len(pdf_files)} PDF files: {pdf_files}")

# 2. The Regex Scanner
pattern = re.compile(
    r"(\d{1,2}\.\d{1,2}\.\d{4})\s*-\s*(\d{1,2}\.\d{1,2}\.?\d{4})\s+"  # Start & End Date
    r"(\d+\.\d{2})\s+"                                               # Min
    r"(\d+\.\d{2})\s+"                                               # Max
    r"(\d+\.\d{2})"                                                  # Purata (Average)
)

extracted_data = []

# 3. Extract the data
for file in pdf_files:
    print(f"Scanning {os.path.basename(file)}...")
    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            
            if text: # Ensure text was actually extracted
                matches = pattern.findall(text)
                for match in matches:
                    start_date, end_date, min_price, max_price, purata = match
                    end_date = end_date.replace(" ", ".")
                    
                    extracted_data.append({
                        'week_start_date': start_date,
                        'week_end_date': end_date,
                        'min_price': float(min_price),
                        'max_price': float(max_price),
                        'ex_farm_price_rm': float(purata)
                    })

# SAFETY CHECK 2: Did the Regex find anything?
if len(extracted_data) == 0:
    raise ValueError("ERROR: Files were found, but the Regex couldn't extract the text. The PDF formatting might be blocking pdfplumber.")
else:
    print(f"✅ Successfully extracted {len(extracted_data)} weekly rows of data!")

# 4. Create the DataFrame and Format
df_ex_farm = pd.DataFrame(extracted_data)

# Convert strings to actual Pandas Datetime objects
df_ex_farm['week_start_date'] = pd.to_datetime(df_ex_farm['week_start_date'], format='%d.%m.%Y', errors='coerce')
df_ex_farm['week_end_date'] = pd.to_datetime(df_ex_farm['week_end_date'], format='%d.%m.%Y', errors='coerce')

# --- FILTERING STEP ---
# 5. Filter out all rows before December 2, 2021 (keeps 2021-12-02 and everything after)
df_ex_farm = df_ex_farm[df_ex_farm['week_start_date'] >= '2021-12-02']

# 6. Clean up missing values and Engineer the Feature
df_ex_farm = df_ex_farm.dropna()
df_ex_farm['ex_farm_spread_rm'] = df_ex_farm['max_price'] - df_ex_farm['min_price']

# 7. Sort Chronologically and Reset Index
df_ex_farm = df_ex_farm.sort_values('week_start_date').reset_index(drop=True)

# 8. Select Final Columns and Export Weekly Base
final_ex_farm = df_ex_farm[['week_start_date', 'ex_farm_price_rm', 'ex_farm_spread_rm']]

final_ex_farm.to_csv('cleaned_ex_farm_weekly.csv', index=False)
print("\n--- Final Weekly Data Preview ---")
print(final_ex_farm.head().to_markdown())

# --- 9. EXPAND WEEKLY TO DAILY ---


# Rename 'week_start_date' to 'date' to match the DOSM dataset
final_ex_farm = final_ex_farm.rename(columns={'week_start_date': 'date'})

# Set the date column as the index (Pandas requires this to do time-series math)
final_ex_farm.set_index('date', inplace=True)

# Resample to Daily ('D') frequency and apply Forward Fill
daily_ex_farm = final_ex_farm.resample('D').ffill()

# Reset the index so 'date' becomes a normal column again
daily_ex_farm = daily_ex_farm.reset_index()

# Save this perfect daily dataset
daily_ex_farm.to_csv('cleaned_ex_farm_daily.csv', index=False)

print("\n--- Expanded Daily Data Preview ---")
print(daily_ex_farm.head(10).to_markdown())