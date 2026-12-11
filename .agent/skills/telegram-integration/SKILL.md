---
name: telegram-integration
description: >-
  Telegram bot (aiogram 3), /telegram/link va /telegram/confirm endpointlari,
  T1–T4 xabarnomalari yoki send_reminders cron skripti ustida ishlaganda ishlatiladi.
  (keywords: telegram, aiogram, bot, notifications, reminders, cron, BackgroundTasks)
---

# Telegram bot, xabarnomalar va eslatmalar integratsiyasi

## 0-qadam (majburiy darvoza)

`000-approval-gates.md` A-bo‘limi bo‘yicha reja tuzib, foydalanuvchi tasdig‘ini ol. **Tasdiqsiz keyingi qadamga o‘tma.**

## Bosqichma-bosqich amalga oshirish

Xabar shablonlari [message-templates.md](./references/message-templates.md) da berilgan.

1. **Hisobni bog‘lash endpointlari (`app/api/v1/telegram.py`):**
   - `POST /api/v1/telegram/link` (`Depends(get_current_user)`):
     - `secrets.token_urlsafe(16)` yaratib `user.telegram_link_token` ga saqla.
     - `{"link": f"https://t.me/{settings.TELEGRAM_BOT_USERNAME}?start={token}"}` qaytar.
   - `POST /api/v1/telegram/confirm` (faqat `X-Bot-Secret` header bilan):
     - `secrets.compare_digest(x_bot_secret, settings.BOT_API_SECRET)` bilan tekshir; noto‘g‘ri/yo‘q → `401`/`403`.
     - Token bo‘yicha foydalanuvchini top (`404` topilmasa), `telegram_chat_id = data.chat_id`, `telegram_link_token = None` qilib saqla.

2. **Xabar formatlash (`app/notifications/messages.py`):**
   - Sof funksiyalar yoz (DB’siz testlanadigan):
     - `format_new_appointment(...)` (T1)
     - `format_appointment_confirmed(...)` (T2)
     - `format_appointment_cancelled(...)` (T3)
     - `format_appointment_reminder(...)` (T4)
   - Narx formati: `80 000 so‘m` (`f"{price:,}".replace(",", " ")`); sana formati: `settings.TIMEZONE` ga o‘tkazib o‘zbekcha oy nomlari bilan (`7-dekabr, 10:30`).

3. **Yuboruvchi modul (`app/notifications/telegram.py`):**
   - `send_message(chat_id: int, text: str) -> bool` (`httpx.post`, `timeout=10.0`).
   - `TELEGRAM_BOT_TOKEN` bo‘sh bo‘lsa yoki xato chiqsa `try/except` bilan ushlab inglizcha `logger.warning(...)` / `logger.error(...)` yoz, `False` qaytar (hech qachon exception ko‘tarmasin).
   - `notify_new_appointment(appointment_id: int)`, `notify_appointment_confirmed(appointment_id: int)`, `notify_appointment_cancelled(appointment_id: int, cancelled_by: str)` funksiyalari ichida **yangi `SessionLocal()`** ochib, kerakli relation’larni yuklab xabar yuboradi.

4. **Router’larga `BackgroundTasks` ulash:**
   - `POST /appointments` → `commit()` dan keyin T1 (provider’ga).
   - `POST /provider/appointments/{id}/confirm` → `commit()` dan keyin T2 (mijozga).
   - `POST /appointments/{id}/cancel` → `commit()` dan keyin T3 (provider’ga).
   - `POST /provider/appointments/{id}/cancel` → `commit()` dan keyin T3 (mijozga).

5. **aiogram 3 bot (`bot/`):**
   - `bot/api_client.py`: `httpx.AsyncClient` bilan `POST {BACKEND_API_URL}/telegram/confirm` chaqiradi (`X-Bot-Secret` header bilan).
   - `bot/handlers.py`: `Router()`, `@router.message(CommandStart(deep_link=True))` → payload (token) ni olib API’ga yuboradi; muvaffaqiyatda: *“✅ Hisobingiz bog‘landi! Endi navbatlaringiz haqida xabar olasiz.”*; payload yo‘q bo‘lsa qisqa yo‘riqnoma beradi.
   - `bot/main.py`: `Bot(token=...)`, `Dispatcher()`, `dp.include_router(router)`, `asyncio.run(dp.start_polling(bot))`.
   - Bot bazaga to‘g‘ridan-to‘g‘ri **ulanmaydi**.

6. **Eslatmalar skripti (`app/jobs/send_reminders.py`):**
   - `SessionLocal()` ochadi, `now = get_utc_now()`, `deadline = now + timedelta(minutes=settings.REMINDER_MINUTES_BEFORE)`.
   - `status == CONFIRMED`, `reminder_sent == False`, `TimeSlot.start_at > now`, `TimeSlot.start_at <= deadline` bo‘lgan navbatlarni oladi (`joinedload` bilan).
   - Mijozda `telegram_chat_id` bor bo‘lsa T4 yuboradi va `send_message` muvaffaqiyatli bo‘lsa `reminder_sent = True` qiladi (`commit`).

## Tekshirish

- `pytest tests/test_telegram.py -v` (Telegram mock bilan):
  - Telegram xatosi band qilishni (`201`) buzmaydi.
  - Noto‘g‘ri `X-Bot-Secret` rad etiladi (`401`/`403`).
  - Eslatma faqat `confirmed` navbatlarga va faqat 1 marta yuboriladi (`pending` ga emas).
- Lokal qo‘lda sinov:
  ```powershell
  python -m bot.main
  python -m app.jobs.send_reminders
  ```
