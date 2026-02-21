import sys
sys.stdout.reconfigure(encoding="utf-8")
from spotify_explorer.spotify_client import SpotifyClient
sp = SpotifyClient()

print("=== FULL API CAPABILITY MAP (real IDs) ===\n")

# Получаем реальные IDs из поиска
track_search = sp._sp.search(q="john coltrane a love supreme", type="track", limit=1)
tracks = track_search.get("tracks", {}).get("items", [])
track_id = tracks[0]["id"] if tracks else None
album_id = tracks[0]["album"]["id"] if tracks else None

playlist_search = sp._sp.search(q="jazz classics", type="playlist", limit=3)
pls = [p for p in playlist_search.get("playlists", {}).get("items", []) if p]
pl_id = pls[0]["id"] if pls else None
pl_name = pls[0]["name"] if pls else "N/A"

print(f"Track:    {tracks[0]['name'] if tracks else 'N/A'} ({track_id})")
print(f"Album:    {tracks[0]['album']['name'] if tracks else 'N/A'} ({album_id})")
print(f"Playlist: {pl_name} ({pl_id})\n")

tests = {
    "/tracks/{id}":                lambda: sp._sp.track(track_id),
    "/albums/{id}/tracks":         lambda: sp._sp.album_tracks(album_id, limit=5),
    "/playlists/{id}":             lambda: sp._sp.playlist(pl_id),
    "/playlists/{id}/tracks":      lambda: sp._sp.playlist_items(pl_id, limit=5),
}

for name, fn in tests.items():
    try:
        r = fn()
        print(f"  ✅ {name}")
    except Exception as e:
        code = getattr(e, 'http_status', '?')
        print(f"  ❌ {name}  [{code}] {str(e)[:60]}")
