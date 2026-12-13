"""Configuration, read from environment variables (and a local .env file)."""

from __future__ import annotations

import os
from datetime import timedelta
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def _flag(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes"}


def load_config() -> dict[str, Any]:
    return {
        "SECRET_KEY": os.getenv("SECRET_KEY"),
        "JWT_SECRET_KEY": os.getenv("JWT_SECRET_KEY"),
        "SQLALCHEMY_DATABASE_URI": os.getenv("DATABASE_URL", "sqlite:///phishguard.db"),
        "SQLALCHEMY_ENGINE_OPTIONS": {"pool_pre_ping": True},
        "FRONTEND_ORIGIN": os.getenv("FRONTEND_ORIGIN", "http://localhost:5173"),
        "MODEL_DIR": Path(os.getenv("MODEL_DIR") or Path(__file__).parent / "ml" / "artifacts"),
        "RISK_LOW_THRESHOLD": float(os.getenv("RISK_LOW_THRESHOLD", "0.35")),
        "RISK_HIGH_THRESHOLD": float(os.getenv("RISK_HIGH_THRESHOLD", "0.70")),
        "GUEST_SCAN_LIMIT": os.getenv("GUEST_SCAN_LIMIT", "30 per minute"),
        "USER_SCAN_LIMIT": os.getenv("USER_SCAN_LIMIT", "60 per minute"),
        "AUTH_LIMIT": os.getenv("AUTH_LIMIT", "10 per minute"),
        "RATELIMIT_STORAGE_URI": os.getenv("RATELIMIT_STORAGE_URI", "memory://"),
        "TRUSTED_PROXIES": int(os.getenv("TRUSTED_PROXIES", "0")),
        "MAX_CONTENT_LENGTH": 64 * 1024,
        "AGE_LOOKUP": None,  # tests replace the live WHOIS query
        # Access token travels in a header, refresh token in an httpOnly cookie.
        "JWT_TOKEN_LOCATION": ["headers", "cookies"],
        "JWT_ACCESS_TOKEN_EXPIRES": timedelta(minutes=int(os.getenv("ACCESS_TOKEN_MINUTES", "15"))),
        "JWT_REFRESH_TOKEN_EXPIRES": timedelta(days=int(os.getenv("REFRESH_TOKEN_DAYS", "14"))),
        "JWT_COOKIE_SECURE": _flag("JWT_COOKIE_SECURE", True),
        "JWT_COOKIE_SAMESITE": "Lax",
        "JWT_COOKIE_CSRF_PROTECT": True,
        "JWT_REFRESH_COOKIE_PATH": "/api/v1/auth",
        "JWT_REFRESH_CSRF_COOKIE_PATH": "/",
        "JWT_SESSION_COOKIE": False,
    }
