"""
genres.py — список поджанров для корневого жанра.

Проблема (Spotify API 2024, CC mode):
  - /recommendations/available-genre-seeds → 404
  - /artists/{id}.genres → всегда пустой массив (403/пустое поле в CC mode)
  - genre:"..." в search → 400

Решение: curated seed-список + проверка через /search?type=artist.
  Seed-список является отправной точкой и фактическим источником поджанров.
  Search используется только для подтверждения что жанр "жив" (хоть кто-то есть).
"""
import logging
from .spotify_client import SpotifyClient
from .config import ROOT_GENRE

logger = logging.getLogger(__name__)

# ── Curated seeds по корневым жанрам ─────────────────────────────────────────
# Источник: бывший genre-seeds список (до его удаления в 2024) + Spotify genre taxonomy.
# Расширяй список для других root genres по необходимости.
GENRE_SEEDS: dict[str, list[str]] = {
    "jazz": [
        "acid jazz",
        "bebop",
        "bossa nova",
        "chamber jazz",
        "cool jazz",
        "crossover jazz",
        "dixieland",
        "free improvisation",
        "free jazz",
        "funk jazz",
        "fusion",
        "gypsy jazz",
        "jazz",
        "jazz funk",
        "jazz fusion",
        "jazz blues",
        "jazz piano",
        "latin jazz",
        "modal jazz",
        "neo soul jazz",
        "new orleans jazz",
        "nu jazz",
        "post-bop",
        "smooth jazz",
        "soul jazz",
        "spiritual jazz",
        "stride",
        "swing",
        "vocal jazz",
    ],
    "electronic": [
        "ambient", "techno", "house", "deep house", "tech house",
        "trance", "drum and bass", "dubstep", "idm", "electro",
        "minimal techno", "progressive house", "melodic techno",
    ],
    "classical": [
        "baroque", "romantic era", "contemporary classical", "minimalism",
        "chamber music", "symphony", "opera", "piano classical",
    ],
}


def collect_subgenres(sp: SpotifyClient, root: str = ROOT_GENRE) -> list[str]:
    """
    Возвращает список поджанров для root.
    
    Берём curated seed-список. Если root незнаком — используем сам root как единственный жанр.
    Search-проверка отключена: слишком дорого (N*API запросов) и ненадёжна в CC mode.
    """
    root_lower = root.lower().strip()
    
    # Ищем точное совпадение или ключ, содержащий root
    seeds = None
    for key, genres in GENRE_SEEDS.items():
        if key == root_lower or root_lower in key:
            seeds = genres
            break
    
    if seeds is None:
        logger.warning(
            "Нет curated-списка для жанра '%s'. Используем его как единственный.", root
        )
        return [root]

    result = sorted(set(seeds))
    logger.info("Поджанров из curated-списка: %d → %s", len(result), result)
    return result
