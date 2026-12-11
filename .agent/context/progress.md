# NavbatGo — loyiha progressi

- **Joriy kun:** 7 (154–156-bandlar bajarildi — 3/5 commit; Render deploy’dan keyin 157–158-bandlar qolgan)
- **Joriy branch:** `feature/day-07-polish-deploy-defense`
- **Reja:** 7 kunlik MVP rejasi (`PLAN.md`, 7 ta branch, 41 ta atomar commit)
- **Oxirgi yangilanish:** 2026-12-11

## Bajarilgan
- `.agent/` konfiguratsiyasi va 7 kunlik `PLAN.md` yaratildi.
- **1-kun (`feature/day-01-setup-auth`, 8/8 commit):** `main` ga merge va `origin/main` ga push qilindi.
- **2-kun (`feature/day-02-provider-working-hours`, 6/6 commit):** `main` ga merge va `origin/main` ga push qilindi.
- **3-kun ⭐ (`feature/day-03-slots-catalog`, 6/6 commit):** `main` ga merge va `origin/main` ga push qilindi.
- **4-kun ⭐ (`feature/day-04-booking-lifecycle`, 6/6 commit):** `main` ga merge va `origin/main` ga push qilindi.
- **5-kun (`feature/day-05-booking-permission-tests`, 4/4 commit):** `main` ga merge va `origin/main` ga push qilindi.
- **6-kun (`feature/day-06-telegram-reminders`, 6/6 commit):** `main` ga merge va `origin/main` ga push qilindi.
- **7-kun (`feature/day-07-polish-deploy-defense`, 3/5 commit — 154–156-bandlar):**
  - Swagger polish: `openapi_tags`, barcha `BusinessError` javoblarida `ErrorResponse`, query parametr tavsiflari va barcha Pydantic sxemalarda `json_schema_extra` misollari.
  - BR-1…BR-17 va taqiqlangan sintaksis auditi (0 ta xato, 0 ta `db.get`), real `send_message` xatoga chidamlilik testi, 32/32 majburiy §19 test yashil.
  - `gunicorn` `requirements.txt` ga qo‘shildi, Render `DATABASE_URL` (`postgres://` / `postgresql://` → `postgresql+psycopg://`) normallashtirildi, `bot/` `BotSettings` orqali `app/` dan to‘liq izolyatsiya qilindi.

## Hozirgi vazifa
- 7-kun 154–156-bandlar tayyor; Render’ga deploy qilish (PostgreSQL + Web Service + Bot Worker + Cron Job) kutilmoqda.

## Keyingi qadam
- Render’da 4 ta komponentni deploy qilib, jonli `https://<url>/health` va `/docs` ni tekshirish.
- 7-kun **157–158-bandlar:** yakuniy `README.md` (jonli URL va bot username bilan) + §27 checklist, Swagger demo ssenariy va 9 ta himoya savoli (`defense-prep`), so‘ng `main` ga merge va topshirish.

## Ma’lum muammolar / TODO
- Lokal `.env` dagi `JWT_SECRET_KEY` 21 bayt (production Render’da kamida 32 baytlik tasodifiy kalit ishlatiladi: `python -c "import secrets; print(secrets.token_urlsafe(32))"`).
- Hooks (`hooks.json` va `scripts/guard_secrets.py`, `scripts/post_edit_ruff.py`) 2-bosqichga qoldirildi.
