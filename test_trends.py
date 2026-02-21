import sys
sys.stdout.reconfigure(encoding="utf-8")
import logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)

from spotify_explorer.trends import collect_trends

genres_to_test = ["jazz", "bebop", "nu jazz", "free jazz"]

for g in genres_to_test:
    print(f"\n--- '{g}' ---")
    t = collect_trends(g, region="DE")
    print(f"  web_level={t.web_level:.2f}  web_trend={t.web_trend:+.4f}")
    print(f"  yt_level ={t.yt_level:.2f}  yt_trend ={t.yt_trend:+.4f}")

print("\n=== TRENDS OK ===")
