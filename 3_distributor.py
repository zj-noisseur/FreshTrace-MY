# pages/_4_Farm_Origin.py
import streamlit as st
import pydeck as pdk
import pandas as pd
import h3

# def farm_view():
st.subheader("Farm / Origin Dashboard")

# Inbound Receipts from HK Farms (use pasted HK data, only two licensed slaughterhouses)
st.subheader("Inbound Receipts from Farms")
inbound_data = [
        {"OBJECTID": 2, "Name_Chi": "雞", "Name_Eng": "Chicken", "GeometryEasting": 826797.0000000001, "GeometryNorthing": 839381.0000000001},
        {"OBJECTID": 413, "Name_Chi": "豬", "Name_Eng": "Pig", "GeometryEasting": 826316.0000000001, "GeometryNorthing": 834411.0000000001},
    ]
inbound_df = pd.DataFrame(inbound_data)
st.dataframe(inbound_df, use_container_width=True, hide_index=True)

st.markdown("---")

# Outbound Dispatches to Retailers (use pasted HK restaurant data)
st.subheader("Outbound Dispatches to Retailers")
outbound_data = [
    {"DATASET_EN": "Restaurant licences", "DATASET_TC": "食肆牌照", "NAME_EN": "Shikuro Bistro", "NAME_TC": "新可樂", "ADDRESS_EN": "G/F, 17 CHIU LUNG STREET, CENTRAL, HONG KONG", "ADDRESS_TC": "香港中環昭隆街17號地下", "SEARCH01_EN": "Central/Western", "SEARCH01_TC": "中西區", "SEARCH02_EN": "2218800791", "SEARCH02_TC": "2218800791", "NSEARCH01_EN": "18", "NSEARCH01_TC": "18", "NSEARCH02_EN": "RL", "NSEARCH02_TC": "RL", "NSEARCH03_EN": "Shikuro Bistro", "NSEARCH03_TC": "新可樂", "NSEARCH04_EN": "", "NSEARCH04_TC": "", "NSEARCH05_EN": "2026-12-06", "NSEARCH05_TC": "2026-12-06", "LATITUDE": 22.282598, "LONGITUDE": 114.1564993, "LASTUPDATE": "2025-11-28", "NORTHING": 815968.8814297272, "EASTING": 834168.221657487, "GeometryEasting": 834168.2216999996, "GeometryNorthing": 815968.8814000003},
    # Add more rows from pasted data as needed
]
outbound_df = pd.DataFrame(outbound_data)

# Interpret codes from PDF
type_map = {
    'RL': 'General Restaurant Licence',
    'RR': 'Light Refreshment Restaurant Licence',
    'MR': 'Marine Restaurant Licence'
}
district_map = {
    '11': 'Eastern',
    '12': 'Wan Chai',
    '15': 'Southern',
    '17': 'Islands',
    '18': 'Central/Western',
    '51': 'Kwun Tong',
    '52': 'Kowloon City',
    '53': 'Wong Tai Sin',
    '61': 'Yau Tsim',
    '62': 'Mong Kok',
    '63': 'Sham Shui Po',
    '91': 'Kwai Tsing',
    '92': 'Tsuen Wan',
    '93': 'Tuen Mun',
    '94': 'Yuen Long',
    '95': 'Tai Po'
}
outbound_df['Type'] = outbound_df['NSEARCH02_EN'].map(type_map)
outbound_df['District'] = outbound_df['NSEARCH01_EN'].map(district_map)

# Display table
display_df = outbound_df[['NAME_EN', 'ADDRESS_EN', 'Type', 'District', 'LASTUPDATE', 'LATITUDE', 'LONGITUDE']]
st.dataframe(display_df, use_container_width=True, hide_index=True)

# Pydeck map of outbound dispatches
st.subheader("Outbound Dispatch Locations")
view_state = pdk.ViewState(latitude=22.3193, longitude=114.1694, zoom=10, pitch=45)

# H3 hex layer (aggregate retailer locations)
outbound_df['hex'] = outbound_df.apply(lambda row: h3.latlng_to_cell(row['LATITUDE'], row['LONGITUDE'], 7), axis=1)
hex_agg = outbound_df.groupby('hex').size().reset_index(name='count')
hex_agg['color'] = [[189, 150, 21, 160]] * len(hex_agg)  # #bd9615 with alpha

hex_layer = pdk.Layer(
    "H3HexagonLayer",
    data=hex_agg,
    get_hexagon="hex",
    get_fill_color="color",
    get_line_color=[255, 255, 255],
    get_elevation="count * 100",
    elevation_scale=40,
    pickable=True,
)

pin_layer = pdk.Layer(
    "ScatterplotLayer",
    data=outbound_df,
    get_position=["LONGITUDE", "LATITUDE"],
    get_color=[189, 150, 21],
    get_radius=120,
    pickable=True,
)

deck = pdk.Deck(
    layers=[hex_layer, pin_layer],
    initial_view_state=view_state,
    tooltip={"html": "<b>{NAME_EN}</b><br>District: {District}<br>Update: {LASTUPDATE}"},
    map_style="mapbox://styles/mapbox/light-v10",
)

st.pydeck_chart(deck, use_container_width=True, height=600)