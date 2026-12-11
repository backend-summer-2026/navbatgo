---
name: business-rules-audit
description: >-
  Loyihani review/audit qilish, main branch’ga merge qilishdan, deploy yoki
  himoyadan oldin BR-1…BR-17, taqiqlangan patternlar va yakuniy checklist’ni
  tekshirish so‘ralganda ishlatiladi.
  (keywords: audit, review, check business rules, checklist, code quality)
---

# Biznes qoidalari (BR-1…BR-17) va yakuniy sifat auditi

## 0-qadam (majburiy darvoza)

Auditning o‘zi **o‘qish amali** (`000-approval-gates.md` A.6) — to‘g‘ridan-to‘g‘ri bajariladi va hisobot beriladi. Agar auditda kamchilik topilsa va uni tuzatish kerak bo‘lsa, avval `000-approval-gates.md` A-bo‘limi bo‘yicha **reja berib tasdiq ol** — o‘zboshimchalik bilan kod o‘zgartirma.

## Audit qadamlari

1. **BR-1…BR-17 jadval tekshiruvi:**
   Har bir qoida (BR-1 dan BR-17 gacha) uchun kod bazasini tekshir va jadval chiqar:
   `| Qoida | Kod joyi (fayl:qator) | Test joyi | Holat (✅ / ⚠️ / ❌) | Izoh |`

2. **Taqiqlangan eski sintaksis va anti-patternlarni qidirish:**
   `app/` va `bot/` ichida quyidagilarni qidir (PowerShell `Select-String`):
   - `session\.query\(` / `db\.query\(` (SQLAlchemy 1.x)
   - `\bColumn\(` (SQLAlchemy 1.x)
   - `orm_mode` / `\.dict\(` / `@validator` (Pydantic v1)
   - `datetime\.now\(\)` / `datetime\.utcnow\(\)` (naive datetime)
   - `create_all\(` (`app/` ichida — faqat `tests/` da ruxsat)
   - `HTTPException` (`app/services/` ichida taqiqlangan)
   - `db\.get\(Appointment` / `db\.get\(Service` / `db\.get\(TimeSlot` (egasiz `db.get` xavfi — BR-2/3)
   - `except\s*:` yoki `except Exception:\s*pass` (xatoni yashirish)
   - `skip` / `xfail` (`tests/` ichida)

3. **Ball kamaytiriladigan holatlar (`README.md` §25):**
   - [ ] `.env` repozitoriyda yo‘q (`git ls-files .env` bo‘sh), `.env.example` mavjud.
   - [ ] Kodda maxfiy token/kalit hardcode qilinmagan.
   - [ ] `alembic upgrade head` va `pytest -v` xatosiz o‘tadi.
   - [ ] Partial unique index `uq_active_appointment_per_slot` ham modelda, ham Alembic migratsiyasida bor.
   - [ ] `with_for_update()` band qilishda ishlatilgan va `IntegrityError` → `409`.
   - [ ] Begona resursga `404` qaytadi (`403` emas).
   - [ ] Bekor qilingan navbat `DELETE` qilinmaydi; navbat bekor bo‘lganda kelajak slot `available` bo‘ladi.

4. **Yakuniy checklist (`README.md` §27):**
   - Auth, Provider, Mijoz, Pagination/filterlar, DB/timezone, Telegram T1–T4, Swagger (tag’lar, tavsiflar, misollar, `ErrorResponse`), `ruff check .`, yakuniy `README.md`.

5. **Hisobot:**
   - Topilgan kamchiliklarni muhimlik bo‘yicha (Kritik / Muhim / Yaxshilash) guruhlab ko‘rsat.
   - Tuzatish uchun reja taklif qil va tasdiq so‘ra.
