from typing import List

from dotenv import load_dotenv

from .gemini_client import GeminiClient

load_dotenv()


class XaiEvaluator:
    """Cloud-ready XAI evaluator using Gemini."""

    def __init__(self):
        self.gemini = GeminiClient()

    def evaluate_contract(
        self,
        target_date: str,
        prior_news_summary: str,
        reality_news_summary: str,
        model_forecast: List[dict],
        ground_truth: List[dict],
    ) -> str:
        system_prompt = (
            "You are an expert Explainable AI (XAI) Data Scientist evaluating a machine learning "
            "model's performance in the Malaysian poultry market. You will be given the model's "
            "8-week chicken price forecast alongside what ACTUAL prices occurred. Crucially, you "
            "will be given the macroeconomic news of what happened during those exact 8 weeks "
            "(the reality news). Your task is to write a highly analytical evaluation paragraph. "
            "You MUST: 1) Explicitly state how accurate the prediction was compared to reality "
            "based on the pre-calculated math. 2) Explain why the actual price moved the way it "
            "did by directly correlating the error or trend to the reality summary. "
            "3) Conclude whether the AI missed a sudden market shift during the 8 weeks. "
            "Limit to one dense paragraph, max 6 sentences."
        )

        forecast_str = ", ".join([f"W{i + 1}: RM{f['median_forecast']}" for i, f in enumerate(model_forecast)])
        actual_str = (
            ", ".join([f"W{i + 1}: RM{a['actual_price']}" for i, a in enumerate(ground_truth)])
            if ground_truth
            else "Not available."
        )

        math_context = ""
        if ground_truth and model_forecast and len(ground_truth) == len(model_forecast):
            differences = [a["actual_price"] - f["median_forecast"] for f, a in zip(model_forecast, ground_truth)]
            avg_diff = sum(differences) / len(differences)
            bias_trend = (
                "under-predicted reality (was too low)" if avg_diff > 0 else "over-predicted reality (was too high)"
            )
            math_context = (
                "[Strict Mathematical Fact]: On average, the model "
                f"{bias_trend} by RM {abs(avg_diff):.2f} per kg across the 8 weeks."
            )

        user_prompt = (
            f"Target Date: {target_date}\n\n"
            f"Past Market Constraints (What the AI knew): {prior_news_summary}\n\n"
            f"AI Forecast (8 weeks out): {forecast_str}\n"
            f"Actual Market Reality (8 weeks out): {actual_str}\n"
            f"{math_context}\n\n"
            f"Reality 8-Week News Summary: {reality_news_summary}\n\n"
            "Based strictly on this data and the Reality News, write your XAI evaluation."
        )

        prompt = f"{system_prompt}\n\n{user_prompt}"

        try:
            print("   [XAI Debug] Asking Gemini to evaluate prediction vs reality...")
            result = self.gemini.generate(prompt, temperature=0.3, max_output_tokens=260)
            return result or "Error generating XAI evaluation due to empty LLM response."
        except Exception as e:
            print(f"   [XAI Error] Evaluation Generation Failed: {e}")
            return "Error generating XAI evaluation due to LLM error."
