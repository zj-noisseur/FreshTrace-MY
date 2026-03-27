import os
import requests
import json
from datetime import datetime, timedelta
from typing import List, Dict
from pydantic import BaseModel, Field
from utils.cloud_ready.gemini_client import GeminiClient
from dotenv import load_dotenv; load_dotenv()

# We define the strict Pydantic model for our structured LLM output
class SearchQueries(BaseModel):
    queries: List[str] = Field(
        description="A list of 3 deeply specific, highly relevant search queries to investigate the provided economic/agricultural context."
    )

class AgenticNewsFetcher:
    """
    An Agentic wrapper that uses an LLM to generate highly targeted search queries 
    based on the input data context, then fetches strictly from approved financial/agricultural publishers.
    """
    
    # Fixed robust search queries avoiding LLM generation hallucinations
    FIXED_QUERIES = [
        "Malaysia chicken price",
        "global soybean corn harvest",
        "Malaysia USD MYR inflation"
    ]

    def __init__(self):
        self.firecrawl_api_key = os.getenv("FIRECRAWL_API_KEY")
        self.firecrawl_client = None

        # Standardize all LLM inference on Gemini 2.5 Flash.
        self.gemini = GeminiClient(model_name="gemini-2.5-flash")
        self.llm_model = "gemini-2.5-flash"
        
        if self.firecrawl_api_key and self.firecrawl_api_key != "MOCK_KEY_FOR_TESTING":
            try:
                # Lazy import so incompatible Firecrawl/cloudpathlib stacks do not crash module load.
                from firecrawl import FirecrawlApp

                self.firecrawl_client = FirecrawlApp(api_key=self.firecrawl_api_key)
            except Exception as e:
                # Keep simulation available even if Firecrawl deps are incompatible on host Python.
                print(f"[AgenticNewsFetcher] Firecrawl disabled due to import/init error: {e}")
                self.firecrawl_client = None

    def summarize_news(self, articles: List[Dict], market_context: str) -> str:
        """
        Uses the LLM purely for summarization and inference of fetched facts,
        bypassing query generation completely.
        """
        if not articles:
            return "No relevant news found for this period to summarize."
            
        system_prompt = (
            "You are an expert agricultural economist. I will provide a snapshot of actual "
            "market data alongside a list of recent news headlines and snippets. "
            "Write a single, concise paragraph (maximum 4 sentences) summarizing the macroeconomic environment "
            "and its pressure on the poultry market."
        )
        
        # Format the fetched articles into a readable string
        news_text = "\n".join([f"- {a['title']}: {a['snippet']}" for a in articles if "No Results Found" not in a['title']])
        if not news_text.strip():
            return "No relevant news found for this period."
            
        user_prompt = f"Market Data:\n{market_context}\n\nRecent News:\n{news_text}\n\nPlease summarize the economic pressures:"
        
        try:
            print(f"   [LLM Debug] Asking {self.llm_model} to summarize the news...")
            prompt = f"{system_prompt}\n\n{user_prompt}"
            summary = self.gemini.generate(
                prompt,
                temperature=0.3,
                max_output_tokens=220,
            )
            return summary or "Error generating summary due to empty LLM response."
        except Exception as e:
            print(f"   [LLM Error] Summary Generation Failed: {e}")
            return "Error generating summary due to LLM error."

    def fetch_articles_for_query(self, start_date: str, end_date: str, query: str) -> List[Dict]:
        """ Executes web search via Firecrawl. """
        if self.firecrawl_api_key == "MOCK_KEY_FOR_TESTING" or not self.firecrawl_client:
            return self._generate_mock_news(start_date, end_date, query)

        try:
            # Inject dates into the search string to target historical context
            enhanced_query = f"{query} news between {start_date} and {end_date}"
            
            # Firecrawl v2 search params - pass limit directly as a kwarg
            response = self.firecrawl_client.search(
                query=enhanced_query,
                limit=3
            )
            
            articles = []
            
            # Safely extract results depending on whether Firecrawl returns a V2 Pydantic SearchData or a V1 dict/list
            results_data = []
            if hasattr(response, "web") and response.web:
                results_data = response.web
            elif isinstance(response, dict):
                results_data = response.get("data", response.get("web", []))
            elif isinstance(response, list):
                results_data = response
            
            for item in results_data:
                # Handle Pydantic objects or standard dictionaries gracefully
                if hasattr(item, "url"):
                    url = item.url
                    title = getattr(item, "title", "Unknown Title") or "Unknown Title"
                    desc = getattr(item, "description", "") or getattr(item, "markdown", "") or ""
                    raw_date = (
                        getattr(item, "publishedDate", None)
                        or getattr(item, "published_date", None)
                        or getattr(item, "date", None)
                    )
                else: 
                    url = item.get("url", "Web Search")
                    title = item.get("title", "Unknown Title") or "Unknown Title"
                    desc = item.get("description", "") or item.get("markdown", "") or ""
                    raw_date = item.get("publishedDate") or item.get("published_date") or item.get("date")

                normalized_date = self._normalize_date(raw_date) or end_date
                    
                articles.append({
                    # Fallback to end_date when provider does not include publication date.
                    "date": normalized_date,
                    "source": url,
                    "title": title,
                    "snippet": desc[:200] + "..."
                })
                
            if not articles:
                # If no articles found, provide a debug notification in the snippet
                articles.append({
                    "date": end_date,
                    "source": "System API",
                    "title": f"No Results Found for: '{query}'",
                    "snippet": f"The query '{query}' did not return any historical articles between {start_date} and {end_date}."
                })
                
            return articles
        except Exception as e:
            print(f"Error fetching news for '{query}': {e}")
            return []

    def _normalize_date(self, raw_date) -> str | None:
        """Best-effort normalization to YYYY-MM-DD."""
        if not raw_date:
            return None

        text = str(raw_date).strip()
        if not text:
            return None

        # Most providers return ISO-like timestamps, so slicing is enough.
        if len(text) >= 10:
            candidate = text[:10]
            try:
                datetime.strptime(candidate, "%Y-%m-%d")
                return candidate
            except Exception:
                return None
        return None

    def _filter_articles_window(self, articles: List[Dict], start_dt: datetime, end_dt: datetime) -> List[Dict]:
        """Keep only articles whose normalized date is within [start_dt, end_dt]."""
        filtered: List[Dict] = []
        for article in articles:
            d = self._normalize_date(article.get("date"))
            if not d:
                continue
            adt = datetime.strptime(d, "%Y-%m-%d")
            if start_dt <= adt <= end_dt:
                filtered.append(article)
        return filtered

    def get_agentic_context(self, target_date: str, mode: str, market_context: str) -> Dict:
        """
        The master entry point for the backtesting API.
        Generates dynamic queries, then fetches the news.
        """
        target_dt = datetime.strptime(target_date, "%Y-%m-%d")
        
        print("1. Using fixed agricultural economic queries...")
        dynamic_queries = self.FIXED_QUERIES

        # 2. Execute searches across the restricted high-quality domains
        print("2. Fetching trusted articles from event registry...")
        all_articles = []

        if mode == "prior":
            start_dt = target_dt - timedelta(weeks=4)
            end_dt = target_dt
            start_str = start_dt.strftime("%Y-%m-%d")
            end_str = end_dt.strftime("%Y-%m-%d")
            print(f"--- Agentic Execution: Mode '{mode}' for {start_str} to {end_str} ---")
            for q in dynamic_queries:
                articles = self.fetch_articles_for_query(start_str, end_str, q)
                all_articles.extend(articles)
        
        elif mode == "reality":
            print(f"--- Agentic Execution: Mode '{mode}' (Time-Chunking 8 Weeks) ---")
            # Chunking timeline to ensure we get early, middle, and late indicators, rather than just week 8 events
            chunk_configs = [
                ("Early Indicators", target_dt, target_dt + timedelta(weeks=3)),
                ("Developing Shocks", target_dt + timedelta(weeks=3), target_dt + timedelta(weeks=6)),
                ("Market Realization", target_dt + timedelta(weeks=6), target_dt + timedelta(weeks=8))
            ]
            
            for chunk_name, chunk_start, chunk_end in chunk_configs:
                s_str = chunk_start.strftime("%Y-%m-%d")
                e_str = chunk_end.strftime("%Y-%m-%d")
                print(f"   -> [Reality Chunk: {chunk_name}] {s_str} to {e_str}")
                for q in dynamic_queries:
                    # Execute search strictly within this time slice
                    articles = self.fetch_articles_for_query(s_str, e_str, q)
                    all_articles.extend(articles)

        print("3. Generating macroeconomic summary from news data...")
        if mode == "prior":
            window_start = target_dt - timedelta(weeks=4)
            window_end = target_dt
        else:
            # Strict backtesting reality window: only keep up to +8 weeks after target date.
            window_start = target_dt
            window_end = target_dt + timedelta(weeks=8)

        pre_filter_count = len(all_articles)
        all_articles = self._filter_articles_window(all_articles, window_start, window_end)
        post_filter_count = len(all_articles)
        print(
            f"3. Date-window filter applied [{window_start.strftime('%Y-%m-%d')}..{window_end.strftime('%Y-%m-%d')}]: "
            f"{pre_filter_count} -> {post_filter_count} articles"
        )

        summary = self.summarize_news(all_articles, market_context)

        return {
            "mode": mode,
            "target_date": target_date,
            "queries_used": dynamic_queries,
            "window_start": window_start.strftime('%Y-%m-%d'),
            "window_end": window_end.strftime('%Y-%m-%d'),
            "articles_before_filter": pre_filter_count,
            "articles_after_filter": post_filter_count,
            "llm_summary": summary,
            "articles": all_articles
        }

    def _generate_mock_news(self, start_date: str, end_date: str, query: str) -> List[Dict]:
        """Fallback for development without spending API credits."""
        return [{
            "date": start_date,
            "source": ["The Edge Malaysia", "Bloomberg", "Reuters"][hash(query) % 3],
            "title": f"Simulated Headline regarding: {query[:20]}...",
            "snippet": f"This is mock article content answering the LLM's dynamic query '{query}' for the time period ending {end_date}."
        }]

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    
    agent = AgenticNewsFetcher()
    fake_market_context = "Corn prices spiked by 18% over the last 3 weeks, whilst USD strengthened against MYR. Chicken prices at Farm level remained totally flat."
    
    results = agent.get_agentic_context(
        target_date="2026-02-21", 
        mode="prior", 
        market_context=fake_market_context
    )
    
    import json
    print("\n--- Final Agentic Intelligence Payload ---")
    output_json = json.dumps(results, indent=2)
    print(output_json)
    
    with open("temp_news_results.json", "w") as f:
        f.write(output_json)
    print("\nResults successfully written to temp_news_results.json")
