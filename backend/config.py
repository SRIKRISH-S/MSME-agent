"""
Configuration module for MSME Order + Inventory Agent.
Loads environment variables and provides app-wide settings.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(Path(__file__).parent.parent / ".env")

# --- API Keys ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# --- Paths ---
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "msme_agent.db"

# --- Server ---
BACKEND_HOST = os.getenv("BACKEND_HOST", "127.0.0.1")
BACKEND_PORT = int(os.getenv("BACKEND_PORT", "8000"))
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

# --- LLM Settings ---
GEMINI_MODEL = "gemini-2.0-flash"  # Fast, free, excellent multilingual support

# --- Business Rules ---
LOW_STOCK_THRESHOLD = 10  # Items below this trigger low-stock alerts
HIGH_VALUE_PR_THRESHOLD = 10000  # Purchase requests above ₹ this need approval
