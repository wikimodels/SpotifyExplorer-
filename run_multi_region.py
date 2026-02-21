"""
run_multi_region.py — скрипт для мульти-регионального маркетингового исследования.
Собирает данные Spotify 1 раз, затем для каждого региона запрашивает Google Trends.
На выходе: несколько CSV файлов для сравнения.
"""
import sys
import logging
import pandas as pd
from pathlib import Path

# Убедимся, что кодировка в порядке
sys.stdout.reconfigure(encoding="utf-8")

# Настраиваем логирование
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

from spotify_explorer.config import ROOT_GENRE
from spotify_explorer.spotify_client import SpotifyClient
from spotify_explorer.genres import collect_subgenres
from spotify_explorer.catalog import collect_catalog
from spotify_explorer.supply import collect_supply
from spotify_explorer.trends import collect_trends
from spotify_explorer.metrics import compute_metrics
from spotify_explorer.pipeline import _save_results

# Только глобальный анализ. Музыка без специфического языка (например, джаз) 
# отлично анализируется по миру в целом.
REGIONS = [""]

def run_multi_regional_study(root_genre=ROOT_GENRE, limit=None):
    logger.info("=== Глобальное исследование: '%s' ===", root_genre)
    
    sp = SpotifyClient()
    subgenres = collect_subgenres(sp, root=root_genre)
    
    if limit is not None:
        subgenres = subgenres[:limit]
        logger.info("Включён режим тестирования: ограничиваем до %d поджанров", limit)
        
    logger.info("Поджанров для анализа: %d", len(subgenres))
    
    # Словари для хранения строк результатов по каждому региону
    region_rows = {r: [] for r in REGIONS}
    
    for i, subgenre in enumerate(subgenres, 1):
        logger.info("\n=======================================================")
        logger.info("[%d/%d] 🎵 Запускаем Spotify Data: '%s'", i, len(subgenres), subgenre)
        
        # 1. Запрашиваем Spotify данные ОДИН РАЗ (они глобальные)
        cat = collect_catalog(sp, subgenre=subgenre, region="")
        sup = collect_supply(sp, subgenre=subgenre, artist_ids=cat["artist_ids"])
        logger.info("      ✅ Spotify Данные собраны: P_c=%d, Playlists=%d", cat["P_c_catalog"], sup["playlist_count"])
        
        # 2. Запрашиваем Trends для КАЖДОГО региона
        for region in REGIONS:
            region_name = "Global" if region == "" else region
            logger.info("       📈 Google Trends запрос (%s) для '%s'", region_name, subgenre)
            tr = collect_trends(subgenre=subgenre, region=region)
            
            # 3. Сохраняем строку для данного региона
            region_rows[region].append({
                "subgenre":            subgenre,
                "P_c_catalog":         cat["P_c_catalog"],
                "avgPopularity":       cat["avgPopularity"],
                "top_artists":         cat["top_artists"],
                "playlist_count":      sup["playlist_count"],
                "playlist_followers":  sup["playlist_followers"],
                "playlist_tracks":     sup["playlist_tracks"],
                "web_level":           tr.web_level,
                "web_trend":           tr.web_trend,
                "yt_level":            tr.yt_level,
                "yt_trend":            tr.yt_trend,
            })
            
    # 4. Вычисляем финальные метрики и сохраняем результаты
    logger.info("=== Сбор завершён. Сохраняем результаты ===")
    
    for region, rows in region_rows.items():
        if not rows:
            continue
            
        raw_df = pd.DataFrame(rows)
        result_df = compute_metrics(raw_df)
        
        region_name = "Global" if region == "" else region
        output_file = f"results_{region_name}.csv"
        
        # Сохранение с помощью встроенной функции из pipeline
        _save_results(result_df, output_file)
        logger.info("Сохранён файл: %s", output_file)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="Limit number of subgenres for testing")
    args = parser.parse_args()
    
    run_multi_regional_study(ROOT_GENRE, limit=args.limit)
