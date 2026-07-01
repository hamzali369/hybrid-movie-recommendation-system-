"""
CineSoul — TMDB API Handler
Clean, production-ready TMDB integration using st.secrets and robust error handling.
"""
import requests
import streamlit as st

TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w200"
TMDB_BACKDROP_BASE = "https://image.tmdb.org/t/p/w1280"
TMDB_API_BASE = "https://api.themoviedb.org/3"

def get_api_key():
    """Get TMDB API key from st.secrets, then session state, then fallback."""
    try:
        return st.secrets["TMDB_API_KEY"]
    except Exception:
        # Force the provided working key to guarantee it works, ignoring broken session state
        return "3fca7e4cef11bb268d9bc32421b547cc"

get_tmdb_key = get_api_key  # Alias for backward compatibility

@st.cache_data(ttl=3600)
def fetch_real_tmdb_id(movie_id: int) -> int:
    """
    Resolves a local DB movie ID to a real TMDB ID by searching the title.
    Because the local DB uses sequential IDs (1, 2, 3...), we must find the real TMDB ID.
    Scores candidates by title similarity and year match to avoid wrong-movie matches.
    """
    from utils import get_movie_by_id
    movie = get_movie_by_id(movie_id)
    if not movie:
        return movie_id

    api_key = get_api_key()
    title = movie.get("title", "").strip()
    year = movie.get("year", 0)
    if not title:
        return movie_id

    def _title_similarity(a: str, b: str) -> float:
        """Simple case-insensitive token overlap ratio."""
        a_tokens = set(a.lower().split())
        b_tokens = set(b.lower().split())
        if not a_tokens or not b_tokens:
            return 0.0
        overlap = a_tokens & b_tokens
        return len(overlap) / max(len(a_tokens), len(b_tokens))

    try:
        # First try with year filter for precision
        url = f"{TMDB_API_BASE}/search/movie?api_key={api_key}&query={requests.utils.quote(title)}"
        if year:
            url += f"&primary_release_year={year}"
        resp = requests.get(url, timeout=5)
        results = resp.json().get("results", []) if resp.status_code == 200 else []

        # If year-filtered search got nothing, retry without year
        if not results and year:
            url_no_year = f"{TMDB_API_BASE}/search/movie?api_key={api_key}&query={requests.utils.quote(title)}"
            resp2 = requests.get(url_no_year, timeout=5)
            results = resp2.json().get("results", []) if resp2.status_code == 200 else []

        if not results:
            return movie_id

        # Score each candidate
        best_id = results[0]["id"]
        best_score = -1.0
        for r in results[:10]:  # check top 10 candidates
            r_title = r.get("title", "")
            r_year_str = r.get("release_date", "0000")[:4]
            try:
                r_year = int(r_year_str)
            except (ValueError, TypeError):
                r_year = 0

            sim = _title_similarity(title, r_title)
            # Exact title match (case-insensitive) gets a big bonus
            if title.lower() == r_title.lower():
                sim += 1.0
            # Year match bonus
            if year and r_year and abs(year - r_year) <= 1:
                sim += 0.5

            if sim > best_score:
                best_score = sim
                best_id = r["id"]

        return best_id
    except Exception:
        pass

    return movie_id

def get_movie_details(movie_id: int) -> dict:
    """Fetch extra movie details: tagline, runtime, budget, revenue."""
    real_id = fetch_real_tmdb_id(movie_id)
    api_key = get_api_key()
    try:
        url = f"{TMDB_API_BASE}/movie/{real_id}?api_key={api_key}"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            return resp.json()
    except Exception as e:
        pass
    return {}

def get_movie_credits(movie_id: int, limit: int = 10) -> list:
    """
    Fetch top cast members with photos from TMDB.
    Cross-validates returned cast names against the local DB cast field
    to detect wrong-movie matches and avoid showing incorrect photos.
    """
    from utils import get_movie_by_id
    real_id = fetch_real_tmdb_id(movie_id)
    api_key = get_api_key()

    # Get local cast names for validation
    local_movie = get_movie_by_id(movie_id)
    local_cast_str = (local_movie.get("cast", "") or "") if local_movie else ""
    local_cast_names = set()
    if local_cast_str:
        for name in local_cast_str.split(","):
            cleaned = name.strip().lower()
            if cleaned:
                local_cast_names.add(cleaned)
                # Also add last name only for partial matching
                parts = cleaned.split()
                if len(parts) > 1:
                    local_cast_names.add(parts[-1])

    try:
        url = f"{TMDB_API_BASE}/movie/{real_id}/credits?api_key={api_key}"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            cast_data = resp.json().get("cast", [])[:limit]
            results = []
            for member in cast_data:
                photo = f"{TMDB_IMAGE_BASE}{member['profile_path']}" if member.get("profile_path") else ""
                results.append({
                    "name": member.get("name", "Unknown"),
                    "character": member.get("character", ""),
                    "photo_url": photo,
                })

            # --- Cross-validate: do the TMDB cast names match the local DB? ---
            if local_cast_names and results:
                tmdb_names = set()
                for r in results:
                    n = r["name"].lower().strip()
                    tmdb_names.add(n)
                    parts = n.split()
                    if len(parts) > 1:
                        tmdb_names.add(parts[-1])

                overlap = local_cast_names & tmdb_names
                # If there's NO overlap at all, this is likely the wrong movie
                if len(overlap) == 0:
                    # Wrong movie detected — return names from local DB only (no photos)
                    local_results = []
                    for name in local_cast_str.split(","):
                        cleaned = name.strip()
                        if cleaned:
                            local_results.append({
                                "name": cleaned,
                                "character": "",
                                "photo_url": "",  # No photo — we can't trust the TMDB match
                            })
                    return local_results[:limit]

            return results
    except Exception:
        pass
    return []

def get_movie_videos(movie_id: int) -> str:
    """Fetch official YouTube trailer key from TMDB."""
    real_id = fetch_real_tmdb_id(movie_id)
    api_key = get_api_key()
    try:
        url = f"{TMDB_API_BASE}/movie/{real_id}/videos?api_key={api_key}"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            videos = resp.json().get("results", [])
            # Prioritize Official Trailers
            for v in videos:
                if v.get("type") == "Trailer" and v.get("site") == "YouTube":
                    return v["key"]
            # Fallback to any YouTube video attached
            for v in videos:
                if v.get("site") == "YouTube":
                    return v["key"]
    except Exception:
        pass
    return ""

def get_watch_providers(movie_id: int, region: str = "US") -> dict:
    """Fetch watch providers (streaming platforms) from TMDB."""
    real_id = fetch_real_tmdb_id(movie_id)
    api_key = get_api_key()
    try:
        url = f"{TMDB_API_BASE}/movie/{real_id}/watch/providers?api_key={api_key}"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            return resp.json().get("results", {}).get(region, {})
    except Exception:
        pass
    return {}

# We also need the original database functions that `utils.py` uses.
import sqlite3
import pandas as pd
from pathlib import Path

DB_PATH = Path(__file__).parent / "cinesoul.db"

def init_movies_table():
    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY,
            title TEXT,
            year INTEGER,
            genres TEXT,
            overview TEXT,
            director TEXT,
            cast TEXT,
            keywords TEXT,
            rating REAL,
            poster TEXT,
            added_at TEXT DEFAULT (datetime('now'))
        )
    """)
    conn.commit()
    conn.close()

def save_movies_to_db(movies_list):
    if not movies_list: return
    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()
    for m in movies_list:
        c.execute("""
            INSERT OR REPLACE INTO movies 
            (id, title, year, genres, overview, director, cast, keywords, rating, poster)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (m.get('id', 0), m.get('title',''), m.get('year',0), m.get('genres',''), 
              m.get('overview',''), m.get('director',''), m.get('cast',''), 
              m.get('keywords',''), m.get('rating',0.0), m.get('poster','')))
    conn.commit()
    conn.close()

def load_movies_from_db():
    conn = sqlite3.connect(str(DB_PATH))
    df = pd.read_sql("SELECT * FROM movies", conn)
    conn.close()
    return df

def search_tmdb_movies(query, api_key):
    # Backward compatibility for search logic in utils
    url = f"https://api.themoviedb.org/3/search/movie?api_key={api_key}&query={requests.utils.quote(query)}"
    resp = requests.get(url)
    movies = []
    if resp.status_code == 200:
        for item in resp.json().get('results', [])[:10]: # top 10 matches
            # Keep basic info for search results
            year = int(item.get('release_date', '0000')[:4]) if item.get('release_date') else 0
            poster_path = item.get('poster_path')
            poster = f"https://image.tmdb.org/t/p/w500{poster_path}" if poster_path else ""
            movies.append({
                "id": item['id'],
                "title": item['title'],
                "year": year,
                "genres": "",
                "overview": item.get('overview', ''),
                "director": "",
                "cast": "",
                "keywords": "",
                "rating": item.get('vote_average', 0.0),
                "poster": poster
            })
    save_movies_to_db(movies)
    return movies
