-- Week 3 Warehouse Assignment — Answers
-- Fill in each CREATE TABLE below. See warehouse_assignment.md for the full spec.
-- Run this against a fresh database, e.g.:
--   psql -U postgres -d postgres -c "CREATE DATABASE movie_dw;"
--   psql -U postgres -d movie_dw -f warehouse.sql


-- Q1 — dim_movie
-- movie_key (surrogate PK), imdb_id (UNIQUE NOT NULL, natural key), title, rated, plot, poster_url

CREATE TABLE dim_movie (
    movie_key SERIAL PRIMARY KEY,
    imdb_id VARCHAR(20) UNIQUE NOT NULL,
    title TEXT,
    rated VARCHAR(50),
    plot TEXT,
    poster_url TEXT
);

-- Q2 — dim_director, dim_country, dim_language
-- Each: surrogate key + UNIQUE name column. Store only the first-listed value from the
-- comma-separated OMDb field — note the simplification in a comment on each table.
CREATE TABLE dim_director (
    director_key SERIAL PRIMARY KEY,
    name VARCHAR(255) UNIQUE NOT NULL
);

CREATE TABLE dim_country (
    country_key SERIAL PRIMARY KEY,
    country_name VARCHAR(255) UNIQUE NOT NULL
);

CREATE TABLE dim_language (
    language_key SERIAL PRIMARY KEY,
    language_name VARCHAR(255) UNIQUE NOT NULL
);


-- Q3 — dim_genre + bridge_movie_genre
-- dim_genre: genre_key, genre_name (UNIQUE)
-- bridge_movie_genre: movie_key, genre_key — composite PK, both REFERENCES
-- Comment: why can't dim_movie just have a genre_key FK column like it has director_key?
CREATE TABLE dim_genre (
    genre_key SERIAL PRIMARY KEY,
    genre_name VARCHAR(100) UNIQUE NOT NULL
);

CREATE TABLE bridge_movie_genre (
    movie_key INTEGER NOT NULL REFERENCES dim_movie(movie_key),
    genre_key INTEGER NOT NULL REFERENCES dim_genre(genre_key),
    PRIMARY KEY (movie_key, genre_key)
);

-- due to diff genres of movies and genre ca n belong to muliple movies


-- Q4 — dim_certificate
-- certificate_key, code (UNIQUE) — for the Rated field (PG-13, R, G, Not Rated, ...)

CREATE TABLE dim_certificate (
    certificate_key SERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL
);

-- Q5 — dim_release_date
-- date_key (YYYYMMDD INTEGER PK), full_date, year, decade, month, month_name
-- Populate with generate_series, 1900-01-01 through today (same pattern as class's dim_date)
CREATE TABLE dim_release_date (
    date_key INTEGER PRIMARY KEY,
    full_date DATE NOT NULL,
    year INTEGER NOT NULL,
    decade INTEGER NOT NULL,
    month INTEGER NOT NULL,
    month_name VARCHAR(20) NOT NULL
);

INSERT INTO dim_release_date (
    date_key,
    full_date,
    year,
    decade,
    month,
    month_name
)
SELECT
    TO_CHAR(d, 'YYYYMMDD')::INTEGER AS date_key,
    d::DATE AS full_date,
    EXTRACT(YEAR FROM d)::INTEGER AS year,
    (EXTRACT(YEAR FROM d)::INTEGER / 10) * 10 AS decade,
    EXTRACT(MONTH FROM d)::INTEGER AS month,
    TO_CHAR(d, 'FMMonth') AS month_name
FROM generate_series(
    DATE '1900-01-01',
    CURRENT_DATE,
    INTERVAL '1 day'
) AS d;


-- Q6 — fact_movie
-- One row per movie. FKs to every dimension above, plus measures:
-- runtime_minutes, imdb_rating, imdb_votes, metascore, rotten_tomatoes_pct, box_office_usd
-- UNIQUE constraint tying each row back to its dim_movie row (for idempotent loads)
CREATE TABLE fact_movie (
    fact_movie_key SERIAL PRIMARY KEY,

    movie_key INTEGER NOT NULL
        REFERENCES dim_movie(movie_key),

    director_key INTEGER
        REFERENCES dim_director(director_key),

    country_key INTEGER
        REFERENCES dim_country(country_key),

    language_key INTEGER
        REFERENCES dim_language(language_key),

    certificate_key INTEGER
        REFERENCES dim_certificate(certificate_key),

    release_date_key INTEGER
        REFERENCES dim_release_date(date_key),

    runtime_minutes INTEGER,
    imdb_rating NUMERIC(3,1),
    imdb_votes INTEGER,
    metascore INTEGER,
    rotten_tomatoes_pct INTEGER,
    box_office_usd NUMERIC(15,2)
);

ALTER TABLE fact_movie
ADD CONSTRAINT unique_fact_movie
UNIQUE (movie_key);