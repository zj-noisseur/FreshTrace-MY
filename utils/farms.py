import csv
import re
from bs4 import BeautifulSoup
from pathlib import Path

def extract_farms():
    # Paths relative to the script execution (assuming run from root or utils)
    base_dir = Path(__file__).parent.parent
    html_file = base_dir / "data" / "Chicken Farm.htm"
    csv_file = base_dir / "data" / "chicken_farms.csv"

    print(f"Reading from {html_file}")
    
    try:
        with open(html_file, 'r', encoding='windows-1252', errors='replace') as f:
            soup = BeautifulSoup(f, 'html.parser')
    except Exception as e:
        print(f"Error reading file: {e}")
        return

    extracted_data = []
    
    # Iterate through all rows in all tables
    for row in soup.find_all('tr'):
        tds = row.find_all(['td', 'th'])
        # We need at least 4 columns to capture BIL, PERUSAHAAN, NAMA, ALAMAT
        if len(tds) >= 4:
            cols = [td.get_text(separator=' ', strip=True) for td in tds]
            
            # Clean up the text by removing redundant whitespaces and newlines
            cols = [re.sub(r'\s+', ' ', col).strip() for col in cols]
            
            # Skip the header row itself
            if 'NAMA LADANG' in cols[2] or 'NAMA LADANG' in cols[2].upper():
                continue
                
            # If the first column is a number, it's likely a valid farm data row
            if cols[0].isdigit():
                farm_type = cols[1]
                farm_name = cols[2]
                farm_location = cols[3]
                
                # Check for empty mandatory fields just in case
                if farm_name and farm_location:
                    extracted_data.append({
                        'Farm Type': farm_type,
                        'Farm Name': farm_name,
                        'Location': farm_location
                    })

    if not extracted_data:
        print("No data extracted. Please check the HTML structure.")
        return
        
    print(f"Extracted {len(extracted_data)} farms. Saving to {csv_file}...")

    # Write to CSV
    with open(csv_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['Farm Type', 'Farm Name', 'Location'])
        writer.writeheader()
        writer.writerows(extracted_data)
        
    print("Done!")

if __name__ == "__main__":
    extract_farms()
