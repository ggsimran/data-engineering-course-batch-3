import json
import logging
import os
from pathlib import Path
from datetime import datetime

import psycopg2
from dotenv import load_dotenv


logger = logging.getLogger(__name__)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

load_dotenv(Path(__file__).parent.parent / ".env")

DB_HOST = os.getenv("DST_DB_HOST")
DB_PORT = os.getenv("DST_DB_PORT")
DB_NAME = os.getenv("DST_DB_NAME")
DB_USER = os.getenv("DST_DB_USER")
DB_PASSWORD = os.getenv("DST_DB_PASSWORD")

RAW_DIR = Path("data/raw")

def get_connection():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )

def clean_value(value):
    if value == "N/A":
        return None
    return value

def load_dim_movie(conn, movie):
    sql = """
        INSERT INTO dim_movie
        (imdb_id, title, rated, plot, poster_url)
        VALUES
        (%(imdb_id)s, %(title)s, %(rated)s, %(plot)s, %(poster_url)s)
        ON CONFLICT (imdb_id) DO NOTHING
        RETURNING movie_key
    """

    with conn.cursor() as curr:
        curr.execute(sql, movie)
        result = curr.fetchone()

        if result:
            return result[0]

        curr.execute(
            """
            SELECT movie_key
            FROM dim_movie
            WHERE imdb_id = %(imdb_id)s
            """,
            movie
        )

        return curr.fetchone()[0]

def load_dim_director(conn, value):
    value = clean_value(value)

    if value is None:
        return None

    value = value.split(",")[0].strip()

    with conn.cursor() as curr:
        curr.execute(
            """
            INSERT INTO dim_director (name)
            VALUES (%s)
            ON CONFLICT (name) DO NOTHING
            """,
            (value,)
        )

        curr.execute(
            """
            SELECT director_key
            FROM dim_director
            WHERE name = %s
            """,
            (value,)
        )

        return curr.fetchone()[0]

def load_dim_country(conn, value):
    value = clean_value(value)

    if value is None:
        return None

    value = value.split(",")[0].strip()

    with conn.cursor() as curr:
        curr.execute(
            """
            INSERT INTO dim_country (country_name)
            VALUES (%s)
            ON CONFLICT (country_name) DO NOTHING
            """,
            (value,)
        )

        curr.execute(
            """
            SELECT country_key
            FROM dim_country
            WHERE country_name = %s
            """,
            (value,)
        )

        return curr.fetchone()[0]

def load_dim_language(conn, value):
    value = clean_value(value)

    if value is None:
        return None

    value = value.split(",")[0].strip()

    with conn.cursor() as curr:
        curr.execute(
            """
            INSERT INTO dim_language (language_name)
            VALUES (%s)
            ON CONFLICT (language_name) DO NOTHING
            """,
            (value,)
        )

        curr.execute(
            """
            SELECT language_key
            FROM dim_language
            WHERE language_name = %s
            """,
            (value,)
        )

        return curr.fetchone()[0]

def load_dim_genre(conn, value):
    with conn.cursor() as curr:
        curr.execute(
            """
            INSERT INTO dim_genre (genre_name)
            VALUES (%s)
            ON CONFLICT (genre_name) DO NOTHING
            """,
            (value,)
        )

        curr.execute(
            """
            SELECT genre_key
            FROM dim_genre
            WHERE genre_name = %s
            """,
            (value,)
        )

        return curr.fetchone()[0]

def load_bridge_movie_genre(conn, movie_key, genre_key):
    with conn.cursor() as curr:
        curr.execute(
            """
            INSERT INTO bridge_movie_genre
            (movie_key, genre_key)
            VALUES (%s, %s)
            ON CONFLICT (movie_key, genre_key) DO NOTHING
            """,
            (movie_key, genre_key)
        )

def load_dim_certificate(conn, value):
    value = clean_value(value)

    if value is None:
        return None

    with conn.cursor() as curr:
        curr.execute(
            """
            INSERT INTO dim_certificate (code)
            VALUES (%s)
            ON CONFLICT (code) DO NOTHING
            """,
            (value,)
        )

        curr.execute(
            """
            SELECT certificate_key
            FROM dim_certificate
            WHERE code = %s
            """,
            (value,)
        )

        return curr.fetchone()[0]

def parse_runtime(value):
    value = clean_value(value)

    if value is None:
        return None

    return int(value.replace(" min", ""))

def parse_votes(value):
    value = clean_value(value)

    if value is None:
        return None

    return int(value.replace(",", ""))

def parse_box_office(value):
    value = clean_value(value)

    if value is None:
        return None

    return float(value.replace("$", "").replace(",", ""))

def parse_release_date(value):
    value = clean_value(value)

    if value is None:
        return None

    date_value = datetime.strptime(
        value,
        "%d %b %Y"
    ).date()

    return int(date_value.strftime("%Y%m%d"))

def parse_rotten_tomatoes(ratings):
    if not ratings:
        return None

    for rating in ratings:
        if rating.get("Source") == "Rotten Tomatoes":
            value = rating.get("Value")

            if value == "N/A":
                return None

            return int(value.replace("%", ""))

    return None

def load_fact_movie(conn, data):
    sql = """
        INSERT INTO fact_movie
        (movie_key, director_key, country_key, language_key,
         certificate_key, release_date_key, runtime_minutes,
         imdb_rating, imdb_votes, metascore,
         rotten_tomatoes_pct, box_office_usd)
        VALUES
        (%(movie_key)s, %(director_key)s, %(country_key)s,
         %(language_key)s, %(certificate_key)s,
         %(release_date_key)s, %(runtime_minutes)s,
         %(imdb_rating)s, %(imdb_votes)s, %(metascore)s,
         %(rotten_tomatoes_pct)s, %(box_office_usd)s)
        ON CONFLICT (movie_key) DO NOTHING
    """

    with conn.cursor() as curr:
        curr.execute(sql, data)

def load_movie(conn, movie):
    movie_data = {
        "imdb_id": clean_value(movie.get("imdbID")),
        "title": clean_value(movie.get("Title")),
        "rated": clean_value(movie.get("Rated")),
        "plot": clean_value(movie.get("Plot")),
        "poster_url": clean_value(movie.get("Poster"))
    }

    movie_key = load_dim_movie(conn, movie_data)

    director_key = load_dim_director(
        conn, movie.get("Director")
    )

    country_key = load_dim_country(
        conn, movie.get("Country")
    )

    language_key = load_dim_language(
        conn, movie.get("Language")
    )

    genres = clean_value(movie.get("Genre"))

    if genres:
        for genre in genres.split(","):
            genre = genre.strip()

            genre_key = load_dim_genre(
                conn,
                genre
            )

            load_bridge_movie_genre(
                conn,
                movie_key,
                genre_key
            )

    certificate_key = load_dim_certificate(
        conn,
        movie.get("Rated")
    )

    imdb_rating = clean_value(
        movie.get("imdbRating")
    )

    if imdb_rating is not None:
        imdb_rating = float(imdb_rating)

    metascore = clean_value(
        movie.get("Metascore")
    )

    if metascore is not None:
        metascore = int(metascore)

    fact_data = {
        "movie_key": movie_key,
        "director_key": director_key,
        "country_key": country_key,
        "language_key": language_key,
        "certificate_key": certificate_key,
        "release_date_key": parse_release_date(
            movie.get("Released")
        ),
        "runtime_minutes": parse_runtime(
            movie.get("Runtime")
        ),
        "imdb_rating": imdb_rating,
        "imdb_votes": parse_votes(
            movie.get("imdbVotes")
        ),
        "metascore": metascore,
        "rotten_tomatoes_pct": parse_rotten_tomatoes(
            movie.get("Ratings")
        ),
        "box_office_usd": parse_box_office(
            movie.get("BoxOffice")
        )
    }

    load_fact_movie(
        conn,
        fact_data
    )

def main():
    conn = get_connection()

    for file in RAW_DIR.glob("*.json"):
        if file.name.startswith("search_") or file.name == "_manifest.json":
            continue

        try:
            with open(file, "r", encoding="utf-8") as f:
                movie = json.load(f)

            load_movie(conn, movie)
            conn.commit()

            logger.info(
                "Loaded %s",
                movie.get("Title")
            )

        except Exception as e:
            conn.rollback()

            logger.error(
                "Failed to load %s: %s",
                file.name,
                e
            )

    conn.close()

if __name__ == "__main__":
    main()