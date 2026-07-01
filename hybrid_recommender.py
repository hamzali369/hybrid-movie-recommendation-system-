"""
CineSoul — Hybrid Recommendation Engine
Combines Collaborative Filtering (SVD) and Content-Based Filtering (TF-IDF + Cosine)
to produce intelligent, explainable movie recommendations.
"""

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ──────────────────────────────────────────────
# Try to import Surprise for collaborative filtering.
# Falls back gracefully if not installed.
# ──────────────────────────────────────────────
try:
    from surprise import SVD, Dataset, Reader
    from surprise.model_selection import train_test_split
    SURPRISE_AVAILABLE = True
except ImportError:
    SURPRISE_AVAILABLE = False


class HybridRecommender:
    """
    Hybrid Movie Recommendation Engine.

    Scoring formula:
        final_score = α × CF_score + (1 − α) × Content_score
    Default α = 0.6 (60% collaborative, 40% content-based).

    Content features are built from: genres + overview + cast + director + keywords
    Collaborative filtering uses SVD on user-item ratings.
    """

    def __init__(self, movies_df: pd.DataFrame, alpha: float = 0.6):
        self.movies_df = movies_df.copy()
        self.alpha = alpha  # Weight for collaborative filtering

        # Content-Based components
        self.tfidf_matrix = None
        self.tfidf_vectorizer = None
        self.content_sim_matrix = None

        # Collaborative Filtering components
        self.svd_model = None
        self.cf_trained = False

        # Build content features on init
        self._build_content_features()

    # ──────────────────────────────────────────
    # Content-Based Filtering
    # ──────────────────────────────────────────
    def _build_content_features(self):
        """
        Build TF-IDF matrix from combined text features:
        genres + overview + cast + director + keywords.
        """
        self.movies_df["combined_features"] = (
            self.movies_df["genres"].fillna("") + " " +
            self.movies_df["overview"].fillna("") + " " +
            self.movies_df["cast"].fillna("") + " " +
            self.movies_df["director"].fillna("") + " " +
            self.movies_df["keywords"].fillna("")
        ).str.lower()

        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=5000,
            stop_words="english",
            ngram_range=(1, 2),
        )
        self.tfidf_matrix = self.tfidf_vectorizer.fit_transform(
            self.movies_df["combined_features"]
        )
        self.content_sim_matrix = cosine_similarity(self.tfidf_matrix)

    def get_content_recommendations(self, movie_id: int, n: int = 10) -> list:
        """Get top-N content-similar movies for a given movie_id."""
        idx_matches = self.movies_df.index[self.movies_df["id"] == movie_id]
        if len(idx_matches) == 0:
            return []

        idx = idx_matches[0]
        sim_scores = list(enumerate(self.content_sim_matrix[idx]))
        sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
        # Skip the movie itself (index 0)
        sim_scores = sim_scores[1:n + 1]

        results = []
        for i, score in sim_scores:
            movie = self.movies_df.iloc[i].to_dict()
            movie["content_score"] = round(float(score), 4)
            results.append(movie)
        return results

    def get_content_score(self, movie_id_a: int, movie_id_b: int) -> float:
        """Return content similarity between two movies."""
        idx_a = self.movies_df.index[self.movies_df["id"] == movie_id_a]
        idx_b = self.movies_df.index[self.movies_df["id"] == movie_id_b]
        if len(idx_a) == 0 or len(idx_b) == 0:
            return 0.0
        return float(self.content_sim_matrix[idx_a[0]][idx_b[0]])

    # ──────────────────────────────────────────
    # Collaborative Filtering (SVD via Surprise)
    # ──────────────────────────────────────────
    def train_collaborative(self, ratings_data: list = None):
        """
        Train SVD model on ratings data.

        ratings_data: list of dicts with keys: user_id, movie_id, rating
        If no data provided, generates synthetic ratings for demo.

        In production, load from your ratings database/CSV:
            ratings_df = pd.read_csv("data/ratings.csv")
        """
        if not SURPRISE_AVAILABLE:
            self.cf_trained = False
            return

        if ratings_data is None:
            # Generate synthetic ratings for demo
            ratings_data = self._generate_synthetic_ratings()

        if not ratings_data:
            self.cf_trained = False
            return

        ratings_df = pd.DataFrame(ratings_data)
        reader = Reader(rating_scale=(1, 10))
        data = Dataset.load_from_df(
            ratings_df[["user_id", "movie_id", "rating"]], reader
        )

        trainset = data.build_full_trainset()
        self.svd_model = SVD(n_factors=100, n_epochs=20, lr_all=0.005, reg_all=0.02)
        self.svd_model.fit(trainset)
        self.cf_trained = True

    def _generate_synthetic_ratings(self) -> list:
        """Generate synthetic user-movie ratings for demo purposes."""
        ratings = []
        movie_ids = self.movies_df["id"].tolist()
        np.random.seed(42)

        for user_id in range(1, 51):  # 50 synthetic users
            n_rated = np.random.randint(5, min(15, len(movie_ids) + 1))
            rated_movies = np.random.choice(movie_ids, size=n_rated, replace=False)
            for mid in rated_movies:
                base_rating = self.movies_df.loc[
                    self.movies_df["id"] == mid, "rating"
                ].values
                if len(base_rating) > 0:
                    r = base_rating[0] + np.random.normal(0, 1)
                    r = np.clip(r, 1, 10)
                else:
                    r = np.random.uniform(4, 9)
                ratings.append({
                    "user_id": user_id,
                    "movie_id": int(mid),
                    "rating": round(float(r), 1),
                })
        return ratings

    def predict_cf_score(self, user_id: int, movie_id: int) -> float:
        """Predict rating for a user-movie pair using trained SVD."""
        if not self.cf_trained or self.svd_model is None:
            return 0.0
        prediction = self.svd_model.predict(user_id, movie_id)
        return prediction.est / 10.0  # Normalize to 0-1

    # ──────────────────────────────────────────
    # Hybrid Scoring
    # ──────────────────────────────────────────
    def get_hybrid_recommendations(
        self,
        user_id: int,
        liked_movie_ids: list = None,
        n: int = 10,
        exclude_ids: list = None,
    ) -> list:
        """
        Generate hybrid recommendations combining CF and content-based scores.

        Parameters:
            user_id: Current user ID for CF predictions.
            liked_movie_ids: List of movie IDs the user has liked/watched.
            n: Number of recommendations to return.
            exclude_ids: Movie IDs to exclude from results.

        Returns:
            List of movie dicts with hybrid_score and explanation.
        """
        if exclude_ids is None:
            exclude_ids = liked_movie_ids or []
        if liked_movie_ids is None:
            liked_movie_ids = []

        candidates = self.movies_df[~self.movies_df["id"].isin(exclude_ids)]
        results = []

        for _, movie in candidates.iterrows():
            movie_id = movie["id"]

            # Content score: average similarity to liked movies
            if liked_movie_ids:
                content_scores = [
                    self.get_content_score(mid, movie_id)
                    for mid in liked_movie_ids
                ]
                content_score = np.mean(content_scores) if content_scores else 0.0
            else:
                # Fallback: use rating-based score
                content_score = movie.get("rating", 5.0) / 10.0

            # Collaborative filtering score
            cf_score = self.predict_cf_score(user_id, movie_id)

            # Hybrid blend
            if self.cf_trained and liked_movie_ids:
                hybrid = self.alpha * cf_score + (1 - self.alpha) * content_score
            elif liked_movie_ids:
                hybrid = content_score
            else:
                hybrid = movie.get("rating", 5.0) / 10.0

            movie_dict = movie.to_dict()
            movie_dict["hybrid_score"] = round(float(hybrid), 4)
            movie_dict["content_score"] = round(float(content_score), 4)
            movie_dict["cf_score"] = round(float(cf_score), 4)
            movie_dict["explanation"] = self._generate_explanation(
                movie_dict, liked_movie_ids, content_score, cf_score
            )
            results.append(movie_dict)

        results.sort(key=lambda x: x["hybrid_score"], reverse=True)
        return results[:n]

    def _generate_explanation(
        self, movie: dict, liked_ids: list, content_score: float, cf_score: float
    ) -> str:
        """Generate a human-readable explanation for why this movie was recommended."""
        title = movie.get("title") or "Not Available"
        genres = movie.get("genres") or "Not Available"
        director = movie.get("director") or "Not Available"

        reasons = []
        if content_score > 0.3:
            reasons.append(f"shares deep thematic DNA with movies you love")
        if cf_score > 0.7:
            reasons.append(f"highly rated by viewers with similar taste")
        if director and any(
            director in str(self.movies_df.loc[self.movies_df["id"] == mid, "director"].values)
            for mid in liked_ids[:5]
        ):
            reasons.append(f"directed by {director}, whose work resonates with you")
        if not reasons:
            reasons.append(f"a critically acclaimed {genres.split(',')[0].strip()} film worth discovering")

        return f'"{title}" — {"; ".join(reasons)}.'

    # ──────────────────────────────────────────
    # Mood-Based Recommendations
    # ──────────────────────────────────────────
    def get_mood_recommendations(
        self, mood_genres: list, mood_keywords: list, n: int = 8
    ) -> list:
        """
        Recommend movies matching a specific mood.

        Uses keyword and genre matching to score relevance.
        """
        results = []
        for _, movie in self.movies_df.iterrows():
            score = 0.0
            movie_genres = str(movie.get("genres", "")).lower()
            movie_keywords = str(movie.get("keywords", "")).lower()
            movie_overview = str(movie.get("overview", "")).lower()
            combined = movie_genres + " " + movie_keywords + " " + movie_overview

            for g in mood_genres:
                if g.lower() in movie_genres:
                    score += 0.3

            for kw in mood_keywords:
                if kw.lower() in combined:
                    score += 0.2

            # Boost by movie rating
            score += (movie.get("rating", 5.0) / 10.0) * 0.2

            if score > 0.1:
                movie_dict = movie.to_dict()
                movie_dict["mood_score"] = round(score, 4)
                results.append(movie_dict)

        results.sort(key=lambda x: x["mood_score"], reverse=True)
        return results[:n]

    # ──────────────────────────────────────────
    # Anti-Recommendations
    # ──────────────────────────────────────────
    def get_anti_recommendations(self, user_id: int, liked_movie_ids: list, n: int = 5) -> list:
        """
        Movies the user should AVOID — lowest hybrid scores with reasons.
        """
        if not liked_movie_ids:
            liked_movie_ids = []

        candidates = self.movies_df[~self.movies_df["id"].isin(liked_movie_ids)]
        results = []

        for _, movie in candidates.iterrows():
            movie_id = movie["id"]
            if liked_movie_ids:
                content_scores = [self.get_content_score(mid, movie_id) for mid in liked_movie_ids]
                content_score = np.mean(content_scores)
            else:
                content_score = 0.5

            movie_dict = movie.to_dict()
            movie_dict["anti_score"] = round(1.0 - float(content_score), 4)
            movie_dict["anti_reason"] = self._anti_explanation(movie_dict, content_score)
            results.append(movie_dict)

        results.sort(key=lambda x: x["anti_score"], reverse=True)
        return results[:n]

    def _anti_explanation(self, movie: dict, content_score: float) -> str:
        genres = movie.get("genres") or "Not Available"
        title = movie.get("title") or "Not Available"
        if content_score < 0.1:
            return f'"{title}" sits in a completely different universe from your taste profile — the {genres.split(",")[0].strip()} elements rarely align with what you enjoy.'
        elif content_score < 0.25:
            return f'"{title}" has some overlapping themes, but the core tone and pacing likely won\'t match your preferences.'
        return f'"{title}" might seem appealing on the surface, but based on your deeper patterns, it\'s likely to disappoint.'

    # ──────────────────────────────────────────
    # Group Watch
    # ──────────────────────────────────────────
    def get_group_recommendations(
        self, member_profiles: list, n: int = 8
    ) -> list:
        """
        Find movies that satisfy multiple taste profiles.

        member_profiles: list of dicts, each with 'favorite_genres' dict.
        Uses genre overlap scoring to find common ground.
        """
        if not member_profiles:
            return self.movies_df.nlargest(n, "rating").to_dict("records")

        results = []
        for _, movie in self.movies_df.iterrows():
            movie_genres = set(
                g.strip().lower() for g in str(movie.get("genres", "")).split(",")
            )
            total_score = 0.0

            for profile in member_profiles:
                fav_genres = profile.get("favorite_genres", {})
                member_score = 0.0
                for genre, affinity in fav_genres.items():
                    if genre.lower() in movie_genres:
                        member_score += affinity
                total_score += member_score

            # Average across members + rating boost
            avg_score = total_score / len(member_profiles)
            avg_score += (movie.get("rating", 5.0) / 10.0) * 0.3

            movie_dict = movie.to_dict()
            movie_dict["group_score"] = round(float(avg_score), 4)
            results.append(movie_dict)

        results.sort(key=lambda x: x["group_score"], reverse=True)
        return results[:n]

    # ──────────────────────────────────────────
    # What-If / Counterfactual
    # ──────────────────────────────────────────
    def get_whatif_recommendations(self, scenario: str, n: int = 8) -> list:
        """
        Counterfactual / What-If recommendations.
        Maps scenario descriptions to genre/keyword adjustments.

        Example: "What if I liked horror?" → boost Horror genre.
        """
        scenario_lower = scenario.lower()

        # Map common what-if scenarios to genre boosts
        genre_boosts = {}
        keyword_boosts = []

        genre_map = {
            "horror": "Horror", "scary": "Horror",
            "comedy": "Comedy", "funny": "Comedy",
            "romance": "Romance", "love": "Romance",
            "action": "Action", "adventure": "Adventure",
            "sci-fi": "Sci-Fi", "science fiction": "Sci-Fi",
            "anime": "Animation", "animated": "Animation",
            "thriller": "Thriller", "suspense": "Thriller",
            "drama": "Drama", "emotional": "Drama",
            "crime": "Crime", "mystery": "Mystery",
        }

        for keyword, genre in genre_map.items():
            if keyword in scenario_lower:
                genre_boosts[genre] = 1.0

        # Score movies
        results = []
        for _, movie in self.movies_df.iterrows():
            movie_genres = str(movie.get("genres", "")).lower()
            score = 0.0

            for genre, boost in genre_boosts.items():
                if genre.lower() in movie_genres:
                    score += boost * 0.5

            score += (movie.get("rating", 5.0) / 10.0) * 0.3
            movie_dict = movie.to_dict()
            movie_dict["whatif_score"] = round(float(score), 4)
            results.append(movie_dict)

        results.sort(key=lambda x: x["whatif_score"], reverse=True)
        return results[:n]
