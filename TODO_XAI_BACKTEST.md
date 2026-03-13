# Explainable AI (XAI) Forward Contract Backtesting Engine

**Objective:** Build a fully automated backtesting simulator that allows users to pick a historical date, simulate the exact information asymmetry a farmer would have faced on that date when generating a Forward Contract, and use an LLM combined with historical news to evaluate and explain the model's performance against reality. The LLM must operate autonomously without user prompting.

## 1. News Ingestion & Context Truncation Pipeline
- [ ] **Implement Historical News Fetcher (`utils/news_fetcher.py`)**
  - Limit sources strictly to: **The Edge Malaysia**, **Bloomberg**, and **Reuters**.
  - Implement categorized query structure:
    1. **Covariates**: (e.g., "Corn futures", "Soybean meal prices", "USD MYR forecast")
    2. **Local Market**: (e.g., "Malaysia chicken price", "Malaysia poultry farming")
    3. **Exogenous Shocks**: (e.g., "Malaysia poultry subsidy", "Avian flu", "Newcastle disease")
  - Build a function: etch_news(start_date, end_date, query).
- [ ] **Strict Temporal Truncation (The "Prior" State)**  
  - Given the user's selected 	arget_date, fetch the news exclusively from 	arget_date - 4 weeks up to the 	arget_date.
- [ ] **Strict Temporal Extraction (The "Reality" State)**  
  - Fetch news from 	arget_date up to 	arget_date + 8 weeks (to match the broiler cycle contract horizon).

## 2. API Endpoint & Data Slicing (pi.py)
- [ ] **Create /simulate_contract Endpoint**
  - Accepts a 	arget_date (must be in the past, e.g., "2024-05-01").
- [ ] **Time-Series Matrix Truncation**
  - Read inal_ml_dataset_weekly.csv and rigorously slice off all rows > target_date.
  - Pass this truncated dataset to AutoGluon's TemporalFusionTransformer.
  - Instruct AutoGluon to predict exactly 8 weeks forward (the duration of the Forward Contract).
- [ ] **Reality Extraction**
  - Extract the actual ex_farm_price_rm and covariate values from the dataset for those 8 "future" weeks to act as the Ground Truth.

## 3. Autonomous Dual-Phase LLM Integration
*(No user prompts allowed. The system will format strict system prompts under the hood).*
- [ ] **Setup LLM Client** (OpenAI, Gemini, or Claude).
- [ ] **LLM Output 1: "The Day-Zero Explanation"**
  - *Inputs to LLM:* The current flat-projected feed covariates + auto-gluon prediction boundaries + **Prior State News**.
  - *System Prompt Task:* Based strictly on the news provided up to this date and the model's 8-week trajectory, write a 1-paragraph advisory to the farmer explaining *why* the model is predicting this price for their Forward Contract. (e.g., "We are projecting an increase in your ex-farm price lock because recent news from Brazil indicates soybean shortages, which will drive your feed costs up. The model is widening the probability band due to recent MYR volatility.")
- [ ] **LLM Output 2: "The Post-Mortem Reality Check"**
  - *Inputs to LLM:* The AI's Day-Zero prediction + The exact Ground Truth reality data + **Reality State News**.
  - *System Prompt Task:* Write an unbiased post-mortem. Did the model's forward contract price hold up against reality? If the model was wrong, use the future news to explain why (e.g., "The model predicted RM 6.50 but the actual price collapsed to RM 5.80 because, as seen in the news, the government unexpectedly lifted import restrictions in Week 3, flooding the market. Independent farmers who locked in the contract at RM 6.50 were successfully hedged against this crash.")

## 4. Forward Contract Generation Synthesis
- [ ] **Calculate Contract Value**
  - From the AI's Day-Zero prediction, extract the Median (or 25th percentile) to act as the "Locked Contract Price" for the simulated 8-week tenor.
- [ ] **Calculate Hedging Effectiveness**
  - Calculate the financial difference between what the farmer would have received by selling dynamically on the open market (Ground Truth actuals) vs. signing the Forward Contract at the Model's locked price.

## 5. Visual Output Synthesis (utils/plotter.py)
- [ ] **Generate Simulation Graph**
  - Plot a vertical line at 	arget_date (Contract Sign Date).
  - Left of line: Historic ex_farm_price_rm (solid black).
  - Right of line: Actual ex_farm_price_rm reality trajectory (solid blue).
  - Right of line: AutoGluon predicted Median (dotted red) with 10th-90th quantile shaded fan bands.
- [ ] **API Payload Assembly**
  - Ensure the /simulate_contract endpoint returns the JSON payload containing:
    1. The Image/Graph Data.
    2. The "Day-Zero" LLM Explanation.
    3. The "Post-Mortem Reality" LLM Analysis.
    4. The Calculated Hedging Effectiveness (Money saved/lost by signing the contract).
