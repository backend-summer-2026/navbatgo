---
name: deploy
description: >-
  NavbatGo’ni Render (yoki boshqa platforma) ga deploy qilish, gunicorn,
  Telegram bot worker, eslatmalar cron job va deployment checklist’ini
  tekshirishda ishlatiladi.
  (keywords: deploy, render, production, gunicorn, cron, release, hosting)
---

# NavbatGo — Render deployment qo‘llanmasi (`README.md` §20)

## 0-qadam (majburiy darvoza)

`000-approval-gates.md` A-bo‘limi bo‘yicha reja tuzib, foydalanuvchi tasdig‘ini ol. Yangi deploy fayllari (`render.yaml`, `Procfile`) qo‘shish kerak bo‘lsa, B-bo‘lim bo‘yicha tasdiqlat. **Tasdiqsiz fayl o‘zgartirma.**

## Render arxitekturasi (4 ta komponent)

1. **PostgreSQL** (Render Managed Postgres) → `DATABASE_URL` (SQLAlchemy + `psycopg` uchun URL prefiksi `postgresql+psycopg://...` ekanini tekshir; Render bergan `postgres://` ni `config.py` da moslashtirish yoki to‘g‘ri prefiks kiritish).
2. **Web Service (FastAPI API):**
   - **Build Command:** `pip install -r requirements.txt`
   - **Pre-Deploy Command (yoki Start oldidan):** `alembic upgrade head`
   - **Start Command:**
     ```bash
     gunicorn app.main:app -k uvicorn.workers.UvicornWorker -w 2 -b 0.0.0.0:$PORT
     ```
   - `requirements.txt` da `gunicorn` borligini tekshir.
   - `--reload` production’da **hech qachon ishlatilmaydi**.
3. **Background Worker (Telegram bot):**
   - **Start Command:** `python -m bot.main`
   - Muhit o‘zgaruvchilari: `TELEGRAM_BOT_TOKEN`, `BOT_API_SECRET`, `BACKEND_API_URL=https://<api-domeni>/api/v1`.
4. **Cron Job (Eslatmalar T4):**
   - **Schedule:** `*/5 * * * *`
   - **Command:** `python -m app.jobs.send_reminders`
   - Muhit o‘zgaruvchilari: `DATABASE_URL`, `TELEGRAM_BOT_TOKEN`, `TIMEZONE`, `REMINDER_MINUTES_BEFORE`.

## Muhit o‘zgaruvchilari tekshiruvi (`README.md` §17)

Production’da barchasi platforma Environment panelida kiritiladi (repoda emas):
- `APP_NAME=NavbatGo`, `DEBUG=false`, `TIMEZONE=Asia/Tashkent`
- `DATABASE_URL` (internal URL)
- `JWT_SECRET_KEY` (kamida 32 baytlik tasodifiy sir: `python -c "import secrets; print(secrets.token_urlsafe(32))"`)
- `JWT_ALGORITHM=HS256`, `ACCESS_TOKEN_EXPIRE_MINUTES=60`, `REFRESH_TOKEN_EXPIRE_DAYS=7`
- `CORS_ORIGINS` (frontend domenlari)
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_BOT_USERNAME`, `BOT_API_SECRET`, `BACKEND_API_URL`
- `REMINDER_MINUTES_BEFORE=120`

## Deployment yakuniy checklist (`README.md` §20)

- [ ] `DEBUG=false`.
- [ ] `JWT_SECRET_KEY` va `BOT_API_SECRET` kuchli tasodifiy qiymat, faqat muhit o‘zgaruvchisida.
- [ ] Jadvallar `alembic upgrade head` bilan yaratilgan.
- [ ] `--reload` yo‘q.
- [ ] `GET https://<url>/health` → `200 {"status": "ok"}`.
- [ ] `GET https://<url>/docs` ochiladi va “Authorize” ishlaydi.
- [ ] CORS sozlangan.
- [ ] Bot alohida worker sifatida ishlayapti va `/start <token>` bog‘laydi.
- [ ] Cron job `send_reminders` xatosiz ishlayapti.
