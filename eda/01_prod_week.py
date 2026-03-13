import pandas as pd
from autogluon.timeseries import TimeSeriesDataFrame, TimeSeriesPredictor
from datetime import timedelta

# 1. Load & prepare
df = pd.read_csv('final_ml_dataset_weekly.csv')
df['date'] = pd.to_datetime(df['date'])
df = df[df['date'] >= '2023-11-01'].copy()

# === 2. Carve out last 8 weeks for proper backtesting ===
cutoff = df['date'].max() - pd.DateOffset(weeks=8)
train_df = df[df['date'] <= cutoff].copy()
test_df  = df[df['date'] > cutoff].copy()   # these are the "future" we will predict

print(f"Training up to: {cutoff.date()}")
print(f"Backtesting on last {len(test_df)} weeks")

# 3. Convert training data
train_df['item_id'] = 'broiler'
tsdf_train = TimeSeriesDataFrame.from_data_frame(train_df, id_column='item_id', timestamp_column='date')

# 4. Full covariates (retail + wholesale stay!)
known_covariates = [
    'retail_price_rm', 'wholesale_price_rm', 'ex_farm_spread_rm',
    'corn_price_usd', 'soybean_price_usd', 'usd_myr_rate',
    'corn_price_myr', 'soybean_price_myr'
]

predictor = TimeSeriesPredictor(
    prediction_length=8,
    target='ex_farm_price_rm',
    known_covariates_names=known_covariates,
    eval_metric='MASE',
    path='AutogluonModels/model-v1-weekly'
)

# 5. Train on cut-off data
predictor.fit(tsdf_train, presets='best_quality', time_limit=3600)

# 6. Prepare future covariates using LAST KNOWN values (conservative)
# Using W-MON to ensure dates align with the weekly Monday start from our ETL
future_dates = pd.date_range(start=cutoff + pd.DateOffset(weeks=1), periods=8, freq='W-MON')
future_cov = pd.DataFrame(index=future_dates)
for col in known_covariates:
    future_cov[col] = train_df[col].iloc[-1]   # last observed value 

future_cov['item_id'] = 'broiler'
future_cov = future_cov.reset_index().rename(columns={'index': 'timestamp'})
future_cov_ts = TimeSeriesDataFrame.from_data_frame(future_cov, id_column='item_id', timestamp_column='timestamp')

# 7. Generate backtest forecast
predictions = predictor.predict(tsdf_train, known_covariates=future_cov_ts)

# 8. Compare with actual last 8 weeks
quantiles = pd.DataFrame(predictions[['0.1', '0.5', '0.9']])
quantiles.columns = ['lower_10', 'median_forecast', 'upper_90']
quantiles = quantiles.reset_index(level='item_id', drop=True)

# Merge actuals for backtest score
actuals = test_df.set_index('date')['ex_farm_price_rm']
backtest = quantiles.join(actuals.rename('actual')).dropna()

print("\n=== BACKTEST RESULTS ===")
print(backtest.head(10))
backtest.to_csv('8week_backtest_exfarm.csv')

# Final MASE on hold-out (manual)
mase = (abs(backtest['actual'] - backtest['median_forecast']).mean()) / \
       (abs(train_df['ex_farm_price_rm'].diff()).mean())
print(f"True 8-week backtest MASE: {mase:.4f}")
