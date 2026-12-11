# NavbatGo — 7 kunlik ish rejasi (MVP)

> **Asos:** [README.md](file:///D:/backend26/dekabrpr/navbatgo/README.md) (`§1`–`§27`) · **Stek:** FastAPI, PostgreSQL, SQLAlchemy 2.0 (sync), Alembic, Pydantic v2, `PyJWT`, `pwdlib[argon2]`, `aiogram 3`, `pytest`, Render.
> **Maqsad:** `README.md` §21 dagi 16 kunlik MVP rejasini hech bir majburiy biznes qoida (BR-1…BR-17), endpoint yoki testni qisqartirmasdan **7 kun** ichida sifatli topshirish.

---

## Umumiy git va ishlash qoidalari

- **Har kun = alohida branch:** har kun ishini `main` dan yangi branch ochib boshlang (`git checkout main && git checkout -b <branch>`). Kun oxiridagi tekshiruv (`ruff`, `alembic`, `pytest`) yashil bo‘lgach, `main` ga merge qiling va GitHub’ga push qiling.
- **1 checkbox = 1 commit:** har bir `- [ ]` band bitta mantiqiy, atomar commit’ga teng. Commit xabari qavs/backtick ichida tayyor berilgan (`README.md` §23 formatida).
- **Model + migratsiya birga:** model yaratilgan yoki o‘zgargan commit ichida uning Alembic migratsiyasi ham birga commit qilinadi.
- **Hech qachon commit qilinmaydi:** `.env`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `*.db`.
- **MVP intizomi:** 7 kun tugamaguncha E1–E10 bonus topshiriqlari, Docker yoki async SQLAlchemy qo‘shilmaydi.

## 7 kunlik xarita

| Kun | Branch | Commitlar | `README.md` §21 mosligi | Asosiy fokus |
| :---: | --- | :---: | :---: | --- |
| **1** | `feature/day-01-setup-auth` | 8 | 1–2-kun | Skelet, DB, Alembic, `User`, JWT Auth, `conftest.py` |
| **2** | `feature/day-02-provider-working-hours` | 6 | 3–4-kun | `ServiceProvider`, `Service`, `WorkingHours`, CRUD + testlar |
| **3 ⭐** | `feature/day-03-slots-catalog` | 6 | 5–7-kun | `TimeSlot`, kesishish, slot generatsiyasi, `Page[T]`, ochiq katalog |
| **4 ⭐** | `feature/day-04-booking-lifecycle` | 6 | 8–9-kun | `Appointment`, partial unique index, `FOR UPDATE`, status mashinasi, bekor qilish |
| **5** | `feature/day-05-booking-permission-tests` | 4 | 10-kun | Band qilish, status va ruxsatlar matritsasi testlari, N+1 tekshiruvi |
| **6** | `feature/day-06-telegram-reminders` | 6 | 11–12-kun | `aiogram 3` bot, `/telegram/link` + `/confirm`, T1–T3, `send_reminders` (T4) |
| **7** | `feature/day-07-polish-deploy-defense` | 5 | 13–16-kun | Swagger polish, BR-1…BR-17 auditi, Render deploy, yakuniy `README.md`, himoya |

**Jami:** 7 kun · 7 ta branch · **41 ta commit**.

---

## 1-kun — Loyiha skeleti, PostgreSQL, Alembic va Auth

- **Branch:** `feature/day-01-setup-auth` (`git checkout -b feature/day-01-setup-auth`)
- **Asos:** `README.md` §4, §10.2, §11.1, §12.1–12.2, §14, §16–§19
- **Kun oxiridagi natija:** `uvicorn` va `/health` ishlaydi, `alembic upgrade head` xatosiz, Swagger’da “Authorize” ishlaydi, 5 ta majburiy Auth testi yashil.

### Vazifalar (8 ta commit)

- [x] `chore: .gitignore, requirements.txt va .env.example qo‘shildi` — `.gitignore` (`.env`, `.venv/`, keshlar), `requirements.txt` (tasdiqlangan stek), `.env.example` (`README.md` §17 barcha o‘zgaruvchilar bilan).
- [x] `feat: config.py, exceptions.py, time.py va database.py sozlandi` — `app/core/config.py` (`pydantic-settings`), `app/core/exceptions.py` (`BusinessError`), `app/core/time.py` (`get_utc_now`), `app/core/database.py` (sync `Engine`, `SessionLocal`, `Base`, `get_db`).
- [x] `feat: FastAPI ilovasi, CORS, BusinessError handler va /health qo‘shildi` — `app/main.py` (`CORSMiddleware`, global `BusinessError` → `{"detail", "code"}` handler, `GET /health` → `{"status": "ok"}`).
- [x] `chore: Alembic sozlandi va env.py ulanishi tekshirildi` — `alembic.ini`, `alembic/env.py` (`settings.DATABASE_URL` va `Base.metadata` ga ulangan).
- [x] `feat: User modeli va boshlang‘ich Alembic migratsiyasi qo‘shildi` — `app/models/user.py` (`UserRole`, `telegram_chat_id`, `telegram_link_token`, `DateTime(timezone=True)`), `app/models/__init__.py`, `alembic/versions/...`.
- [x] `feat: parol hash (pwdlib[argon2]) va JWT (PyJWT) moduli yozildi` — `app/core/security.py` (parol hash/tekshirish, access va refresh token yaratish/dekodlash, `type` tekshiruvi).
- [x] `feat: Auth sxemalari, deps.py va /api/v1/auth endpointlari qo‘shildi` — `app/schemas/auth.py`, `app/schemas/user.py` (`UserCreate`, `UserUpdate`, `UserRead`), `app/api/deps.py` (`OAuth2PasswordBearer`, `get_current_user`, `require_role`), `app/api/v1/auth.py` (`register`, `login`, `refresh`, `GET/PATCH /me`).
- [x] `test: conftest.py test muhiti va Auth majburiy testlari yozildi` — `tests/conftest.py` (`TEST_DATABASE_URL`, `dependency_overrides`, standart fixture’lar), `tests/test_auth.py` (§19 dagi 5 ta majburiy holat).

**Kun yakuni tekshiruvi:** `alembic upgrade head` · `ruff check .` · `pytest tests/test_auth.py -v` · Swagger `/docs` da “Authorize” tekshiruvi → `main` ga merge.

---

## 2-kun — Provider profili, xizmatlar va haftalik ish vaqti

- **Branch:** `feature/day-02-provider-working-hours` (`git checkout -b feature/day-02-provider-working-hours`)
- **Asos:** `README.md` §6.1, §7.1, §8 (BR-2, BR-15, BR-16, BR-17), §10.3–10.5, §11.2, §12.3–12.5, §13.3
- **Kun oxiridagi natija:** provider profil yaratadi, xizmatlar CRUD’ini boshqaradi va 7 kunlik ish vaqtini bir so‘rovda saqlaydi.

### Vazifalar (6 ta commit)

- [x] `feat: ServiceProvider va Service modellari hamda Alembic migratsiyasi qo‘shildi` — `app/models/provider.py` (`user_id` unique, `ProviderCategory`), `app/models/service.py` (`CheckConstraint` narx `>= 0` va davomiylik `5..480`), `alembic/versions/...`.
- [x] `feat: get_current_provider (BR-17), profil sxemalari va CRUD endpointlari qo‘shildi` — `app/api/deps.py` (`get_current_provider` → `400 profile_required`), `app/schemas/provider.py`, `app/services/provider_service.py`, `app/api/v1/provider.py` (`POST/GET/PATCH /provider/profile`, ikkinchi profil → `409 profile_exists`).
- [x] `feat: xizmatlar sxemalari va provider xizmatlari CRUD endpointlari qo‘shildi` — `app/schemas/service.py`, `provider_service.py`, `GET/POST /provider/services`, `PATCH/DELETE /provider/services/{service_id}` (BR-2 egasi filtri, begona → `404`, BR-15 navbati bo‘lsa `409 service_has_appointments`).
- [x] `feat: WorkingHours modeli va Alembic migratsiyasi qo‘shildi` — `app/models/working_hours.py` (`UniqueConstraint(provider_id, weekday)`, `weekday 0..6`), `alembic/versions/...`.
- [x] `feat: haftalik ish vaqti sxemalari (BR-16) va GET/PUT /provider/working-hours qo‘shildi` — `app/schemas/working_hours.py` (7 ta kun, takrorsiz `weekday`, `end_time > start_time`), `provider_service.py`, `GET/PUT /provider/working-hours`.
- [x] `test: provider profili, xizmatlar va ish vaqti testlari yozildi` — `tests/test_provider.py` (§19 dagi 5 ta majburiy Provider holati: `409 profile_exists`, `400 profile_required`, `403`, begona xizmat `404`, `end_time <= start_time` `422`).

**Kun yakuni tekshiruvi:** `alembic upgrade head` · `ruff check .` · `pytest -v` → `main` ga merge.

---

## 3-kun ⭐ — Vaqt slotlari, generatsiya algoritmi va ochiq katalog

- **Branch:** `feature/day-03-slots-catalog` (`git checkout -b feature/day-03-slots-catalog`)
- **Asos:** `README.md` §7.2, §7.4, §8 (BR-4, BR-8, BR-13, BR-14), §10.6, §11.2–11.3, §11.7, §12.6–12.7, §17
- **Kun oxiridagi natija:** qo‘lda slot va 7 kunlik generatsiya idempotent hamda to‘g‘ri timezone bilan ishlaydi; mijoz ochiq katalogda provider, faol xizmat va bo‘sh slotlarni ko‘ra oladi.

### Vazifalar (6 ta commit)

- [x] `feat: TimeSlot modeli va Alembic migratsiyasi qo‘shildi` — `app/models/time_slot.py` (`SlotStatus`, `UniqueConstraint(provider_id, start_at)`, `CheckConstraint(end_at > start_at)`, `Index(provider_id, start_at)`), `alembic/versions/...`.
- [x] `feat: qo‘lda slot yaratish, kesishish tekshiruvi (BR-13) va bloklash/o‘chirish (BR-14)` — `app/schemas/time_slot.py`, `app/services/slot_service.py`, `GET/POST /provider/slots`, `PATCH/DELETE /provider/slots/{slot_id}` (`409 slot_overlap`, `409 slot_booked`).
- [x] `feat: ish vaqti asosida slot generatsiyasi algoritmi qo‘shildi` — `slot_service.generate()` (`ZoneInfo(settings.TIMEZONE)`, ≤ 30 kun, 15–240 daqiqa, dam olish va o‘tmish slotlarni o‘tkazish, idempotentlik, `{created, skipped}`), `POST /provider/slots/generate` (`201`).
- [x] `feat: umumiy Page[T] pagination va ErrorResponse sxemalari qo‘shildi` — `app/schemas/common.py` (`Page[T]`: `items`, `total`, `page`, `size`, `pages`; `ErrorResponse`).
- [x] `feat: ochiq katalog endpointlari (provider’lar, xizmatlar, bo‘sh slotlar) qo‘shildi` — `app/api/v1/catalog.py` (`GET /providers` `?category=&search=&page=&size=`, `GET /providers/{id}`, `GET /providers/{id}/services` faqat faol, `GET /providers/{id}/slots` `?date=&service_id=` faqat `available` + kelajak BR-4, davomiylik filtri BR-8).
- [x] `test: slotlar va ochiq katalog testlari yozildi` — `tests/test_slots.py` (§19 dagi 5 ta majburiy slot holati + katalog pagination, filter, BR-4 va BR-8 testlari).

**Kun yakuni tekshiruvi:** `alembic upgrade head` · `ruff check .` · `pytest -v` → `main` ga merge.

---

## 4-kun ⭐ — Navbat band qilish (lock + partial index) va status mashinasi

- **Branch:** `feature/day-04-booking-lifecycle` (`git checkout -b feature/day-04-booking-lifecycle`)
- **Asos:** `README.md` §8 (BR-1, BR-5…BR-12), §8.3, §9, §10.7, §11.2, §11.4, §12.8–12.9, §28
- **Kun oxiridagi natija:** loyihaning yuragi — 2 qavatli race condition himoyasi bilan band qilish, `ALLOWED_TRANSITIONS` bo‘yicha tasdiqlash, ikki tomondan bekor qilish va tarix to‘liq ishlaydi.

### Vazifalar (6 ta commit)

- [x] `feat: Appointment modeli, partial unique index va Alembic migratsiyasi qo‘shildi` — `app/models/appointment.py` (`AppointmentStatus`, `CancelledBy`, `service_name` va `price` nusxa ustunlari, `reminder_sent`, `ondelete="RESTRICT"`, `uq_active_appointment_per_slot` partial unique index), `alembic/versions/...` (migratsiyada `postgresql_where` qo‘lda tekshirilgan).
- [x] `feat: navbat sxemalari va booking_service.book (FOR UPDATE, BR-1, BR-6..9, BR-12)` — `app/schemas/appointment.py`, `app/services/booking_service.py` (§8.3 dagi 7 ta tekshiruv aniq tartibda, `with_for_update()`, `IntegrityError` → `409 slot_not_available`, `service_name` va `price` nusxasi, `slot.status = booked`), `provider_service.py` da BR-15 (`service_has_appointments`) tekshiruvini `Appointment` bilan bog‘lash.
- [x] `feat: POST /api/v1/appointments navbat band qilish endpointi qo‘shildi` — `app/api/v1/appointments.py` (`require_role(CLIENT)`, `201 Created`, `response_model`).
- [x] `feat: ALLOWED_TRANSITIONS status mashinasi va provider tasdiqlash endpointi qo‘shildi` — `booking_service.py` (`ALLOWED_TRANSITIONS` markaziy lug‘ati, `confirm()`, BR-11 → `409 invalid_status_transition`, boshlangan bo‘lsa `400 appointment_started`), `POST /provider/appointments/{id}/confirm`.
- [x] `feat: ikki tomondan bekor qilish va kelajak slotni bo‘shatish (BR-5, BR-10)` — `booking_service.cancel()` (`status=cancelled`, `cancelled_by`, `cancel_reason`, `cancelled_at`, `DELETE` yo‘q; kelajak slot → `available`), `POST /appointments/{id}/cancel` (`reason` ixtiyoriy), `POST /provider/appointments/{id}/cancel` (`reason` majburiy 3–500 belgi).
- [x] `feat: mijoz va provider navbatlar ro‘yxati hamda bitta navbat endpointlari qo‘shildi` — `GET /appointments/my` (`?status=&page=&size=`), `GET /appointments/{id}` (BR-3, begona → `404`), `GET /provider/appointments` (`?status=&date=&page=&size=`, BR-2), barchasida `selectinload()`/`joinedload()`.

**Kun yakuni tekshiruvi:** `alembic upgrade head` · `alembic downgrade -1 && alembic upgrade head` (partial index tekshiruvi) · `ruff check .` · Swagger’da to‘liq band qilish → tasdiqlash → bekor qilish oqimini sinash → `main` ga merge.

---

## 5-kun — Band qilish, status o‘tishlari va ruxsatlar testlari

- **Branch:** `feature/day-05-booking-permission-tests` (`git checkout -b feature/day-05-booking-permission-tests`)
- **Asos:** `README.md` §14, §19 (band qilish 8 ta + status 6 ta + ruxsatlar matritsasi)
- **Kun oxiridagi natija:** barcha biznes qoidalar (BR-1…BR-17) va 401/403/404 ruxsatlar matritsasi avtomatik testlar bilan isbotlangan, N+1 muammolari yo‘q.

### Vazifalar (4 ta commit)

- [x] `test: band qilish biznes qoidalari testlari yozildi (BR-1, BR-4, BR-6..9, BR-12)` — `tests/test_booking.py` (§19 dagi barcha 8 ta majburiy band qilish testi: `201` + `booked`, 2-mijoz `409`, katalogdan yo‘qolishi, o‘tgan slot `400`, boshqa provider `400`, nofaol xizmat `400`, `service_too_long` `400`, narx/nom nusxasi, provider band qila olmasligi `403`).
- [x] `test: status o‘tishlari, bekor qilish va qayta band qilish testlari yozildi` — `tests/test_booking.py` (§19 dagi barcha 6 ta holat: `pending → confirmed`, `cancelled` ni tasdiqlash `409`, mijoz bekor qilishi + slot `available`, provider `reason` majburiyligi, tarixda saqlanishi, bekor qilingan slotni boshqa mijoz qayta band qilishi — partial index isboti, BR-15 navbati bor xizmatni o‘chirish `409`).
- [x] `test: rollar va "faqat o‘ziniki" ruxsatlar matritsasi testlari yozildi` — `tests/test_permissions.py` (§14.1 matritsasi: tokensiz `401`, noto‘g‘ri rol `403`, begona xizmat/slot/navbat `404` — BR-2 va BR-3).
- [x] `refactor: testlar davomida aniqlangan xatolar va N+1 so‘rovlar tuzatildi` — SQL log’lar (`echo=True`) bilan N+1 tekshiruvi, `ruff check .` tozalash va chetki holatlarni mustahkamlash.

**Kun yakuni tekshiruvi:** `ruff check .` · `pytest -v` (barcha Auth, Provider, Slots, Booking, Permissions testlari 100% yashil) → `main` ga merge.

---

## 6-kun — Telegram bot, T1–T3 xabarnomalar va T4 eslatmalar

- **Branch:** `feature/day-06-telegram-reminders` (`git checkout -b feature/day-06-telegram-reminders`)
- **Asos:** `README.md` §6.3, §11.5, §15, §19 (Telegram va eslatmalar 3 ta majburiy test)
- **Kun oxiridagi natija:** `aiogram 3` boti hisobni bog‘laydi, T1–T3 xabarnomalar `BackgroundTasks` orqali keladi, `python -m app.jobs.send_reminders` T4 eslatmani faqat `confirmed` navbatlarga bir marta yuboradi.

### Vazifalar (6 ta commit)

- [x] `feat: /api/v1/telegram/link va /confirm endpointlari qo‘shildi` — `app/schemas/telegram.py` (yoki `user.py`), `app/api/v1/telegram.py` (`secrets.token_urlsafe(16)`, `X-Bot-Secret` `secrets.compare_digest` bilan tekshirish, tokenni tozalash).
- [x] `feat: Telegram xabar shablonlari (messages.py) va httpx yuboruvchi (telegram.py)` — `app/notifications/messages.py` (T1–T4 sof formatlash funksiyalari, narx `80 000 so‘m`, o‘zbekcha oy nomlari), `app/notifications/telegram.py` (`httpx` + `timeout`, `try/except` + inglizcha log, `notify_*` funksiyalari yangi `SessionLocal()` bilan).
- [x] `feat: T1–T3 xabarnomalari BackgroundTasks orqali navbat endpointlariga ulandi` — `appointments.py` va `provider.py` (`commit()` dan keyin faqat `appointment.id` bilan T1, T2, T3 ulash).
- [x] `feat: aiogram 3 Telegram boti yozildi` — `bot/api_client.py` (`httpx.AsyncClient` → `/telegram/confirm`), `bot/handlers.py` (`/start <token>` deep link), `bot/main.py` (`Dispatcher` + `Router`, DB’ga to‘g‘ridan-to‘g‘ri ulanmaydi).
- [x] `feat: eslatmalar skripti (app/jobs/send_reminders.py, T4) qo‘shildi` — `status=confirmed`, `reminder_sent=false`, `REMINDER_MINUTES_BEFORE` oralig‘idagi navbatlarga T4 yuborish va `reminder_sent=true` saqlash (`pending` ga yuborilmaydi).
- [x] `test: Telegram bog‘lash, xatoga chidamlilik va T4 eslatma testlari yozildi` — `tests/test_telegram.py` (§19 dagi 3 ta majburiy holat: Telegram xatosi booking’ni buzmaydi, noto‘g‘ri `X-Bot-Secret` `401`/`403`, eslatma faqat `confirmed` ga va 1 marta + `messages.py` birlik testlari).

**Kun yakuni tekshiruvi:** `ruff check .` · `pytest -v` · lokal `python -m bot.main` va `python -m app.jobs.send_reminders` sinovi → `main` ga merge.

---

## 7-kun — Swagger polish, BR auditi, Render deploy, README va himoya

- **Branch:** `feature/day-07-polish-deploy-defense` (`git checkout -b feature/day-07-polish-deploy-defense`)
- **Asos:** `README.md` §12, §19, §20, §25, §26, §27
- **Kun oxiridagi natija:** loyiha Render’da ishlayapti, Swagger va yakuniy `README.md` to‘liq, barcha 32 majburiy test yashil, himoya demo va 9 ta savolga tayyor.

### Vazifalar (5 ta commit)

- [ ] `docs: barcha endpoint va sxemalarga Swagger tavsiflari, misollar va ErrorResponse qo‘shildi` — barcha router’larda `summary`, `description`, `responses={...}`, sxemalarda `json_schema_extra` (§12 namunalari).
- [ ] `refactor: ruff tekshiruvi, BR-1…BR-17 auditi va §19 barcha 32 test yakunlandi` — `business-rules-audit` skill’i bilan BR-1…BR-17 va taqiqlangan sintaksis tekshiruvi, yetishmayotgan testlarni to‘ldirish.
- [ ] `chore: gunicorn va Render deployment sozlamalari tayyorlandi` — `requirements.txt` ga `gunicorn`, `DEBUG=false` va CORS tekshiruvi, Render’da PostgreSQL + Web Service (`alembic upgrade head` + `gunicorn -k uvicorn.workers.UvicornWorker`) + Bot Worker + Cron Job (`*/5 * * * *`) sozlash (§20 checklist).
- [ ] `docs: yakuniy README.md yozildi` — topshiriq README’sini o‘z loyihamiz README’siga almashtirish (§27 talablari: tavsif, stek, lokal ishga tushirish + migratsiyalar, `.env` jadvali, Swagger va endpointlar, ER va status diagramma, deploy URL, bot username, testlar).
- [ ] `chore: §27 yakuniy checklist, demo ssenariy va 9 himoya savoli tekshirildi` — deploy URL’da `/health`, `/docs` va to‘liq Swagger demo oqimini o‘tkazish, 9 ta himoya savolini kodga bog‘lab tekshirish, `.agent/context/progress.md` ni yakunlash.

**Kun yakuni tekshiruvi:** `ruff check .` · `pytest -v` · `git ls-files .env` (bo‘sh) · production URL’da `GET /health` (`200`) va `GET /docs` → `main` ga merge va topshirish.

---

## Ixtiyoriy bonuslar (faqat 7 kunlik MVP to‘liq tugagandan keyin)

> Quyidagilar asosiy 7 kunlik rejaga **kirmaydi** — faqat MVP to‘liq tayyor bo‘lib, qo‘shimcha vaqt qolsa yoki mentor alohida topshirsa bajariladi (`README.md` §19, §22, §25):
- **Parallel band qilish testi (`threading`):** bir vaqtda 2 ta thread bitta slotga `POST /appointments` yuborganda bittasi `201`, ikkinchisi `409` qaytishini isbotlash (`+ball`).
- **Seed skript (`python -m app.jobs.seed`):** 3 ta provider, xizmatlar, 7 kunlik slotlar va 5 ta mijoz yaratish (`+ball`).
- **Mentor qo‘shimcha topshiriqlari (E1–E10):** `README.md` §22 (alohida `new-requirement` skill’i va ruxsat bilan).
