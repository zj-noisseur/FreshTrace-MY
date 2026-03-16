import streamlit as st
import pandas as pd
import requests
from datetime import timedelta
import plotly.graph_objects as go

# --- CONFIGURATION ---
API_URL = "http://localhost:8002/simulate_contract"
DATA_FILE = "final_ml_dataset_weekly.csv"

st.set_page_config(
    page_title="PutraHack XAI Backtesting UI",
    page_icon="🐔",
    layout="wide"
)

# --- CACHED DATA LOADING ---
@st.cache_data
def load_historical_data():
    df = pd.read_csv(DATA_FILE)
    df['date'] = pd.to_datetime(df['date'])
    return df.sort_values('date')

df_historical = load_historical_data()

# Calculate constraints for the DatePicker
min_date = df_historical['date'].min().date()
absolute_max_date = df_historical['date'].max().date()

# Enforce an 8-week runway so we always have Reality Ground Truth
max_selectable_date = absolute_max_date - timedelta(weeks=8)
default_date = min_date + timedelta(weeks=104) # Default to 2 years into the dataset

# --- UI HEADER ---
st.title("🐔 PutraHack XAI Backtesting & Strategy Engine")
st.markdown("""
Welcome to the Explainable AI (XAI) Backtesting demonstrator. Select a target date in the past. 
The system will **truncate** all knowledge beyond that date, run a blind **8-week forward contract** 
forecast using AutoGluon (TemporalFusionTransformer), and then use a Local NPU Edge Model (Llama 3.2:1B) 
to pull actual historical macroeconomic news to explain the variance between the mathematical forecast and actual reality.
""")

st.divider()

# --- SIDEBAR / CONTROLS ---
col1, col2 = st.columns([1, 3])

with col1:
    st.subheader("Simulation Parameters")
    st.info(f"Dataset Range:\n{min_date}  to  {absolute_max_date}")
    
    selected_date = st.date_input(
        "Select Target Date (Start of 8-Week Contract):",
        min_value=min_date,
        max_value=max_selectable_date,
        value=default_date
    )
    
    run_sim = st.button("🚀 Run XAI Simulation", use_container_width=True, type="primary")

# --- MAIN ENGINE LOGIC ---
if run_sim:
    target_date_str = selected_date.strftime('%Y-%m-%d')
    
    with st.spinner(f"Initiating Agentic Backtest for {target_date_str}... This takes ~2-3 minutes (FastFlowLM NPU + AutoGluon Matrix mapping)..."):
        try:
            # Hit the FastAPI Backend
            response = requests.get(f"{API_URL}?target_date={target_date_str}")
            if response.status_code == 200:
                payload = response.json()
                
                # --- PLOTLY CHART GENERATION ---
                st.subheader("📈 Forecast vs Reality Variance")
                
                # 1. Get past historical data for context (trailing 20 weeks)
                past_context_limit = selected_date - timedelta(weeks=20)
                past_df = df_historical[
                    (df_historical['date'].dt.date >= past_context_limit) & 
                    (df_historical['date'].dt.date <= selected_date)
                ]
                
                # 2. Extract arrays from payload
                forecast_data = payload.get("model_forecast", [])
                reality_data = payload.get("ground_truth_reality", [])
                
                f_dates = [x['date'] for x in forecast_data]
                f_median = [x['median_forecast'] for x in forecast_data]
                f_low = [x['lower_10'] for x in forecast_data]
                f_high = [x['upper_90'] for x in forecast_data]
                
                r_dates = [x['date'] for x in reality_data]
                r_actuals = [x['actual_price'] for x in reality_data]
                
                # Setup Figure
                fig = go.Figure()
                
                # Trace 1: Historical Context
                fig.add_trace(go.Scatter(
                    x=past_df['date'], y=past_df['ex_farm_price_rm'],
                    mode='lines', name='Historical Known Price',
                    line=dict(color='gray', width=2)
                ))
                
                # Trace 2 & 3: Forecast bounds (Shaded Area)
                fig.add_trace(go.Scatter(
                    x=f_dates + f_dates[::-1], 
                    y=f_high + f_low[::-1],
                    fill='toself',
                    fillcolor='rgba(0, 176, 246, 0.2)',
                    line=dict(color='rgba(255,255,255,0)'),
                    name='80% Confidence Interval',
                    hoverinfo="skip",
                    showlegend=True
                ))
                
                # Trace 4: Forecast Median
                fig.add_trace(go.Scatter(
                    x=f_dates, y=f_median,
                    mode='lines+markers', name='AutoGluon Median Forecast',
                    line=dict(color='rgb(0, 176, 246)', width=3, dash='dash')
                ))
                
                # Trace 5: The Actual Ground Truth Reality
                fig.add_trace(go.Scatter(
                    x=r_dates, y=r_actuals,
                    mode='lines+markers', name='Actual Ground Truth (Reality)',
                    line=dict(color='rgb(231, 107, 243)', width=3)
                ))
                
                # Layout
                fig.update_layout(
                    title=f"8-Week Chicken Price Contract Evaluation from {target_date_str}",
                    yaxis_title="Price (RM)",
                    xaxis_title="Date",
                    hovermode="x unified",
                    template="plotly_dark",
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                )
                
                # Render Chart
                st.plotly_chart(fig, use_container_width=True)
                
                st.divider()
                
                # --- EXPLAINABLE AI DIAGNOSTIC SECTIONS ---
                st.subheader("🧠 Explainable AI Diagnosis")
                st.caption(f"**Calculated Dynamic Context:** {payload.get('dynamic_context_generated', '')}")
                
                # Render the final strategic evaluation prominently
                st.success("### Chief Strategy Officer: Market Diagnosis\n\n" + payload.get("xai_strategic_evaluation", "Error fetching evaluation."))
                
                st.markdown("### Agentic News Context")
                tab1, tab2 = st.tabs(["🌎 Reality News (Occurred during Forecast Window)", "🕰️ Prior News (Known to Model)"])
                
                with tab1:
                    reality_payload = payload.get("agentic_reality_news", {})
                    st.write("**Llama 3.2:1b Summary:**")
                    st.info(reality_payload.get("llm_summary", "No summary available."))
                    st.write("**Articles Fetched (Firecrawl V2):**")
                    for article in reality_payload.get("articles", []):
                        with st.container(border=True):
                            st.markdown(f"##### [{article['title']}]({article['source']})")
                            st.caption(f"📅 {article.get('date', 'N/A')} &nbsp; | &nbsp; 🔗 {article['source'][:65]}...")
                            st.write(article['snippet'])
                        
                with tab2:
                    prior_payload = payload.get("agentic_prior_news", {})
                    st.write("**Llama 3.2:1b Summary:**")
                    st.info(prior_payload.get("llm_summary", "No summary available."))
                    st.write("**Articles Fetched (Firecrawl V2):**")
                    for article in prior_payload.get("articles", []):
                        with st.container(border=True):
                            st.markdown(f"##### [{article['title']}]({article['source']})")
                            st.caption(f"📅 {article.get('date', 'N/A')} &nbsp; | &nbsp; 🔗 {article['source'][:65]}...")
                            st.write(article['snippet'])
                        
            else:
                st.error(f"Failed to run simulation. Status Code: {response.status_code}")
                st.write(response.text)
                
        except Exception as e:
            st.error(f"Connection error to FastAPI Backend: {e}")
            st.caption("Did you ensure `api.py` is currently running? Execute `uvicorn api:app --reload` first.")
