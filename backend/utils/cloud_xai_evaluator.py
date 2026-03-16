import os
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

class XaiEvaluator:
    """
    Phase 3: Explainable AI (XAI) Evaluator.
    Takes the structured time-series predictions from AutoGluon, the localized ground-truth
    reality, and the macroeconomic summary from the Agentic RAG, and uses Gemini
    to generate a strategic business assessment of the forecast.
    """

    def __init__(self):
        # Connect to Gemini API using key from .env
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            print("[XAI Warning] GEMINI_API_KEY not found in .env")
        self.client = genai.Client(api_key=api_key)
        self.llm_model = 'gemini-2.5-flash'

    def evaluate_contract(self, target_date: str, prior_news_summary: str, reality_news_summary: str, model_forecast: list, ground_truth: list) -> str:
        """
        Uses the Gemini LLM to evaluate the AutoGluon forecast alongside MACRO news, and actual outcomes.
        Calculates basic math margins to prevent small-model math hallucinations.
        """
        system_prompt = (
            "You are an expert Explainable AI (XAI) Data Scientist evaluating a machine learning model's performance in the Malaysian poultry market. "
            "You will be given the model's 8-week chicken price forecast alongside what ACTUAL prices occurred. "
            "Crucially, you will be given the macroeconomic news of what happened *during those exact 8 weeks* (the reality news). "
            "Your task is to write a clear, highly scannable evaluation. NEVER write dense paragraphs. Use **bolding** for key terms.\n"
            "Format your output strictly using these 3 bullet points:\n"
            "- **Accuracy:** [State how accurate the prediction was compared to reality based on the pre-calculated math in 1-2 short sentences]\n"
            "- **Market Drivers:** [Explain WHY the actual price moved by correlating to the 'Reality 8-Week News Summary' in 1-2 short sentences]\n"
            "- **Unforeseen Factors:** [Politely emphasize external macroeconomic shifts that influenced the market trend beyond historical patterns in 1 short sentence. Avoid framing this as an AI failure or blindspot.]"
        )
        
        # Format the forecast and ground truth securely
        forecast_str = ", ".join([f"W{i+1}: RM{f['median_forecast']}" for i, f in enumerate(model_forecast)])
        actual_str = ", ".join([f"W{i+1}: RM{a['actual_price']}" for i, a in enumerate(ground_truth)]) if ground_truth else "Not available."
        
        # Provide pre-calculated math context so the model doesn't hallucinate the difference
        math_context = ""
        if ground_truth and model_forecast and len(ground_truth) == len(model_forecast):
            differences = [a['actual_price'] - f['median_forecast'] for f, a in zip(model_forecast, ground_truth)]
            avg_diff = sum(differences) / len(differences)
            bias_trend = "under-predicted reality (was too low)" if avg_diff > 0 else "over-predicted reality (was too high)"
            math_context = f"\n[Strict Mathematical Fact]: On average, the model {bias_trend} by RM {abs(avg_diff):.2f} per kg across the 8 weeks."
        
        user_prompt = (
            f"Target Date: {target_date}\n\n"
            f"Past Market Constraints (What the AI knew): {prior_news_summary}\n\n"
            f"AI Forecast (8 weeks out): {forecast_str}\n"
            f"Actual Market Reality (8 weeks out): {actual_str}\n"
            f"{math_context}\n\n"
            f"Reality 8-Week News Summary (What ACTUALLY happened to cause reality): {reality_news_summary}\n\n"
            "Based strictly on this data and the Reality News, write your XAI evaluation:"
        )
        
        try:
            print(f"   [XAI Debug] Asking Gemini to evaluate the prediction vs reality...")
            response = self.client.models.generate_content(
                model=self.llm_model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    system_instruction=system_prompt,
                    max_output_tokens=800,
                )
            )
            return response.text.strip()
        except Exception as e:
            print(f"   [XAI Error] Evaluation Generation Failed: {e}")
            return "Error generating XAI evaluation due to LLM error."

if __name__ == "__main__":
    # Test script for the XAI Evaluator
    evaluator = XaiEvaluator()
    fake_market_context = "Over the 4 weeks leading up to 2026-02-21, global corn prices moved by 5.0%."
    fake_news_summary = "Corn harvests are strong, keeping global feed prices low."
    fake_forecast = [{"median_forecast": 6.50}, {"median_forecast": 6.55}]
    fake_truth = [{"actual_price": 6.52}, {"actual_price": 6.60}]
    
    print("Testing Evaluator...")
    result = evaluator.evaluate_contract("2026-02-21", fake_market_context, fake_news_summary, fake_forecast, fake_truth)
    print(f"\nResult: \n{result}")
