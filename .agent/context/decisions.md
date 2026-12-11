# NavbatGo — qabul qilingan arxitektura va jarayon qarorlari (ADR)

Bu faylga `README.md` da ochiq qolgan yoki foydalanuvchi bilan kelishilgan barcha qarorlar yozib boriladi. Format: `sana — qaror — sabab`.

## 2026-12-09 — Boshlang‘ich sozlamalar

1. **2026-12-09 — Sync SQLAlchemy (`Session`, oddiy `def` endpointlar)**
   - **Sabab:** `README.md` §4 MVP uchun sync yondashuvni tavsiya qiladi (xatolar kamroq, o‘rganish va himoyada tushuntirish osonroq). Sync va async aralashtirilmaydi; async faqat bonus (E10).
2. **2026-12-09 — Parol hash kutubxonasi: `pwdlib[argon2]`**
   - **Sabab:** Zamonaviy, Python 3.11+ bilan barqaror, FastAPI rasmiy hujjatlarida tavsiya etiladi (`passlib` dagi `bcrypt` moslik muammolari yo‘q).
3. **2026-12-09 — Deploy platformasi: Render**
   - **Sabab:** PostgreSQL, Web Service, Background Worker (bot) va Cron Job (eslatmalar) bitta platformada mavjud.
4. **2026-12-09 — Docker MVP’da kiritilmaydi (faqat bonus E9)**
   - **Sabab:** `README.md` §21–§22 bo‘yicha MVP tugamaguncha bonuslarga o‘tilmaydi.
5. **2026-12-09 — Til siyosati: “Kim o‘qiydi?” tamoyili (`001-language-policy.md`)**
   - **Sabab:** Odam o‘qiydigan matnlar (javoblar, rejalar, xato `detail`, Swagger, docstring, Telegram, commit matni) o‘zbekcha; mashina/developer asboblari o‘qiydiganlar (identifikatorlar, DB, `code`, log’lar, branch, `.env`) inglizcha. Log’lar kutubxona log’lari bilan bir xil bo‘lishi va internetdan qidirish qulayligi uchun inglizcha tanlandi.
6. **2026-12-09 — Qat’iy tasdiq darvozalari (`000-approval-gates.md`) va o‘qituvchi rejimi (`11-ai-collaboration.md`)**
   - **Sabab:** Har qanday kod/fayl o‘zgarishidan oldin reja + tasdiq shart; `README.md` dan tashqari kod va aylanma yechimlar ruxsatsiz yozilmaydi; himoyada har bir qatorni tushuntira olish uchun “nega shunday?” izohlari beriladi.
7. **2026-12-09 — Test bazasi: alohida PostgreSQL (`TEST_DATABASE_URL`)**
   - **Sabab:** Partial unique index (`postgresql_where`) va `SELECT ... FOR UPDATE` SQLite’da to‘liq ishlamaydi.
8. **2026-12-09 — Timezone: `Asia/Tashkent` (`+05:00`) va `app/core/time.py` markaziy `now` helper’i**
   - **Sabab:** Barcha `datetime` lar `timestamptz` / timezone-aware bo‘ladi; markaziy helper testlarda vaqtni `monkeypatch` qilishni osonlashtiradi.
9. **2026-12-09 — Workflow fayllari o‘rniga faqat `skills/` ishlatiladi**
   - **Sabab:** AGY’da `.agent/workflows/` legacy hisoblanadi; `skills/<nom>/SKILL.md` progressiv yuklash va `references/` bilan samaraliroq.
10. **2026-12-09 — Lifecycle hooks (`hooks.json`) 2-bosqichga qoldirildi**
    - **Sabab:** 1-kunda `.venv` va `ruff` hali yaratilmagan; 1-bosqichda qoidalar (`000`, `10`) yetarli, keyinchalik `guard_secrets.py` va `post_edit_ruff.py` qo‘shilishi mumkin.
11. **2026-12-09 — `.agents/` `.gitignore` ga qo‘shildi, `.agent/` repozitoriyda saqlanadi**
    - **Sabab:** `.agents/` mahalliy terminal plugini (`rtk`) bo‘lib, GitHub’ga chiqmasligi kerak; `.agent/` (rules, skills, context) esa loyiha jarayoni va kontekstini saqlash uchun repozitoriyda qoldirildi.
11. **2026-12-09 — 7 kunlik zichlashtirilgan MVP rejasi (`PLAN.md`), har kun alohida branch, 1 checkbox = 1 commit**
    - **Sabab:** Foydalanuvchida 16 kun o‘rniga 7 kun vaqt qolgan. `README.md` §21 dagi barcha majburiy MVP talablari qisqartirilmasdan 7 ta kunlik branch (`feature/day-01-setup-auth` … `feature/day-07-polish-deploy-defense`) va 41 ta atomar commit checkbox’iga taqsimlandi. Bonus parallel `threading` testi va E1–E10 MVP’dan keyingi alohida bo‘limda qoldirildi; `.agent/rules/10-git-and-secrets.md` va `navbatgo-daily-plan` shu rejaga sinxronlandi.
12. **2026-12-09 — `requirements.txt` ga `tzdata`, `pydantic[email]` va `python-multipart` qo‘shildi; mavjud `venv\` ishlatiladi**
    - **Sabab:** Windows muhitida `ZoneInfo("Asia/Tashkent")` `tzdata` paketi bo‘lmasa `ZoneInfoNotFoundError` beradi; `README.md` §13.3 dagi `EmailStr` uchun `email-validator` (`pydantic[email]`), §11.1 dagi `OAuth2PasswordRequestForm` uchun `python-multipart` zarur. Foydalanuvchi tasdig‘i bilan qo‘shildi va loyihadagi mavjud `venv\` (`Python 3.11.0`) muhitidan foydalaniladi.
13. **2026-12-10 — Virtual muhit (`venv\`) `Python 3.12.13` da qayta yaratildi**
    - **Sabab:** `Python 3.11.0` dagi CPython `typing._deduplicate` xatosi tufayli `aiogram 3.34.0` + `pydantic 2.14.4` (`FailFast`) import paytida `TypeError: unhashable type: 'FailFast'` berib `pytest` va botni yiqitdi. Mashinada o‘rnatilgan `Python 3.12.13` (`README.md` §4 `Python 3.11+` talabiga mos) bu xatoni butunlay bartaraf etadi. Foydalanuvchi tasdig‘i bilan `venv\` qayta yaratildi.
14. **2026-12-11 — `POST /api/v1/provider/slots` da naive (timezone’siz) `start_at`/`end_at` `422` bilan rad etiladi**
    - **Sabab:** `.agent/rules/07-time-and-timezone.md` va `README.md` §17/§28.2 bo‘yicha 5 soatlik siljish xatolarining oldini olish uchun barcha kiruvchi `datetime` lar aniq timezone offset (`+05:00` yoki `Z`) bilan kelishi majburiy qilindi. Foydalanuvchi tasdig‘i bilan qabul qilindi.
