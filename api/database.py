"""
Database connection and session management for the fitness pledge API.
"""
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import SQLModel, Session

from config import get_settings

# Global variables for database connection
engine = None
SessionLocal = None


def init_database():
    """Initialize database connection."""
    global engine, SessionLocal
    
    settings = get_settings()
    
    # Create database engine
    engine = create_engine(
        settings.database_url,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        echo=settings.debug,
    )
    
    # Create session factory (SQLModel Session compatible with SQLAlchemy 2.x)
    SessionLocal = sessionmaker(bind=engine, class_=Session, autocommit=False, autoflush=False)
    
    # Create tables
    SQLModel.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Get database session."""
    if SessionLocal is None:
        raise RuntimeError("Database not initialized. Call init_database() first.")
    
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db_session() -> Session:
    """Get database session (non-generator version)."""
    global engine, SessionLocal

    # Lazy initialization - create connection if not exists
    if SessionLocal is None:
        init_database()

    return SessionLocal()
