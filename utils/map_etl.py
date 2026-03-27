import pandas as pd
import json
from utils.api import geocode

file = 'JADUAL_DAGING&TELUR.csv'
df = pd.read_csv(file, sep='\t', encoding='utf-16')

# Locate row 0 and columns starting from 3 onwards extract the dates 
dates = df.iloc[0, 3:].values

# Rename the columns and add the extracted dates as columns (wide format)
new_cols = ['Item', 'State', 'Location'] +  list(dates)
df.columns = new_cols
df = df.drop(0)

# transform the wide format to long format using melt, turn the dates from columnar values to row values
df_melted = df.melt(
    id_vars=['Item', 'State', 'Location'],
    var_name='Date',
    value_name='Price'
)

# ensure all values are in correct format
df_melted['Date'] = pd.to_datetime(df_melted['Date'], format='%d/%m/%Y', errors='coerce')
df_melted['Price'] = pd.to_numeric(df_melted['Price'], errors='coerce')

# drop rows with location "LAIN-LAIN"
df_melted = df_melted[df_melted['Location'] != 'LAIN-LAIN']

# Instead of dropping NaN, we fill them. 
# Sort by Date first to ensure we fill forward chronologically
df_melted = df_melted.sort_values(['Item', 'Location', 'Date'])
df_melted['Price'] = df_melted.groupby(['Item', 'Location'])['Price'].ffill()

# If there are still NaNs (e.g., at the very start of a series), you can fill with 0 or a placeholder
df_clean = df_melted.fillna({'Price': 0})

# Query
# val = (df_clean[df_clean['Item'] == 'AYAM BERSIH - STANDARD (1KG)'])
# print(val)

locations = df_clean['Location'].unique()
# Load geocoded data from JSON
try:
    with open('locations.json', 'r') as f:
        geocoded_data = json.load(f)
except FileNotFoundError:
    geocoded_data = {}

# Only geocode if the location is NOT in our JSON file
new_locations_added = False
for loc in locations:
    if loc not in geocoded_data:
        print(f"Geocoding NEW location: {loc}")
        coords = geocode(loc)
        if coords:
            geocoded_data[loc] = coords
            new_locations_added = True

# Update JSON file only if we added new data
if new_locations_added:
    with open('locations.json', 'w') as f:
        json.dump(geocoded_data, f, indent=4)

# Create a final clean CSV with Coordinates
def get_coords(loc, axis):
    return geocoded_data.get(loc, {}).get(axis)

df_clean['Latitude'] = df_clean['Location'].apply(lambda x: get_coords(x, 'lat'))
df_clean['Longitude'] = df_clean['Location'].apply(lambda x: get_coords(x, 'lng'))

# Save the final long-format data with coordinates to CSV
df_clean.to_csv('MY_PoultryPrice.csv', index=False)

print(f"Successfully processed {len(df_clean)} rows and saved to MY_PoultryPrice.csv")
