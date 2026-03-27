import csv
import json
import time
import os
import googlemaps
from pathlib import Path
from dotenv import load_dotenv
from shapely.geometry import shape, Point

# Load environment variables
load_dotenv()

def load_polygons(geojson_path, name_key, parlimen_key=None):
    with open(geojson_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    polygons = []
    for feature in data.get('features', []):
        # Some features (like federal territories with no DUN) might be missing geometry 
        if 'geometry' not in feature or not feature['geometry']:
            continue
            
        poly = shape(feature['geometry'])
        name = feature['properties'].get(name_key, 'Unknown')
        
        entry = {
            'name': name,
            'polygon': poly
        }
        if parlimen_key:
            entry['parlimen'] = feature['properties'].get(parlimen_key, 'Unknown')
            
        polygons.append(entry)
    return polygons

def get_polygon_data(lon, lat, polygons, is_dun=False):
    point = Point(lon, lat)
    for p in polygons:
        if p['polygon'].contains(point):
            if is_dun:
                return p['name'], p.get('parlimen', 'Unknown')
            return p['name']
            
    if is_dun:
        return "Not Found", "Not Found"
    return "Not Found"

def enrich_farms():
    api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if not api_key:
        print("Error: GOOGLE_MAPS_API_KEY not found in .env file.")
        return

    gmaps = googlemaps.Client(key=api_key)

    base_dir = Path(__file__).parent.parent
    districts_geojson = base_dir / "data" / "malaysia.district.geojson"
    dun_geojson = base_dir / "data" / "malaysia.dun.geojson"
    input_csv = base_dir / "data" / "chicken_farms.csv"
    output_csv = base_dir / "data" / "chicken_farms_enriched.csv"

    print("Loading geographic boundaries...")
    districts = load_polygons(districts_geojson, name_key='name')
    duns = load_polygons(dun_geojson, name_key='dun', parlimen_key='parlimen')
    
    # Read the existing data
    farms = []
    with open(input_csv, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            farms.append(row)

    print(f"Loaded {len(farms)} farms. Starting Google Maps geocoding...")

    enriched_farms = []
    
    # We will loop over all of them
    for idx, farm in enumerate(farms):
        address = farm['Location']
        # Append state/country context for Google to anchor its search properly
        search_query = f"{address}, Perak, Malaysia"
        
        print(f"[{idx+1}/{len(farms)}] Geocoding: {farm['Farm Name']}")
        
        # Default empty values
        farm['Latitude'] = ""
        farm['Longitude'] = ""
        farm['District'] = "Not Found"
        farm['Mukim'] = "Not Found"
        farm['DUN'] = "Not Found"
        farm['Parlimen'] = "Not Found"
        
        try:
            # Call Google Geocoding API
            geocode_result = gmaps.geocode(search_query)
            
            if geocode_result:
                # 1. Grab coordinates
                location = geocode_result[0]['geometry']['location']
                lat, lon = location['lat'], location['lng']
                farm['Latitude'] = lat
                farm['Longitude'] = lon

                # 2. Mathematically map District, DUN, & Parlimen using GeoJSON polygons
                farm['District'] = get_polygon_data(lon, lat, districts)
                
                dun_name, parlimen_name = get_polygon_data(lon, lat, duns, is_dun=True)
                farm['DUN'] = dun_name
                farm['Parlimen'] = parlimen_name
                
                # 3. Extract Mukim/Locality from Google Maps' response as backup
                components = geocode_result[0]['address_components']
                mukim = "Not Found"
                
                for comp in components:
                    types = comp['types']
                    if 'administrative_area_level_3' in types:
                        mukim = comp['long_name']
                        break
                    elif 'sublocality' in types or 'sublocality_level_1' in types:
                        mukim = comp['long_name']
                        break
                    elif 'locality' in types and mukim == "Not Found":
                        mukim = comp['long_name']

                farm['Mukim'] = mukim

            else:
                print(f"  -> WARNING: Google Maps found no results for {address}")
                
        except Exception as e:
            print(f"  -> ERROR connecting to Google Maps: {e}")
            
        enriched_farms.append(farm)

    print(f"\nGeocoding complete. Saving to {output_csv}...")
    
    # Write to a new Enriched CSV file
    if enriched_farms:
        header = ['Farm Type', 'Farm Name', 'Location', 'Latitude', 'Longitude', 'District', 'Mukim', 'DUN', 'Parlimen']
        with open(output_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=header)
            writer.writeheader()
            writer.writerows(enriched_farms)
            
    print("Done!")

if __name__ == "__main__":
    enrich_farms()
