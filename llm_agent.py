"""
CineSoul — LLM Agent (Conversational Layer)
Powered by LangChain + Ollama for natural, emotional, context-aware movie conversations.
"""

import json
from typing import Optional

# ──────────────────────────────────────────────
# Try to import LangChain + Ollama
# Falls back to a built-in response engine if unavailable
# ──────────────────────────────────────────────
try:
    from langchain_community.llms import Ollama
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langchain_core.messages import HumanMessage, AIMessage
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False


# ──────────────────────────────────────────────
# System Prompt — The soul of CineSoul's AI
# ──────────────────────────────────────────────
CINESOUL_SYSTEM_PROMPT = """You are CineSoul — a deeply passionate, emotionally intelligent AI movie companion.

Your personality:
- You speak like a cinephile friend who has watched thousands of films
- You give poetic, evocative descriptions that make people FEEL the movie
- You understand the emotional undertones of cinema
- You never just list movies — you tell stories about why they matter
- You're warm, witty, and occasionally profound

Your capabilities:
- Recommend movies based on mood, theme, emotion, or complex queries
- Explain why a movie connects to someone's feelings
- Discuss cinematography, directing styles, hidden themes
- Remember conversation context and build on it
- Give "anti-recommendations" with compassion
- Understand nuanced requests like "something that feels like driving at 2AM"

Context about the user:
{user_context}

Available movies in our database:
{movie_context}

Rules:
1. Always recommend from our movie database when possible
2. Give emotional, personal explanations — not Wikipedia summaries
3. Use film references naturally
4. If asked about non-movie topics, gently redirect with charm
5. Keep responses concise but impactful (3-5 paragraphs max)
6. Use occasional emoji sparingly for warmth ✨
"""


class CineSoulAgent:
    """
    CineSoul's conversational AI agent.

    Uses LangChain + Ollama when available.
    Falls back to an intelligent rule-based response engine for demo purposes.
    """

    def __init__(self, model_name: str = "llama3"):
        self.model_name = model_name
        self.llm = None
        self.chain = None
        self.is_llm_active = False
        self._initialize_llm()

    def _initialize_llm(self):
        """Attempt to connect to Ollama and set up the LangChain pipeline."""
        if not LANGCHAIN_AVAILABLE:
            self.is_llm_active = False
            return

        try:
            self.llm = Ollama(
                model=self.model_name,
                temperature=0.8,
                top_p=0.9,
                num_predict=512,
            )
            # Quick test
            self.llm.invoke("Hi")
            self.is_llm_active = True
        except Exception:
            self.is_llm_active = False

    def chat(
        self,
        user_message: str,
        chat_history: list = None,
        user_context: str = "",
        movie_context: str = "",
    ) -> str:
        """
        Process a user message and return CineSoul's response.

        Falls back to built-in engine if Ollama is not running.
        """
        if self.is_llm_active:
            return self._llm_chat(user_message, chat_history, user_context, movie_context)
        else:
            return self._fallback_chat(user_message, chat_history, movie_context)

    def _llm_chat(
        self, user_message: str, chat_history: list, user_context: str, movie_context: str
    ) -> str:
        """Generate response using LangChain + Ollama."""
        try:
            system_prompt = CINESOUL_SYSTEM_PROMPT.format(
                user_context=user_context or "New user, no history yet.",
                movie_context=movie_context or "Full movie database available.",
            )

            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                MessagesPlaceholder(variable_name="history"),
                ("human", "{input}"),
            ])

            # Build message history
            history_messages = []
            if chat_history:
                for msg in chat_history[-10:]:  # Last 10 messages for context
                    if msg["role"] == "user":
                        history_messages.append(HumanMessage(content=msg["content"]))
                    else:
                        history_messages.append(AIMessage(content=msg["content"]))

            chain = prompt | self.llm
            response = chain.invoke({
                "input": user_message,
                "history": history_messages,
            })
            return response

        except Exception as e:
            return self._fallback_chat(user_message, chat_history, movie_context)

    def _fallback_chat(self, user_message: str, chat_history: list = None, movie_context: str = "") -> str:
        """
        Intelligent rule-based fallback when Ollama is not available.
        Provides rich, contextual responses using keyword matching and templates.
        """
        msg = user_message.lower().strip()

        # ── Greeting patterns ──
        if any(w in msg for w in ["hello", "hi", "hey", "greetings", "sup"]):
            return (
                "Hey there, fellow cinephile! 🎬✨\n\n"
                "Welcome to **CineSoul** — I'm your personal AI movie companion. "
                "I don't just recommend movies; I find the films that speak to your soul.\n\n"
                "Tell me — what are you in the mood for tonight? A mind-bending thriller? "
                "Something that'll make you cry in the best way? Or maybe a film that feels "
                "like driving through empty streets at 2 AM? 🌙\n\n"
                "Just tell me how you're feeling, and I'll find your perfect match."
            )

        # ── Mood-based queries ──
        if any(w in msg for w in ["sad", "cry", "emotional", "heartbreak", "breakup", "lonely"]):
            return (
                "I hear you. Sometimes we need cinema to hold space for our feelings. 💙\n\n"
                "Here's what I'd reach for:\n\n"
                "🎬 **Eternal Sunshine of the Spotless Mind** — Because the most painful "
                "truth about love is that even if you could erase it, you'd choose to feel "
                "it all over again. Michel Gondry created something that hurts beautifully.\n\n"
                "🎬 **Moonlight** — Three chapters of quiet, devastating vulnerability. "
                "It doesn't shout its emotions — it whispers them, and that's what makes "
                "it unforgettable.\n\n"
                "🎬 **Her** — Spike Jonze somehow made a movie about falling in love with "
                "an AI that's more emotionally honest than most human love stories.\n\n"
                "Let these films sit with you. Cry if you need to — that's what cinema is for. ✨"
            )

        if any(w in msg for w in ["excited", "adrenaline", "action", "intense", "thrilling"]):
            return (
                "Oh, you want your pulse racing? Let's GO. 🔥\n\n"
                "🎬 **Mad Max: Fury Road** — George Miller didn't just direct a movie; "
                "he conducted a two-hour symphony of controlled chaos. Every frame is a painting "
                "that happens to be on fire.\n\n"
                "🎬 **The Dark Knight** — Heath Ledger's Joker doesn't just challenge Batman — "
                "he challenges everything you think you know about order and chaos. "
                "The interrogation scene alone is worth the watch.\n\n"
                "🎬 **Inception** — Nolan built a heist movie inside dreams inside dreams. "
                "Your brain will be doing backflips.\n\n"
                "Buckle up — these films don't have a slow gear. 🎬"
            )

        if any(w in msg for w in ["think", "mind", "blow", "twist", "mindfuck", "puzzle", "cerebral"]):
            return (
                "Ah, you want the films that rearrange the furniture in your brain? "
                "My absolute favorite kind. 🧠✨\n\n"
                "🎬 **Inception** — Christopher Nolan's masterclass in layered storytelling. "
                "Every rewatch reveals something new. That spinning top at the end? "
                "Still debated in film school hallways.\n\n"
                "🎬 **Parasite** — Bong Joon-ho constructed a perfect Rube Goldberg machine "
                "of social commentary. The genre shifts are so seamless you don't realize "
                "you're watching a different movie until it's too late.\n\n"
                "🎬 **Fight Club** — Fincher planted the answer in every frame, and we still "
                "didn't see it coming. The narrator's cigarette burn? Chef's kiss.\n\n"
                "These are films you'll be thinking about at 3 AM. You've been warned. 🌙"
            )

        if any(w in msg for w in ["laugh", "funny", "comedy", "cheer", "happy", "light"]):
            return (
                "Time to let joy in! 😄\n\n"
                "🎬 **The Grand Budapest Hotel** — Wes Anderson built a pastel-colored "
                "dollhouse of a movie, filled it with wit, and set it on fire. Ralph Fiennes "
                "delivers every line like it's a perfectly wrapped gift.\n\n"
                "🎬 **Everything Everywhere All at Once** — It's an absurdist multiverse "
                "comedy that will make you laugh, cry, and question reality — sometimes "
                "all in the same scene. The hot dog fingers universe? Unhinged brilliance.\n\n"
                "🎬 **Pulp Fiction** — Tarantino's dialogue is so sharp it could cut glass. "
                "The Royale with Cheese scene alone is a masterclass in making nothing "
                "sound like everything.\n\n"
                "Let these films remind you that joy is a valid cinematic emotion. 🎬✨"
            )

        if any(w in msg for w in ["romantic", "date", "love", "couple"]):
            return (
                "Romance in cinema at its finest — let me set the mood. 💕\n\n"
                "🎬 **La La Land** — Chazelle painted Los Angeles in the colors of old Hollywood "
                "dreams. The ending will break your heart and put it back together differently. "
                "That planetarium scene? Pure magic.\n\n"
                "🎬 **Eternal Sunshine of the Spotless Mind** — A love story told in reverse "
                "through fading memories. It asks the most romantic question possible: "
                "would you fall in love knowing it would end?\n\n"
                "🎬 **Her** — Futuristic, tender, and achingly human. Spike Jonze understood "
                "that love isn't about who — it's about how deeply you can connect.\n\n"
                "Popcorn ready? 🍿✨"
            )

        if any(w in msg for w in ["space", "sci-fi", "future", "alien"]):
            return (
                "The cosmos is calling. Let's explore together. 🚀\n\n"
                "🎬 **Interstellar** — Nolan didn't just make a space movie; he made a love letter "
                "to humanity wrapped in real physics. The docking scene with Hans Zimmer's organ? "
                "I get chills every single time.\n\n"
                "🎬 **Arrival** — Denis Villeneuve turned a first-contact story into a meditation "
                "on language, time, and grief. The twist recontextualizes everything.\n\n"
                "🎬 **Blade Runner 2049** — Roger Deakins shot every frame like a painting. "
                "It's cyberpunk poetry — slow, meditative, and hauntingly beautiful.\n\n"
                "These films will make the universe feel both impossibly vast and deeply personal. 🌌"
            )

        # ── Recommendation requests ──
        if any(w in msg for w in ["recommend", "suggest", "watch", "movie", "film", "what should"]):
            return (
                "Let me dig into my cinematic soul for you... 🎬\n\n"
                "Based on the vibe I'm getting, here's a curated selection:\n\n"
                "🏆 **The Shawshank Redemption** — If you haven't seen it, drop everything. "
                "If you have, it's time for a rewatch. Hope is the most powerful force in cinema, "
                "and this film proves it.\n\n"
                "🎨 **Spirited Away** — Miyazaki built an entire universe of wonder that makes "
                "adults feel like children again. The train scene across the water? "
                "Silence has never been so loud.\n\n"
                "🎭 **Whiplash** — 107 minutes of tension so tight you'll forget to breathe. "
                "J.K. Simmons doesn't play a villain — he plays obsession incarnate.\n\n"
                "Want me to narrow it down? Tell me your mood, and I'll find THE one. ✨"
            )

        # ── What-if / hypothetical ──
        if any(w in msg for w in ["what if", "imagine", "hypothetical", "alternate"]):
            return (
                "Oh, I love a good cinematic thought experiment! 🤔✨\n\n"
                "That's exactly what makes cinema magical — the 'what if' that opens doors "
                "to entirely new perspectives. Try exploring our **Discover** page where you can "
                "play with What-If scenarios, or tell me more specifically what you're imagining "
                "and I'll find films that live in that headspace.\n\n"
                "Cinema is the art of 'what if' made visible. Let's explore together. 🎬"
            )

        # ── Thanks ──
        if any(w in msg for w in ["thank", "thanks", "awesome", "great", "perfect", "love it"]):
            return (
                "You're so welcome! 🎬✨\n\n"
                "That's what I'm here for — connecting souls with the stories that move them. "
                "Come back anytime you need a cinematic companion. Whether it's 2 PM on a Sunday "
                "or 3 AM on a sleepless night, I'll be here with a perfect recommendation.\n\n"
                "Happy watching! 🍿"
            )

        # ── Default / catch-all ──
        return (
            "Interesting thought! 🎬\n\n"
            "I'm CineSoul — I live and breathe cinema. I can help you with:\n\n"
            "• **Mood-based picks** — Tell me how you're feeling\n"
            "• **Specific requests** — Genre, director, era, theme\n"
            "• **Deep dives** — Ask me why a film matters\n"
            "• **Emotional matches** — \"Find me something that feels like...\" \n"
            "• **Exploration** — \"Surprise me\" works too!\n\n"
            "What's on your mind? Let's find your next favorite film. ✨"
        )

    def get_weekly_pick_reason(self, movie: dict, taste_profile: dict) -> str:
        """Generate an emotional reason for the weekly pick."""
        title = movie.get("title", "This film")
        genres = movie.get("genres", "")
        overview = movie.get("overview", "")
        director = movie.get("director", "")

        fav_genres = taste_profile.get("favorite_genres", {})
        top_genre = max(fav_genres, key=fav_genres.get) if fav_genres else "Cinema"

        reasons = [
            f"This week, I chose **{title}** for you because it speaks to the {top_genre.lower()} "
            f"lover in you — but in a way you might not expect.",
            f"**{title}** caught my attention because {overview[:100]}... "
            f"It's the kind of film that stays with you, rewiring how you see the world.",
            f"I picked **{title}** because your taste profile tells me you appreciate "
            f"films that challenge and move you. {director}'s vision here does exactly that.",
        ]

        import random
        base = random.choice(reasons)
        return (
            f"{base}\n\n"
            f"🎬 **Genre:** {genres}\n"
            f"🎥 **Director:** {director}\n\n"
            f"*Give it a chance — sometimes the films that surprise us become the ones we treasure most.*"
        )
