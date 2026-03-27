import requests
import json

url = "http://127.0.0.1:8000/api/summarize-news"
payload = {
    "title": "Corn Prices Spike",
    "content": "Due to unexpected weather, corn prices have spiked by 20% in the last week, leading to higher feed costs for poultry farmers in Malaysia."
}

try:
    response = requests.post(url, json=payload)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
