import logging
import time

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_database_url

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


engine = create_engine(get_database_url(), pool_pre_ping=True, pool_size=5, max_overflow=10)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_connection() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except OperationalError:
        return False


def wait_for_database(retries: int = 15, delay: float = 2.0) -> None:
    """Wait for PostgreSQL to accept connections (useful when started by docker-compose)."""
    for attempt in range(1, retries + 1):
        if check_connection():
            return
        logger.warning("Database not ready (attempt %s/%s), retrying in %ss", attempt, retries, delay)
        time.sleep(delay)
    raise RuntimeError("Could not connect to the PostgreSQL database. Check DATABASE_URL.")


def init_db() -> None:
    from . import models  # noqa: F401  (registers the ORM models with Base)

    Base.metadata.create_all(bind=engine)
