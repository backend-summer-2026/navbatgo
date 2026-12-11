"""Pytest test muhiti, PostgreSQL test bazasi va qayta ishlatiladigan fixture’lar."""

from collections.abc import Callable, Generator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token, hash_password
from app.core.time import get_utc_now
from app.main import app
from app.models import (
    Base,
    ProviderCategory,
    Service,
    ServiceProvider,
    SlotStatus,
    TimeSlot,
    User,
    UserRole,
)
from app.notifications import telegram as telegram_notifications

if not settings.TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL muhit o‘zgaruvchisi belgilanmagan.")
if settings.TEST_DATABASE_URL == settings.DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL asosiy DATABASE_URL bilan bir xil bo‘lishi mumkin emas.")

test_engine = create_engine(settings.TEST_DATABASE_URL, pool_pre_ping=True)
TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, class_=Session)


@pytest.fixture(scope="session", autouse=True)
def prepare_test_database() -> Generator[None, None, None]:
    """Test sessiyasi boshida jadvallarni yaratadi va yakunda tozalaydi."""
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture(autouse=True)
def mock_telegram_notifications(monkeypatch: pytest.MonkeyPatch) -> None:
    """Testlarda Telegram background task’lari test DB’da ishlashi va real HTTP yubormasligini ta’minlaydi."""
    monkeypatch.setattr(telegram_notifications, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(telegram_notifications, "send_message", lambda chat_id, text: True)


@pytest.fixture()
def db() -> Generator[Session, None, None]:
    """Har bir test uchun alohida sessiya beradi va yakunda jadvallarni tozalaydi."""
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        table_names = [table.name for table in reversed(Base.metadata.sorted_tables)]
        if table_names:
            quoted = ", ".join(f'"{name}"' for name in table_names)
            with test_engine.begin() as conn:
                conn.execute(text(f"TRUNCATE TABLE {quoted} RESTART IDENTITY CASCADE"))


@pytest.fixture()
def client(db: Session) -> Generator[TestClient, None, None]:
    """`get_db` dependency’sini test bazasiga yo‘naltirgan FastAPI `TestClient` qaytaradi."""

    def override_get_db() -> Generator[Session, None, None]:
        request_db = TestingSessionLocal()
        try:
            yield request_db
        finally:
            request_db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def client_user(db: Session) -> User:
    """Testlar uchun standart `client` rolidagi foydalanuvchi yaratadi."""
    user = User(
        email="client@example.com",
        hashed_password=hash_password("ClientPass123!"),
        full_name="Aziz Karimov",
        phone_number="+998901234567",
        role=UserRole.CLIENT,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture()
def provider_user(db: Session) -> User:
    """Testlar uchun standart `provider` rolidagi foydalanuvchi yaratadi."""
    user = User(
        email="provider@example.com",
        hashed_password=hash_password("ProviderPass123!"),
        full_name="Sardor Usta",
        phone_number="+998901112233",
        role=UserRole.PROVIDER,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture()
def provider_profile(db: Session, provider_user: User) -> ServiceProvider:
    """Testlar uchun `provider_user` ga tegishli standart `ServiceProvider` profilini yaratadi."""
    profile = ServiceProvider(
        user_id=provider_user.id,
        business_name="Barber Aziz",
        category=ProviderCategory.BARBERSHOP,
        description="Erkaklar sartaroshxonasi.",
        address="Toshkent, Chilonzor 9-kvartal, 12-uy",
        phone_number="+998901112233",
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


@pytest.fixture()
def service(db: Session, provider_profile: ServiceProvider) -> Service:
    """Testlar uchun `provider_profile` ga tegishli standart faol `Service` yaratadi."""
    svc = Service(
        provider_id=provider_profile.id,
        name="Soch olish",
        description="Klassik soch turmagi",
        price=80000,
        duration_minutes=30,
    )
    db.add(svc)
    db.commit()
    db.refresh(svc)
    return svc


@pytest.fixture()
def available_slot(db: Session, provider_profile: ServiceProvider) -> TimeSlot:
    """Testlar uchun kelajakdagi 30 daqiqalik bo‘sh (`available`) slot yaratadi."""
    start_at = (get_utc_now() + timedelta(days=2)).replace(minute=0, second=0, microsecond=0)
    slot = TimeSlot(
        provider_id=provider_profile.id,
        start_at=start_at,
        end_at=start_at + timedelta(minutes=30),
        status=SlotStatus.AVAILABLE,
    )
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return slot


@pytest.fixture()
def auth_headers() -> Callable[[User], dict[str, str]]:
    """Berilgan foydalanuvchi uchun Bearer Authorization sarlavhasini yaratuvchi fabrika."""

    def _build(user: User) -> dict[str, str]:
        token = create_access_token(user.id)
        return {"Authorization": f"Bearer {token}"}

    return _build
