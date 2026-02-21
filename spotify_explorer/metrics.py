"""
metrics.py — финальные расчёты E_c, A_c, f(P_c), U_c, U_c', R_c.

Все формулы строго соответствуют ALGORITHM.md.
Нормализация z-score — обязательна и применяется здесь.
"""
import logging
import numpy as np
import pandas as pd

from .config import (
    P_ABS_MIN, F_ALPHA, F_BETA,
    ALPHA_WEB_LEVEL, ALPHA_YT_LEVEL, ALPHA_WEB_TREND, ALPHA_YT_TREND, ALPHA_POPULARITY,
    DELTA_PLAYLIST_COUNT, DELTA_PLAYLIST_FOLLOWERS, DELTA_PLAYLIST_TRACKS,
)

logger = logging.getLogger(__name__)

EPS = 1e-6


def compute_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Принимает DataFrame сырыми метриками (одна строка = один поджанр).
    Возвращает DataFrame с добавленными колонками:
      too_small, E_c, A_c, f_pc, U_c, U_c_prime, R_c

    Обязательные входные колонки:
      subgenre, P_c_catalog, avgPopularity,
      web_level, web_trend, yt_level, yt_trend,
      playlist_count, playlist_followers, playlist_tracks
    """
    out = df.copy()

    # ── Шаг 1: флаг too_small (ДО нормализации) ──────────────────────────────
    out["too_small"] = out["P_c_catalog"] < P_ABS_MIN

    # ── Шаг 2: нормализация z-score по всем компонентам ──────────────────────
    e_components = ["web_level", "yt_level", "avgPopularity"]
    trend_cols   = ["web_trend", "yt_trend"]
    a_components = ["playlist_count", "playlist_followers", "playlist_tracks"]

    for col in e_components + trend_cols + a_components:
        out[f"n_{col}"] = _zscore(out[col])

    # ── Шаг 3: E_c — только внешние сигналы спроса ───────────────────────────
    # Трендовые компоненты входят только при положительном значении (I(x>0))
    out["E_c"] = (
        ALPHA_WEB_LEVEL  * out["n_web_level"]
        + ALPHA_YT_LEVEL   * out["n_yt_level"]
        + ALPHA_POPULARITY * out["n_avgPopularity"]
        + ALPHA_WEB_TREND  * out["n_web_trend"].clip(lower=0)
        + ALPHA_YT_TREND   * out["n_yt_trend"].clip(lower=0)
    )

    # ── Шаг 4: A_c — то, что Spotify контролирует ───────────────────────────
    # /playlists/{id}/tracks → 403, используем метаданные плейлистов
    out["A_c"] = (
        DELTA_PLAYLIST_COUNT     * out["n_playlist_count"]
        + DELTA_PLAYLIST_FOLLOWERS * out["n_playlist_followers"]
        + DELTA_PLAYLIST_TRACKS    * out["n_playlist_tracks"]
    )

    # ── Шаг 5: f(P_c) — модификатор каталога ─────────────────────────────────
    p_min = out["P_c_catalog"].quantile(0.10)
    p_ref = out["P_c_catalog"].median()
    logger.info("P_min (10-й перц.)=%.0f  P_ref (медиана)=%.0f", p_min, p_ref)

    out["f_pc"] = out["P_c_catalog"].apply(
        lambda p: _f_pc(p, p_min, p_ref)
    )

    # ── Шаг 6: неудовлетворённый спрос ───────────────────────────────────────
    out["U_c"]       = (out["E_c"] - out["A_c"]).clip(lower=0)
    out["U_c_prime"] = out["U_c"] * out["f_pc"]
    out["R_c"]       = out["U_c"] / (out["E_c"] + EPS)

    return out


# ── Вспомогательные ───────────────────────────────────────────────────────────

def _zscore(series: pd.Series) -> pd.Series:
    mu = series.mean()
    sigma = series.std(ddof=0)
    if sigma < EPS:
        return pd.Series(0.0, index=series.index)
    return (series - mu) / sigma


def _f_pc(p: float, p_min: float, p_ref: float) -> float:
    """
    Кусочная функция модификатора каталога (ALGORITHM.md раздел 6).
    """
    if p < p_min:
        return F_ALPHA * (p_min / max(p, EPS))
    elif p <= p_ref:
        return 1.0
    else:
        return F_BETA + (1 - F_BETA) * (p_ref / p)
