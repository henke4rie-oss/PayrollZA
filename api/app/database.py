from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from api.app.config import settings


# Base class for SQLAlchemy ORM models
class Base(DeclarativeBase):
    pass


# Configure SQLAlchemy engine
# Set pool_pre_ping=True to verify connections before handing them out
engine: Engine | None = None
SessionLocal: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    global engine, SessionLocal
    if engine is None:
        engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            echo=False,
        )
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return engine


def get_session_factory() -> sessionmaker[Session]:
    get_engine()
    if SessionLocal is None:  # get_engine() always sets it; this narrows the type.
        raise RuntimeError("Database session factory was not initialised")
    return SessionLocal


# Dependency for database sessions in FastAPI routes
def get_db() -> Iterator[Session]:
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


# Health check helper that pings the database with a fast SELECT 1 query
def check_database_health() -> str:
    try:
        eng = get_engine()
        with eng.connect() as connection:
            connection.execute(text("SELECT 1"))
        return "healthy"
    except (SQLAlchemyError, OSError, RuntimeError):
        return "disconnected"
