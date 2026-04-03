from utils.cloud_ready.gemini_client import GeminiClient

class XaiEvaluator:
    """
    Phase 3: Explainable AI (XAI) Evaluator.
    Takes the structured time-series predictions from AutoGluon, the localized ground-truth
    reality, and the macroeconomic summary from the Agentic RAG, and uses the local NPU LLM
    to generate a strategic business assessment of the forecast.
    """

    def __init__(self):
        self.gemini = GeminiClient(model_name="gemini-2.5-flash")
        self.llm_model = "gemini-2.5-flash"

    def evaluate_contract(self, target_date: str, prior_news_summary: str, reality_news_summary: str, model_forecast: list, ground_truth: list, style: str = "paragraph") -> str:
        """
        Uses the local LLM to evaluate the AutoGluon forecast alongside MACRO news, and actual outcomes.
        Calculates basic math margins to prevent small-model math hallucinations.
        """
        if style == "bullets":
            system_prompt = (
                "You are an expert Explainable AI (XAI) Data Scientist evaluating a machine learning model's performance in the Malaysian poultry market. "
                "You will be given the model's 8-week chicken price forecast alongside what ACTUAL prices occurred. "
                "Crucially, you will be given the macroeconomic news of what happened *during those exact 8 weeks* (the reality news). "
                "Your task is to write a highly analytical evaluation. You MUST: "
                "1) Explicitly state how accurate the prediction was compared to reality based on the pre-calculated math. "
                "2) Explain WHY the actual price moved the way it did by directly correlating the error/trend to the 'Reality 8-Week News Summary'. "
                "3) Conclude on whether the AI missed a sudden market shift that occurred during the 8 weeks. "
                "Return 5-7 bullet points, each starting with '- '. Keep the total length roughly 120-180 words and end with a complete sentence."
            )
        else:
            system_prompt = (
                "You are an expert Explainable AI (XAI) Data Scientist evaluating a machine learning model's performance in the Malaysian poultry market. "
                "You will be given the model's 8-week chicken price forecast alongside what ACTUAL prices occurred. "
                "Crucially, you will be given the macroeconomic news of what happened *during those exact 8 weeks* (the reality news). "
                "Your task is to write a highly analytical evaluation. You MUST: "
                "1) Explicitly state how accurate the prediction was compared to reality based on the pre-calculated math. "
                "2) Explain WHY the actual price moved the way it did by directly correlating the error/trend to the 'Reality 8-Week News Summary'. "
                "3) Conclude on whether the AI missed a sudden market shift that occurred during the 8 weeks. "
                "Write 2-3 paragraphs totaling roughly 200-300 words, ending with a complete sentence."
            )
        
        # Format the forecast and ground truth securely
        forecast_str = ", ".join([f"W{i+1}: RM{f['median_forecast']}" for i, f in enumerate(model_forecast)])
        actual_str = ", ".join([f"W{i+1}: RM{a['actual_price']}" for i, a in enumerate(ground_truth)]) if ground_truth else "Not available."
        
        # Provide pre-calculated math context so the 1B parameter model doesn't hallucinate the difference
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
            print(f"   [XAI Debug] Asking {self.llm_model} to evaluate the prediction vs reality...")
            prompt = f"{system_prompt}\n\n{user_prompt}"
            response = self.gemini.generate(
                prompt,
                temperature=0.3,
                max_output_tokens=2048,
            )
            return response or "Error generating XAI evaluation due to empty LLM response."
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