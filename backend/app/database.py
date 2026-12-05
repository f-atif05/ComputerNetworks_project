"""SQLAlchemy engine and session factory (PostgreSQL only)."""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import DATABASE_URL

# connect_timeout keeps /health fast when PostgreSQL is stopped.
# pool_pre_ping drops dead connections so the app recovers when PostgreSQL restarts.
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 3},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()