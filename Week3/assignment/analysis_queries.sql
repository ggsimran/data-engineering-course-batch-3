-- Week 3 Warehouse Assignment — Analytical Queries
-- Run these against your loaded movie_dw. See warehouse_assignment.md for the full scenario text.


-- Q8 — Best-rated movie per genre (Intermediate · Window functions)
-- genre_name, title, imdb_rating — one row per genre, the single highest-rated movie in it
WITH ranked_movies AS (
    SELECT
        dg.genre_name,
        dm.title,
        fm.imdb_rating,
        ROW_NUMBER() OVER (
            PARTITION BY dg.genre_name
            ORDER BY fm.imdb_rating DESC
        ) AS rank
    FROM bridge_movie_genre bmg
    JOIN dim_genre dg
        ON bmg.genre_key = dg.genre_key
    JOIN dim_movie dm
        ON bmg.movie_key = dm.movie_key
    JOIN fact_movie fm
        ON bmg.movie_key = fm.movie_key
)
SELECT
    genre_name,
    title,
    imdb_rating
FROM ranked_movies
WHERE rank = 1
ORDER BY genre_name;

-- Q9 — Average rating by decade (Basic–Intermediate · Aggregation)
-- decade, movie_count, avg_imdb_rating (2 decimals) — one row per decade, sorted chronologically
SELECT
    dr.decade,
    COUNT(fm.movie_key) AS movie_count,
    ROUND(AVG(fm.imdb_rating), 2) AS avg_imdb_rating
FROM fact_movie fm
JOIN dim_release_date dr
    ON fm.release_date_key = dr.date_key
GROUP BY dr.decade
ORDER BY dr.decade;

-- Q10 — Directors with the highest average box office (Intermediate · Aggregation + filtering)
-- director_name, movies_loaded, avg_box_office_usd — only directors with 2+ movies loaded,
-- sorted by avg_box_office_usd descending
SELECT
    dd.name AS director_name,
    COUNT(fm.movie_key) AS movies_loaded,
    ROUND(AVG(fm.box_office_usd), 2) AS avg_box_office_usd
FROM fact_movie fm
JOIN dim_director dd
    ON fm.director_key = dd.director_key
GROUP BY dd.name
HAVING COUNT(fm.movie_key) >= 2
ORDER BY avg_box_office_usd DESC;