---
trigger: glob
globs: **/tests/**, **/conftest.py, **/pytest.ini, **/pyproject.toml
---

# Testlash qoidalari (`pytest`)

Bu qoida `README.md` §19 ga asoslanadi.

## Test bazasi va izolyatsiya

- Testlar faqat alohida **PostgreSQL** test bazasida (`TEST_DATABASE_URL`) ishlaydi — asosiy `DATABASE_URL` bazasiga hech qachon tegilmaydi.
- **SQLite ishlatilmaydi:** partial unique index (`postgresql_where`) va `SELECT ... FOR UPDATE` faqat PostgreSQL’da haqiqiy tekshiriladi.
- `app.dependency_overrides[get_db]` orqali FastAPI so‘rovlariga test sessiyasi uzatiladi.
- Har bir test toza holatdan boshlanadi (har testdan keyin tranzaksiya rollback yoki jadvallarni tozalash — parallel thread testi uchun haqiqiy commit + truncate/cleanup kerak bo‘ladi).
- Telegram’ga haqiqiy so‘rov yuborilmaydi — `autouse` yoki maxsus fixture orqali `monkeypatch` qilinadi.

## Standart `conftest.py` fixture’lari

Qayta ishlatiladigan fixture nomlari `README.md` §19 bilan bir xil saqlanadi:
- `db` — test DB sessiyasi
- `client` — FastAPI `TestClient(app)`
- `client_user` — `role="client"` foydalanuvchi
- `provider_user` — `role="provider"` foydalanuvchi
- `provider_profile` — `provider_user` uchun yaratilgan `ServiceProvider`
- `service` — `provider_profile` uchun faol `Service`
- `available_slot` — kelajakdagi `available` `TimeSlot`
- `auth_headers` — `auth_headers(user)` (Bearer access token header qaytaruvchi fabrika fixture)

## Test fayllari tuzilmasi

- `tests/test_auth.py` — register, login, refresh, `/auth/me`
- `tests/test_provider.py` — profil, xizmatlar CRUD, ish vaqti (BR-15, BR-16, BR-17)
- `tests/test_slots.py` — qo‘lda slot, generatsiya, idempotentlik, kesishish, block/delete (BR-13, BR-14)
- `tests/test_booking.py` — katalog, band qilish, status o‘tishlari, bekor qilish, tarix, narx nusxasi (BR-1, BR-4…BR-12)
- `tests/test_permissions.py` — rollar va “faqat o‘ziniki” 401/403/404 matritsasi (BR-2, BR-3)
- `tests/test_telegram.py` — link/confirm, `X-Bot-Secret`, Telegram xatosi booking’ni buzmasligi, T4 eslatmalar

## Yozish standartlari

- Test nomlari inglizcha va aniq: `test_<harakat>_<kutilgan_natija>` (masalan: `test_book_taken_slot_returns_409`).
- Har bir biznes xato testida **ham HTTP status kodi, ham `response.json()["code"]`** tekshiriladi.
- Sanalar kodga qattiq yozilmaydi (masalan, `"2026-12-07"` hardcode qilinmaydi) — kelajakdagi sana `get_utc_now()` dan dinamik hisoblanadi; vaqtga bog‘liq testlarda `app/core/time.py` dagi `now` helper `monkeypatch` qilinadi.
- Testni o‘tkazish uchun testni zaiflashtirish, o‘chirish yoki `skip` qilish **qat’iyan taqiqlanadi** (`000-approval-gates.md`).
