import os
from datetime import datetime, timedelta
from typing import Dict, List

from dotenv import load_dotenv
from firecrawl import FirecrawlApp

from .gemini_client import GeminiClient

load_dotenv()


class AgenticNewsFetcher:
    """Cloud-ready news fetcher using Firecrawl + Gemini summarization."""

    FIXED_QUERIES = [
        "Malaysia chicken price",
        "global soybean corn harvest",
        "Malaysia USD MYR inflation",
    ]

    def __init__(self):
        self.firecrawl_api_key = os.getenv("FIRECRAWL_API_KEY")
        self.gemini = GeminiClient()

        if self.firecrawl_api_key and self.firecrawl_api_key != "MOCK_KEY_FOR_TESTING":
            self.firecrawl_client = FirecrawlApp(api_key=self.firecrawl_api_key)
        else:
            self.firecrawl_client = None

    def summarize_news(self, articles: List[Dict], market_context: str) -> str:
        if not articles:
            return "No relevant news found for this period to summarize."

        news_text = "\n".join(
            [f"- {a['title']}: {a['snippet']}" for a in articles if "No Results Found" not in a.get("title", "")]
        )
        if not news_text.strip():
            return "No relevant news found for this period."

        prompt = (
            "You are an expert agricultural economist. I will provide a snapshot of actual "
            "market data alongside a list of recent news headlines and snippets. "
            "Write a single, concise paragraph (maximum 4 sentences) summarizing the macroeconomic environment "
            "and its pressure on the poultry market.\n\n"
            f"Market Data:\n{market_context}\n\n"
            f"Recent News:\n{news_text}\n\n"
            "Please summarize the economic pressures."
        )

        try:
            print("   [LLM Debug] Asking Gemini to summarize the news...")
            summary = self.gemini.generate(prompt, temperature=0.3, max_output_tokens=220)
            return summary or "Error generating summary due to empty LLM response."
        except Exception as e:
            print(f"   [LLM Error] Summary Generation Failed: {e}")
            return "Error generating summary due to LLM timeout."

    def fetch_articles_for_query(self, start_date: str, end_date: str, query: str) -> List[Dict]:
        if self.firecrawl_api_key == "MOCK_KEY_FOR_TESTING" or not self.firecrawl_client:
            return self._generate_mock_news(start_date, end_date, query)

        try:
            enhanced_query = f"{query} news between {start_date} and {end_date}"
            response = self.firecrawl_client.search(query=enhanced_query, limit=3)

            articles: List[Dict] = []
            results_data = []
            if hasattr(response, "web") and response.web:
                results_data = response.web
            elif isinstance(response, dict):
                results_data = response.get("data", response.get("web", []))
            elif isinstance(response, list):
                results_data = response

            for item in results_data:
                if hasattr(item, "url"):
                    url = item.url
                    title = getattr(item, "title", "Unknown Title") or "Unknown Title"
                    desc = getattr(item, "description", "") or getattr(item, "markdown", "") or ""
                else:
                    url = item.get("url", "Web Search")
                    title = item.get("title", "Unknown Title") or "Unknown Title"
                    desc = item.get("description", "") or item.get("markdown", "") or ""

                articles.append(
                    {
                        "date": end_date,
                        "source": url,
                        "title": title,
                        "snippet": desc[:200] + "...",
                    }
                )

            if not articles:
                articles.append(
                    {
                        "date": end_date,
                        "source": "System API",
                        "title": f"No Results Found for: '{query}'",
                        "snippet": (
                            f"The query '{query}' did not return any historical articles between "
                            f"{start_date} and {end_date}."
                        ),
                    }
                )

            return articles
        except Exception as e:
            print(f"Error fetching news for '{query}': {e}")
            return []

    def get_agentic_context(self, target_date: str, mode: str, market_context: str) -> Dict:
        target_dt = datetime.strptime(target_date, "%Y-%m-%d")
        dynamic_queries = self.FIXED_QUERIES
        all_articles: List[Dict] = []

        if mode == "prior":
            start_dt = target_dt - timedelta(weeks=4)
            end_dt = target_dt
            start_str = start_dt.strftime("%Y-%m-%d")
            end_str = end_dt.strftime("%Y-%m-%d")
            for q in dynamic_queries:
                all_articles.extend(self.fetch_articles_for_query(start_str, end_str, q))

        elif mode == "reality":
            chunk_configs = [
                (target_dt, target_dt + timedelta(weeks=3)),
                (target_dt + timedelta(weeks=3), target_dt + timedelta(weeks=6)),
                (target_dt + timedelta(weeks=6), target_dt + timedelta(weeks=8)),
            ]
            for chunk_start, chunk_end in chunk_configs:
                s_str = chunk_start.strftime("%Y-%m-%d")
                e_str = chunk_end.strftime("%Y-%m-%d")
                for q in dynamic_queries:
                    all_articles.extend(self.fetch_articles_for_query(s_str, e_str, q))

        summary = self.summarize_news(all_articles, market_context)
        return {
            "mode": mode,
            "target_date": target_date,
            "queries_used": dynamic_queries,
            "llm_summary": summary,
            "articles": all_articles,
        }

    def _generate_mock_news(self, start_date: str, end_date: str, query: str) -> List[Dict]:
        return [
            {
                "date": start_date,
                "source": ["The Edge Malaysia", "Bloomberg", "Reuters"][hash(query) % 3],
                "title": f"Simulated Headline regarding: {query[:20]}...",
                "snippet": (
                    "This is mock article content answering the fixed query "
                    f"'{query}' for the time period ending {end_date}."
                ),
            }
        ]
