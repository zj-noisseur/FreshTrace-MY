pro# PutraHack AI Supply Chain: Backend Architecture & Agentic Backtesting

This document outlines the complete end-to-end architecture of the Explainable AI (XAI) backtesting pipeline built for the PutraHack Poultry pricing demonstration. 

The pipeline simulates a "blind" prediction of chicken prices using a deep learning time-series model (AutoGluon), verifies it against actual historical reality, and automatically writes a strategic explanation of the prediction's accuracy by pulling contemporary macroeconomic news from the exact time period the forecast covers.

---

## 1. System Components

The entire system is powered by three main assets orchestrated by FastAPI:

1. **The Dataset (`final_ml_dataset_weekly.csv`)**
   The core truth dataset containing weekly historical data (2021 to 2025). This feeds the AutoGluon model and provides the exact `actual_price` ground truth used to evaluate predictions.

2. **The AutoGluon Predictor (`AutogluonModels/model-v1-weekly/`)**
   A state-of-the-art `TemporalFusionTransformer` pre-trained on the historical poultry data. It ingests forward-filled covariates (e.g., currency rates, corn prices, soybean prices) to predict `ex_farm_price_rm` up to 8 weeks into the future. 

3. **The Local NPU Edge AI (`llama3.2:1b` via FastFlowLM)**
   A lightweight, offline Large Language Model capable of text-processing and inference generation without hitting major cloud apis. The pipeline queries this exact model twice per transaction to synthesize both news summaries and explain the final error margins.

---

## 2. The Agentic Pipeline Process 

This process executes linearly whenever the `/simulate_contract?target_date=YYYY-MM-DD` endpoint is called.

### Phase 1: Temporal Slicing & Prior Knowledge
*The system creates a strict simulation by physically hiding all "future" knowledge from the AI.*
1. **Truncation:** The API loads the CSV and deletes all rows occurring *after* the `target_date`. 
2. **Context Calculation:** It extracts the past 4 weeks of data (just prior to the `target_date`) to calculate the immediate "pressure" the model is currently feeling (e.g., "Corn rose 5%, Chicken fell 2%").
3. **Agentic RAG (Prior News):** The `AgenticNewsFetcher` takes the exact 4-week window leading up to the `target_date` and queries **Firecrawl** using strict keywords (`Malaysia chicken price`, `global soybean corn harvest`). 
4. **Prior Inference:** The Firecrawl results are passed to the **Local NPU LLM**, which generates a summary of the exact macroeconomic factors the system "knows" at the specified target date.

### Phase 2: Neural Network Forecasting (AutoGluon)
*The mathematical AI executes the blind future prediction.*
1. **Covariate Forward-Filling:** Since the future 8 weeks are "unknown", the pipeline assumes covariates (corn price, exchange rate) remain entirely flat for the following 8 weeks from the immediate `target_date` slice.
2. **Execution:** The `TemporalFusionTransformer` runs the prediction, outputting 8 continuous weeks of future forecasted chicken prices, bounded by `0.1` and `0.9` confidence intervals.

### Phase 3: Reality News & Explainable AI (XAI)
*The engine validates the model against reality, unearths new variables, and writes an evaluation.*
1. **Ground Truth Extraction:** The pipeline reconnects to the hidden future rows of the CSV, slicing out the exact 8 weeks of real-world `ex_farm_price_rm` that occurred *after* the `target_date`.
2. **Mathematical Validation:** A Python snippet mathematically grades the model's accuracy (e.g., `The model under-predicted reality by an average of RM 0.10`).
3. **Agentic RAG (Reality News):** The `AgenticNewsFetcher` triggers **Firecrawl** again—this time explicitly searching the *future 8 week horizon*. The NPU LLM summarizes the "unseen" macroeconomic events that occurred during the forecast period.
4. **The Final XAI Diagnosis:** `utils/xai_evaluator.py` passes the entire context (The Start Date, the AutoGluon Math, the Reality Math, the Error Margin, and the Reality News) back to the **Local NPU LLM**. 
   * The LLM assumes the persona of a Chief Strategy Officer.
   * It logically assesses *why* the mathematical forecast deviated from reality by pointing directly at the Reality News events the model was blind to (e.g., "The model under-predicted the price because a sudden supply shock hit Asia halfway through the forecast period, as confirmed by reality news.")

---

## 3. The Final Architecture Output (JSON Payload)

The unified `api.py` endpoint successfully packages this 3-stage process into a single heavily-structured JSON response, returning:

* `simulation_date`
* `agentic_prior_news` *(The news prior to forecasting)*
* `agentic_reality_news` *(The exact news occurring during the 8-week horizon)*
* `model_forecast` *(The 8 arrays of AutoGluon prediction math)*
* `ground_truth_reality` *(The 8 arrays of CSV historical reality)*
* `xai_strategic_evaluation` *(The NPU generated text explaining why the forecast succeeded or failed)*

This payload guarantees a clean, Explainable, and transparent AI implementation ready for Streamlit UI ingestion.