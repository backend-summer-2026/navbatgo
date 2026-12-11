"""Vaqt slotlari (BR-13, BR-14, §7.4 generatsiya) va ochiq katalog (BR-4, BR-8) testlari."""

from collections.abc import Callable
from datetime import date, datetime, time, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.core.time import get_local_now, get_timezone, get_utc_now
from app.models import (
    ProviderCategory,
    Service,
    ServiceProvider,
    SlotStatus,
    TimeSlot,
    User,
    UserRole,
    WorkingHours,
)
from app.services import slot_service


def _next_future_weekday(target_weekday: int, min_days_ahead: int = 5) -> date:
    """Kelajakdagi aniq hafta kuni sanasini dinamik hisoblaydi (sana hardcode qilinmaydi)."""
    candidate = (get_local_now() + timedelta(days=min_days_ahead)).date()
    while candidate.weekday() != target_weekday:
        candidate += timedelta(days=1)
    return candidate


def _seed_monday_work_tuesday_off(db: Session, provider: ServiceProvider) -> None:
    """Dushanba 09:00–18:00 ish kuni, Seshanba dam olish kuni sifatida saqlaydi."""
    db.add_all(
        [
            WorkingHours(
                provider_id=provider.id,
                weekday=0,
                start_time=time(9, 0),
                end_time=time(18, 0),
                is_day_off=False,
            ),
            WorkingHours(
                provider_id=provider.id,
                weekday=1,
                start_time=None,
                end_time=None,
                is_day_off=True,
            ),
        ]
    )
    db.commit()


def test_generate_slots_creates_expected_count(
    client: TestClient,
    db: Session,
    provider_user: User,
    provider_profile: ServiceProvider,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Generatsiya ish vaqtiga mos (09:00–18:00, 30 daqiqa → 18 ta) va to‘g‘ri timezone’da slot yaratadi."""
    _seed_monday_work_tuesday_off(db, provider_profile)
    monday = _next_future_weekday(0)
    headers = auth_headers(provider_user)

    resp = client.post(
        "/api/v1/provider/slots/generate",
        headers=headers,
        json={
            "date_from": monday.isoformat(),
            "date_to": monday.isoformat(),
            "slot_minutes": 30,
        },
    )
    assert resp.status_code == 201
    assert resp.json() == {"created": 18, "skipped": 0}

    listed = client.get(
        f"/api/v1/provider/slots?date_from={monday.isoformat()}&date_to={monday.isoformat()}",
        headers=headers,
    )
    assert listed.status_code == 200
    slots = listed.json()
    assert len(slots) == 18

    tz = get_timezone()
    first_local = datetime.fromisoformat(slots[0]["start_at"]).astimezone(tz)
    last_local_end = datetime.fromisoformat(slots[-1]["end_at"]).astimezone(tz)
    assert (first_local.hour, first_local.minute) == (9, 0)
    assert (last_local_end.hour, last_local_end.minute) == (18, 0)


def test_generate_slots_skips_day_off(
    client: TestClient,
    db: Session,
    provider_user: User,
    provider_profile: ServiceProvider,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Dam olish kunida (`is_day_off=True`) birorta ham slot yaratilmaydi."""
    _seed_monday_work_tuesday_off(db, provider_profile)
    tuesday = _next_future_weekday(1)
    headers = auth_headers(provider_user)

    resp = client.post(
        "/api/v1/provider/slots/generate",
        headers=headers,
        json={
            "date_from": tuesday.isoformat(),
            "date_to": tuesday.isoformat(),
            "slot_minutes": 30,
        },
    )
    assert resp.status_code == 201
    assert resp.json() == {"created": 0, "skipped": 0}


def test_generate_slots_is_idempotent(
    client: TestClient,
    db: Session,
    provider_user: User,
    provider_profile: ServiceProvider,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Generatsiyani qayta chaqirish takroriy slot yaratmaydi (`created == 0`)."""
    _seed_monday_work_tuesday_off(db, provider_profile)
    monday = _next_future_weekday(0)
    headers = auth_headers(provider_user)
    payload = {
        "date_from": monday.isoformat(),
        "date_to": (monday + timedelta(days=1)).isoformat(),
        "slot_minutes": 30,
    }

    first = client.post("/api/v1/provider/slots/generate", headers=headers, json=payload)
    assert first.status_code == 201
    assert first.json() == {"created": 18, "skipped": 0}

    second = client.post("/api/v1/provider/slots/generate", headers=headers, json=payload)
    assert second.status_code == 201
    assert second.json() == {"created": 0, "skipped": 18}


def test_create_overlapping_slot_returns_409(
    client: TestClient,
    provider_user: User,
    provider_profile: ServiceProvider,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """Kesishadigan slot `409 slot_overlap` qaytaradi, qo‘shni slot esa `201` yaratiladi (BR-13)."""
    headers = auth_headers(provider_user)
    tz = get_timezone()
    day = _next_future_weekday(2)
    t_start = datetime.combine(day, time(10, 0), tzinfo=tz)

    created = client.post(
        "/api/v1/provider/slots",
        headers=headers,
        json={
            "start_at": t_start.isoformat(),
            "end_at": (t_start + timedelta(minutes=30)).isoformat(),
        },
    )
    assert created.status_code == 201

    overlap = client.post(
        "/api/v1/provider/slots",
        headers=headers,
        json={
            "start_at": (t_start + timedelta(minutes=15)).isoformat(),
            "end_at": (t_start + timedelta(minutes=45)).isoformat(),
        },
    )
    assert overlap.status_code == 409
    assert overlap.json()["code"] == "slot_overlap"

    # Qo‘shni slot (10:30–11:00) kesishmaydi
    adjacent = client.post(
        "/api/v1/provider/slots",
        headers=headers,
        json={
            "start_at": (t_start + timedelta(minutes=30)).isoformat(),
            "end_at": (t_start + timedelta(minutes=60)).isoformat(),
        },
    )
    assert adjacent.status_code == 201


def test_delete_booked_slot_returns_409(
    client: TestClient,
    db: Session,
    provider_user: User,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """`booked` slotni o‘chirib ham, bloklab ham bo‘lmaydi (`409 slot_booked`, BR-14)."""
    available_slot.status = SlotStatus.BOOKED
    db.commit()

    headers = auth_headers(provider_user)

    delete_resp = client.delete(f"/api/v1/provider/slots/{available_slot.id}", headers=headers)
    assert delete_resp.status_code == 409
    assert delete_resp.json()["code"] == "slot_booked"

    block_resp = client.patch(
        f"/api/v1/provider/slots/{available_slot.id}",
        headers=headers,
        json={"status": "blocked"},
    )
    assert block_resp.status_code == 409
    assert block_resp.json()["code"] == "slot_booked"


def test_generate_slots_skips_past_hours_and_validates_range(
    client: TestClient,
    db: Session,
    provider_user: User,
    provider_profile: ServiceProvider,
    auth_headers: Callable[[User], dict[str, str]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """O‘tgan soatlar `skipped` ga tushadi va 30 kundan katta oraliq `422` qaytaradi."""
    _seed_monday_work_tuesday_off(db, provider_profile)
    monday = _next_future_weekday(0)
    tz = get_timezone()
    # Hozirgi vaqtni dushanba 12:00 Toshkent vaqtiga sozlaymiz:
    # 09:00..12:00 (6 ta) o‘tgan + 12:00..12:30 (start <= now, 1 ta) = 7 ta skipped, 11 ta created
    fake_now = datetime.combine(monday, time(12, 0), tzinfo=tz)
    monkeypatch.setattr(slot_service, "get_utc_now", lambda: fake_now)

    headers = auth_headers(provider_user)
    resp = client.post(
        "/api/v1/provider/slots/generate",
        headers=headers,
        json={
            "date_from": monday.isoformat(),
            "date_to": monday.isoformat(),
            "slot_minutes": 30,
        },
    )
    assert resp.status_code == 201
    assert resp.json() == {"created": 11, "skipped": 7}

    # 31 kunlik oraliq -> 422
    too_wide = client.post(
        "/api/v1/provider/slots/generate",
        headers=headers,
        json={
            "date_from": monday.isoformat(),
            "date_to": (monday + timedelta(days=31)).isoformat(),
            "slot_minutes": 30,
        },
    )
    assert too_wide.status_code == 422


def test_manual_slot_validation_block_unblock_and_foreign_404(
    client: TestClient,
    db: Session,
    provider_user: User,
    available_slot: TimeSlot,
    auth_headers: Callable[[User], dict[str, str]],
) -> None:
    """O‘tgan slot `400 slot_in_past`, naive `422`, bloklash/ochish va begona slot `404` tekshiruvi."""
    headers = auth_headers(provider_user)
    tz = get_timezone()

    # O‘tgan slot -> 400 slot_in_past
    past_start = get_utc_now() - timedelta(hours=2)
    resp_past = client.post(
        "/api/v1/provider/slots",
        headers=headers,
        json={
            "start_at": past_start.isoformat(),
            "end_at": (past_start + timedelta(minutes=30)).isoformat(),
        },
    )
    assert resp_past.status_code == 400
    assert resp_past.json()["code"] == "slot_in_past"

    # Naive datetime -> 422
    future_naive = datetime.combine(_next_future_weekday(3), time(11, 0))
    resp_naive = client.post(
        "/api/v1/provider/slots",
        headers=headers,
        json={
            "start_at": future_naive.isoformat(),
            "end_at": (future_naive + timedelta(minutes=30)).isoformat(),
        },
    )
    assert resp_naive.status_code == 422

    # Bloklash va blokdan chiqarish + qo‘lda booked qilishga urinish (422)
    assert (
        client.patch(
            f"/api/v1/provider/slots/{available_slot.id}",
            headers=headers,
            json={"status": "blocked"},
        ).json()["status"]
        == "blocked"
    )
    assert (
        client.patch(
            f"/api/v1/provider/slots/{available_slot.id}",
            headers=headers,
            json={"status": "available"},
        ).json()["status"]
        == "available"
    )
    assert (
        client.patch(
            f"/api/v1/provider/slots/{available_slot.id}",
            headers=headers,
            json={"status": "booked"},
        ).status_code
        == 422
    )

    # Begona provider slotni bloklay/o‘chira olmaydi -> 404 (BR-2)
    other_user = User(
        email="other_slot_owner@example.com",
        hashed_password=hash_password("OtherPass123!"),
        full_name="Begona Usta",
        phone_number="+998909876543",
        role=UserRole.PROVIDER,
    )
    db.add(other_user)
    db.commit()
    db.refresh(other_user)
    db.add(
        ServiceProvider(
            user_id=other_user.id,
            business_name="Other Shop",
            category=ProviderCategory.OTHER,
            address="Toshkent",
            phone_number="+998909876543",
        )
    )
    db.commit()

    other_headers = auth_headers(other_user)
    assert (
        client.patch(
            f"/api/v1/provider/slots/{available_slot.id}",
            headers=other_headers,
            json={"status": "blocked"},
        ).status_code
        == 404
    )
    assert (
        client.delete(f"/api/v1/provider/slots/{available_slot.id}", headers=other_headers).status_code
        == 404
    )

    # Bo‘sh slotni o‘chirish -> 204
    future_slot = datetime.combine(_next_future_weekday(4), time(14, 0), tzinfo=tz)
    extra = client.post(
        "/api/v1/provider/slots",
        headers=headers,
        json={
            "start_at": future_slot.isoformat(),
            "end_at": (future_slot + timedelta(minutes=30)).isoformat(),
        },
    ).json()
    assert client.delete(f"/api/v1/provider/slots/{extra['id']}", headers=headers).status_code == 204


def test_public_catalog_providers_pagination_and_filters(
    client: TestClient,
    db: Session,
    provider_profile: ServiceProvider,
    service: Service,
) -> None:
    """Ochiq katalog tokensiz ishlaydi: faqat faol provider/xizmatlar, kategoriya, qidiruv va Page[T]."""
    # 2-faol provider (repair) va 3-nofaol provider yaratamiz
    u2 = User(
        email="repair@example.com",
        hashed_password=hash_password("RepairPass123!"),
        full_name="Usta Ali",
        phone_number="+998902223344",
        role=UserRole.PROVIDER,
    )
    u3 = User(
        email="inactive@example.com",
        hashed_password=hash_password("InactivePass123!"),
        full_name="Nofaol Usta",
        phone_number="+998903334455",
        role=UserRole.PROVIDER,
    )
    db.add_all([u2, u3])
    db.commit()
    db.refresh(u2)
    db.refresh(u3)

    p_repair = ServiceProvider(
        user_id=u2.id,
        business_name="PC Doctor",
        category=ProviderCategory.REPAIR,
        description="Noutbuk ta’mirlash",
        address="Yunusobod",
        phone_number="+998902223344",
        is_active=True,
    )
    p_inactive = ServiceProvider(
        user_id=u3.id,
        business_name="Hidden Shop",
        category=ProviderCategory.BARBERSHOP,
        address="Chilonzor",
        phone_number="+998903334455",
        is_active=False,
    )
    db.add_all([p_repair, p_inactive])
    db.add(
        Service(
            provider_id=provider_profile.id,
            name="Yashirin xizmat",
            price=40000,
            duration_minutes=20,
            is_active=False,
        )
    )
    db.commit()
    db.refresh(p_inactive)

    # Pagination: 2 ta faol provider, size=1 -> pages=2
    page1 = client.get("/api/v1/providers?page=1&size=1")
    assert page1.status_code == 200
    body1 = page1.json()
    assert body1["total"] == 2
    assert body1["page"] == 1
    assert body1["size"] == 1
    assert body1["pages"] == 2
    assert len(body1["items"]) == 1

    # Kategoriya va qidiruv filtri
    by_cat = client.get("/api/v1/providers?category=repair").json()
    assert by_cat["total"] == 1
    assert by_cat["items"][0]["business_name"] == "PC Doctor"

    by_search = client.get("/api/v1/providers?search=noutbuk").json()
    assert by_search["total"] == 1
    assert by_search["items"][0]["business_name"] == "PC Doctor"

    # Nofaol provider -> 404
    assert client.get(f"/api/v1/providers/{p_inactive.id}").status_code == 404

    # Ochiq xizmatlar: faqat is_active=True xizmatlar ko‘rinadi
    pub_services = client.get(f"/api/v1/providers/{provider_profile.id}/services")
    assert pub_services.status_code == 200
    svc_items = pub_services.json()
    assert len(svc_items) == 1
    assert svc_items[0]["id"] == service.id


def test_public_catalog_slots_br4_and_br8_duration_filter(
    client: TestClient,
    db: Session,
    provider_profile: ServiceProvider,
    service: Service,
) -> None:
    """Ochiq slotlar faqat `available` + kelajakni qaytaradi (BR-4) va `service_id` davomiyligi bilan filtrlaydi (BR-8)."""
    tz = get_timezone()
    day = _next_future_weekday(4)
    other_day = day + timedelta(days=1)

    long_service = Service(
        provider_id=provider_profile.id,
        name="To‘liq parvarish",
        price=150000,
        duration_minutes=60,
        is_active=True,
    )
    db.add(long_service)
    db.commit()
    db.refresh(long_service)

    s_avail_30 = TimeSlot(
        provider_id=provider_profile.id,
        start_at=datetime.combine(day, time(10, 0), tzinfo=tz),
        end_at=datetime.combine(day, time(10, 30), tzinfo=tz),
        status=SlotStatus.AVAILABLE,
    )
    s_avail_60 = TimeSlot(
        provider_id=provider_profile.id,
        start_at=datetime.combine(day, time(11, 0), tzinfo=tz),
        end_at=datetime.combine(day, time(12, 0), tzinfo=tz),
        status=SlotStatus.AVAILABLE,
    )
    s_booked = TimeSlot(
        provider_id=provider_profile.id,
        start_at=datetime.combine(day, time(12, 0), tzinfo=tz),
        end_at=datetime.combine(day, time(13, 0), tzinfo=tz),
        status=SlotStatus.BOOKED,
    )
    s_blocked = TimeSlot(
        provider_id=provider_profile.id,
        start_at=datetime.combine(day, time(13, 0), tzinfo=tz),
        end_at=datetime.combine(day, time(14, 0), tzinfo=tz),
        status=SlotStatus.BLOCKED,
    )
    s_past = TimeSlot(
        provider_id=provider_profile.id,
        start_at=get_utc_now() - timedelta(hours=3),
        end_at=get_utc_now() - timedelta(hours=2),
        status=SlotStatus.AVAILABLE,
    )
    s_other_day = TimeSlot(
        provider_id=provider_profile.id,
        start_at=datetime.combine(other_day, time(10, 0), tzinfo=tz),
        end_at=datetime.combine(other_day, time(11, 0), tzinfo=tz),
        status=SlotStatus.AVAILABLE,
    )
    db.add_all([s_avail_30, s_avail_60, s_booked, s_blocked, s_past, s_other_day])
    db.commit()
    db.refresh(s_avail_30)
    db.refresh(s_avail_60)

    # Sana bo‘yicha (BR-4): faqat shu kundagi 2 ta available+kelajak slot ko‘rinadi
    by_date = client.get(
        f"/api/v1/providers/{provider_profile.id}/slots?date={day.isoformat()}"
    )
    assert by_date.status_code == 200
    ids_by_date = [item["id"] for item in by_date.json()]
    assert ids_by_date == [s_avail_30.id, s_avail_60.id]
    assert set(by_date.json()[0].keys()) == {"id", "start_at", "end_at"}

    # 60 daqiqalik xizmat bilan filtr (BR-8): 30 daqiqalik slot chiqarib tashlanadi
    by_service = client.get(
        f"/api/v1/providers/{provider_profile.id}/slots?date={day.isoformat()}&service_id={long_service.id}"
    )
    assert by_service.status_code == 200
    assert [item["id"] for item in by_service.json()] == [s_avail_60.id]
