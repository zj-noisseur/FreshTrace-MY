import csv
import json
from pathlib import Path
from shapely.geometry import shape, Point

def load_dun_polygons(geojson_path):
    with open(geojson_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    polygons = []
    for feature in data.get('features', []):
        if 'geometry' not in feature or not feature['geometry']:
            continue
            
        poly = shape(feature['geometry'])
        properties = feature.get('properties', {})
        
        entry = {
            'polygon': poly,
            'state': properties.get('state', 'Unknown'),
            'code_state': properties.get('code_state', 'Unknown'),
            'dun': properties.get('dun', 'Unknown')
        }
        polygons.append(entry)
    return polygons

def main():
    base_dir = Path(__file__).resolve().parent.parent
    dun_geojson = base_dir / 'data' / 'malaysia.dun.geojson'
    input_csv = base_dir / 'data' / 'chicken_farms_enriched.csv'
    output_csv = base_dir / 'data' / 'chicken_farms_final.csv'
    
    print('Loading boundaries...')
    duns = load_dun_polygons(dun_geojson)
    
    rows = []
    with open(input_csv, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        for row in reader:
            rows.append(row)
            
    print(f'Processing {len(rows)} rows...')
    
     # We will just append
    # rebuild fieldnames
    new_fields = ['Farm Type', 'Farm Name', 'Location', 'Latitude', 'Longitude', 'District', 'Mukim', 'State', 'State Code', 'DUN', 'Parlimen']
    
    updated_rows = []
    perak_only = []
    
    for row in rows:
        lat = row.get('Latitude', '')
        lon = row.get('Longitude', '')
        
        state = 'Not Found'
        state_code = 'Not Found'
        
        if lat and lon:
            try:
                pt = Point(float(lon), float(lat))
                for poly_data in duns:
                    if poly_data['polygon'].contains(pt):
                        state = poly_data['state']
                        state_code = poly_data['code_state']
                        break
            except ValueError:
                pass
                
        row['State'] = state
        row['State Code'] = state_code
        updated_rows.append(row)
        
        if str(state_code) == '8' or str(state).lower() == 'perak':
             perak_only.append(row)
             
    with open(output_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=new_fields)
        writer.writeheader()
        writer.writerows(updated_rows)
        
    perak_csv = base_dir / 'data' / 'chicken_farms_perak.csv'
    with open(perak_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=new_fields)
        writer.writeheader()
        writer.writerows(perak_only)
        
    print(f'Done! Saved all to {output_csv} (Rows: {len(updated_rows)})')
    print(f'Saved PERAK ONLY to {perak_csv} (Rows: {len(perak_only)})')

if __name__ == '__main__':
    main()
