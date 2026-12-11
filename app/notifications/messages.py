"""Telegram xabarnomalari (T1–T4) uchun sof matn formatlash funksiyalari (§15.3)."""

from datetime import datetime

from app.core.time import get_local_now, get_timezone

UZ_MONTHS: dict[int, str] = {
    1: "yanvar",
    2: "fevral",
    3: "mart",
    4: "aprel",
    5: "may",
    6: "iyun",
    7: "iyul",
    8: "avgust",
    9: "sentabr",
    10: "oktabr",
    11: "noyabr",
    12: "dekabr",
}


def format_price(price: int) -> str:
    """Narxni minglik bo‘sh joy bilan formatlaydi (masalan: `80000` -> `80 000`)."""
    return f"{price:,}".replace(",", " ")


def format_date_uz(dt: datetime) -> str:
    """Sanani lokal vaqt mintaqasida o‘zbekcha ko‘rinishga keltiradi (`7-dekabr`)."""
    local_dt = dt.astimezone(get_timezone())
    return f"{local_dt.day}-{UZ_MONTHS[local_dt.month]}"


def format_time_left(minutes_before: int) -> str:
    """Daqiqalarni o‘zbekcha o‘qishli matnga aylantiradi (masalan: `120` -> `2 soat`)."""
    hours, minutes = divmod(minutes_before, 60)
    if hours and minutes:
        return f"{hours} soat {minutes} daqiqa"
    if hours:
        return f"{hours} soat"
    return f"{minutes} daqiqa"


def format_new_appointment(
    *,
    client_name: str,
    client_phone: str,
    service_name: str,
    price: int,
    start_at: datetime,
    end_at: datetime,
    note: str | None = None,
) -> str:
    """T1: Yangi navbat haqida provider’ga yuboriladigan xabar matnini yasaydi."""
    tz = get_timezone()
    local_start = start_at.astimezone(tz)
    local_end = end_at.astimezone(tz)

    lines = [
        "🆕 Yangi navbat — tasdiqlash kutilmoqda",
        "",
        f"👤 {client_name} ({client_phone})",
        f"✂️ {service_name} — {format_price(price)} so‘m",
        f"🗓 {format_date_uz(local_start)}, {local_start:%H:%M}–{local_end:%H:%M}",
    ]
    if note:
        lines.append(f'📝 "{note}"')
    return "\n".join(lines)


def format_appointment_confirmed(
    *,
    business_name: str,
    service_name: str,
    price: int,
    start_at: datetime,
    address: str,
    provider_phone: str,
) -> str:
    """T2: Navbat tasdiqlangani haqida mijozga yuboriladigan xabar matnini yasaydi."""
    local_start = start_at.astimezone(get_timezone())

    lines = [
        "✅ Navbatingiz tasdiqlandi!",
        "",
        f"🏪 {business_name}",
        f"✂️ {service_name} — {format_price(price)} so‘m",
        f"🗓 {format_date_uz(local_start)}, {local_start:%H:%M}",
        f"📍 {address}",
        f"📞 {provider_phone}",
    ]
    return "\n".join(lines)


def format_appointment_cancelled(
    *,
    cancelled_by: str,
    business_name: str,
    client_name: str,
    client_phone: str,
    start_at: datetime,
    cancel_reason: str | None = None,
) -> str:
    """T3: Navbat bekor qilingani haqida qarshi tomonga yuboriladigan xabar matnini yasaydi."""
    local_start = start_at.astimezone(get_timezone())
    actor_line = (
        f"👤 {client_name} ({client_phone})"
        if cancelled_by == "client"
        else f"🏪 {business_name}"
    )

    lines = [
        "❌ Navbat bekor qilindi",
        "",
        actor_line,
        f"🗓 {format_date_uz(local_start)}, {local_start:%H:%M}",
    ]
    if cancel_reason:
        lines.append(f"💬 Sabab: {cancel_reason}")
    return "\n".join(lines)


def format_appointment_reminder(
    *,
    business_name: str,
    service_name: str,
    start_at: datetime,
    address: str,
    minutes_before: int,
    reference_now: datetime | None = None,
) -> str:
    """T4: Uchrashuvdan oldin mijozga yuboriladigan eslatma matnini yasaydi."""
    tz = get_timezone()
    local_start = start_at.astimezone(tz)
    local_now = (reference_now.astimezone(tz) if reference_now is not None else get_local_now())

    day_label = "Bugun" if local_start.date() == local_now.date() else format_date_uz(local_start)
    time_left = format_time_left(minutes_before)

    lines = [
        "⏰ Eslatma!",
        "",
        f"{time_left}dan keyin uchrashuvingiz bor:",
        f"🏪 {business_name}",
        f"✂️ {service_name}",
        f"🗓 {day_label}, {local_start:%H:%M}",
        f"📍 {address}",
    ]
    return "\n".join(lines)
