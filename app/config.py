"""
Application configuration — loaded from environment variables.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite+aiosqlite:///{BASE_DIR / 'res_speaker.db'}")

# ---------------------------------------------------------------------------
# OpenAI / LLM
# ---------------------------------------------------------------------------
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# Model used for the *slow* deep-analysis path
ANALYSIS_MODEL = os.getenv("ANALYSIS_MODEL", "gpt-4o")

# Model used for the *fast* voice-loop path (configured in the LiveKit agent)
VOICE_MODEL = os.getenv("VOICE_MODEL", "gpt-4o-mini")

# ---------------------------------------------------------------------------
# LiveKit
# ---------------------------------------------------------------------------
LIVEKIT_URL = os.getenv("LIVEKIT_URL", "ws://localhost:7880")
LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY", "")
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET", "")

# ---------------------------------------------------------------------------
# Voice Agent Settings
# ---------------------------------------------------------------------------
DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY", "")
PIPER_MODEL_PATH = os.getenv("PIPER_MODEL_PATH", "./models/en_US-lessac-medium.onnx")
AGENT_POLL_INTERVAL = float(os.getenv("AGENT_POLL_INTERVAL", "2.0"))
