"""
spotify_client.py — тонкая обёртка над spotipy.
Инкапсулирует авторизацию и rate-limit retry.

Бюджет запросов CC mode (Client Credentials, Development):
  Лимит Spotify: ~30 запросов / 30 секунд = 1 req/sec практически.
  Наша целевая скорость: 1 запрос каждые 2 секунды (50% от лимита, с запасом).
  При 29 жанрах * ~15 запросов/жанр = ~435 запросов → ~15 минут.
"""
import time
import random
import logging
from functools import wraps
from typing import Any

import spotipy
from spotipy.oauth2 import SpotifyClientCredentials

from .config import SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET, API_PAUSE_BASE, API_PAUSE_JITTER

logger = logging.getLogger(__name__)


def _retry(fn, pause_fn):
    """
    Декоратор: при 429 ждёт Retry-After + запас, потом повторяет.
    При других ошибках — exponential backoff 3 попытки.
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        for attempt in range(5):
            try:
                result = fn(*args, **kwargs)
                # Обязательная пауза ПОСЛЕ любого успешного запроса
                pause_fn()
                return result
            except spotipy.SpotifyException as e:
                if e.http_status == 429:
                    headers = getattr(e, 'headers', {})
                    if not headers:
                        headers = {}
                    
                    # У Spotify заголовки могут приходить в разном регистре
                    retry_after_str = headers.get("Retry-After", headers.get("retry-after", "10"))
                    try:
                        retry_after = int(retry_after_str)
                    except ValueError:
                        retry_after = 10
                    
                    if retry_after > 300:
                        logger.error("Критический лимит Spotify API! Требуется ожидание %d сек.", retry_after)
                        raise SystemExit(f"ОСТАНОВКА: Spotify API выдал суточный бан ({retry_after} сек). Создайте новое приложение в дашборде Spotify и смените Client ID и Secret в .env.")
                        
                    retry_after += 2
                    logger.warning(
                        "Spotify 429 → ждём %ds (попытка %d/5)", retry_after, attempt + 1
                    )
                    time.sleep(retry_after)
                elif e.http_status in (500, 502, 503):
                    wait = 5 * (attempt + 1)
                    logger.warning("Spotify %d → retry через %ds", e.http_status, wait)
                    time.sleep(wait)
                else:
                    raise
            except Exception as e:
                wait = 3 * (attempt + 1)
                logger.warning("Spotify ошибка: %s → retry через %ds", e, wait)
                time.sleep(wait)
        raise RuntimeError("Spotify API: 5 неудачных попыток подряд")
    return wrapper


class SpotifyClient:
    """Обёртка над spotipy.Spotify с rate-limit паузами и retry."""

    def __init__(self):
        auth = SpotifyClientCredentials(
            client_id=SPOTIFY_CLIENT_ID,
            client_secret=SPOTIFY_CLIENT_SECRET,
        )
        # retries=0 — управляем ретраями сами через _retry
        self._sp = spotipy.Spotify(auth_manager=auth, retries=0)
        self._request_count = 0

    def _pause(self):
        """Пауза между запросами: base + random jitter."""
        pause = API_PAUSE_BASE + random.uniform(0, API_PAUSE_JITTER)
        self._request_count += 1
        if self._request_count % 10 == 0:
            # Каждые 10 запросов — дополнительная пауза
            extra = 5.0
            logger.debug("Запрос #%d — дополнительная пауза %.1fs", self._request_count, extra)
            time.sleep(extra)
        time.sleep(pause)

    def _call(self, method_name: str, *args, **kwargs) -> Any:
        method = getattr(self._sp, method_name)
        return _retry(method, self._pause)(*args, **kwargs)

    # ── Жанры / артисты ───────────────────────────────────────────────────────

    def search_artists(self, query: str, limit: int = 10) -> list[dict]:
        """
        GET /search?type=artist, max 10 за запрос (CC flow).
        limit ограничен: только один page запросов.
        """
        resp = self._call(
            "search", q=query, type="artist",
            limit=min(limit, 10), offset=0,
        )
        return resp.get("artists", {}).get("items", [])

    def search_tracks_raw(
        self, query: str, limit: int = 10,
        offset: int = 0, market: str | None = None,
    ) -> dict | None:
        """
        GET /search?type=track — возвращает dict с total и items[].
        total — реальное число треков в Spotify по этому запросу (P_c_catalog).
        market фильтрует по стране доступности (DE, US и т.д.).
        """
        kwargs: dict = {"q": query, "type": "track", "limit": min(limit, 10), "offset": offset}
        if market:
            kwargs["market"] = market
        try:
            resp = self._call("search", **kwargs)
            return resp.get("tracks")  # {"total": N, "items": [...]}
        except Exception as e:
            logger.warning("search_tracks_raw('%s'): %s", query, e)
            return None

    def artist(self, artist_id: str) -> dict:
        """GET /artists/{id}"""
        return self._call("artist", artist_id)

    # artist_top_tracks: УДАЛЁН — возвращает 403 в CC mode (Spotify 2024)

    def artist_albums(self, artist_id: str, limit: int = 3) -> list[dict]:
        """GET /artists/{id}/albums — только albums+singles."""
        data = self._call(
            "artist_albums", artist_id,
            album_type="album,single", limit=min(limit, 10),
        )
        return data.get("items", [])\

    def album_tracks(self, album_id: str) -> list[dict]:
        """GET /albums/{id}/tracks (первые 50 треков)."""
        data = self._call("album_tracks", album_id, limit=50)
        return data.get("items", [])

    def search_tracks(self, query: str, limit: int = 10) -> list[dict]:
        """GET /search?type=track — быстрый способ получить треки жанра."""
        resp = self._call(
            "search", q=query, type="track",
            limit=min(limit, 10),
        )
        return resp.get("tracks", {}).get("items", [])

    # ── Плейлисты через поиск ────────────────────────────────────────────────
    # /browse/* — всё 403 в CC mode.
    # /search?type=playlist — работает.
    # /playlists/{id}/tracks — 403 в CC mode.
    # /playlists/{id} (метаданные) — работает.

    def search_playlists(self, query: str, limit: int = 5) -> list[dict]:
        """GET /search?type=playlist."""
        resp = self._call(
            "search", q=query, type="playlist",
            limit=min(limit, 10),
        )
        return [p for p in resp.get("playlists", {}).get("items", []) if p]

    def playlist_meta(self, playlist_id: str) -> dict | None:
        """GET /playlists/{id} — метаданные: name, followers.total, tracks.total."""
        try:
            data = self._call(
                "playlist", playlist_id,
                fields="id,name,followers,tracks.total",
            )
            return data
        except Exception as e:
            logger.debug("playlist_meta(%s) ошибка: %s", playlist_id, e)
            return None

    # recommendations: УДАЛЁН — 404 в CC mode (Spotify 2024)
    # /browse/categories: УДАЛЁН — 403 в CC mode (Spotify 2024)
