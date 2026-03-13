import os
import requests
from datetime import datetime, timedelta
from typing import List, Dict

class FinancialNewsFetcher:
    """
    Fetches historical news strictly from approved financial/agricultural publishers.
    Used to supply autonomous LLM agents with explainable context for price variations.
    """
    
    # Restrict sources strictly to approved publishers
    ALLOWED_DOMAINS = [
        "theedgemalaysia.com",
        "bloomberg.com",
        "reuters.com"
    ]

    # Pre-defined categorized queries to ensure the LLM has complete context
    QUERIES = {
        "covariates": [
            "Corn futures", 
            "Soybean meal prices", 
            "USD MYR forecast"
        ],
        "local_market": [
            "Malaysia chicken price", 
            "Malaysia poultry farming"
        ],
        "exogenous_shocks": [
            "Malaysia poultry subsidy", 
            "Avian flu", 
            "Newcastle disease"
        ]
    }

    def __init__(self, api_key: str = None):
        # We use NewsAPI org format as standard.
        # Can be replaced with GDELT or DuckDuckgo if prefered.
        self.api_key = api_key or os.getenv("NEWS_API_KEY", "MOCK_KEY_FOR_TESTING")
        self.base_url = "https://newsapi.org/v2/everything"
        self.domains_str = ",".join(self.ALLOWED_DOMAINS)

    def fetch_news(self, start_date: str, end_date: str, query: str) -> List[Dict]:
        """
        Fetches news for a specific query within a strict time window.
        Dates should be in 'YYYY-MM-DD' format.
        """
        if self.api_key == "MOCK_KEY_FOR_TESTING":
            # Return realistic mock data for hackathon development without API costs
            return self._generate_mock_news(start_date, end_date, query)

        params = {
            "q": query,
            "domains": self.domains_str,
            "from": start_date,
            "to": end_date,
            "language": "en",
            "sortBy": "relevancy",
            "apiKey": self.api_key
        }

        try:
            response = requests.get(self.base_url, params=params)
            response.raise_for_status()
            data = response.json()
            
            # Format to a standardized dictionary
            articles = []
            for item in data.get("articles", [])[:5]: # Top 5 to save LLM context window mapping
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

    def get_context_for_period(self, target_date: str, mode: str = "prior") -> Dict[str, List[Dict]]:
        """
        mode: 'prior' (4 weeks before target date) or 'reality' (8 weeks after target date)
        
        Fetches all news categories to feed the LLM.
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
        
        print(f"Fetching '{mode}' news from {start_str} to {end_str}...")
        
        # Aggregate all results
        context = {
            "covariates_news": [],
            "local_market_news": [],
            "exogenous_shocks_news": []
        }

        # Iterate through the structured queries
        for category, query_list in self.QUERIES.items():
            consolidated_query = " OR ".join(f'"{q}"' for q in query_list)
            key_name = f"{category}_news"
            
            articles = self.fetch_news(start_str, end_str, consolidated_query)
            context[key_name].extend(articles)
            
        return context

    def _generate_mock_news(self, start_date: str, end_date: str, query: str) -> List[Dict]:
        """A fallback method to ensure development doesn't block on API limits."""
        if "Malaysia chicken" in query or "subsidy" in query:
            return [{
                "date": start_date,
                "source": "The Edge Malaysia",
                "title": "Government Considers Floating Chicken Prices",
                "snippet": "Local poultry farmers warn of price volatility following the unexpected removal of price-ceilings..."
            }]
        elif "Soybean" in query or "Corn" in query:
            return [{
                "date": start_date,
                "source": "Reuters",
                "title": "Brazilian Drought Chokes Soybean Harvest",
                "snippet": "Global feed costs set to rise as primary soybean exporters restrict futures quotas due to weather shocks."
            }]
        return []

if __name__ == "__main__":
    # Test execution
    fetcher = FinancialNewsFetcher()
    results = fetcher.get_context_for_period("2024-05-01", mode="prior")
    
    print("\n--- PRIOR CONTEXT (What the model 'sees' on Day Zero) ---")
    import json
    print(json.dumps(results, indent=2))
