---
trigger: always_on
---

# Majburiy biznes qoidalari (BR-1…BR-17) va status mashinasi

Bu qoidalar loyihaning yuragi (`README.md` §8–§9). Har biri **backend’da** tekshirilishi va **avtomatik test bilan** qoplanishi shart.

## Asosiy biznes qoidalari (BR-1…BR-5)

| # | Qoida | Qanday ta’minlanadi |
| --- | --- | --- |
| **BR-1** | Bir vaqt slotini **ikki mijoz band qila olmaydi** | Ikki qavatli himoya: `SELECT ... FOR UPDATE` + DB partial unique index `uq_active_appointment_per_slot`; `IntegrityError` → `409 slot_not_available` |
| **BR-2** | Provider **faqat o‘z** navbatlari, xizmatlari, ish vaqti va slotlarini boshqaradi | Har so‘rovda `provider_id == current_provider.id` (SQL `WHERE` ichida), begona resurs → `404` |
| **BR-3** | Mijoz **faqat o‘z** navbatini ko‘radi va bekor qiladi | SQL `WHERE` ichida `client_id == current_user.id`, begona resurs → `404` |
| **BR-4** | Band qilingan yoki bloklangan vaqt **boshqa mijozga ko‘rinmaydi** | Ochiq katalogda (`GET /providers/{id}/slots`) faqat `status = available` va `start_at > now` |
| **BR-5** | Bekor qilingan navbat **o‘chirilmaydi**, tarixda saqlanadi | `DELETE` taqiqlanadi; `status = cancelled`, `cancelled_at`, `cancelled_by`, `cancel_reason` saqlanadi |

## Qo‘shimcha biznes qoidalari (BR-6…BR-17)

| # | Qoida | Xato kodi / amal |
| --- | --- | --- |
| **BR-6** | O‘tgan yoki boshlanib ketgan slotni band qilib bo‘lmaydi | `400 slot_in_past` |
| **BR-7** | Xizmat va slot **bitta provider’ga** tegishli bo‘lishi kerak | `400 slot_service_mismatch` |
| **BR-8** | Xizmat davomiyligi slot davomiyligidan oshmasligi kerak | `400 service_too_long`; katalogda `service_id` berilsa shunga mos slotlar filtrlanadi |
| **BR-9** | Faqat `is_active = true` bo‘lgan xizmatni band qilish mumkin | `400 service_inactive` |
| **BR-10** | Navbat bekor qilinsa va slot hali kelajakda bo‘lsa (`start_at > now`), slot yana `available` bo‘ladi | Aks holda (o‘tmishda) slot `available` qilinmaydi |
| **BR-11** | Navbat statusi faqat ruxsat etilgan tartibda o‘zgaradi | `409 invalid_status_transition` |
| **BR-12** | Navbat yaratilganda `service.name` va `service.price` navbatga **nusxalanadi** | Keyin xizmat narxi o‘zgarsa ham tarix buzilmaydi |
| **BR-13** | Bir provider’ning slotlari bir-biri bilan kesishmasligi kerak | `409 slot_overlap` (`new.start < old.end AND new.end > old.start`) |
| **BR-14** | `booked` slotni o‘chirib yoki bloklab bo‘lmaydi — avval navbat bekor qilinadi | `409 slot_booked` |
| **BR-15** | Navbati bor xizmatni o‘chirib bo‘lmaydi — faqat `is_active = false` qilinadi | `409 service_has_appointments` |
| **BR-16** | Ish vaqtida `end_time > start_time` (`is_day_off = false` bo‘lsa); bir kun uchun bitta yozuv | `422` validatsiya + `UniqueConstraint(provider_id, weekday)` |
| **BR-17** | Profil yaratmagan provider xizmat, ish vaqti va slot qo‘sha olmaydi | `400 profile_required` (`get_current_provider` dependency’da) |

## Navbat status mashinasi (BR-11)

O‘tishlar har joyda `if/elif` bilan tarqatib tekshirilmaydi — faqat bitta markaziy lug‘at orqali boshqariladi:

```python
ALLOWED_TRANSITIONS = {
    AppointmentStatus.PENDING: {AppointmentStatus.CONFIRMED, AppointmentStatus.CANCELLED},
    AppointmentStatus.CONFIRMED: {AppointmentStatus.CANCELLED, AppointmentStatus.COMPLETED},
    AppointmentStatus.CANCELLED: set(),
    AppointmentStatus.COMPLETED: set(),
}
```

| Hozirgi status | Yangi status | Kim qila oladi | Qo‘shimcha shart |
| --- | --- | --- | --- |
| `pending` | `confirmed` | Provider | Uchrashuv boshlanmagan (`slot.start_at > now`) |
| `pending` | `cancelled` | Mijoz yoki provider | Uchrashuv boshlanmagan (`400 appointment_started`) |
| `confirmed` | `cancelled` | Mijoz yoki provider | Uchrashuv boshlanmagan (`400 appointment_started`) |
| `confirmed` | `completed` | Provider *(bonus)* | Uchrashuv vaqti boshlangan |
| `cancelled` / `completed` | — | Hech kim | Yakuniy holat → `409 invalid_status_transition` |

## Slot statuslari

- `available` — bo‘sh, mijoz ko‘radi va band qila oladi.
- `booked` — faol navbat (`pending` yoki `confirmed`) bor; o‘chirish/bloklash taqiqlanadi (BR-14).
- `blocked` — provider qo‘lda yopgan; mijozga ko‘rinmaydi, band qilib bo‘lmaydi.

## Band qilish algoritmi tartibi (`README.md` §8.3)

`POST /api/v1/appointments` so‘rovida tekshiruvlar **aynan shu tartibda** bajariladi:
1. Foydalanuvchi `client` ekani (`require_role(UserRole.CLIENT)` → `403`).
2. Xizmat mavjud (`404`) va faol (`400 service_inactive`, BR-9).
3. Slotni qulflab olish (`SELECT ... WHERE id = :id FOR UPDATE`, topilmadi → `404 slot_not_found`).
4. Slot va xizmat bitta provider’ga tegishli (BR-7 → `400 slot_service_mismatch`).
5. Slot kelajakda (`start_at > now`, BR-6 → `400 slot_in_past`).
6. Slot `status == available` (BR-1 → `409 slot_not_available`).
7. Xizmat davomiyligi slotga sig‘adi (`service.duration_minutes <= slot_duration`, BR-8 → `400 service_too_long`).
8. `Appointment` yaratish (`status = pending`, `service_name` va `price` nusxalanadi — BR-12), `slot.status = booked`.
9. `COMMIT` (agar `IntegrityError` tushsa — rollback va `409 slot_not_available`).
10. `201 Created` javob + `BackgroundTasks` orqali provider’ga Telegram T1 xabarnoma (faqat `appointment.id` bilan).
