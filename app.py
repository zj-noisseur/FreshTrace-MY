# app.py
import streamlit as st
#from utils.duckdb_setup import get_duckdb_conn, ensure_distributors_loaded

st.set_page_config(page_title="FreshTrace MY", layout="wide")

st.title("FreshTrace MY")
st.caption("Safeguarding the nation's essential food supply chain with traceability and transparency")

dvs_page = st.Page("1_dvs.py", title="Veterinary Department")
farm_page = st.Page("2_farm.py", title="Farm")
distributor_page = st.Page("3_distributor.py", title="Distributor Dashboard")
retailer_page = st.Page("4_retailer.py", title="Retailer & Restaurant")

pg = st.navigation([dvs_page, farm_page, distributor_page, retailer_page])
pg.run()
