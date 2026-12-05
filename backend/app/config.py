"""Settings loaded from .env with python-dotenv. Secrets never live in code."""
import os

from dotenv import load_dotenv

load_dotenv()  # finds the .env in the project root (walks up from this file)


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Missing required environment variable {name}. Copy .env.example to .env and fill it in."
        )
    return value


DATABASE_URL = _required("DATABASE_URL")
JWT_SECRET = _required("JWT_SECRET")
FERNET_KEY = _required("FERNET_KEY")

COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").strip().lower() == "true"
SERVER_IP = os.getenv("SERVER_IP", "127.0.0.1")

JWT_ALGORITHM = "HS256"
# The project requires 15-30 minutes, so clamp whatever is in .env.
JWT_EXPIRE_MINUTES = min(max(int(os.getenv("JWT_EXPIRE_MINUTES", "30")), 15), 30)
COOKIE_NAME = "token"

# Login throttling: 5 failed attempts per (email, IP) in 10 minutes -> lockout
LOGIN_MAX_ATTEMPTS = 5
LOGIN_WINDOW_MINUTES = 10