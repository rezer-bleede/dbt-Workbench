from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import get_settings

settings = get_settings()

# Parallel UI requests (and the scheduler tick) share this pool; the SQLAlchemy
# defaults (5 + 10 overflow) exhaust under e2e load, and idle PostgreSQL
# connections can go stale. Recycle them and leave headroom for concurrency.
engine = create_engine(
    settings.database_url,
    pool_size=20,
    max_overflow=20,
    pool_pre_ping=True,
    pool_recycle=1800,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
