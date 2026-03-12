"""
Database connection and session management for the Leak Analyzer system.
Uses SQLAlchemy with SQLite (zero-config) or PostgreSQL.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

load_dotenv()

# Default to SQLite for zero-setup operation; set DATABASE_URL env var for PostgreSQL
_default_db = "sqlite:///" + str(Path(__file__).parent / "leak_analyzer.db")
DATABASE_URL = os.getenv("DATABASE_URL", _default_db)

# SQLite needs connect_args for thread safety with FastAPI
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True, connect_args=connect_args)

# Enable WAL mode for better concurrent performance with SQLite
if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Dependency that provides a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create all tables in the database."""
    from models import Sensor, SensorReading, Alert  # noqa: F401
    Base.metadata.create_all(bind=engine)
