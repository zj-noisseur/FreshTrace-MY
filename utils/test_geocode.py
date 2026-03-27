import csv
import json
import time
import requests
from pathlib import Path
from shapely.geometry import shape, Point

def load_districts(geojson_path):
    with open(geojson_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    districts = []
    for feature in data.get('features', []):
        polygon = shape(feature['geometry'])
        name = feature['properties'].get('name', 'Unknown')
        state = feature['properties'].get('state', 'Unknown')
        districts.append({
            'name': name,
            'state': state,
            'polygon': polygon
        })
    return districts

def get_district_from_point(lon, lat, districts):
    point = Point(lon, lat)
    for d in districts:
        if d['polygon'].contains(point):
            return d['name']
    return "Not Found"

def test_pipeline():
    base_dir = Path(__file__).parent.parent
    geojson_path = base_dir / "data" / "malaysia.district.geojson"
    csv_path = base_dir / "data" / "chicken_farms.csv"

    print("Loading geographic boundaries...")
    districts = load_districts(geojson_path)
    
    print("\nReading first 3 farms for testing...")
    farms_to_test = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            if i >= 3: break
            farms_to_test.append(row)

    for farm in farms_to_test:
        address = farm['Location']
        name = farm['Farm Name']
        print(f"\n--- Testing Farm: {name} ---")
        print(f"Original Address: {address}")
        
        # We use OpenStreetMap's Nominatim here for a free, keyless test
        # We append 'Perak, Malaysia' to improve accuracy since some addresses just say "Bt 10, Semanggol"
        search_query = f"{address}, Perak, Malaysia"
        
        url = "https://nominatim.openstreetmap.org/search"
        params = {
            'q': search_query,
            'format': 'json',
            'addressdetails': 1,
            'limit': 1
        }
        headers = {'User-Agent': 'PutrahackAgriApp/1.0'}
        
        try:
            time.sleep(1) # Be polite to OSM API
            response = requests.get(url, params=params, headers=headers)
            results = response.json()
            
            if results:
                result = results[0]
                lat = float(result['lat'])
                lon = float(result['lon'])
                addr_details = result.get('address', {})
                
                print(f"[API] Coordinates Found: {lat}, {lon}")
                
                # 1. Extract Mukim/Locality from Geo-API
                # OSM classifies Mukim usually under 'village', 'town', 'city_district', or 'suburb'
                mukim = addr_details.get('village') or addr_details.get('town') or addr_details.get('city_district') or addr_details.get('suburb') or "Unknown"
                print(f"[API] Extracted Mukim/Town: {mukim}")
                
                # 2. Extract District strictly from our GeoJSON mathematics
                computed_district = get_district_from_point(lon, lat, districts)
                print(f"[MATHEMATICS] Computed District: {computed_district}")
            else:
                print("[API] No results found. Address might be too messy. We might need Google Maps for better fuzzy search.")
                
        except Exception as e:
            print(f"Error fetching data: {e}")

if __name__ == "__main__":
    test_pipeline()
