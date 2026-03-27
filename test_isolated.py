import asyncio
from api import summarize_news, NewsSummaryReq

req = NewsSummaryReq(
    title="Heatwave Drives Broiler Mortality Up",
    content="A prolonged heatwave across the region has increased broiler mortality rates, triggering concerns over chicken supply."
)
res = summarize_news(req)
print(f"Isolated Function Result: {res}")
