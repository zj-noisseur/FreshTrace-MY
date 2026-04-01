#!/usr/bin/env python
"""Test the Analyze Market Conditions endpoint."""

import requests
import json

response = requests.get('http://127.0.0.1:8000/simulate_contract?target_date=2025-08-04')
data = response.json()

print("\n" + "="*70)
print("🚀 ANALYZE MARKET CONDITIONS - TARGET DATE: 2025-08-04")
print("="*70)

print(f"\n✅ Status: {data['status'].upper()}")
print(f"📅 Simulation Date: {data['simulation_date']}")

print("\n" + "-"*70)
print("📊 DYNAMIC MARKET CONTEXT (Previous 4 weeks)")
print("-"*70)
print(data['dynamic_context_generated'])

print("\n" + "-"*70)
print("📈 PRIOR NEWS AGGREGATE (Market sentiment leading up to date)")
print("-"*70)
prior = data['agentic_prior_news']
if isinstance(prior, dict):
    print(f"Raw articles: {prior.get('articles_before_filter', 0)} → Filtered: {prior.get('articles_after_filter', 0)}")
    print(f"\nSummary:\n{prior.get('news_summary', 'N/A')}")
else:
    print(str(prior))

print("\n" + "-"*70)
print("🎯 REALITY NEWS AGGREGATE (Market context post-date)")
print("-"*70)
reality = data['agentic_reality_news']
if isinstance(reality, dict):
    print(f"Raw articles: {reality.get('articles_before_filter', 0)} → Filtered: {reality.get('articles_after_filter', 0)}")
    print(f"\nSummary:\n{reality.get('news_summary', 'N/A')}")
else:
    print(str(reality))

print("\n" + "-"*70)
print("💰 ML FORECAST (8-week average from AutoGluon)")
print("-"*70)
forecast = data['model_forecast']
if isinstance(forecast, dict):
    print(f"Average: RM {forecast.get('avg', 'N/A')}/kg")
    print(f"Min: RM {forecast.get('min', 'N/A')}/kg")
    print(f"Max: RM {forecast.get('max', 'N/A')}/kg")
    print(f"\nWeekly breakdown:")
    for week in forecast.get('weekly', []):
        print(f"  {week['date']}: RM {week['median_forecast']}/kg (±{week['lower_10']}-{week['upper_90']})")
else:
    print(str(forecast))

print("\n" + "-"*70)
print("📍 GROUND TRUTH (Actual market price)")
print("-"*70)
actual = data['ground_truth_reality']
if isinstance(actual, list):
    print("Weekly actual prices:")
    for week in actual:
        print(f"  {week['date']}: RM {week['actual_price']}/kg")
else:
    print(f"Actual Price: RM {actual}/kg")

print("\n" + "-"*70)
print("🤖 AI STRATEGIC EVALUATION (Why forecast vs reality)")
print("-"*70)
eval_text = data.get('xai_strategic_evaluation', '')
if isinstance(eval_text, dict):
    print(json.dumps(eval_text, indent=2))
else:
    print(eval_text)

print("\n" + "="*70)
print("✨ End of Analyze Market Conditions Report")
print("="*70 + "\n")
