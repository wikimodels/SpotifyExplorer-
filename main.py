"""
main.py — точка входа.

Использование:
  poetry run python main.py
  poetry run python main.py --genre jazz --region DE
  poetry run python main.py --genre jazz --region DE --output my_results.csv
"""
import argparse
import logging
import sys

# Windows: принудительно UTF-8 в stdout/stderr (иначе кириллица в логах падает)
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

from spotify_explorer.pipeline import run


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)-8s  %(message)s",
        datefmt="%H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("run.log", encoding="utf-8"),
        ],
    )


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="SpotifyExplorer — анализ неудовлетворённого спроса по жанрам"
    )
    p.add_argument("--genre",  default=None, help="Корневой жанр (default: из .env ROOT_GENRE или 'jazz')")
    p.add_argument("--region", default=None, help="Рынок ISO-3166 (default: из .env REGION или 'DE')")
    p.add_argument("--output", default=None, help="Путь к выходному CSV (default: results.csv)")
    return p.parse_args()


def main() -> None:
    setup_logging()
    args = parse_args()

    kwargs = {}
    if args.genre:
        kwargs["root_genre"] = args.genre
    if args.region:
        kwargs["region"] = args.region
    if args.output:
        kwargs["output"] = args.output

    run(**kwargs)


if __name__ == "__main__":
    main()
