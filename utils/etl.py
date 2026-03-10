import pandas as pd

# 1. Load the datasets.
retail='data/Retail_Chicken.csv'
wholesale='data/Wholesale_Chicken.csv'

df_retail = pd.read_csv(retail, sep='\t', encoding='utf-16')
df_wholesale = pd.read_csv(wholesale, sep='\t', encoding='utf-16')

# 2. Locate row 0 and columns starting from 3 onwards extract the dates 
dates_retail = df_retail.iloc[0, 3:].values
dates_wholesale = df_wholesale.iloc[0, 3:].values

df_retail_data = df_retail.iloc[1:].copy()
df_retail_data.columns = ['Item', 'State', 'Location'] + list(dates_retail)

# 3. Isolate the price data and assign the the column names
df_wholesale_data = df_wholesale.iloc[1:].copy()
df_wholesale_data.columns = ['Item', 'State', 'Location'] + list(dates_wholesale)

# 4. Transform from wide to long format.

df_retail_melted = pd.melt(
    df_retail_data,
    id_vars=['Item', 'State', 'Location'],
    var_name='date',
    value_name='retail_price_rm'
)

df_wholesale_melted = pd.melt(
    df_wholesale_data,
    id_vars=['Item', 'State', 'Location'],
    var_name='date',
    value_name='wholesale_price_rm'
)

# 5. Clean up data types
## Convert date strings to actual DateTime objects
df_retail_melted['date'] = pd.to_datetime(df_retail_melted['date'], format='%d/%m/%Y', errors='coerce')
df_wholesale_melted['date'] = pd.to_datetime(df_wholesale_melted['date'], format='%d/%m/%Y', errors='coerce')

## Convert price strings to numeric (forces any weird text/symbols into NaN)
df_retail_melted['retail_price_rm'] = pd.to_numeric(df_retail_melted['retail_price_rm'], errors='coerce')
df_wholesale_melted['wholesale_price_rm'] = pd.to_numeric(df_wholesale_melted['wholesale_price_rm'], errors='coerce')

# 6. Aggregate to get National Daily Average Prices, essentially we are dropping the location information
df_retail_daily = df_retail_melted.dropna(subset=['retail_price_rm', 'date'])\
                                  .groupby('date')['retail_price_rm'].mean().reset_index()

df_wholesale_daily = df_wholesale_melted.dropna(subset=['wholesale_price_rm', 'date'])\
                                  .groupby('date')['wholesale_price_rm'].mean().reset_index()

# 7. MERGE: Combine both daily datasets using an Outer Join
df_combined = pd.merge(df_retail_daily, df_wholesale_daily, on='date', how='outer')

# 8. Sort Chronologically and Apply the Fill Strategy
# Sort oldest to newest
df_combined = df_combined.sort_values('date')

# Forward fill missing weekends/holidays, then backward fill just in case day 1 is missing
df_combined['retail_price_rm'] = df_combined['retail_price_rm'].ffill().bfill()
df_combined['wholesale_price_rm'] = df_combined['wholesale_price_rm'].ffill().bfill()

# 9. Save the ML-ready dataset
df_combined.to_csv('final_market_data.csv', index=False)

print(df_combined.head().to_markdown())