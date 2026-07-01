"""
CineSoul — Utility Functions & Database Layer
Handles SQLite database, session state, sample data, and helper functions.
"""

import sqlite3
import os
import json
import hashlib
import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import numpy as np
import streamlit as st

from tmdb_api import init_movies_table, load_movies_from_db, save_movies_to_db, search_tmdb_movies, get_tmdb_key

# ──────────────────────────────────────────────
# Database path
# ──────────────────────────────────────────────
DB_PATH = Path(__file__).parent / "cinesoul.db"


# ──────────────────────────────────────────────
# Sample Movie Data (used when no real dataset is loaded)
# ──────────────────────────────────────────────
SAMPLE_MOVIES = [
    {"id": 1, "title": "Inception", "year": 2010, "genres": "Sci-Fi, Thriller, Action",
     "overview": "A thief who steals corporate secrets through dream-sharing technology is given the inverse task of planting an idea into the mind of a C.E.O.",
     "director": "Christopher Nolan", "cast": "Leonardo DiCaprio, Joseph Gordon-Levitt, Elliot Page",
     "keywords": "dream, subconscious, heist, mind-bending", "rating": 8.8,
     "poster": "https://image.tmdb.org/t/p/w500/oYuLEt3zVCKq57qu2F8dT7NIa6f.jpg"},
    {"id": 2, "title": "The Shawshank Redemption", "year": 1994, "genres": "Drama",
     "overview": "Two imprisoned men bond over a number of years, finding solace and eventual redemption through acts of common decency.",
     "director": "Frank Darabont", "cast": "Tim Robbins, Morgan Freeman",
     "keywords": "prison, hope, friendship, redemption", "rating": 9.3,
     "poster": "https://image.tmdb.org/t/p/w500/q6y0Go1tsGEsmtFryDOJo3dEmqu.jpg"},
    {"id": 3, "title": "Interstellar", "year": 2014, "genres": "Sci-Fi, Drama, Adventure",
     "overview": "A team of explorers travel through a wormhole in space in an attempt to ensure humanity's survival.",
     "director": "Christopher Nolan", "cast": "Matthew McConaughey, Anne Hathaway, Jessica Chastain",
     "keywords": "space, time, love, survival, wormhole", "rating": 8.6,
     "poster": "https://image.tmdb.org/t/p/w500/gEU2QniE6E77NI6lCU6MxlNBvIx.jpg"},
    {"id": 4, "title": "Pulp Fiction", "year": 1994, "genres": "Crime, Drama, Thriller",
     "overview": "The lives of two mob hitmen, a boxer, a gangster and his wife intertwine in four tales of violence and redemption.",
     "director": "Quentin Tarantino", "cast": "John Travolta, Uma Thurman, Samuel L. Jackson",
     "keywords": "nonlinear, crime, dark comedy, cult", "rating": 8.9,
     "poster": "https://image.tmdb.org/t/p/w500/d5iIlFn5s0ImszYzBPb8JPIfbXD.jpg"},
    {"id": 5, "title": "The Dark Knight", "year": 2008, "genres": "Action, Crime, Drama, Thriller",
     "overview": "When the menace known as the Joker wreaks havoc on Gotham, Batman must accept one of the greatest psychological and physical tests.",
     "director": "Christopher Nolan", "cast": "Christian Bale, Heath Ledger, Aaron Eckhart",
     "keywords": "superhero, chaos, morality, villain", "rating": 9.0,
     "poster": "https://m.media-amazon.com/images/M/MV5BMTMxNTMwODM0NF5BMl5BanBnXkFtZTcwODAyMTk2Mw@@._V1_SX300.jpg"},
    {"id": 6, "title": "Spirited Away", "year": 2001, "genres": "Animation, Fantasy, Adventure",
     "overview": "During her family's move, a sullen 10-year-old girl wanders into a world ruled by gods, witches, and spirits.",
     "director": "Hayao Miyazaki", "cast": "Rumi Hiiragi, Miyu Irino",
     "keywords": "anime, spirit world, coming of age, magical", "rating": 8.6,
     "poster": "https://image.tmdb.org/t/p/w500/39wmItIWsg5sZMyRUHLkWBcuVCM.jpg"},
    {"id": 7, "title": "Parasite", "year": 2019, "genres": "Thriller, Drama, Comedy",
     "overview": "Greed and class discrimination threaten the newly formed symbiotic relationship between the wealthy Park family and the destitute Kim clan.",
     "director": "Bong Joon-ho", "cast": "Song Kang-ho, Lee Sun-kyun, Cho Yeo-jeong",
     "keywords": "class divide, social satire, twist, dark comedy", "rating": 8.5,
     "poster": "https://image.tmdb.org/t/p/w500/7IiTTgloJzvGI1TAYymCfbfl3vT.jpg"},
    {"id": 8, "title": "Eternal Sunshine of the Spotless Mind", "year": 2004, "genres": "Drama, Romance, Sci-Fi",
     "overview": "When their relationship turns sour, a couple undergoes a medical procedure to have each other erased from their memories.",
     "director": "Michel Gondry", "cast": "Jim Carrey, Kate Winslet",
     "keywords": "memory, love, heartbreak, identity", "rating": 8.3,
     "poster": "https://image.tmdb.org/t/p/w500/5MwkWH9tYHv3mV9OdYTMR5qreIz.jpg"},
    {"id": 9, "title": "Whiplash", "year": 2014, "genres": "Drama, Music",
     "overview": "A promising young drummer enrolls at a cutthroat music conservatory where his dreams of greatness are mentored by an instructor who will stop at nothing.",
     "director": "Damien Chazelle", "cast": "Miles Teller, J.K. Simmons",
     "keywords": "obsession, perfection, music, ambition", "rating": 8.5,
     "poster": "https://image.tmdb.org/t/p/w500/7fn624j5lj3xTme2SgiLCeuedmO.jpg"},
    {"id": 10, "title": "The Grand Budapest Hotel", "year": 2014, "genres": "Comedy, Drama, Adventure",
     "overview": "A writer encounters the owner of an aging high-class hotel, who tells him of his early years serving as a lobby boy.",
     "director": "Wes Anderson", "cast": "Ralph Fiennes, F. Murray Abraham, Tony Revolori",
     "keywords": "quirky, visual, hotel, adventure, europe", "rating": 8.1,
     "poster": "https://image.tmdb.org/t/p/w500/eWdyYQreja6JGCzqHWXpWHDrrPo.jpg"},
    {"id": 11, "title": "Fight Club", "year": 1999, "genres": "Drama, Thriller",
     "overview": "An insomniac office worker and a devil-may-care soap maker form an underground fight club.",
     "director": "David Fincher", "cast": "Brad Pitt, Edward Norton, Helena Bonham Carter",
     "keywords": "identity, anarchy, consumerism, twist", "rating": 8.8,
     "poster": "https://image.tmdb.org/t/p/w500/pB8BM7pdSp6B6Ih7QZ4DrQ3PmJK.jpg"},
    {"id": 12, "title": "La La Land", "year": 2016, "genres": "Romance, Drama, Music, Comedy",
     "overview": "While navigating their careers in Los Angeles, a pianist and an actress fall in love while attempting to reconcile their aspirations.",
     "director": "Damien Chazelle", "cast": "Ryan Gosling, Emma Stone",
     "keywords": "jazz, dreams, hollywood, bittersweet, musical", "rating": 8.0,
     "poster": "https://image.tmdb.org/t/p/w500/uDO8zWDhfWwoFdKS4fzkUJt0Rf0.jpg"},
    {"id": 13, "title": "Blade Runner 2049", "year": 2017, "genres": "Sci-Fi, Drama, Thriller",
     "overview": "Young Blade Runner K's discovery of a long-buried secret leads him to track down former Blade Runner Rick Deckard.",
     "director": "Denis Villeneuve", "cast": "Ryan Gosling, Harrison Ford, Ana de Armas",
     "keywords": "dystopia, replicant, identity, cyberpunk, neo-noir", "rating": 8.0,
     "poster": "https://image.tmdb.org/t/p/w500/gajva2L0rPYkEWjzgFlBXCAVBE5.jpg"},
    {"id": 14, "title": "The Godfather", "year": 1972, "genres": "Crime, Drama",
     "overview": "The aging patriarch of an organized crime dynasty in postwar New York City transfers control of his clandestine empire to his reluctant youngest son.",
     "director": "Francis Ford Coppola", "cast": "Marlon Brando, Al Pacino, James Caan",
     "keywords": "mafia, family, power, loyalty, classic", "rating": 9.2,
     "poster": "https://image.tmdb.org/t/p/w500/3bhkrj58Vtu7enYsRolD1fZdja1.jpg"},
    {"id": 15, "title": "Her", "year": 2013, "genres": "Romance, Sci-Fi, Drama",
     "overview": "In a near future, a lonely writer develops an unlikely relationship with an operating system designed to meet his every need.",
     "director": "Spike Jonze", "cast": "Joaquin Phoenix, Scarlett Johansson",
     "keywords": "AI, loneliness, love, technology, future", "rating": 8.0,
     "poster": "https://image.tmdb.org/t/p/w500/eCOtqtfvn7mxGl6nfmq4b1exJRc.jpg"},
    {"id": 16, "title": "Arrival", "year": 2016, "genres": "Sci-Fi, Drama, Mystery",
     "overview": "A linguist works with the military to communicate with alien lifeforms after twelve mysterious spacecraft appear around the world.",
     "director": "Denis Villeneuve", "cast": "Amy Adams, Jeremy Renner, Forest Whitaker",
     "keywords": "aliens, language, time, communication, emotional", "rating": 7.9,
     "poster": "https://image.tmdb.org/t/p/w500/x2FJsf1ElAgr63Y3PNPtJrcmpoe.jpg"},
    {"id": 17, "title": "Moonlight", "year": 2016, "genres": "Drama",
     "overview": "A young African-American man grapples with his identity and sexuality while experiencing the everyday struggles of childhood, adolescence, and burgeoning adulthood.",
     "director": "Barry Jenkins", "cast": "Mahershala Ali, Trevante Rhodes, Naomie Harris",
     "keywords": "identity, growing up, vulnerability, poetic", "rating": 7.4,
     "poster": "https://image.tmdb.org/t/p/w500/4911T5FbJ9eD2Faz5Z8cT3SUhU3.jpg"},
    {"id": 18, "title": "Mad Max: Fury Road", "year": 2015, "genres": "Action, Adventure, Sci-Fi",
     "overview": "In a post-apocalyptic wasteland, a woman rebels against a tyrannical ruler in search for her homeland with the aid of a group of female prisoners.",
     "director": "George Miller", "cast": "Tom Hardy, Charlize Theron",
     "keywords": "dystopia, chase, feminist, explosive, wasteland", "rating": 8.1,
     "poster": "https://image.tmdb.org/t/p/w500/8tZYtuWezp8JbcsvHYO0O46tFbo.jpg"},
    {"id": 19, "title": "Everything Everywhere All at Once", "year": 2022, "genres": "Action, Adventure, Comedy, Sci-Fi",
     "overview": "An aging Chinese immigrant is swept up in an insane adventure, where she alone can save what's important to her by connecting with the lives she could have led.",
     "director": "Daniel Kwan, Daniel Scheinert", "cast": "Michelle Yeoh, Stephanie Hsu, Ke Huy Quan",
     "keywords": "multiverse, family, absurdist, emotional, immigrant", "rating": 8.0,
     "poster": "https://image.tmdb.org/t/p/w500/w3LxiVYdWWRvEVdn5RYq6jIqkb1.jpg"},
    {"id": 20, "title": "The Silence of the Lambs", "year": 1991, "genres": "Thriller, Crime, Horror",
     "overview": "A young F.B.I. cadet must receive the help of an incarcerated and manipulative cannibal killer to help catch another serial killer.",
     "director": "Jonathan Demme", "cast": "Jodie Foster, Anthony Hopkins",
     "keywords": "serial killer, psychology, FBI, horror, cat and mouse", "rating": 8.6,
     "poster": "https://m.media-amazon.com/images/M/MV5BNjNhZTk0ZmEtNjJhMi00YzFlLWE1MmEtYzM1M2ZmMGMwMTU4XkEyXkFqcGdeQXVyNjU0OTQ0OTY@._V1_SX300.jpg"},
]


# ──────────────────────────────────────────────
# Mood Presets
# ──────────────────────────────────────────────
MOOD_PRESETS = {
    "🌧️ Rainy Night": {
        "genres": ["Drama", "Romance", "Mystery"],
        "keywords": ["melancholy", "poetic", "atmospheric", "introspective"],
        "description": "Moody, atmospheric films perfect for the sound of rain."
    },
    "💕 Date Night": {
        "genres": ["Romance", "Comedy", "Drama"],
        "keywords": ["love", "charming", "witty", "heartwarming"],
        "description": "Romantic and captivating films for a perfect evening together."
    },
    "🤯 Mindfuck": {
        "genres": ["Sci-Fi", "Thriller", "Mystery"],
        "keywords": ["twist", "mind-bending", "identity", "nonlinear", "puzzle"],
        "description": "Films that will shatter your reality and leave you speechless."
    },
    "💔 After Breakup": {
        "genres": ["Drama", "Romance"],
        "keywords": ["heartbreak", "healing", "identity", "loneliness", "cathartic"],
        "description": "Films that understand your pain and gently help you heal."
    },
    "🔥 Adrenaline Rush": {
        "genres": ["Action", "Thriller", "Adventure"],
        "keywords": ["explosive", "chase", "intense", "survival"],
        "description": "High-octane films that will get your heart pumping."
    },
    "🌙 Late Night Existential": {
        "genres": ["Drama", "Sci-Fi", "Philosophy"],
        "keywords": ["existential", "meaning", "identity", "time", "consciousness"],
        "description": "Deep, contemplative films for those 3 AM thoughts."
    },
    "😂 Need a Laugh": {
        "genres": ["Comedy"],
        "keywords": ["funny", "witty", "absurd", "feel-good", "satire"],
        "description": "Films guaranteed to lift your spirits and make you smile."
    },
    "👻 Cozy Horror": {
        "genres": ["Horror", "Thriller", "Mystery"],
        "keywords": ["atmospheric", "gothic", "suspense", "psychological"],
        "description": "Creepy but cozy — spooky vibes without losing sleep."
    },
}


# ──────────────────────────────────────────────
# Database Initialization
# ──────────────────────────────────────────────
def init_database():
    """Create all required database tables if they don't exist."""
    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)
    
    init_movies_table()

    c.execute("""
        CREATE TABLE IF NOT EXISTS watch_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            movie_id INTEGER,
            rating REAL,
            review TEXT,
            watched_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS weekly_picks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            movie_id INTEGER,
            reason TEXT,
            week_start TEXT,
            watched INTEGER DEFAULT 0,
            rating REAL,
            review TEXT,
            picked_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS taste_profile (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            profile_data TEXT,
            updated_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            role TEXT,
            message TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()


# ──────────────────────────────────────────────
# User Management
# ──────────────────────────────────────────────
def get_or_create_user(username: str) -> int:
    """Get user ID by username, or create a new user. Returns user_id."""
    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()
    c.execute("SELECT id FROM users WHERE username = ?", (username,))
    row = c.fetchone()
    if row:
        user_id = row[0]
    else:
        c.execute("INSERT INTO users (username) VALUES (?)", (username,))
        conn.commit()
        user_id = c.lastrowid
    conn.close()
    return user_id


# ──────────────────────────────────────────────
# Watch History
# ──────────────────────────────────────────────
def add_to_watch_history(user_id: int, movie_id: int, rating: float = None, review: str = None):
    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()
    c.execute(
        "INSERT INTO watch_history (user_id, movie_id, rating, review) VALUES (?, ?, ?, ?)",
        (user_id, movie_id, rating, review)
    )
    conn.commit()
    conn.close()
    get_watch_history.clear()

@st.cache_data(show_spinner=False)
def get_watch_history(user_id: int) -> list:
    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()
    c.execute(
        "SELECT movie_id, rating, review, watched_at FROM watch_history WHERE user_id = ? ORDER BY watched_at DESC",
        (user_id,)
    )
    rows = c.fetchall()
    conn.close()
    return [{"movie_id": r[0], "rating": r[1], "review": r[2], "watched_at": r[3]} for r in rows]


# ──────────────────────────────────────────────
# Taste Profile
# ──────────────────────────────────────────────
def save_taste_profile(user_id: int, profile: dict):
    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()
    data = json.dumps(profile)
    c.execute("DELETE FROM taste_profile WHERE user_id = ?", (user_id,))
    c.execute("INSERT INTO taste_profile (user_id, profile_data) VALUES (?, ?)", (user_id, data))
    conn.commit()
    conn.close()
    get_taste_profile.clear()

@st.cache_data(show_spinner=False)
def get_taste_profile(user_id: int) -> dict:
    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()
    c.execute("SELECT profile_data FROM taste_profile WHERE user_id = ? ORDER BY updated_at DESC LIMIT 1", (user_id,))
    row = c.fetchone()
    conn.close()
    if row:
        return json.loads(row[0])
    return _default_taste_profile()


def _default_taste_profile() -> dict:
    return {
        "favorite_genres": {"Sci-Fi": 0.8, "Drama": 0.7, "Thriller": 0.65, "Romance": 0.5, "Comedy": 0.45,
                            "Action": 0.6, "Horror": 0.3, "Animation": 0.4, "Adventure": 0.55, "Mystery": 0.5},
        "favorite_directors": ["Christopher Nolan", "Denis Villeneuve", "Bong Joon-ho"],
        "mood_tendency": "Cerebral & Emotional",
        "avg_rating": 7.8,
        "total_watched": 0,
        "top_keywords": ["mind-bending", "emotional", "visually stunning", "thought-provoking"],
    }


def compute_taste_from_history(user_id: int) -> dict:
    """Re-compute taste profile based on watch history."""
    history = get_watch_history(user_id)
    movies_df = get_movies_dataframe()
    profile = _default_taste_profile()

    if not history:
        return profile

    watched_ids = [h["movie_id"] for h in history]
    ratings = [h["rating"] for h in history if h["rating"]]

    watched_movies = movies_df[movies_df["id"].isin(watched_ids)]
    if watched_movies.empty:
        return profile

    # Genre affinity
    genre_scores = {}
    for _, movie in watched_movies.iterrows():
        genres = [g.strip() for g in str(movie.get("genres", "")).split(",")]
        r = next((h["rating"] for h in history if h["movie_id"] == movie["id"] and h["rating"]), 7.0)
        for g in genres:
            if g:
                genre_scores.setdefault(g, []).append(r / 10.0)

    profile["favorite_genres"] = {g: round(np.mean(s), 2) for g, s in genre_scores.items()}
    profile["avg_rating"] = round(np.mean(ratings), 1) if ratings else 7.5
    profile["total_watched"] = len(history)

    save_taste_profile(user_id, profile)
    return profile


# ──────────────────────────────────────────────
# Chat History
# ──────────────────────────────────────────────
def save_chat_message(user_id: int, role: str, message: str):
    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()
    c.execute("INSERT INTO chat_history (user_id, role, message) VALUES (?, ?, ?)", (user_id, role, message))
    conn.commit()
    conn.close()


def get_chat_history(user_id: int, limit: int = 50) -> list:
    conn = sqlite3.connect(str(DB_PATH))
    c = conn.cursor()
    c.execute(
        "SELECT role, message FROM chat_history WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
        (user_id, limit)
    )
    rows = c.fetchall()
    conn.close()
    return [{"role": r[0], "content": r[1]} for r in reversed(rows)]


# ──────────────────────────────────────────────
# Movies Data
# ──────────────────────────────────────────────
@st.cache_data(ttl=60)
def get_movies_dataframe() -> pd.DataFrame:
    """
    Returns the movie dataset as a DataFrame from the local SQLite database.
    If empty, seeds it with SAMPLE_MOVIES. 
    The database grows organically as users search TMDB.
    """
    df = load_movies_from_db()
    if df.empty:
        save_movies_to_db(SAMPLE_MOVIES)
        df = load_movies_from_db()
    return df


def get_movie_by_id(movie_id: int) -> dict:
    df = get_movies_dataframe()
    row = df[df["id"] == movie_id]
    if not row.empty:
        return row.iloc[0].to_dict()
    return None


def search_movies(query: str, df: pd.DataFrame = None) -> pd.DataFrame:
    api_key = get_tmdb_key()
    if api_key:
        # Fetch from TMDB real-time and save to local DB
        search_tmdb_movies(query, api_key)
        get_movies_dataframe.clear()
        
    if df is None:
        df = get_movies_dataframe()
    query_lower = query.lower()
    mask = (
        df["title"].str.lower().str.contains(query_lower, na=False) |
        df["genres"].str.lower().str.contains(query_lower, na=False) |
        df["director"].str.lower().str.contains(query_lower, na=False) |
        df["cast"].str.lower().str.contains(query_lower, na=False)
    )
    return df[mask]


# ──────────────────────────────────────────────
# Session State Helpers
# ──────────────────────────────────────────────
def init_session_state():
    """Initialize all session state variables."""
    defaults = {
        "user_id": None,
        "username": "cinephile",
        "current_page": "🏠 Home",
        "chat_messages": [],
        "weekly_pick": None,
        "taste_profile": None,
        "group_members": [],
        "detail_movie_id": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


# ──────────────────────────────────────────────
# UI Helpers
# ──────────────────────────────────────────────
def render_html(html_code, target=st):
    """Safely render HTML in Streamlit"""
    target.markdown(html_code, unsafe_allow_html=True)

def load_css():
    """Load custom CSS from styles.css."""
    css_path = Path(__file__).parent / "styles.css"
    if css_path.exists():
        with open(css_path) as f:
            render_html(f"<style>{f.read()}</style>")


def render_movie_card(movie: dict, show_reason: str = None, col=None):
    """Render a beautiful movie card with poster, title, rating, genres. Clickable for details."""
    target = col if col else st
    poster = movie.get("poster")
    title = movie.get("title") or "Not Available"
    year = movie.get("year") or "Not Available"
    rating = movie.get("rating") or "Not Available"
    genres = movie.get("genres") or "Not Available"
    overview = movie.get("overview") or "Not Available"
    director = movie.get("director") or "Not Available"
    cast_ = movie.get("cast") or "Not Available"
    movie_id = movie.get("id", 0)

    # SVG-based fallback placeholder that always works (no external service)
    fallback_svg = (
        "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='300' height='450' "
        "viewBox='0 0 300 450'%3E%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E"
        "%3Cstop offset='0%25' stop-color='%231a1a2e'/%3E%3Cstop offset='100%25' stop-color='%2316213e'/%3E"
        "%3C/linearGradient%3E%3C/defs%3E%3Crect width='300' height='450' fill='url(%23g)'/%3E"
        "%3Ctext x='150' y='210' text-anchor='middle' fill='%235A5A6E' font-family='sans-serif' "
        "font-size='14'%3E🎬%3C/text%3E%3Ctext x='150' y='240' text-anchor='middle' fill='%238B8B9E' "
        f"font-family='sans-serif' font-size='12'%3E{title[:20]}%3C/text%3E%3C/svg%3E"
    )

    # Auto-extract explanation if not explicitly passed
    if not show_reason:
        show_reason = movie.get("explanation") or movie.get("anti_reason") or movie.get("reason")

    reason_html = f"""
    <div style="margin: 0 0.8rem 1rem; padding: 0.8rem; background: linear-gradient(135deg, rgba(212,168,67,0.12), rgba(229,9,20,0.05)); border-left: 3px solid #D4A843; border-radius: 4px;">
        <div style="font-size: 0.7rem; text-transform: uppercase; letter-spacing: 1px; color: #D4A843; margin-bottom: 4px; font-weight: 600;">✨ CineSoul Insight</div>
        <div style="font-size: 0.82rem; color: #E8E6E3; line-height: 1.5; font-style: italic;">{show_reason}</div>
    </div>
    """ if show_reason else ""

    card_html = f"""
    <div class="movie-card animate-in">
        <div class="poster-wrapper">
            <img src="{poster}" alt="{title}"
                 onerror="this.onerror=null; this.src='{fallback_svg}';"
                 style="width:100%; aspect-ratio:2/3; object-fit:cover; border-radius:12px 12px 0 0;">
        </div>
        <div class="card-body">
            <div class="movie-title">{title}</div>
            <div class="movie-meta">{year} · {genres.split(',')[0].strip()}</div>
            <span class="movie-rating">⭐ {rating}</span>
        </div>
        {reason_html}
    </div>
    """
    render_html(card_html, target=target)

    # Clickable button to navigate to the full Movie Detail Page
    if target.button(f"🎬 View Details", key=f"detail_btn_{movie_id}_{id(target)}", use_container_width=True):
        st.session_state.detail_movie_id = movie_id
        st.session_state.current_page = "🎬 Movie Detail"
        st.rerun()


def render_section_header(title: str, subtitle: str = None):
    """Render a styled section header."""
    render_html(f'<div class="section-header">{title}</div>')
    if subtitle:
        render_html(f'<p style="color:#8B8B9E; margin-top:-0.8rem; font-size:0.92rem;">{subtitle}</p>')
