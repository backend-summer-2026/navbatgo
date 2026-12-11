"""Provider profili, xizmatlar CRUD va haftalik ish vaqti (`/api/v1/provider/*`) testlari."""

from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import ProviderCategory, Service, ServiceProvider, User, UserRole


def _build_valid_week() -> list[dict[str, object]]:
    """Standart 7 kunlik ish vaqti (0–5 ish kuni, 6 dam olish) namunasini qaytaradi."""
    days: list[dict[str, object]] = [
        {"weekday": day, "start_time": "09:00", "end_time": "18:00", "is_day_off": False}
        for day in range(5)
    ]
    days.append({"weekday": 5, "start_time": "10:00", "end_time": "15:00", "is_day_off": False})
    days.append({"weekday": 6, "start_time": None, "end_time": None, "is_day_off": True})
    return days


def test_create_provider_profile_twice_returns_409(
    client: TestClient,
    provider_user: User,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Provider profili bir marta yaratiladi, ikkinchi urinish `409 profile_exists` qaytaradi."""
    headers = auth_headers(provider_user)
    payload = {
        "business_name": "Barber Aziz",
        "category": "barbershop",
        "description": "Erkaklar sartaroshxonasi.",
        "address": "Toshkent, Chilonzor 9-kvartal, 12-uy",
        "phone_number": "+998901112233",
    }

    first = client.post("/api/v1/provider/profile", headers=headers, json=payload)
    assert first.status_code == 201
    assert first.json()["user_id"] == provider_user.id
    assert first.json()["business_name"] == "Barber Aziz"

    second = client.post("/api/v1/provider/profile", headers=headers, json=payload)
    assert second.status_code == 409
    assert second.json()["code"] == "profile_exists"


def test_create_service_without_profile_returns_400(
    client: TestClient,
    provider_user: User,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Profil yaratmagan provider xizmat va ish vaqti qo‘sha olmaydi (`400 profile_required`, BR-17)."""
    headers = auth_headers(provider_user)
    service_payload = {
        "name": "Soch olish",
        "price": 80000,
        "duration_minutes": 30,
    }

    resp_service = client.post("/api/v1/provider/services", headers=headers, json=service_payload)
    assert resp_service.status_code == 400
    assert resp_service.json()["code"] == "profile_required"

    resp_wh = client.put(
        "/api/v1/provider/working-hours",
        headers=headers,
        json={"days": _build_valid_week()},
    )
    assert resp_wh.status_code == 400
    assert resp_wh.json()["code"] == "profile_required"


def test_client_cannot_call_provider_endpoint_returns_403(
    client: TestClient,
    client_user: User,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """`client` rolidagi foydalanuvchi provider endpointlarini chaqira olmaydi (`403`)."""
    headers = auth_headers(client_user)

    resp_profile = client.post(
        "/api/v1/provider/profile",
        headers=headers,
        json={
            "business_name": "Fake Shop",
            "category": "other",
            "address": "Toshkent",
            "phone_number": "+998901234567",
        },
    )
    assert resp_profile.status_code == 403

    assert client.get("/api/v1/provider/services", headers=headers).status_code == 403
    assert client.get("/api/v1/provider/working-hours", headers=headers).status_code == 403


def test_provider_cannot_edit_other_provider_service_returns_404(
    client: TestClient,
    db: Session,
    service: Service,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Begona provider’ning xizmatini tahrirlash va o‘chirish `404` qaytaradi (BR-2)."""
    other_user = User(
        email="other_provider@example.com",
        hashed_password=hash_password("OtherPass123!"),
        full_name="Boshqa Usta",
        phone_number="+998909998877",
        role=UserRole.PROVIDER,
    )
    db.add(other_user)
    db.commit()
    db.refresh(other_user)

    other_profile = ServiceProvider(
        user_id=other_user.id,
        business_name="PC Doctor",
        category=ProviderCategory.REPAIR,
        address="Toshkent, Yunusobod",
        phone_number="+998909998877",
    )
    db.add(other_profile)
    db.commit()

    headers = auth_headers(other_user)

    patch_resp = client.patch(
        f"/api/v1/provider/services/{service.id}",
        headers=headers,
        json={"price": 1000},
    )
    assert patch_resp.status_code == 404

    delete_resp = client.delete(
        f"/api/v1/provider/services/{service.id}",
        headers=headers,
    )
    assert delete_resp.status_code == 404


def test_working_hours_end_before_start_returns_422(
    client: TestClient,
    provider_user: User,
    provider_profile: ServiceProvider,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Ish vaqtida `end_time <= start_time` bo‘lsa `422` bilan rad etiladi (BR-16)."""
    headers = auth_headers(provider_user)

    week_before = _build_valid_week()
    week_before[0]["start_time"] = "18:00"
    week_before[0]["end_time"] = "09:00"
    resp_before = client.put(
        "/api/v1/provider/working-hours",
        headers=headers,
        json={"days": week_before},
    )
    assert resp_before.status_code == 422

    week_equal = _build_valid_week()
    week_equal[1]["start_time"] = "10:00"
    week_equal[1]["end_time"] = "10:00"
    resp_equal = client.put(
        "/api/v1/provider/working-hours",
        headers=headers,
        json={"days": week_equal},
    )
    assert resp_equal.status_code == 422


def test_provider_profile_get_and_patch_success(
    client: TestClient,
    provider_user: User,
    provider_profile: ServiceProvider,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Provider o‘z profilini ko‘rishi va qisman yangilashi mumkin."""
    headers = auth_headers(provider_user)

    get_resp = client.get("/api/v1/provider/profile", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == provider_profile.id

    patch_resp = client.patch(
        "/api/v1/provider/profile",
        headers=headers,
        json={"business_name": "Barber Aziz Pro", "is_active": False},
    )
    assert patch_resp.status_code == 200
    body = patch_resp.json()
    assert body["business_name"] == "Barber Aziz Pro"
    assert body["is_active"] is False


def test_provider_services_crud_and_inactive_visible_to_owner(
    client: TestClient,
    provider_user: User,
    provider_profile: ServiceProvider,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Provider xizmat qo‘shadi, nofaol qiladi (o‘z ro‘yxatida ko‘rinadi) va o‘chiradi."""
    headers = auth_headers(provider_user)

    create_resp = client.post(
        "/api/v1/provider/services",
        headers=headers,
        json={
            "name": "Soqol olish",
            "description": "Issiq sochiq bilan",
            "price": 50000,
            "duration_minutes": 20,
        },
    )
    assert create_resp.status_code == 201
    service_id = create_resp.json()["id"]

    patch_resp = client.patch(
        f"/api/v1/provider/services/{service_id}",
        headers=headers,
        json={"price": 60000, "is_active": False},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["price"] == 60000
    assert patch_resp.json()["is_active"] is False

    list_resp = client.get("/api/v1/provider/services", headers=headers)
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["id"] == service_id
    assert items[0]["is_active"] is False

    delete_resp = client.delete(f"/api/v1/provider/services/{service_id}", headers=headers)
    assert delete_resp.status_code == 204
    assert client.get("/api/v1/provider/services", headers=headers).json() == []


def test_service_validation_invalid_price_or_duration_returns_422(
    client: TestClient,
    provider_user: User,
    provider_profile: ServiceProvider,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Manfiy narx yoki `5..480` oralig‘idan tashqari davomiylik `422` qaytaradi."""
    headers = auth_headers(provider_user)

    bad_price = {"name": "Xizmat", "price": -100, "duration_minutes": 30}
    assert client.post("/api/v1/provider/services", headers=headers, json=bad_price).status_code == 422

    too_short = {"name": "Xizmat", "price": 10000, "duration_minutes": 4}
    assert client.post("/api/v1/provider/services", headers=headers, json=too_short).status_code == 422

    too_long = {"name": "Xizmat", "price": 10000, "duration_minutes": 481}
    assert client.post("/api/v1/provider/services", headers=headers, json=too_long).status_code == 422


def test_put_and_get_working_hours_upsert_and_validation(
    client: TestClient,
    provider_user: User,
    provider_profile: ServiceProvider,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """7 kunlik ish vaqti saqlanadi, qayta `PUT` da yangilanadi, noto‘g‘ri kunlar `422` beradi."""
    headers = auth_headers(provider_user)

    put_resp = client.put(
        "/api/v1/provider/working-hours",
        headers=headers,
        json={"days": _build_valid_week()},
    )
    assert put_resp.status_code == 200
    days = put_resp.json()
    assert len(days) == 7
    assert [d["weekday"] for d in days] == list(range(7))
    assert days[6]["is_day_off"] is True
    assert days[6]["start_time"] is None
    assert days[6]["end_time"] is None
    first_ids = [d["id"] for d in days]

    # Qayta PUT (upsert) mavjud yozuvlarni yangilaydi
    updated_week = _build_valid_week()
    updated_week[0]["start_time"] = "08:30"
    updated_week[0]["end_time"] = "17:30"
    put_again = client.put(
        "/api/v1/provider/working-hours",
        headers=headers,
        json={"days": updated_week},
    )
    assert put_again.status_code == 200
    updated_days = put_again.json()
    assert [d["id"] for d in updated_days] == first_ids
    assert updated_days[0]["start_time"] == "08:30:00"

    get_resp = client.get("/api/v1/provider/working-hours", headers=headers)
    assert get_resp.status_code == 200
    assert len(get_resp.json()) == 7

    # Takroriy weekday -> 422
    dup_week = _build_valid_week()
    dup_week[6]["weekday"] = 5
    assert (
        client.put("/api/v1/provider/working-hours", headers=headers, json={"days": dup_week}).status_code
        == 422
    )

    # Ish kunida vaqtlar yo‘q -> 422
    missing_time_week = _build_valid_week()
    missing_time_week[2]["start_time"] = None
    assert (
        client.put(
            "/api/v1/provider/working-hours",
            headers=headers,
            json={"days": missing_time_week},
        ).status_code
        == 422
    )
