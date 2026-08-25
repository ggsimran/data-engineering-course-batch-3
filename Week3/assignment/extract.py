"""
extract.py
──────────
Fetches movie details from the OMDb API and lands them as raw JSON files in
data/raw/, one file per movie, named by imdbID. See extraction_assignment.md
for the full requirements.
"""

import json
import logging
import os
import time
from pathlib import Path

import requests 
from dotenv import load_dotenv

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler("extract.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

load_dotenv()
API_KEY = os.getenv("OMDB_API_KEY")
BASE_URL = "https://www.omdbapi.com/"

RAW_DIR = Path("data/raw")
MANIFEST_PATH = RAW_DIR / "manifest.json"
REQUEST_DELAY_SECONDS = 0.5

MOVIES = [
    ("Inception", 2010), ("The Dark Knight", 2008), ("Parasite", 2019),
    ("Spirited Away", 2001), ("The Godfather", 1972), ("Pulp Fiction", 1994),
    ("Interstellar", 2014), ("The Matrix", 1999), ("Titanic", 1997),
    ("Avengers: Endgame", 2019), ("Whiplash", 2014), ("Coco", 2017),
    ("Get Out", 2017), ("Joker", 2019), ("La La Land", 2016),
    ("The Shawshank Redemption", 1994), ("Fight Club", 1999), ("Gladiator", 2000),
    ("The Lion King", 1994), ("Toy Story", 1995), ("Forrest Gump", 1994),
    ("The Social Network", 2010), ("Mad Max: Fury Road", 2015),
    ("Django Unchained", 2012), ("Everything Everywhere All at Once", 2022),
]

SEARCH_KEYWORD = "disney"  # TODO: pick your own keyword/franchise if you like

def load_manifest():
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text())
    return {}

def save_manifest(manifest):
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2))


def fetch_movie(title, year):
    """Fetch one movie by title+year. Returns the parsed JSON dict, or None on failure."""
    try:
        response = requests.get(
            BASE_URL,
            params={"t": title, "y": year, "apikey": API_KEY}
        )
        data = response.json()

        if data["Response"] == "False":
            logger.error(data["Error"])
            return None

        return data

    except requests.RequestException as e:
        logger.error(f"Request failed for '{title}': {e}")
        return None


def fetch_search_page(keyword, page):
    """Fetch one page of search results. Returns the parsed JSON dict, or None on failure."""
    try:
        response = requests.get(
            BASE_URL,
            params={"s": keyword, "page": page, "apikey": API_KEY}
        )
        data = response.json()

        if data["Response"] == "False":
            logger.error(data["Error"])
            return None

        return data

    except requests.RequestException as e:
        logger.error(f"Request failed for search '{keyword}', page {page}: {e}")
        return None


def extract_movies():
    """Fetch every title in MOVIES that isn't already in the manifest, saving each to data/raw/."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest = load_manifest()

    for title, year in MOVIES:
        manifest_key = f"{title}|{year}"
        if manifest_key in manifest:
            logger.info(f"Skipping {title} ({year}) — already in manifest")
            continue

        data = fetch_movie(title, year)

        if data is None:
            continue

        imdb_id = data["imdbID"]
        output_path = RAW_DIR / f"{imdb_id}.json"
        output_path.write_text(json.dumps(data, indent=2))
        manifest[manifest_key] = imdb_id
        save_manifest(manifest)
        logger.info(f"Saved {title} ({year}) to {output_path}")

        time.sleep(REQUEST_DELAY_SECONDS)

def extract_search(keyword):
    """Page through every result for `keyword` and save the combined list to data/raw/."""
    all_results = []
    page = 1
    while True:
        response = fetch_search_page(keyword, page)
        if response is None:
            break

        search_results = response.get("Search", [])
        if not search_results:
            break

        all_results.extend(search_results)

        total_results = int(response.get("totalResults", 0))

        if len(all_results) >= total_results:
            break

        page += 1
        time.sleep(REQUEST_DELAY_SECONDS)

    output_path = RAW_DIR / f"search_{keyword}.json"
    output_path.write_text(json.dumps(all_results, indent=2))
    logger.info(f"Saved {len(all_results)} search results for '{keyword}' to {output_path}")

def main():
    if not API_KEY:
        logger.critical("OMDB_API_KEY not set — add it to Week3/.env")
        raise SystemExit(1)

    extract_movies()
    extract_search(SEARCH_KEYWORD)
    logger.info("Extraction complete.")


if __name__ == "__main__":
    main()
