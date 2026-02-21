"""
pipeline.py — главный оркестратор пайплайна.

Запускает шаги в порядке из ALGORITHM.md раздел 9,
собирает DataFrame и сохраняет results.csv.
"""
import logging
from pathlib import Path

import pandas as pd

from .config import REGION, ROOT_GENRE, OUTPUT_CSV
from .spotify_client import SpotifyClient
from .genres import collect_subgenres
from .catalog import collect_catalog
from .supply import collect_supply
from .trends import collect_trends
from .metrics import compute_metrics

logger = logging.getLogger(__name__)


def run(
    root_genre: str = ROOT_GENRE,
    region: str = REGION,
    output: str = OUTPUT_CSV,
) -> pd.DataFrame:
    """
    Полный пайплайн. Возвращает итоговый DataFrame и сохраняет CSV.

    Прогресс логируется через стандартный logging.
    """
    logger.info("=== SpotifyExplorer старт | жанр=%s регион=%s ===", root_genre, region)

    sp = SpotifyClient()

    # ── Шаг 0: собираем поджанры ──────────────────────────────────────────────
    subgenres = collect_subgenres(sp, root=root_genre)
    logger.info("Поджанров для обработки: %d", len(subgenres))

    rows: list[dict] = []

    for i, subgenre in enumerate(subgenres, 1):
        logger.info("[%d/%d] Обрабатываем: '%s'", i, len(subgenres), subgenre)

        # ── Шаг 1: каталог ───────────────────────────────────────────────────
        cat = collect_catalog(sp, subgenre=subgenre, region=region)

        # ── Шаг 2: предложение ───────────────────────────────────────────────
        sup = collect_supply(
            sp,
            subgenre=subgenre,
            artist_ids=cat["artist_ids"],
        )

        # ── Шаг 3: Google Trends ──────────────────────────────────────────────
        tr = collect_trends(subgenre=subgenre, region=region)

        rows.append({
            "subgenre":            subgenre,
            "P_c_catalog":         cat["P_c_catalog"],
            "avgPopularity":       cat["avgPopularity"],
            "top_artists":         cat.get("top_artists", ""),
            "playlist_count":      sup["playlist_count"],
            "playlist_followers":  sup["playlist_followers"],
            "playlist_tracks":     sup["playlist_tracks"],
            "web_level":           tr.web_level,
            "web_trend":           tr.web_trend,
            "yt_level":            tr.yt_level,
            "yt_trend":            tr.yt_trend,
        })

    if not rows:
        logger.warning("Нет данных для обработки, выход.")
        return pd.DataFrame()

    raw_df = pd.DataFrame(rows)

    # ── Шаг 4–5: нормализация + финальные метрики ─────────────────────────────
    result_df = compute_metrics(raw_df)

    # ── Вывод: сортировка и CSV ───────────────────────────────────────────────
    _save_results(result_df, output)

    return result_df


def _save_results(df: pd.DataFrame, path: str) -> None:
    """
    Сохраняет CSV в два блока:
      1. Жанры с too_small=False, отсортированные по U_c_prime DESC
      2. Жанры с too_small=True (информационно, в конце)
    """
    main   = df[~df["too_small"]].sort_values("U_c_prime", ascending=False)
    small  = df[df["too_small"]].sort_values("U_c_prime", ascending=False)

    columns = [
        "subgenre", "P_c_catalog", "too_small",
        "E_c", "A_c", "f_pc",
        "U_c", "U_c_prime", "R_c",
        "web_level", "yt_level", "avgPopularity",
        "web_trend", "yt_trend",
        "playlist_count", "playlist_followers", "playlist_tracks",
        "top_artists",
    ]

    combined = pd.concat([main, small], ignore_index=True)
    combined = combined[[c for c in columns if c in combined.columns]]
    combined.to_csv(path, index=False, float_format="%.4f")

    logger.info(
        "Результаты сохранены → %s | %d жанров в рейтинге, %d too_small",
        Path(path).resolve(), len(main), len(small),
    )
    _print_top(main)


def _print_top(df: pd.DataFrame, n: int = 10) -> None:
    if df.empty:
        return
    logger.info("\n── Топ-%d по U_c_prime ──────────────────────────", min(n, len(df)))
    top = df.head(n)[["subgenre", "U_c_prime", "R_c", "E_c", "A_c", "P_c_catalog"]]
    logger.info("\n%s", top.to_string(index=False))
