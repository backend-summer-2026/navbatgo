---
name: booking-logic
description: >-
  Navbat band qilish, tasdiqlash, ikki tomondan bekor qilish, status o‘tishlari
  yoki BR-1, BR-5…BR-12 ga tegishli kod yozilganda/o‘zgartirilganda ishlatiladi.
  (keywords: booking, appointment, confirm, cancel, status transition, race condition, lock)
---

# Navbat band qilish va status mashinasi (`booking_service.py`)

## 0-qadam (majburiy darvoza)

`000-approval-gates.md` A-bo‘limi bo‘yicha reja tuzib, foydalanuvchi tasdig‘ini ol. **Tasdiqsiz keyingi qadamga o‘tma.**

## Ishlash qoidalari

Batafsil ketma-ketlik diagrammasi va himoya izohlari [booking-algorithm.md](./references/booking-algorithm.md) da.

### 1. Band qilish (`book`)
`03-business-rules.md` dagi **10 qadamli tartibga** qat’iy amal qil:
1. Xizmatni top (`404` topilmasa) va `service.is_active` ni tekshir (`400 service_inactive`, BR-9).
2. Slotni row-level lock bilan ol:
   ```python
   slot = db.scalar(
       select(TimeSlot).where(TimeSlot.id == data.time_slot_id).with_for_update()
   )
   ```
   Topilmasa → `404 slot_not_found`.
3. `slot.provider_id == service.provider_id` (yo‘q → `400 slot_service_mismatch`, BR-7).
4. `slot.start_at > get_utc_now()` (yo‘q → `400 slot_in_past`, BR-6).
5. `slot.status == SlotStatus.AVAILABLE` (yo‘q → `409 slot_not_available`, BR-1).
6. Slot davomiyligi `(slot.end_at - slot.start_at).total_seconds() // 60 >= service.duration_minutes` (yo‘q → `400 service_too_long`, BR-8).
7. `Appointment` yarat (`status = pending`, `service_name = service.name`, `price = service.price` — BR-12), `slot.status = SlotStatus.BOOKED`.
8. `db.commit()` — `IntegrityError` tushsa `db.rollback()` va `BusinessError("slot_not_available", "Bu vaqt allaqachon band qilingan.", 409)` tashla (partial unique index — 2-qavatli himoya).
9. Router’da `commit()` dan keyin `background_tasks.add_task(notify_new_appointment, appointment.id)`.

### 2. Status o‘tishlari (`ALLOWED_TRANSITIONS`)
Bitta markaziy helper (`_ensure_transition(current, target)`):
- `target not in ALLOWED_TRANSITIONS[current]` → `BusinessError("invalid_status_transition", "Navbatni bu holatga o‘tkazib bo‘lmaydi.", 409)`.

### 3. Tasdiqlash (`confirm` — faqat provider)
1. Navbatni `where(Appointment.id == id, Appointment.provider_id == provider.id)` + `with_for_update()` bilan ol; topilmasa `404` (BR-2).
2. `_ensure_transition(appt.status, AppointmentStatus.CONFIRMED)` (`409`).
3. `slot.start_at > get_utc_now()` tekshir (boshlangan bo‘lsa `400 appointment_started`).
4. `status = confirmed`, `confirmed_at = get_utc_now()`, `commit()`.
5. Router’da T2 (`notify_appointment_confirmed`, faqat `appointment.id`).

### 4. Bekor qilish (`cancel` — mijoz yoki provider)
1. Egasi bo‘yicha filtrlab `with_for_update()` bilan ol (mijoz: `client_id == user.id`, provider: `provider_id == provider.id`); topilmasa `404` (BR-2/3).
2. `_ensure_transition(appt.status, AppointmentStatus.CANCELLED)` (`409`).
3. `slot.start_at > get_utc_now()` tekshir (`400 appointment_started`).
4. `status = cancelled`, `cancelled_by = "client" | "provider"`, `cancel_reason = reason`, `cancelled_at = get_utc_now()` (BR-5 — hech qachon `DELETE` qilma).
5. Slotni `with_for_update()` bilan olib, agar `slot.start_at > get_utc_now()` bo‘lsa `slot.status = SlotStatus.AVAILABLE` qil (BR-10).
6. `commit()`, router’da qarshi tomonga T3 (`notify_appointment_cancelled`).

## Tekshirish

- `tests/test_booking.py` da barcha BR-1, BR-5…BR-12 holatlari yashil.
- Bonus tekshiruv: 2 ta parallel thread bitta slotga `POST /appointments` yuborganda bittasi `201`, ikkinchisi `409 slot_not_available` qaytaradi.
