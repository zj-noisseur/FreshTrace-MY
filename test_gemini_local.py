import os
import argparse
from typing import Any, Dict, List

from dotenv import load_dotenv

from utils.cloud_ready.gemini_client import GeminiClient
from utils.news_fetcher import AgenticNewsFetcher
from utils.xai_evaluator import XaiEvaluator


def print_section(title: str) -> None:
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def safe_head(text: str, max_len: int = 500) -> str:
    if not text:
        return "<empty>"
    return text if len(text) <= max_len else text[:max_len] + "..."


def test_gemini_client() -> Dict[str, Any]:
    print_section("[1/4] GeminiClient.generate")
    client = GeminiClient(model_name="gemini-2.5-flash")
    prompt = "In one sentence, summarize why poultry feed cost affects chicken prices."
    response = client.generate(prompt, temperature=0.2, max_output_tokens=120)
    print("Prompt:", prompt)
    print("Response:", safe_head(response, 700))
    return {"ok": bool(response), "response": response}


def test_news_summarize() -> Dict[str, Any]:
    print_section("[2/4] AgenticNewsFetcher.summarize_news")
    fetcher = AgenticNewsFetcher()
    articles: List[Dict[str, str]] = [
        {
            "title": "Corn futures edge up as weather risks tighten supply",
            "snippet": "Corn futures rose this week on weather disruptions and export demand.",
        },
        {
            "title": "Ringgit softens versus USD in late trading",
            "snippet": "A weaker ringgit can raise imported feed costs in Malaysia.",
        },
    ]
    market_context = (
        "Over the last 4 weeks, corn_price_usd increased by 4.2% while USD/MYR rose 1.1%."
    )
    summary = fetcher.summarize_news(articles, market_context)
    print("Summary:", safe_head(summary, 700))
    return {"ok": bool(summary), "summary": summary}


def test_agentic_context(use_real_firecrawl: bool = False) -> Dict[str, Any]:
    mode_label = "REAL Firecrawl" if use_real_firecrawl else "MOCK Firecrawl"
    print_section(f"[3/4] AgenticNewsFetcher.get_agentic_context ({mode_label})")
    if not use_real_firecrawl:
        # Default mode avoids spending Firecrawl credits.
        os.environ["FIRECRAWL_API_KEY"] = "MOCK_KEY_FOR_TESTING"

    fetcher = AgenticNewsFetcher()
    payload = fetcher.get_agentic_context(
        target_date="2025-08-04",
        mode="prior",
        market_context=(
            "Corn prices rose by 3.8% and ex-farm prices rose by 1.6% in the last 4 weeks."
        ),
    )
    print("Keys:", sorted(payload.keys()))
    print("Mode:", payload.get("mode"))
    print("Queries used:", payload.get("queries_used"))
    print("Articles count:", len(payload.get("articles", [])))
    if use_real_firecrawl:
        titles = [a.get("title", "") for a in payload.get("articles", [])[:3]]
        print("Sample real article titles:", titles)
    print("LLM summary head:", safe_head(payload.get("llm_summary", ""), 700))
    return {"ok": bool(payload.get("llm_summary")), "payload": payload}


def test_xai_evaluator() -> Dict[str, Any]:
    print_section("[4/4] XaiEvaluator.evaluate_contract")
    evaluator = XaiEvaluator()
    result = evaluator.evaluate_contract(
        target_date="2025-08-04",
        prior_news_summary="Corn prices increased moderately and the ringgit weakened slightly.",
        reality_news_summary="Unexpected transport cost increases and stronger demand pushed prices higher.",
        model_forecast=[
            {"median_forecast": 8.10},
            {"median_forecast": 8.05},
            {"median_forecast": 8.00},
        ],
        ground_truth=[
            {"actual_price": 8.20},
            {"actual_price": 8.18},
            {"actual_price": 8.12},
        ],
    )
    print("Evaluation:", safe_head(result, 1000))
    return {"ok": bool(result), "result": result}


def main() -> None:
    parser = argparse.ArgumentParser(description="Local Gemini integration tests")
    parser.add_argument(
        "--use-real-firecrawl",
        action="store_true",
        help="Use FIRECRAWL_API_KEY from .env instead of mock mode",
    )
    args = parser.parse_args()

    # Override any pre-set shell env so .env values are used for local test runs.
    load_dotenv(override=True)
    print("Running local Gemini integration tests...")
    print("Python env GEMINI_API_KEY set:", "yes" if os.getenv("GEMINI_API_KEY") else "no")
    print("Configured GEMINI_MODEL:", os.getenv("GEMINI_MODEL", "<unset, will use gemini-2.5-flash>"))

    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError("GEMINI_API_KEY is missing. Set it in your .env or environment before running this script.")

    results = []
    tests = [
        ("gemini_client", test_gemini_client),
        ("news_summarize", test_news_summarize),
        (
            "agentic_context",
            lambda: test_agentic_context(use_real_firecrawl=args.use_real_firecrawl),
        ),
        ("xai_evaluator", test_xai_evaluator),
    ]

    for name, fn in tests:
        try:
            res = fn()
            ok = bool(res.get("ok"))
            results.append((name, ok, "ok" if ok else "empty response"))
        except Exception as exc:
            results.append((name, False, str(exc)))

    print_section("Summary")
    passed = 0
    for name, ok, detail in results:
        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        print(f"{status:>4} | {name:15} | {safe_head(detail, 180)}")

    print(f"\nPassed {passed}/{len(results)} tests.")
    if passed != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
