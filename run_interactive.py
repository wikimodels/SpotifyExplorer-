import sys
import json
import logging
import pandas as pd
import questionary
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

# Только глобальный анализ
REGIONS = [""]

def run_multi_regional_study(root_genre: str, subgenres: list[str], limit=None):
    logger.info("=== Глобальное исследование: '%s' ===", root_genre)
    
    sp = SpotifyClient()
    
    if limit is not None:
        subgenres = subgenres[:limit]
        logger.info("Включён режим тестирования: ограничиваем до %d поджанров", limit)
        
    logger.info("Поджанров для анализа: %d", len(subgenres))
    
    # Словари для хранения строк результатов по каждому региону
    region_rows = {r: [] for r in REGIONS}
    
    for i, subgenre in enumerate(subgenres, 1):
        logger.info("\n=======================================================")
        logger.info("[%d/%d] 🎵 Запускаем Spotify Data: '%s'", i, len(subgenres), subgenre)
        
        # 1. Запрашиваем Spotify данные
        cat = collect_catalog(sp, subgenre=subgenre, region="")
        sup = collect_supply(sp, subgenre=subgenre, artist_ids=cat["artist_ids"])
        logger.info("      ✅ Spotify Данные собраны: P_c=%d, Playlists=%d", cat["P_c_catalog"], sup["playlist_count"])
        
        # 2. Запрашиваем Trends (только Global)
        for region in REGIONS:
            region_name = "Global" if region == "" else region
            logger.info("       📈 Google Trends запрос (%s) для '%s'", region_name, subgenre)
            tr = collect_trends(subgenre=subgenre, region=region)
            
            # 3. Сохраняем строку
            region_rows[region].append({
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
            
    # 4. Вычисляем финальные метрики и сохраняем результаты
    logger.info("=== Сбор завершён. Сохраняем результаты ===")
    
    for region, rows in region_rows.items():
        if not rows:
            continue
            
        raw_df = pd.DataFrame(rows)
        result_df = compute_metrics(raw_df)
        
        # Называем файл по имени КОРНЕВОГО жанра (напр., "Jazz 1"), и кладём в папку results/
        safe_name = root_genre.replace("/", "_").replace("\\", "_")
        Path("results").mkdir(exist_ok=True)
        output_file = f"results/{safe_name}.csv"
        
        _save_results(result_df, output_file)
        logger.info("Сохранён файл: %s", output_file)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="Limit number of subgenres for testing")
    parser.add_argument("--genre", type=str, help="Genre category to run directly (bypasses menu)")
    args = parser.parse_args()

    with open("D:\\GitHub\\SpotifyExplorer-\\spotify-genres.json", "r", encoding="utf-8") as f:
        genres_data = json.load(f)
        
    main_genres = list(genres_data.keys())
    
    if args.genre:
        if args.genre not in main_genres:
            print(f"Ошибка: Жанр '{args.genre}' не найден в JSON.")
            sys.exit(1)
        selected_genre = args.genre
        confirm = True
    else:
        # Очищаем консоль и показываем интерактивное меню
        print("\n" * 2)
        selected_genre = questionary.select(
            "Выберите основной жанр для исследования:",
            choices=main_genres,
            instruction="(Используйте стрелки вверх/вниз для выбора, Enter для подтверждения)",
            use_indicator=True
        ).ask()
        
        if not selected_genre:
            print("Отменено.")
            sys.exit(0)
            
        subgenres_list = genres_data[selected_genre]
        print(f"\nВыбран жанр: '{selected_genre}'. Найдено {len(subgenres_list)} поджанров.")
        
        # Даем пользователю шанс передумать, т.к. может быть много жанров.
        confirm = questionary.confirm(f"Начать глобальный сбор для {len(subgenres_list)} жанров?").ask()

    if confirm:
        subgenres_list = genres_data[selected_genre]
        run_multi_regional_study(selected_genre, subgenres_list, limit=args.limit)
    else:
        print("Отмена запуска.")
