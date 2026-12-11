"""SQLAlchemy 2.0 sync ma’lumotlar bazasi ulanishi va sessiya boshqaruvi."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    class_=Session,
)


class Base(DeclarativeBase):
    """Barcha ORM modellari meros oladigan asosiy klass."""


def get_db() -> Generator[Session, None, None]:
    """Har bir HTTP so‘rov uchun DB sessiyasini ochadi va yakunda yopadi."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
