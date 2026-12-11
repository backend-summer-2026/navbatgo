---
trigger: always_on
---

# NavbatGo — loyiha umumiy ko‘rinishi

## Loyiha maqsadi

**NavbatGo** — sartaroshxona, ta’mirlash ustaxonasi va xususiy repetitorlar uchun online navbat olish tizimining **faqat backend** qismi. `README.md` — loyihaning yagona spetsifikatsiyasi (manba haqiqat); har qanday noaniqlik yoki ziddiyatda `README.md` ustun turadi.

API kelajakda frontend developer bemalol ulanadigan darajada toza, izchil va to‘liq Swagger hujjatlari bilan yoziladi.

## Loyiha chegarasi (Scope)

### ✅ Qilinadi (MVP)
- FastAPI asosidagi REST API (`/api/v1/...`).
- PostgreSQL + SQLAlchemy 2.0 + Alembic migratsiyalari.
- JWT authentication (`PyJWT` + `pwdlib[argon2]`), `client` va `provider` rollari.
- To‘liq Swagger / OpenAPI hujjatlari (`/docs`, `/redoc`, `/openapi.json`).
- Telegram bot (`aiogram 3`, alohida jarayon) + xabarnomalar (`BackgroundTasks` + `httpx`, T1–T3).
- Eslatmalar skripti (`python -m app.jobs.send_reminders`, T4) + cron.
- Avtomatik testlar (`pytest` + alohida PostgreSQL test bazasi).
- Deployment (Render).

### ❌ Qilinmaydi (hech qachon yozilmaydi)
- Frontend (React, Vue, HTML sahifa, Jinja template va h.k.).
- Online to‘lov tizimi.
- Bitta `ServiceProvider` ichida bir nechta xodim/usta (1 `ServiceProvider` = 1 usta/joy).
- SMS yoki email yuborish.
- Django Admin muqobili — barcha boshqaruv API orqali.

## Asosiy tushunchalar va 3 tamoyil

- **Rollar:** faqat `client` va `provider`. Rol ro‘yxatdan o‘tishda tanlanadi va keyin o‘zgartirilmaydi (`admin` va boshqa qiymatlar → `422`).
- **6 ta model:** `User`, `ServiceProvider`, `Service`, `WorkingHours`, `TimeSlot`, `Appointment`.
- **3 asosiy tamoyil** (loyiha himoyasining yuragi):
  1. **Bitta vaqt — bitta mijoz** (race condition’ga qarshi 2 qavatli himoya).
  2. **Har kim faqat o‘zinikini boshqaradi** (so‘rov darajasida egasi bo‘yicha filtr, begona resursga `404`).
  3. **Hech narsa izsiz yo‘qolmaydi** (bekor qilingan navbat o‘chirilmaydi, xizmat narxi va nomi nusxalanadi).

## MVP qoidasi

MVP to‘liq tugamaguncha qo‘shimcha bonus topshiriqlari (E1–E10, Docker, async SQLAlchemy, seed skript, APScheduler/Celery) **taklif qilinmaydi va yozilmaydi**. Bonuslar faqat foydalanuvchi alohida so‘raganda kiritiladi.

## Loyiha xotirasi va muhit

- Har bir vazifani boshlashdan oldin `.agent/context/progress.md` va `.agent/context/decisions.md` fayllarini o‘qi.
- Vazifa yakunlangach `.agent/context/progress.md` ni yangila.
- Ish muhiti: **Windows + PowerShell**. Terminal buyruqlarini PowerShell’ga mos yoz (`.venv\Scripts\activate`, `Copy-Item .env.example .env`, yo‘llarda ehtiyotkorlik).

## `README.md` bo‘limlari xaritasi

Kerakli tafsilotni tekshirish uchun tegishli bo‘limga murojaat qil:
- `§7` — Ish vaqti, slot, navbat va slot generatsiyasi algoritmi
- `§8` — Majburiy biznes qoidalari (BR-1…BR-17) va band qilish algoritmi
- `§9` — Navbat statuslari va `ALLOWED_TRANSITIONS`
- `§10` — Database dizayni, ER diagramma, constraint’lar va partial index
- `§11` — Barcha API endpointlar va pagination (`Page[T]`)
- `§12` — Request / Response JSON namunalari
- `§13` — HTTP status kodlari, `BusinessError` xato kodlari, validation qoidalari
- `§14` — Role-based access matritsasi va `Depends` zanjiri
- `§15` — Telegram bot arxitekturasi, bog‘lash, T1–T4 matnlari, eslatmalar
- `§16` — Papka tuzilmasi va qatlamlar mas’uliyati
- `§17` — `.env` o‘zgaruvchilari va timezone qoidalari
- `§19` — Test muhiti va majburiy test holatlari
- `§20` — Deployment va checklist
- `§21` — 16 kunlik ish rejasi
- `§22` — MVP’dan keyingi E1–E10 kengaytmalari
- `§26`–`§27` — Himoya savollari va yakuniy checklist
