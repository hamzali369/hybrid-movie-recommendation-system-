"""
CineSoul — Personal Film Club
Every week, CineSoul picks exactly 1 movie tailored to the user's evolving taste.
Handles weekly pick generation, watch tracking, reviews, and taste evolution.
"""

import sqlite3
import random
from datetime import datetime, timedelta
from pathlib import Path

from utils import (
    DB_PATH,
    get_movies_dataframe,
    get_taste_profile,
    save_taste_profile,
    get_movie_by_id,
)


class FilmClub:
    """
    Personal Film Club — CineSoul's weekly movie pick system.

    Features:
    - Weekly AI-curated pick based on user taste profile
    - Tracks watched status, ratings, and reviews
    - Evolves taste profile based on user feedback
    """

    def __init__(self, user_id: int):
        self.user_id = user_id
        self.db_path = DB_PATH

    # ──────────────────────────────────────────
    # Weekly Pick Generation
    # ──────────────────────────────────────────
    def get_current_week_start(self) -> str:
        """Get the Monday of the current week as a date string."""
        today = datetime.now()
        monday = today - timedelta(days=today.weekday())
        return monday.strftime("%Y-%m-%d")

    def has_weekly_pick(self) -> bool:
        """Check if a pick already exists for this week."""
        week_start = self.get_current_week_start()
        conn = sqlite3.connect(str(self.db_path))
        c = conn.cursor()
        c.execute(
            "SELECT id FROM weekly_picks WHERE user_id = ? AND week_start = ?",
            (self.user_id, week_start),
        )
        result = c.fetchone()
        conn.close()
        return result is not None

    def generate_weekly_pick(self, recommender=None, agent=None) -> dict:
        """
        Generate this week's movie pick for the user.

        Uses the recommender engine to find the best match,
        and the agent to generate an emotional reason.
        """
        week_start = self.get_current_week_start()

        # Check if already picked
        existing = self.get_weekly_pick()
        if existing:
            return existing

        # Get user taste and movies
        taste = get_taste_profile(self.user_id)
        movies_df = get_movies_dataframe()

        # Get previously picked movie IDs to avoid repeats
        previous_picks = self._get_previous_pick_ids()

        # Filter candidates
        candidates = movies_df[~movies_df["id"].isin(previous_picks)]
        if candidates.empty:
            candidates = movies_df  # Reset if all movies have been picked

        # Score candidates based on taste profile
        scored = []
        fav_genres = taste.get("favorite_genres", {})

        for _, movie in candidates.iterrows():
            score = 0.0
            movie_genres = [g.strip() for g in str(movie.get("genres", "")).split(",")]

            for genre in movie_genres:
                if genre in fav_genres:
                    score += fav_genres[genre]

            # Rating quality bonus
            score += (movie.get("rating", 5.0) / 10.0) * 0.3

            # Small random factor to keep picks surprising
            score += random.uniform(0, 0.15)

            scored.append((movie.to_dict(), score))

        # Sort by score and pick the best one
        scored.sort(key=lambda x: x[1], reverse=True)
        chosen_movie = scored[0][0] if scored else candidates.iloc[0].to_dict()

        # Generate reason
        if agent:
            reason = agent.get_weekly_pick_reason(chosen_movie, taste)
        else:
            reason = self._default_reason(chosen_movie, taste)

        # Save to database
        conn = sqlite3.connect(str(self.db_path))
        c = conn.cursor()
        c.execute(
            """INSERT INTO weekly_picks (user_id, movie_id, reason, week_start)
               VALUES (?, ?, ?, ?)""",
            (self.user_id, chosen_movie["id"], reason, week_start),
        )
        conn.commit()
        conn.close()

        return {
            "movie": chosen_movie,
            "reason": reason,
            "week_start": week_start,
            "watched": False,
            "rating": None,
            "review": None,
        }

    def get_weekly_pick(self) -> dict:
        """Retrieve this week's pick from the database."""
        week_start = self.get_current_week_start()
        conn = sqlite3.connect(str(self.db_path))
        c = conn.cursor()
        c.execute(
            """SELECT movie_id, reason, watched, rating, review
               FROM weekly_picks
               WHERE user_id = ? AND week_start = ?""",
            (self.user_id, week_start),
        )
        row = c.fetchone()
        conn.close()

        if not row:
            return None

        movie = get_movie_by_id(row[0])
        if movie is None:
            movie = {"id": row[0], "title": "Unknown", "genres": "", "rating": 0}

        return {
            "movie": movie,
            "reason": row[1],
            "week_start": week_start,
            "watched": bool(row[2]),
            "rating": row[3],
            "review": row[4],
        }

    # ──────────────────────────────────────────
    # Mark Watched + Review
    # ──────────────────────────────────────────
    def mark_watched(self, rating: float = None, review: str = None):
        """Mark the current weekly pick as watched and save rating/review."""
        week_start = self.get_current_week_start()
        conn = sqlite3.connect(str(self.db_path))
        c = conn.cursor()
        c.execute(
            """UPDATE weekly_picks
               SET watched = 1, rating = ?, review = ?
               WHERE user_id = ? AND week_start = ?""",
            (rating, review, self.user_id, week_start),
        )
        conn.commit()
        conn.close()

        # Evolve taste profile based on the review
        if rating:
            self._evolve_taste(rating, review)

    def _evolve_taste(self, rating: float, review: str = None):
        """
        Evolve the user's taste profile based on their rating and review.

        If they rated highly → boost genres/keywords of that movie.
        If they rated poorly → slightly decrease affinity for those genres.
        """
        pick = self.get_weekly_pick()
        if not pick:
            return

        movie = pick["movie"]
        taste = get_taste_profile(self.user_id)
        fav_genres = taste.get("favorite_genres", {})

        movie_genres = [g.strip() for g in str(movie.get("genres", "")).split(",")]

        # Adjust genre affinities
        adjustment = (rating - 5.0) / 50.0  # Small adjustments: ±0.1 max
        for genre in movie_genres:
            if genre:
                current = fav_genres.get(genre, 0.5)
                fav_genres[genre] = max(0.0, min(1.0, current + adjustment))

        taste["favorite_genres"] = fav_genres
        taste["total_watched"] = taste.get("total_watched", 0) + 1

        # Update average rating
        prev_avg = taste.get("avg_rating", 7.0)
        total = taste.get("total_watched", 1)
        taste["avg_rating"] = round(((prev_avg * (total - 1)) + rating) / total, 1)

        save_taste_profile(self.user_id, taste)

    # ──────────────────────────────────────────
    # History & Helpers
    # ──────────────────────────────────────────
    def get_pick_history(self) -> list:
        """Get all past weekly picks for this user."""
        conn = sqlite3.connect(str(self.db_path))
        c = conn.cursor()
        c.execute(
            """SELECT movie_id, reason, week_start, watched, rating, review
               FROM weekly_picks
               WHERE user_id = ?
               ORDER BY week_start DESC""",
            (self.user_id,),
        )
        rows = c.fetchall()
        conn.close()

        picks = []
        for row in rows:
            movie = get_movie_by_id(row[0])
            if movie is None:
                movie = {"id": row[0], "title": "Unknown", "genres": "", "rating": 0}
            picks.append({
                "movie": movie,
                "reason": row[1],
                "week_start": row[2],
                "watched": bool(row[3]),
                "rating": row[4],
                "review": row[5],
            })
        return picks

    def _get_previous_pick_ids(self) -> list:
        """Get IDs of all previously picked movies."""
        conn = sqlite3.connect(str(self.db_path))
        c = conn.cursor()
        c.execute(
            "SELECT movie_id FROM weekly_picks WHERE user_id = ?",
            (self.user_id,),
        )
        ids = [row[0] for row in c.fetchall()]
        conn.close()
        return ids

    def _default_reason(self, movie: dict, taste: dict) -> str:
        """Generate a default emotional reason when no LLM agent is available."""
        title = movie.get("title") or "Not Available"
        genres = movie.get("genres") or "Not Available"
        director = movie.get("director") or "Not Available"
        overview = movie.get("overview") or "Not Available"

        fav_genres = taste.get("favorite_genres", {})
        top_genre = max(fav_genres, key=fav_genres.get) if fav_genres else "film"

        templates = [
            (
                f"✨ This week, I'm placing **{title}** in your hands.\n\n"
                f"Your soul craves {top_genre.lower()} stories that challenge and move you — "
                f"and this film delivers on both fronts. {overview[:120]}...\n\n"
                f"🎬 **{genres}** | 🎥 Directed by **{director}**\n\n"
                f"*Trust me on this one. Some films find you at exactly the right moment.*"
            ),
            (
                f"🎬 **{title}** is your film this week.\n\n"
                f"I see in your taste profile a deep appreciation for stories that linger — "
                f"films where the last frame stays with you for days. {director}'s work here "
                f"is a masterclass in exactly that.\n\n"
                f"**Genre:** {genres}\n\n"
                f"*Let it wash over you. Cinema is best when it catches you off guard.* ✨"
            ),
            (
                f"🌟 Your pick: **{title}**\n\n"
                f"Every week, I search through cinema's vast landscape to find the one film "
                f"that aligns with where you are right now. This week, that film is {title}.\n\n"
                f"{overview[:150]}...\n\n"
                f"🎥 **{director}** | 🎭 **{genres}**\n\n"
                f"*This is the one. I can feel it.* 🎬"
            ),
        ]

        return random.choice(templates)
