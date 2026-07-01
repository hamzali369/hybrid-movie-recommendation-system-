"""
CineSoul — Main Streamlit Application
A Personal AI Movie Companion & Virtual Film Club.
"""

import streamlit as st
import pandas as pd
import numpy as np
import random

from utils import (
    render_html,
    init_database, init_session_state, load_css, get_or_create_user,
    get_movies_dataframe, render_movie_card, render_section_header,
    MOOD_PRESETS, get_taste_profile, save_taste_profile,
    compute_taste_from_history, add_to_watch_history, get_watch_history,
    save_chat_message, get_chat_history, search_movies, get_movie_by_id,
)
from movie_detail import render_movie_detail
from hybrid_recommender import HybridRecommender
from llm_agent import CineSoulAgent
from film_club import FilmClub

# ──────────────────────────────────────────────
# Page Config
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="CineSoul — Your AI Movie Companion",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────
# Init
# ──────────────────────────────────────────────
init_database()
init_session_state()
load_css()

# Setup user
if st.session_state.user_id is None:
    st.session_state.user_id = get_or_create_user(st.session_state.username)

# Load core systems (cached)
@st.cache_resource
def load_recommender():
    df = get_movies_dataframe()
    rec = HybridRecommender(df)
    rec.train_collaborative()
    return rec

@st.cache_resource
def load_agent():
    return CineSoulAgent()

recommender = load_recommender()
agent = load_agent()

# Navigation pages (shared for sidebar + top fallback)
nav_pages = [
    "🏠 Home", "💬 AI Chat", "🎬 This Week's Pick", "🔍 Discover",
    "🎭 My Taste Profile", "👥 Group Watch", "🚫 Anti-Recommendations"
]

# Top fallback navigation (visible in the main area). This ensures users
# can still navigate if their browser collapses/hides the sidebar.
current_idx = nav_pages.index(st.session_state.current_page) if st.session_state.current_page in nav_pages else 0
selected_top = st.selectbox(
    "Main Navigation",
    nav_pages,
    index=current_idx,
    key="top_nav_select",
    label_visibility="collapsed",
)
# Initialize a last-selected tracker so we only respond to user changes
if "top_nav_last" not in st.session_state:
    st.session_state.top_nav_last = selected_top

# Only update `current_page` when the user actually changed the selectbox.
# This prevents the fallback selectbox from clobbering pages like the Movie Detail view.
if selected_top != st.session_state.top_nav_last:
    st.session_state.top_nav_last = selected_top
    st.session_state.current_page = selected_top
    st.rerun()

# ──────────────────────────────────────────────
# Sidebar (Always Visible)
# ──────────────────────────────────────────────
with st.sidebar:
    render_html("""
    <div style="text-align:center; padding:1.5rem 0 1rem;">
        <div style="font-family:'Playfair Display',serif; font-size:1.8rem; font-weight:700;
             background:linear-gradient(135deg,#E50914,#D4A843);
             -webkit-background-clip:text; -webkit-text-fill-color:transparent;">
            🎬 CineSoul
        </div>
        <div style="color:#5A5A6E; font-size:0.75rem; letter-spacing:2px; text-transform:uppercase; margin-top:4px;">
            Your AI Movie Companion
        </div>
    </div>
    """)

    render_html("---")

    nav_pages = ["🏠 Home", "💬 AI Chat", "🎬 This Week's Pick", "🔍 Discover",
                 "🎭 My Taste Profile", "👥 Group Watch", "🚫 Anti-Recommendations"]
                 
    current_idx = nav_pages.index(st.session_state.current_page) if st.session_state.current_page in nav_pages else 0
                 
    page = st.radio(
        "Navigate",
        nav_pages,
        index=current_idx,
        label_visibility="collapsed",
    )
    
    if st.session_state.current_page in nav_pages or page != nav_pages[0] or st.session_state.current_page == "🏠 Home":
        st.session_state.current_page = page

    st.markdown("---")
    st.markdown(f"""
    <div style="text-align:center; padding:0.5rem;">
        <div style="color:#8B8B9E; font-size:0.78rem;">Signed in as</div>
        <div style="color:#D4A843; font-weight:600; font-size:0.9rem;">🎭 {st.session_state.username}</div>
    </div>
    """, unsafe_allow_html=True)

    llm_status = "🟢 Ollama Connected" if agent.is_llm_active else "🟡 Smart Fallback Mode"
    render_html(f'<div style="text-align:center;color:#5A5A6E;font-size:0.72rem;padding-top:0.5rem;">{llm_status}</div>')

    render_html("---")
    st.markdown("**⚙️ TMDB Integration**")
    st.markdown("<span style='color:#8B8B9E; font-size:0.8rem;'>Add TMDB API key for real-time movie data (like Letterboxd).</span>", unsafe_allow_html=True)
    api_key = st.text_input("TMDB API Key (v3)", type="password", value=st.session_state.get("tmdb_api_key", ""))
    if api_key != st.session_state.get("tmdb_api_key", ""):
        st.session_state.tmdb_api_key = api_key
        st.rerun()

    if api_key:
        if st.button("🔄 Fetch Popular Movies", use_container_width=True):
            with st.spinner("Fetching top movies from TMDB..."):
                from tmdb_api import fetch_popular_movies
                fetch_popular_movies(api_key, pages=5)
                st.cache_resource.clear()
            st.success("Successfully loaded new movies!")
            st.rerun()


# ══════════════════════════════════════════════
# PAGE: HOME
# ══════════════════════════════════════════════
def render_home():
    render_html("""
    <div class="hero-container">
        <div class="hero-title">CineSoul</div>
        <div class="hero-subtitle">
            Your personal AI movie companion that understands not just what you watch,
            but how cinema makes you <em>feel</em>. Discover films that speak to your soul.
        </div>
    </div>
    """)

    # Quick Stats
    taste = get_taste_profile(st.session_state.user_id)
    history = get_watch_history(st.session_state.user_id)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_html(f"""<div class="stat-card"><div class="stat-value">{len(history)}</div>
        <div class="stat-label">Films Watched</div></div>""")
    with c2:
        render_html(f"""<div class="stat-card"><div class="stat-value">{taste.get('avg_rating', '—')}</div>
        <div class="stat-label">Avg Rating</div></div>""")
    with c3:
        top_genre = max(taste.get('favorite_genres', {'Film': 1}), key=taste['favorite_genres'].get) if taste.get('favorite_genres') else "—"
        render_html(f"""<div class="stat-card"><div class="stat-value" style="font-size:1.4rem;">{top_genre}</div>
        <div class="stat-label">Top Genre</div></div>""")
    with c4:
        render_html(f"""<div class="stat-card"><div class="stat-value">20</div>
        <div class="stat-label">In Database</div></div>""")

    render_html("<br>")

    # Featured Recommendations
    render_section_header("✨ Curated For You", "Handpicked films based on your taste DNA")

    liked_ids = [h["movie_id"] for h in history[:5]] if history else [1, 3]  # defaults
    recs = recommender.get_hybrid_recommendations(
        user_id=st.session_state.user_id, liked_movie_ids=liked_ids, n=5
    )

    cols = st.columns(5)
    for i, movie in enumerate(recs):
        with cols[i]:
            render_movie_card(movie)

    render_html("<br>")

    # Mood Quick Access
    render_section_header("🌙 What's Your Mood?", "Tap a vibe, get instant recommendations")
    mood_cols = st.columns(4)
    moods = list(MOOD_PRESETS.keys())
    for i, mood in enumerate(moods[:8]):
        with mood_cols[i % 4]:
            if st.button(mood, key=f"home_mood_{i}", use_container_width=True):
                st.session_state.current_page = "🔍 Discover"
                st.session_state["selected_mood"] = mood
                st.rerun()

    render_html("<br>")

    # Top Rated
    render_section_header("🏆 Highest Rated", "The best of the best in our collection")
    df = get_movies_dataframe()
    top = df.nlargest(5, "rating")
    cols2 = st.columns(5)
    for i, (_, movie) in enumerate(top.iterrows()):
        with cols2[i]:
            render_movie_card(movie.to_dict())


# ══════════════════════════════════════════════
# PAGE: AI CHAT
# ══════════════════════════════════════════════
def render_chat():
    render_section_header("💬 Talk to CineSoul", "Your emotionally intelligent movie companion")

    render_html("""<div class="glass-card" style="margin-bottom:1.5rem;">
    <span style="color:#D4A843;">✨ Try asking:</span>
    <span style="color:#8B8B9E;"> "Find me something that feels like a rainy Sunday" · 
    "I just went through a breakup" · "Mind-bending films like Inception" · 
    "Something visually stunning"</span></div>""")

    # Load chat history
    if not st.session_state.chat_messages:
        db_history = get_chat_history(st.session_state.user_id, limit=30)
        if db_history:
            st.session_state.chat_messages = db_history
        else:
            welcome = {
                "role": "assistant",
                "content": (
                    "Hey there, cinephile! 🎬✨\n\n"
                    "I'm **CineSoul** — your personal AI movie companion. I don't just recommend films; "
                    "I find the stories that resonate with your soul.\n\n"
                    "Tell me — how are you feeling tonight? What kind of cinematic journey are you craving?"
                ),
            }
            st.session_state.chat_messages = [welcome]

    # Render messages
    for msg in st.session_state.chat_messages:
        role = msg["role"]
        with st.chat_message(role, avatar="🎬" if role == "assistant" else "🧑"):
            render_html(msg["content"])

    # Input
    if prompt := st.chat_input("Tell me what you're in the mood for..."):
        st.session_state.chat_messages.append({"role": "user", "content": prompt})
        save_chat_message(st.session_state.user_id, "user", prompt)

        with st.chat_message("user", avatar="🧑"):
            st.markdown(prompt)

        with st.chat_message("assistant", avatar="🎬"):
            with st.spinner("CineSoul is thinking... 🎬"):
                taste = get_taste_profile(st.session_state.user_id)
                context = f"Favorite genres: {taste.get('favorite_genres', {})}. Films watched: {taste.get('total_watched', 0)}."
                movies_brief = ", ".join(get_movies_dataframe()["title"].tolist()[:15])

                response = agent.chat(
                    user_message=prompt,
                    chat_history=st.session_state.chat_messages,
                    user_context=context,
                    movie_context=f"Available: {movies_brief}",
                )
            st.markdown(response)

        st.session_state.chat_messages.append({"role": "assistant", "content": response})
        save_chat_message(st.session_state.user_id, "assistant", response)


# ══════════════════════════════════════════════
# PAGE: THIS WEEK'S PICK
# ══════════════════════════════════════════════
def render_weekly_pick():
    render_section_header("🎬 This Week's Pick", "Your personal Film Club — one perfect film per week")

    club = FilmClub(st.session_state.user_id)
    pick = club.get_weekly_pick()

    if not pick:
        with st.spinner("CineSoul is choosing your perfect film... ✨"):
            pick = club.generate_weekly_pick(recommender=recommender, agent=agent)

    if pick:
        movie = pick["movie"]

        title = movie.get('title') or 'Not Available'
        year = movie.get('year') or 'Not Available'
        genres = movie.get('genres') or 'Not Available'
        rating = movie.get('rating') or 'Not Available'

        render_html(f"""
        <div class="weekly-pick animate-in">
            <div class="weekly-pick-label">🎬 Your Film of the Week</div>
            <div class="weekly-pick-title">{title}</div>
            <div style="color:#8B8B9E; font-size:0.95rem; margin-bottom:1rem;">
                {year} · {genres} · ⭐ {rating}
            </div>
        </div>
        """)

        col1, col2 = st.columns([1, 2])
        with col1:
            poster = movie.get("poster", "")
            if poster:
                render_html(f"""<div class="poster-wrapper">
                <img src="{poster}" style="width:100%;border-radius:12px;">
                </div>""")

        with col2:
            render_html(f"""
            <div style="margin-bottom: 1.5rem; padding: 1.2rem; background: linear-gradient(135deg, rgba(212,168,67,0.15), rgba(229,9,20,0.08)); border-left: 4px solid #D4A843; border-radius: 8px; box-shadow: 0 4px 15px rgba(0,0,0,0.2);">
                <div style="color:#D4A843; font-size:0.8rem; text-transform:uppercase; letter-spacing:2px; margin-bottom:0.8rem; font-weight:700;">
                    ✨ Why This Film Was Selected
                </div>
                <div style="line-height:1.8; color:#E8E6E3; font-size: 0.95rem; font-style: italic;">{pick.get('reason', '')}</div>
            </div>""")

            overview = movie.get('overview') or 'Not Available'
            render_html(f"""<div class="glass-card">
            <div style="font-size:0.88rem;color:#8B8B9E;line-height:1.6;">
                {overview}
            </div></div>""")

        render_html("<br>")

        # Watch & Review
        if not pick.get("watched"):
            render_html("### 📝 Watched it? Rate & Review")
            r_col1, r_col2 = st.columns([1, 2])
            with r_col1:
                rating = st.slider("Your Rating", 1.0, 10.0, 7.0, 0.5, key="weekly_rating")
            with r_col2:
                review = st.text_area("Your Review (optional)", placeholder="How did it make you feel?", key="weekly_review")
            if st.button("✅ Mark as Watched", key="mark_watched"):
                club.mark_watched(rating=rating, review=review)
                add_to_watch_history(st.session_state.user_id, movie["id"], rating, review)
                st.success("🎬 Marked as watched! Your taste profile has evolved.")
                st.rerun()
        else:
            st.markdown(f"""<div class="glass-card" style="border-color:rgba(46,204,113,0.3);">
            ✅ <strong>Watched!</strong> — You rated it <strong>{pick.get('rating', '—')}/10</strong>
            {"<br><em>" + pick['review'] + "</em>" if pick.get('review') else ""}
            </div>""")

        # Past Picks
        render_html("<br>")
        with st.expander("📚 Past Film Club Picks"):
            history = club.get_pick_history()
            for p in history[1:]:  # Skip current
                m = p["movie"]
                status = "✅ Watched" if p["watched"] else "⏳ Unwatched"
                render_html(f"**{m.get('title', '?')}** ({p['week_start']}) — {status}")


# ══════════════════════════════════════════════
# PAGE: DISCOVER
# ══════════════════════════════════════════════
def render_discover():
    render_section_header("🔍 Discover", "Explore movies by mood, search, or What-If scenarios")

    tab1, tab2, tab3 = st.tabs(["🌙 Mood", "🔎 Search", "🤔 What If"])

    with tab1:
        st.markdown("#### Choose your vibe:")
        selected_mood = st.session_state.get("selected_mood", None)
        mood_cols = st.columns(4)
        for i, mood_name in enumerate(MOOD_PRESETS.keys()):
            with mood_cols[i % 4]:
                btn_type = "primary" if mood_name == selected_mood else "secondary"
                if st.button(mood_name, key=f"mood_{i}", use_container_width=True):
                    st.session_state["selected_mood"] = mood_name
                    st.rerun()

        if selected_mood and selected_mood in MOOD_PRESETS:
            preset = MOOD_PRESETS[selected_mood]
            render_html(f"""<div class="glass-card animate-in">
            <div style="font-size:1.1rem;color:#E8E6E3;font-weight:600;">{selected_mood}</div>
            <div style="color:#8B8B9E;margin-top:0.3rem;">{preset['description']}</div>
            </div>""")

            results = recommender.get_mood_recommendations(preset["genres"], preset["keywords"], n=8)
            cols = st.columns(4)
            for i, movie in enumerate(results):
                with cols[i % 4]:
                    render_movie_card(movie)

    with tab2:
        query = st.text_input("🔎 Search movies, genres, directors...", key="search_input")
        if query:
            results = search_movies(query)
            if results.empty:
                st.info("No movies found. Try a different search term.")
            else:
                cols = st.columns(4)
                for i, (_, movie) in enumerate(results.iterrows()):
                    with cols[i % 4]:
                        render_movie_card(movie.to_dict())

    with tab3:
        render_html("#### 🤔 What If you had different taste?")
        scenario = st.text_input("Describe a scenario:", placeholder='e.g., "What if I loved horror movies?"', key="whatif_input")
        if scenario:
            with st.spinner("Exploring alternate taste universe... 🌌"):
                results = recommender.get_whatif_recommendations(scenario, n=8)
            if results:
                cols = st.columns(4)
                for i, movie in enumerate(results):
                    with cols[i % 4]:
                        render_movie_card(movie)


# ══════════════════════════════════════════════
# PAGE: TASTE PROFILE
# ══════════════════════════════════════════════
def render_taste_profile():
    render_section_header("🎭 My Taste Profile", "Your cinematic DNA — how CineSoul sees you")

    taste = get_taste_profile(st.session_state.user_id)
    fav_genres = taste.get("favorite_genres", {})

    # Genre Affinities
    st.markdown("#### 🎬 Genre Affinities")
    sorted_genres = sorted(fav_genres.items(), key=lambda x: x[1], reverse=True)
    for genre, score in sorted_genres:
        pct = int(score * 100)
        colors = {
            0: "#E74C3C", 1: "#E74C3C", 2: "#E67E22", 3: "#F39C12",
            4: "#F1C40F", 5: "#2ECC71", 6: "#27AE60", 7: "#1ABC9C",
            8: "#9B59B6", 9: "#E50914", 10: "#D4A843"
        }
        color = colors.get(pct // 10, "#E50914")
        render_html(f"""
        <div style="margin-bottom:0.8rem;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
                <span style="font-weight:500;color:#E8E6E3;">{genre}</span>
                <span style="color:#D4A843;font-weight:600;font-size:0.85rem;">{pct}%</span>
            </div>
            <div class="taste-bar">
                <div class="taste-bar-fill" style="width:{pct}%;background:linear-gradient(90deg,{color},#D4A843);"></div>
            </div>
        </div>
        """)

    render_html("<br>")

    c1, c2 = st.columns(2)
    with c1:
        render_html("#### 🎥 Favorite Directors")
        for d in taste.get("favorite_directors", ["Not enough data yet"]):
            render_html(f"""<div class="genre-tag" style="display:block;margin-bottom:6px;width:fit-content;">{d}</div>""")

    with c2:
        render_html("#### 🔑 Top Keywords")
        for kw in taste.get("top_keywords", ["Explore more to build your profile"]):
            render_html(f"""<div class="genre-tag" style="background:rgba(229,9,20,0.12);color:#E50914;border-color:rgba(229,9,20,0.2);display:block;margin-bottom:6px;width:fit-content;">{kw}</div>""")

    render_html("<br>")
    render_html(f"""<div class="glass-card">
    <div style="display:flex;gap:2rem;flex-wrap:wrap;">
        <div><span style="color:#8B8B9E;">Mood Tendency:</span> <strong>{taste.get('mood_tendency', 'Evolving')}</strong></div>
        <div><span style="color:#8B8B9E;">Avg Rating:</span> <strong style="color:#D4A843;">{taste.get('avg_rating', '—')}</strong></div>
        <div><span style="color:#8B8B9E;">Total Watched:</span> <strong>{taste.get('total_watched', 0)}</strong></div>
    </div></div>""")


# ══════════════════════════════════════════════
# PAGE: GROUP WATCH
# ══════════════════════════════════════════════
def render_group_watch():
    render_section_header("👥 Group Watch", "Find the perfect movie everyone will enjoy")

    render_html("""<div class="glass-card">
    <strong>How it works:</strong> Add members with their genre preferences, and CineSoul will find
    movies that satisfy everyone's taste. The ultimate movie night negotiator! 🍿
    </div>""")

    if "group_members" not in st.session_state:
        st.session_state.group_members = []

    # Add member
    render_html("#### Add Group Members")
    with st.form("add_member_form"):
        mc1, mc2 = st.columns([1, 2])
        with mc1:
            member_name = st.text_input("Name", placeholder="e.g., Alex")
        with mc2:
            all_genres = ["Action", "Comedy", "Drama", "Horror", "Romance", "Sci-Fi",
                          "Thriller", "Animation", "Adventure", "Mystery", "Crime", "Fantasy"]
            member_genres = st.multiselect("Favorite Genres", all_genres)
        if st.form_submit_button("➕ Add Member"):
            if member_name and member_genres:
                profile = {"name": member_name, "favorite_genres": {g: 0.8 for g in member_genres}}
                st.session_state.group_members.append(profile)
                st.rerun()

    # Show members
    if st.session_state.group_members:
        render_html("#### 👥 Current Group")
        for i, member in enumerate(st.session_state.group_members):
            genres_str = ", ".join(member["favorite_genres"].keys())
            col_m, col_x = st.columns([6, 1])
            with col_m:
                render_html(f"""
                <div class="glass-card" style="padding: 1rem; display: flex; align-items: center; gap: 1.2rem; margin-bottom: 0.5rem;">
                    <div style="min-width: 45px; height: 45px; border-radius: 50%; background: linear-gradient(135deg, rgba(212,168,67,0.2), rgba(229,9,20,0.1)); border: 1px solid rgba(212,168,67,0.3); display: flex; align-items: center; justify-content: center; color: #D4A843; font-weight: 700; font-size: 1.2rem;">
                        {member['name'][0].upper() if member['name'] else '?'}
                    </div>
                    <div>
                        <div style="color: #E8E6E3; font-size: 1.05rem; font-weight: 600;">{member['name']}</div>
                        <div style="color: #8B8B9E; font-size: 0.85rem; margin-top: 0.2rem;">{genres_str}</div>
                    </div>
                </div>""")
            with col_x:
                st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)
                if st.button("✕", key=f"remove_{i}"):
                    st.session_state.group_members.pop(i)
                    st.rerun()

        render_html("<br>")
        if st.button("🎬 Find Group Movies", type="primary", use_container_width=True):
            with st.spinner("Finding the perfect compromise... 🤝"):
                results = recommender.get_group_recommendations(st.session_state.group_members, n=8)
            if results:
                render_section_header("🎬 Perfect for Your Group")
                cols = st.columns(4)
                for i, movie in enumerate(results):
                    with cols[i % 4]:
                        render_movie_card(movie)
    else:
        st.info("Add at least 2 members to get group recommendations!")


# ══════════════════════════════════════════════
# PAGE: ANTI-RECOMMENDATIONS
# ══════════════════════════════════════════════
def render_anti_recommendations():
    render_section_header("🚫 Anti-Recommendations", "Movies you should probably skip — and why")

    render_html("""<div class="glass-card">
    These are films that our analysis suggests <strong>won't resonate</strong> with your taste profile.
    We're not saying they're bad — just that they're not for <em>you</em>. Self-awareness is a superpower. 🎭
    </div>""")

    history = get_watch_history(st.session_state.user_id)
    liked_ids = [h["movie_id"] for h in history[:5]] if history else [1, 3, 5]

    anti_recs = recommender.get_anti_recommendations(
        user_id=st.session_state.user_id, liked_movie_ids=liked_ids, n=5
    )

    cols = st.columns(4)
    for i, movie in enumerate(anti_recs):
        # We can pass a specific label for anti-recommendations, or let render_movie_card pick up anti_reason automatically
        with cols[i % 4]:
            render_movie_card(movie)


# ══════════════════════════════════════════════
# Router
# ══════════════════════════════════════════════
page = st.session_state.current_page

if page == "🏠 Home":
    render_home()
elif page == "🎬 Movie Detail":
    render_movie_detail()
elif page == "💬 AI Chat":
    render_chat()
elif page == "🎬 This Week's Pick":
    render_weekly_pick()
elif page == "🔍 Discover":
    render_discover()
elif page == "🎭 My Taste Profile":
    render_taste_profile()
elif page == "👥 Group Watch":
    render_group_watch()
elif page == "🚫 Anti-Recommendations":
    render_anti_recommendations()

# Footer
render_html("""
<div style="text-align:center; padding:3rem 0 1rem; color:#5A5A6E; font-size:0.75rem;">
    <div style="margin-bottom:0.3rem;">Built with 🎬 by CineSoul</div>
    <div>Cinema is not just what you watch — it's how it makes you feel.</div>
</div>
""")
