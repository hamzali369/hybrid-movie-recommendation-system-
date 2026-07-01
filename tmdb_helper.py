"""
CineSoul — TMDB Helper Module
Handles fetching cast photos, backdrops, trailers, and watch providers from TMDB API.
Also provides sample cast data for offline/demo mode.
"""

import requests
import streamlit as st

# ══════════════════════════════════════════════
# TMDB Configuration
# ══════════════════════════════════════════════
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w200"
TMDB_BACKDROP_BASE = "https://image.tmdb.org/t/p/w1280"
TMDB_API_BASE = "https://api.themoviedb.org/3"


def get_api_key():
    """Get TMDB API key from session state or use default."""
    key = st.session_state.get("tmdb_api_key", "")
    if not key:
        return "3fca7e4cef11bb268d9bc32421b547cc"
    return key


# ══════════════════════════════════════════════
# Cast Photo Fetching
# ══════════════════════════════════════════════
def fetch_cast_from_tmdb(movie_id: int, limit: int = 10) -> list:
    """
    Fetch top cast members with photos from TMDB for a given movie ID.
    Returns list of dicts: {name, character, photo_url}
    """
    api_key = get_api_key()
    if not api_key:
        return []

    try:
        url = f"{TMDB_API_BASE}/movie/{movie_id}/credits?api_key={api_key}"
        resp = requests.get(url, timeout=5)
        if resp.status_code != 200:
            return []

        cast_data = resp.json().get("cast", [])[:limit]
        results = []
        for member in cast_data:
            photo = ""
            if member.get("profile_path"):
                photo = f"{TMDB_IMAGE_BASE}{member['profile_path']}"
            results.append({
                "name": member.get("name", "Unknown"),
                "character": member.get("character", ""),
                "photo_url": photo,
            })
        return results
    except Exception:
        return []


def fetch_backdrop_from_tmdb(movie_id: int) -> str:
    """Fetch backdrop image URL from TMDB."""
    api_key = get_api_key()
    if not api_key:
        return ""

    try:
        url = f"{TMDB_API_BASE}/movie/{movie_id}?api_key={api_key}"
        resp = requests.get(url, timeout=5)
        if resp.status_code != 200:
            return ""
        data = resp.json()
        backdrop = data.get("backdrop_path")
        if backdrop:
            return f"{TMDB_BACKDROP_BASE}{backdrop}"
        return ""
    except Exception:
        return ""


def fetch_trailer_from_tmdb(movie_id: int) -> str:
    """Fetch YouTube trailer key from TMDB."""
    api_key = get_api_key()
    if not api_key:
        return ""

    try:
        url = f"{TMDB_API_BASE}/movie/{movie_id}/videos?api_key={api_key}"
        resp = requests.get(url, timeout=5)
        if resp.status_code != 200:
            return ""
        videos = resp.json().get("results", [])
        for v in videos:
            if v.get("type") == "Trailer" and v.get("site") == "YouTube":
                return v["key"]
        # Fallback to any YouTube video
        for v in videos:
            if v.get("site") == "YouTube":
                return v["key"]
        return ""
    except Exception:
        return ""


def fetch_watch_providers(movie_id: int, region: str = "US") -> dict:
    """Fetch watch providers (streaming platforms) from TMDB."""
    api_key = get_api_key()
    if not api_key:
        return {}

    try:
        url = f"{TMDB_API_BASE}/movie/{movie_id}/watch/providers?api_key={api_key}"
        resp = requests.get(url, timeout=5)
        if resp.status_code != 200:
            return {}
        results = resp.json().get("results", {}).get(region, {})
        return results
    except Exception:
        return {}


def fetch_movie_extra_details(movie_id: int) -> dict:
    """Fetch extra movie details: tagline, runtime, budget, revenue."""
    api_key = get_api_key()
    if not api_key:
        return {}

    try:
        url = f"{TMDB_API_BASE}/movie/{movie_id}?api_key={api_key}"
        resp = requests.get(url, timeout=5)
        if resp.status_code != 200:
            return {}
        data = resp.json()
        return {
            "tagline": data.get("tagline", ""),
            "runtime": data.get("runtime", 0),
            "budget": data.get("budget", 0),
            "revenue": data.get("revenue", 0),
            "tmdb_id": data.get("id", movie_id),
            "backdrop_path": data.get("backdrop_path", ""),
            "vote_count": data.get("vote_count", 0),
            "original_language": data.get("original_language", "en"),
        }
    except Exception:
        return {}


# ══════════════════════════════════════════════
# Sample Cast Data (offline/demo mode)
# ══════════════════════════════════════════════
SAMPLE_CAST = {
    1: [  # Inception
        {"name": "Leonardo DiCaprio", "character": "Dom Cobb", "photo_url": "https://image.tmdb.org/t/p/w200/wo2hJpn04vbtmh0B9utCFGqo1kD.jpg"},
        {"name": "Joseph Gordon-Levitt", "character": "Arthur", "photo_url": "https://image.tmdb.org/t/p/w200/zvTvaBMrapwAFmAhbsHPMzr8120.jpg"},
        {"name": "Elliot Page", "character": "Ariadne", "photo_url": "https://image.tmdb.org/t/p/w200/rMqODsHVfJjnKoNPoaLu09hoTq5.jpg"},
        {"name": "Tom Hardy", "character": "Eames", "photo_url": "https://image.tmdb.org/t/p/w200/d81K0RH8UX7tZj49tZaQhZ9ewH.jpg"},
        {"name": "Ken Watanabe", "character": "Saito", "photo_url": "https://image.tmdb.org/t/p/w200/psAXOYp9SBOXvg0iNGMrk1gxQMY.jpg"},
        {"name": "Cillian Murphy", "character": "Robert Fischer", "photo_url": "https://image.tmdb.org/t/p/w200/dm6V24NjjvjMiCtbMkc8Y2hIgPf.jpg"},
        {"name": "Marion Cotillard", "character": "Mal Cobb", "photo_url": "https://image.tmdb.org/t/p/w200/fQq1Gkf1AOczVn3GKkiqbliNJig.jpg"},
        {"name": "Michael Caine", "character": "Prof. Stephen Miles", "photo_url": "https://image.tmdb.org/t/p/w200/bGZn5RBzLEBeKOxjE4TkIHiPho.jpg"},
    ],
    2: [  # The Shawshank Redemption
        {"name": "Tim Robbins", "character": "Andy Dufresne", "photo_url": "https://image.tmdb.org/t/p/w200/djLVFETFTvPyVUdrd7aLVykobof.jpg"},
        {"name": "Morgan Freeman", "character": "Ellis 'Red' Redding", "photo_url": "https://image.tmdb.org/t/p/w200/oIciQWr8VwKoR8TmAw1owaiZFyb.jpg"},
        {"name": "Bob Gunton", "character": "Warden Norton", "photo_url": "https://image.tmdb.org/t/p/w200/ulMpafBKqKFBwQEod7O9BXqwkz.jpg"},
        {"name": "William Sadler", "character": "Heywood", "photo_url": "https://image.tmdb.org/t/p/w200/rWeb2kjYCECaxHaacv7H8t9Gisd.jpg"},
        {"name": "Clancy Brown", "character": "Captain Hadley", "photo_url": "https://image.tmdb.org/t/p/w200/xMxalcIVHGgBwYVhGnBgJdkSrmv.jpg"},
        {"name": "Gil Bellows", "character": "Tommy Williams", "photo_url": "https://image.tmdb.org/t/p/w200/fhco2b7uc2mFTkewYlHRuJ1fD4h.jpg"},
    ],
    3: [  # Interstellar
        {"name": "Matthew McConaughey", "character": "Joseph Cooper", "photo_url": "https://image.tmdb.org/t/p/w200/wJiGedOCZhwMx9DezY8uwbNxmAY.jpg"},
        {"name": "Anne Hathaway", "character": "Dr. Amelia Brand", "photo_url": "https://image.tmdb.org/t/p/w200/s6tflSD00ypqjZCcH3mGJvoeJB3.jpg"},
        {"name": "Jessica Chastain", "character": "Murph (adult)", "photo_url": "https://image.tmdb.org/t/p/w200/lovGpoIfMQkFCPAhISOKR1BDPrK.jpg"},
        {"name": "Michael Caine", "character": "Prof. Brand", "photo_url": "https://image.tmdb.org/t/p/w200/bGZn5RBzLEBeKOxjE4TkIHiPho.jpg"},
        {"name": "Matt Damon", "character": "Dr. Mann", "photo_url": "https://image.tmdb.org/t/p/w200/elSlNgV8xVMQOwwEMwGb9v6LNbd.jpg"},
        {"name": "Casey Affleck", "character": "Tom Cooper", "photo_url": "https://image.tmdb.org/t/p/w200/hfMRLjgJzVxqJSfimSiZZWCj0WE.jpg"},
        {"name": "Mackenzie Foy", "character": "Murph (young)", "photo_url": "https://image.tmdb.org/t/p/w200/5wbMq8s2wflAWCboAy4Cch3bpRA.jpg"},
        {"name": "Timothée Chalamet", "character": "Tom (age 15)", "photo_url": "https://image.tmdb.org/t/p/w200/BE2sdjpgsa2rNTFa66f7upkaOP.jpg"},
    ],
    4: [  # Pulp Fiction
        {"name": "John Travolta", "character": "Vincent Vega", "photo_url": "https://image.tmdb.org/t/p/w200/ns8uZHEHzV14ifFSt2mp860hDXe.jpg"},
        {"name": "Uma Thurman", "character": "Mia Wallace", "photo_url": "https://image.tmdb.org/t/p/w200/u0h3FO0x5MDXP0UqAlXfflLeaLt.jpg"},
        {"name": "Samuel L. Jackson", "character": "Jules Winnfield", "photo_url": "https://image.tmdb.org/t/p/w200/nCJJ3NVksYNxIzEHcyC1XziwPgA.jpg"},
        {"name": "Bruce Willis", "character": "Butch Coolidge", "photo_url": "https://image.tmdb.org/t/p/w200/A1XBu3CQfPuqiGztkMYPSYFrKWK.jpg"},
        {"name": "Harvey Keitel", "character": "The Wolf", "photo_url": "https://image.tmdb.org/t/p/w200/vcLSTkiAmMYS0pJbNplEaH4OBmq.jpg"},
        {"name": "Tim Roth", "character": "Pumpkin", "photo_url": "https://image.tmdb.org/t/p/w200/dJAjrdnMnTos8gGSKQYNSjPNMt6.jpg"},
    ],
    5: [  # The Dark Knight
        {"name": "Christian Bale", "character": "Bruce Wayne / Batman", "photo_url": "https://image.tmdb.org/t/p/w200/qCpZn2e3dimwbryLnqxZuI88PTi.jpg"},
        {"name": "Heath Ledger", "character": "The Joker", "photo_url": "https://image.tmdb.org/t/p/w200/5Y9HnYYa2JRv7N6FeeRIKJiTHBJ.jpg"},
        {"name": "Aaron Eckhart", "character": "Harvey Dent", "photo_url": "https://image.tmdb.org/t/p/w200/m4DiWyFMBb7CSLTMQNF0M8S0smo.jpg"},
        {"name": "Michael Caine", "character": "Alfred", "photo_url": "https://image.tmdb.org/t/p/w200/bGZn5RBzLEBeKOxjE4TkIHiPho.jpg"},
        {"name": "Gary Oldman", "character": "Commissioner Gordon", "photo_url": "https://image.tmdb.org/t/p/w200/2v9FVVBUrrkW2m3QOcYkuhq9A6o.jpg"},
        {"name": "Morgan Freeman", "character": "Lucius Fox", "photo_url": "https://image.tmdb.org/t/p/w200/oIciQWr8VwKoR8TmAw1owaiZFyb.jpg"},
    ],
    7: [  # Parasite
        {"name": "Song Kang-ho", "character": "Kim Ki-taek", "photo_url": "https://image.tmdb.org/t/p/w200/dNVMNZHMFRFleAKOIiv2KUQH1wh.jpg"},
        {"name": "Lee Sun-kyun", "character": "Park Dong-ik", "photo_url": "https://image.tmdb.org/t/p/w200/rvhm7TLOAcUthpExOdKnqMST9g.jpg"},
        {"name": "Cho Yeo-jeong", "character": "Choi Yeon-gyo", "photo_url": "https://image.tmdb.org/t/p/w200/z0ySdxPIxYkiPVDQbvmNMOi2Yjm.jpg"},
        {"name": "Choi Woo-shik", "character": "Kim Ki-woo", "photo_url": "https://image.tmdb.org/t/p/w200/fPlOECIdYQ1bsOnYvpIlRnVUVBq.jpg"},
        {"name": "Park So-dam", "character": "Kim Ki-jung", "photo_url": "https://image.tmdb.org/t/p/w200/iDPsHzubXDv3daBxxPMfjqMaJCi.jpg"},
        {"name": "Jang Hye-jin", "character": "Chung-sook", "photo_url": "https://image.tmdb.org/t/p/w200/x3PI4zILG5sBakAfmocElRkH1jN.jpg"},
    ],
    14: [  # The Godfather
        {"name": "Marlon Brando", "character": "Don Vito Corleone", "photo_url": "https://image.tmdb.org/t/p/w200/fuTEPMsBtV1zE98ujPONbKiYDc2.jpg"},
        {"name": "Al Pacino", "character": "Michael Corleone", "photo_url": "https://image.tmdb.org/t/p/w200/2dGBb1fOcNdZXzGGQ0EIiTpiB3h.jpg"},
        {"name": "James Caan", "character": "Sonny Corleone", "photo_url": "https://image.tmdb.org/t/p/w200/v2LGPQF3MjTZOmByPBanq1Bfyv9.jpg"},
        {"name": "Robert Duvall", "character": "Tom Hagen", "photo_url": "https://image.tmdb.org/t/p/w200/ybMrJihFDFj8BJiljmhMiMjMKVJ.jpg"},
        {"name": "Diane Keaton", "character": "Kay Adams", "photo_url": "https://image.tmdb.org/t/p/w200/aKuipVqiNFMoNJkvnqrLzKqZVwP.jpg"},
        {"name": "Talia Shire", "character": "Connie Corleone", "photo_url": "https://image.tmdb.org/t/p/w200/wHa4GBqXFv5moz05bJMvCHlVZ6I.jpg"},
    ],
}

# ══════════════════════════════════════════════
# Sample Trailers (YouTube keys for offline mode)
# ══════════════════════════════════════════════
SAMPLE_TRAILERS = {
    1: "YoHD9XEInc0",    # Inception
    2: "PLl99DlL6b4",    # Shawshank Redemption
    3: "zSWdZVtXT7E",    # Interstellar
    4: "s7EdQ4FqbhY",    # Pulp Fiction
    5: "EXeTwQWrcwY",    # The Dark Knight
    6: "ByXuk9QqQkk",    # Spirited Away
    7: "SEUXfv87Wpk",    # Parasite
    8: "07-QBnEkgXU",    # Eternal Sunshine
    9: "7d_jQycdQGo",    # Whiplash
    10: "1Fg5iWmQjwk",   # Grand Budapest Hotel
    11: "BdJKm16Co6M",   # Fight Club
    12: "0pdqf4P9MB8",   # La La Land
    13: "gCcx85e3E0c",   # Blade Runner 2049
    14: "sY1S34973zA",    # The Godfather
    15: "ne6p6MfLBxc",    # Her
    16: "tFMo3UJ4B4g",    # Arrival
    17: "9NJj12tiBzc",    # Moonlight
    18: "hEJnMQG9ev8",    # Mad Max Fury Road
    19: "wxN1T1qdqFk",    # Everything Everywhere All At Once
    20: "W6GDil0rGls",    # Silence of the Lambs
}

# ══════════════════════════════════════════════
# Sample Taglines
# ══════════════════════════════════════════════
SAMPLE_TAGLINES = {
    1: "Your mind is the scene of the crime.",
    2: "Fear can hold you prisoner. Hope can set you free.",
    3: "Mankind was born on Earth. It was never meant to die here.",
    4: "Just because you are a character doesn't mean you have character.",
    5: "Why so serious?",
    6: "A young girl wanders into a world of gods, spirits, and monsters.",
    7: "Act like you own the place.",
    8: "How happy is the blameless vestal's lot!",
    9: "The road to greatness can destroy you.",
    10: "A murder case at a legendary hotel.",
    11: "Mischief. Mayhem. Soap.",
    12: "Here's to the fools who dream.",
    13: "The key to the future is finally unearthed.",
    14: "An offer you can't refuse.",
    15: "A love story for the modern age.",
    16: "Why are they here?",
    17: "This is the story of a lifetime.",
    18: "What a lovely day!",
    19: "The universe is so much bigger than you realize.",
    20: "To enter the mind of a killer she must challenge the mind of a madman.",
}

# ══════════════════════════════════════════════
# Sample Runtimes
# ══════════════════════════════════════════════
SAMPLE_RUNTIMES = {
    1: 148, 2: 142, 3: 169, 4: 154, 5: 152,
    6: 125, 7: 132, 8: 108, 9: 107, 10: 99,
    11: 139, 12: 128, 13: 164, 14: 175, 15: 126,
    16: 116, 17: 111, 18: 120, 19: 139, 20: 118,
}

# ══════════════════════════════════════════════
# Detailed Movie Notes (emotional, engaging descriptions)
# ══════════════════════════════════════════════
MOVIE_NOTES = {
    1: (
        "Inception isn't just a heist movie set inside dreams — it's a profound meditation on "
        "guilt, grief, and the stories we tell ourselves to keep going. Christopher Nolan built "
        "a labyrinth not just for his characters, but for the audience. Each layer of the dream "
        "peels back another layer of Cobb's fractured psyche, revealing a man so consumed by "
        "regret that he's built an entire world to avoid facing it.\n\n"
        "The genius of Inception lies in its emotional architecture. Behind the gravity-defying "
        "action sequences and Hans Zimmer's earth-shaking score, there's a love story — a deeply "
        "tragic one about a man who can't let go. The spinning top at the end isn't really about "
        "whether Cobb is dreaming; it's about whether he's finally chosen to stop caring. "
        "And that might be the most human thing any sci-fi film has ever done."
    ),
    2: (
        "The Shawshank Redemption is cinema's greatest testament to the indomitable human spirit. "
        "Frank Darabont adapted Stephen King's novella into something that transcends its prison "
        "setting — it's really about the walls we build inside ourselves and the courage it takes "
        "to break free.\n\n"
        "Tim Robbins plays Andy Dufresne with a quiet dignity that speaks louder than any monologue. "
        "Morgan Freeman's Red narrates with such weary wisdom that every word feels lived-in. "
        "The film moves at the pace of institutional time — slow, grinding, seemingly endless — "
        "which makes the payoff one of the most cathartic experiences in cinema history. "
        "When Andy stands in that rain, arms outstretched, we don't just feel his freedom. "
        "We feel our own."
    ),
    3: (
        "Interstellar is Christopher Nolan's most ambitious and emotionally devastating work. "
        "It's a film that uses real astrophysics as the canvas for a story about the most powerful "
        "force in the universe — not gravity, but love.\n\n"
        "The docking sequence set to Hans Zimmer's thundering organ is pure cinema at its most "
        "visceral. But it's the quiet moments that destroy you: Cooper watching decades of messages "
        "from his aging children, the realization of time's cruelty on Miller's planet, and "
        "Murph's heartbreaking cry of 'Make him stay.' Nolan proved that you can explore black "
        "holes and tesseracts while telling a story that's fundamentally about a father trying "
        "to get home to his daughter."
    ),
    7: (
        "Parasite is Bong Joon-ho's masterwork — a genre-defying examination of class warfare "
        "told through the lens of a family comedy that gradually, imperceptibly, becomes a horror "
        "film. The brilliance lies in how Bong makes you root for both families, even as the "
        "mechanism of their destruction clicks into place.\n\n"
        "The Kim family's infiltration of the Park household is choreographed with the precision "
        "of a heist film. Every detail — the peach allergy, the folding of the pizza boxes, "
        "the 'smell' that crosses class lines — builds toward an explosion that feels both "
        "shocking and inevitable. The basement reveal is one of the most gut-punching moments "
        "in modern cinema, turning the entire film on its axis."
    ),
    14: (
        "The Godfather is more than a crime film — it's an American epic about the corruption "
        "of the soul. Francis Ford Coppola and Mario Puzo created a mythology so rich and "
        "compelling that it redefined how we think about power, family, and the dark side of "
        "the American Dream.\n\n"
        "Marlon Brando's Don Corleone speaks in whispers, yet his words carry the weight of "
        "mountains. Al Pacino's transformation from reluctant war hero to cold-eyed crime lord "
        "is one of the greatest character arcs in cinema. The baptism montage — intercutting "
        "sacred promises with brutal murders — remains the definitive sequence for the duality "
        "of man. Every frame of this film is a painting, every conversation a chess match."
    ),
}


def get_cast_for_movie(movie_id: int) -> list:
    """
    Get cast for a movie. Tries TMDB API first, falls back to sample data.
    """
    # Try TMDB API first
    tmdb_cast = fetch_cast_from_tmdb(movie_id)
    if tmdb_cast:
        return tmdb_cast

    # Fall back to sample cast data
    return SAMPLE_CAST.get(movie_id, [])


def get_trailer_for_movie(movie_id: int) -> str:
    """Get YouTube trailer key. Tries TMDB first, falls back to samples."""
    trailer = fetch_trailer_from_tmdb(movie_id)
    if trailer:
        return trailer
    return SAMPLE_TRAILERS.get(movie_id, "")


def get_movie_note(movie_id: int, overview: str = "") -> str:
    """Get detailed emotional note for movie. Falls back to overview."""
    note = MOVIE_NOTES.get(movie_id)
    if note:
        return note
    if overview:
        return overview
    return "A cinematic experience that transcends ordinary storytelling."


def get_movie_tagline(movie_id: int) -> str:
    """Get movie tagline from samples or TMDB."""
    extras = fetch_movie_extra_details(movie_id)
    if extras and extras.get("tagline"):
        return extras["tagline"]
    return SAMPLE_TAGLINES.get(movie_id, "")


def get_movie_runtime(movie_id: int) -> int:
    """Get movie runtime in minutes."""
    extras = fetch_movie_extra_details(movie_id)
    if extras and extras.get("runtime"):
        return extras["runtime"]
    return SAMPLE_RUNTIMES.get(movie_id, 0)
