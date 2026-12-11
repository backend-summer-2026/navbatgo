"""Rollar va "faqat o‘ziniki" ruxsatlar matritsasi testlari (`README.md` §14.1, BR-2, BR-3)."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import (
    ProviderCategory,
    Service,
    ServiceProvider,
    TimeSlot,
    User,
    UserRole,
)


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/v1/auth/me"),
        ("PATCH", "/api/v1/auth/me"),
        ("POST", "/api/v1/provider/profile"),
        ("GET", "/api/v1/provider/profile"),
        ("PATCH", "/api/v1/provider/profile"),
        ("GET", "/api/v1/provider/services"),
        ("POST", "/api/v1/provider/services"),
        ("PATCH", "/api/v1/provider/services/1"),
        ("DELETE", "/api/v1/provider/services/1"),
        ("GET", "/api/v1/provider/working-hours"),
        ("PUT", "/api/v1/provider/working-hours"),
        ("GET", "/api/v1/provider/slots"),
        ("POST", "/api/v1/provider/slots"),
        ("POST", "/api/v1/provider/slots/generate"),
        ("PATCH", "/api/v1/provider/slots/1"),
        ("DELETE", "/api/v1/provider/slots/1"),
        ("GET", "/api/v1/provider/appointments"),
        ("POST", "/api/v1/provider/appointments/1/confirm"),
        ("POST", "/api/v1/provider/appointments/1/cancel"),
        ("POST", "/api/v1/appointments"),
        ("GET", "/api/v1/appointments/my"),
        ("GET", "/api/v1/appointments/1"),
        ("POST", "/api/v1/appointments/1/cancel"),
    ],
)
def test_guest_cannot_access_protected_endpoints_returns_401(
    client: TestClient,
    method: str,
    path: str,
) -> None:
    """Tokensiz (mehmon) foydalanuvchi barcha himoyalangan endpointlarda `401` oladi."""
    response = client.request(method, path)
    assert response.status_code == 401


def test_guest_can_access_public_catalog_returns_200(
    client: TestClient,
    provider_profile: ServiceProvider,
    service: Service,
    available_slot: TimeSlot,
) -> None:
    """Mehmon (tokensiz) ochiq katalog endpointlarini bemalol ko‘ra oladi (`200`)."""
    assert client.get("/api/v1/providers").status_code == 200
    assert client.get(f"/api/v1/providers/{provider_profile.id}").status_code == 200
    assert client.get(f"/api/v1/providers/{provider_profile.id}/services").status_code == 200
    assert client.get(f"/api/v1/providers/{provider_profile.id}/slots").status_code == 200


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        (
            "POST",
            "/api/v1/provider/profile",
            {
                "business_name": "Fake",
                "category": "other",
                "address": "Toshkent",
                "phone_number": "+998901234567",
            },
        ),
        ("GET", "/api/v1/provider/profile", None),
        ("PATCH", "/api/v1/provider/profile", {"business_name": "New"}),
        ("GET", "/api/v1/provider/services", None),
        (
            "POST",
            "/api/v1/provider/services",
            {"name": "Xizmat", "price": 10000, "duration_minutes": 30},
        ),
        ("PATCH", "/api/v1/provider/services/1", {"price": 20000}),
        ("DELETE", "/api/v1/provider/services/1", None),
        ("GET", "/api/v1/provider/working-hours", None),
        ("PUT", "/api/v1/provider/working-hours", {"days": []}),
        ("GET", "/api/v1/provider/slots", None),
        (
            "POST",
            "/api/v1/provider/slots",
            {
                "start_at": "2030-01-01T10:00:00+05:00",
                "end_at": "2030-01-01T10:30:00+05:00",
            },
        ),
        (
            "POST",
            "/api/v1/provider/slots/generate",
            {"date_from": "2030-01-01", "date_to": "2030-01-02", "slot_minutes": 30},
        ),
        ("PATCH", "/api/v1/provider/slots/1", {"status": "blocked"}),
        ("DELETE", "/api/v1/provider/slots/1", None),
        ("GET", "/api/v1/provider/appointments", None),
        ("POST", "/api/v1/provider/appointments/1/confirm", None),
        ("POST", "/api/v1/provider/appointments/1/cancel", {"reason": "Sabab bor"}),
    ],
)
def test_client_cannot_access_provider_endpoints_returns_403(
    client: TestClient,
    client_user: User,
    auth_headers: Callable[[User], dict[str, str]],
    method: str,
    path: str,
    body: dict[str, object] | None,
) -> None:
    """`client` roli barcha `/provider/*` endpointlarida `403 Forbidden` oladi."""
    headers = auth_headers(client_user)
    response = client.request(method, path, headers=headers, json=body)
    assert response.status_code == 403


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("POST", "/api/v1/appointments", {"service_id": 1, "time_slot_id": 1}),
        ("GET", "/api/v1/appointments/my", None),
        ("GET", "/api/v1/appointments/1", None),
        ("POST", "/api/v1/appointments/1/cancel", {"reason": "Bekor"}),
    ],
)
def test_provider_cannot_access_client_appointment_endpoints_returns_403(
    client: TestClient,
    provider_user: User,
    auth_headers: Callable[[User], dict[str, str]],
    method: str,
    path: str,
    body: dict[str, object] | None,
) -> None:
    """`provider` roli mijozning `/appointments/*` endpointlarida `403 Forbidden` oladi."""
    headers = auth_headers(provider_user)
    response = client.request(method, path, headers=headers, json=body)
    assert response.status_code == 403


def test_ownership_isolation_provider_and_client_return_404(
    client: TestClient,
    db: Session,
    client_user: User,
    provider_profile: ServiceProvider,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """BR-2 va BR-3: begona xizmat, slot va navbatlarga `403` emas `404` qaytadi va ro‘yxatlarda ko‘rinmaydi."""
    # 1-mijoz 1-provider’da navbat band qiladi
    booked = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    )
    assert booked.status_code == 201
    appointment_id = booked.json()["id"]

    # 2-provider (begona usta)
    other_provider_user = User(
        email="other_perm_provider@example.com",
        hashed_password=hash_password("OtherProv123!"),
        full_name="Begona Usta",
        phone_number="+998905554433",
        role=UserRole.PROVIDER,
    )
    # 2-mijoz (begona mijoz)
    other_client_user = User(
        email="other_perm_client@example.com",
        hashed_password=hash_password("OtherClient123!"),
        full_name="Begona Mijoz",
        phone_number="+998906665544",
        role=UserRole.CLIENT,
    )
    db.add_all([other_provider_user, other_client_user])
    db.commit()
    db.refresh(other_provider_user)
    db.refresh(other_client_user)

    db.add(
        ServiceProvider(
            user_id=other_provider_user.id,
            business_name="Begona Ustaxona",
            category=ProviderCategory.REPAIR,
            address="Toshkent, Mirzo Ulug‘bek",
            phone_number="+998905554433",
        )
    )
    db.commit()

    other_p_headers = auth_headers(other_provider_user)
    other_c_headers = auth_headers(other_client_user)

    # BR-2: begona provider xizmat, slot va navbatlarni boshqara/ko‘ra olmaydi -> 404 / bo‘sh
    assert (
        client.patch(
            f"/api/v1/provider/services/{service.id}",
            headers=other_p_headers,
            json={"price": 50000},
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/v1/provider/services/{service.id}",
            headers=other_p_headers,
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/v1/provider/slots/{available_slot.id}",
            headers=other_p_headers,
            json={"status": "blocked"},
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/v1/provider/slots/{available_slot.id}",
            headers=other_p_headers,
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/provider/appointments/{appointment_id}/confirm",
            headers=other_p_headers,
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/provider/appointments/{appointment_id}/cancel",
            headers=other_p_headers,
            json={"reason": "Begona bekor qilish urinishi"},
        ).status_code
        == 404
    )
    assert client.get("/api/v1/provider/appointments", headers=other_p_headers).json()["total"] == 0

    # BR-3: begona mijoz navbatni ko‘ra va bekor qila olmaydi -> 404 / bo‘sh
    assert client.get(f"/api/v1/appointments/{appointment_id}", headers=other_c_headers).status_code == 404
    assert (
        client.post(
            f"/api/v1/appointments/{appointment_id}/cancel",
            headers=other_c_headers,
        ).status_code
        == 404
    )
    assert client.get("/api/v1/appointments/my", headers=other_c_headers).json()["total"] == 0
