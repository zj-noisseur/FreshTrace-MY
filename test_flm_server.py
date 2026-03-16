from openai import OpenAI
import time

def test_server():
    print("1. Initializing OpenAI client connected to local FastFlowLM...")
    client = OpenAI(
        base_url="http://127.0.0.1:52625/v1",
        api_key="flm",
        timeout=30.0
    )

    model_name = "llama3.2:1b"
    
    system_prompt = (
        "You are a macroeconomic intelligence agent for a Malaysian poultry agricultural platform. "
        "Analyze the provided context to identify the core economic drivers (e.g., feed costs, currency, local policy). "
        "Generate exactly 3 diverse, punchy, keyword-focused news search queries (maximum 2-4 words per query) to investigate these drivers. "
        "Ensure variety: one for global commodities, one for currency/macro, and one for the local poultry market. "
        "IMPORTANT: Respond ONLY with a valid JSON object in this exact format: {\"queries\": [\"corn price spike\", \"USD MYR trend\", \"Malaysia chicken subsidy\"]}. "
        "Do not include any other text or markdown."
    )
    
    user_prompt = "Date Context: Looking at the period roughly ending on 2026-02-21.\nMarket Data Synopsis:\nCorn prices spiked by 18% over the last 3 weeks, whilst USD strengthened against MYR. Chicken prices at Farm level remained totally flat."

    print(f"2. Sending system & user prompts to {model_name}...")
    
    try:
        start_time = time.time()
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            max_tokens=150, 
            temperature=0.3  # Lower temperature to prevent hallucination looping
        )
        duration = time.time() - start_time
        
        print(f"\n✅ SUCCESS! Received reply in {duration:.2f} seconds:")
        print("-" * 50)
        print(response.choices[0].message.content.strip())
        print("-" * 50)
        
    except Exception as e:
        print(f"\n❌ ERROR: Server request failed. Details:\n{e}")

if __name__ == "__main__":
    test_server()
