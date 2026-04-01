# app.py
import streamlit as st
#from utils.duckdb_setup import get_duckdb_conn, ensure_distributors_loaded

st.set_page_config(page_title="FreshTrace MY", layout="wide")

st.title("FreshTrace MY")
st.caption("Safeguarding the nation's essential food supply chain with traceability and transparency")


farm_page = st.Page("farm.py", title="Farm")
gpo_page = st.Page("retailer_gpo.py", title="Retailer - Group Purchasing")
retailer_page = st.Page("retailer_market.py", title="Retailer - Market Intelligence")

pg = st.navigation([farm_page, gpo_page, retailer_page])
pg.run()
