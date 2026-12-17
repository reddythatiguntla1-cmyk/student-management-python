import os
from pathlib import Path
from urllib.parse import quote, quote_plus

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

load_dotenv(BASE_DIR / ".env")


def _build_database_url_from_parts() -> str:
    required = {
        "POSTGRES_USER": os.getenv("POSTGRES_USER", "").strip(),
        "POSTGRES_PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
        "POSTGRES_DB": os.getenv("POSTGRES_DB", "").strip(),
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        raise RuntimeError(
            "DATABASE_URL is not set, and it cannot be built because these variables are missing: "
            + ", ".join(missing)
            + ". Set DATABASE_URL, or set POSTGRES_USER, POSTGRES_PASSWORD and POSTGRES_DB in .env."
        )
    host = os.getenv("DB_HOST", "").strip() or "localhost"
    port = os.getenv("DB_PORT", "").strip() or "5432"
    # Passwords may contain URL-reserved characters, so they must be encoded.
    return (
        f"postgresql+psycopg2://{quote_plus(required['POSTGRES_USER'])}"
        f":{quote_plus(required['POSTGRES_PASSWORD'])}"
        f"@{host}:{port}/{quote(required['POSTGRES_DB'])}"
    )


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL", "").strip()
    if not url:
        url = _build_database_url_from_parts()
    if not url.startswith("postgresql"):
        raise RuntimeError("DATABASE_URL must be a PostgreSQL URL (postgresql+psycopg2://...).")
    return url


def get_port() -> int:
    return int(os.getenv("PORT", "8000"))


def get_seed_sample_data() -> bool:
    return os.getenv("SEED_SAMPLE_DATA", "true").strip().lower() in {"1", "true", "yes", "on"}
