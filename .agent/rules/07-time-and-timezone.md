---
trigger: glob
globs: **/app/services/**, **/app/models/**, **/app/jobs/**, **/app/schemas/**
---

# Vaqt va Timezone qoidalari

Bu qoida `README.md` §7 va §17 ga asoslanadi. Timezone xatolari (slotlar 5 soat siljishi, “o‘tgan slot” tekshiruvi buzilishi) — loyihadagi eng keng tarqalgan tuzoq.

## Asosiy qoidalar

1. **Faqat timezone-aware `datetime`:**
   - Barcha DB ustunlari `DateTime(timezone=True)` (PostgreSQL `timestamptz`).
   - Kodda `datetime.now()` yoki `datetime.utcnow()` (argumentsiz / naive) **hech qachon ishlatilmaydi**.
2. **Yagona `now()` helper (`app/core/time.py`):**
   - Hozirgi vaqtni olish uchun bitta markaziy funksiya: `get_utc_now() -> datetime` (`datetime.now(timezone.utc)`) va kerak bo‘lsa lokal vaqt `get_local_now() -> datetime` (`datetime.now(ZoneInfo(settings.TIMEZONE))`).
   - Barcha servislar va cron skript shu helper’ni chaqiradi — shunda testlarda vaqtni `monkeypatch` qilish oson bo‘ladi.
3. **Lokal timezone — `settings.TIMEZONE`:**
   - Standart qiymat: `Asia/Tashkent` (`+05:00`).
   - Windows’da `ZoneInfo("Asia/Tashkent")` ishlashi uchun `tzdata` paketi kerak bo‘lishi mumkin — agar `ZoneInfoNotFoundError` chiqsa, `000-approval-gates.md` B-bo‘limi bo‘yicha foydalanuvchidan `tzdata` qo‘shishga ruxsat so‘ra.
4. **Sana + vaqtni birlashtirish (slot generatsiyasi):**
   ```python
   tz = ZoneInfo(settings.TIMEZONE)
   start_at = datetime.combine(day, wh.start_time, tzinfo=tz)
   ```
   Timezone’siz `datetime.combine(day, time)` ishlatish taqiqlanadi.
5. **Hafta kunlari (`weekday`):**
   - `0` = Dushanba, `1` = Seshanba, …, `5` = Shanba, `6` = Yakshanba (Python `date.weekday()` bilan bir xil).
6. **Taqqoslash qoidalari:**
   - Slot o‘tmishda: `slot.start_at <= get_utc_now()` (BR-6).
   - Uchrashuv boshlangan: `slot.start_at <= get_utc_now()` (tasdiqlash va bekor qilishda `appointment_started`).
   - Katalogda `?date=2026-12-07` filtri `settings.TIMEZONE` bo‘yicha kun boshidan (`00:00:00+05:00`) keyingi kun boshigacha (`< next_day 00:00:00+05:00`) oraliq bilan ishlaydi.
7. **API javoblari:**
   - Barcha datetime maydonlari ISO 8601 offset bilan qaytadi (masalan, `2026-12-07T10:30:00+05:00`).
   - Kiruvchi `start_at` / `end_at` naive (timezone’siz) kelganda yo `422` qaytariladi, yo `settings.TIMEZONE` bilan izchil tekshiriladi (qaror `decisions.md` da qayd etiladi).
