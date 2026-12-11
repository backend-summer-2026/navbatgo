---
name: slot-generation
description: >-
  Ish vaqti (WorkingHours), qo‘lda slot yaratish, kesishish tekshiruvi,
  slotni bloklash/o‘chirish yoki /provider/slots/generate algoritmi ustida
  ishlaganda ishlatiladi.
  (keywords: working hours, time slot, generate slots, overlap, block slot)
---

# Ish vaqti va slot generatsiyasi (`slot_service.py`)

## 0-qadam (majburiy darvoza)

`000-approval-gates.md` A-bo‘limi bo‘yicha reja tuzib, foydalanuvchi tasdig‘ini ol. **Tasdiqsiz keyingi qadamga o‘tma.**

## 1. Ish vaqti (`PUT /api/v1/provider/working-hours`)

- 7 ta kun (`weekday`: `0`…`6`), har bir `weekday` faqat 1 marta.
- `is_day_off == False` bo‘lsa `start_time` va `end_time` majburiy hamda `end_time > start_time` (BR-16).
- `is_day_off == True` bo‘lsa `start_time = None`, `end_time = None`.
- Mavjud yozuvlar bitta tranzaksiyada yangilanadi (upsert yoki provider’ning 7 kunini almashtirish).

## 2. Kesishish tekshiruvi (BR-13)

Ikki vaqt oralig‘i `[new_start, new_end)` va `[existing_start, existing_end)` quyidagi shart bajarilsa kesishadi:

```python
TimeSlot.provider_id == provider.id,
TimeSlot.start_at < new_end,
TimeSlot.end_at > new_start,
```

> E’tibor ber: `09:00–09:30` va `09:30–10:00` **kesishmaydi** (qat’iy `<` va `>`).

- Qo‘lda slot yaratishda (`POST /provider/slots`):
  - `end_at > start_at` va `start_at > get_utc_now()` (o‘tmishda bo‘lsa `400 slot_in_past` / `422`).
  - Kesishuvchi slot topilsa → `BusinessError("slot_overlap", "Bu vaqt mavjud slot bilan kesishadi.", 409)`.

## 3. Slotlar generatsiyasi algoritmi (`README.md` §7.4)

Kirish (`SlotGenerateRequest`): `date_from: date`, `date_to: date`, `slot_minutes: int`.
Validatsiya:
- `date_to >= date_from` va `(date_to - date_from).days <= 30` (30 kundan oshmasin).
- `15 <= slot_minutes <= 240`.

Algoritm:
1. Provider’ning barcha `WorkingHours` yozuvlarini `{weekday: wh}` lug‘atiga yukla.
2. `tz = ZoneInfo(settings.TIMEZONE)`, `now = get_utc_now()`, `step = timedelta(minutes=slot_minutes)`.
3. Shu sana oralig‘idagi mavjud slotlarni **bitta so‘rovda** yuklab ol (har slotda DB’ga alohida so‘rov yubormaslik uchun).
4. `date_from` … `date_to` (ikkalasi ham kiradi) har bir kun uchun:
   - `wh = wh_by_weekday.get(day.weekday())`.
   - Agar `wh is None` yoki `wh.is_day_off` bo‘lsa → o‘tkazib yubor.
   - `current = datetime.combine(day, wh.start_time, tzinfo=tz)`
   - `day_end = datetime.combine(day, wh.end_time, tzinfo=tz)`
   - `while current + step <= day_end:`
     - `slot_end = current + step`
     - Agar `current <= now` (o‘tmishda) → `skipped += 1`
     - Aks holda mavjud (yoki hozir yaratilayotgan) slotlar bilan kesishsa (`current < s.end_at and slot_end > s.start_at`) → `skipped += 1`
     - Aks holda yangi `TimeSlot(provider_id=provider.id, start_at=current, end_at=slot_end, status=SlotStatus.AVAILABLE)` qo‘sh → `created += 1`
     - `current = slot_end`
5. Bitta `db.commit()` bilan saqla va `{"created": created, "skipped": skipped}` qaytar (`201 Created`).

**Idempotentlik:** aynan shu so‘rovni qayta yuborganda barcha slotlar kesishgani uchun o‘tkaziladi → `created == 0`, takroriy slot yaratilmaydi.

## 4. Bloklash va o‘chirish (BR-14)

- `PATCH /provider/slots/{slot_id}`: faqat `available ↔ blocked` o‘rtasida o‘zgartirish mumkin. `slot.status == booked` bo‘lsa → `409 slot_booked`.
- `DELETE /provider/slots/{slot_id}`: `slot.status == booked` (yoki unga bog‘langan tarixiy appointment bo‘lsa — FK `RESTRICT` ni inobatga ol) bo‘lsa → `409 slot_booked`.

## Majburiy test holatlari

- 09:00–18:00, 30 daqiqa → 18 ta slot yaratiladi.
- Dam olish kunida (`is_day_off=True`) 0 ta slot.
- Generatsiyani 2-marta chaqirish → `created == 0`, `skipped == 18`.
- O‘tmish soatlar o‘tkazib yuboriladi.
- Qo‘lda kesishuvchi slot → `409 slot_overlap`.
- `booked` slotni bloklash yoki o‘chirish → `409 slot_booked`.
