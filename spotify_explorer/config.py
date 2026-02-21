"""
config.py — все константы пайплайна в одном месте.
Меняй только здесь, не в коде модулей.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ── Spotify ──────────────────────────────────────────────────────────────────
SPOTIFY_CLIENT_ID: str = os.environ["SPOTIFY_CLIENT_ID"]
SPOTIFY_CLIENT_SECRET: str = os.environ["SPOTIFY_CLIENT_SECRET"]

# ── Rate limiting ────────────────────────────────────────────────────
# Spotify CC mode: ~30 req/30sec = 1 req/sec.
# Мы делаем 1 req/3-5sec чтобы не триггерить ограничения, это 100% надёжно.
API_PAUSE_BASE:   float = 3.0   # сек. минимальная пауза 
API_PAUSE_JITTER: float = 2.0   # сек. случайный дополнительный разброс

# ── Гео (единый регион для Spotify и Google Trends) ──────────────────────────
REGION: str = os.getenv("REGION", "DE")

# ── Корневой жанр ─────────────────────────────────────────────────────────────
ROOT_GENRE: str = os.getenv("ROOT_GENRE", "jazz")

# ── Google Trends ─────────────────────────────────────────────────────────────
TRENDS_WINDOW: str = "today 12-m"   # единое окно для всех жанров
N_LEVEL_MONTHS: int = 4             # последние N мес. → web_level / yt_level
TRENDS_PAUSE_MIN: float = 12.0      # очень длинные сек паузы между запросами к Trends (Google злой)
TRENDS_PAUSE_MAX: float = 25.0
TRENDS_RETRIES: int = 4

# ── Каталог / фильтрация ──────────────────────────────────────────────────────
P_ABS_MIN: int = 20              # минимальный каталог (снижен со 100 т.к. берём 1 альбом)
MAX_ARTISTS_PER_GENRE: int = 10  # жёсткий бюджет: 1 страница search

# ── Модификатор каталога f(P_c) ───────────────────────────────────────────────
F_ALPHA: float = 2.0    # штраф за слишком малый каталог
F_BETA: float = 0.5     # демпфирование для очень большого каталога

# ── Веса E_c ─────────────────────────────────────────────────────────────────
ALPHA_WEB_LEVEL:  float = 1.0
ALPHA_YT_LEVEL:   float = 1.0
ALPHA_WEB_TREND:  float = 0.5
ALPHA_YT_TREND:   float = 0.5
ALPHA_POPULARITY: float = 0.3

# ── Веса A_c (по метаданным плейлистов — единственное доступное в CC mode) ────
# followers = сильнейший сигнал: отражает накопленное продвижение жанра
DELTA_PLAYLIST_COUNT:     float = 0.5   # кол-во плейлистов (меньший вес)
DELTA_PLAYLIST_FOLLOWERS: float = 1.0   # сумма фолловеров (главный сигнал)
DELTA_PLAYLIST_TRACKS:    float = 0.5   # сумма треков во всех плейлистах

# ── Вывод ─────────────────────────────────────────────────────────────────────
OUTPUT_CSV: str = "results.csv"
