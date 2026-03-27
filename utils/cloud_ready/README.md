# Cloud-Ready Utils (Gemini)

This folder contains cloud-focused LLM modules and does not modify the existing implementation in `utils/`.

## Environment Variables

- `GEMINI_API_KEY` (required)
- `GEMINI_MODEL` (optional, default: `gemini-1.5-flash`)
- `FIRECRAWL_API_KEY` (required for live news search)

## Modules

- `news_summarizer.py`: one-line news summary helper.
- `news_fetcher.py`: Firecrawl retrieval + Gemini macro summary.
- `xai_evaluator.py`: Gemini-based XAI evaluation for forecast vs reality.
- `gemini_client.py`: shared Gemini wrapper.

## Non-breaking migration example

Keep your current code as-is, and switch imports only when you are ready:

```python
# Old
# from utils.news_fetcher import AgenticNewsFetcher
# from utils.xai_evaluator import XaiEvaluator

# Cloud-ready
from utils.cloud_ready.news_fetcher import AgenticNewsFetcher
from utils.cloud_ready.xai_evaluator import XaiEvaluator
```

For the summarize endpoint in `api.py`, you can use:

```python
from utils.cloud_ready.news_summarizer import summarize_news_blurb
```
