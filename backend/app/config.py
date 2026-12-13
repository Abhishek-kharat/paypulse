import os
from pathlib import Path

from dotenv import load_dotenv

# Always read backend/.env, no matter which folder the server is started from.
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/paypulse",
)
CARD_TOKEN_SECRET = os.getenv("CARD_TOKEN_SECRET", "dev-only-secret")
