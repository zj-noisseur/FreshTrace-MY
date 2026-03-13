import os
import requests
from datetime import datetime, timedelta
from typing import List, Dict
from pydantic import BaseModel, Field
from openai import OpenAI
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
    
    # Restrict sources strictly to approved publishers
    ALLOWED_DOMAINS = [
        "theedgemalaysia.com",
        "bloomberg.com",
        "reuters.com"
    ]

    def __init__(self):
        self.news_api_key = os.getenv("NEWS_API_KEY", "MOCK_KEY_FOR_TESTING")
        
        # Connect to local FastFlowLM (or any local OpenAI-compatible server)
        self.llm_client = OpenAI(
            base_url=os.getenv("LLM_BASE_URL", "http://127.0.0.1:52625/v1"),
            api_key=os.getenv("OPENAI_API_KEY", "flm")
        )
        self.llm_model = os.getenv("LLM_MODEL", "deepseek-r1:8b")
        
        self.base_url = "https://newsapi.org/v2/everything"
        self.domains_str = ",".join(self.ALLOWED_DOMAINS)

    def generate_dynamic_queries(self, target_date: str, market_context: str) -> List[str]:
        """
        Uses a local LLM to intelligently deduce what to search for.
        """
        system_prompt = (
            "You are a macroeconomic intelligence agent for a Malaysian poultry agricultural platform. "
            "Generate exactly 3 highly targeted Google News search queries to uncover the real-world reasons behind recent agricultural price movements. "
            "IMPORTANT: Respond ONLY with a valid JSON object in this exact format: {\"queries\": [\"query1\", \"query2\", \"query3\"]}. "
            "Do not include any other text or markdown."
        )
        
        user_prompt = f"Date Context: Looking at the period roughly ending on {target_date}.\nMarket Data Synopsis:\n{market_context}"

        try:
            import json
            # Local open-source models work best with the standard chat.completions.create 
            # rather than the strict Pydantic beta endpoint which some local servers don't support.
            response = self.llm_client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            # Extract content and parse the JSON string returned by the local LLM
            content = response.choices[0].message.content.strip()
            
            # Remove Markdown formatting if the local model hallucinated code blocks
            if content.startswith("```json"):
                content = content[7:-3].strip()
            elif content.startswith("```"):
                content = content[3:-3].strip()
                
            parsed_json = json.loads(content)
            return parsed_json.get("queries", [])
            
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
