"""
CineSoul — Movie Detail Page
Premium cinematic detail view with backdrop, trailer, cast, watch providers, and reviews.
"""

import streamlit as st
from utils import (
    get_movie_by_id, get_movies_dataframe, render_section_header,
    add_to_watch_history, get_watch_history, render_html, render_movie_card
)
from tmdb_api import (
    get_movie_credits, get_movie_videos, get_movie_details,
    get_watch_providers, TMDB_BACKDROP_BASE, TMDB_IMAGE_BASE
)


# ══════════════════════════════════════════════
# Streaming platform styling data
# ══════════════════════════════════════════════
PLATFORM_STYLES = {
    "Netflix": {"color": "#E50914", "icon": "🔴", "url": "https://www.netflix.com"},
    "Amazon Prime Video": {"color": "#00A8E1", "icon": "🔵", "url": "https://www.primevideo.com"},
    "Disney Plus": {"color": "#113CCF", "icon": "🏰", "url": "https://www.disneyplus.com"},
    "Apple TV": {"color": "#A3AAAE", "icon": "🍎", "url": "https://tv.apple.com"},
    "Hulu": {"color": "#1CE783", "icon": "🟢", "url": "https://www.hulu.com"},
    "HBO Max": {"color": "#B535F6", "icon": "🟣", "url": "https://www.max.com"},
    "Paramount Plus": {"color": "#0064FF", "icon": "⭐", "url": "https://www.paramountplus.com"},
    "Peacock": {"color": "#FFC800", "icon": "🦚", "url": "https://www.peacocktv.com"},
    "Mubi": {"color": "#0A0A0A", "icon": "🎭", "url": "https://mubi.com"},
    "Criterion Channel": {"color": "#000000", "icon": "🎬", "url": "https://www.criterionchannel.com"},
}


def render_movie_detail():
    """Render the full premium Movie Detail Page."""
    movie_id = st.session_state.get("detail_movie_id")
    if not movie_id:
        st.warning("No movie selected. Go back to Home.")
        if st.button("← Back to Home"):
            st.session_state.current_page = "🏠 Home"
            st.rerun()
        return

    movie = get_movie_by_id(movie_id)
    if not movie:
        st.error("Movie not found in database.")
        if st.button("← Back to Home"):
            st.session_state.current_page = "🏠 Home"
            st.rerun()
        return

    # Extract movie data
    title = movie.get("title") or "Not Available"
    year = movie.get("year") or "Not Available"
    rating = movie.get("rating") or "Not Available"
    genres = movie.get("genres") or "Not Available"
    overview = movie.get("overview") or "Not Available"
    director = movie.get("director") or "Not Available"
    cast_str = movie.get("cast") or "Not Available"
    poster = movie.get("poster") or ""

    # Fetch extra data from TMDB
    details = get_movie_details(movie_id)
    tagline = details.get("tagline") or "Not Available"
    runtime = details.get("runtime") or "Not Available"
    backdrop_path = details.get("backdrop_path", "")
    backdrop = f"{TMDB_BACKDROP_BASE}{backdrop_path}" if backdrop_path else poster
    
    trailer_key = get_movie_videos(movie_id)
    cast_list = get_movie_credits(movie_id)
    
    # We don't have offline notes anymore in tmdb_api, so we use overview
    movie_note = overview if overview else "A breathtaking cinematic experience."

    # ── Back Button ──
    if st.button("← Back", key="back_from_detail"):
        st.session_state.current_page = "🏠 Home"
        st.session_state.detail_movie_id = None
        st.rerun()

    # ══════════════════════════════════════════
    # HERO SECTION — Backdrop with gradient overlay
    # ══════════════════════════════════════════
    backdrop_html = f"""
    <div class="detail-hero" style="
        position: relative;
        width: 100%;
        min-height: 420px;
        border-radius: 20px;
        overflow: hidden;
        margin-bottom: 2rem;
        background: linear-gradient(135deg, #0A0A0F 0%, #1a1a2e 100%);
    ">
        <img src="{backdrop}" alt="{title}" onerror="this.style.display='none'"
             style="width:100%; height:420px; object-fit:cover; position:absolute; top:0; left:0;">
        <div style="
            position: absolute; top: 0; left: 0; right: 0; bottom: 0;
            background: linear-gradient(0deg, 
                rgba(10,10,15,1) 0%, 
                rgba(10,10,15,0.92) 25%, 
                rgba(10,10,15,0.6) 50%, 
                rgba(10,10,15,0.3) 100%);
        "></div>
        <div style="
            position: absolute; bottom: 0; left: 0; right: 0;
            padding: 2.5rem 3rem;
            z-index: 2;
        ">
            {'<div style="color:#D4A843; font-size:0.85rem; font-style:italic; margin-bottom:0.8rem; letter-spacing:0.5px;">"' + tagline + '"</div>' if tagline else ''}
            <h1 style="
                font-family: 'Playfair Display', serif;
                font-size: 3rem;
                font-weight: 700;
                color: #E8E6E3;
                margin: 0 0 0.8rem 0;
                line-height: 1.15;
                text-shadow: 0 4px 20px rgba(0,0,0,0.6);
            ">{title}</h1>
            <div style="display:flex; align-items:center; gap:1.2rem; flex-wrap:wrap;">
                <span style="color:#D4A843; font-weight:700; font-size:1.1rem;">⭐ {rating}/10</span>
                <span style="color:#8B8B9E;">•</span>
                <span style="color:#E8E6E3;">{year}</span>
                <span style="color:#8B8B9E;">•</span>
                <span style="color:#E8E6E3;">{runtime} min</span> 
                <span style="color:#8B8B9E;">•</span>
                <span style="color:#E8E6E3;">🎥 {director}</span>
            </div>
        </div>
    </div>
    """
    render_html(backdrop_html)

    # ── Genre Chips ──
    genre_list = [g.strip() for g in genres.split(",") if g.strip()]
    genre_chips = " ".join([
        f'<span style="display:inline-block; padding:6px 18px; border-radius:25px; '
        f'font-size:0.82rem; font-weight:500; margin:4px; '
        f'background:rgba(155,89,182,0.15); color:#C084FC; '
        f'border:1px solid rgba(155,89,182,0.25);">{g}</span>'
        for g in genre_list
    ])
    render_html(f'<div style="margin-bottom:2rem;">{genre_chips}</div>')

    # ══════════════════════════════════════════
    # MAIN CONTENT — Poster + Info
    # ══════════════════════════════════════════
    col_poster, col_info = st.columns([1, 2.5])

    with col_poster:
        render_html(f"""
        <div style="position:relative; border-radius:16px; overflow:hidden; box-shadow: 0 12px 40px rgba(0,0,0,0.5);">
            <img src="{poster}" alt="{title}" 
                 onerror="this.style.display='none'"
                 style="width:100%; border-radius:16px; aspect-ratio:2/3; object-fit:cover;">
        </div>
        """)

    with col_info:
        # ── Detailed Movie Note / Summary ──
        # Split the note by double newlines and wrap in styled <p> tags for proper paragraphing
        paragraphs = [p.strip() for p in movie_note.split("\n\n") if p.strip()]
        paragraphs_html = "".join([f'<p style="margin-bottom: 1.2rem;">{p}</p>' for p in paragraphs])
        
        render_html(f"""
        <div style="
            padding: 1.8rem;
            background: linear-gradient(135deg, rgba(20,20,32,0.9), rgba(16,16,30,0.95));
            border: 1px solid rgba(255,255,255,0.06);
            border-radius: 16px;
            margin-bottom: 1.5rem;
        ">
            <div style="color:#D4A843; font-size:0.75rem; text-transform:uppercase; letter-spacing:2px; font-weight:700; margin-bottom:1rem;">
                📖 About This Film
            </div>
            <div style="color:#E8E6E3; font-size:0.95rem; line-height:1.85; font-family:'Outfit',sans-serif;">
                {paragraphs_html}
            </div>
        </div>
        """)

        # ── Watchlist Button ──
        wl_col1, wl_col2 = st.columns(2)
        with wl_col1:
            if st.button("🔖 Add to Watchlist", key="add_watchlist_detail", use_container_width=True):
                add_to_watch_history(st.session_state.user_id, movie_id, rating=None, review=None)
                st.success(f"Added **{title}** to your watchlist!")
        with wl_col2:
            if st.button("✨ AI Insight", key="ai_insight_detail", use_container_width=True):
                st.session_state[f"show_ai_insight_{movie_id}"] = True

        # ── AI Insight Section ──
        if st.session_state.get(f"show_ai_insight_{movie_id}"):
            render_html(f"""
            <div style="margin-top:1rem; padding: 1.2rem; background: linear-gradient(135deg, rgba(212,168,67,0.15), rgba(229,9,20,0.08)); border-left: 4px solid #D4A843; border-radius: 8px;">
                <div style="color:#D4A843; font-size:0.8rem; text-transform:uppercase; letter-spacing:2px; margin-bottom:0.8rem; font-weight:700;">
                    🧠 CineSoul Deep Insight
                </div>
                <div style="line-height:1.8; color:#E8E6E3; font-size:0.92rem;">
                    <strong>{title}</strong> ({year}) is a film that fundamentally challenges how we engage with 
                    {genre_list[0].lower() if genre_list else 'cinema'} as a genre. {director}'s direction turns 
                    every scene into a meditation on the human condition. The film's deliberate pacing mirrors its 
                    thematic ambitions — nothing is wasted, every frame earned. With a {rating}/10 rating from 
                    audiences worldwide, it stands as a testament to what happens when technical mastery meets 
                    genuine emotional truth. This isn't just a movie you watch; it's one that watches you back.
                </div>
            </div>
            """)

    render_html("<br>")

    # ══════════════════════════════════════════
    # TRAILER SECTION
    # ══════════════════════════════════════════
    render_section_header("🎥 Official Trailer")
    if trailer_key:
        st.video(f"https://www.youtube.com/watch?v={trailer_key}")
    else:
        st.write("Not Available")

    # ══════════════════════════════════════════
    # CAST SECTION — Photos with fallback
    # ══════════════════════════════════════════

    # SVG placeholder for actors without a photo (inline data URI – no external requests)
    _CAST_PLACEHOLDER_SVG = (
        "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='300' "
        "viewBox='0 0 200 300'%3E%3Crect width='200' height='300' fill='%231a1a2e'/%3E"
        "%3Ccircle cx='100' cy='100' r='45' fill='%232a2a3e'/%3E"
        "%3Cellipse cx='100' cy='240' rx='65' ry='60' fill='%232a2a3e'/%3E"
        "%3Ctext x='100' y='285' text-anchor='middle' fill='%235A5A6E' font-size='12' "
        "font-family='sans-serif'%3ENo Photo%3C/text%3E%3C/svg%3E"
    )

    def _has_valid_photo(url: str) -> bool:
        """Check if the photo URL looks like a real TMDB profile image."""
        if not url:
            return False
        # Must be a TMDB image URL (not empty path like "/null" or just the base)
        return "image.tmdb.org" in url and "/null" not in url and not url.endswith("/")

    if cast_list:
        # Filter cast: keep members that have valid photos OR at least a name
        display_cast = cast_list[:8]

        # Check if *any* member has a valid photo — if none do, the TMDB match was probably wrong
        any_valid_photo = any(_has_valid_photo(m.get("photo_url", "")) for m in display_cast)

        if any_valid_photo:
            render_section_header("🎭 Cast", f"Top {len(display_cast)} performers")
            cols = st.columns(len(display_cast))

            for i, member in enumerate(display_cast):
                with cols[i]:
                    photo = member.get("photo_url", "")
                    name = member.get("name") or "Unknown"
                    character = member.get("character") or ""

                    if _has_valid_photo(photo):
                        # Valid TMDB photo — render with onerror fallback
                        render_html(f"""
                        <div style="width:100%; aspect-ratio:2/3; border-radius:12px; overflow:hidden;
                                    background:#1a1a2e; position:relative;">
                            <img src="{photo}" alt="{name}"
                                 onerror="this.onerror=null; this.src='{_CAST_PLACEHOLDER_SVG}';"
                                 style="width:100%; height:100%; object-fit:cover; border-radius:12px;">
                        </div>
                        """)
                    else:
                        # No photo — show styled placeholder silhouette
                        render_html(f"""
                        <div style="width:100%; aspect-ratio:2/3; border-radius:12px; overflow:hidden;
                                    background:linear-gradient(180deg, #1a1a2e 0%, #141422 100%);
                                    display:flex; flex-direction:column; align-items:center; justify-content:center;
                                    border:1px solid rgba(255,255,255,0.06);">
                            <div style="font-size:2.5rem; margin-bottom:0.3rem; opacity:0.4;">👤</div>
                            <div style="font-size:0.7rem; color:#5A5A6E;">No Photo</div>
                        </div>
                        """)

                    # Name & character label
                    char_html = f"<br><span style='font-size:0.75rem; color:#8B8B9E;'>{character}</span>" if character else ""
                    render_html(
                        f"<div style='text-align:center; line-height:1.3; margin-top:0.5rem;'>"
                        f"<strong style='font-size:0.85rem; color:#E8E6E3;'>{name}</strong>"
                        f"{char_html}</div>"
                    )
        else:
            # TMDB returned cast names but NO valid photos — likely a wrong movie match
            # Show cast names from API data as chips instead
            render_section_header("🎭 Cast")
            cast_names_api = [m.get("name", "") for m in display_cast if m.get("name")]
            if cast_names_api:
                cast_chips = " ".join([
                    f'<span style="display:inline-block; padding:8px 16px; border-radius:25px; '
                    f'font-size:0.85rem; margin:4px; background:rgba(212,168,67,0.1); '
                    f'color:#D4A843; border:1px solid rgba(212,168,67,0.2);">{n}</span>'
                    for n in cast_names_api
                ])
                render_html(f'<div style="margin-bottom:1.5rem;">{cast_chips}</div>')
            else:
                render_html("""
                <div style="padding:1.5rem; text-align:center; color:#8B8B9E;
                            background:rgba(255,255,255,0.02); border-radius:12px;
                            border:1px dashed rgba(255,255,255,0.08);">
                    <div style="font-size:1.5rem; margin-bottom:0.4rem;">🎭</div>
                    <div>Cast information is unavailable for this movie.</div>
                </div>
                """)

    elif cast_str and cast_str != "Not Available":
        # Fallback: show cast names from the local DB without photos
        render_section_header("🎭 Cast")
        cast_names = [c.strip() for c in cast_str.split(",") if c.strip()]
        if cast_names:
            cast_chips = " ".join([
                f'<span style="display:inline-block; padding:8px 16px; border-radius:25px; '
                f'font-size:0.85rem; margin:4px; background:rgba(212,168,67,0.1); '
                f'color:#D4A843; border:1px solid rgba(212,168,67,0.2);">{name}</span>'
                for name in cast_names
            ])
            render_html(f'<div style="margin-bottom:1.5rem;">{cast_chips}</div>')
        else:
            render_html("""
            <div style="padding:1.5rem; text-align:center; color:#8B8B9E;
                        background:rgba(255,255,255,0.02); border-radius:12px;
                        border:1px dashed rgba(255,255,255,0.08);">
                <div style="font-size:1.5rem; margin-bottom:0.4rem;">🎭</div>
                <div>Cast information is unavailable for this movie.</div>
            </div>
            """)
    else:
        render_section_header("🎭 Cast")
        render_html("""
        <div style="padding:1.5rem; text-align:center; color:#8B8B9E;
                    background:rgba(255,255,255,0.02); border-radius:12px;
                    border:1px dashed rgba(255,255,255,0.08);">
            <div style="font-size:1.5rem; margin-bottom:0.4rem;">🎭</div>
            <div>Cast information is unavailable for this movie.</div>
        </div>
        """)

    render_html("<br>")

    # ══════════════════════════════════════════
    # WHERE TO WATCH
    # ══════════════════════════════════════════
    providers = get_watch_providers(movie_id)
    flatrate = providers.get("flatrate", [])
    justwatch_link = providers.get("link", "")

    render_section_header("📺 Where to Watch", "Available streaming platforms")
    if flatrate:
        # Use Streamlit native components to render providers to avoid malformed HTML
        cols = st.columns(min(len(flatrate), 4))
        for i, p in enumerate(flatrate):
            with cols[i % 4]:
                name = p.get("provider_name", "")
                logo = p.get("logo_path", "")
                logo_url = f"https://image.tmdb.org/t/p/w92{logo}" if logo else None
                if logo_url:
                    st.image(logo_url, width=36)
                else:
                    render_html(f"<div style='font-size:1.4rem; margin-bottom:0.25rem;'>{PLATFORM_STYLES.get(name, {}).get('icon', '🎬')}</div>")
                render_html(f"<div style='color:#E8E6E3; font-weight:600; font-size:0.9rem; margin-top:0.25rem;'>{name}</div>")

        if justwatch_link:
            render_html(f"""
            <a href="{justwatch_link}" target="_blank" style="text-decoration:none;">
                <div style="display:inline-flex; align-items:center; justify-content:center; gap:8px; padding:10px 20px; 
                            border-radius:8px; background:#D4A843; color:#101018; font-weight:700; font-size:0.9rem;
                            box-shadow:0 4px 15px rgba(212,168,67,0.3); transition: transform 0.2s;">
                    ▶ View exact streaming links on JustWatch
                </div>
            </a>
            """)

        render_html("<br>")
    else:
        st.write("Not Available")
        render_html("<br>")

    # ══════════════════════════════════════════
    # USER REVIEW SECTION
    # ══════════════════════════════════════════
    render_section_header("📝 Your Review", "Rate and share your thoughts")

    rv_col1, rv_col2 = st.columns([1, 2])
    with rv_col1:
        user_rating = st.slider("Your Rating", 1.0, 10.0, 7.5, 0.5, key=f"review_rating_{movie_id}")
        # Star display
        full_stars = int(user_rating // 2)
        half_star = "⭐" if user_rating % 2 >= 1 else ""
        stars = "⭐" * full_stars + half_star
        render_html(f'<div style="font-size:1.5rem; text-align:center; margin-top:0.5rem;">{stars}</div>')

    with rv_col2:
        user_review = st.text_area(
            "Share your thoughts...",
            placeholder="How did this film make you feel? What stayed with you?",
            key=f"review_text_{movie_id}",
            height=100
        )

    if st.button("✅ Submit Review", key=f"submit_review_{movie_id}", use_container_width=True):
        add_to_watch_history(st.session_state.user_id, movie_id, user_rating, user_review)
        st.success(f"🎬 Your review for **{title}** has been saved! Your taste profile is evolving.")

    render_html("<br>")

    # ══════════════════════════════════════════
    # SIMILAR / RECOMMENDED MOVIES
    # ══════════════════════════════════════════
    render_section_header("🎬 Similar Films", "Movies you might also love")

    similar = []

    # --- Strategy 1: Use the cached recommender from session / app cache ---
    try:
        from hybrid_recommender import HybridRecommender
        df = get_movies_dataframe()
        rec = HybridRecommender(df)
        similar = rec.get_content_recommendations(movie_id, n=6)
    except Exception:
        similar = []

    # --- Strategy 2: Fetch similar films from TMDB API ---
    if not similar:
        try:
            from tmdb_api import fetch_real_tmdb_id, get_api_key, TMDB_API_BASE
            import requests as _req
            real_id = fetch_real_tmdb_id(movie_id)
            api_key = get_api_key()
            url = f"{TMDB_API_BASE}/movie/{real_id}/similar?api_key={api_key}&page=1"
            resp = _req.get(url, timeout=5)
            if resp.status_code == 200:
                tmdb_similar = resp.json().get("results", [])[:6]
                for item in tmdb_similar:
                    poster_path = item.get("poster_path", "")
                    similar.append({
                        "id": item.get("id", 0),
                        "title": item.get("title") or "Not Available",
                        "year": int(item.get("release_date", "0000")[:4]) if item.get("release_date") else "Not Available",
                        "rating": round(item.get("vote_average", 0), 1) or "Not Available",
                        "genres": ", ".join([str(g) for g in item.get("genre_ids", [])]) or "Not Available",
                        "overview": item.get("overview") or "Not Available",
                        "poster": f"https://image.tmdb.org/t/p/w500{poster_path}" if poster_path else "",
                        "director": "Not Available",
                        "cast": "Not Available",
                        "keywords": "Not Available",
                    })
        except Exception:
            pass

    if similar:
        # Exclude the current movie from similar results to prevent key conflicts
        similar = [s for s in similar if s.get("id") != movie_id]
        # Remove duplicates by id
        seen_ids = set()
        unique_similar = []
        for s in similar:
            sid = s.get("id", 0)
            if sid not in seen_ids:
                seen_ids.add(sid)
                unique_similar.append(s)
        similar = unique_similar[:6]

    if similar:
        sim_cols = st.columns(min(len(similar), 3))
        for i, s in enumerate(similar[:6]):
            with sim_cols[i % 3]:
                render_movie_card(s)
    else:
        render_html("""
        <div style="padding:2rem; text-align:center; color:#8B8B9E;
                    background:rgba(255,255,255,0.02); border-radius:12px;
                    border:1px dashed rgba(255,255,255,0.08);">
            <div style="font-size:2rem; margin-bottom:0.5rem;">🎬</div>
            <div>Similar movies will appear as your database grows.</div>
            <div style="font-size:0.8rem; margin-top:0.3rem; color:#5A5A6E;">
                Add a TMDB API key in the sidebar to unlock real-time similar films.
            </div>
        </div>
        """)
