"""
supply.py — метрики предложения (A_c).

Бюджет запросов:
  1 запрос  — search_playlists(query=subgenre, limit=5)
  5 запросов — playlist_meta(id) для каждого плейлиста
  ─────────────────────────────────────────────────────
  Итого: 6 запросов на жанр × 29 жанров = 174 запроса

Доступные данные:
  ✅ /search?type=playlist   — поиск плейлистов
  ✅ /playlists/{id} (fields) — followers.total, tracks.total
  ❌ /playlists/{id}/tracks   — 403
  ❌ /browse/*                — все 403
"""
import logging
from .spotify_client import SpotifyClient

logger = logging.getLogger(__name__)


def collect_supply(
    sp: SpotifyClient,
    subgenre: str,
    artist_ids: list[str],  # не используется (tracks недоступны), оставлен для совместимости
) -> dict:
    """
    Возвращает:
      {
        "playlist_count":     int,
        "playlist_followers": int,
        "playlist_tracks":    int,
      }
    """
    playlists = sp.search_playlists(query=subgenre, limit=5)

    total_followers = 0
    total_tracks    = 0

    for pl in playlists:
        pl_id = pl.get("id")
        if not pl_id:
            continue
        meta = sp.playlist_meta(pl_id)
        if meta:
            total_followers += meta.get("followers", {}).get("total", 0)
            total_tracks    += meta.get("tracks", {}).get("total", 0)

    logger.debug(
        "'%s': плейлистов=%d followers=%d tracks=%d",
        subgenre, len(playlists), total_followers, total_tracks,
    )

    return {
        "playlist_count":     len(playlists),
        "playlist_followers": total_followers,
        "playlist_tracks":    total_tracks,
    }
