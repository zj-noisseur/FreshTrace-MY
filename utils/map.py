import pydeck as pdk
import json
import os
from dotenv import load_dotenv
load_dotenv()

# Load GeoJSON data
with open("data/MY.json", "r") as f:
    my = json.load(f)

# Configure the map view centered over Malaysia
view_state = pdk.ViewState(
    latitude=4.2, 
    longitude=109.5, 
    zoom=4.5
)

# Create the GeoJSON Layer for state borders
layer = pdk.Layer(
    "GeoJsonLayer",
    data=my,
    stroked=True,
    filled=True,
    get_fill_color=[160, 160, 160, 50],
    get_line_color=[255, 255, 255],
    line_width_min_pixels=1,
    pickable=True,
    auto_highlight=True,
    highlight_color=[255, 255, 0, 150]
)

# Create and save the map
r = pdk.Deck(
    layers=[layer], 
    initial_view_state=view_state,
    api_keys={"mapbox": os.getenv("MAPBOX_API_KEY")},
    map_style=pdk.map_styles.DARK,
    tooltip={"text": "{name}"}
)

r.to_html("malaysia_borders.html")
print("Map rendered to malaysia_borders.html")
