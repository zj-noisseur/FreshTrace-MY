import streamlit as st
import pandas as pd
import requests
from datetime import timedelta
import plotly.graph_objects as go
import pydeck as pdk
import json
import os

# --- CONFIGURATION ---
SHARED_DIR = os.getenv("SHARED_DIR", "../shared_data")
API_URL = os.getenv("API_URL", "http://localhost:8000/simulate_contract")
DATA_FILE = os.path.join(SHARED_DIR, "final_ml_dataset_weekly.csv")

st.set_page_config(page_title="PutraHack Contract Engine", page_icon="🐔", layout="wide")

# --- SESSION STATE INITIALIZATION ---
# This persists the data when toggling between tabs so we don't have to rerun the API
if "sim_run" not in st.session_state:
    st.session_state.sim_run = False
    st.session_state.payload = None
    st.session_state.target_date_str = None
    st.session_state.flock_size = 10000

# --- CACHED DATA LOADING ---
@st.cache_data
def load_historical_data():
    df = pd.read_csv(DATA_FILE)
    df['date'] = pd.to_datetime(df['date'])
    return df.sort_values('date')

df_historical = load_historical_data()
min_date = df_historical['date'].min().date()
absolute_max_date = df_historical['date'].max().date()
max_selectable_date = absolute_max_date - timedelta(weeks=8)
default_date = min_date + timedelta(weeks=104)

# --- UI HEADER ---
st.title("🐔 PutraHack Forward Contract Engine")
st.markdown("Structure guaranteed agricultural contracts, hedge against volatility, and consolidate volumes. Switch between the **Market Analysis** and **Contract Builder** tabs to proceed.")
st.divider()

# --- MAIN TABS ---
tab_market, tab_contract = st.tabs(["📊 Step 1: Market Analysis & XAI Diagnostics", "🤝 Step 2: Forward Contract Builder"])

# ==========================================
# TAB 1: MARKET ANALYSIS
# ==========================================
with tab_market:
    col1, col2 = st.columns([1, 3])
    
    with col1:
        st.subheader("Market Parameters")
        st.info(f"Available Data Horizon:\n**{min_date}** to **{absolute_max_date}**")
        selected_date = st.date_input("Contract Start Date:", min_value=min_date, max_value=max_selectable_date, value=default_date)
        input_flock_size = st.number_input("Estimated Flock Size (kg):", min_value=1000, max_value=100000, value=st.session_state.flock_size, step=1000)
        
        if st.button("🚀 Analyze Market Conditions", use_container_width=True, type="primary"):
            st.session_state.flock_size = input_flock_size
            st.session_state.target_date_str = selected_date.strftime('%Y-%m-%d')
            
            with st.spinner("Processing Agentic FastFlowLM Backtest & Time Series Forecasting..."):
                try:
                    response = requests.get(f"{API_URL}?target_date={st.session_state.target_date_str}")
                    if response.status_code == 200:
                        st.session_state.payload = response.json()
                        st.session_state.sim_run = True
                    else:
                        st.error(f"API Error {response.status_code}: {response.text}")
                except Exception as e:
                    st.error(f"Backend Connection Error: {e}")

    with col2:
        if st.session_state.sim_run and st.session_state.payload:
            payload = st.session_state.payload
            
            # --- PLOTLY CHART ---
            st.subheader("📈 Projected Ex-Farm Price vs Reality")
            past_context_limit = pd.to_datetime(st.session_state.target_date_str).date() - timedelta(weeks=20)
            past_df = df_historical[(df_historical['date'].dt.date >= past_context_limit) & (df_historical['date'].dt.date <= pd.to_datetime(st.session_state.target_date_str).date())]
            
            f_data = payload.get("model_forecast", [])
            f_dates = [x['date'] for x in f_data]
            f_median = [x['median_forecast'] for x in f_data] 
            f_low = [x['lower_10'] for x in f_data] 
            f_high = [x['upper_90'] for x in f_data]
            
            r_data = payload.get("ground_truth_reality", [])
            r_dates = [x['date'] for x in r_data] 
            r_actuals = [x['actual_price'] for x in r_data]
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=past_df['date'], y=past_df['ex_farm_price_rm'], mode='lines', name='Historical Price', line=dict(color='gray', width=2)))
            fig.add_trace(go.Scatter(x=f_dates + f_dates[::-1], y=f_high + f_low[::-1], fill='toself', fillcolor='rgba(0, 176, 246, 0.2)', line=dict(color='rgba(255,255,255,0)'), name='Volatility Risk Zone', showlegend=True))
            fig.add_trace(go.Scatter(x=f_dates, y=f_median, mode='lines+markers', name='Predicted Market Price', line=dict(color='rgb(0, 176, 246)', width=3, dash='dash')))
            fig.add_trace(go.Scatter(x=r_dates, y=r_actuals, mode='lines+markers', name='Actual Recorded Price (Backtest)', line=dict(color='rgb(231, 107, 243)', width=3)))
            
            fig.update_layout(yaxis_title="Price (RM)", xaxis_title="Date", template="plotly_dark", legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
            st.plotly_chart(fig, use_container_width=True)

            st.divider()

            # --- EXPLAINABLE AI DIAGNOSTIC SECTIONS ---
            # Unhidden, Explicit XAI Rendering
            st.subheader("🧠 Explainable AI: Strategy & Market Signals")
            
            # Extract and render dynamic context as metric cards
            dyn_ctx = payload.get("dynamic_context", {})
            st.caption(f"**Trailing 4-Week Reference Window:** Local macroeconomic data available prior to the '{st.session_state.target_date_str}' projection.")
            if "metrics" in dyn_ctx:
                mx = dyn_ctx["metrics"]
                cx1, cx2 = st.columns(2)
                cx1.metric(
                    "Global Corn Avg", 
                    f"${mx.get('corn_end_usd', 0):.2f}", 
                    delta=f"{mx.get('corn_trend_pct', '0%')} (was ${mx.get('corn_start_usd', 0):.2f})",
                    delta_color="inverse"
                )
                cx2.metric(
                    "Local Ex-Farm Chicken", 
                    f"RM {mx.get('chicken_end_rm', 0):.2f}", 
                    delta=f"{mx.get('chicken_trend_pct', '0%')} (was RM {mx.get('chicken_start_rm', 0):.2f})",
                    delta_color="off"
                )
            else:
                st.caption(f"**Dynamic Model Context:** {payload.get('dynamic_context_generated', 'Data not available.')}")
            
            st.divider()
            
            st.markdown("### 📋 AI Strategic Diagnosis")
            eval_text = payload.get("xai_strategic_evaluation", "Error fetching evaluation.")
            
            # Allow rollback fallback to old Blindspots label if currently running the prior evaluation call
            if "**Accuracy:**" in eval_text and "**Market Drivers:**" in eval_text and ("**AI Blindspots:**" in eval_text or "**Unforeseen Factors:**" in eval_text):
                try:
                    p1 = eval_text.split("**Accuracy:**")[1]
                    acc_part = p1.split("- **Market Drivers:**")[0].strip() if "- **Market Drivers:**" in p1 else p1.split("**Market Drivers:**")[0].strip()
                    
                    p2 = eval_text.split("**Market Drivers:**")[1]
                    if "**AI Blindspots:**" in eval_text:
                        drv_part = p2.split("- **AI Blindspots:**")[0].strip() if "- **AI Blindspots:**" in p2 else p2.split("**AI Blindspots:**")[0].strip()
                        blind_part = eval_text.split("**AI Blindspots:**")[1].strip()
                    else:
                        drv_part = p2.split("- **Unforeseen Factors:**")[0].strip() if "- **Unforeseen Factors:**" in p2 else p2.split("**Unforeseen Factors:**")[0].strip()
                        blind_part = eval_text.split("**Unforeseen Factors:**")[1].strip()
                    
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        with st.container(border=True):
                            st.markdown("#### 🎯 Accuracy Metric")
                            st.write(acc_part)
                    with c2:
                        with st.container(border=True):
                            st.markdown("#### 📊 Market Drivers")
                            st.write(drv_part)
                    with c3:
                        with st.container(border=True):
                            st.markdown("#### 🔍 Unforeseen Factors")
                            st.write(blind_part)
                except Exception:
                    st.success(eval_text)
            else:
                st.success(eval_text)
            
            st.divider()    
            
            st.markdown("### Explicit News & Market Drivers")
            tab_n1, tab_n2 = st.tabs(["🌎 Events During Contract Window (Reality)", "🕰️ Prior Market Conditions"])
            
            with tab_n1:
                reality_payload = payload.get("agentic_reality_news", {})
                st.info(reality_payload.get("llm_summary", "No summary available."))
                for article in reality_payload.get("articles", []):
                    with st.container(border=True):
                        st.markdown(f"##### [{article['title']}]({article['source']})")
                        st.caption(f"📅 {article.get('date', 'N/A')} &nbsp; | &nbsp; 🔗 {article['source'][:65]}...")
                        st.write(article['snippet'])
                    
            with tab_n2:
                prior_payload = payload.get("agentic_prior_news", {})
                st.info(prior_payload.get("llm_summary", "No summary available."))
                for article in prior_payload.get("articles", []):
                    with st.container(border=True):
                        st.markdown(f"##### [{article['title']}]({article['source']})")
                        st.caption(f"📅 {article.get('date', 'N/A')} &nbsp; | &nbsp; 🔗 {article['source'][:65]}...")
                        st.write(article['snippet'])
                        
        else:
            st.info("👈 Set your parameters and click **Analyze Market Conditions** to evaluate the data.")


# ==========================================
# TAB 2: CONTRACT ENGINE
# ==========================================
with tab_contract:
    if not st.session_state.sim_run:
        st.warning("Please analyze the market in Step 1 before structuring a contract.")
    else:
        st.header("Step 2: Structure Forward Contract")
        
        f_low = [x['lower_10'] for x in st.session_state.payload.get("model_forecast", [])]
        conservative_lock_price = (sum(f_low) / len(f_low)) + 0.10 if f_low else 0
        flock_qty = st.session_state.flock_size
        
        contract_mode = st.radio("Select Contract Scope:", ["🤵 Individual Independent Operator", "🤝 Cooperative Block (Aggregated)"], horizontal=True)
        st.divider()
        
        if contract_mode == "🤵 Individual Independent Operator":
            st.subheader("Single Operator Agreement")
            expected_revenue = flock_qty * conservative_lock_price
            
            cA, cB, cC = st.columns(3)
            cA.metric("Calculated Guaranteed Price", f"RM {conservative_lock_price:.2f} / kg", delta="Volatility buffer applied")
            cB.metric("Contract Value", f"RM {expected_revenue:,.2f}", f"Volume: {flock_qty:,} kg")
            cC.metric("Payment Terms", "21 Days", "Standard terms")
            
            st.write("---")
            if st.button("📥 Generate & Download SPA Document (PDF)", type="primary"): 
                st.toast("PDF Generation routing triggered!", icon="⏳")

        else:
            # COOPERATIVE MODE
            st.subheader("Cooperative Clustering Engine")
            st.markdown("Negotiate as a single entity with institutional integrators by mathematically combining your quota with nearby independent operators.")
            
            map_col, details_col = st.columns([1, 1])
            
            with details_col:
                mock_coop_volume = 97000
                total_volume = mock_coop_volume + flock_qty
                coop_price_premium = conservative_lock_price + 0.15 
                coop_revenue = total_volume * coop_price_premium
                my_revenue = flock_qty * coop_price_premium
                
                st.info(f"📍 **System Matched Cluster:** Central Peninsular Block #A21")
                
                metric1, metric2 = st.columns(2)
                metric1.metric("Block Lock Price", f"RM {coop_price_premium:.2f} / kg", delta="+RM 0.15 Cooperative Premium")
                metric2.metric("Total Block Volume", f"{total_volume:,} kg", f"Your share: {flock_qty:,} kg")
                
                st.write(f"**Your Individual Revenue:** RM {my_revenue:,.2f}")
                st.write(f"**Gross Cooperative Revenue:** RM {coop_revenue:,.2f}")
                
                st.write("---")
                if st.button("🤝 Commit to Cluster & Generate Block SPA Form", type="primary"): 
                    st.toast("Clustered PDF Routing Enabled!", icon="🚀")

            with map_col:
                st.write("**Local Aggregation Map (Live Cluster Formulation):**")
                
                layers = []
                # Render geo-border if available based on your util/map.py
                geo_path = "data/MY.json"
                if os.path.exists(geo_path):
                    with open(geo_path, "r") as f:
                        my_geo = json.load(f)
                    geo_layer = pdk.Layer(
                        "GeoJsonLayer",
                        data=my_geo,
                        stroked=True,
                        filled=True,
                        get_fill_color=[60, 60, 60, 50],
                        get_line_color=[180, 180, 180, 120],
                        line_width_min_pixels=1
                    )
                    layers.append(geo_layer)

                mock_farmers = pd.DataFrame([
                    {"name": "Ahmad Poultry", "lat": 3.5, "lon": 102.5, "capacity": 15000, "type": "Open House", "color": [200, 50, 50, 180]},
                    {"name": "Broiler Selatan", "lat": 2.8, "lon": 102.8, "capacity": 45000, "type": "Closed House", "color": [200, 50, 50, 180]},
                    {"name": "Hassan Enterprise", "lat": 3.1, "lon": 102.0, "capacity": 12000, "type": "Open House", "color": [200, 50, 50, 180]},
                    {"name": "Your Selected Farm", "lat": 2.9, "lon": 102.3, "capacity": flock_qty, "type": "Target Farm", "color": [50, 220, 100, 200]}
                ])
                
                point_layer = pdk.Layer(
                    "ScatterplotLayer",
                    data=mock_farmers,
                    get_position='[lon, lat]',
                    get_fill_color='color',
                    get_radius='capacity * 0.4', 
                    radius_min_pixels=8,
                    pickable=True
                )
                layers.append(point_layer)
                
                view_state = pdk.ViewState(latitude=3.1, longitude=102.4, zoom=6.5, pitch=35)
                
                r = pdk.Deck(
                    layers=layers,
                    initial_view_state=view_state,
                    tooltip={"text": "{name}\nCapacity: {capacity} kg\nFarm Type: {type}"},
                    map_style=pdk.map_styles.DARK
                )
                st.pydeck_chart(r, use_container_width=True)
