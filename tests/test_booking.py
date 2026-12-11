"""Navbat band qilish, status o‘tishlari va bekor qilish (BR-1, BR-4…BR-12, BR-15) testlari."""

from collections.abc import Callable
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.core.time import get_timezone, get_utc_now
from app.models import (
    Appointment,
    AppointmentStatus,
    ProviderCategory,
    Service,
    ServiceProvider,
    SlotStatus,
    TimeSlot,
    User,
    UserRole,
)
from app.services import booking_service
from tests.conftest import test_engine


def _create_second_client(db: Session) -> User:
    """Ikkinchi mijozni yaratadi."""
    user = User(
        email="client2@example.com",
        hashed_password=hash_password("Client2Pass123!"),
        full_name="Bobur Aliyev",
        phone_number="+998909991122",
        role=UserRole.CLIENT,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _create_other_provider_service(db: Session) -> Service:
    """Boshqa provider va uning faol xizmatini yaratadi."""
    other_user = User(
        email="other_booking_provider@example.com",
        hashed_password=hash_password("OtherProv123!"),
        full_name="Boshqa Usta",
        phone_number="+998908887766",
        role=UserRole.PROVIDER,
    )
    db.add(other_user)
    db.commit()
    db.refresh(other_user)

    other_provider = ServiceProvider(
        user_id=other_user.id,
        business_name="PC Doctor",
        category=ProviderCategory.REPAIR,
        address="Toshkent, Yunusobod",
        phone_number="+998908887766",
    )
    db.add(other_provider)
    db.commit()
    db.refresh(other_provider)

    other_service = Service(
        provider_id=other_provider.id,
        name="Noutbuk tozalash",
        price=120000,
        duration_minutes=30,
        is_active=True,
    )
    db.add(other_service)
    db.commit()
    db.refresh(other_service)
    return other_service


def test_book_available_slot_returns_201_and_marks_booked(
    client: TestClient,
    db: Session,
    client_user: User,
    provider_profile: ServiceProvider,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Mijoz bo‘sh slotni band qiladi (`201`, `status=pending`) va slot `booked` bo‘ladi."""
    resp = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={
            "service_id": service.id,
            "time_slot_id": available_slot.id,
            "note": "Soqolni ham to‘g‘rilab bersangiz",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "pending"
    assert body["service_name"] == service.name
    assert body["price"] == service.price
    assert body["note"] == "Soqolni ham to‘g‘rilab bersangiz"
    assert body["provider"]["id"] == provider_profile.id
    assert body["provider"]["business_name"] == provider_profile.business_name

    db.expire_all()
    updated_slot = db.get(TimeSlot, available_slot.id)
    assert updated_slot is not None
    assert updated_slot.status == SlotStatus.BOOKED


def test_book_already_booked_slot_returns_409(
    client: TestClient,
    db: Session,
    client_user: User,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Band qilingan slotni ikkinchi mijoz band qila olmaydi (`409 slot_not_available`, BR-1)."""
    first = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    )
    assert first.status_code == 201

    second_client = _create_second_client(db)
    second = client.post(
        "/api/v1/appointments",
        headers=auth_headers(second_client),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    )
    assert second.status_code == 409
    assert second.json()["code"] == "slot_not_available"


def test_booked_slot_hidden_from_public_slots(
    client: TestClient,
    client_user: User,
    provider_profile: ServiceProvider,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Band qilingan slot ochiq slotlar ro‘yxatida ko‘rinmaydi (BR-4)."""
    before = client.get(f"/api/v1/providers/{provider_profile.id}/slots").json()
    assert [item["id"] for item in before] == [available_slot.id]

    book_resp = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    )
    assert book_resp.status_code == 201

    after = client.get(f"/api/v1/providers/{provider_profile.id}/slots").json()
    assert after == []


def test_book_past_slot_returns_400(
    client: TestClient,
    db: Session,
    client_user: User,
    provider_profile: ServiceProvider,
    service: Service,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """O‘tgan yoki boshlanib ketgan slotni band qilib bo‘lmaydi (`400 slot_in_past`, BR-6)."""
    past_start = get_utc_now() - timedelta(hours=2)
    past_slot = TimeSlot(
        provider_id=provider_profile.id,
        start_at=past_start,
        end_at=past_start + timedelta(minutes=30),
        status=SlotStatus.AVAILABLE,
    )
    db.add(past_slot)
    db.commit()
    db.refresh(past_slot)

    resp = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": service.id, "time_slot_id": past_slot.id},
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "slot_in_past"


def test_book_slot_with_other_provider_service_returns_400(
    client: TestClient,
    db: Session,
    client_user: User,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Boshqa provider’ning xizmati bilan slotni band qilib bo‘lmaydi (`400 slot_service_mismatch`, BR-7)."""
    other_service = _create_other_provider_service(db)

    resp = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": other_service.id, "time_slot_id": available_slot.id},
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "slot_service_mismatch"


def test_book_inactive_service_returns_400(
    client: TestClient,
    db: Session,
    client_user: User,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Nofaol (`is_active=False`) xizmatni band qilib bo‘lmaydi (`400 service_inactive`, BR-9)."""
    service.is_active = False
    db.commit()

    resp = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "service_inactive"


def test_book_service_too_long_returns_400(
    client: TestClient,
    db: Session,
    client_user: User,
    provider_profile: ServiceProvider,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Xizmat davomiyligi slot davomiyligidan katta bo‘lsa `400 service_too_long` (BR-8)."""
    long_service = Service(
        provider_id=provider_profile.id,
        name="Murakkab parvarish",
        price=200000,
        duration_minutes=60,
        is_active=True,
    )
    db.add(long_service)
    db.commit()
    db.refresh(long_service)

    resp = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": long_service.id, "time_slot_id": available_slot.id},
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "service_too_long"


def test_appointment_preserves_service_name_and_price_snapshot(
    client: TestClient,
    client_user: User,
    provider_user: User,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Xizmat nomi va narxi keyin o‘zgarsa ham navbatdagi nusxa o‘zgarmaydi (BR-12)."""
    book_resp = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    )
    assert book_resp.status_code == 201
    appointment_id = book_resp.json()["id"]

    patch_resp = client.patch(
        f"/api/v1/provider/services/{service.id}",
        headers=auth_headers(provider_user),
        json={"name": "VIP Soch olish", "price": 150000},
    )
    assert patch_resp.status_code == 200

    detail = client.get(
        f"/api/v1/appointments/{appointment_id}",
        headers=auth_headers(client_user),
    )
    assert detail.status_code == 200
    assert detail.json()["service_name"] == "Soch olish"
    assert detail.json()["price"] == 80000


def test_provider_cannot_book_appointment_returns_403(
    client: TestClient,
    provider_user: User,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Provider rolidagi foydalanuvchi navbat band qila olmaydi (`403`)."""
    resp = client.post(
        "/api/v1/appointments",
        headers=auth_headers(provider_user),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    )
    assert resp.status_code == 403


def test_book_blocked_or_missing_slot_and_missing_service(
    client: TestClient,
    db: Session,
    client_user: User,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Bloklangan slot `409 slot_not_available`, topilmagan slot `404 slot_not_found`, yo‘q xizmat `404`."""
    headers = auth_headers(client_user)

    available_slot.status = SlotStatus.BLOCKED
    db.commit()
    resp_blocked = client.post(
        "/api/v1/appointments",
        headers=headers,
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    )
    assert resp_blocked.status_code == 409
    assert resp_blocked.json()["code"] == "slot_not_available"

    resp_no_slot = client.post(
        "/api/v1/appointments",
        headers=headers,
        json={"service_id": service.id, "time_slot_id": 999999},
    )
    assert resp_no_slot.status_code == 404
    assert resp_no_slot.json()["code"] == "slot_not_found"

    resp_no_service = client.post(
        "/api/v1/appointments",
        headers=headers,
        json={"service_id": 999999, "time_slot_id": available_slot.id},
    )
    assert resp_no_service.status_code == 404


def test_provider_confirms_pending_appointment(
    client: TestClient,
    client_user: User,
    provider_user: User,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Provider o‘zining `pending` navbatini `confirmed` holatiga o‘tkazadi."""
    booked = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    ).json()

    resp = client.post(
        f"/api/v1/provider/appointments/{booked['id']}/confirm",
        headers=auth_headers(provider_user),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "confirmed"
    assert body["confirmed_at"] is not None
    assert body["client"]["id"] == client_user.id


def test_confirm_cancelled_appointment_returns_409(
    client: TestClient,
    client_user: User,
    provider_user: User,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """`cancelled` navbatni tasdiqlash `409 invalid_status_transition` qaytaradi (BR-11)."""
    booked = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    ).json()

    cancel_resp = client.post(
        f"/api/v1/appointments/{booked['id']}/cancel",
        headers=auth_headers(client_user),
    )
    assert cancel_resp.status_code == 200

    confirm_resp = client.post(
        f"/api/v1/provider/appointments/{booked['id']}/confirm",
        headers=auth_headers(provider_user),
    )
    assert confirm_resp.status_code == 409
    assert confirm_resp.json()["code"] == "invalid_status_transition"


def test_client_cancels_appointment_releases_future_slot(
    client: TestClient,
    db: Session,
    client_user: User,
    provider_profile: ServiceProvider,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Mijoz navbatni bekor qilganda kelajakdagi slot yana `available` bo‘ladi (BR-10)."""
    booked = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    ).json()

    resp = client.post(
        f"/api/v1/appointments/{booked['id']}/cancel",
        headers=auth_headers(client_user),
        json={"reason": "Rejalarim o‘zgardi"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "cancelled"
    assert body["cancelled_by"] == "client"
    assert body["cancel_reason"] == "Rejalarim o‘zgardi"
    assert body["cancelled_at"] is not None

    db.expire_all()
    slot_after = db.get(TimeSlot, available_slot.id)
    assert slot_after is not None
    assert slot_after.status == SlotStatus.AVAILABLE

    # Ochiq katalogda ham yana ko‘rinadi
    public_slots = client.get(f"/api/v1/providers/{provider_profile.id}/slots").json()
    assert [item["id"] for item in public_slots] == [available_slot.id]


def test_client_cannot_cancel_other_client_appointment_returns_404(
    client: TestClient,
    db: Session,
    client_user: User,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Mijoz boshqa mijozning navbatini bekor qila olmaydi (`404`, BR-3)."""
    booked = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    ).json()

    other_client = _create_second_client(db)
    resp = client.post(
        f"/api/v1/appointments/{booked['id']}/cancel",
        headers=auth_headers(other_client),
    )
    assert resp.status_code == 404


def test_cancelled_appointment_remains_in_history(
    client: TestClient,
    client_user: User,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Bekor qilingan navbat bazadan o‘chirilmaydi va `GET /appointments/my?status=cancelled` da qoladi (BR-5)."""
    headers = auth_headers(client_user)
    booked = client.post(
        "/api/v1/appointments",
        headers=headers,
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    ).json()

    assert client.post(f"/api/v1/appointments/{booked['id']}/cancel", headers=headers).status_code == 200

    history = client.get("/api/v1/appointments/my?status=cancelled", headers=headers)
    assert history.status_code == 200
    body = history.json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == booked["id"]
    assert body["items"][0]["status"] == "cancelled"


def test_slot_can_be_rebooked_after_cancellation(
    client: TestClient,
    db: Session,
    client_user: User,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Bekor qilingandan keyin aynan o‘sha slotni boshqa mijoz qayta band qila oladi (partial unique index isboti)."""
    first_headers = auth_headers(client_user)
    first = client.post(
        "/api/v1/appointments",
        headers=first_headers,
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    ).json()
    assert client.post(f"/api/v1/appointments/{first['id']}/cancel", headers=first_headers).status_code == 200

    second_client = _create_second_client(db)
    rebook = client.post(
        "/api/v1/appointments",
        headers=auth_headers(second_client),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    )
    assert rebook.status_code == 201
    assert rebook.json()["id"] != first["id"]
    assert rebook.json()["status"] == "pending"


def test_provider_cancel_requires_reason_and_releases_slot(
    client: TestClient,
    db: Session,
    client_user: User,
    provider_user: User,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Provider bekor qilganda `reason` majburiy (3–500 belgi) va kelajak slot yana `available` bo‘ladi."""
    booked = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    ).json()
    p_headers = auth_headers(provider_user)

    # Sababsiz yoki juda qisqa sabab -> 422
    assert (
        client.post(f"/api/v1/provider/appointments/{booked['id']}/cancel", headers=p_headers, json={}).status_code
        == 422
    )
    assert (
        client.post(
            f"/api/v1/provider/appointments/{booked['id']}/cancel",
            headers=p_headers,
            json={"reason": "ok"},
        ).status_code
        == 422
    )

    resp = client.post(
        f"/api/v1/provider/appointments/{booked['id']}/cancel",
        headers=p_headers,
        json={"reason": "Kasal bo‘lib qoldim, boshqa kunga yoziling."},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "cancelled"
    assert body["cancelled_by"] == "provider"
    assert body["cancel_reason"] == "Kasal bo‘lib qoldim, boshqa kunga yoziling."

    db.expire_all()
    slot_after = db.get(TimeSlot, available_slot.id)
    assert slot_after is not None
    assert slot_after.status == SlotStatus.AVAILABLE


def test_cannot_confirm_or_cancel_started_appointment_returns_400(
    client: TestClient,
    client_user: User,
    provider_user: User,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Uchrashuv vaqti boshlangandan keyin tasdiqlash ham, bekor qilish ham `400 appointment_started` qaytaradi."""
    booked = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    ).json()

    after_start = available_slot.start_at + timedelta(minutes=5)
    monkeypatch.setattr(booking_service, "get_utc_now", lambda: after_start)

    conf = client.post(
        f"/api/v1/provider/appointments/{booked['id']}/confirm",
        headers=auth_headers(provider_user),
    )
    assert conf.status_code == 400
    assert conf.json()["code"] == "appointment_started"

    client_canc = client.post(
        f"/api/v1/appointments/{booked['id']}/cancel",
        headers=auth_headers(client_user),
    )
    assert client_canc.status_code == 400
    assert client_canc.json()["code"] == "appointment_started"

    prov_canc = client.post(
        f"/api/v1/provider/appointments/{booked['id']}/cancel",
        headers=auth_headers(provider_user),
        json={"reason": "Kech qolib bekor qilish"},
    )
    assert prov_canc.status_code == 400
    assert prov_canc.json()["code"] == "appointment_started"


def test_delete_service_with_appointments_returns_409(
    client: TestClient,
    client_user: User,
    provider_user: User,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Navbati bor xizmatni o‘chirib bo‘lmaydi (`409 service_has_appointments`, BR-15), faqat nofaol qilinadi."""
    assert (
        client.post(
            "/api/v1/appointments",
            headers=auth_headers(client_user),
            json={"service_id": service.id, "time_slot_id": available_slot.id},
        ).status_code
        == 201
    )

    p_headers = auth_headers(provider_user)
    del_resp = client.delete(f"/api/v1/provider/services/{service.id}", headers=p_headers)
    assert del_resp.status_code == 409
    assert del_resp.json()["code"] == "service_has_appointments"

    deactivate = client.patch(
        f"/api/v1/provider/services/{service.id}",
        headers=p_headers,
        json={"is_active": False},
    )
    assert deactivate.status_code == 200
    assert deactivate.json()["is_active"] is False


def test_list_provider_appointments_filters_by_status_and_date(
    client: TestClient,
    client_user: User,
    provider_user: User,
    service: Service,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Provider navbatlar ro‘yxati `?status=` va `?date=` (Toshkent vaqti) bilan to‘g‘ri filtrlanadi."""
    booked = client.post(
        "/api/v1/appointments",
        headers=auth_headers(client_user),
        json={"service_id": service.id, "time_slot_id": available_slot.id},
    ).json()

    p_headers = auth_headers(provider_user)
    local_day = available_slot.start_at.astimezone(get_timezone()).date()

    res_match = client.get(
        f"/api/v1/provider/appointments?date={local_day.isoformat()}&status=pending",
        headers=p_headers,
    )
    assert res_match.status_code == 200
    assert res_match.json()["total"] == 1
    assert res_match.json()["items"][0]["id"] == booked["id"]

    other_day = (local_day + timedelta(days=1)).isoformat()
    res_other = client.get(
        f"/api/v1/provider/appointments?date={other_day}",
        headers=p_headers,
    )
    assert res_other.status_code == 200
    assert res_other.json()["total"] == 0


def test_appointment_lists_do_not_trigger_n_plus_one_queries(
    client: TestClient,
    db: Session,
    client_user: User,
    provider_user: User,
    provider_profile: ServiceProvider,
    service: Service,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """10 ta navbat ro‘yxatida `joinedload` sabab SQL so‘rovlar soni O(1) qoladi (N+1 yo‘q, §28.3)."""
    base_start = (get_utc_now() + timedelta(days=4)).replace(minute=0, second=0, microsecond=0)
    slots = [
        TimeSlot(
            provider_id=provider_profile.id,
            start_at=base_start + timedelta(hours=idx),
            end_at=base_start + timedelta(hours=idx, minutes=30),
            status=SlotStatus.BOOKED,
        )
        for idx in range(10)
    ]
    db.add_all(slots)
    db.commit()

    appointments = [
        Appointment(
            client_id=client_user.id,
            provider_id=provider_profile.id,
            service_id=service.id,
            time_slot_id=slot.id,
            service_name=service.name,
            price=service.price,
            status=AppointmentStatus.PENDING,
        )
        for slot in slots
    ]
    db.add_all(appointments)
    db.commit()

    c_headers = auth_headers(client_user)
    p_headers = auth_headers(provider_user)

    executed_sql: list[str] = []

    def count_queries(_conn, _cursor, statement, _parameters, _context, _executemany) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            executed_sql.append(statement)

    event.listen(test_engine, "before_cursor_execute", count_queries)
    try:
        # 1. Mijoz ro‘yxati: user + count + joinedload = ko‘pi bilan 3 ta SELECT
        executed_sql.clear()
        client_resp = client.get("/api/v1/appointments/my", headers=c_headers)
        assert client_resp.status_code == 200
        assert client_resp.json()["total"] == 10
        assert len(client_resp.json()["items"]) == 10
        assert len(executed_sql) <= 3, f"N+1 aniqlandi (client): {len(executed_sql)} ta SELECT"

        # 2. Provider ro‘yxati: user + provider + count + joinedload = ko‘pi bilan 4 ta SELECT
        executed_sql.clear()
        provider_resp = client.get(
            "/api/v1/provider/appointments",
            headers=p_headers,
        )
        assert provider_resp.status_code == 200
        assert provider_resp.json()["total"] == 10
        assert len(provider_resp.json()["items"]) == 10
        assert len(executed_sql) <= 4, f"N+1 aniqlandi (provider): {len(executed_sql)} ta SELECT"
    finally:
        event.remove(test_engine, "before_cursor_execute", count_queries)
