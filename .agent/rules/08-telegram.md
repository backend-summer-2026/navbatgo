---
trigger: glob
globs: **/bot/**, **/app/notifications/**, **/app/jobs/**, **/app/api/v1/telegram.py
---

# Telegram bot, xabarnomalar (T1–T4) va eslatmalar

Bu qoida `README.md` §15 ga asoslanadi.

## Arxitektura qoidalari

- **`bot/` (aiogram 3.x)** — alohida jarayon (`python -m bot.main`). U PostgreSQL bazasiga **to‘g‘ridan-to‘g‘ri ulanmaydi**, faqat `BACKEND_API_URL` orqali FastAPI’ga `httpx` so‘rov yuboradi.
- **FastAPI → Telegram:** xabarnomalar Telegram Bot API (`https://api.telegram.org/bot{token}/sendMessage`) orqali `httpx` bilan faqat `app/notifications/telegram.py` modulidan yuboriladi. Endpoint ichida to‘g‘ridan-to‘g‘ri `httpx` chaqirilmaydi.
- **Xabar matnlari:** alohida sof funksiyalarda (`app/notifications/messages.py`: `format_new_appointment`, `format_appointment_confirmed`, `format_appointment_cancelled`, `format_appointment_reminder`) — DB’siz birlik test yozish oson bo‘lishi uchun. Matn shablonlari `.agent/skills/telegram-integration/references/message-templates.md` da.

## Hisobni bog‘lash oqimi

1. Login qilgan foydalanuvchi `POST /api/v1/telegram/link` chaqiradi.
2. Backend `secrets.token_urlsafe(16)` yaratadi, `user.telegram_link_token` ga saqlaydi va qaytaradi:
   `{"link": f"https://t.me/{settings.TELEGRAM_BOT_USERNAME}?start={token}"}`.
3. Foydalanuvchi havolani ochadi → bot `/start <token>` buyrug‘ini oladi.
4. Bot `POST /api/v1/telegram/confirm` ga `X-Bot-Secret: <BOT_API_SECRET>` header va `{"token": ..., "chat_id": ...}` body yuboradi.
5. Backend token bo‘yicha foydalanuvchini topadi, `telegram_chat_id` ni saqlaydi va `telegram_link_token = None` qilib tozalaydi.
6. Bot foydalanuvchiga javob yuboradi: *“✅ Hisobingiz bog‘landi! Endi navbatlaringiz haqida xabar olasiz.”*

## Xabarnomalar (T1–T4)

| # | Hodisa | Kimga | Mexanizm |
| --- | --- | --- | --- |
| **T1** | Yangi navbat band qilindi (`pending`) | Provider’ga | `BackgroundTasks` |
| **T2** | Navbat tasdiqlandi (`confirmed`) | Mijozga | `BackgroundTasks` |
| **T3** | Navbat bekor qilindi (`cancelled`) | Qarshi tomonga (mijoz bekor qilsa — ustaga, usta bekor qilsa — mijozga) | `BackgroundTasks` |
| **T4** | Uchrashuvdan `REMINDER_MINUTES_BEFORE` (default 120) daqiqa oldin | Mijozga | `python -m app.jobs.send_reminders` (cron) |

## `BackgroundTasks` xavfsizlik qoidalari

1. Task **DB `commit()` dan keyin** va HTTP javob qaytganidan so‘ng ishlaydi.
2. `background_tasks.add_task(...)` ga **hech qachon `db` sessiyasi yoki ORM obyekti** berilmaydi — faqat `appointment_id: int` (va kerak bo‘lsa oddiy primitivlar).
3. Task ichida `SessionLocal()` bilan **yangi DB sessiya** ochiladi va `finally` / `with` orqali yopiladi.
4. Qabul qiluvchida `telegram_chat_id` yo‘q bo‘lsa, xatosiz jim o‘tkazib yuboriladi.
5. Telegram API xatosi (timeout, 403 bot blocked, tarmoq xatosi) foydalanuvchining asosiy amalini **aslo buzmaydi**: `try/except` bilan ushlanadi va inglizcha `logger.warning(...)` / `logger.error(...)` yoziladi.

## Eslatmalar skripti (`app/jobs/send_reminders.py`)

- Buyruq: `python -m app.jobs.send_reminders` (har 5 daqiqada cron orqali).
- Tanlash sharti: `status == AppointmentStatus.CONFIRMED`, `reminder_sent == False`, `now < slot.start_at <= now + timedelta(minutes=REMINDER_MINUTES_BEFORE)`.
- `pending` (tasdiqlanmagan) navbatlarga eslatma **yuborilmaydi**.
- Mijozda `telegram_chat_id` bo‘lsa T4 yuboriladi va muvaffaqiyatli yuborilgach `reminder_sent = True` saqlanadi (idempotentlik — bitta navbatga faqat 1 marta).

## Testlash va sirlar

- `TELEGRAM_BOT_TOKEN` va `BOT_API_SECRET` faqat `.env` dan o‘qiladi.
- Testlarda Telegram’ga haqiqiy HTTP so‘rov yuborilmaydi — `monkeypatch` / `unittest.mock` bilan almashtiriladi.
