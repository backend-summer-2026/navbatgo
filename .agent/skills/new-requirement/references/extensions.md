# Qo‘shimcha topshiriqlar (E1–E10) va himoya misollari yo‘l xaritasi (`README.md` §22, §26)

> **Diqqat:** Bular MVP’ga kirmaydi. Faqat foydalanuvchi alohida so‘raganda va tasdiqlaganda amalga oshiriladi.

## Mentor qo‘shimcha topshiriqlari (E1–E10)

| # | Talab | O‘zgaradigan asosiy joylar |
| :---: | --- | --- |
| **E1** | Mijoz uchrashuvdan kamida 2 soat oldin bekor qila oladi | `config.py` + `.env.example` (`CANCEL_MIN_HOURS_BEFORE=2`), `booking_service.cancel()` (mijoz uchun tekshiruv), yangi xato `code`, `test_booking.py` |
| **E2** | Ish vaqtiga tushlik tanaffusi (slot yaratilmaydi) | `models/working_hours.py` (`break_start`, `break_end`), migratsiya, `schemas/working_hours.py` (validatsiya), `slot_service.generate()`, `test_slots.py` |
| **E3** | Mijozning 1 provider’da bir vaqtda max 2 faol navbati | `booking_service.book()` (`COUNT` faol navbatlar `pending`/`confirmed`), yangi xato `code`, `test_booking.py` |
| **E4** | `completed` status + reyting (1–5) va izoh | `models/review.py` + migratsiya, `booking_service.complete()`, `POST /provider/appointments/{id}/complete`, `POST /appointments/{id}/review`, katalogda o‘rtacha reyting agregatsiyasi |
| **E5** | 1 soat qolganda tasdiqlanmagan `pending` navbatlarni avto-bekor qilish | `app/jobs/auto_cancel_pending.py`, slotni `available` ga qaytarish + T3 xabarnoma, cron, test |
| **E6** | Provider statistikasi (kunlik/oylik soni, daromad, bekor foizi) | `provider_service.get_stats()` (`func.count`, `func.sum`, `case`), `GET /provider/stats`, `schemas/provider.py`, test |
| **E7** | Provider ta’til kunlari (istisno sanalar) | `models/day_off.py` (`provider_id`, `date`, `reason`) + migratsiya, CRUD endpointlar, `slot_service.generate()` tekshiruvi, test |
| **E8** | Bot’da `/mynext` + inline bekor qilish tugmasi | Backend’da bot uchun navbat olish/bekor endpointi (`X-Bot-Secret`), `bot/handlers.py` (inline keyboard + callback), `bot/api_client.py` |
| **E9** | Docker + `docker-compose` (`api` + `db` + `bot`) | `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `README.md` |
| **E10** | Async SQLAlchemy ga o‘tish | `asyncpg`, `create_async_engine`, `AsyncSession`, barcha servis/router/testlarni `async def` + `await` ga o‘tkazish |

## Himoyadagi “yangi talab” namunalari (`README.md` §26.3)

1. **Band qilishda mijoz telefoni majburiy:** `booking_service.book()` da `if not client.phone_number:` tekshiruvi + yangi xato `code` + test.
2. **Mijoz bir kunda bitta provider’da max 1 faol navbat:** `booking_service.book()` da `settings.TIMEZONE` bo‘yicha shu kun oralig‘ida `client_id + provider_id` faol navbat borligini tekshirish + test.
3. **Provider bekorida sabab majburiy, mijozda ixtiyoriy:** `schemas/appointment.py` da `ProviderCancelRequest` (`reason: str = Field(min_length=3, max_length=500)`) va `ClientCancelRequest` (`reason: str | None = Field(default=None, max_length=500)`) — MVP’da ham shunday saqlanadi.
4. **60 daqiqalik xizmat ketma-ket 2 ta 30 daq slotni band qiladi:** `slot_service` da ketma-ket bo‘sh slotlarni topish, `booking_service.book()` da barcha kerakli slotlarni `ORDER BY start_at FOR UPDATE` bilan qulflash (deadlock’dan saqlanish uchun tartib muhim!), ko‘p-slot bog‘lanish modeli va migratsiya.
