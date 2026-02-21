import sys
sys.stdout.reconfigure(encoding='utf-8')
print("Testing pytrends directly")
from pytrends.request import TrendReq

pytrends = TrendReq(
    hl="en-US", 
    tz=0, 
    requests_args={
        "headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }
    }
)
try:
    print("Building payload...")
    pytrends.build_payload(['acid jazz'], timeframe='today 12-m', geo='DE')
    print("Fetching payload...")
    df = pytrends.interest_over_time()
    print("Success. rows:", len(df))
except Exception as e:
    print("Exception:", e)
