import os
import requests
from datetime import datetime, timedelta
from typing import List, Dict
from pydantic import BaseModel, Field
from openai import OpenAI
from dotenv import load_load; load_dotenv()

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
    
    # Restrict sources strictly to approved publishers
    ALLOWED_DOMAINS = [
        "theedgemalaysia.com",
        "bloomberg.com",
        "reuters.com"
    ]

    def __init__(self):
        self.news_api_key = os.getenv("NEWS_API_KEY", "MOCK_KEY_FOR_TESTING")
        # Ensure you have OPENAI_API_KEY exported in your environment or .env file
        self.llm_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY", "MOCK_LLM_KEY")) 
        self.base_url = "https://newsapi.org/v2/everything"
        self.domains_str = ",".join(self.ALLOWED_DOMAINS)

    def generate_dynamic_queries(self, target_date: str, market_context: str) -> List[str]:
        """
        Uses OpenAI + Pydantic Structured Outputs to intelligently deduce what to search for.
        """
        if os.getenv("OPENAI_API_KEY") is None or os.getenv("OPENAI_API_KEY") == "MOCK_LLM_KEY":
            print("Warning: Mock LLM Key used. Returning fallback structural queries.")
            return [
                f"Malaysia chicken poultry prices around {target_date}",
                f"Global corn soybean price effects {target_date}",
                f"Malaysian government subsidy policy agriculture {target_date}"
            ]
            
        system_prompt = (
            "You are a macroeconomic intelligence agent for a Malaysian poultry agricultural platform. "
            "You will be given a target date and a short summary of how market variables (corn, soy, forex, chicken prices) "
            "are currently behaving. Your job is to generate exactly 3 highly targeted Google News search queries "
            "designed to uncover the REAL-WORLD REASON behind these price movements (e.g., disease, weather, politics)."
            "Do NOT use operators like OR / AND. Keep queries natural but highly specific."
        )
        
        user_prompt = f"Date Context: Looking at the period roughly ending on {target_date}.\nMarket Data Synopsis:\n{market_context}"

        try:
            # Native Pydantic Structured Output supported by OpenAI >1.40.0
            response = self.llm_client.beta.chat.completions.parse(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format=SearchQueries
            )
            return response.choices[0].message.parsed.queries
        except Exception as e:
            print(f"LLM Query Generation Failed: {e}. Falling back to default queries.")
            return [
                "Malaysia chicken price policy",
                "Global soybean corn harvest",
                "USD MYR monetary policy"
            ]

    def fetch_articles_for_query(self, start_date: str, end_date: str, query: str) -> List[Dict]:
        """ Executes the actual web request against the News API. """
        if self.news_api_key == "MOCK_KEY_FOR_TESTING":
            return self._generate_mock_news(start_date, end_date, query)

        params = {
            "q": query,
            "domains": self.domains_str,
            "from": start_date,
            "to": end_date,
            "language": "en",
            "sortBy": "relevancy",
            "apiKey": self.news_api_key
        }

        try:
            response = requests.get(self.base_url, params=params)
            response.raise_for_status()
            data = response.json()
            
            articles = []
            for item in data.get("articles", [])[:3]: # Top 3 per dynamic query
                articles.append({
                    "date": item.get("publishedAt", "")[:10],
                    "source": item.get("source", {}).get("name", "Unknown"),
                    "title": item.get("title", ""),
                    "snippet": item.get("description", "")
                })
            return articles
        except Exception as e:
            print(f"Error fetching news for '{query}': {e}")
            return []

    def get_agentic_context(self, target_date: str, mode: str, market_context: str) -> Dict:
        """
        The master entry point for the backtesting API.
        Generates dynamic queries, then fetches the news.
        """
        target_dt = datetime.strptime(target_date, "%Y-%m-%d")
        
        if mode == "prior":
            start_dt = target_dt - timedelta(weeks=4)
            end_dt = target_dt
        elif mode == "reality":
            start_dt = target_dt
            end_dt = target_dt + timedelta(weeks=8)
            
        start_str = start_dt.strftime("%Y-%m-%d")
        end_str = end_dt.strftime("%Y-%m-%d")
        
        print(f"--- Agentic Execution: Mode '{mode}' for {start_str} to {end_str} ---")
        
        # 1. LLM dynamically generates the intelligence queries based on what the Data looks like
        print("1. Analyzing data context and generating targeted intelligence queries...")
        dynamic_queries = self.generate_dynamic_queries(target_date, market_context)
        print(f"   -> LLM Queries generated: {dynamic_queries}")
        
        # 2. Execute searches across the restricted high-quality domains
        print("2. Fetching trusted articles from The Edge, Bloomberg, Reuters...")
        all_articles = []
        for q in dynamic_queries:
            articles = self.fetch_articles_for_query(start_str, end_str, q)
            all_articles.extend(articles)
            
        return {
            "mode": mode,
            "target_date": target_date,
            "queries_used": dynamic_queries,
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
        target_date="2024-05-01", 
        mode="prior", 
        market_context=fake_market_context
    )
    
    import json
    print("\n--- Final Agentic Intelligence Payload ---")
    print(json.dumps(results, indent=2))
