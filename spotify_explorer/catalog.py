"""
catalog.py — размер каталога и popularity для одного поджанра.

Стратегия: /search?type=track&q=SUBGENRE
  - response.tracks.total = РЕАЛЬНЫЙ размер каталога по всему Spotify (P_c_catalog)
    Это точнее чем считать треки через артистов --- Spotify сам считает.
  - response.tracks.items[].popularity = popularity треков для avgPopularity
  - response.tracks.items[].artists = artist_ids для supply модуля

Бюджет запросов:
  3 × search_tracks(q=subgenre, limit=10) = 3 запроса на жанр
  × 29 жанров = 87 запросов
  @ 2-3 сек = ~4-5 минут (только каталог)
"""
import logging
from .spotify_client import SpotifyClient
from .config import REGION

logger = logging.getLogger(__name__)

# Сколько страниц search_tracks запрашиваем для усреднения popularity
TRACKS_PAGES = 3   # 3 × 10 = 30 треков → надёжная средняя popularity
TRACKS_PER_PAGE = 10


def collect_catalog(
    sp: SpotifyClient,
    subgenre: str,
    region: str = REGION,
) -> dict:
    """
    Возвращает:
      {
        "P_c_catalog":   int,     — total из search API (реальный размер каталога)
        "avgPopularity": float,   — среднее по popularity первых 30 треков
        "artist_ids":    list[str],— уникальные артисты из этих треков
        "top_artists":   str,     — топ 3 артиста с URL для этого поджанра
      }
    """
    all_tracks: list[dict] = []
    p_c_total: int = 0

    for page in range(TRACKS_PAGES):
        resp = sp.search_tracks_raw(
            query=subgenre,
            limit=TRACKS_PER_PAGE,
            offset=page * TRACKS_PER_PAGE,
            # market не передаём: в CC mode market режет popularity → 0
            # Все жанры сравниваются по глобальному Spotify-каталогу — это честно
        )
        if resp is None:
            break

        if page == 0:
            # total — реальный размер каталога от Spotify
            p_c_total = resp.get("total", 0)

        items = resp.get("items", [])
        all_tracks.extend(items)

        if len(items) < TRACKS_PER_PAGE:
            break  # меньше чем просили — конец списка

    if not all_tracks:
        logger.debug("'%s': треки не найдены (P_c=0)", subgenre)
        return {"P_c_catalog": 0, "avgPopularity": 0.0, "artist_ids": []}

    # Popularity треков — берём только ненулевые (0 = нет данных)
    pops = [t.get("popularity", 0) for t in all_tracks if t.get("popularity", 0) > 0]
    avg_pop = sum(pops) / len(pops) if pops else 0.0

    # Уникальные artist_ids из этих треков
    seen_artists: set[str] = set()
    for track in all_tracks:
        for artist in track.get("artists", []):
            if artist.get("id"):
                seen_artists.add(artist["id"])
    artist_ids = list(seen_artists)

    # Дополнительный сбор: Топ-3 артиста напрямую через search (чтобы послушать)
    top_artists_str = "No artists found"
    try:
        artist_stubs = sp.search_artists(query=subgenre, limit=3)
        top_list = []
        for a in artist_stubs:
            name = a.get("name", "?")
            url = a.get("external_urls", {}).get("spotify", "")
            if url:
                top_list.append(f"{name} ({url})")
            else:
                top_list.append(name)
        if top_list:
            top_artists_str = " | ".join(top_list)
    except Exception as e:
        logger.warning("Ошибка при получении top_artists для '%s': %s", subgenre, e)

    logger.debug(
        "'%s': P_c=%d (Spotify total), popularity(n=%d)=%.1f, artists=%d",
        subgenre, p_c_total, len(pops), avg_pop, len(artist_ids),
    )

    return {
        "P_c_catalog":   p_c_total,
        "avgPopularity": avg_pop,
        "artist_ids":    artist_ids,
        "top_artists":   top_artists_str,
    }
