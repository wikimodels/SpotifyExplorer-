import sys
sys.stdout.reconfigure(encoding="utf-8")
import logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)

from spotify_explorer.spotify_client import SpotifyClient
from spotify_explorer.genres import collect_subgenres
from spotify_explorer.catalog import collect_catalog
from spotify_explorer.supply import collect_supply

sp = SpotifyClient()

print("--- Genres ---")
genres = collect_subgenres(sp, "jazz")
print(f"Поджанров: {len(genres)}")

# Тест для одного жанра — проверяем что запросы идут нормально
for g in ["nu jazz", "bebop"]:
    print(f"\n--- Catalog: '{g}' ---")
    cat = collect_catalog(sp, g, region="DE")
    print(f"  P_c={cat['P_c_catalog']}  avgPop={cat['avgPopularity']:.1f}  artists(uniq)={len(cat['artist_ids'])}")

    print(f"--- Supply: '{g}' ---")
    sup = collect_supply(sp, g, cat["artist_ids"])
    print(f"  playlists={sup['playlist_count']}  followers={sup['playlist_followers']}  tracks={sup['playlist_tracks']}")

print("\n=== SMOKE OK ===")
