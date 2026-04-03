from .gemini_client import GeminiClient


def summarize_news_blurb(title: str, content: str) -> str:
    """Create a short one-line summary for a news item."""
    system_prompt = (
        "You are a concise agricultural market analyst. Summarize the provided "
        "news title and excerpt into a single short sentence (max 10-12 words). "
        "Make it punchy."
    )
    user_prompt = f"Title: {title}\n\nContent: {content}"
    prompt = f"{system_prompt}\n\n{user_prompt}"

    try:
        client = GeminiClient()
        summary = client.generate(prompt, temperature=0.4, max_output_tokens=40)
        return summary or (title[:60] + "..." if len(title) > 60 else title)
    except Exception:
        return title[:60] + "..." if len(title) > 60 else title
