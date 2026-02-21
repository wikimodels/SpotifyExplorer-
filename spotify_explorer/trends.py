"""
trends.py — получение сигналов спроса из Google Trends.

Реализует правила из ALGORITHM.md раздел 4.1:
  - web_level / yt_level  = mean ненулевых за последние N_LEVEL_MONTHS
  - web_trend / yt_trend  = slope линейной регрессии по всему 12-м. окну
  - Опциональный rolling median для жанров с редкими всплесками
"""
import time
import random
import logging
from typing import NamedTuple

import numpy as np
import pandas as pd
import scipy.stats
from pytrends.request import TrendReq

from .config import (
    REGION, TRENDS_WINDOW, N_LEVEL_MONTHS,
    TRENDS_PAUSE_MIN, TRENDS_PAUSE_MAX, TRENDS_RETRIES,
)

logger = logging.getLogger(__name__)

# ── ГЛОБАЛЬНЫЙ КЛИЕНТ GOOGLE TRENDS ─────────────────────────────────────────
# Главная причина почему Google "вонял" — мы на каждый жанр создавали новую 
# сессию (новый TrendReq). Для серверов Гугла это выглядело так, будто мы 
# каждую секунду спамим им запросы на генерацию новых токенов. 
# Теперь мы берём 1 "браузер" (сессию) с реальным User-Agent, и используем его 
# для всех запросов. Плюс включены внутренние ретраи самой библиотеки.
_PYTRENDS = TrendReq(
    hl="en-US", 
    tz=0, 
    requests_args={
        "headers": {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }
    }
)


class TrendsMetrics(NamedTuple):
    web_level: float
    web_trend: float
    yt_level: float
    yt_trend: float


def collect_trends(subgenre: str, region: str = REGION) -> TrendsMetrics:
    """
    Запрашивает Web и YouTube Trends для `subgenre` в регионе `region`.
    Возвращает TrendsMetrics; при ошибке возвращает нули.
    """
    web_df = _safe_fetch(_PYTRENDS, subgenre, region, gprop="")
    yt_df  = _safe_fetch(_PYTRENDS, subgenre, region, gprop="youtube")

    web_level, web_trend = _extract_level_trend(web_df, subgenre)
    yt_level,  yt_trend  = _extract_level_trend(yt_df,  subgenre)

    logger.debug(
        "Trends '%s': web_level=%.1f trend=%.4f | yt_level=%.1f trend=%.4f",
        subgenre, web_level, web_trend, yt_level, yt_trend,
    )
    return TrendsMetrics(
        web_level=web_level,
        web_trend=web_trend,
        yt_level=yt_level,
        yt_trend=yt_trend,
    )


# ── Внутренние функции ────────────────────────────────────────────────────────

def _safe_fetch(
    pytrends: TrendReq,
    keyword: str,
    region: str,
    gprop: str,
) -> pd.DataFrame:
    """
    Запрашивает interest_over_time с retry и рандомной паузой.
    Возвращает пустой DataFrame при неудаче.
    """
    for attempt in range(TRENDS_RETRIES):
        try:
            pytrends.build_payload(
                [keyword],
                timeframe=TRENDS_WINDOW,
                geo=region,
                gprop=gprop,
            )
            df = pytrends.interest_over_time()
            pause = random.uniform(TRENDS_PAUSE_MIN, TRENDS_PAUSE_MAX)
            time.sleep(pause)
            return df
        except Exception as e:
            err_str = str(e)
            if "429" in err_str:
                wait = 60 * (attempt + 1)
                msg = f"\n⚠️ ВНИМАНИЕ: Google Trends заблокировал IP (ошибка 429)! " \
                      f"Скрипт переходит в спящий режим на {wait} секунд (попытка {attempt+1}/{TRENDS_RETRIES}). " \
                      f"Это временный бан от Гугла, нужно просто подождать."
                from tqdm import tqdm
                tqdm.write(msg)
                logger.warning(msg)
            else:
                wait = 30 * (attempt + 1)
                logger.warning(
                    "Trends ошибка [%s, gprop=%s]: %s — retry через %ds (попытка %d/%d)",
                    keyword, gprop or "web", e, wait, attempt + 1, TRENDS_RETRIES,
                )
            time.sleep(wait)

    logger.error("Trends: %d неудачных попыток для '%s' gprop=%s", TRENDS_RETRIES, keyword, gprop)
    return pd.DataFrame()


def _extract_level_trend(df: pd.DataFrame, keyword: str) -> tuple[float, float]:
    """
    Из DataFrame interest_over_time считает:
      level = mean ненулевых за последние N_LEVEL_MONTHS
      trend = slope линейной регрессии по всему окну (нули включены)

    Логика нулей:
      - В level: нули — «нет данных», исключаем → честная средняя актуального интереса
      - В trend:  нули включаем → они тянут наклон вниз при отсутствии интереса
    """
    if df.empty or keyword not in df.columns:
        return 0.0, 0.0

    series: pd.Series = df[keyword].copy()

    # ── Уровень: последние N_LEVEL_MONTHS ненулевых точек ────────────────────
    cutoff = series.index.max() - pd.DateOffset(months=N_LEVEL_MONTHS)
    recent = series[series.index >= cutoff]

    # Опционально сглаживание через rolling median (подавляет единичные пики)
    smoothed_recent = recent.rolling(window=4, min_periods=1).median()
    nonzero_recent = smoothed_recent[smoothed_recent > 0]

    level = float(nonzero_recent.mean()) if len(nonzero_recent) > 0 else 0.0

    # ── Тренд: всё 12-месячное окно, нули включены ────────────────────────────
    t = np.arange(len(series))
    if len(t) < 2:
        trend = 0.0
    else:
        slope, *_ = scipy.stats.linregress(t, series.values.astype(float))
        trend = float(slope)

    return level, trend
